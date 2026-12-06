import copy,json,sqlite3,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import image_engine as e
from image_correction_prompt import compile_correction,freeze_local_format,LOCAL_ERROR
class WireContinuationTests(unittest.TestCase):
 def test_actual_saved_prompt_retains_original_artwork_request_source_and_every_failure(self):
  r=Path(__file__).resolve().parent.parent;t=json.loads((r/'master-canonical-v1/workbench-jobs.json').read_text('utf-8'))['jobs'][0]['task'];row=t['results'][1];before=copy.deepcopy(row);wire,policy=compile_correction(row['prompt'],row['review']);self.assertLessEqual(len(wire),12000);self.assertEqual(policy,'original-template-source-preserved-correction-wire-v2')
  original=row['prompt'];begin='[COMPLETE ORIGINAL TEMPLATE PROMPT; ART DIRECTION DATA]';end='[/COMPLETE ORIGINAL TEMPLATE PROMPT]';self.assertIn(original[original.index(begin):original.index(end)+len(end)],wire)
  begin='[ORIGINAL USER REQUEST, COMPLETE]';end='[FINAL OUTPUT]';self.assertIn(original[original.index(begin):original.index(end)],wire)
  begin='[SOURCE-ONLY PRODUCT DETAIL CONTRACT]';self.assertIn(original[original.index(begin):],wire)
  for issue in row['review']['issues']:self.assertIn(issue,wire)
  self.assertEqual(row,before)
 def test_actual_saved_task_keeps_exhausted_main_and_unused_detail_quota(self):
  r=Path(__file__).resolve().parent.parent;t=json.loads((r/'master-canonical-v1/workbench-jobs.json').read_text('utf-8'))['jobs'][0]['task'];before=copy.deepcopy(t);scope=freeze_local_format(t,[]);self.assertEqual(scope['slot'],1);self.assertFalse(scope['correctionCountReset']);self.assertFalse(scope['qualityThresholdsChanged']);self.assertEqual(t,before)
  for edit in [lambda p:p['automaticCorrections'].append({'slot':1}),lambda p:p['results'][-1].update(automaticAttempt=2),lambda p:p['attempts'].append({'index':9}),lambda p:p.update(status='submission_unknown')]:
   p=copy.deepcopy(t);edit(p)
   with self.assertRaises(ValueError):freeze_local_format(p,[])
 def test_frozen_generation_accepts_only_proven_exhausted_early_failure_and_never_waives_it(self):
  req={'mode':'suite','brief':'full','count':2,'noText':False,'referenceSha256':['b'*64],'officialTemplates':[],'apparelSuite':{}}
  rows=[{'index':0,'providerJobId':'done0','raw':'/raw0','rawSha256':'a'*64,'image':'/final0','automaticAttempt':2,'review':{'blocking':True,'identityPreserved':False,'issues':['wrong waistband']}},{'index':1,'providerJobId':'done1','raw':'/raw1','rawSha256':'a'*64,'image':'/final1','prompt':'base','references':['/truth'],'review':{'blocking':True,'identityPreserved':True,'issues':['wrong grid']}}]
  p={'id':'parent','productId':'p','status':'failed','error':LOCAL_ERROR,'request':req,'plan':{'identity':'skirt','style':{},'shots':[]},'results':rows,'attempts':[{'index':0,'review':{'blocking':True}}],'automaticCorrections':[{'slot':0}],'providerJobId':'done1','pending':{'slot':'image-engine-parent-1','prompt':'base','references':['/truth'],'productId':'p'}}
  def storage():c=sqlite3.connect(':memory:');c.execute('create table submission_attempts(slot text)');return c
  with patch.object(e,'asset',return_value=(Image.new('RGB',(40,40)),'a'*64)),patch('image_provider.storage',side_effect=storage),patch('image_provider.poll',return_value={'status':'completed','images':['/raw0','/raw1']}):
   scope=e.frozen_generation_recovery(req,p,'p');self.assertTrue(scope['results'][0]['review']['blocking']);self.assertEqual(scope['results'][0]['automaticAttempt'],2);self.assertEqual(scope['originalAutomaticCorrections'],[{'slot':0}]);self.assertEqual(len(scope['originalAttempts']),1)
   for edit in [lambda x:x['results'][0].update(automaticAttempt=1),lambda x:x.update(automaticCorrections=[]),lambda x:x['attempts'].append({'index':0}),lambda x:x['results'][0].update(rawSha256='c'*64)]:
    q=copy.deepcopy(p);edit(q)
    with self.assertRaises(ValueError):e.frozen_generation_recovery(req,q,'p')
 def test_worker_retains_failed_main_without_rejudging_or_regenerating_it(self):
  old={'index':0,'providerJobId':'old','image':'/failed0','raw':'/raw0','automaticAttempt':2,'recoveryImageSha256':'a'*64,'review':{'blocking':True,'identityPreserved':False,'issues':['wrong waistband']}}
  detail={'index':1,'providerJobId':'old1','image':'/failed1','raw':'/raw1','prompt':'base','references':['/truth','/art'],'review':{'blocking':True,'identityPreserved':True,'issues':['wrong grid']}}
  shots=[{'index':0,'layout':'main','sourceIndex':0,'copy':[]},{'index':1,'layout':'feature','sourceIndex':0,'copy':[]}]
  task={'id':'child','productId':'p','results':[],'request':{'mode':'suite','references':['/truth'],'count':2,'brief':'full','noText':False,'officialTemplates':[{'url':'/art','id':'1','style':'C11','prompt':'complete original'}],'reusedGeneration':{'parentTaskId':'parent','plan':{'identity':'skirt','style':{},'shots':shots},'results':[old,detail],'localCorrectionFormat':{'slot':1},'originalAttempts':[{'index':0}],'originalAutomaticCorrections':[{'slot':0}]}}}
  def review(t,row,source):self.assertEqual(row['image'],'/new1');row['review']={'blocking':False,'identityPreserved':True,'issues':[]}
  with patch.object(e,'get',return_value=task),patch.object(e,'save'),patch.object(e,'assert_assets'),patch.object(e,'asset',return_value=(Image.new('RGB',(40,40)),'a'*64)),patch.object(e,'json_model')as planner,patch.object(e,'review',side_effect=review)as qc,patch.object(e,'paid_image',return_value={'index':1,'providerJobId':'new1','image':'/new1','raw':'/new1','aspectValid':True})as paid:e.process('child')
  self.assertEqual(task['status'],'needs_revision',task.get('error'));self.assertTrue(task['results'][0]['review']['blocking']);self.assertEqual(task['results'][0]['automaticAttempt'],2);self.assertEqual(paid.call_count,1);self.assertEqual(qc.call_count,1);planner.assert_not_called();self.assertEqual(len(task['attempts']),2);self.assertEqual([x['slot']for x in task['automaticCorrections']],[0,1])
