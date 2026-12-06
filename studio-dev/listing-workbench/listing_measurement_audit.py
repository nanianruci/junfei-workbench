"""One explicitly authorized full audit of immutable, already repaired copy."""
import copy,hashlib,json,re,uuid

REVIEW_RULE='''
Evaluate real shopper sizing guidance separately from internal listing limitations.
A precise, source-supported manual garment measurement tolerance belongs to a
sizing/measurement bullet: it helps compare the chart to an existing garment.
It is not automatically padding merely because it expresses measurement uncertainty.
Check it against confirmed_product_facts. Still flag an invented or exaggerated
tolerance, unrelated material/features, repetitive sizing warnings, redundant
sentences, missing protected phrases and all other original editorial problems.
This rule does not certify any sentence or exempt any bullet from full review.
'''

def returned_bundle(job,jobs):
 p=jobs.provider;scope=job.get('exhaustedContinuation')or{}
 if(job.get('status')!='needs_review'or scope.get('phase')!='failed_checks'or scope.get('pendingOperations')
    or scope.get('error')!='一次新审校仍有有效问题或无效引用，已停在原任务，不追加返修'
    or job.get('result')or jobs.result_path(job).exists()):raise ValueError('只核对已完整返回并停止的原接续审校，未知或完成稿拒绝')
 frozen=scope.get('frozen')
 if not isinstance(frozen,dict)or jobs.digest(frozen)!=scope.get('frozenSha256'):raise ValueError('原冻结稿摘要不符')
 refs=scope.get('receipts',[]);stages=scope.get('stageResponses',[])
 if len(refs)!=9 or [x.get('operation')for x in stages]!=['repair','review']:raise ValueError('原初稿/润色/三次返修/第四次局部修订/审校链不完整')
 records=[]
 for index,ref in enumerate(refs+[{'id':x['receiptId'],'sha256':x['sha256']}for x in stages]):
  if not re.fullmatch('[a-f0-9]{32}',str(ref.get('id',''))):raise ValueError('回执ID无效')
  raw=(jobs.DB.parent/'listing-responses'/(ref['id']+'.json')).read_bytes()
  if hashlib.sha256(raw).hexdigest()!=ref['sha256']:raise ValueError('原回执SHA已变')
  record=json.loads(raw);lineage=record.get('listingTask')or{}
  expected=(jobs.exhausted_stage_identity(job,ref,index)if index<9 else {'jobId':job['id'],'owner':job['owner'],'productId':job['productId'],'inputDigest':job['inputDigest']})
  if record.get('market')!=job['market']or any(lineage.get(k)!=v for k,v in expected.items()):raise ValueError('原回执账号/商品/文案任务不符')
  records.append(record)
 for record,purpose in zip(records[-2:],['listing_bullet_exhausted_repair','listing_bullet_exhausted_review']):
  if record.get('purpose')!=purpose or record['listingTask'].get('exhaustedContinuationId')!=scope['id']:raise ValueError('原局部接续回执身份不符')
 repair=p.response_json(records[-2]['response']);result=copy.deepcopy(frozen['result']);targets=p.exhausted_targets(frozen['targetBullets'])
 result['bullets'],translated=p.merge_bullet_revisions(result['bullets'],result.get('translations',{}).get('bullets',''),targets,repair.get('revisions'),require_translation=True)
 if translated:result.setdefault('translations',{})['bullets']=translated
 p._assert_exhausted_fields_fixed(result,frozen)
 valid,invalid=p.bullet_review_findings(p.response_json(records[-1]['response']),result['bullets'],frozen['draftKeywordHits'])
 return records,result,valid,invalid


def bundle(job,jobs):
 records,result,valid,invalid=returned_bundle(job,jobs)
 frozen=job['exhaustedContinuation']['frozen']
 if invalid or not valid or any(x['kind']!='padding'for x in valid):raise ValueError('本入口只追加核对真实尺码测量说明的padding争议，不自动修稿')
 if not all(re.search(r'manual.*measur|measur.*manual',x['quote'],re.I)for x in valid):raise ValueError('未发现可核对的手工测量说明')
 if not re.search(r'manual.*measur|measur.*manual',frozen['facts'].get('dimensions',''),re.I):raise ValueError('原事实没有手工测量依据')
 return records,result,valid

