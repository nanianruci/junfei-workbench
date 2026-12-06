"""One separately authorized target repair after a returned audit; never a loop."""
import copy,hashlib,json,re,uuid

import listing_editorial_revision as editorial

def bundle(job,jobs,targets):
 import listing_measurement_audit as audit
 records,result,_=audit.bundle(job,jobs);scope=job.get('exhaustedReviewAudit')or{};stages=scope.get('stageResponses')or[]
 if scope.get('phase')!='failed_checks'or len(stages)!=1 or not scope.get('intent'):raise ValueError('只处理原追加审校已完整返回的失败，未知不能接续')
 ref=stages[0];raw=(jobs.DB.parent/'listing-responses'/(ref['receiptId']+'.json')).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=ref['sha256']:raise ValueError('原追加审校回执已变化')
 returned=json.loads(raw);lineage=returned.get('listingTask')or{};expected={'jobId':job['id'],'owner':job['owner'],'productId':job['productId'],'inputDigest':job['inputDigest'],'exhaustedContinuationId':job['exhaustedContinuation']['id'],'exhaustedAuditId':scope['id']}
 if returned.get('purpose')!='listing_bullet_exhausted_audit'or returned.get('market')!=job['market']or any(lineage.get(k)!=v for k,v in expected.items()):raise ValueError('原追加审校身份不符')
 if jobs.digest(result)!=scope.get('repairedCopyDigest'):raise ValueError('原已修订文案变化')
 findings,invalid=jobs.provider.bullet_review_findings(jobs.provider.response_json(returned['response']),result['bullets'],job['exhaustedContinuation']['frozen']['draftKeywordHits'])
 if invalid or not findings or sorted({x['bullet']for x in findings})!=targets:raise ValueError('指定目标与原追加审校实际问题不符')
 frozen=copy.deepcopy(job['exhaustedContinuation']['frozen']);frozen.update(result=result,lastIssues=findings,targetBullets=targets,historicalRepairCount=4)
 frozen['repairInstruction']=jobs.provider.exhausted_repair_instruction(targets)
 frozen['reviewInstruction']+=audit.REVIEW_RULE
 return records+[returned],frozen

def start(owner,data,jobs):
 if data.get('correctTargetInstruction')is True:return correct_request(owner,data,jobs)
 jobs.account(owner)
 new_design=data.get('editorialRevision')
 required=({'id','requestId','editorialRevision','exhaustedContinuationId'} if new_design is not None
           else {'id','requestId','targetAfterAudit','targetBullets','auditId'})
 if(set(data)!=required or not re.fullmatch(r'[A-Za-z0-9_-]{8,100}',str(data.get('requestId','')))
  or (new_design is None and data['targetAfterAudit']is not True)
  or (new_design is not None and (not isinstance(new_design,dict) or set(new_design)!={'userInstruction','topics'}))):
  raise ValueError('追加局部修订参数无效')
 with jobs.LOCK,jobs.database()as conn:
  conn.execute('BEGIN IMMEDIATE');job=jobs.owned(conn,owner,data['id'])
  if job.get('targetAfterAudit'):
   scope=job['targetAfterAudit']
   if scope['requestId']!=data['requestId'] or scope.get('editorialRevision')!=new_design:raise ValueError('已使用该任务的唯一追加局部修订，不能换ID')
   return jobs.public(job,include_result=True,reused=True)
  if new_design is not None:
   if (job.get('exhaustedReviewAudit') or not job.get('exhaustedContinuation',{}).get('id')
    or job['exhaustedContinuation']['id']!=data['exhaustedContinuationId']):raise ValueError('原追加审校身份或已使用次数不符')
   records,frozen=editorial.bundle(job,jobs,new_design);anchor=job['exhaustedContinuation']
  else:
   if job.get('exhaustedReviewAudit',{}).get('id')!=data['auditId']:raise ValueError('原追加审校身份不符')
   targets=jobs.provider.exhausted_targets(data['targetBullets']);records,frozen=bundle(job,jobs,targets);anchor=job['exhaustedReviewAudit']
  revision,state=jobs.workspace(conn)
  live_input=jobs.digest(editorial.verified_snapshot(job,state,jobs) if new_design is not None
   else jobs.input_snapshot(state,jobs.product_for(state,job['productId']),job['market']))
  if new_design is None and live_input!=job['inputDigest']:raise ValueError('原商品/文案发生变化')
  identity=jobs.provider.exhausted_model_identity(jobs.provider.text_settings())
  if identity!=anchor['modelIdentity']:raise ValueError('原模型身份变化')
  job['targetAfterAudit']={'id':uuid.uuid4().hex,'requestId':data['requestId'],'phase':'queued','authorizedAt':jobs.stamp(),
   'frozenSha256':jobs.digest(frozen),'modelIdentity':identity,'stageResponses':[],'intents':{},'history':[],
   'limits':{'targetBullets':frozen['targetBullets'],'additionalRepairCalls':1,'additionalReviewCalls':1,'historicalRepairCalls':4,'historicalReviewCalls':5 if new_design is not None else 6},
   'receiptRefs':[{'id':r['id'],'sha256':r['sha256']}for r in job['exhaustedContinuation']['receipts']]+[{'id':r['receiptId'],'sha256':r['sha256']}for r in job['exhaustedContinuation']['stageResponses']+job.get('exhaustedReviewAudit',{}).get('stageResponses',[])]}
  if new_design is not None:job['targetAfterAudit'].update(editorialRevision=copy.deepcopy(new_design),authorizedInputDigest=live_input)
  job.update(status='queued',runOwner=jobs.RUNTIME,stage='原稿指定五点追加一次局部修订',message='保留原稿回执，仅修订指定条目并进行一次完整独立审校')
  jobs.write_outcome(conn,state,revision,job);jobs.save(conn,job);jobs.ACTIVE.add(job['id'])
 try:jobs.THREAD_FACTORY(target=execute,args=(owner,job['id'],jobs),daemon=True,name='listing-post-audit-'+job['id'][:8]).start()
 except Exception as error:
  jobs.ACTIVE.discard(job['id'])
  with jobs.LOCK,jobs.database()as conn:
   current=jobs.owned(conn,owner,job['id']);current['targetAfterAudit'].update(phase='dispatch_failed',error=str(error));current.update(status='needs_review');jobs.save(conn,current)
  raise
 return jobs.public(job,reused=False)

