"""User-authorized serial repair rounds. Returned failures persist; unknowns never replay."""
import copy
import hashlib
import json
import re
import uuid

AUTHORIZATION = '反修不限次数 修好为准'
PRODUCTS = {'IMP-US-B0HLVG53W3','IMP-US-B0HQCPSWYJ'}


def current(job):
    rounds = job.get('authorizedRepairRounds') or []
    return rounds[-1] if rounds else job.get('exhaustedContinuation') or {}


def replay(job,jobs,stop_before=None):
    """Derive the last reviewed candidate exclusively from immutable returned stages."""
    root = job['exhaustedContinuation']
    records,frozen,_ = jobs.exhausted_receipt_bundle(job,root['receipts'],target_bullets=[3])
    frozen = __import__('listing_prepared_short_review').prepare(frozen,root['preparedProposal'],jobs.provider,records)
    scopes = [root]+job.get('authorizedRepairRounds',[])
    prior_refs = []
    repair_count,review_count = 3,4
    for index,scope in enumerate(scopes):
        if scope['id']==stop_before:
            if jobs.digest(frozen)!=scope['frozenSha256']:
                raise ValueError('本轮冻结稿与原历史完整重建不符')
            return frozen,records,prior_refs,repair_count,review_count
        if (scope.get('phase')!='failed_checks' or scope.get('pendingOperations')
                or scope.get('error')!='一次新审校仍有有效问题或无效引用，已停在原任务，不追加返修'
                or jobs.digest(frozen)!=scope['frozenSha256']):
            raise ValueError('仅接续已完整返回的真实审校失败；未知、格式失败或完成稿不可重放')
        prepared = frozen.get('preparedBullet')
        expected_ops=['review']if prepared else['repair','review']
        steps=scope.get('stageResponses',[])
        if [row['operation']for row in steps]!=expected_ops:
            raise ValueError('已返回的返修/审校链不完整')
        returned=[]
        for row in steps:
            rid=row['receiptId']
            if not re.fullmatch('[a-f0-9]{32}',rid):raise ValueError('原回执ID无效')
            raw=(jobs.DB.parent/'listing-responses'/(rid+'.json')).read_bytes()
            record=json.loads(raw);lineage=record.get('listingTask',{})
            identity={'jobId':job['id'],'owner':job['owner'],'productId':job['productId'],
                'inputDigest':job['inputDigest'],'exhaustedContinuationId':scope['id']}
            if (hashlib.sha256(raw).hexdigest()!=row['sha256']
                    or any(lineage.get(k)!=v for k,v in identity.items())
                    or record.get('market')!=job['market']
                    or record.get('purpose')!='listing_bullet_exhausted_'+row['operation']
                    or record['response']['choices'][0].get('finish_reason')!='stop'):
                raise ValueError('历史返修回执SHA、完整返回或原任务身份不符')
            returned.append(record);prior_refs.append({'id':rid,'sha256':row['sha256']})
        candidate=copy.deepcopy(frozen['result'])
        revision={'revisions':[prepared]}if prepared else jobs.provider.response_json(returned[0]['response'])
        candidate['bullets'],translated=jobs.provider.merge_bullet_revisions(candidate['bullets'],candidate.get('translations',{}).get('bullets',''),
            frozen['targetBullets'],revision.get('revisions'),require_translation=True)
        if translated:candidate.setdefault('translations',{})['bullets']=translated
        jobs.provider._assert_exhausted_fields_fixed(candidate,frozen)
        jobs.provider._assert_exhausted_keyword_positions(frozen['result']['bullets'],candidate['bullets'],frozen['facts']['keywordPlan'])
        valid,invalid=jobs.provider.bullet_review_findings(jobs.provider.response_json(returned[-1]['response']),candidate['bullets'],frozen['draftKeywordHits'])
        if invalid or not valid:raise ValueError('最后原审校没有可定位的真实问题，需核对而非新付费')
        repair_count+=int(not prepared);review_count+=1
        targets=sorted({row['bullet']for row in valid})
        frozen.update(result=candidate,lastIssues=valid,targetBullets=targets,historicalRepairCount=repair_count,
            repairInstruction=jobs.provider.exhausted_repair_instruction(targets),completeOriginalFormatting=True,authorizedRepairUntilPassed=True)
        frozen.pop('preparedBullet',None)
        # The deletion-only exception remains limited to the originally approved bullet3.
        records+=returned
    return frozen,records,prior_refs,repair_count,review_count


