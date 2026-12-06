import copy,unittest
from unittest.mock import Mock
import image_engine_detail_revision as revision
import image_master_lineage as lineage
import template_colour_feasibility as feasibility
from test_image_engine_detail_revision import DetailRevision

class ColourFeasibility(unittest.TestCase):
 def fixture(self):
  original,config,leaves=DetailRevision().fixture()
  for row in original.base['results']:row['review'].update(blocking=False,issues=[])
  original.base['status']='completed'
  original.base['detailTemplateRevisionFrom']='earlier-assembly'
  flags=('identityPreserved','sameProductVariant','materialPreserved','allGarmentInstancesRecoloured','protectedContentPreserved','sourceLayoutPreserved','textCorrect','templateFollowed','sourceStructureMatched','patternPlacementMatched')
  failure={'id':'colour-failure','productId':'p','status':'needs_revision','request':{'generatedColourVariant':{'version':'target-primary-colour-variant-v1','sourceTaskId':'base','sourceResultIndex':1,'sourceSha256':'a'*64}},'results':[{'review':{**dict.fromkeys(flags,True),'blocking':True,'issues':['Actual target ground is too peach'],'targetColourMatched':False,'sourceColourMatched':False}}]}
  original.tasks['colour-failure']=failure
  config.update(replacements=[{'slot':1,'taskId':'detail-1'}],colourFeasibilityFailureTaskId='colour-failure')
  return original,config,failure
 def freeze(self,c,config):return revision.freeze(config,c.product,c.engine,c.gallery,{})
 def test_completed_mother_can_replace_exactly_one_genuinely_different_colour_failed_template(self):
  c,config,f=self.fixture();before=copy.deepcopy(c.tasks);recipe=self.freeze(c,config)
  task={'id':'new-mother','productId':'p','request':recipe};revision.execute(task,c.engine)
  self.assertEqual(task['status'],'completed');self.assertEqual(c.tasks,before)
  self.assertEqual(task['revisionAudit']['failureTaskId'],f['id']);self.assertEqual(task['revisionAudit']['retouchedPixels'],0)
  self.assertEqual(task['automaticCorrections'],c.base['automaticCorrections'])
  for i in (0,2,3,4,5,6):
   self.assertEqual(task['results'][i]['image'],c.base['results'][i]['image'])
   self.assertEqual(task['results'][i]['review'],c.base['results'][i]['review'])
  c.engine.json_model.assert_not_called()
 def test_unknown_wrong_product_wrong_source_wrong_slot_or_noncolour_failures_rejected(self):
  changes=[lambda f:f.update(status='submission_unknown'),lambda f:f.update(productId='other'),lambda f:f.update(pending={'unknown':True}),lambda f:f['request']['generatedColourVariant'].update(sourceTaskId='other'),lambda f:f['request']['generatedColourVariant'].update(sourceResultIndex=3),lambda f:f['request']['generatedColourVariant'].update(sourceSha256='b'*64),lambda f:f['results'][0]['review'].update(sourceStructureMatched=False),lambda f:f['results'][0]['review'].update(targetColourMatched=True,sourceColourMatched=True),lambda f:f['results'][0]['review'].update(issues=[])]
  for change in changes:
   with self.subTest(change=change):
    c,config,f=self.fixture();change(f)
    with self.assertRaises(ValueError):self.freeze(c,config)
 def test_completed_or_unbound_old_failure_does_not_authorize_new_design(self):
  c,config,f=self.fixture();f['status']='completed'
  with self.assertRaises(ValueError):self.freeze(c,config)
  c,config,f=self.fixture();config.pop('colourFeasibilityFailureTaskId')
  with self.assertRaises(ValueError):self.freeze(c,config)
 def test_cannot_replace_another_slot_or_hide_any_original_failure(self):
  for change in (lambda c,conf:conf.update(replacements=[{'slot':2,'taskId':'detail-2'}]),lambda c,conf:c.base['results'][3]['review'].update(blocking=True),lambda c,conf:c.tasks['detail-1']['request']['apparelSuite'].update(productFacts={'invented':'fact'})):
   c,config,_=self.fixture();change(c,config)
   with self.assertRaises(ValueError):self.freeze(c,config)
 def test_changed_failure_receipt_stops_frozen_assembly(self):
  c,config,f=self.fixture();recipe=self.freeze(c,config);f['results'][0]['review']['issues'].append('changed')
  with self.assertRaises(ValueError):revision.execute({'request':recipe},c.engine)

class ExactByteLineage(unittest.TestCase):
 def fixture(self):
  c,conf,_=ColourFeasibility().fixture();recipe=ColourFeasibility().freeze(c,conf)
  child={'id':'new-mother','productId':'p','request':recipe};revision.execute(child,c.engine);c.tasks[child['id']]=child
  return c,child,{'sourceTaskId':'base','sourceSha256':'a'*64}
 def test_only_actual_unchanged_slot_can_reuse_prior_passed_colour(self):
  c,child,v=self.fixture();receipt=lineage.require_unchanged(child,v,0,c.engine)
  self.assertTrue(receipt['sourceBytesReused']);self.assertEqual(receipt['unchangedSlot'],0)
  with self.assertRaises(ValueError):lineage.require_unchanged(child,v,1,c.engine)
 def test_changed_bytes_receipts_photos_facts_parent_or_digest_rejected(self):
  changes=[lambda c,t:t['results'][0].update(review={'invented':True}),lambda c,t:t['results'][0].update(providerJobId='new'),lambda c,t:t['results'][0].update(rawSha256='changed'),lambda c,t:t['results'][0].update(templateExecution={'changed':True}),lambda c,t:t['request'].update(referenceSha256=['c'*64]),lambda c,t:t['request']['apparelSuite'].update(productFacts={'changed':True}),lambda c,t:c.base.update(productId='other'),lambda c,t:t['request']['detailTemplateRevision'].update(baseDigest='bad'),lambda c,t:c.base.update(status='submission_unknown')]
  for change in changes:
   c,t,v=self.fixture();change(c,t)
   with self.subTest(change=change),self.assertRaises(ValueError):lineage.require_unchanged(t,v,0,c.engine)
  c,t,v=self.fixture();c.engine.asset=lambda url:(None,'b'*64)
  with self.assertRaises(ValueError):lineage.require_unchanged(t,v,0,c.engine)
 def test_cycles_or_missing_formal_revision_cannot_authorize(self):
  c,t,v=self.fixture();t['request'].pop('detailTemplateRevision')
  with self.assertRaises(ValueError):lineage.require_unchanged(t,v,0,c.engine)

if __name__=='__main__':unittest.main()
