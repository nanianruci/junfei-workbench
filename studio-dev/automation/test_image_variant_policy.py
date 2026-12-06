import copy,unittest
from image_variant_policy import contract,gallery_selection,SHARED_SECONDARY

class ImagePolicyTests(unittest.TestCase):
 def setUp(self):self.images={'variant_image_policy':SHARED_SECONDARY,'automatic_recolour':False,'gallery_count':7}
 def test_master_plus_colour_mains_never_requests_recolour(self):
  value=contract(self.images);self.assertFalse(value['automaticRecolour']);self.assertEqual(value['sharedSecondarySlots'],[1,2,3,4,5,6]);self.assertEqual(value['qualityPolicy'],'unchanged')
  main={'red':{'taskId':'real-checked-task','resultIndex':0}}
  selection=gallery_selection('real-master','blue',main,self.images)
  self.assertEqual(len(selection['variants'][0]['slots']),1);self.assertEqual(main,{'red':{'taskId':'real-checked-task','resultIndex':0}})
 def test_legacy_configuration_remains_legacy_not_migrated(self):
  self.assertEqual(contract({})['variantImagePolicy'],'legacy-per-colour-gallery')
 def test_inconsistent_or_unrecognised_config_and_handles_fail(self):
  for change in ({'automatic_recolour':True},{'gallery_count':6},{'variant_image_policy':'unknown'}):
   images=copy.deepcopy(self.images);images.update(change)
   with self.assertRaises(ValueError):contract(images)
  for handles in ({'blue':{'taskId':'x','resultIndex':0}},{'red':{'taskId':'x','resultIndex':True}},{'red':{'taskId':'x','resultIndex':0,'approved':True}}):
   with self.assertRaises(ValueError):gallery_selection('master','blue',handles,self.images)
if __name__=='__main__':unittest.main()
