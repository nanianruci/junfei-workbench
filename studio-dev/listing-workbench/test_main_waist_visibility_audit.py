import unittest
from main_waist_visibility_audit import visibility_established
class VisibilityEvidence(unittest.TestCase):
 def test_only_definite_occlusion_with_no_visible_features_can_continue(self):
  self.assertTrue(visibility_established({'unknownWaistConstructionVisible':False,'visibleWaistFeatures':[]}))
  for value in (None,{}, {'unknownWaistConstructionVisible':None,'visibleWaistFeatures':[]},
    {'unknownWaistConstructionVisible':True,'visibleWaistFeatures':[]},
    {'unknownWaistConstructionVisible':0,'visibleWaistFeatures':[]},
    {'unknownWaistConstructionVisible':False,'visibleWaistFeatures':['elastic']}):
   self.assertFalse(visibility_established(value))
