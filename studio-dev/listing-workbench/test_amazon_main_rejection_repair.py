import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import app_paths
import amazon_main_rejection_repair as repair
import image_engine_source_main as main


class MainRejectionRepairTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        p = patch.object(app_paths, 'DATA', self.root);p.start();self.addCleanup(p.stop)
        self.scope = {'sourceTaskId': 'a'*32, 'publicationJobId': 'b'*32, 'marketplace': 'UK'}
        self.parent = {'id': 'a'*32, 'productId': 'p', 'status': 'completed',
            'request': {'referenceSha256': ['source'], 'sourceDetailPolicy': 'source-grounded-details-v1'},
            'results': [{'image': 'original-main', 'shot': {'apparelKind': 'white'},
                         'productionMethod': 'commercially-reviewed-original-photo-v1'}]}
        self.engine = SimpleNamespace(get=lambda _: self.parent)
        self.packet = {'accountId': 1, 'sha256': 'fixed', 'goodsItems': [{'sku': 'original-s', 'imageIndices': [0]}],
                       'assets': [{'taskId': 'a'*32, 'resultIndex': 0, 'image': 'original-main'}]}
        self.receipt = {'accountId': 1, 'jobId': 'b'*32, 'productId': 'p', 'snapshotSha256': 'fixed',
            'ukPublish': {'failureObservation': {'failed': True, 'identityVerified': True,
                'responseFingerprint': 'real-failure', 'publishId': 'original-id', 'skus': ['original-s'],
                'messages': [{'sku': 'original-s', 'code': code, 'severity': 'ERROR'} for code in ('100581', '100588')]}}}
        self.folder = self.root / 'publication-flow' / ('b'*32);self.folder.mkdir(parents=True)
        self.save()

    def save(self):
        (self.folder/'input.json').write_text(json.dumps({'input': self.packet}), 'utf8')
        (self.folder/'receipt.json').write_text(json.dumps(self.receipt), 'utf8')

    def test_known_rejection_binds_original_task_and_does_not_modify_it(self):
        old = copy.deepcopy(self.parent)
        result = repair.freeze(self.scope, {'referenceSha256': ['source']}, 'p', self.engine)
        self.assertEqual(result['affectedSkus'], ['original-s'])
        self.assertFalse(result['newGarmentGenerationsAllowed'])
        self.assertEqual(self.parent, old)

    def test_unknown_or_foreign_source_and_unrelated_errors_are_rejected(self):
        self.parent['pending'] = {'state': 'unknown'}
        with self.assertRaises(ValueError):repair.freeze(self.scope, {'referenceSha256': ['source']}, 'p', self.engine)
        del self.parent['pending']
        with self.assertRaises(ValueError):repair.freeze(self.scope, {'referenceSha256': ['other']}, 'p', self.engine)
        self.receipt['ukPublish']['failureObservation']['messages'].append({'code': 'unexpected', 'severity': 'ERROR'})
        self.save()
        with self.assertRaises(ValueError):repair.freeze(self.scope, {'referenceSha256': ['source']}, 'p', self.engine)

    def test_original_failed_sku_must_actually_use_the_original_main(self):
        self.packet['assets'][0]['taskId'] = 'c'*32;self.save()
        with self.assertRaises(ValueError):repair.freeze(self.scope, {'referenceSha256': ['source']}, 'p', self.engine)

    def test_explicit_background_correction_precedes_photo_passthrough(self):
        task = {'request': {'sourceMainBackgroundPolicy': 'source-foreground-to-white-v1'}}
        with patch('commercial_image_review.policy', return_value=True), patch('source_main_cutout.produce', return_value='native-white') as native:
            self.assertEqual(main.produce(task, {}, 'real-source', self.engine), 'native-white')
            native.assert_called_once()

    def test_old_commercial_pass_cannot_waive_actual_platform_rejection(self):
        result = {'review': {'blocking': False, 'issues': [], 'mainPureWhiteBackground': True,
                             'mainNoTextOrWatermark': False}}
        repair.require_review(result)
        self.assertTrue(result['review']['blocking'])
        with self.assertRaises(ValueError):repair.require_review({'review': {'blocking': False}})


if __name__ == '__main__':
    unittest.main()
