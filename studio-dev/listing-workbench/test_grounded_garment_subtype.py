import ast,copy,hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import numpy as np
from PIL import Image
import automatic_garment_selection as s,grounded_garment_subtype as g,source_grounded_subtype_replay as replay

class TargetSubtype(unittest.TestCase):
 def fixture(self):
  cloth=np.zeros((100,100),np.uint8);human=cloth.copy();cloth[10:95,30:90]=3;human[10:95,30:90]=4;cloth[35:60,55:70]=1
  evidence={'kind':'upper','cloth':cloth,'human':human,'opaqueSource':np.ones(cloth.shape,bool),'protected':np.zeros(cloth.shape,bool),'primary':cloth==1}
  def point(x,y):return[x/99,y/99]
  plan={'foreground':[{'point':point(x,y),'part':'source knit','evidence':'Actual target cloth'}for x,y in((40,25),(80,25),(40,80),(80,80),(40,50))],
   'background':[{'point':point(60,y),'kind':'other_garment','evidence':'Actual separate white inner top'}for y in(40,50)]}
  review={'accepted':False,'issues':['White inner selected'],'leaks':[{'point':point(60,45),'kind':'other_garment','evidence':'Actual source separate top'}],'misses':[]}
  return evidence,plan,review
 def test_target_class_is_bound_to_saved_two_model_points_and_other_garment_witnesses(self):
  e,p,q=self.fixture();before=copy.deepcopy(e);mask,audit=g.propose(e,p)
  self.assertTrue(audit['applied']);self.assertEqual(audit['positiveVotes'],{'1':0,'3':5});self.assertFalse(mask[45,60]);self.assertTrue(mask[80,80]);self.assertFalse(mask[0,0])
  for key in before:
   if isinstance(before[key],np.ndarray):np.testing.assert_array_equal(before[key],e[key])
 def test_insufficient_conflicting_lower_or_transparent_evidence_does_not_change_target(self):
  changes=[lambda e,p:p.update(foreground=p['foreground'][:3]),lambda e,p:p.update(background=p['background'][:1]),lambda e,p:e.update(kind='lower'),lambda e,p:e['human'].__setitem__((slice(None),slice(None)),6),lambda e,p:e['opaqueSource'].__setitem__((slice(None),slice(None)),False)]
  for change in changes:
   e,p,_=self.fixture();change(e,p)
   with self.subTest(change=change):self.assertIsNone(g.propose(e,p)[0])
 def test_other_instance_requires_both_independent_ownership_sources_and_never_covers_target_point(self):
  e,p,q=self.fixture();mask,audit=g.other_instance(e,p,q);self.assertGreater(audit['protectedPixels'],0);self.assertEqual(mask.getpixel((60,45)),255)
  for change in(lambda p,q:q.update(accepted=True),lambda p,q:q.update(leaks=[]),lambda p,q:p.update(background=p['background'][:1]),lambda p,q:p['foreground'].append({'point':[60/99,45/99],'evidence':'Target cloth','part':'ambiguous edge'})):
   a,b,c=self.fixture();change(b,c);mask,audit=g.other_instance(a,b,c)
   with self.subTest(change=change):self.assertFalse(np.asarray(mask).any())
 def test_rebind_preserves_every_original_model_label_and_hard_protected_pixel(self):
  e,p,_=self.fixture();e['protected'][20,35]=True;e['other']=np.zeros((100,100),bool);source=Image.new('RGBA',(100,100),'#a89b83')
  old=copy.deepcopy(e);value,audit=g.rebind(source,e,p);self.assertTrue(audit['applied'])
  for key in('cloth','human','protected','other'):np.testing.assert_array_equal(value[key],old[key]);np.testing.assert_array_equal(e[key],old[key])
 def test_raw_plan_is_required(self):
  e,p,_=self.fixture()
  for wrong in(None,'copy overlay',{'foreground':[{'point':[.4,.5]}]}):
   with self.assertRaises(ValueError):g.propose(e,wrong)
 def test_confirmed_native_subtype_keeps_hanging_hem_without_releasing_protection(self):
  e,p,_=self.fixture();e['human'][78:83,78:83]=6;primary,audit=g.propose(e,p)
  self.assertTrue(audit['applied']);self.assertTrue(primary[80,80]);self.assertEqual(e['human'][80,80],6)

