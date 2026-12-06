"""One explicitly requested replacement after the user reports no image.

The original provider journal remains unknown and byte-identical. This records
user-reported outcome and a new bounded authorization, never a provider receipt
or a refund. Original source analysis, plan, prompts and failed outputs survive.
"""
import copy,hashlib,json,time
from contextlib import closing
from image_engine_suite_revision import digest,passed

FIELD='retryUserConfirmedNoImage'
VERSION='user-confirmed-no-image-one-replacement-v1'
SCOPE='user-confirmed-no-image-retry-1'

def inspect(task,submission_id,images,engine):
    req=task.get('request',{});pending=task.get('pending')
    if(task.get('status')not in ('submission_unknown','interrupted')or req.get('mode')!='suite'or req.get('count')!=1
        or not req.get('referenceGeneratedMain')or req.get('sourceDetailPolicy')!='source-grounded-details-v1'
        or not task.get('sourceDetailContract')or not task.get('plan')or not pending
        or task.get('results')):
        raise ValueError('只处理有原完整意图、无返回成图的原单色主图未知请求')
    with closing(images.storage())as db:
        rows=db.execute('SELECT id,state,body FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
            (task['productId'],'image-engine-'+task['id']+'-%')).fetchall()
    unknown=[row for row in rows if row[1]=='submission_unknown']
    if len(unknown)!=1 or unknown[0][0]!=submission_id:raise ValueError('原未知图片请求不能唯一对应')
    row=unknown[0];attempt=json.loads(row[2])
    if(attempt.get('slot')!=pending.get('slot')or attempt.get('imageEngineTaskId')!=task['id']
        or any(attempt.get(k)for k in ('externalId','responseReceipt','providerJob','images'))):
        raise ValueError('原请求已有可恢复结果或意图不符，不能按无成图补交')
    prior=task.get('attempts',[]);corrections=task.get('automaticCorrections',[])
    if len(prior)not in (0,1)or len(rows)!=len(prior)+1 or len(corrections)!=len(prior):
        raise ValueError('原图片和未知提交累计次数不符')
    if task.get('providerJobId')and not(len(prior)==1 and task['providerJobId']==prior[0].get('providerJobId')):
        raise ValueError('已有不属于原失败图的提供方结果，应先恢复原回执')
    if prior and(prior[0].get('review',{}).get('blocking')is not True or prior[0].get('index')!=0):
        raise ValueError('原第一次失败成图缺少真实质检')
    expected=[engine.asset(url)[1]for url in pending.get('references',[])]
    if not expected or expected!=pending.get('expectedReferenceSha256')or not pending.get('prompt'):
        raise ValueError('原请求提示词或有序原片文件已改变')
    return {'originalSubmissionId':submission_id,'originalSubmissionBodySha256':hashlib.sha256(row[2].encode()).hexdigest(),
        'originalPending':copy.deepcopy(pending),'originalRequestSha256':digest(req),'originalTaskStatus':task['status'],
        'originalTaskError':task.get('error'),'originalProviderDiagnostic':copy.deepcopy(attempt.get('proxyDiagnostic')),
        'priorSubmissionCount':len(rows),'priorReturnedFailedImageCount':len(prior),'originalCorrections':copy.deepcopy(corrections),
        'originalAttemptsDigest':digest(prior),'shot':copy.deepcopy(prior[0]['shot']if prior else task['plan']['shots'][0])}

def start(data,product,engine):
    import image_provider,source_detail_contract
    grant=data.get(FIELD)
    if(set(data)!={'productId',FIELD}or data['productId']!=product['id']or not isinstance(grant,dict)
        or set(grant)!={'sourceTaskId','originalSubmissionId','confirmedNoImage','userInstruction'}
        or grant.get('confirmedNoImage')is not True or not isinstance(grant.get('userInstruction'),str)
        or not 4<=len(grant['userInstruction'])<=2000):raise ValueError('须记录用户确认无成图并明确要求补生成的原请求')
    with engine.LOCK:
        task=engine.get(grant['sourceTaskId'])
        if task.get('productId')!=product['id']:raise ValueError('原任务不属于当前商品')
        old=task.get('userConfirmedNoImageRetry')
        if old:
            if old['originalSubmissionId']!=grant['originalSubmissionId']or old['userInstruction']!=grant['userInstruction']:
                raise ValueError('已有唯一用户补生成意图，不更换原请求或重复执行')
            return task
        if task['id']in engine.ACTIVE:raise ValueError('原图片任务仍在执行')
        scope=inspect(task,grant['originalSubmissionId'],image_provider,engine)
        engine.assert_assets(task);source_detail_contract.assert_contract(task['sourceDetailContract'],task['request']['referenceSha256']);engine.require_codex()
        scope.update(version=VERSION,phase='queued',userReportedNoImage=True,userInstruction=grant['userInstruction'],authorizedAt=time.time(),
            maximumAdditionalImageSubmissions=2-scope['priorReturnedFailedImageCount'],explicitReplacementSubmissionLimit=1,
            remainingOriginalNormalCorrection=1-scope['priorReturnedFailedImageCount'],normalCorrectionCount=0,
            newSourceAnalyses=0,newPlans=0,originalProviderJournalStateUnchanged=True,
            providerConfirmedNotAccepted=False,oldReservationReleased=False,furtherAutomaticCorrectionAllowed=False,qualityThresholdsChanged=False)
        task['userConfirmedNoImageRetry']=scope;task.pop('error',None);task['status']='queued';engine.save(task);engine.launch(task['id']);return task

