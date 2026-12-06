import copy,unittest
import listing_jobs as jobs
class LineageTests(unittest.TestCase):
 def setUp(self):
  self.job={'id':'j','owner':1,'productId':'p','inputDigest':'new'}
  snapshot={'product':{'packageContents':'1 cardigan'}}
  self.job['formatRecovery']={'id':'b'*32,'scope':'continue_returned_draft_after_package_evidence','originalInputSnapshot':snapshot,
    'originalInputDigest':jobs.digest(snapshot),'receipts':{'initial':{'id':'a'*32,'sha256':'1'*64},'polish':{'id':'c'*32,'sha256':'2'*64}}}
 def test_original_two_and_recovered_seven_keep_actual_distinct_lineage(self):
  fr=self.job['formatRecovery'];first=jobs.exhausted_stage_identity(self.job,fr['receipts']['initial'],0)
  self.assertEqual(first['inputDigest'],fr['originalInputDigest']);self.assertNotIn('formatRecoveryId',first)
  later=jobs.exhausted_stage_identity(self.job,{'id':'d'*32,'sha256':'3'*64},2)
  self.assertEqual(later['inputDigest'],'new');self.assertEqual(later['formatRecoveryId'],fr['id'])
 def test_other_receipt_changed_snapshot_and_unknown_scope_rejected(self):
  for change in ('ref','snapshot','scope'):
   job=copy.deepcopy(self.job);ref=job['formatRecovery']['receipts']['initial']
   if change=='ref':ref={'id':'f'*32,'sha256':'f'*64}
   if change=='snapshot':job['formatRecovery']['originalInputSnapshot']['product']['packageContents']='fake'
   if change=='scope':job['formatRecovery']['scope']='unrecognized'
   with self.assertRaises(ValueError):jobs.exhausted_stage_identity(job,ref,0)
 def test_legacy_identity_unchanged(self):
  self.job.pop('formatRecovery');self.assertEqual(jobs.exhausted_stage_identity(self.job,{},0),{'jobId':'j','owner':1,'productId':'p','inputDigest':'new'})
