import copy
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import listing_measurement_source_correction as correction


class MeasurementSourceCorrectionTest(unittest.TestCase):
    def setUp(self):
        chart = {'columns': ['Size', 'Length', 'Bust'], 'rows': [['M', '62', '84'], ['L', '64', '86']],
                 'units': 'cm', 'sourceKind': 'supplier', 'sourcePage': 'https://supplier/1',
                 'sourceUrl': 'https://supplier/1', 'sourceImage': '/uploads/123abc.jpg', 'sha256': 'a' * 64}
        self.prior = {'id': 'P', 'sourceUrl': 'https://supplier/1', 'sizeNames': 'M,L',
                      'dimensions': '未提供衣长、胸围等实测尺寸，请勿推断。', 'supplierSizeEvidence': chart,
                      'productionReview': {'publishReady': False, 'remainingIssue': 'old'}, 'material': 'Polyester'}
        self.product = copy.deepcopy(self.prior)
        self.product['dimensions'] = correction.dimensions(chart)
        self.product['sourceFactCorrections'] = {'garmentMeasurements': {
            'previousJobId': 'old-job', 'sourceUrl': self.prior['sourceUrl'],
            'sourceImage': chart['sourceImage'], 'sourceSha256': chart['sha256'],
            'tableSha256': correction.table_digest(chart), 'previousDimensions': self.prior['dimensions'],
            'correctedDimensions': self.product['dimensions'], 'userInstruction': '没通过就返工，通过就可以发布。'}}
        self.job = {'id': 'old-job', 'productId': 'P', 'market': 'US', 'inputDigest': 'original-input',
                    'inputSnapshot': {'product': self.prior, 'copy': {'title': 'old'}, 'review': {'images': False}}}
        self.state = {'products': [self.product], 'copy': {'title': 'old'}, 'review': {'images': False}}
        self.jobs = SimpleNamespace(product_for=lambda state, _: state['products'][0],
                                    input_snapshot=lambda state, product, _: {
                                        'product': product, 'copy': state['copy'], 'review': state['review']})

    def verify(self):
        with patch('image_engine.asset', return_value=(None, 'a' * 64)):
            return correction.verify(self.job, self.state, self.jobs)

    def test_genuine_stale_fact_correction_keeps_original_task_and_chart(self):
        original = copy.deepcopy(self.job)
        self.assertEqual(self.verify()['previousJobId'], 'old-job')
        self.assertEqual(self.job, original)

    def test_cannot_retry_unchanged_facts_or_invent_new_measurement(self):
        for value in [self.prior['dimensions'], self.product['dimensions'] + ' Stretch fit.']:
            self.product['dimensions'] = value
            with self.assertRaises(ValueError):
                self.verify()

    def test_changed_table_or_source_photo_and_incomplete_size_coverage_block(self):
        for mutate in [lambda p: p['supplierSizeEvidence']['rows'][0].__setitem__(1, '99'),
                       lambda p: p['supplierSizeEvidence'].__setitem__('sourceImage', '/uploads/other.jpg'),
                       lambda p: p.__setitem__('sizeNames', 'M,L,XL')]:
            original = copy.deepcopy(self.product)
            mutate(self.product)
            with self.assertRaises(ValueError):
                self.verify()
            self.product.clear(); self.product.update(original)

    def test_cannot_change_commerce_material_copy_or_quality_approval(self):
        for key, value in [('material', 'Cotton'), ('price', '9'),
                           ('productionReview', {'publishReady': True})]:
            original = copy.deepcopy(self.product)
            self.product[key] = value
            with self.assertRaises(ValueError):
                self.verify()
            self.product.clear(); self.product.update(original)
        self.state['copy']['title'] = 'Changed copy'
        with self.assertRaises(ValueError):
            self.verify()

    def test_changed_photo_bytes_and_repeated_correction_block(self):
        with patch('image_engine.asset', return_value=(None, 'b' * 64)), self.assertRaises(ValueError):
            correction.verify(self.job, self.state, self.jobs)
        self.prior['sourceFactCorrections'] = copy.deepcopy(self.product['sourceFactCorrections'])
        with self.assertRaises(ValueError):
            self.verify()


if __name__ == '__main__':
    unittest.main()
