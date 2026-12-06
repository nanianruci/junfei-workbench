import copy
import json
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image, ImageDraw

import source_main_measurement as measurement
import source_main_native_aspect as native


def owned():
    return {**dict.fromkeys(measurement.FLAGS, True), 'issues': [], 'observations': 'Complete original garment.'}


def original():
    semantic = {**dict.fromkeys(('identityPreserved', 'sourceStructureMatched',
                                'patternPlacementMatched', 'sourceColourMatched'), True),
                'blocking': False, 'issues': []}
    return {'id': 'base', 'productId': 'product', 'status': 'needs_revision',
            'request': {'mode': 'suite', 'count': 1, 'mainProductionPolicy': 'original-source-main-v1',
                        'references': ['source'], 'referenceSha256': ['source-sha'], 'brief': 'Original garment.',
                        'sourceMainCompleteFramingRecovery': {'maximumFramingCorrections': 1}},
            'sourceMainMaskReviews': {'0': owned()},
            'results': [{'productionMethod': 'verified-source-pixel-main-v1', 'providerJobId': None,
                         'review': {'semanticReview': semantic}, 'sourcePixelMainProof': {
                             'taskId': 'base', 'response': owned(), 'sourceUrl': 'source',
                             'sourceMaskUrl': 'mask', 'sourceMaskSha256': 'mask-sha',
                             'imageSha256': 'old-image', 'geometry': {'independentGarmentBox': [.325, .1, .68, .855]}},
                         'compositionReview': {'pass': False, 'issues': [{'code': 'SUBJECT_TOO_SMALL'}]}}],
            'sourceMainArtifacts': {'0': {'proof': {}}}, 'sourceMainProductionStarted': {'0': True}}


