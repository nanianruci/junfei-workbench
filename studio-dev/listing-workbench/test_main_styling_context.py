import copy,threading,unittest
from unittest.mock import patch
import main_styling_context as context
from test_foreground_main_recovery import original
from image_engine_suite_revision import digest

def candidate():
    task=original();task['request']['brief']='Source facts. '+context.BEFORE+' Keep skirt complete.'
    old=copy.deepcopy(task)
    task['status']='needs_revision';task['results'][0]['image']='actual';task['results'][0]['aspectValid']=True
    task['results'][0]['review'].update(issues=[context.ISSUE],blocking=True)
    task['results'][0]['compositionReview']={'pass':True,'issues':[]}
    task['foregroundNativeFrameRecovery']={'phase':'main_still_needs_revision','originalSnapshot':old,'originalDigest':digest(old),'maximumAdditionalMainReviews':1}
    return task

class ContextTests(unittest.TestCase):
    def test_rejects_actual_defects_pending_and_changed_sources(self):
        self.assertTrue(context.eligible(candidate()))
        for key in ('extra_issue','wrong_colour','composition','pending','changed_request','used'):
            task=candidate()
            if key=='extra_issue':task['results'][0]['review']['issues'].append('bad seam')
            if key=='wrong_colour':task['results'][0]['review']['sourceColourMatched']=False
            if key=='composition':task['results'][0]['compositionReview']['pass']=False
            if key=='pending':task['pending']={'unknown':True}
            if key=='changed_request':task['request']['brief']+='changed'
            if key=='used':task[context.FIELD]={'phase':'completed'}
            with self.subTest(key=key):self.assertFalse(context.eligible(task))

    def setup_task(self):
        task=candidate();launched=[]
        class Engine:
            LOCK=threading.RLock();ACTIVE=set()
            get=staticmethod(lambda tid:task);save=staticmethod(lambda task:None)
            assert_assets=staticmethod(lambda t:None);require_codex=staticmethod(lambda:None)
            asset=staticmethod(lambda url:(None,'byte-sha'));launch=staticmethod(lambda tid:launched.append(tid))
        with patch('foreground_main_recovery.assert_no_image_submissions'),patch('source_main_measurement.verify'):
            context.start({'productId':'p',context.ENTRY:task['id']},{'id':'p'},Engine)
        return task,Engine,launched

    def test_start_is_idempotent_retains_request_and_previous_failed_reviews(self):
        before=candidate();task,engine,launched=self.setup_task()
        context.start({'productId':'p',context.ENTRY:task['id']},{'id':'p'},engine)
        self.assertEqual(launched,[task['id']]);self.assertEqual(task['request'],before['request'])
        self.assertEqual(task['foregroundNativeFrameRecovery'],before['foregroundNativeFrameRecovery'])
        self.assertEqual(task[context.FIELD]['originalResult'],before['results'][0])

    def test_context_changes_only_agent_styling_sentence_and_is_bound_to_image(self):
        task,engine,_=self.setup_task();task[context.FIELD]['phase']='review_intent'
        self.assertEqual(context.review_brief(task,task['results'][0],engine),task['request']['brief'].replace(context.BEFORE,context.AFTER))
        with patch.object(engine,'asset',return_value=(None,'changed')):
            with self.assertRaises(ValueError):context.review_brief(task,task['results'][0],engine)

    def test_full_independent_review_required_once_before_suffix_resume(self):
        for success in (True,False):
            task,engine,_=self.setup_task();before=copy.deepcopy(task['request']);calls=[]
            def review(t,row,source):
                calls.append(source);context.review_brief(t,row,engine)
                row['review']={'blocking':not success,'identityPreserved':True,'issues':[]if success else['real defect']}
            engine.review=staticmethod(review)
            with patch('source_main_candidate_proof.preserved_main_proof'):
                self.assertEqual(context.execute(task,engine),success)
            self.assertEqual(task['request'],before);self.assertEqual(len(calls),1)
            self.assertEqual(task['foregroundNativeFrameRecovery']['maximumAdditionalMainReviews'],1)
            if success:
                self.assertTrue(context.execute(task,engine));self.assertEqual(len(calls),1)
                self.assertTrue(task['sourceSuiteFidelityResume']['useVerifiedMainSourceMask'])
            else:
                self.assertNotIn('sourceSuiteFidelityResume',task)
                with self.assertRaises(ValueError):context.execute(task,engine)

if __name__=='__main__':unittest.main()
