import copy,hashlib,json,unittest
from publication_womens_half_zip import derive


class WomensHalfZipTests(unittest.TestCase):
    def fixture(self):
        url='https://detail.1688.com/offer/123.html';attrs={'货号':'original','领型':'立领','版型':'宽松型','袖长':'长袖','门襟':'套头','款式':'拉链式','是否带帽子':'否','材质成分':'涤纶（聚酯纤维）:100%'}
        supplier={'url':url,'title':'原货源普通女士上衣','attributes':attrs,'retrievedAt':'actual source time'}
        sha=hashlib.sha256(json.dumps({k:supplier[k]for k in ['url','title','attributes']},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        product={'id':'p','cat':'服装','targetAudience':'Women','sourceUrl':url,'sourceImport':{'supplier':supplier}}
        source={'productId':'p','goods':{'sourceUrl':url,'title':"Women's Half-Zip Pullover",'description':'Style: Stand-collar half-zip long-sleeve pullover\nMaterial: 100% polyester'},'publicationFacts':{'supplierModelNumber':'original','boundSupplierSource':{'source':'bound_supplier_source','sourceUrl':url,'sourceFactsSha256':sha},'waterResistanceLevelSource':{'basis':{'classification':'ordinary_apparel'}}}}
        schema={'country_code':'US','locale':'en_US','product_type_name':'SWEATSHIRT','hash':'realhash'}
        return product,source,schema

    def test_only_factual_collar_fit_and_inferred_nonpowered_classification(self):
        p,s,m=self.fixture();e=derive(p,s,m);self.assertEqual(e['neck']['value'],'Collared Neck');self.assertEqual(e['fit']['value'],'Loose')
        self.assertFalse(e['dangerousGoods']['supplierVerified']);self.assertFalse(e['humanReviewed']);self.assertNotIn('weave',e)

    def test_changed_source_gender_material_or_actual_market_is_rejected(self):
        for kind in ['gender','source','material','market','hood']:
            p,s,m=self.fixture()
            if kind=='gender':p['targetAudience']='Men'
            if kind=='source':s['publicationFacts']['boundSupplierSource']['sourceFactsSha256']='bad'
            if kind=='material':p['sourceImport']['supplier']['attributes']['材质成分']='Cotton'
            if kind=='market':m['country_code']='GB'
            if kind=='hood':p['sourceImport']['supplier']['attributes']['是否带帽子']='是'
            with self.assertRaises(ValueError):derive(p,s,m)

    def test_other_original_sweatshirt_rules_are_untouched(self):
        p,s,m=self.fixture();s['goods']['description']='Style: Quarter-zip stand-collar pullover\nMaterial: Polyester'
        self.assertIsNone(derive(p,s,m))


if __name__=='__main__':unittest.main()
