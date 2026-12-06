import copy
import unittest
from amazon_variation_family_pages import assess_pages


class PaginatedFamilyTests(unittest.TestCase):
    def setUp(self):
        self.expected = {'storeId': 'test', 'seller': 'Seller', 'marketplace': 'US',
                         'parentSku': 'original', 'parentAsin': 'B000000099',
                         'children': [{'sku': f'original-{n}', 'asin': f'B{n:09d}'} for n in range(1, 31)]}
        self.pages = []
        for page in (1, 2):
            self.pages.append({'source': 'ziniao_cli_amazon_inventory', 'storeId': 'test',
                'selectedHeader': 'Seller\n美国', 'parentSku': 'original', 'parentAsin': 'B000000099',
                'url': f'https://sellercentral.amazon.com/myinventory/inventory/variations/original?page={page}&pageSize=25',
                'observedAt': '2026-12-05T09:00:00Z', 'relationshipEvidence': 'expanded_variation_family',
                'pagination': {'page': page, 'pageSize': 25, 'totalItems': 30},
                'children': [{**c, 'parentSku': 'original', 'parentAsin': 'B000000099'}
                             for c in self.expected['children'][(page-1)*25:page*25]]})

    def test_complete_actual_pages_pass(self):
        result = assess_pages(self.expected, self.pages)
        self.assertTrue(result['verified'])
        self.assertEqual(result['verifiedChildCount'], 30)
        self.assertEqual(result['sourceObservationCount'], 2)

    def test_partial_repeated_or_stale_rows_do_not_pass(self):
        for pages in ([self.pages[0]], [self.pages[0], self.pages[0]]):
            self.assertFalse(assess_pages(self.expected, pages)['verified'])
        pages = copy.deepcopy(self.pages);pages[1]['children'] = pages[0]['children'][:5]
        self.assertFalse(assess_pages(self.expected, pages)['verified'])

    def test_other_market_parent_or_changed_asin_blocks(self):
        for key, value in [('selectedHeader', 'Seller\n英国'), ('parentAsin', 'B000000088')]:
            pages = copy.deepcopy(self.pages);pages[1][key] = value
            self.assertFalse(assess_pages(self.expected, pages)['verified'])
        pages = copy.deepcopy(self.pages);pages[1]['children'][0]['asin'] = 'B000000098'
        self.assertFalse(assess_pages(self.expected, pages)['verified'])

    def test_page_count_or_url_cannot_substitute_for_real_rows(self):
        pages = copy.deepcopy(self.pages);pages[0]['pagination']['totalItems'] = 31
        self.assertFalse(assess_pages(self.expected, pages)['verified'])
        pages = copy.deepcopy(self.pages);pages[1]['url'] = pages[0]['url']
        self.assertFalse(assess_pages(self.expected, pages)['verified'])
        pages = copy.deepcopy(self.pages);pages[0]['children'].pop()
        self.assertFalse(assess_pages(self.expected, pages)['verified'])


if __name__ == '__main__':
    unittest.main()
