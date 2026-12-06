import copy
import hashlib
import json
import unittest
import publication_quarter_zip_sweatshirt as module


class QuarterZipFactsTest(unittest.TestCase):
    def fixture(self):
        url = 'https://detail.1688.com/offer/123456.html'
        supplier = {'url': url, 'title': '男士立领拉链套头卫衣', 'retrievedAt': '2026-12-05T09:00:00Z',
            'attributes': {'货号': 'C448', '领型': '立领', '版型': '修身型', '款式': '套头',
                           '袖长': '长袖', '主面料成分': '聚酯纤维（涤纶）'}}
        product = {'id': 'p', 'cat': '服装', 'targetAudience': 'Men', 'sourceUrl': url,
                   'sourceImport': {'supplier': supplier}}
        source = {'productId': 'p', 'goods': {'sourceUrl': url, 'title': "Men's Quarter-Zip Pullover",
            'description': 'Material: Polyester-based ribbed fabric\nStyle: Stand-collar quarter-zip pullover'},
            'publicationFacts': {'supplierModelNumber': 'C448'}}
        self.bind(source, supplier)
        schema = {'country_code': 'US', 'locale': 'en_US', 'product_type_name': 'SWEATSHIRT', 'hash': 'actual'}
        return product, source, schema

    def bind(self, source, supplier):
        digest = hashlib.sha256(json.dumps({k: supplier[k] for k in ('url', 'title', 'attributes')},
            ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        source['publicationFacts']['boundSupplierSource'] = {'source': 'bound_supplier_source',
            'sourceUrl': supplier['url'], 'sourceFactsSha256': digest}

    def test_exact_bound_fit_is_slim_and_original_inputs_unchanged(self):
        p, s, schema = self.fixture(); before = copy.deepcopy((p, s))
        e = module.derive(p, s, schema)
        self.assertEqual(e['fit'], {'field': '版型', 'raw': '修身型', 'value': 'Slim'})
        self.assertEqual(e['neck']['value'], 'Collared Neck')
        self.assertIs(e['batteriesRequired']['value'], False)
        self.assertIs(e['batteriesRequired']['supplierVerified'], False)
        self.assertEqual((p, s), before)

    def test_changed_source_hash_foreign_product_or_unknown_fit_are_rejected(self):
        for change in ('hash', 'product', 'fit'):
            p, s, schema = self.fixture()
            if change == 'hash': s['publicationFacts']['boundSupplierSource']['sourceFactsSha256'] = '0'*64
            elif change == 'product': p['id'] = 'other'
            else:
                p['sourceImport']['supplier']['attributes']['版型'] = '未知'
                self.bind(s, p['sourceImport']['supplier'])
            with self.subTest(change=change), self.assertRaises(ValueError): module.derive(p, s, schema)

    def test_powered_garment_cannot_get_false_battery_declaration(self):
        p, s, schema = self.fixture();p['sourceImport']['supplier']['title'] += '电加热'
        self.bind(s, p['sourceImport']['supplier'])
        with self.assertRaises(ValueError): module.derive(p, s, schema)

    def test_other_sweatshirt_paths_remain_available(self):
        p, s, schema = self.fixture();s['goods']['description'] = 'Style: Hooded pullover'
        self.assertIsNone(module.derive(p, s, schema))


if __name__ == '__main__': unittest.main()
