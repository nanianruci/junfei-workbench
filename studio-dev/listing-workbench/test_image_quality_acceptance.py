import copy,hashlib,unittest
import test_image_engine_gallery as fixtures
import image_engine_gallery as gallery
from image_quality_acceptance import VERSION,digest,enforce_account


class ReleaseTests(unittest.TestCase):
 setUp=fixtures.GalleryTests.setUp
 def release(self):
  t=self.tasks['red-0'];t['status']='needs_revision';review=t['results'][0]['review']
  review.update(blocking=True,identityPreserved=False,materialPreserved=False,issues=['known texture defect'])
  value={'version':VERSION,'productId':'p','authorization':{'source':'user_message','statement':'放宽验收  继续发布','date':'2026-11-25','accountId':1,'acceptKnownImageDefects':True},
   'artifacts':[{'taskId':'red-0','resultIndex':0,'imageSha256':hashlib.sha256(self.raw[t['results'][0]['image']]).hexdigest(),
       'reviewDigest':digest(review),'acknowledgedIssues':list(review['issues'])}]}
  data=copy.deepcopy(self.data);data['qualityAcceptance']=value;return data
 def test_known_defect_release_retains_every_original_false_flag(self):
  data=self.release();before=copy.deepcopy(self.tasks['red-0']);record,result=gallery.freeze(data,self.product)
  self.assertEqual(before,self.tasks['red-0']);self.assertFalse(record['humanReviewed'])
  proof=result['selected']['red'][0][1]
  self.assertTrue(proof['review']['blocking']);self.assertFalse(proof['review']['identityPreserved'])
  self.assertEqual(proof['status'],'user_directed_release');self.assertFalse(proof['qualityAcceptance']['modelVerdictOverwritten'])
  self.product['engineGallerySelection']=record;self.assertEqual(gallery.summary(self.product)['qualityExceptionCount'],1)
 def test_default_strict_policy_still_blocks_same_defect(self):
  self.release()
  with self.assertRaises(ValueError):gallery.freeze(self.data,self.product)
 def test_unknown_task_and_unknown_provider_are_never_released(self):
  data=self.release();self.tasks['red-0']['status']='submission_unknown'
  with self.assertRaises(ValueError):gallery.freeze(data,self.product)
  self.tasks['red-0']['status']='needs_revision';self.jobs['red0']['status']='submission_unknown'
  with self.assertRaises(ValueError):gallery.freeze(data,self.product)
 def test_changed_pixels_or_review_invalidates_the_directive(self):
  data=self.release();self.tasks['red-0']['results'][0]['review']['issues'].append('new defect')
  with self.assertRaises(ValueError):gallery.freeze(data,self.product)
  data=self.release();self.raw['/image/red0']=b'changed'
  with self.assertRaises(ValueError):gallery.freeze(data,self.product)
 def test_no_extra_or_duplicate_or_wrong_product_exceptions(self):
  for change in('extra','duplicate','product'):
   data=self.release()
   if change=='extra':data['qualityAcceptance']['artifacts'][0]['taskId']='not-selected'
   elif change=='duplicate':data['qualityAcceptance']['artifacts']*=2
   else:data['qualityAcceptance']['productId']='other'
   with self.assertRaises(ValueError):gallery.freeze(data,self.product)
 def test_directive_does_not_waive_original_template_or_size_evidence(self):
  data=self.release();self.task['results'][1]['templateExecution']['completeOriginalPromptSubmitted']=False
  with self.assertRaises(ValueError):gallery.freeze(data,self.product)
  self.task['results'][1]['templateExecution']['completeOriginalPromptSubmitted']=True
  self.product['supplierSizeEvidence']['rows'][0][1]='999'
  with self.assertRaises(ValueError):gallery.freeze(data,self.product)
 def test_authenticated_account_must_match_release_authority(self):
  data=self.release();enforce_account(data,1)
  with self.assertRaises(ValueError):enforce_account(data,2)
 def test_explicit_acceptance_cannot_be_omitted(self):
  data=self.release();data['qualityAcceptance']['authorization']['acceptKnownImageDefects']=False
  with self.assertRaises(ValueError):gallery.freeze(data,self.product)