def _scope(job):
 root=job['targetAfterAudit'];rewrite=root.get('requestedRewrite')or{}
 expanded=rewrite.get('scopeExpansion')or{}
 single=(expanded or rewrite).get('singleRemaining')or{}
 prepared=single.get('preparedReview')or{}
 correction=prepared.get('constraintCorrection')or{}
 return (correction or prepared).get('shortBulletReview')or correction or prepared or single or expanded or rewrite or root.get('requestCorrection')or root


def requested_rewrite(owner, data, jobs):
    jobs.account(owner)
    request = data.get('requestedRewrite')
    required = {'previousEditorialId', 'reviewReceiptId', 'gallerySha256', 'targets', 'topics', 'userInstruction'}
    expanded = isinstance(request, dict) and request.get('scopeExpansion') is True
    single = isinstance(request, dict) and request.get('singleRemaining') is True
    prepared = isinstance(request, dict) and 'preparedBullet' in request
    correction = isinstance(request, dict) and 'removedUnprotectedPhrase' in request
    short = isinstance(request, dict) and request.get('approvedShortBullet') is True
    key = ('shortBulletReview' if short else 'constraintCorrection' if correction else 'preparedReview' if prepared else
           'singleRemaining' if single else 'scopeExpansion' if expanded else 'requestedRewrite')
    if expanded or single:
        required.add(key)
    if prepared:
        required.add('preparedBullet')
    if correction:
        required.add('removedUnprotectedPhrase')
    if short:
        required.add('approvedShortBullet')
    if (set(data) != {'id', 'requestId', 'requestedRewrite'} or not isinstance(request, dict)
            or set(request) != required
            or prepared and (expanded or single) or correction and not prepared
            or short and (not prepared or correction)
            or not re.fullmatch(r'[A-Za-z0-9_-]{8,100}', str(data.get('requestId', '')))
            or not re.fullmatch('[a-f0-9]{64}', str(request.get('gallerySha256', '')))
            or not isinstance(request['userInstruction'], str) or not 20 <= len(request['userInstruction'].strip()) <= 2000
            or len(jobs.provider.exhausted_targets(request['targets'])) != (1 if single or prepared else 3 if expanded else 2)):
        raise ValueError('需要本次用户明确指定的五点和原审校回执')
    with jobs.LOCK, jobs.database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        job = jobs.owned(conn, owner, data['id'])
        parent = job.get('targetAfterAudit') or {}
        if prepared:
            rewrite = parent.get('requestedRewrite') or {}
            parent = (rewrite.get('scopeExpansion') or rewrite).get('singleRemaining') or {}
            if correction or short:
                parent = parent.get('preparedReview') or {}
            if short:
                parent = parent.get('constraintCorrection') or parent
            if request['targets'] != parent.get('limits', {}).get('targetBullets'):
                raise ValueError('仅可复审原已返回的唯一待修正条目')
        elif single:
            editorial_targets = parent.get('limits', {}).get('targetBullets', [])
            rewrite = parent.get('requestedRewrite') or {}
            expanded_scope = rewrite.get('scopeExpansion')
            parent = expanded_scope or rewrite
            eligible_targets = set(parent.get('limits', {}).get('targetBullets', []))
            if not expanded_scope:
                eligible_targets.update(editorial_targets)
            if not set(request['targets']) < eligible_targets:
                raise ValueError('单条改写须来自原已授权修订范围，并由末次审校单独指出')
        elif expanded:
            parent = parent.get('requestedRewrite') or {}
            if parent.get('singleRemaining') or len(set(request['targets']) - set(parent.get('limits', {}).get('targetBullets', []))) != 2:
                raise ValueError('仅接受用户明确新增两个问题条目的修订范围')
        existing = parent.get(key)
        if existing:
            if existing['requestId'] != data['requestId'] or existing['rewriteRequest'] != request:
                raise ValueError('本次明确指定的改写已执行，不能重复提交')
            return jobs.public(job, include_result=True, reused=True)
        if (parent.get('id') != request['previousEditorialId'] or
                not any(row['operation'] == 'review' and row['receiptId'] == request['reviewReceiptId']
                        for row in parent.get('stageResponses', []))):
            raise ValueError('末次完整审校身份不匹配')
        _, frozen = editorial.requested_rewrite_bundle(job, jobs, request)
        revision, state = jobs.workspace(conn)
        live = editorial.requested_rewrite_snapshot(job, state, jobs, request['gallerySha256'])
        identity = jobs.provider.exhausted_model_identity(jobs.provider.text_settings())
        if identity != parent['modelIdentity']:
            raise ValueError('原文案模型或凭据身份变化')
        parent[key] = {
            'id': uuid.uuid4().hex, 'requestId': data['requestId'], 'phase': 'queued', 'authorizedAt': jobs.stamp(),
            'rewriteRequest': copy.deepcopy(request), 'authorizedInputDigest': jobs.digest(live),
            'frozenSha256': jobs.digest(frozen), 'modelIdentity': identity, 'stageResponses': [], 'intents': {}, 'history': [],
            'limits': {'targetBullets': frozen['targetBullets'], 'additionalRepairCalls': 0 if prepared else 1, 'additionalReviewCalls': 1,
                       'historicalRepairCalls': frozen['historicalRepairCount'],
                       'historicalReviewCalls': frozen['historicalRepairCount'] + 1},
            'receiptRefs': copy.deepcopy(parent['receiptRefs']) +
                           [{'id': ref['receiptId'], 'sha256': ref['sha256']} for ref in parent['stageResponses']],
        }
        job.update(status='queued', runOwner=jobs.RUNTIME, stage='按用户指定重写五点条目',
                   message='保留原来全部回执，仅改指定条目并完整复审')
        jobs.write_outcome(conn, state, revision, job)
        jobs.save(conn, job)
        jobs.ACTIVE.add(job['id'])
    try:
        jobs.THREAD_FACTORY(target=execute, args=(owner, job['id'], jobs), daemon=True,
                            name='listing-user-rewrite-' + job['id'][:8]).start()
    except Exception:
        jobs.ACTIVE.discard(job['id'])
        raise
    return jobs.public(job, reused=False)

