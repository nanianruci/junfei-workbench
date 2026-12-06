import copy,hashlib,unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
import image_engine_composition_recovery as recovery
from test_image_engine_suite_revision import RevisionTests

class CompositionRecoveryTests(unittest.TestCase):
 def setUp(self):
  fixture=RevisionTests();fixture.setUp();self.parent=copy.deepcopy(fixture.base);self.parent['status']='completed'
  self.parent['results'][5]['review']={'blocking':False,'identityPreserved':True,'issues':[]}
  self.parent['request']['assetSha256']={};self.parent['request']['suiteRevision']={'baseTaskId':'older'}
  for row in self.parent['results']:
   row['prompt']='Original full native prompt';row['references']=['/source','/original-template'];row['providerJobId']='native-'+str(row['index'])
   row['shot']['scene']='Original actual scene';row['shot']['camera']='Original full-length framing'
  self.product={'id':'p','masterColor':'Blue','name':'Hooded cardigan'};self.engine=fixture.engine;self.engine.get=lambda i:self.parent
  self.gallery=fixture.gallery;self.gallery.image_provider=SimpleNamespace(local_image=lambda u:u.encode())
  self.engine.asset=lambda u:(None,hashlib.sha256(u.encode()).hexdigest())
  self.parent['request']['referenceSha256']=[self.engine.asset('/source')[1]]
  self.gallery.source_hash=lambda *a:{self.engine.asset('/source')[1]}
  def check(raw,**context):
   bad=context['slot']==3
   return {'sha256':hashlib.sha256(raw).hexdigest(),'pass':not bad,
     'garment':{'kind':'upper','coverage':.0841 if bad else .3},
     'issues':[{'code':'GARMENT_TOO_SMALL','message':'actual garment too small'}]if bad else[]}
  self.composition=SimpleNamespace(check=Mock(side_effect=check))
 def freeze(self):return recovery.freeze(self.parent,self.product,self.engine,self.gallery,self.composition,{})
 def test_only_real_technical_failure_is_selected_and_thresholds_do_not_change(self):
  original=copy.deepcopy(self.parent);recipe=self.freeze()
  self.assertEqual(recipe['compositionRecovery']['revisionSlots'],[3]);self.assertNotIn('suiteRevision',recipe)
  self.assertEqual(self.parent,original);self.assertFalse(recipe['compositionRecovery']['qualityThresholdsChanged'])
 def test_original_retry_cap_and_native_second_attempt_block(self):
  self.parent['automaticCorrections'].append({'slot':3})
  with self.assertRaises(ValueError):self.freeze()
  self.parent['automaticCorrections'].pop();self.parent['results'][3]['automaticAttempt']=2
  with self.assertRaises(ValueError):self.freeze()
 def test_unknown_recursive_cross_product_and_semantic_failure_block(self):
  for key,value in(('status','interrupted'),('pending',{'slot':3}),('compositionRecoveryFrom','older'),('productId','other')):
   old=copy.deepcopy(self.parent);self.parent[key]=value
   with self.subTest(key=key),self.assertRaises(ValueError):self.freeze()
   self.parent.clear();self.parent.update(old)
  self.parent['results'][2]['review']['blocking']=True
  with self.assertRaises(ValueError):self.freeze()
 def test_no_failure_no_extra_generation(self):
  self.composition.check.side_effect=lambda raw,**kw:{'sha256':hashlib.sha256(raw).hexdigest(),'pass':True,'issues':[]}
  with self.assertRaises(ValueError):self.freeze()
 def test_different_failure_or_wrong_product_detector_blocks(self):
  normal=self.composition.check.side_effect
  def wrong(raw,**kw):
   r=normal(raw,**kw)
   if kw['slot']==3:r['issues'][0]['code']='EMPTY_COMPOSITION'
   return r
  self.composition.check.side_effect=wrong
  with self.assertRaises(ValueError):self.freeze()
 def test_modified_checked_pixels_block(self):
  normal=self.composition.check.side_effect
  def wrong(raw,**kw):r=normal(raw,**kw);r['sha256']='wrong';return r
  self.composition.check.side_effect=wrong
  with self.assertRaises(ValueError):self.freeze()
 def test_execute_preserves_old_shot_before_fresh_native_correction_and_rechecks_all(self):
  task={'id':'recovery','request':self.freeze()};old=copy.deepcopy(self.parent)
  def correct(t,row,prompt,refs,source,**kw):
   self.assertEqual(row['shot']['camera'],'Original full-length framing')
   self.assertTrue(row['review']['blocking']);self.assertFalse(row['review']['semanticReview']['blocking'])
   t['attempts'].append(copy.deepcopy(row));t['automaticCorrections'].append({'slot':row['index']})
   new=copy.deepcopy(row);new.update(image='/corrected',shot=copy.deepcopy(kw['corrected_shot']),review={'blocking':False,'identityPreserved':True,'issues':[]})
   t['results']=[new if r is row else r for r in t['results']];return new
  self.engine.automatic_image_correction=Mock(side_effect=correct)
  with patch('image_composition.check',return_value={'pass':True,'issues':[]}),patch('image_provider.local_image',return_value=b'new'),patch('lifestyle_variety.review_set',return_value={'blocking':False,'issues':[]}):
   recovery.execute(task,self.engine)
  self.assertEqual(task['status'],'completed');self.assertEqual(task['results'][3]['image'],'/corrected')
  for i in(0,1,2,4,5,6):self.assertEqual(task['results'][i]['image'],old['results'][i]['image'])
  self.assertEqual(self.parent,old);self.engine.automatic_image_correction.assert_called_once()
 def test_engine_optional_correction_shot_does_not_rewrite_failed_attempt(self):
  import image_engine
  task={'id':'task','request':{},'results':[]};row=copy.deepcopy(self.parent['results'][3]);row['review']['blocking']=True
  task['results']=[row];newshot=copy.deepcopy(row['shot']);newshot['camera']='Tighter actual camera'
  retry={'index':3,'image':'/new','aspectValid':True,'providerJobId':'new-native'}
  with patch.object(image_engine,'save'),patch.object(image_engine,'paid_image',return_value=retry),patch.object(image_engine,'review')as review:
   image_engine.automatic_image_correction(task,row,'prompt',row['references'],'/source',corrected_shot=newshot)
  self.assertEqual(task['attempts'][0]['shot']['camera'],'Original full-length framing')
  self.assertEqual(retry['shot']['camera'],'Tighter actual camera');review.assert_called_once()

if __name__=='__main__':unittest.main()
