import copy,hashlib,json,threading,unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
import image_engine_suite_revision as revision

class RevisionTests(unittest.TestCase):
 def setUp(self):
  self.product={'id':'p','masterColor':'Blue'}
  def template(i):return {'id':str(i),'url':'/t/'+str(i),'sha256':str(i)*64}
  self.cards=[];self.rows=[]
  for i,kind in enumerate(revision.ORDER):
   s={'index':i,'kind':kind,'apparelKind':kind,'sourceIndex':0}
   if kind in('seller','ins'):s['officialTemplate']=template(i)
   if kind=='ins':s['lifestylePresentation']={k:k+str(i)for k in ('settingFamily','modelAppearance','pose','framing','composition','styling')}
   self.cards.append(s)
   self.rows.append({'index':i,'image':'/i/'+str(i),'raw':'/raw/'+str(i),'aspectValid':True,
     'shot':copy.deepcopy(s),'review':{'blocking':False,'identityPreserved':True,'issues':[]}})
  self.rows[5]['review']={'blocking':True,'identityPreserved':False,'issues':['eight buttons']}
  self.base={'id':'base','productId':'p','status':'needs_revision','request':{'mode':'suite','count':7,'brief':'Original seven-template brief',
   'references':['/source'],'referenceSha256':['a'*64],'assetSha256':{},'noText':False,'templateExecutionPolicy':'official-artwork-v1',
   'postprocessRecovery':{'parentTaskId':'older'},'apparelSuite':{'productFacts':{'visible':['seven buttons']},'sizeChart':{},
     'slots':[{'index':i,'officialTemplate':c.get('officialTemplate')}for i,c in enumerate(self.cards)]}},
   'plan':{'identity':'cardigan','style':{},'shots':self.cards},'results':self.rows,
   'automaticCorrections':[{'slot':5,'maximumRetries':1}],'attempts':[{'old':'failure'}]}
  newcard=copy.deepcopy(self.cards[5]);newcard.update(index=0,officialTemplate=template(9))
  newcard['lifestylePresentation']={k:k+'new'for k in newcard['lifestylePresentation']}
  row=copy.deepcopy(self.rows[5]);row.update(index=0,image='/new',raw='/raw/new',shot=newcard,
   review={'blocking':False,'identityPreserved':True,'issues':[]})
  self.leaf={'id':'leaf','productId':'p','status':'completed','request':{'mode':'suite','count':1,'references':['/source2'],
   'referenceSha256':['a'*64],'noText':False,'templateExecutionPolicy':'official-artwork-v1','assetSha256':{},
   'apparelSuite':{'productFacts':{'visible':['seven buttons']}}},'plan':{'shots':[newcard]},'results':[row]}
  self.tasks={'base':self.base,'leaf':self.leaf};self.saved=[]
  self.engine=SimpleNamespace(get=lambda i:self.tasks[i],asset=lambda u:(None,'a'*64),save=lambda t:self.saved.append(copy.deepcopy(t)),json_model=Mock())
  self.gallery=SimpleNamespace(variant_colours=SimpleNamespace(catalog=lambda p:{'blue':{}},resolve=lambda g,c:'blue'),
   source_hash=lambda p,k,g:{'a'*64},size_checked=Mock(),provider_checked=Mock(),template_checked=Mock(),product_truth=lambda p:p)
  self.data={'baseTaskId':'base','replacementTaskId':'leaf','slot':5,'changeType':'new-template-design',
   'userInstruction':'Use new C62 original template for only slot 6; preserve the six independently passed images.'}
 def freeze(self):return revision.freeze(self.data,self.product,self.engine,self.gallery,{})
 def rejected(self):
  with self.assertRaises(ValueError):self.freeze()
 def test_freeze_preserves_all_ledgers_and_replaces_only_one_template(self):
  original=copy.deepcopy(self.tasks);r=self.freeze()
  self.assertEqual(self.tasks,original);self.assertNotIn('postprocessRecovery',r)
  self.assertEqual(r['apparelSuite']['lifestyleTemplateIds'],['3','4','9'])
  self.assertEqual(r['suiteRevision']['plan']['shots'][5]['index'],5)
  self.assertFalse(r['suiteRevision']['paidImageRetriesReset']);self.assertFalse(r['suiteRevision']['qualityThresholdsChanged'])
  self.assertEqual(self.gallery.provider_checked.call_count,6);self.assertEqual(self.gallery.template_checked.call_count,5)
 def test_actual_full_set_review_controls_status_and_six_bytes_stay(self):
  task={'id':'assembled','request':self.freeze(),'results':[]};original=copy.deepcopy(self.tasks)
  with patch('lifestyle_variety.review_set',return_value={'blocking':False,'issues':[]})as review:revision.execute(task,self.engine)
  self.assertEqual(task['status'],'completed');review.assert_called_once()
  for i in(0,1,2,3,4,6):self.assertEqual(task['results'][i]['image'],self.rows[i]['image'])
  self.assertEqual(task['results'][5]['image'],'/new');self.assertEqual(task['results'][5]['originResultIndex'],0)
  self.assertEqual(task['automaticCorrections'],self.base['automaticCorrections']);self.assertEqual(self.tasks,original)
 def test_failed_actual_set_stays_failed(self):
  task={'id':'assembled','request':self.freeze()}
  with patch('lifestyle_variety.review_set',return_value={'blocking':True,'issues':['repeated setting']}):revision.execute(task,self.engine)
  self.assertEqual(task['status'],'needs_revision')
 def test_suite_dispatch_takes_precedence_over_inherited_main_recheck(self):
  import image_engine
  self.base['request']['sourceMainCoverageRecheck']={'sourceTaskId':'parent'}
  task={'request':self.freeze(),'results':[]}
  with patch.object(image_engine,'get',return_value=task),patch.object(image_engine,'assert_assets'), \
       patch.object(revision,'execute') as assemble,patch('source_main_coverage_recheck.execute') as recheck:
   image_engine.process('assembled')
  assemble.assert_called_once_with(task,image_engine)
  recheck.assert_not_called()
 def test_exact_dispatch_error_recovers_only_once_without_any_review_intent(self):
  self.base['request']['sourceMainCoverageRecheck']={'sourceTaskId':'parent'}
  recipe=self.freeze()
  task={'id':'assembled','productId':'p','status':'failed','error':'list index out of range',
        'request':recipe,'signature':revision.digest(recipe),'results':[],'updated':10}
  self.tasks[task['id']]=task
  self.engine.LOCK=threading.RLock();self.engine.launch=Mock();self.engine.require_codex=Mock()
  parameters={'productId':'p','resumeFailedSuiteAssembly':'assembled'}
  task['pairReviewIntendedAt']=11
  with self.assertRaises(ValueError):revision.resume_dispatch(parameters,self.product,self.engine)
  del task['pairReviewIntendedAt']
  resumed=revision.resume_dispatch(parameters,self.product,self.engine)
  revision.resume_dispatch(parameters,self.product,self.engine)
  self.engine.launch.assert_called_once_with('assembled')
  self.assertEqual(resumed['request'],recipe)
  self.assertEqual(resumed['suiteDispatchRecovery']['originalError'],'list index out of range')
 def test_changed_frozen_ledger_stops_before_qa(self):
  task={'request':self.freeze()};self.base['results'][0]['image']='/tampered'
  with self.assertRaises(ValueError):revision.execute(task,self.engine)
  self.engine.json_model.assert_not_called()
 def test_same_template_cannot_reset_retry(self):
  self.leaf['results'][0]['shot']['officialTemplate']=copy.deepcopy(self.cards[5]['officialTemplate']);self.rejected()
 def test_cross_product_unknown_incomplete_and_recursive_tasks_block(self):
  for task,key,value in ((self.base,'productId','other'),(self.leaf,'productId','other'),(self.base,'status','interrupted'),
   (self.leaf,'status','submission_unknown'),(self.base,'pending',{'slot':5}),(self.base,'suiteRevisionFrom','older')):
   with self.subTest(key=key,value=value):
    old=copy.deepcopy(task);task[key]=value;self.rejected();task.clear();task.update(old)
 def test_another_failed_slot_or_unchecked_new_output_blocks(self):
  self.rows[2]['review']['blocking']=True;self.rejected();self.rows[2]['review']['blocking']=False
  self.leaf['results'][0]['review']['issues']=['button count uncertain'];self.rejected()
 def test_source_facts_and_text_policy_changes_block(self):
  for key,value in(('referenceSha256',['b'*64]),('apparelSuite',{'productFacts':{'visible':['six buttons']}}),('noText',True)):
   with self.subTest(key=key):
    old=copy.deepcopy(self.leaf['request']);self.leaf['request'][key]=value;self.rejected();self.leaf['request']=old
 def test_actual_product_master_reference_changed_blocks(self):
  self.gallery.source_hash=lambda *a:{'b'*64};self.rejected()
 def test_missing_lifestyle_evidence_blocks(self):
  del self.leaf['results'][0]['shot']['lifestylePresentation']['pose'];self.rejected()
 def test_provider_or_original_template_failure_not_ignored(self):
  self.gallery.provider_checked.side_effect=ValueError('unknown native');self.rejected()
  self.gallery.provider_checked.side_effect=None;self.gallery.template_checked.side_effect=ValueError('original template absent');self.rejected()
 def test_source_file_changed_blocks(self):
  self.engine.asset=lambda u:(None,'b'*64);self.rejected()
 def test_missing_explicit_new_design_contract_blocks(self):
  for key,value in(('changeType','retry'),('userInstruction',''),('slot',True),('slot',1)):
   with self.subTest(key=key):
    original=copy.deepcopy(self.data);self.data[key]=value;self.rejected();self.data=original

if __name__=='__main__':unittest.main()