class RecoveryBoundary(unittest.TestCase):
 def test_unknown_completed_reviewed_or_already_replayed_tasks_never_reopen(self):
  basic={'id':'a'*32,'kind':'selection','garmentKind':'upper','status':'failed','error':'Local model worker failed; see saved worker.log','nativeSelectionReplay':{'version':'native-instance-last-plan-replay-v1','status':'local_evidence_started','parentTaskId':'old'}}
  for change in(lambda t:t.update(status='completed'),lambda t:t.update(status='interrupted'),lambda t:t.update(modelCalls=[{'result':'actual QA failed'}]),lambda t:t.update(modelIntents=[{'status':'unknown'}]),lambda t:t.update(groundedSubtypeReplay={'used':True}),lambda t:t.update(error='Network timeout'),lambda t:t.update(failureReceipt={'state':'rejected'})):
   value=copy.deepcopy(basic);change(value);get=Mock(side_effect=AssertionError('Must reject before reading original'))
   with self.subTest(change=change):self.assertFalse(replay.eligible(value,get,'/missing'));get.assert_not_called()
 def test_backend_reuses_saved_review_and_binds_original_plan_without_changing_parent(self):
  scope={'version':replay.VERSION,'fromNativeTaskId':'native','originalTaskId':'original','sourcePixelSha256':'a'*64,'planSha256':'b'*64,'plan':{'original':True},'priorReview':{'accepted':False,'issues':['old']}}
  backend=replay.Backend(scope);review=backend.prior_independent_review();review['issues'].append('changed');self.assertEqual(scope['priorReview']['issues'],['old'])
  with patch.object(g,'rebind',return_value=({'originalProtected':True},{'applied':True})):self.assertEqual(backend.augment_evidence(None,{}),{'originalProtected':True})
 def test_new_request_cannot_reset_a_known_grounded_replay_or_create_another_child(self):
  import image_tools as tools,image_engine,image_tool_vision
  inputs={'source':'source'};signature=hashlib.sha256(json.dumps({'kind':'selection','productId':'p','inputs':inputs,'hashes':{'source':'a'*64}},sort_keys=True,ensure_ascii=False).encode()).hexdigest()
  known={'id':'grounded','requestId':'known-request','signature':signature,'productId':'p','productName':'cardigan','kind':'selection','garmentKind':'upper','inputs':inputs,'assetSha256':{'source':'a'*64},'visionIdentity':{'provider':'test'},'status':'failed','created':1,'parentTaskId':'native','processorVersion':'older-version','groundedSubtypeReplay':{'version':replay.VERSION}}
  with tempfile.TemporaryDirectory()as folder,patch.object(tools,'DB',Path(folder)/'tools.sqlite3'),patch.object(image_tool_vision,'identity',return_value={'provider':'test'}),patch.object(image_engine,'asset',return_value=(Image.new('RGBA',(100,100)),'a'*64)),patch.object(tools.threading,'Thread')as launch:
   tools.save(known)
   for extra in ({},{'parentTaskId':'native'}):self.assertEqual(tools.start({'kind':'selection','source':'source','requestId':'fresh-request',**extra},{'id':'p','name':'cardigan'})['id'],'grounded')
   self.assertFalse(tools.upgrade_allowed(known));launch.assert_not_called()
   known['modelIntents']=[{'status':'unknown'}];tools.save(known)
   with self.assertRaisesRegex(ValueError,'未核对'):tools.start({'kind':'selection','source':'source','requestId':'unknown-new-request'},{'id':'p','name':'cardigan'})
   launch.assert_not_called()

if __name__=='__main__':unittest.main()
