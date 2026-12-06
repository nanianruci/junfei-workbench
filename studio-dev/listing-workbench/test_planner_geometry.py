import copy,unittest
from planner_geometry import normalize_source_crop
class GeometryTests(unittest.TestCase):
 def test_actual_returned_coordinates_are_losslessly_adapted(self):
  for crop in ([155,75,870,1010],[225,475,810,610]):
   shot={'sourceIndex':0,'sourceCrop':list(crop)};normalize_source_crop(shot,[(1152,1152)],1)
   self.assertEqual(shot['sourceCropOriginal'],crop)
   self.assertEqual([round(v*1152)for v in shot['sourceCrop']],crop)
   self.assertFalse(shot['sourceCropUnitConversion']['clamped'])
 def test_normalized_is_unchanged(self):
  s={'sourceIndex':0,'sourceCrop':[.1,.2,.3,.4]};original=copy.deepcopy(s);normalize_source_crop(s,[(1152,1152)],1);self.assertEqual(s,original)
 def test_reject_outside_negative_tiny_mixed_and_nonfinite(self):
  for crop in ([155,75,1000,1010],[-1,0,600,600],[0,0,2,2],[.1,0,800,800],[0,0,float('nan'),800],[0,0,True,800]):
   with self.subTest(crop=crop),self.assertRaises(ValueError):normalize_source_crop({'sourceIndex':0,'sourceCrop':crop},[(1152,1152)],1)
 def test_reject_without_actual_dimensions_or_bound_source(self):
  for idx,dims in ((0,None),(1,[(1152,1152)]),(0,[(0,0)]),(False,[(1152,1152)])):
   with self.assertRaises(ValueError):normalize_source_crop({'sourceIndex':idx,'sourceCrop':[155,75,870,1010]},dims,1)
if __name__=='__main__':unittest.main()
