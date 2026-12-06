import copy,hashlib,json,tempfile,unittest
from pathlib import Path
import publication_poncho_outfit_facts as module


class PonchoFactsTests(unittest.TestCase):
    def fixture(self):
        url='https://detail.1688.com/offer/123.html';attrs={'套装件数':'2件','袖型':'无袖','适用场景':'休闲','裤型':'阔腿直筒裤','上衣款式':'毛针织衫','货号':'J148'}
        supplier={'url':url,'title':'女士斗篷上衣阔腿裤套装','attributes':attrs}
        sha=hashlib.sha256(json.dumps(supplier,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        product={'id':'p','cat':'服装','sourceUrl':url,'sourceImport':{'supplier':supplier},
            'packageContentsEvidence':{'quantity':2,'sourceUrl':url,'components':['1件斗篷上衣','1条阔腿裤']}}
        source={'accountId':1,'productId':'p','jobId':'job','sha256':'snapshot','goods':{'sourceUrl':url,
            'description':"Women's Cowl Poncho Top and Wide-Leg Pants\nMaterial: 95% polyester, 5% elastane"},
            'publicationFacts':{'boundSupplierSource':{'sourceUrl':url,'sourceFactsSha256':sha},'supplierModelNumber':'J148','supplierModelNumberEvidence':{'sourceUrl':url}}}
        return product,source

    def test_truthful_unknown_closure_and_two_actual_components(self):
        p,s=self.fixture();e=module.derive(p,s,{'hash':'USschema'})
        self.assertEqual(e['closure'],'Not specified');self.assertEqual(e['components'],['Poncho Top','Pants'])
        self.assertEqual(e['sleeveLength'],'sleeveless');self.assertFalse(e['ordinaryUnpoweredTextile']['supplierVerified'])

    def test_changed_source_and_unverified_components_are_rejected(self):
        for mutate in [lambda p:p['sourceImport']['supplier']['attributes'].update(袖型='长袖'),
                       lambda p:p['packageContentsEvidence'].update(quantity=1)]:
            p,s=self.fixture();mutate(p)
            with self.assertRaises(ValueError):module.derive(p,s,{'hash':'USschema'})

    def test_original_failed_preview_is_archived_without_replacing_request(self):
        p,s=self.fixture();job={'id':'job','productId':'p','accountId':1};packet={'input':s};writes={}
        receipt={'accountId':1,'productId':'p','jobId':'job','snapshotSha256':'snapshot','phase':'us_preparation',
            'usPrepare':{'schemaObservation':{'hash':'USschema','country_code':'US','locale':'en_US','product_type_name':'COORDINATED_OUTFIT'},
                'schemaValidation':{'passed':False,'errors':[{'message':'Missing required property: closure, included_components, sleeve'}]}}}
        with tempfile.TemporaryDirectory()as tmp:
            folder=Path(tmp);(folder/'receipt.json').write_text(json.dumps(receipt),'utf8')
            module.append(1,job,folder,packet,p,lambda path,value:writes.update({str(path):copy.deepcopy(value)}))
        amendment=next(v for k,v in writes.items()if 'amendments'in k)
        self.assertEqual(amendment['previousInput'],packet);self.assertEqual(amendment['previousUsPreparation'],receipt['usPrepare'])
        self.assertNotIn('usPreparation',packet['input']);self.assertEqual(len(job['amendments']),1)

    def test_existing_save_or_other_error_never_consumes_another_save(self):
        p,s=self.fixture();job={'id':'job','productId':'p','accountId':1};receipt={'accountId':1,'productId':'p','jobId':'job','snapshotSha256':'snapshot','phase':'us_preparation',
            'usPrepare':{'saveIntendedAt':'old','schemaObservation':{'hash':'USschema','country_code':'US','locale':'en_US','product_type_name':'COORDINATED_OUTFIT'},
                'schemaValidation':{'passed':False,'errors':[{'message':'Missing required property: sleeve'}]}}}
        with tempfile.TemporaryDirectory()as tmp:
            folder=Path(tmp);(folder/'receipt.json').write_text(json.dumps(receipt),'utf8')
            with self.assertRaises(ValueError):module.append(1,job,folder,{'input':s},p,lambda *a:self.fail('must not write'))


if __name__=='__main__':unittest.main()
