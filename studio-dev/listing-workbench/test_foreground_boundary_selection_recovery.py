import copy,threading,unittest
from unittest.mock import patch
from types import SimpleNamespace
import foreground_boundary_selection_recovery as m
import source_main_cutout as cutout

def fixture():
 qa={k:k not in m.BAD for k in cutout.FLAGS};qa.update(garmentBox=[.1,.1,.9,.9],issues=['Mask counts source background.','Composite retains source background.'])
 return {'id':'a'*32,'productId':'p','productName':'knit','status':'failed','error':'原片前景/衣料/白底独立核实未通过：background',
  'request':{'mode':'suite','count':7,'sourceMainBackgroundPolicy':cutout.POLICY,'foregroundSelectionPolicy':'source-main-product-instance-selection-v1','sourceMainSelectionPurpose':'conservative-countable-source-garment-only-v1'},
  'sourceMainInstanceSelection':{'maxAttempts':2,'identity':{'maxAttempts':2},'accepted':True,'verified':True,'attempts':[{'quality':{'accepted':True},'independentReview':{'accepted':True}}]},
  'sourceMainInstanceVision':[{'state':'returned'},{'state':'returned'}],'sourceMainProductionStarted':{'0':True},
  'sourceMainArtifacts':{'0':{'files':{k:{}for k in('sourceMask','overlay','foregroundAlpha','whiteComposite')}}},
  'sourceMainMaskReviews':{'0':qa},'plan':{'shots':[{}for _ in range(7)]},'plannerProposal':{'shots':[{}for _ in range(7)]},'sourceDetailContract':{'digest':'original'},'results':[],'attempts':[]}

class Tests(unittest.TestCase):
 def test_exact_background_only_failure_with_unused_original_attempt(self):self.assertTrue(m.eligible(fixture()))
 def test_exhausted_selection_rejected(self):
  b=fixture();b['sourceMainInstanceSelection']['attempts']*=2;self.assertFalse(m.eligible(b))
 def test_limit_not_extended(self):
  for limit in(1,3):
   b=fixture();b['sourceMainInstanceSelection']['maxAttempts']=limit;self.assertFalse(m.eligible(b))
 def test_actual_garment_damage_or_skin_leak_rejected(self):
  for flag in('completeVisibleGarmentRetained','sourceForegroundPreserved','maskExcludesSkinShoesBagAndOtherClothes'):
   b=fixture();b['sourceMainMaskReviews']['0'][flag]=False;self.assertFalse(m.eligible(b))
 def test_unknown_or_started_image_rejected(self):
  for key,value in [('pending',{'id':'unknown'}),('results',[{}]),('automaticCorrections',[{}])]:
   b=fixture();b[key]=value;self.assertFalse(m.eligible(b))
 def test_unknown_vision_not_repeated(self):
  b=fixture();b['sourceMainInstanceVision'][1]['state']='intent';self.assertFalse(m.eligible(b))
 def test_previous_recovery_rejected(self):
  b=fixture();b[m.FIELD]={'phase':'failed'};self.assertFalse(m.eligible(b))
 def test_same_id_request_and_failure_preserved(self):
  b=fixture();old=copy.deepcopy(b);saved=[];launch=[];e=SimpleNamespace(LOCK=threading.RLock(),ACTIVE=set(),get=lambda _:b,assert_assets=lambda _:None,require_codex=lambda:None,save=lambda t:saved.append(copy.deepcopy(t)),launch=launch.append)
  payload={'productId':'p',m.ENTRY:{'sourceTaskId':b['id'],'confirmed':True,'userInstruction':'遇到问题不要中断，解决问题'}}
  with patch('source_main_foreground_context.checked_artifacts',return_value=None):returned=m.start(payload,{'id':'p'},e)
  self.assertEqual(returned['id'],old['id']);self.assertEqual(returned['request'],old['request']);self.assertEqual(returned[m.FIELD]['originalSnapshot'],old);self.assertEqual(returned[m.FIELD]['originalSelectionLimit'],2);self.assertEqual(returned[m.FIELD]['maximumAdditionalSelectionAttempts'],1);self.assertEqual(launch,[old['id']]);m.start(payload,{'id':'p'},e);self.assertEqual(launch,[old['id']])
 def test_unknown_recovery_intent_never_replayed(self):
  b=fixture();b[m.FIELD]={'phase':'selection_intent','originalSnapshot':fixture()}
  with self.assertRaises(ValueError):m.ensure_main(b,SimpleNamespace())
 def test_no_caller_mask_or_coordinates(self):
  with self.assertRaises(ValueError):m.start({'productId':'p',m.ENTRY:{'sourceTaskId':'a'*32,'confirmed':True,'userInstruction':'ok','mask':[1,2]}},{'id':'p'},SimpleNamespace())

if __name__=='__main__':unittest.main()
