"""Seller policy updated 2026-11-26: all new models use their real parent SKU."""
import copy
import unittest
from publication_inputs import publication_facts


class SellerModelNameTest(unittest.TestCase):
    def fixture(self):
        return {'id':'isolated-product','sku':'REAL-PARENT-1','cat':'服装',
                'sourceUrl':'https://detail.1688.com/offer/123.html',
                'sourceImport':{'supplier':{'url':'https://detail.1688.com/offer/123.html',
                                          'attributes':{'货号':'厂家123'}}}}

    def test_global_policy_wins_while_supplier_provenance_is_preserved(self):
        p=self.fixture();before=copy.deepcopy(p);f=publication_facts(p)
        for key in ('modelName','modelNumber'):
            self.assertEqual(f[key],p['sku'])
            e=f[key+'Evidence']
            self.assertEqual(e['assignment'],'seller_parent_sku')
            self.assertEqual(e['productId'],p['id'])
            self.assertFalse(e['supplierVerified'])
            self.assertEqual(e['scope'],'all_new_publication_jobs')
        self.assertEqual(f['supplierModelNumber'],'厂家123')
        self.assertEqual(f['supplierModelNumberEvidence']['source'],'supplier_attribute')
        self.assertEqual(p,before)

    def test_applies_to_other_categories_and_missing_supplier_model(self):
        p=self.fixture();p['cat']='家居';p['sourceImport']['supplier']['attributes']={}
        f=publication_facts(p)
        self.assertEqual(f['modelName'],p['sku'])
        self.assertNotIn('supplierModelNumber',f)

    def test_legacy_local_default_does_not_override_new_global_policy(self):
        p=self.fixture();p['publicationAttributeDefaults']={'modelName':{'value':'OLD-OTHER-SKU','source':'old-setting'}}
        self.assertEqual(publication_facts(p)['modelName'],p['sku'])

    def test_missing_or_invalid_parent_sku_never_falls_back_to_manufacturer(self):
        p=self.fixture();del p['sku']
        self.assertNotIn('modelName',publication_facts(p))
        for sku in ('',' padded ','bad\nSKU','x'*121,True):
            p=self.fixture();p['sku']=sku
            with self.subTest(sku=sku),self.assertRaisesRegex(ValueError,'父SKU'):
                publication_facts(p)

    def test_frozen_evidence_is_not_changed_by_later_product_mutations(self):
        p=self.fixture();f=publication_facts(p);before=copy.deepcopy(f)
        p['sku']='CHANGED';p['sourceImport']['supplier']['attributes']['货号']='changed'
        self.assertEqual(f,before)


if __name__=='__main__':unittest.main()
