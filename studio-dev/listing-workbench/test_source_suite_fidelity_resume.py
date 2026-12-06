import copy
import unittest

from source_suite_fidelity_resume import (
    BOUNDARY_ERROR, DETAIL_SELECTION_ERROR, DETAIL_CONTOUR_ERROR, local_analysis_scope,
)


def macro_task():
    return {
        'error': DETAIL_SELECTION_ERROR,
        'request': {
            'references': ['main', 'model', 'macro'],
            'referenceSha256': ['a' * 64, 'b' * 64, 'c' * 64],
            'apparelSuite': {'references': [{
                'sourceIndex': 2, 'url': 'macro', 'sha256': 'c' * 64,
                'role': 'detail', 'sameProduct': True,
            }]},
        },
        'plan': {'shots': [{}, {
            'sourceIndex': 2, 'layout': 'detail', 'apparelKind': 'seller',
            'sourceCrop': [.05, .05, .89, .77],
        }]},
        'sourceDetailContract': {'parts': [{'sourceIndices': [0, 2]}]},
    }


class SourceSuiteFidelityResumeTests(unittest.TestCase):
    def test_real_detail_anchor_does_not_mutate_frozen_task(self):
        task = macro_task()
        original = copy.deepcopy(task)
        self.assertEqual(local_analysis_scope(task, 1),
                         'verified_detail_macro_without_whole_garment_mask')
        self.assertEqual(task, original)

    def test_macro_contour_error_keeps_same_detail_evidence_requirements(self):
        task=macro_task();task['error']=DETAIL_CONTOUR_ERROR
        self.assertEqual(local_analysis_scope(task,1),'verified_detail_macro_without_whole_garment_mask')
        task['plan']['shots'][1]['sourceIndex']=0
        with self.assertRaises(ValueError):local_analysis_scope(task,1)

    def test_whole_garment_failure_cannot_bypass_main_or_lifestyle_analysis(self):
        for layout, kind in [('main', 'white'), ('scene', 'ins')]:
            task = macro_task()
            task['plan']['shots'][1].update(layout=layout, apparelKind=kind)
            with self.subTest(layout=layout), self.assertRaises(ValueError):
                local_analysis_scope(task, 1)

    def test_unverified_or_swapped_detail_source_is_rejected(self):
        for changes in [{'sameProduct': False}, {'role': 'same_sku'},
                        {'url': 'other'}, {'sha256': 'd' * 64}]:
            task = macro_task()
            task['request']['apparelSuite']['references'][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                local_analysis_scope(task, 1)

    def test_unobserved_source_and_duplicate_source_roles_are_rejected(self):
        task = macro_task()
        task['sourceDetailContract']['parts'][0]['sourceIndices'] = [0]
        with self.assertRaises(ValueError):
            local_analysis_scope(task, 1)
        task = macro_task()
        refs = task['request']['apparelSuite']['references']
        refs.append(copy.deepcopy(refs[0]))
        with self.assertRaises(ValueError):
            local_analysis_scope(task, 1)

    def test_crop_must_be_finite_nonempty_and_inside_original(self):
        for crop in [None, [], [0, 0, 0, 1], [-.1, 0, 1, 1],
                     [0, 0, 1.1, 1], [0, 0, float('nan'), 1],
                     [0, 0, True, 1]]:
            task = macro_task()
            task['plan']['shots'][1]['sourceCrop'] = crop
            with self.subTest(crop=crop), self.assertRaises(ValueError):
                local_analysis_scope(task, 1)

    def test_other_failures_are_not_recoverable_and_original_boundary_route_remains(self):
        task = macro_task()
        for error in ['provider timeout', 'QA failed', '']:
            task['error'] = error
            with self.subTest(error=error), self.assertRaises(ValueError):
                local_analysis_scope(task, 1)
        task['error'] = BOUNDARY_ERROR
        self.assertEqual(local_analysis_scope(task, 1), 'source_boundary_conflict')


if __name__ == '__main__':
    unittest.main()
