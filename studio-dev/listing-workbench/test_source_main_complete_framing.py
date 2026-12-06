import unittest
from PIL import Image, ImageDraw
import numpy as np

import source_main_complete_framing as framing


class CompleteFramingTests(unittest.TestCase):
    def setUp(self):
        self.source = Image.new('RGB', (200, 200), 'white')
        ImageDraw.Draw(self.source).rectangle((55, 20, 145, 175), fill='#aa7755')
        self.old_mask = Image.new('L', (200, 200), 0)
        ImageDraw.Draw(self.old_mask).rectangle((65, 70, 135, 160), fill=255)

    def test_complete_silhouette_retains_top_and_hem_and_exact_original_rgb(self):
        output, mask, mapped, overlay, geometry = framing.candidate(self.source, self.old_mask)
        left, top, right, bottom = geometry['sourceBox']
        self.assertLess(top, 20)
        self.assertGreater(bottom, 175)
        expected = self.source.crop((left, top, right, bottom)).resize(output.size, Image.Resampling.LANCZOS)
        self.assertEqual(output.tobytes(), expected.tobytes())
        self.assertEqual(np.asarray(mask)[20, 55], 255)
        self.assertEqual(np.asarray(mask)[175, 145], 255)
        self.assertEqual(mapped.size, output.size)
        self.assertEqual(overlay.size, self.source.size)

    def test_clipped_source_or_unrelated_foreground_cannot_be_reframed(self):
        clipped = self.source.copy()
        ImageDraw.Draw(clipped).rectangle((55, 0, 145, 30), fill='#aa7755')
        with self.assertRaisesRegex(ValueError, '边界'):
            framing.candidate(clipped, self.old_mask)
        unrelated = Image.new('L', self.old_mask.size, 0)
        ImageDraw.Draw(unrelated).rectangle((0, 0, 20, 20), fill=255)
        with self.assertRaisesRegex(ValueError, '原已核实衣料'):
            framing.candidate(self.source, unrelated)

    def test_incomplete_correction_cannot_enter_the_same_recovery_again(self):
        from source_main_measurement import FLAGS
        task = {'status': 'failed', 'request': {'count': 1, 'mode': 'suite',
            'mainProductionPolicy': 'original-source-main-v1'},
            'sourceMainProductionStarted': {'0': True}, 'plannerProposal': {'shots': [{}]},
            'sourceDetailContract': {'parts': [{}]},
            'plan': {'shots': [{}]}, 'sourceMainArtifacts': {'0': {'proof': {
                'version': 'source-pixel-main-geometry-v2-component-evidence'}}},
            'sourceMainMaskReviews': {'0': {**dict.fromkeys(FLAGS, True),
                'completeVisibleGarmentRetained': False, 'issues': ['Top of hood clipped']}}}
        self.assertTrue(framing.eligible(task))
        task['request'][framing.FIELD] = {'sourceTaskId': 'original'}
        self.assertFalse(framing.eligible(task))
