import unittest
import numpy as np
from PIL import Image
from source_shadow_cloth import propose,corroborate,inspection


def fixture():
 rgb=np.full((128,128,3),160,'uint8');lab=np.full((128,128,3),[70,-3,-10],dtype='float32')
 primary=np.zeros((128,128),bool);primary[20:120,20:100]=True
 human=np.full((128,128),4,'uint8');human[30:50,70:78]=0;lab[30:50,70:78,0]=25
 e={'primary':primary,'human':human,'protected':np.zeros((128,128),bool),'sourceLab':lab}
 return Image.fromarray(rgb),e,{'foreground':[[65,40]],'background':[[5,5]]},Image.new('L',(128,128))


class SourceShadowTests(unittest.TestCase):
 def test_shadow_candidates_are_unverified_and_require_native_object_support(self):
  s,e,p,protected=fixture();rows,a=propose(s,e,p,protected)
  self.assertTrue(rows);self.assertFalse(a['certifiesSelection']);self.assertTrue(a['unverifiedHypothesis'])
  result,b=corroborate(Image.new('L',s.size),rows,protected,2048);self.assertEqual(result,[])
 def test_existing_hard_protection_never_changes_or_becomes_candidate(self):
  s,e,p,protected=fixture();protected.paste(255,(70,30,78,50));before=protected.tobytes()
  rows,a=propose(s,e,p,protected);self.assertEqual(rows,[]);self.assertEqual(before,protected.tobytes())
 def test_hair_and_limbs_are_never_shadow_candidates(self):
  for label in(2,12,13,14,15,16):
   s,e,p,protected=fixture();e['human'][30:50,70:78]=label
   self.assertEqual(propose(s,e,p,protected)[0],[])
 def test_colour_alone_cannot_add_outside_the_primary_garment(self):
  s,e,p,protected=fixture();e['primary'][30:50,70:78]=False
  self.assertEqual(propose(s,e,p,protected)[0],[])
 def test_negative_points_and_candidate_budget_are_retained(self):
  s,e,p,protected=fixture();p['background'].append([74,40])
  rows,a=propose(s,e,p,protected,maximum=5);self.assertLessEqual(len(rows),5)
  self.assertTrue(all((x-74)**2+(y-40)**2>49 for x,y in rows))
 def test_current_model_foreground_points_are_not_replaced_or_extended(self):
  import copy
  s,e,p,protected=fixture();before=copy.deepcopy(p);rows,a=propose(s,e,p,protected)
  accepted,b=corroborate(Image.new('L',s.size,255),rows,protected,2048)
  self.assertEqual(p,before);self.assertGreater(len(accepted),0);self.assertFalse(b['certifiesSelection'])
 def test_a_changed_native_proposal_cannot_certify_source_candidates(self):
  s,e,p,protected=fixture();rows,a=propose(s,e,p,protected)
  native=Image.new('L',s.size,255);protected.paste(255,(70,30,78,50))
  accepted,b=corroborate(native,rows,protected,2048);self.assertEqual(accepted,[]);self.assertEqual(b['hardProtectedPixelsAdded'],0)
 def test_enlarged_planner_crops_never_modify_source_or_mask(self):
  s,e,p,protected=fixture();before=s.tobytes();ctx,montage=inspection(s,e)
  self.assertIsNotNone(montage);self.assertTrue(ctx['regions']);self.assertFalse(ctx['modifiesMask']);self.assertFalse(ctx['certifiesSelection']);self.assertEqual(s.tobytes(),before)
