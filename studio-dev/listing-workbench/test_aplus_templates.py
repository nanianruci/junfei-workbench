import base64
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

import aplus_templates as aplus
import official_image_templates as official
import openai_image_provider
import visual_studio as studio


TEMPLATE_ID = '2072867850340454402'  # A39, outside the former six defaults.


def image_bytes(color):
    image = Image.new('RGB', (600, 600), '#fafafa')
    ImageDraw.Draw(image).rounded_rectangle((120, 140, 480, 475), radius=30, fill=color)
    output = io.BytesIO()
    image.save(output, 'PNG')
    return output.getvalue()


def model_answers(product_name):
    return [
        {'category_family': 'home', 'object_behavior': 'category_specific',
         'fidelity_anchors': [product_name]},
        {'style': {'palette': '#FFFFFF #EEEEEE #223344 #556677 #8899AA'},
         'product_lock': product_name,
         'images': [{'layout': 'poster_hero', 'shot_type': 'hero_feature', 'product_presence': 'hero',
                     'buyer_question': f'View {i+1}', 'evidence': f'{product_name} as shown',
                     'headline': product_name, 'subline': '', 'scene': 'Natural setting',
                     'source_reference_indices': [0], 'production_method': 'generate_once'} for i in range(4)]},
    ]


class AplusTests(unittest.TestCase):
    def test_horizontal_library_is_complete_and_labels_are_not_identifiers(self):
        rows = aplus.catalog()['layouts']
        self.assertEqual(len(rows), 71)
        self.assertEqual(len({row['id'] for row in rows}), 71)
        self.assertEqual(sum(row['name'] == 'A35' for row in rows), 2)
        self.assertIn(TEMPLATE_ID, {row['id'] for row in rows})
        with self.assertRaisesRegex(ValueError, '横版'):
            aplus.settings({'format': 'mobile', 'layoutTemplateIds': ['2015996945316741120']}, 4)

    def test_personal_template_replans_two_products_with_current_facts_and_reference(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(studio, 'DB', Path(folder) / 'visual.sqlite3'):
            record = aplus.save('owner', {'name': 'A39 Mobile', 'count': 4, 'language': 'en', 'visualTone': 'studio',
                                         'settings': {'format': 'mobile', 'layoutTemplateIds': [TEMPLATE_ID]},
                                         'brief': 'This old copy must not be saved', 'references': ['old image']})
            self.assertEqual(aplus.list_for('other'), [])
            self.assertEqual(aplus.list_for('owner'), [record])
            self.assertNotIn('brief', record)
            self.assertNotIn('references', record)
            bound = {**official.get(TEMPLATE_ID), 'url': '/uploads/' + 'c' * 32 + '.png',
                     'prompt': official.get(TEMPLATE_ID)['modelPrompts'][0],
                     'promptSha256': official.get(TEMPLATE_ID)['promptSha256'][0]}
            first_published = 'Blue Mug'
            for index, (name, color) in enumerate(((first_published,'navy'), ('Orange Desk Clock','orange'))):
                ref = '/uploads/' + str(index + 1) * 32 + '.png'
                input_image = 'data:image/png;base64,' + base64.b64encode(image_bytes(color)).decode()
                product = {'id': 'product-'+str(index), 'name': name, 'cat': 'Home'}
                with patch.object(studio,'encode_reference',return_value=input_image), \
                     patch.object(official,'bind',return_value=bound), \
                     patch.object(studio,'model_json',side_effect=model_answers(name)) as model:
                    project = studio.plan({'references':[ref], 'deliverable':'aplus', 'count':record['count'],
                                           'aplusSettings':record['settings'], 'language':record['language']},
                                          product, {'title':name})
                self.assertEqual(project['productId'], product['id'])
                self.assertEqual(project['references'], [ref])
                self.assertEqual(project['aplusSettings'], record['settings'])
                self.assertEqual([(card['size'], card['official_template']['id']) for card in project['uiPlan']['images']],
                                 [('600x450', TEMPLATE_ID)] * 4)
                self.assertEqual(studio.slot_references(project, 0), [ref, bound['url']])
                prompt = studio.compile_prompt(project, 0)
                self.assertIn(name, prompt)
                self.assertIn('600x450', prompt)
                self.assertIn(TEMPLATE_ID, prompt)
                self.assertIn('600x450', model.call_args.args[0])
                if index:
                    self.assertNotIn(first_published, prompt)

    def test_delivery_canvas_and_provider_carriers(self):
        settings = {'models':['gpt-image-2'], 'outputSize':'1600x1600',
                    'baseUrl':openai_image_provider.CODEX_TOOLS_BASE, 'protocol':'edits'}
        for key, size, carrier in (('advanced','1464x600','1464x600'),
                                   ('basic','970x600','1552x960'), ('mobile','600x450','1152x864')):
            with self.subTest(format=key), patch.object(openai_image_provider, 'public', return_value=settings):
                self.assertEqual(aplus.canvas_for({'aplusSettings':{'format':key}}, 0), size)
                spec = openai_image_provider.specification({'size':'16:9','model':'gpt-image-2',
                                                            'deliveryCanvas':size})
                self.assertEqual(spec['canvas'],carrier)
                self.assertIsNone(spec['outputSize'])
