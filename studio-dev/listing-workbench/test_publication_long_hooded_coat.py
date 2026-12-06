import copy,unittest
from publication_long_hooded_coat import derive,digest

def fixture():
    url='https://detail.1688.com/offer/123.html'
    attrs={'门襟':'拉链','是否连帽':'连帽','衣长':'长款(80cm＜衣长≤100cm)','版型':'宽松型','材质成分':'聚酯纤维（涤纶）:100%','里料成分':'聚酯纤维（涤纶）','里料成分含量':'100（%）'}
    supplier={'url':url,'title':'跨境欧美男秋冬连帽宽松风衣','attributes':attrs,'retrievedAt':'2026-12-01T12:00:00Z'}
    rows=[['S','82','108','48','63'],['M','84','114','49','64'],['L','86','120','50','65'],['XL','88','126','51','66'],['XXL','90','132','52','67']]
    p={'id':'coat','cat':'服装','sourceUrl':url,'targetAudience':'Adult men','sourceImport':{'supplier':supplier},'supplierSizeEvidence':{'sourceUrl':url,'sourceKind':'supplier','units':'CM','sha256':'a'*64,'columns':['Size','Length','Bust','Shoulder','Sleeve'],'rows':rows}}
    description='Material: 100% Polyester; lining 100% Polyester\nStyle: Long hooded coat with drawstrings, a full-length front zipper, side-seam inset pockets, gray pile lining, narrow plain sleeve ends and no belt. Relaxed fit for adult men.\nGarment measurements: (cm; Size / Length / Bust / Shoulder / Sleeve) '+ '; '.join(' / '.join(r)for r in rows)
    s={'productId':'coat','goods':{'sourceUrl':url,'title':"Men's Long Hooded Faux Suede Coat",'description':description},'goodsItems':[{'size':r[0]}for r in rows], 'publicationFacts':{'boundSupplierSource':{'source':'bound_supplier_source','sourceUrl':url,'retrievedAt':supplier['retrievedAt'],'sourceFactsSha256':digest({k:supplier[k]for k in ['url','title','attributes']})},'waterResistanceLevelSource':{'basis':{'classification':'ordinary_apparel'}}}}
    return p,s

class LongCoatFactsTest(unittest.TestCase):
    def test_source_bound_facts_keep_measurement_inference_separate(self):
        p,s=fixture();before=copy.deepcopy((p,s));e=derive(p,s)
        self.assertEqual(e['wearer']['department'],'Mens');self.assertEqual(e['supplierAttributes']['门襟'],'拉链')
        self.assertFalse(e['sleeve']['supplierVerified']);self.assertFalse(e['dangerousGoods']['supplierVerified'])
        self.assertEqual(e['sleeve']['length'],'long_sleeve');self.assertEqual((p,s),before)

    def test_foreign_source_hash_facts_size_or_frozen_copy_are_rejected(self):
        edits=[lambda p,s:p.update(id='other'),lambda p,s:p.update(sourceUrl='other'),lambda p,s:p.update(targetAudience='Women'),
          lambda p,s:p['sourceImport']['supplier']['attributes'].update(门襟='纽扣'),
          lambda p,s:p['sourceImport']['supplier'].update(retrievedAt='2026-12-01'),
          lambda p,s:p['supplierSizeEvidence']['rows'][0].__setitem__(4,'33'),
          lambda p,s:p['supplierSizeEvidence'].update(sourceUrl='other'),
          lambda p,s:s['goods'].update(description=s['goods']['description'].replace('full-length','half-length')),
          lambda p,s:s['publicationFacts']['boundSupplierSource'].update(sourceFactsSha256='b'*64),
          lambda p,s:s['goodsItems'].pop()]
        for edit in edits:
            p,s=fixture();edit(p,s)
            with self.subTest(edit=edit),self.assertRaises(ValueError):derive(p,s)

if __name__=='__main__':unittest.main()
