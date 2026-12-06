import unittest
import source_main_foreground_context as context
import source_main_cutout as cutout

class SoldSetScope(unittest.TestCase):
 def test_measurement_category_does_not_narrow_sold_set(self):
  task={'request':{'compositionGarmentKind':'set','fidelityPolicy':{'garmentKind':'lower'}}}
  scope=context.target_scope(task)
  self.assertEqual(scope['measurementKind'],'lower')
  self.assertEqual(scope['soldComponents'],['top','trousers'])
  self.assertIn('BOTH complete source-visible top and trouser legs/hems',context.instruction(scope))
 def test_source_set_needs_actual_complete_both_components_review(self):
  review={**{k:True for k in cutout.FLAGS},'issues':[],'observations':'Actual original and white composite inspected','garmentBox':[.1,.1,.9,.9]}
  self.assertTrue(cutout.verified(review))
  self.assertFalse(cutout.verified(review,target_scope={'version':'source-sold-top-and-trousers-scope-v1'}))
  review['setTopAndTrousersBoxComplete']=True
  self.assertTrue(cutout.verified(review,target_scope={'version':'source-sold-top-and-trousers-scope-v1'}))
 def test_normal_single_garment_contract_is_unchanged(self):
  self.assertIsNone(context.target_scope({'request':{'fidelityPolicy':{'garmentKind':'lower'}}}))
  self.assertNotIn('setTopAndTrousersBoxComplete',context.instruction())
