import copy,unittest,sqlite3
from unittest.mock import patch
from PIL import Image,ImageDraw
import commercial_image_review as commercial
import foreground_compliance_frame_recovery as recovery
import source_main_cutout as cutout
from foreground_native_frame import frame,reconstruct
from image_engine_suite_revision import digest

def original():
 p={'version':commercial.POLICY,'enabled':True,'source':'user_message','statement':commercial.STATEMENT,'accountId':1,'productId':'p'}
 response={**dict.fromkeys(cutout.FLAGS,True),'issues':[],'observations':'Actual complete top and trousers retained','garmentBox':[.275,.018,.758,.974],'setTopAndTrousersBoxComplete':True}
 return {'id':'a'*32,'productId':'p','status':'failed','error':'原片缺少完整衣料与原安全边距',
  'request':{'mode':'suite','count':7,'sourceMainBackgroundPolicy':cutout.POLICY,'compositionGarmentKind':'set','fidelityPolicy':{'garmentKind':'lower'},'commercialImageReviewPolicy':p},
  'plan':{'shots':[{'index':i,'sourceIndex':0}for i in range(7)]},'sourceMainMaskReviews':{'0':response},
  'sourceMainArtifacts':{'0':{'sourceUrl':'source','sourceSha256':'source-sha','backgroundMatte':{'real':'cached'},'files':{k:{'url':k,'sha256':k+'-sha'}for k in ['sourceMask','foregroundAlpha','whiteComposite']}}}}

class CommercialForegroundFrameTests(unittest.TestCase):
 def test_new_commercial_layout_requires_current_product_authorization(self):
  from foreground_native_frame import COMPLIANCE_VERSION
  data={'sourceMainBackgroundPolicy':cutout.POLICY,'apparelSuite':{'sourceMainFramingPolicy':COMPLIANCE_VERSION}}
  recipe={'mode':'suite','mainProductionPolicy':'original-source-main-v1','apparelSuite':{'counts':{'white':1}},'sourceDetailPolicy':'source-grounded-details-v1','fidelityPolicy':{'garmentKind':'lower'}}
  class Engine:
   @staticmethod
   def db():
    conn=sqlite3.connect(':memory:');conn.execute('create table tasks(body text)');return conn
  with patch('commercial_image_review.authorization',return_value=None):
   with self.assertRaisesRegex(ValueError,'实际用户质检授权'):cutout.freeze_request(data,copy.deepcopy(recipe),'p',Engine())
  auth={'productId':'p','actual':'user-authorized-commercial-policy'}
  with patch('commercial_image_review.authorization',return_value=auth):cutout.freeze_request(data,recipe,'p',Engine())
  self.assertEqual(recipe['sourceMainFramingPolicy'],COMPLIANCE_VERSION)
  self.assertEqual(recipe['sourceMainFramingPolicyAuthorization'],auth)
 def test_actual_reviewed_set_can_resume_margin_failure_but_unknowns_cannot(self):
  self.assertTrue(recovery.eligible(original()))
  for kind in ['missing_set_scope','pending','other_error','old_policy','image_sent']:
   task=original()
   if kind=='missing_set_scope':task['sourceMainMaskReviews']['0']['setTopAndTrousersBoxComplete']=False
   if kind=='pending':task['pending']={'unknown':True}
   if kind=='other_error':task['error']='provider timeout'
   if kind=='old_policy':task['request'].pop('commercialImageReviewPolicy')
   if kind=='image_sent':task['attempts']=[{'providerId':'original'}]
   self.assertFalse(recovery.eligible(task),kind)
 def test_complete_long_outfit_fits_integer_scale_by_expanding_context_only(self):
  source=Image.new('RGB',(900,1200),'white');mask=Image.new('L',source.size)
  ImageDraw.Draw(mask).rectangle((350,550,600,1168),fill=255)
  with self.assertRaisesRegex(ValueError,'安全边距'):frame(source,mask,[.275,.018,.758,.974])
  out,g=frame(source,mask,[.275,.018,.758,.974],compliance=True)
  self.assertGreaterEqual(min(out.size),1600);self.assertLessEqual(max(out.size),4096)
  self.assertEqual(g['selectedGarmentPixelsLost'],0);self.assertEqual(g['scaleX'],g['scaleY']);self.assertIn('integerCanvasFit',g)
  self.assertEqual(reconstruct(source,mask,g).tobytes(),out.tobytes())
 def test_fresh_main_review_is_required_before_original_six_unsubmitted_slots_continue(self):
  for passed in [True,False]:
   task=original();old=copy.deepcopy(task);task[recovery.FIELD]={'phase':'queued','originalSnapshot':old,'originalDigest':digest(old),'requestDigest':digest(task['request'])}
   class Engine:
    save=staticmethod(lambda t:None)
    asset=staticmethod(lambda u:(Image.new('RGB',(10,10)),u+'-sha'))
    @staticmethod
    def review(task,row,source):row.update(review={'blocking':not passed,'identityPreserved':True,'issues':[]if passed else['actual error']},compositionReview={'pass':passed})
   row={'index':0,'shot':{},'image':'new-main','aspectValid':True}
   with patch('source_main_cutout.verify_matte',return_value=Image.new('RGB',(10,10))),patch('source_main_cutout.finish',return_value=row),patch('source_main_candidate_proof.preserved_main_proof')as proof:
    result=recovery.execute(task,Engine())
   self.assertEqual(result,passed);self.assertEqual(task[recovery.FIELD]['originalSnapshot'],old);self.assertEqual(task['request'],old['request'])
   if passed:self.assertEqual(task['sourceSuiteFidelityResume']['slot'],1);proof.assert_called_once()
   else:self.assertNotIn('sourceSuiteFidelityResume',task);self.assertEqual(task['status'],'needs_revision');proof.assert_not_called()