def start(owner,data,jobs):
    jobs.account(owner)
    if (set(data)!={'id','requestId','repairUntilPassed','authorization','previousScopeId','reviewReceiptId'}
            or data['repairUntilPassed']is not True or data['authorization']!=AUTHORIZATION
            or not re.fullmatch('[A-Za-z0-9_-]{8,100}',str(data.get('requestId','')))):
        raise ValueError('须保留本次用户修好为准的授权与上一真实审校ID')
    signature=jobs.digest(data)
    with jobs.LOCK,jobs.database()as conn:
        conn.execute('BEGIN IMMEDIATE');job=jobs.owned(conn,owner,data['id']);jobs.recover(conn,job)
        rounds=job.get('authorizedRepairRounds',[])
        for scope in rounds:
            if scope.get('requestSignature')==signature:return jobs.public(job,include_result=True,reused=True)
        previous=current(job)
        if (job['productId']not in PRODUCTS or job['status']!='needs_review' or job.get('result')or jobs.result_path(job).exists()
                or previous.get('id')!=data['previousScopeId'] or not previous.get('stageResponses')
                or previous['stageResponses'][-1]['receiptId']!=data['reviewReceiptId']):
            raise ValueError('只接续本次两款原文案的最新已返回审校')
        revision,state=jobs.workspace(conn)
        if jobs.digest(jobs.input_snapshot(state,jobs.product_for(state,job['productId']),job['market']))!=job['inputDigest']:
            raise ValueError('原商品事实或文案已变，不继续旧稿付费')
        frozen,records,refs,repairs,reviews=replay(job,jobs)
        identity=jobs.provider.exhausted_model_identity(jobs.provider.text_settings())
        if identity!=previous['modelIdentity']:raise ValueError('模型身份改变')
        scope={'id':uuid.uuid4().hex,'scope':'user_authorized_repair_until_passed','authorizedRepairRound':len(rounds)+1,
            'authorization':data['authorization'],'requestId':data['requestId'],'requestSignature':signature,'authorizedAt':jobs.stamp(),
            'previousScopeId':previous['id'],'previousReviewReceiptId':data['reviewReceiptId'],
            'receipts':copy.deepcopy(job['exhaustedContinuation']['receipts']),'priorReceiptRefs':refs,
            'frozen':frozen,'frozenSha256':jobs.digest(frozen),'modelIdentity':identity,
            'limits':{'targetBullets':frozen['targetBullets'],'repairCalls':1,'freshReviewCalls':1,'initialCalls':0,'polishCalls':0,
                'historicalRepairCalls':repairs,'historicalReviewCalls':reviews,'totalRepairLimit':None,'userAuthorizedUntilPassed':True},
            'phase':'queued','intents':{},'stageResponses':[],'history':[]}
        job.setdefault('authorizedRepairRounds',[]).append(scope)
        job.update(status='queued',runOwner=jobs.RUNTIME,stage='原稿按最新问题继续返修',message='用户已授权修好为准；逐轮保存原失败和累计次数')
        jobs.write_outcome(conn,state,revision,job);jobs.save(conn,job);jobs.ACTIVE.add(job['id'])
    try:jobs.THREAD_FACTORY(target=jobs.execute_exhausted_review,args=(owner,job['id']),daemon=True,name='listing-authorized-'+job['id'][:8]).start()
    except Exception as error:
        jobs.ACTIVE.discard(job['id'])
        with jobs.LOCK,jobs.database()as conn:
            job=jobs.owned(conn,owner,job['id']);current(job).update(phase='dispatch_failed',error=str(error));job.update(status='needs_review');jobs.save(conn,job)
        raise
    return jobs.public(job,reused=False)
