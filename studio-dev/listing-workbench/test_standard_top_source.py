import copy,unittest
import publication_apparel_source as module

class StandardTopSourceTests(unittest.TestCase):
 def facts(self,sizes=('S','M','L','XL')):
  url='https://detail.1688.com/offer/123456789.html';supplier={'url':url,'title':'女士方领罗纹长袖上衣修身基本款','retrievedAt':'2026-11-26T10:00:00Z',
   'attributes':{'衣长':'普通款(50cm<衣长≤65cm)','尺码':'S,M,L,XL,XXL'}}
  product={'cat':'服装','targetAudience':'Women','name':'方领上衣','style':'Square-neck fitted pullover top','sourceImport':{'amazon':{'listingEligibleVariants':[{'sku':'sku-'+s,'supplierSize':s,'listingEligible':True}for s in sizes]}}}
  return supplier,product
 def test_selected_s_to_xl_is_inferred_not_supplier_claim(self):
  supplier,product=self.facts();out={};module.supplement(out,product,supplier,True)
  self.assertEqual(out['specialSizeType'],'Standard');self.assertTrue(out['specialSizeTypeEvidence']['inferred'])
  self.assertEqual(out['specialSizeTypeEvidence']['source'],'inferred_workbench_classification')
  self.assertEqual(out['specialSizeTypeEvidence']['basis']['supplierAllSizes'],'S,M,L,XL,XXL')
 def test_other_identity_special_claim_missing_ordinary_evidence_and_uncovered_sizes_stop(self):
  for kind in ['other_source','plus','missing_length','uncovered','not_eligible','only_large']:
   supplier,product=self.facts();same=True
   if kind=='other_source':same=False
   if kind=='plus':supplier['title']+=' Plus Size'
   if kind=='missing_length':supplier['attributes'].pop('衣长')
   if kind=='uncovered':supplier['attributes']['尺码']='S,M,L'
   if kind=='not_eligible':product['sourceImport']['amazon']['listingEligibleVariants'][0]['listingEligible']=False
   if kind=='only_large':product['sourceImport']['amazon']['listingEligibleVariants']=[{'sku':'xl','supplierSize':'XL','listingEligible':True}]
   out={};module.supplement(out,product,supplier,same);self.assertNotIn('specialSizeType',out,kind)
 def test_existing_explicit_type_is_not_overridden(self):
  supplier,product=self.facts();out={'specialSizeType':'Petite'};module.supplement(out,product,supplier,True);self.assertEqual(out['specialSizeType'],'Petite')

if __name__=='__main__':unittest.main()
