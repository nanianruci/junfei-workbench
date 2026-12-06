import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import app_paths,publication_unspecified_sweatshirt_weave as module


class UnspecifiedWeaveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);root=Path(self.temp.name);data=root/'artifacts/pilot/data';data.mkdir(parents=True)
        folder=root/'artifacts/evidence';folder.mkdir();self.url='https://detail.1688.com/offer/123.html'
        self.file=folder/'current-full-source-detail.json';self.file.write_text(json.dumps({'url':self.url,'text':'100% Polyester ordinary source top'}))
        supplier={'url':self.url,'title':'女士立领拉链上衣','attributes':{'货号':'source','材质成分':'100%涤纶'}}
        sha=hashlib.sha256(json.dumps(supplier,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        self.product={'id':'p','cat':'服装','targetAudience':'Women','sourceUrl':self.url,'sourceImport':{'supplier':supplier},'supplierSizeEvidence':{'currentSourceRecheck':{'downloadProof':str(folder/'proof.json')}}}
        self.source={'productId':'p','goods':{'sourceUrl':self.url,'description':'Material: 100% polyester'},'publicationFacts':{'supplierModelNumber':'source','boundSupplierSource':{'source':'bound_supplier_source','sourceUrl':self.url,'sourceFactsSha256':sha}},'usPreparation':{'sweatshirtFacts':{'source':'bound_supplier_womens_half_zip_sweatshirt','productId':'p','sourceUrl':self.url,'supplierModel':'source','sourceFactsSha256':sha}}}
        self.schema={'country_code':'GB','locale':'en_GB','product_type_name':'SWEATSHIRT','hash':'native','schema_content':{'properties':{'weave_type':{'items':{'properties':{'value':{'type':'string','anyOf':[{'type':'string'},{'enum':['Plain']}],'minLength':1,'maxLength':260}}}}}}}
        patcher=patch.object(app_paths,'DATA',data);patcher.start();self.addCleanup(patcher.stop)

    def test_actual_missing_information_remains_explicitly_unknown(self):
        e=module.derive(self.product,self.source,self.schema);self.assertEqual(e['value'],'Not specified');self.assertFalse(e['supplierVerified']);self.assertFalse(e['actualWeaveKnown']);self.assertTrue(e['declarationOnly'])

    def test_known_weave_in_current_source_or_defaults_is_not_overwritten(self):
        self.file.write_text(json.dumps({'url':self.url,'text':'针织'}))
        with self.assertRaises(ValueError):module.derive(self.product,self.source,self.schema)
        self.file.write_text(json.dumps({'url':self.url,'text':'100% Polyester'}))
        p=copy.deepcopy(self.product);p['publicationAttributeDefaults']={'ukSweatshirtWeave':{'value':'Knit'}}
        with self.assertRaises(ValueError):module.derive(p,self.source,self.schema)

    def test_enum_only_or_wrong_market_or_different_source_is_rejected(self):
        for kind in ['enum','market','source']:
            s=copy.deepcopy(self.schema);source=copy.deepcopy(self.source)
            if kind=='enum':s['schema_content']['properties']['weave_type']['items']['properties']['value']['enum']=['Knit']
            if kind=='market':s['country_code']='US'
            if kind=='source':source['publicationFacts']['boundSupplierSource']['sourceFactsSha256']='bad'
            with self.assertRaises(ValueError):module.derive(self.product,source,s)


if __name__=='__main__':unittest.main()