def execute(task,engine):
    import image_main_framing
    scope=task['userConfirmedNoImageRetry']
    if(scope.get('phase')!='queued'or scope['originalRequestSha256']!=digest(task['request'])
        or scope['originalAttemptsDigest']!=digest(task.get('attempts',[]))or scope['originalCorrections']!=task.get('automaticCorrections',[])):
        raise ValueError('原输入、失败或唯一补生成意图已改变，只对账')
    engine.assert_assets(task);pending=scope['originalPending']
    if [engine.asset(r)[1]for r in pending['references']]!=pending['expectedReferenceSha256']:raise ValueError('原提交参考字节已改变')
    scope['phase']='submission_intent';engine.save(task)
    result=engine.paid_image(task,pending['prompt'],pending['references'],scope=SCOPE,result_index=0)
    result.update(shot=copy.deepcopy(scope['shot']),automaticAttempt=scope['priorReturnedFailedImageCount']+1,
        userConfirmedNoImageReplacement=True,replacesUnknownSubmissionId=scope['originalSubmissionId'],
        actualImageSubmissionOrdinal=scope['priorSubmissionCount']+1)
    task['results']=[result];scope['replacementProviderJobId']=result['providerJobId'];scope['newProviderJobId']=result['providerJobId'];engine.save(task)
    image_main_framing.apply(result,engine,task['request']['fidelityPolicy']['garmentKind'],native_input=True);engine.save(task)
    source=task['request']['references'][result['shot']['sourceIndex']]
    engine.review(task,result,source);engine.save(task)
    if result.get('review',{}).get('blocking')is True and scope['remainingOriginalNormalCorrection']==1:
        scope['phase']='original_normal_correction_intent';scope['normalCorrectionCount']=1;engine.save(task)
        corrected=engine.automatic_image_correction(task,result,pending['prompt'],pending['references'],source)
        if not corrected:raise ValueError('原剩余一次正常纠正不能接续，保留回执不重发')
        result=corrected;result.update(userConfirmedNoImageReplacement=True,replacesUnknownSubmissionId=scope['originalSubmissionId'],
            actualImageSubmissionOrdinal=scope['priorSubmissionCount']+2)
        scope['newProviderJobId']=result['providerJobId'];engine.save(task)
    scope['phase']='returned_and_reviewed';scope['newImageSubmissions']=1+scope['normalCorrectionCount']
    task.update(status='completed'if passed(result)else'needs_revision',completed=time.time());task.pop('pending',None);engine.save(task)

def verify(task,result,product,engine):
    import image_provider
    scope=task.get('userConfirmedNoImageRetry',{})
    normal=scope.get('normalCorrectionCount',0);prior=scope.get('priorReturnedFailedImageCount',0)
    attempts=task.get('attempts',[]);corrections=task.get('automaticCorrections',[])
    first=attempts[prior]if normal and len(attempts)>prior else result
    if(scope.get('version')!=VERSION or scope.get('phase')!='returned_and_reviewed'
        or scope.get('explicitReplacementSubmissionLimit')!=1 or scope.get('maximumAdditionalImageSubmissions')!=2-prior
        or normal not in(0,1)or normal>scope.get('remainingOriginalNormalCorrection',-1)
        or scope.get('newImageSubmissions')!=1+normal or scope['newImageSubmissions']>scope['maximumAdditionalImageSubmissions']
        or scope.get('userReportedNoImage')is not True or scope.get('providerConfirmedNotAccepted')is not False
        or scope.get('originalProviderJournalStateUnchanged')is not True or scope.get('oldReservationReleased')is not False
        or scope.get('qualityThresholdsChanged')is not False or scope.get('furtherAutomaticCorrectionAllowed')is not False
        or scope['originalRequestSha256']!=digest(task['request'])or scope['originalAttemptsDigest']!=digest(attempts[:prior])
        or scope['originalCorrections']!=corrections[:prior]or len(attempts)!=prior+normal or len(corrections)!=prior+normal
        or task['productId']!=product['id']
        or result.get('providerJobId')!=scope.get('newProviderJobId')or result.get('userConfirmedNoImageReplacement')is not True
        or first.get('providerJobId')!=scope.get('replacementProviderJobId')or first.get('prompt')!=scope['originalPending']['prompt']
        or result.get('references')!=scope['originalPending']['references']
        or normal and(first.get('review',{}).get('blocking')is not True or corrections[-1].get('slot')!=0)):
        raise ValueError('用户一次无成图补生成的原输入、次数或回执不符')
    with closing(image_provider.storage())as db:
        rows=db.execute('SELECT id,slot,state,body FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
            (product['id'],'image-engine-'+task['id']+'-%')).fetchall()
    original=next((r for r in rows if r[0]==scope['originalSubmissionId']),None)
    newest=[r for r in rows if r[1]=='image-engine-'+task['id']+'-0-'+SCOPE]
    correction_rows=[r for r in rows if r[1]=='image-engine-'+task['id']+'-0-automatic-quality-correction-1']if normal else[]
    if(len(rows)!=scope['priorSubmissionCount']+1+normal or not original or original[2]!='submission_unknown'
        or hashlib.sha256(original[3].encode()).hexdigest()!=scope['originalSubmissionBodySha256']
        or len(newest)!=1 or newest[0][2]!='recorded'or json.loads(newest[0][3]).get('externalId')!=first['providerJobId']
        or normal and(len(correction_rows)!=1 or correction_rows[0][2]!='recorded'or json.loads(correction_rows[0][3]).get('externalId')!=result['providerJobId'])):
        raise ValueError('原未知记录或唯一新增补交的真实提供方台账不符')
    return {'version':VERSION,'originalSubmissionId':scope['originalSubmissionId'],'oldJournalPreserved':True,
        'userReportedNoImage':True,'replacementImageSubmissions':1,'originalUnusedNormalCorrectionUsed':normal,
        'additionalImageSubmissions':1+normal,'actualTotalSubmissionCount':len(rows)}
