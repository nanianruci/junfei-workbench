import copy
import unittest
from amazon_variation_family import assess


class FamilyVerificationTests(unittest.TestCase):
    def setUp(self):
        self.expected = {'storeId': 'isolated-store', 'seller': 'Test Seller',
                         'marketplace': 'UK', 'parentSku': 'original-parent',
                         'children': [{'sku': 'original-blue-s', 'asin': 'B000000001'},
                                      {'sku': 'original-blue-m', 'asin': 'B000000002'}]}
        self.observed = {'source': 'ziniao_cli_amazon_inventory',
                         'url': 'https://sellercentral.amazon.co.uk/myinventory/inventory',
                         'selectedHeader': 'Test Seller\n英国', 'storeId': 'isolated-store',
                         'observedAt': '2026-12-05T08:00:00Z',
                         'relationshipEvidence': 'expanded_variation_family',
                         'parentSku': 'original-parent', 'parentAsin': 'B000000099',
                         'children': [{**c, 'parentSku': 'original-parent',
                                       'parentAsin': 'B000000099'}
                                      for c in self.expected['children']]}

    def test_complete_real_family_preserves_all_original_identities(self):
        result = assess(self.expected, self.observed)
        self.assertTrue(result['verified'])
        self.assertEqual(result['verifiedChildCount'], 2)

    def test_same_count_with_replaced_asin_is_not_success(self):
        self.observed['children'][0]['asin'] = 'B000000003'
        result = assess(self.expected, self.observed)
        self.assertFalse(result['verified'])
        self.assertIn('ORIGINAL_CHILD_ASIN_CHANGED', [i['code'] for i in result['issues']])

    def test_erp_container_or_matching_prefix_is_not_family_evidence(self):
        for source in ('erp_publishing', 'sku_prefix_search'):
            observed = copy.deepcopy(self.observed)
            observed['source'] = source
            observed['relationshipEvidence'] = 'matching_sku_prefix'
            self.assertFalse(assess(self.expected, observed)['verified'])

    def test_one_missing_child_or_foreign_parent_cannot_pass(self):
        observed = copy.deepcopy(self.observed)
        observed['children'].pop()
        self.assertFalse(assess(self.expected, observed)['verified'])
        observed = copy.deepcopy(self.observed)
        observed['children'][0]['parentAsin'] = 'B000000088'
        self.assertFalse(assess(self.expected, observed)['verified'])

    def test_wrong_store_or_market_cannot_pass(self):
        for field, value in [('storeId', 'different-store'),
                             ('selectedHeader', 'Test Seller 美国'),
                             ('url', 'https://sellercentral.amazon.com/myinventory/inventory')]:
            observed = copy.deepcopy(self.observed)
            observed[field] = value
            self.assertFalse(assess(self.expected, observed)['verified'])

    def test_standalone_online_children_are_repair_needed_not_success(self):
        observed = copy.deepcopy(self.observed)
        observed.update(parentSku=None, parentAsin=None, children=[],
                        relationshipEvidence='standalone_inventory_rows',
                        inventoryCoverage='complete', standaloneOriginalChildren=True)
        result = assess(self.expected, observed)
        self.assertEqual(result['status'], 'needs_relationship_repair')
        self.assertFalse(result['verified'])


if __name__ == '__main__':
    unittest.main()
