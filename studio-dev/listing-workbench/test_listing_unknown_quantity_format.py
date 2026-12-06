import copy,hashlib,json,unittest
from unittest.mock import patch
import listing_unknown_quantity_format as helper
import listing_format_recovery as recovery
import listing_jobs as jobs
import provider
from test_listing_format_recovery import FormatRecoveryTests

class UnknownQuantityTests(unittest.TestCase):
 def setUp(self):
  self.f=FormatRecoveryTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
  with jobs.database() as db:
   rev,state=jobs.workspace(db);p=state['products'][0]
   p.update(packageContents='Corduroy coat',packageContentsEvidence={'source':'supplier_product_presentation','sourceUrl':p['sourceImport']['supplier']['url'],'quantityVerified':False,'observedAt':'2026-12-05T00:00:00Z','raw':'Explicit units-per-package not supplied; MOQ is not packaging quantity'})
   j=jobs.owned(db,2,self.f.job['id']);j['inputSnapshot']=jobs.input_snapshot(state,p,'US');j['inputDigest']=jobs.digest(j['inputSnapshot']);jobs.save(db,j);db.execute('UPDATE workspace SET body=? WHERE id=1',(json.dumps(state),))
  self.identity={k:j[k]for k in('owner','productId','inputDigest')};self.identity['jobId']=j['id'];self.job=j
  self.content={'title':'Original title','bullets':'[Contents] The package contains one corduroy coat. No jeans included.',
    'description':'Corduroy Coat\nMaterial: Polyester\n\n1 Pcs x corduroy coat\n\nNotes:\nOriginal note',
    'zh':'包装内容：一件灯芯绒外套\n1 件 x 灯芯绒外套',
    'translations':{'description':'灯芯绒外套\n面料：涤纶\n1件 x 灯芯绒外套','bullets':'包装内含一件灯芯绒外套。'},'terms':'unchanged'}
  for stage,r in self.f.records.items():
   r['listingTask']=copy.deepcopy(self.identity);r['response']['choices'][0]['message']['content']=json.dumps(self.content,ensure_ascii=False)
   raw=json.dumps(r,ensure_ascii=False).encode();path=self.f.folder/(self.f.refs[stage]['id']+'.json');path.write_bytes(raw);self.f.refs[stage]['sha256']=hashlib.sha256(raw).hexdigest()
  self.request={**self.f.request,'normalizeUnverifiedQuantity':True}

 def test_count_removed_only_and_receipts_immutable(self):
  r=copy.deepcopy(self.f.records['polish']);raw=copy.deepcopy(r)
  derived,proof=helper.normalized(r,'Corduroy coat','US');v=provider.response_json(derived)
  self.assertEqual(r,raw);self.assertEqual(v['title'],self.content['title']);self.assertEqual(v['terms'],'unchanged')
  self.assertIn('Product: corduroy coat',v['description']);self.assertEqual(v['bullets'],'[Contents] The package contains corduroy coat. No jeans included.')
  self.assertIn('产品：灯芯绒外套',v['translations']['description']);self.assertNotIn('一件',v['zh']);self.assertEqual(proof['newRepairCalls'],0)

 def test_same_original_job_resume_and_duplicate_no_replay(self):
  hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in self.f.folder.glob('*.json')}
  answer=copy.deepcopy(self.f.fixture.model.return_value);answer['copy']['generationEngine']={}
  with patch.object(provider,'resume_listing_format',return_value=answer)as resume:
   first=recovery.start(2,self.request);self.assertEqual(first['id'],self.job['id']);self.assertTrue(recovery.start(2,self.request)['reused'])
   recovery.execute(2,first['id']);self.assertEqual(jobs.status(2,first['id'])['status'],'applied');resume.assert_called_once()
   self.assertIn('Product: corduroy coat',provider.response_json(resume.call_args.kwargs['polished_raw'])['description'])
  self.f.fixture.model.assert_not_called();self.assertEqual(hashes,{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in self.f.folder.glob('*.json')})

 def test_known_quantity_cannot_be_stripped(self):
  with self.assertRaises(ValueError):helper.normalized(self.f.records['polish'],'1 piece coat','US')

 def test_changed_product_rejected(self):
  with jobs.database()as db:
   rev,state=jobs.workspace(db);state['products'][0]['material']='different';db.execute('UPDATE workspace SET body=? WHERE id=1',(json.dumps(state),))
  with self.assertRaisesRegex(ValueError,'原资料变化'):recovery.start(2,self.request)

 def test_unknown_receipt_and_extra_stage_rejected(self):
  extra=copy.deepcopy(self.f.records['polish']);extra['purpose']='listing_bullet_review';(self.f.folder/('3'*32+'.json')).write_text(json.dumps(extra),encoding='utf-8')
  with self.assertRaisesRegex(ValueError,'后续响应'):recovery.start(2,self.request)

 def test_no_explicit_unknown_source_proof_rejected(self):
  with jobs.database()as db:
   _,state=jobs.workspace(db);state['products'][0]['packageContentsEvidence'].pop('quantityVerified')
   j=jobs.owned(db,2,self.job['id']);j['inputSnapshot']=jobs.input_snapshot(state,state['products'][0],'US');j['inputDigest']=jobs.digest(j['inputSnapshot'])
  with self.assertRaisesRegex(ValueError,'来源记录'):helper.prepare(j,state,self.f.records,jobs)

 def test_unexpected_quantity_two_rejected(self):
  r=copy.deepcopy(self.f.records['polish']);v=copy.deepcopy(self.content);v['description']=v['description'].replace('1 Pcs','2 Pcs');r['response']['choices'][0]['message']['content']=json.dumps(v)
  with self.assertRaises(ValueError):helper.normalized(r,'Coat','US')

 def test_identity_chain_retains_original_digest(self):
  job=copy.deepcopy(self.job);job['formatRecovery']={'id':'a'*32,'scope':helper.SCOPE,'originalInputSnapshot':copy.deepcopy(job['inputSnapshot']),'originalInputDigest':job['inputDigest'],'receipts':self.f.refs,'unknownQuantityNormalization':{'proof':True}}
  self.assertEqual(jobs.exhausted_stage_identity(job,self.f.refs['initial'],0),self.identity)
  self.assertEqual(jobs.exhausted_stage_identity(job,{},2)['formatRecoveryId'],'a'*32)
  job['inputDigest']='changed'
  with self.assertRaises(ValueError):jobs.exhausted_stage_identity(job,{},2)

if __name__=='__main__':unittest.main()
