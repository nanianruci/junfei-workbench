import copy
import unittest
from types import SimpleNamespace

from PIL import Image
from image_engine_suite_revision import digest
from source_detail_layout_rework import VERSION, compose, verify_result


class SourceDetailLayoutTests(unittest.TestCase):
    def setUp(self):
        self.source = Image.new('RGB', (20, 20), '#abbccc')
        self.layers = [{'kind': 'detail', 'crop': [0, 0, 1, 1], 'box': [0, 0, 1, 1], 'shape': 'rectangle'}]
        self.result = compose(self.source, self.layers)

    def test_only_real_photo_pixels_fill_the_canvas(self):
        self.assertEqual(self.result.size, (1600, 1600))
        self.assertEqual(self.result.getpixel((800, 800)), self.source.getpixel((10, 10)))
        for layers in [[{**self.layers[0], 'box': [0, 0, .8, 1]}],
                       [{**self.layers[0], 'shape': 'ellipse'}],
                       [{**self.layers[0], 'crop': [0, 0, 1.1, 1]}],
                       [{**self.layers[0], 'kind': 'wearer'}]]:
            with self.subTest(layers=layers), self.assertRaises(ValueError):
                compose(self.source, layers)

    def test_detail_circle_overlay_keeps_full_actual_photo_coverage(self):
        layers = self.layers + [{'kind': 'detail', 'crop': [.2, .2, .3, .3],
                                'box': [.6, .1, .3, .3], 'shape': 'ellipse'}]
        self.assertEqual(compose(self.source, layers).getpixel((1200, 400)), self.source.getpixel((6, 6)))

    def test_multiple_actual_sources_and_factual_type_do_not_repaint_source_files(self):
        sources={0:Image.new('RGB',(20,20),'red'),2:Image.new('RGB',(20,20),'blue')}
        before={key:value.tobytes()for key,value in sources.items()}
        layers=[{**self.layers[0],'sourceIndex':2},
                {'kind':'detail','sourceIndex':0,'crop':[0,0,1,1],'box':[.7,.7,.3,.3],'shape':'ellipse'}]
        result=compose(sources,layers,[{'text':'RIB KNIT DETAILS','style':'heading','box':[.03,.03,.7,.12]}])
        self.assertEqual(result.getpixel((800,800)),(0,0,255));self.assertEqual(result.getpixel((1360,1360)),(255,0,0))
        self.assertEqual({key:value.tobytes()for key,value in sources.items()},before)
        with self.assertRaises(ValueError):compose(sources,[{**layers[0],'sourceIndex':1}])

    def test_provenance_requires_passed_complete_task_and_exact_source_pixels(self):
        proposal = {'sourceLayers': self.layers, 'reason': 'Actual template layout.'}
        template = {'id': 'T', 'sha256': 'template-sha', 'prompt': 'Original prompt'}
        row = {'index': 1, 'originTaskId': 'original', 'originResultIndex': 1,
               'productionMethod': VERSION, 'source': 'source', 'sourceSha256': 'source-sha',
               'rawModelOutput': 'source', 'image': 'output', 'aspectValid': True,
               'sourceLayoutPlanDigest': digest(proposal),
               'shot': {'sourceLayers': self.layers, 'officialTemplate': template},
               'review': {'blocking': False, 'identityPreserved': True, 'issues': []}}
        task = {'id': 'original', 'status': 'completed', 'results': [{}, row],
                'sourceDetailLayoutRework': {'version': VERSION, 'completed': 1, 'layouts': {'1': {
                    'source': 'source', 'sourceSha256': 'source-sha', 'proposal': proposal,
                    'sourceLayers': self.layers, 'templateId': 'T', 'templateSha256': 'template-sha',
                    'completeOriginalPrompt': 'Original prompt'}}}}
        engine = SimpleNamespace(get=lambda _: task, asset=lambda url: (self.source, 'source-sha')
                                 if url == 'source' else (self.result, 'output-sha'))
        self.assertFalse(verify_result(row, engine)['garmentPixelsGenerated'])
        for status in ['needs_revision', 'failed']:
            task['status'] = status
            with self.assertRaises(ValueError):
                verify_result(row, engine)
        task['status'] = 'completed'
        row['review']['blocking'] = True
        with self.assertRaises(ValueError):
            verify_result(row, engine)
        row['review']['blocking'] = False
        self.result.putpixel((0, 0), (255, 0, 0))
        with self.assertRaises(ValueError):
            verify_result(row, engine)


if __name__ == '__main__':
    unittest.main()