def start(owner,data,jobs):
 jobs.account(owner)
 if(set(data)!={'id','requestId','reviewOnly','exhaustedContinuationId'}or data['reviewOnly']is not True
    or not re.fullmatch(r'[A-Za-z0-9_-]{8,100}',str(data.get('requestId','')))):raise ValueError('单次追加完整审校参数无效')
 with jobs.LOCK,jobs.database()as conn:
  conn.execute('BEGIN IMMEDIATE');job=jobs.owned(conn,owner,data['id'])
  if job.get('exhaustedReviewAudit'):
   if job['exhaustedReviewAudit']['requestId']!=data['requestId']:raise ValueError('原额外审校已经存在，不能换ID重复调用')
   return jobs.public(job,include_result=True,reused=True)
  if job.get('exhaustedContinuation',{}).get('id')!=data['exhaustedContinuationId']:raise ValueError('原有界接续身份不符')
  records,result,findings=bundle(job,jobs);revision,state=jobs.workspace(conn);product=jobs.product_for(state,job['productId'])
  if jobs.digest(jobs.input_snapshot(state,product,job['market']))!=job['inputDigest']:raise ValueError('原商品/文案已变，未追加审校')
  identity=jobs.provider.exhausted_model_identity(jobs.provider.text_settings())
  if identity!=job['exhaustedContinuation']['modelIdentity']:raise ValueError('原模型或凭据身份改变')
  job['exhaustedReviewAudit']={'id':uuid.uuid4().hex,'requestId':data['requestId'],'phase':'queued','authorizedAt':jobs.stamp(),
   'modelIdentity':identity,'originalError':job['error'],'repairedCopyDigest':jobs.digest(result),'lastFindings':findings,
   'ruleSha256':hashlib.sha256(REVIEW_RULE.encode()).hexdigest(),'stageResponses':[],
   'limits':{'additionalReviewCalls':1,'additionalRepairCalls':0,'historicalRepairCalls':4,'historicalReviewCalls':5}}
  job.update(status='queued',runOwner=jobs.RUNTIME,stage='原修订稿追加一次完整审校',message='原文所有字段不改；保留全部历史调用')
  jobs.write_outcome(conn,state,revision,job);jobs.save(conn,job);jobs.ACTIVE.add(job['id'])
 try:jobs.THREAD_FACTORY(target=execute,args=(owner,job['id'],jobs),daemon=True,name='listing-audit-'+job['id'][:8]).start()
 except Exception as error:
  jobs.ACTIVE.discard(job['id'])
  with jobs.LOCK,jobs.database()as conn:
   current=jobs.owned(conn,owner,job['id']);current['exhaustedReviewAudit'].update(phase='dispatch_failed',error=str(error));current.update(status='needs_review');jobs.save(conn,current)
  raise
 return jobs.public(job,reused=False)

def finish(scope,market,**context):
 import provider as p
 frozen=scope['frozen'];result=copy.deepcopy(scope['repairedResult']);checkpoint=context['checkpoint'];settings=context['settings']
 if context['facts']!=frozen['facts']or context['skill_snapshot']!=frozen['listingSkills']:raise ValueError('原事实或写作规则变化')
 review,receipt=p._exhausted_text_json(frozen['reviewInstruction']+REVIEW_RULE,{'market':market,'bullets':result['bullets'].splitlines(),
  'review_bullets':[1,2,3,4,5],'confirmed_product_facts':context['payload']['confirmed_product_facts'],'draft_bullet_keyword_hits':frozen['draftKeywordHits']},
  market=market,purpose='listing_bullet_exhausted_audit',operation='audit',settings=settings,checkpoint=checkpoint)
 valid,invalid=p.bullet_review_findings(review,result['bullets'],frozen['draftKeywordHits'])
 if valid or invalid:raise ValueError('追加一次完整审校仍未通过，未修改原稿或自动返修：'+json.dumps(valid+invalid,ensure_ascii=False))
 if p.listing_bullet_issues(result['bullets'],market=market,facts=context['facts'],draft_keyword_hits=frozen['draftKeywordHits'],semantic_issues=[]):raise ValueError('原完整五点机械检查未通过')
 p._assert_exhausted_fields_fixed(result,frozen);p._assert_exhausted_keyword_positions(frozen['result']['bullets'],result['bullets'],context['facts']['keywordPlan'])
 result['generationEngine']['exhaustedContinuation']={'id':scope['parentContinuationId'],'historicalRepairCount':3,'additionalRepairCount':1,'freshReviewCount':1,
  'reviewOnlyAudit':{'id':scope['id'],'receiptId':receipt,'additionalReviewCount':1,'additionalRepairCount':0,'originalCopyUnchanged':True}}
 args={k:v for k,v in context.items()if k not in ('settings','checkpoint')}
 args.update(raw=scope['initialRaw'],receipt_id=scope['initialReceiptId'],repair_count=4,settings=settings,allow_paid_repairs=False)
 finished=p.finalize_listing_result(result,market,**args);p._assert_exhausted_fields_fixed(finished['copy'],frozen);return finished