def wrong_instruction_bundle(job,jobs):
 records,frozen=bundle(job,jobs,job['targetAfterAudit']['limits']['targetBullets']);root=job['targetAfterAudit'];rows=root.get('stageResponses')or[]
 if(root.get('phase')!='failed_checks'or root.get('pendingOperations')or root.get('error')!='五点局部返修包含无效或未指定的条目'
  or len(rows)!=1 or rows[0].get('operation')!='repair'or set(root.get('intents')or{})!={'repair'}):raise ValueError('不是已完整返回且审校未提交的错目标指令失败')
 legacy=copy.deepcopy(frozen);legacy['repairInstruction']=job['exhaustedContinuation']['frozen']['repairInstruction']
 if jobs.digest(legacy)!=root['frozenSha256']or legacy['repairInstruction']==frozen['repairInstruction']:raise ValueError('旧冻结指令与当前目标矛盾的唯一机械证据不符')
 ref=rows[0];raw=(jobs.DB.parent/'listing-responses'/(ref['receiptId']+'.json')).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=ref['sha256']:raise ValueError('原错目标完整回执变化')
 record=json.loads(raw);lineage=record.get('listingTask')or{}
 expected={'jobId':job['id'],'owner':job['owner'],'productId':job['productId'],'inputDigest':job['inputDigest'],'exhaustedContinuationId':root['id'],'targetAfterAuditId':root['id']}
 if record.get('purpose')!='listing_bullet_exhausted_repair'or any(lineage.get(k)!=v for k,v in expected.items()):raise ValueError('错目标回执身份不符')
 returned=jobs.provider.response_json(record['response']);numbers=[r.get('bullet')for r in returned.get('revisions',[])if isinstance(r,dict)]
 if not numbers or any(n in frozen['targetBullets']for n in numbers):raise ValueError('原返回包含目标修订，不允许再次付费')
 frozen['historicalRepairCount']=5
 return records+[record],frozen

