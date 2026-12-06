import copy,unittest,sqlite3
from unittest.mock import patch
import image_engine as engine
from image_correction_prompt import LOCAL_ERROR,compile_correction,freeze_local_format
class CorrectionFormatTests(unittest.TestCase):
 def fixture(self):
  prompt='[ORIGINAL SOURCE, FULL TEMPLATE AND USER INSTRUCTIONS]'+('x'*10750)
  review={'blocking':True,'identityPreserved':True,'issues':['Required final period after bands is missing.'],'templateFollowed':True,'composition':'positive prose '*180,'colour':'neutral beige','warnings':['minor nonblocking lighting variation']}
  row={'index':4,'providerJobId':'done','prompt':prompt,'references':['/truth','/art','/anchor'],'review':review}
  return {'id':'parent','productId':'p','status':'failed','error':LOCAL_ERROR,'results':[row], 'providerJobId':'done','pending':{'slot':'image-engine-parent-4','prompt':prompt,'references':row['references'],'productId':'p'}}
 def test_full_original_prompt_and_actual_defect_survive_under_same_limit(self):
  p=self.fixture();row=p['results'][0];before=copy.deepcopy(row);prompt,policy=compile_correction(row['prompt'],row['review']);self.assertLessEqual(len(prompt),12000);self.assertTrue(prompt.startswith(row['prompt']));self.assertIn(row['review']['issues'][0],prompt);self.assertEqual(policy,'defects-only-correction-format-v1');self.assertEqual(row,before)
 def test_every_failed_flag_and_technical_issue_is_retained(self):
  p=self.fixture();r=p['results'][0];r['review'].update(templateFollowed=False,modelConsistencyPreserved=False,compositionReview={'pass':False,'issues':['GARMENT_TOO_SMALL']});prompt,_=compile_correction(r['prompt'],r['review']);self.assertIn('"templateFollowed": false',prompt);self.assertIn('"modelConsistencyPreserved": false',prompt);self.assertIn('GARMENT_TOO_SMALL',prompt)
 def test_still_long_prompt_refuses_before_spending_retry(self):
  with self.assertRaisesRegex(ValueError,'12000'):compile_correction('x'*12000,{'blocking':True,'issues':['wrong']})
 def test_recovery_requires_known_original_pending_and_unused_retry(self):
  p=self.fixture();old=copy.deepcopy(p);scope=freeze_local_format(p,[]);self.assertEqual(scope['slot'],4);self.assertFalse(scope['correctionCountReset']);self.assertFalse(scope['qualityThresholdsChanged']);self.assertEqual(p,old)
  for change in ({'status':'submission_unknown'},{'automaticCorrections':[{'slot':4}]},{'attempts':[{}]},{'providerJobId':'other'},{'error':'network lost'}):
   with self.subTest(change=change),self.assertRaises(ValueError):freeze_local_format({**p,**change},[])
  with self.assertRaises(ValueError):freeze_local_format(p,[{'slot':'submitted'}])
  q=copy.deepcopy(p);q['pending']['references']=['/changed']
  with self.assertRaises(ValueError):freeze_local_format(q,[])
 def test_known_error_does_not_authorise_rejudging_passed_or_changed_results(self):
  for field,value in [('blocking',False),('issues',[])]:
   p=self.fixture();p['results'][0]['review'][field]=value
   with self.assertRaises(ValueError):freeze_local_format(p,[])
  p=self.fixture();p['results'][0]['automaticAttempt']=2
  with self.assertRaises(ValueError):freeze_local_format(p,[])
 def test_full_frozen_recovery_rejects_unknown_provider_or_changed_original(self):
  p=self.fixture();r=p['results'][0];r['index']=0;p['pending']['slot']='image-engine-parent-0';r.update(raw='/raw',rawSha256='a'*64,image='/final');req={'mode':'suite','brief':'full','count':1,'noText':False,'referenceSha256':['b'*64],'officialTemplates':[],'apparelSuite':{}};p.update(request=req,plan={'identity':'top','shots':[]})
  def storage():
   c=sqlite3.connect(':memory:');c.execute('create table submission_attempts(slot text)');return c
  with patch.object(engine,'asset',return_value=(None,'a'*64)),patch('image_provider.storage',side_effect=storage),patch('image_provider.poll',return_value={'status':'completed','images':['/raw']}):
   scope=engine.frozen_generation_recovery(req,p,'p');self.assertEqual(scope['localCorrectionFormat']['slot'],0)
   with self.assertRaises(ValueError):engine.frozen_generation_recovery({**req,'brief':'different'},p,'p')
  with patch('image_provider.poll',return_value={'status':'submission_unknown','images':['/raw']}):
   with self.assertRaises(ValueError):engine.frozen_generation_recovery(req,p,'p')
 def test_worker_corrects_original_failure_once_without_rejudging_unchanged_pixels(self):
  old=self.fixture()['results'][0];old['index']=0;old['image']='/failed';old['raw']='/raw'
  shot={'index':0,'layout':'main','sourceIndex':0,'copy':[]};task={'id':'child','status':'queued','productId':'p','results':[], 'request':{'mode':'suite','references':['/truth'],'count':1,'brief':'full','noText':False,'officialTemplates':[{'url':'/art','id':'template','style':'C17','prompt':'complete original template'}],'reusedGeneration':{'parentTaskId':'parent','plan':{'identity':'top','style':{},'shots':[shot]},'results':[old],'localCorrectionFormat':{'slot':0}}}}
  def review(t,row,source):
   self.assertEqual(row['image'],'/new');row['review']={'blocking':False,'identityPreserved':True}
  with patch.object(engine,'get',return_value=task),patch.object(engine,'save'),patch.object(engine,'assert_assets'),patch.object(engine,'json_model')as planner,patch.object(engine,'review',side_effect=review)as qc,patch.object(engine,'paid_image',return_value={'index':0,'providerJobId':'retry','image':'/new','raw':'/new','aspectValid':True})as paid:
   engine.process('child')
  self.assertEqual(task['status'],'completed',task.get('error'));self.assertEqual(qc.call_count,1);self.assertEqual(paid.call_count,1);planner.assert_not_called();self.assertTrue(task['attempts'][0]['review']['blocking']);self.assertEqual(task['results'][0]['automaticAttempt'],2)
