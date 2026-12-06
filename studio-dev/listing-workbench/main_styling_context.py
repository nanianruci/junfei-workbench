"""One unchanged-pixel review correcting an agent-added styling visibility rule.

This does not enlarge the native framing allowance or change image QA. The
original full brief, failed review and all attempt counts remain immutable.
"""
import copy,re,time
from image_engine_suite_revision import digest,passed

FIELD='mainStylingContextReview'
ENTRY='reconcileMainStylingContext'
ISSUE="The white main keeps the complete skirt, but the crop removes nearly all of the source wearer's long wavy hair and cuts off her boots, contrary to the wearing-image requirements."
BEFORE="Every wearing image must show the SAME actual source woman visible in the real black front: same long wavy brown hair, actual body build, black top and boots, with a matching neck-down upper crop. Her face is OUTSIDE the actual reference and must remain outside EVERY output; do not invent any new face or full head. Same person also applies to wearing panels in detail images and each real colour main."
AFTER="Every identifiable wearer must remain the SAME actual source woman. Her face is outside the actual source and must stay outside every output. For this original-pixel white main, natural photographic framing may exclude hair, boots or styling accessories; no replacement person or new body part is permitted. Independently verify all visible body and styling against the source, the complete skirt from waistband to hem, true colour, structure, texture, source pixel proof and normal composition."

def eligible(task):
    scope=task.get('foregroundNativeFrameRecovery')or{};rows=task.get('results')or[]
    if (task.get('status')!='needs_revision' or task.get(FIELD) or task.get('pending')
            or scope.get('phase')!='main_still_needs_revision' or len(rows)!=1
            or task.get('attempts') or task.get('automaticCorrections') or task.get('sourceSuiteFidelityResume')):return False
    row=rows[0];qa=row.get('review')or{}
    return (row.get('index')==0 and row.get('productionMethod')=='verified-source-pixel-main-v1'
        and row.get('sourceMainTaskId')==task['id'] and row.get('providerJobId')is None
        and row.get('compositionReview',{}).get('pass')is True and qa.get('blocking')is True
        and qa.get('issues')==[ISSUE]
        and all(qa.get(k)is True for k in ('identityPreserved','sourceStructureMatched','patternPlacementMatched','sourceColourMatched'))
        and task['request'].get('brief','').count(BEFORE)==1
        and task['request']==scope['originalSnapshot']['request']
        and task['plan']==scope['originalSnapshot']['plan'])

def start(data,product,engine):
    if set(data)!={'productId',ENTRY}or data['productId']!=product['id']or not re.fullmatch('[a-f0-9]{32}',str(data[ENTRY])):
        raise ValueError('主图造型上下文核对只接受当前商品和原任务')
    with engine.LOCK:
        task=engine.get(data[ENTRY])
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if task.get(FIELD):return task
        if task['id']in engine.ACTIVE or not eligible(task):raise ValueError('仅核对衣料与构图已过检、唯一失败为代理额外头发靴子要求的原片主图')
        engine.assert_assets(task)
        from foreground_main_recovery import assert_no_image_submissions
        assert_no_image_submissions(task)
        import source_main_measurement as measured
        measured.verify(task['results'][0]['sourcePixelMainProof'],engine)
        engine.require_codex()
        task[FIELD]={'phase':'queued','originalResult':copy.deepcopy(task['results'][0]),
            'resultDigest':digest(task['results'][0]),'requestDigest':digest(task['request']),'planDigest':digest(task['plan']),
            'imageSha256':engine.asset(task['results'][0]['image'])[1],
            'normalisedBrief':task['request']['brief'].replace(BEFORE,AFTER),
            'basis':'User requires prominent product with natural cropping and same visible person. Requiring hair and boots in every frame was agent-added, not a supplier fact or user acceptance rule.',
            'maximumContextReviews':1,'newImageGenerations':0,'pixelsChanged':0,'qualityThresholdsChanged':False,
            'originalFramingReviewLimitUnchanged':1}
        task['status']='queued';engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def review_brief(task,row,engine):
    scope=task[FIELD]
    if (scope['phase']!='review_intent' or row['index']!=0 or row.get('productionMethod')!='verified-source-pixel-main-v1'
            or engine.asset(row['image'])[1]!=scope['imageSha256'] or digest(task['request'])!=scope['requestDigest']
            or scope['normalisedBrief']!=task['request']['brief'].replace(BEFORE,AFTER)):
        raise ValueError('原片造型上下文未绑定原请求与实际像素')
    return scope['normalisedBrief']

def execute(task,engine):
    scope=task[FIELD]
    if scope['phase']=='completed' and task['foregroundNativeFrameRecovery']['phase']=='suite_resuming':return True
    row=task['results'][0]
    if (scope['phase']!='queued'or digest(row)!=scope['resultDigest']or digest(task['request'])!=scope['requestDigest']
            or digest(task['plan'])!=scope['planDigest']or engine.asset(row['image'])[1]!=scope['imageSha256']):
        raise ValueError('原图上下文核对已开始或原证据改变，只能对账')
    scope['phase']='review_intent';task['status']='reviewing';engine.save(task)
    engine.review(task,row,row['sourcePixelMainProof']['sourceUrl'])
    if engine.asset(row['image'])[1]!=scope['imageSha256']:raise ValueError('上下文核对不能改像素')
    scope.update(phase='completed',reviewReturned=True,newReview=copy.deepcopy(row['review']),completed=time.time())
    if not passed(row):task.update(status='needs_revision',completed=time.time());engine.save(task);return False
    from source_main_candidate_proof import preserved_main_proof
    preserved_main_proof(task,row,engine)
    recovery=task['foregroundNativeFrameRecovery'];old=recovery['originalSnapshot']
    task['sourceSuiteFidelityResume']={'slot':1,'failedSourceIndex':old['plan']['shots'][1]['sourceIndex'],
        'originalTaskDigest':recovery['originalDigest'],'originalError':old['error'],
        'retainedResultsDigest':digest(task['results']),'providerSlots':[],
        'originalCorrectionCount':len(old.get('automaticCorrections',[])),
        'localAnalysisScope':'verified-source-styling-context-v1','useVerifiedMainSourceMask':True,
        'newMainImageGenerations':0,'originalPlanAndRequestsUnchanged':True}
    recovery['phase']='suite_resuming';engine.save(task);return True