def correct_request(owner,data,jobs):
 jobs.account(owner)
 if(set(data)!={'id','requestId','targetAfterAudit','targetBullets','auditId','correctTargetInstruction'}or data['targetAfterAudit']is not True
  or data['correctTargetInstruction']is not True or not re.fullmatch(r'[A-Za-z0-9_-]{8,100}',str(data.get('requestId','')))):raise ValueError('错目标指令接续参数无效')
 with jobs.LOCK,jobs.database()as conn:
  conn.execute('BEGIN IMMEDIATE');job=jobs.owned(conn,owner,data['id']);root=job.get('targetAfterAudit')or{}
  if root.get('requestCorrection'):
   if root['requestCorrection']['requestId']!=data['requestId']:raise ValueError('该错指令已纠正一次，不能换ID')
   return jobs.public(job,include_result=True,reused=True)
  if(data['auditId']!=job['exhaustedReviewAudit']['id']or data['targetBullets']!=root.get('limits',{}).get('targetBullets')):raise ValueError('原审校或目标身份不符')
  records,frozen=wrong_instruction_bundle(job,jobs);revision,state=jobs.workspace(conn)
  if jobs.digest(jobs.input_snapshot(state,jobs.product_for(state,job['productId']),job['market']))!=job['inputDigest']:raise ValueError('原资料发生变化')
  identity=jobs.provider.exhausted_model_identity(jobs.provider.text_settings())
  if identity!=root['modelIdentity']:raise ValueError('原模型身份变化')
  root['requestCorrection']={'id':uuid.uuid4().hex,'requestId':data['requestId'],'phase':'queued','authorizedAt':jobs.stamp(),
   'frozenSha256':jobs.digest(frozen),'modelIdentity':identity,'stageResponses':[],'intents':{},'history':[],
   'limits':{'targetBullets':frozen['targetBullets'],'additionalRepairCalls':1,'remainingOriginallyAuthorizedReviewCalls':1,'historicalRepairCalls':5,'historicalReviewCalls':6},
   'receiptRefs':copy.deepcopy(root['receiptRefs'])+[{'id':root['stageResponses'][0]['receiptId'],'sha256':root['stageResponses'][0]['sha256']}],
   'originalWrongRequestError':root['error'],'wrongCallRetainedInCumulativeCount':True}
  job.update(status='queued',runOwner=jobs.RUNTIME,stage='纠正原目标指令，仅修订指定五点',message='错误调用及原失败保留，审校使用原剩余额度')
  jobs.write_outcome(conn,state,revision,job);jobs.save(conn,job);jobs.ACTIVE.add(job['id'])
 try:jobs.THREAD_FACTORY(target=execute,args=(owner,job['id'],jobs),daemon=True,name='listing-target-fix-'+job['id'][:8]).start()
 except Exception:
  jobs.ACTIVE.discard(job['id']);raise
 return jobs.public(job,reused=False)

