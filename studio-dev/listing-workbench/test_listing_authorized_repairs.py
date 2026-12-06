import copy
import unittest
import listing_jobs as jobs
import listing_authorized_repairs as rounds
import test_listing_prepared_short_review as short_tests
import test_listing_exhausted_review as fixtures


class AuthorizedRoundTests(unittest.TestCase):
    def setUp(self):
        self.case=short_tests.PreparedShortTests();self.case.setUp();self.addCleanup(self.case.doCleanups)
        self.f=self.case.f
        # Isolated captured fixture is assigned to an explicitly authorized product scope.
        self.allowed=rounds.PRODUCTS
        rounds.PRODUCTS={self.f.pid};self.addCleanup(setattr,rounds,'PRODUCTS',self.allowed)
        self.issue={'bullet':3,'kind':'padding','quote':'without adding a second loose sleeve','reason':'isolated remaining issue'}
        self.case.run_review([self.issue])
        self.original_scope=copy.deepcopy(self.f.private()['exhaustedContinuation'])
        self.request={'id':self.f.jid,'requestId':'isolated-quality-round-1','repairUntilPassed':True,
            'authorization':rounds.AUTHORIZATION,'previousScopeId':self.original_scope['id'],
            'reviewReceiptId':self.original_scope['stageResponses'][-1]['receiptId']}

    def answer(self):
        line=self.case.proposal['proposed']['text'].replace(' when you want to layer without adding a second loose sleeve','')
        return fixtures.raw({'revisions':[{'bullet':3,'text':line,'translation':'[袖型] 保留实际宽袖轮廓及贴身内搭建议。'}],'warnings':''},'isolated-authorized-repair')

    def test_round_preserves_failed_scope_and_real_cumulative_count(self):
        self.f.model.side_effect=[self.answer(),fixtures.raw({'issues':[]},'isolated-authorized-review')]
        jobs.continue_exhausted_review(2,self.request);jobs.execute_exhausted_review(2,self.f.jid)
        job=self.f.private();self.assertEqual(job['status'],'applied',job.get('error'))
        self.assertEqual(job['exhaustedContinuation'],self.original_scope)
        scope=job['authorizedRepairRounds'][0];self.assertEqual(scope['phase'],'completed')
        self.assertEqual(scope['limits']['historicalRepairCalls'],3)
        self.assertEqual(scope['limits']['historicalReviewCalls'],5)
        self.assertEqual(job['result']['copy']['generationEngine']['bulletReview']['repairCount'],4)
        self.assertEqual(self.f.model.call_count,3)
        jobs.continue_exhausted_review(2,self.request);self.assertEqual(self.f.model.call_count,3)
        self.f.assert_originals_and_others()

    def test_unknown_round_cannot_replay_or_start_next(self):
        self.f.model.side_effect=TimeoutError('isolated unknown repair')
        jobs.continue_exhausted_review(2,self.request);jobs.execute_exhausted_review(2,self.f.jid)
        job=self.f.private();self.assertEqual(job['authorizedRepairRounds'][0]['pendingOperations'],['repair'])
        jobs.execute_exhausted_review(2,self.f.jid);self.assertEqual(self.f.model.call_count,2)
        next_request=copy.deepcopy(self.request);next_request['requestId']='isolated-next-round'
        next_request['previousScopeId']=job['authorizedRepairRounds'][0]['id']
        with self.assertRaises(ValueError):jobs.continue_exhausted_review(2,next_request)
        self.assertEqual(self.f.private()['exhaustedContinuation'],self.original_scope)

    def test_next_round_requires_latest_review_and_keeps_previous_round(self):
        repair=self.answer();line=__import__('provider').response_json(repair)['revisions'][0]['text']
        issue={'bullet':3,'kind':'padding','quote':line.split('] ',1)[1].split('. ')[0]+'.','reason':'isolated next issue'}
        self.f.model.side_effect=[repair,fixtures.raw({'issues':[issue]},'isolated-review-next')]
        jobs.continue_exhausted_review(2,self.request);jobs.execute_exhausted_review(2,self.f.jid)
        job=self.f.private();scope=copy.deepcopy(job['authorizedRepairRounds'][0])
        next_request={**self.request,'requestId':'isolated-quality-round-2','previousScopeId':scope['id'],'reviewReceiptId':scope['stageResponses'][-1]['receiptId']}
        jobs.continue_exhausted_review(2,next_request)
        current=self.f.private();self.assertEqual(current['authorizedRepairRounds'][0],scope)
        self.assertEqual(current['authorizedRepairRounds'][1]['limits']['historicalRepairCalls'],4)
        self.assertEqual(current['authorizedRepairRounds'][1]['limits']['historicalReviewCalls'],6)

    def test_foreign_owner_and_missing_authorization_rejected(self):
        with self.assertRaises(ValueError):jobs.continue_exhausted_review(1,self.request)
        altered={**self.request,'authorization':''}
        with self.assertRaises(ValueError):jobs.continue_exhausted_review(2,altered)


if __name__=='__main__':unittest.main()
