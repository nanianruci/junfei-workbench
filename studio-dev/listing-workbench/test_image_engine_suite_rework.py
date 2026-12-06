import copy
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from image_engine_suite_rework import ORDER, SIZE_HEADER_ERROR, execute, plan_scope
from image_engine_suite_revision import digest
from size_chart_layouts import measurement_table
from size_measurement_notes import notes


def fixture():
    rows = []
    for slot, kind in enumerate(ORDER[:6]):
        failed = slot in (1, 2, 5)
        rows.append({'index': slot, 'image': 'original-' + str(slot), 'aspectValid': True,
                     'providerJobId': 'provider-' + str(slot), 'automaticAttempt': 2 if failed else 1,
                     'references': ['source', 'template'],
                     'review': {'blocking': failed, 'identityPreserved': True, 'issues': ['actual defect'] if failed else []},
                     'shot': {'index': slot, 'apparelKind': kind, 'sourceIndex': 0,
                              'officialTemplate': {'id': 'T', 'url': 'template', 'sha256': 'sha',
                                                   'prompt': 'original template', 'promptSha256': 'prompt-sha'}}})
    return {'id': 'old', 'status': 'failed', 'error': SIZE_HEADER_ERROR,
            'request': {'mode': 'suite', 'count': 7, 'references': ['source'], 'lifestyleModelPolicy': 'same-model',
                        'apparelSuite': {'sizeChart': {}}},
            'results': rows, 'plan': {'shots': [row['shot'] for row in rows] + [{'apparelKind': 'size', 'sourceIndex': 0}]},
            'attempts': [copy.deepcopy(rows[slot]) for slot in (1, 2, 5)],
            'automaticCorrections': [{'slot': slot} for slot in (1, 2, 5)]}


class SuiteReworkTests(unittest.TestCase):
    def test_failed_slots_are_exact_and_passed_photos_are_not_reworked(self):
        task = fixture()
        self.assertTrue(plan_scope(task, [1, 2, 5])['renderMissingSize'])
        for slots in [[1, 2], [0, 1, 2, 5], [1, 2, 3, 5], [5, 2, 1]]:
            with self.subTest(slots=slots), self.assertRaises(ValueError):
                plan_scope(task, slots)

    def test_unknown_or_incomplete_failure_does_not_grant_more_images(self):
        for key, value in [('status', 'generating'), ('error', 'provider timeout')]:
            task = fixture();task[key] = value
            with self.assertRaises(ValueError):
                plan_scope(task, [1, 2, 5])
        task = fixture();task['automaticCorrections'].pop()
        with self.assertRaises(ValueError):
            plan_scope(task, [1, 2, 5])

    def test_returned_failure_stays_failed_and_original_pixels_counts_survive(self):
        task = fixture();scope = plan_scope(task, [1, 2, 5]);scope.update(
            originalResults=copy.deepcopy(task['results']), originalAutomaticCorrections=copy.deepcopy(task['automaticCorrections']),
            compiled={str(slot): {'prompt': 'original template', 'references': ['source', 'template']} for slot in (1, 2, 5)}, intents={})
        task['explicitSuiteRework'] = scope
        calls = []
        def paid(task, prompt, refs, *, scope, result_index):
            calls.append(result_index)
            return {'index': result_index, 'image': 'new-' + str(result_index), 'aspectValid': True}
        def review(task, row, source):
            row['review'] = {'blocking': row['index'] == 2, 'identityPreserved': True,
                             'issues': ['still wrong'] if row['index'] == 2 else []}
        engine = SimpleNamespace(save=lambda task: None, asset=lambda url: (None, 'sha'), paid_image=paid, review=review,
                                 json_model=None, cache=lambda image: {})
        with patch('shared_size_chart.render_candidate', return_value={'index': 6, 'image': 'size', 'aspectValid': True}), patch(
                'consistent_lifestyle.review_set', return_value={'blocking': False, 'issues': []}):
            execute(task, engine)
        self.assertEqual(calls, [1, 2, 5]);self.assertEqual(task['status'], 'needs_revision')
        self.assertEqual(task['automaticCorrections'], scope['originalAutomaticCorrections'])
        for slot in (0, 3, 4):
            self.assertEqual(task['results'][slot], scope['originalResults'][slot])
        with self.assertRaises(ValueError):
            execute(task, engine)

    def test_long_measurement_header_keeps_every_word_and_source_values(self):
        chart = {'columns': ['Size', 'Length', 'Bust', 'Waist', 'Shoulder (supplier label)'],
                 'rows': [['M', '62', '84', '86', '7']], 'units': 'cm'}
        raw, layout = measurement_table(chart)
        self.assertTrue(raw.startswith(b'\x89PNG'))
        self.assertEqual(' '.join(layout['wrappedHeaderLines']['4']), chart['columns'][4])
        self.assertEqual(layout['chartRows'], chart['rows'])
        evidence = {'notes': "Supplier's shoulder column is reproduced as provided; its measurement span is unspecified."}
        self.assertIn('Shoulder: supplier label; measurement span unspecified.', notes({**chart, 'sourceEvidence': evidence}))


if __name__ == '__main__':
    unittest.main()
