import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import listing_supplier_scope_continuation as module


class SupplierScopeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.url='https://detail.1688.com/offer/123.html';row={'supplierColor':'Beige','supplierSize':'S','stock':490,'unitPriceCny':'33'}
        observed={'productId':'p','sourceUrl':self.url,'observations':[{'rows':[{**row,'unitPriceCny':33}]}]}
        (self.root/'source.json').write_text(json.dumps(observed))
        raw=b'actual chart image bytes';sha=hashlib.sha256(raw).hexdigest();(self.root/'current-source-size-chart.jpg').write_bytes(raw)
        (self.root/'DOM.json').write_text(json.dumps({'images':[{'url':'https://actual.example/chart.jpg'}]}))
        (self.root/'proof.json').write_text(json.dumps({'sha256':sha,'sourcePage':self.url,'observedURL':'https://actual.example/chart.jpg','DOMObservation':str(self.root/'DOM.json')}))
        self.old={'id':'p','sku':'original','sourceUrl':self.url,'material':'Polyester','packageContents':'1 top','supplierColorReferences':[{'sha256':'a'*64}]}
        self.product={**copy.deepcopy(self.old),'cat':'服装','sourceImport':{'supplier':{'url':self.url}},'sourceFactRefreshHistory':[{'oldRetained':True}],
            'supplierVariantCoverage':{'evidence':str(self.root/'source.json'),'supplierObservedVariants':[row]},
            'supplierSizeEvidence':{'sha256':sha,'currentSourceRecheck':{'downloadProof':str(self.root/'proof.json')}}}
        self.job={'productId':'p','inputSnapshot':{'product':copy.deepcopy(self.old)}}
        p=patch.object(module.supplier_variants,'production_readiness',return_value={'ready':True});p.start();self.addCleanup(p.stop)

    def test_source_completion_preserves_original_task_facts_and_binds_actual_files(self):
        before=copy.deepcopy(self.job);proof=module.source_scope(self.job,self.product)
        self.assertTrue(proof['supplierScopeReady']);self.assertEqual(self.job,before);self.assertEqual(proof['sizeChartSHA256'],self.product['supplierSizeEvidence']['sha256'])

    def test_changed_material_source_or_old_photo_is_not_an_additive_scope(self):
        for key,value in [('material','Cotton'),('sourceUrl','https://other.example'),('supplierColorReferences',[{'sha256':'b'*64}])]:
            with self.assertRaises(ValueError):module.source_scope(self.job,{**self.product,key:value})

    def test_hidden_or_invented_supplier_combination_cannot_be_reconciled(self):
        product=copy.deepcopy(self.product);product['supplierVariantCoverage']['supplierObservedVariants'].append({'supplierColor':'Black','supplierSize':'M','stock':490,'unitPriceCny':'33'})
        with self.assertRaises(ValueError):module.source_scope(self.job,product)

    def test_changed_chart_or_stock_receipt_is_rejected_before_any_model_call(self):
        (self.root/'current-source-size-chart.jpg').write_bytes(b'changed')
        with self.assertRaises(ValueError):module.source_scope(self.job,self.product)
        (self.root/'current-source-size-chart.jpg').write_bytes(b'actual chart image bytes')
        product=copy.deepcopy(self.product);product['supplierVariantCoverage']['supplierObservedVariants'][0]['stock']=500
        with self.assertRaises(ValueError):module.source_scope(self.job,product)


if __name__=='__main__':unittest.main()
