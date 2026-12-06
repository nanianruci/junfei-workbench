import copy
import unittest
from unittest.mock import patch

import image_engine_gallery as gallery
import source_truth_refresh as refresh
from image_engine_suite_revision import digest
from source_main_measurement import FLAGS


class SourceTruthRefreshTests(unittest.TestCase):
    def setUp(self):
        self.old={'id':'p','sku':'parent','name':'coat','masterColor':'Khaki','sourceUrl':'https://detail.1688.com/offer/123.html',
            'supplierColorReferences':[{'url':'old-khaki','sha256':'old-k','color':'Khaki'},
                                      {'url':'old-caramel','sha256':'old-c','color':'Caramel'}],
            'assetColorBindings':{'old-khaki':'Khaki','old-caramel':'Caramel'},
            'sourceImport':{'amazon':{'listingEligibleVariants':[{'sku':'child-S'}]}},
            'supplierVariantCoverage':{'productId':'p','sourceUrl':'https://detail.1688.com/offer/123.html',
                'checkedAt':'old','evidence':'old-file','supplierObservedColors':['Caramel'],
                'supplierObservedSizes':['S'],'supplierObservedVariants':[{'color':'Caramel','size':'S',
                    'supplierColor':'焦糖','supplierSize':'S','stock':100,'unitPriceCny':'68','packageWeightG':730,'observedAt':'old'}]}}
        self.expected=digest(gallery.product_truth(self.old))
        self.current=copy.deepcopy(self.old)
        self.current['supplierVariantCoverageHistory']=[copy.deepcopy(self.old['supplierVariantCoverage'])]
        self.current['supplierVariantCoverage'].update(checkedAt='new',evidence='new-file')
        self.current['supplierVariantCoverage']['supplierObservedVariants'][0].update(stock=91,observedAt='new')
        self.new={'url':'new-original','sha256':'new-original-sha','color':'Caramel','sourceProofTaskId':'native-task',
                  'sourceSupplierUrl':self.old['sourceUrl']}
        self.current['supplierColorReferences'].append(self.new)
        self.current['assetColorBindings']['new-original']='Caramel'
        response={**dict.fromkeys(FLAGS,True),'issues':[],'observations':'Complete same original coat.'}
        self.task={'id':'native-task','productId':'p','status':'completed','request':{'count':1},'results':[{
            'productionMethod':'verified-source-pixel-main-v1','raw':'new-original','rawSha256':'new-original-sha',
            'sourcePixelMainProof':{'imageSha256':'delivered-sha','response':response},
            'review':{'blocking':False,'issues':[],**dict.fromkeys(('identityPreserved','sourceStructureMatched',
                'patternPlacementMatched','sourceColourMatched'),True)}}]}
        class Engine:
            get=staticmethod(lambda task_id:self.task)
        self.engine=Engine()
        self.ready=patch('supplier_variants.production_readiness',return_value={'ready':True})
        self.verify=patch('image_engine_source_main.verify_result',return_value={'verified':True})
        self.ready.start();self.verified=self.verify.start()
        self.addCleanup(self.ready.stop);self.addCleanup(self.verify.stop)

    def test_exact_old_hash_and_new_proof_are_bound_without_mutating_original_or_product(self):
        before=copy.deepcopy(self.current)
        proof=refresh.reconcile(self.expected,self.current,self.engine)
        self.assertEqual(proof['originalProductTruthSha256'],self.expected)
        self.assertEqual(proof['currentProductTruthSha256'],digest(gallery.product_truth(self.current)))
        self.assertEqual(proof['addedVerifiedNonMasterReferences'][0]['taskId'],'native-task')
        self.assertEqual(self.current,before);self.verified.assert_called_once()

    def test_unchanged_original_needs_no_refresh(self):
        self.assertIsNone(refresh.reconcile(self.expected,self.old,self.engine))
        self.verified.assert_not_called()

    def test_material_size_or_child_sku_changes_cannot_reconstruct_old_hash(self):
        for field in ('material','supplierSizeEvidence','sourceImport'):
            current=copy.deepcopy(self.current)
            current[field]={'changed':'fact'}
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'重建'):
                refresh.reconcile(self.expected,current,self.engine)

    def test_price_weight_and_out_of_stock_changes_are_not_inventory_refresh(self):
        for field,value in [('unitPriceCny','69'),('packageWeightG',731),('stock',0)]:
            current=copy.deepcopy(self.current)
            current['supplierVariantCoverage']['supplierObservedVariants'][0][field]=value
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'重建'):
                refresh.reconcile(self.expected,current,self.engine)

    def test_master_reference_or_existing_reference_edit_stays_blocked(self):
        current=copy.deepcopy(self.current);current['supplierColorReferences'][-1]['color']='Khaki'
        current['assetColorBindings']['new-original']='Khaki'
        with self.assertRaisesRegex(ValueError,'母版'):
            refresh.reconcile(self.expected,current,self.engine)
        current=copy.deepcopy(self.current);current['supplierColorReferences'][0]['sha256']='replacement'
        with self.assertRaisesRegex(ValueError,'重建'):
            refresh.reconcile(self.expected,current,self.engine)

    def test_failed_independent_source_or_wrong_product_cannot_add_reference(self):
        self.task['results'][0]['review']['sourceColourMatched']=False
        with self.assertRaisesRegex(ValueError,'完整保真'):
            refresh.reconcile(self.expected,self.current,self.engine)
        self.task['results'][0]['review']['sourceColourMatched']=True;self.task['productId']='other'
        with self.assertRaisesRegex(ValueError,'当前商品'):
            refresh.reconcile(self.expected,self.current,self.engine)

    def test_mismatched_frozen_hash_or_missing_original_history_stays_blocked(self):
        with self.assertRaisesRegex(ValueError,'重建'):
            refresh.reconcile('unrelated-hash',self.current,self.engine)
        self.current['supplierVariantCoverageHistory']=[]
        with self.assertRaisesRegex(ValueError,'重建'):
            refresh.reconcile(self.expected,self.current,self.engine)


if __name__=='__main__':unittest.main()
