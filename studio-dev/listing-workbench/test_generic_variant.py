import copy,unittest
import generated_colour_variant as v
class GenericTests(unittest.TestCase):
 def test_new_prompt_uses_bound_actual_identity_not_other_merchandise(self):
  recipe={'brief':'Make real Red variant','generatedColourVariant':{'version':v.VERSION,'sourceIdentity':'Plain knit hooded cardigan; seven brown buttons',
      'sourceShot':{'kind':'seller'},'targetColour':'Red','expectedCopy':['Seven brown buttons'],'template':None}}
  prompt=v.compile_prompt(recipe)
  self.assertIn('seven brown buttons',prompt);self.assertNotIn('Keep quilting geometry',prompt);self.assertNotIn('featured jacket',prompt)
  self.assertIn('Do not introduce quilting, pockets, a zipper',prompt)
 def test_existing_requests_keep_legacy_prompt(self):
  recipe={'brief':'same original','generatedColourVariant':{'version':v.LEGACY_VERSION,'targetColour':'Red','expectedCopy':[],'template':None}}
  self.assertEqual(v.compile_prompt(recipe),v.legacy_compile_prompt(recipe))
 def test_required_variant_flags_not_removed(self):
  self.assertEqual(set(v.REQUIRED),{'identityPreserved','sameProductVariant','targetColourMatched','materialPreserved','allGarmentInstancesRecoloured','protectedContentPreserved','sourceLayoutPreserved','textCorrect'})
