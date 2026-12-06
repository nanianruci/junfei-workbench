"""Isolated same-ID deletion review; no live model, data or ERP calls."""
import copy
import hashlib
import json
import unittest
from unittest.mock import patch
import test_listing_exhausted_review as fixtures
import listing_jobs as jobs
import listing_prepared_short_review as short
import provider


class PreparedShortTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.ExhaustedReviewTests(); self.f.setUp(); self.addCleanup(self.f.doCleanups)
        f=self.f
        r=f.records[-1]; value=provider.response_json(r['response']); value['issues'][0]['kind']='padding'
        r['response']=fixtures.raw(value,r['response']['id'])
        raw=json.dumps(r,ensure_ascii=False).encode(); rid=f.refs[-1]['id']
        (f.root/'listing-responses'/(rid+'.json')).write_bytes(raw)
        f.original_bytes[rid]=raw; f.refs[-1]['sha256']=hashlib.sha256(raw).hexdigest()
        f.frozen=provider.reconstruct_exhausted_listing(f.product,'US',f.records)
        before=f.frozen['result']['bullets'].splitlines()[2]; zh=f.frozen['result']['translations']['bullets'].splitlines()[2]
        after=before.replace(' '+value['issues'][0]['quote'],'')
        self.proposal={'productId':f.pid,'originalListingJobId':f.jid,'targetBullet':3,
            'originalRepairReceipt':f.refs[-2],'originalReviewReceipt':f.refs[-1],
            'lastReviewIssue':value['issues'][0],'before':{'text':before,'translation':zh},
            'proposed':{'text':after,'translation':zh[:-5],'characters':len(after)}}
        self.request={'id':f.jid,'requestId':'isolated-prepared-short-once','preparedShortReview':True,
            'authorization':'允许这两条短稿各追加一次审校，保留原记录和次数，继续一款一款推进。',
            'inputDigest':f.job['inputDigest'],'receipts':f.refs,'bulletsSha256':f.frozen['bulletsSha256'],'proposal':self.proposal}

    def run_review(self,issues=None):
        self.f.model.side_effect=[fixtures.raw({'issues':issues or []},'isolated-short-review')]
        jobs.continue_exhausted_review(2,self.request); jobs.execute_exhausted_review(2,self.f.jid)
        return self.f.private()

    def test_one_review_zero_rewrite_and_preserved_history(self):
        job=self.run_review(); self.assertEqual(job['status'],'applied',job.get('error'))
        self.assertEqual(self.f.model.call_count,1); self.f.polish.assert_not_called(); self.f.extra.assert_not_called()
        scope=job['exhaustedContinuation']; self.assertEqual(scope['limits']['repairCalls'],0)
        self.assertEqual(scope['limits']['historicalRepairCalls'],3)
        self.assertEqual([x['operation']for x in scope['stageResponses']],['review'])
        self.assertEqual(job['result']['copy']['bullets'].splitlines()[2],self.proposal['proposed']['text'])
        self.f.assert_originals_and_others()
        jobs.continue_exhausted_review(2,self.request); self.assertEqual(self.f.model.call_count,1)
        altered=copy.deepcopy(self.request); altered['requestId']+='-again'
        with self.assertRaises(ValueError):jobs.continue_exhausted_review(2,altered)

    def test_edited_fact_or_missing_authorization_rejected_before_call(self):
        for key in ('authorization','proposal'):
            data=copy.deepcopy(self.request)
            if key=='authorization':data[key]=''
            else:data[key]['proposed']['text']+=' New fact.'; data[key]['proposed']['characters']=len(data[key]['proposed']['text'])
            with self.assertRaises(ValueError):jobs.continue_exhausted_review(2,data)
        self.f.model.assert_not_called()

    def test_unknown_review_never_replayed(self):
        self.f.model.side_effect=TimeoutError('isolated unknown')
        jobs.continue_exhausted_review(2,self.request); jobs.execute_exhausted_review(2,self.f.jid)
        self.assertEqual(self.f.private()['exhaustedContinuation']['pendingOperations'],['review'])
        jobs.continue_exhausted_review(2,self.request); jobs.execute_exhausted_review(2,self.f.jid)
        self.assertEqual(self.f.model.call_count,1)

    def test_review_failure_retains_response_and_does_not_apply(self):
        job=self.run_review([{'bullet':1,'kind':'padding','quote':self.f.frozen['result']['bullets'].splitlines()[0][-50:],'reason':'isolated issue'}])
        self.assertEqual(job['status'],'needs_review'); self.assertEqual(self.f.model.call_count,1)
        self.assertEqual(job['exhaustedContinuation']['phase'],'failed_checks')
        self.f.assert_originals_and_others()

    def test_other_bullet_minimum_still_enforced(self):
        lines=self.f.frozen['result']['bullets'].splitlines(); lines[0]='[One] short'
        with self.assertRaises(ValueError):provider.validate_bullet_lengths(lines,short_bullet=3)

    def test_format_request_is_journaled_separately(self):
        native=provider.finalize_listing_result
        def with_format(result,market,**kwargs):
            kwargs['format_request']('isolated original title limits',{'fields':{'title':result['title']}})
            return native(result,market,**kwargs)
        self.f.model.side_effect=[fixtures.raw({'issues':[]},'isolated-short-review'),fixtures.raw({'keywords':[]},'isolated-format')]
        with patch.object(provider,'finalize_listing_result',side_effect=with_format):
            jobs.continue_exhausted_review(2,self.request); jobs.execute_exhausted_review(2,self.f.jid)
        job=self.f.private(); self.assertEqual(job['status'],'applied',job.get('error'))
        self.assertEqual([x['operation']for x in job['exhaustedContinuation']['stageResponses']],['review','format_fields'])
        self.assertEqual(self.f.model.call_count,2); self.f.assert_originals_and_others()


if __name__=='__main__':unittest.main()