class NativeAspectTests(unittest.TestCase):
    def setUp(self):
        self.source = Image.new('RGB', (200, 200), 'white')
        self.mask = Image.new('L', self.source.size)
        ImageDraw.Draw(self.source).rectangle((65, 20, 135, 170), fill='#996644')
        ImageDraw.Draw(self.mask).rectangle((65, 20, 135, 170), fill=255)
        self.bounds = [.325, .1, .68, .855]

    def test_retains_complete_garment_and_margin_with_one_exact_uniform_scale(self):
        output, geometry = native.frame(self.source, self.mask, self.bounds, minimum_short_side=100)
        self.assertLess(output.width, output.height)
        self.assertEqual(geometry['scaleX'], geometry['scaleY'])
        self.assertEqual(output.width/output.height,
                         (geometry['sourceBox'][2]-geometry['sourceBox'][0]) /
                         (geometry['sourceBox'][3]-geometry['sourceBox'][1]))
        self.assertEqual(geometry['marginRatio'], .03)
        self.assertEqual(geometry['selectedGarmentPixelsLost'], 0)
        self.assertEqual(output.tobytes(), self.source.crop(tuple(geometry['sourceBox'])).resize(
                         output.size, Image.Resampling.LANCZOS).tobytes())
        self.assertEqual(native.reconstruct(self.source, self.mask, geometry).tobytes(), output.tobytes())

    def test_delivery_minimum_is_met_without_changing_canvas_aspect(self):
        output, geometry = native.frame(self.source, self.mask, self.bounds)
        self.assertGreaterEqual(min(output.size), 1600)
        self.assertLessEqual(max(output.size), 4096)
        self.assertFalse(geometry['stretched'])

    def test_clipped_colour_border_and_missing_safety_margin_are_rejected(self):
        clipped = self.source.copy(); clipped.putpixel((0, 0), (90, 50, 30))
        with self.assertRaisesRegex(ValueError, '白底'):
            native.frame(clipped, self.mask, self.bounds)
        with self.assertRaisesRegex(ValueError, '安全边距'):
            native.frame(self.source, self.mask, [.325, .001, .68, .99])

    def test_renderer_refuses_replay_after_geometry_or_aspect_is_changed(self):
        _, geometry = native.frame(self.source, self.mask, self.bounds, minimum_short_side=100)
        changed = copy.deepcopy(geometry); changed['outputSize'][0] += 1
        with self.assertRaisesRegex(ValueError, '重放'):
            native.reconstruct(self.source, self.mask, changed)

    def test_real_source_measurement_certificate_replays_portrait_and_rejects_stretch(self):
        output, geometry = native.frame(self.source, self.mask, self.bounds, minimum_short_side=100)
        eroded = Image.fromarray(cv2.erode((np.asarray(self.mask)>240).astype('uint8'),
                                 np.ones((3,3), dtype='uint8'))*255)
        mapped = eroded.crop(tuple(geometry['sourceBox'])).resize(output.size, Image.Resampling.NEAREST)
        assets = {'source':(self.source,'source-sha'), 'mask':(self.mask,'mask-sha'),
                  'output':(output,'output-sha'), 'mapped':(mapped,'mapped-sha')}
        class Engine:
            asset = staticmethod(lambda name: assets[name])
        record={'version':measurement.VERSION,'response':owned(),'sourceUrl':'source','sourceSha256':'source-sha',
                'sourceMaskUrl':'mask','sourceMaskSha256':'mask-sha','imageUrl':'output','imageSha256':'output-sha',
                'mappedMaskUrl':'mapped','mappedMaskSha256':'mapped-sha','geometry':geometry}
        record['digest']=measurement.digest(record)
        self.assertEqual(measurement.verify(record,Engine()).tobytes(),mapped.tobytes())
        bad=copy.deepcopy(record);bad['geometry']['scaleX']+=1
        bad['digest']=measurement.digest({k:v for k,v in bad.items() if k!='digest'})
        with self.assertRaisesRegex(ValueError,'等比'):
            measurement.verify(bad,Engine())

    def test_only_numeric_square_failure_with_all_independent_checks_is_eligible(self):
        self.assertTrue(native.eligible(original()))
        for change in ('ownership','colour','semantic','other_numeric','pending','used'):
            base=original()
            if change=='ownership':base['sourceMainMaskReviews']['0']['completeVisibleGarmentRetained']=False
            if change=='colour':base['results'][0]['review']['semanticReview']['sourceColourMatched']=False
            if change=='semantic':base['results'][0]['review']['semanticReview']['issues']=['Changed pockets']
            if change=='other_numeric':base['results'][0]['compositionReview']['issues'].append({'code':'TEXT_CARD'})
            if change=='pending':base['pending']={'id':'unknown'}
            if change=='used':base['request'][native.FIELD]={'sourceTaskId':'old'}
            with self.subTest(change=change):self.assertFalse(native.eligible(base))

    def test_start_preserves_parent_and_failures_and_is_idempotent_per_original_source(self):
        base=original();before=copy.deepcopy(base)
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'tasks.sqlite3';db=sqlite3.connect(path)
            db.execute('CREATE TABLE tasks(request_id TEXT PRIMARY KEY,product_id TEXT,body TEXT)');db.close()
            saved={};launched=[]
            class Engine:
                LOCK=threading.RLock()
                db=staticmethod(lambda:sqlite3.connect(path))
                get=staticmethod(lambda key:base if key=='base' else saved[key])
                asset=staticmethod(lambda url:(self.source,'source-sha') if url=='source' else (self.mask,'mask-sha'))
                require_codex=staticmethod(lambda:None)
                assert_assets=staticmethod(lambda task:None)
                launch=staticmethod(lambda tid:launched.append(tid))
                @staticmethod
                def save(task):
                    saved[task['id']]=task
                    with closing(sqlite3.connect(path)) as conn, conn:
                        conn.execute('INSERT INTO tasks VALUES(?,?,?)',(task['requestId'],task['productId'],json.dumps(task)))
            data={'productId':'product','sourceMainContextRecovery':{'sourceTaskId':'base'}}
            with patch('source_main_measurement.verify'):
                first=native.start(data,{'id':'product'},Engine())
                second=native.start(data,{'id':'product'},Engine())
            self.assertEqual(first['id'],second['id']);self.assertEqual(len(launched),1)
            self.assertEqual(base,before)
            self.assertEqual(first['sourceMainNativeAspectHistory'][0]['results'],before['results'])
            self.assertEqual(first['request']['sourceMainCompleteFramingRecovery'],
                             before['request']['sourceMainCompleteFramingRecovery'])
            self.assertEqual(first['request'][native.FIELD]['newImageGenerations'],0)


if __name__ == '__main__':
    unittest.main()