def execute(owner,jid,jobs):
 try:
  with jobs.LOCK,jobs.database()as conn:
   job=jobs.owned(conn,owner,jid);scope=job['exhaustedReviewAudit']
   if job['status']!='queued'or scope['phase']!='queued'or job['runOwner']!=jobs.RUNTIME:return
   old=copy.deepcopy(job);old['status']='needs_review';records,result,_=bundle(old,jobs)
   if jobs.digest(result)!=scope['repairedCopyDigest']:raise ValueError('原修订稿摘要变化')
   scope['phase']='starting';job.update(status='running');jobs.save(conn,job)
  audit_id=scope['id']
  def check(conn):
   current=jobs.owned(conn,owner,jid);a=current['exhaustedReviewAudit'];revision,state=jobs.workspace(conn)
   if(a['id']!=audit_id or current.get('runOwner')!=jobs.RUNTIME or current['status']!='running'
     or jobs.digest(jobs.input_snapshot(state,jobs.product_for(state,current['productId']),current['market']))!=current['inputDigest']
     or jobs.provider.exhausted_model_identity(jobs.provider.text_settings())!=a['modelIdentity']):raise ValueError('追加审校原输入/模型/账号改变')
   return current,a
  def checkpoint(phase,details):
   with jobs.LOCK,jobs.database()as conn:
    current,a=check(conn)
    if phase=='audit_intent'and a['phase']=='starting'and not a.get('intent'):
     a['intent']={'at':jobs.stamp(),**copy.deepcopy(details)};a['phase']='intent'
    elif phase=='audit_returned'and a['phase']=='intent'and len(a['stageResponses'])==1 and a['stageResponses'][0]['receiptId']==details['receiptId']:a['phase']='returned'
    else:raise ValueError('追加审校已提交或阶段不符，不重发')
    jobs.save(conn,current)
  def saved(receipt_id,record):
   with jobs.LOCK,jobs.database()as conn:
    current,a=check(conn)
    if(a['phase']!='intent'or a['stageResponses']or record.get('purpose')!='listing_bullet_exhausted_audit'
      or record.get('listingTask',{}).get('exhaustedAuditId')!=audit_id):raise ValueError('追加审校回执身份不符')
    raw=(jobs.DB.parent/'listing-responses'/(receipt_id+'.json')).read_bytes();a['stageResponses'].append({'receiptId':receipt_id,'sha256':hashlib.sha256(raw).hexdigest(),'purpose':record['purpose']});jobs.save(conn,current)
  identity={'jobId':jid,'owner':owner,'productId':job['productId'],'inputDigest':job['inputDigest'],
   'exhaustedContinuationId':job['exhaustedContinuation']['id'],'exhaustedAuditId':audit_id}
  run={'id':audit_id,'auditOnly':True,'parentContinuationId':job['exhaustedContinuation']['id'],'frozen':job['exhaustedContinuation']['frozen'],
   'repairedResult':result,'initialRaw':records[0]['response'],'initialReceiptId':job['exhaustedContinuation']['receipts'][0]['id'],'modelIdentity':scope['modelIdentity']}
  with jobs.provider.listing_response_scope(identity,saved):
   outcome=jobs.provider.generate_listing(copy.deepcopy(job['inputSnapshot']['product']),job['market'],_exhausted_continuation=run,_stage_checkpoint=checkpoint)
  jobs.save_result_receipt(job,outcome)
  with jobs.LOCK,jobs.database()as conn:
   current,a=check(conn);a['phase']='completed';current.update(status='ready',result=outcome,responseReceipt=outcome.get('responseReceipt'));jobs.safe_apply_result(conn,current)
 except Exception as error:
  with jobs.LOCK,jobs.database()as conn:
   current=jobs.owned(conn,owner,jid)
   if current['status']!='applied':
    a=current.get('exhaustedReviewAudit',{});a.update(phase='unknown'if a.get('intent')and not a.get('stageResponses')else'failed_checks',error=str(error)[:2000]);current.update(status='needs_review',error=str(error)[:2000]);revision,state=jobs.workspace(conn);jobs.write_outcome(conn,state,revision,current);jobs.save(conn,current)
 finally:jobs.ACTIVE.discard(jid)