def execute(owner,jid,jobs):
 try:
  with jobs.LOCK,jobs.database()as conn:
   job=jobs.owned(conn,owner,jid);scope=_scope(job)
   if job['status']!='queued'or job['runOwner']!=jobs.RUNTIME or scope['phase']!='queued':return
   view=copy.deepcopy(job);view['status']='needs_review'
   if 'rewriteRequest' in scope:records,frozen=editorial.requested_rewrite_bundle(view,jobs,scope['rewriteRequest'])
   elif 'editorialRevision' in scope:records,frozen=editorial.bundle(view,jobs,scope['editorialRevision'])
   elif job['targetAfterAudit'].get('requestCorrection'):records,frozen=wrong_instruction_bundle(view,jobs)
   else:records,frozen=bundle(view,jobs,scope['limits']['targetBullets'])
   if jobs.digest(frozen)!=scope['frozenSha256']:raise ValueError('原待修订稿重建变化')
   scope['phase']='starting';job['status']='running';jobs.save(conn,job)
  continuation_id=scope['id']
  def check(conn):
   current=jobs.owned(conn,owner,jid);s=_scope(current);revision,state=jobs.workspace(conn)
   if 'rewriteRequest' in s:
    snapshot=editorial.requested_rewrite_snapshot(current,state,jobs,s['rewriteRequest']['gallerySha256'])
   elif 'editorialRevision' in s:snapshot=editorial.verified_snapshot(current,state,jobs)
   else:snapshot=jobs.input_snapshot(state,jobs.product_for(state,current['productId']),current['market'])
   if(current['status']!='running'or current['runOwner']!=jobs.RUNTIME or s['id']!=continuation_id
    or jobs.digest(snapshot)!=s.get('authorizedInputDigest',current['inputDigest'])
    or jobs.provider.exhausted_model_identity(jobs.provider.text_settings())!=s['modelIdentity']):raise ValueError('原资料/账号/模型身份变化')
   for ref in s['receiptRefs']:
    if hashlib.sha256((jobs.DB.parent/'listing-responses'/(ref['id']+'.json')).read_bytes()).hexdigest()!=ref['sha256']:raise ValueError('原模型回执发生变化')
   return current,s
  def checkpoint(phase,details):
   with jobs.LOCK,jobs.database()as conn:
    current,s=check(conn);expected={'repair_intent':'starting','repair_returned':'repair_intent','review_intent':'repair_returned','review_returned':'review_intent'}
    if s.get('rewriteRequest',{}).get('preparedBullet'):expected['review_intent']='starting'
    if s['phase']!=expected.get(phase):raise ValueError('原追加修订已提交或阶段不符，不能重放')
    operation,event=phase.split('_',1)
    if event=='intent':
     if operation in s['intents']:raise ValueError('该阶段已有原意图')
     s['intents'][operation]={'at':jobs.stamp(),**copy.deepcopy(details)}
    elif len([r for r in s['stageResponses']if r['operation']==operation and r['receiptId']==details['receiptId']])!=1:raise ValueError('完整回执尚未持久保存')
    s['phase']=phase;s['history'].append({'phase':phase,'at':jobs.stamp(),'details':copy.deepcopy(details)});jobs.save(conn,current)
  def saved(receipt_id,record):
   operation={'listing_bullet_exhausted_repair':'repair','listing_bullet_exhausted_review':'review'}.get(record.get('purpose'))
   with jobs.LOCK,jobs.database()as conn:
    current,s=check(conn)
    if(not operation or s['phase']!=operation+'_intent'or any(r['operation']==operation for r in s['stageResponses'])
      or record.get('listingTask',{}).get('exhaustedContinuationId')!=continuation_id):raise ValueError('追加修订回执身份或调用次数不符')
    raw=(jobs.DB.parent/'listing-responses'/(receipt_id+'.json')).read_bytes();s['stageResponses'].append({'operation':operation,'receiptId':receipt_id,'purpose':record['purpose'],'sha256':hashlib.sha256(raw).hexdigest()});jobs.save(conn,current)
  identity={'jobId':jid,'owner':owner,'productId':job['productId'],'inputDigest':job['inputDigest'],'exhaustedContinuationId':continuation_id,'targetAfterAuditId':continuation_id}
  with jobs.provider.listing_response_scope(identity,saved):
   result=jobs.provider.continue_exhausted_listing(copy.deepcopy(job['inputSnapshot']['product']),job['market'],frozen=frozen,
    initial_raw=records[0]['response'],initial_receipt_id=job['exhaustedContinuation']['receipts'][0]['id'],continuation_id=continuation_id,model_identity=scope['modelIdentity'],checkpoint=checkpoint)
  with jobs.LOCK,jobs.database()as conn:
   current,s=check(conn)
   if s['phase']!='review_returned':raise ValueError('独立审校回执尚未完成')
   jobs.save_result_receipt(job,result)
   s['phase']='completed';current.update(status='ready',result=result,responseReceipt=result.get('responseReceipt'));jobs.safe_apply_result(conn,current)
 except Exception as error:
  with jobs.LOCK,jobs.database()as conn:
   current=jobs.owned(conn,owner,jid)
   if current['status']!='applied':
    s=_scope(current);returned={r['operation']for r in s.get('stageResponses',[])};pending=[x for x in s.get('intents',{})if x not in returned];s.update(phase='unknown'if pending else'failed_checks',pendingOperations=pending,error=str(error)[:2000]);current.update(status='needs_review',error=str(error)[:2000]);revision,state=jobs.workspace(conn);jobs.write_outcome(conn,state,revision,current);jobs.save(conn,current)
 finally:jobs.ACTIVE.discard(jid)
