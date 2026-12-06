"""Resume one known, verified Amazon MAIN repair at local framing only."""
import copy
import time
from image_engine_suite_revision import digest, passed

FIELD = 'foregroundMainComplianceFrameRecovery'


def eligible(task):
    from source_main_cutout import verified,POLICY
    from source_main_foreground_context import target_scope
    req = task.get('request', {})
    amazon=bool(req.get('amazonMainRejectionRepair'))and req.get('count')==1 and task.get('error')=='衣料不是狭长主体，不适用原生比例接续'
    commercial=bool(__import__('commercial_image_review').policy(task))and req.get('mode')=='suite'and req.get('count')==7 and req.get('sourceMainBackgroundPolicy')==POLICY and task.get('error')=='原片缺少完整衣料与原安全边距'and len(task.get('plan',{}).get('shots',[]))==7
    return (task.get('status') == 'failed' and (amazon or commercial)
            and not any(task.get(k) for k in (FIELD, 'pending', 'providerJobId', 'results', 'attempts', 'automaticCorrections'))
            and verified(task.get('sourceMainMaskReviews', {}).get('0'),target_scope=target_scope(task))
            and bool(task.get('sourceMainArtifacts', {}).get('0', {}).get('files', {}).get('whiteComposite')))


def start(data, product, engine):
    tid = data['resumeForegroundMainFraming']
    with engine.LOCK:
        task = engine.get(tid)
        if task.get('productId') != product['id'] or set(data) != {'productId', 'resumeForegroundMainFraming'}:
            raise ValueError('原商品或技术接续字段不符')
        if task.get(FIELD):
            scope=task[FIELD]
            if (task.get('status')!='failed' or task.get('error')!='原片蒙版尺寸或等比取景不符'
                    or scope.get('phase')!='local_framing' or scope.get('technicalResumeHistory')
                    or task.get('results') or task.get('pending') or tid in engine.ACTIVE):return task
            scope['technicalResumeHistory']=[{'at':time.time(),'error':task['error'],'phase':scope['phase'],
                'artifactDigest':digest(task.get('sourceMainArtifacts')),'newImageGenerations':0,'newSourceAnalyses':0}]
            scope['phase']='queued';task.pop('error',None);task['status']='queued';engine.save(task)
            engine.launch(tid)
            return engine.get(tid)
        if tid in engine.ACTIVE or not eligible(task):raise ValueError('原Amazon主图取景结果不符合接续条件')
        engine.assert_assets(task)
        from foreground_main_recovery import assert_no_image_submissions
        assert_no_image_submissions(task)
        original = copy.deepcopy(task)
        task[FIELD] = {'phase': 'queued', 'originalSnapshot': original, 'originalDigest': digest(original),
                       'requestDigest': digest(task['request']), 'oldFailuresAndCountsPreserved': True,
                       'newImageGenerations': 0, 'newSourceAnalyses': 0,
                       'framingAuthorization':copy.deepcopy(__import__('commercial_image_review').policy(task))if task['request']['count']==7 else'original_actual_Amazon_MAIN_rejection',
                       'planDigest':digest(task.get('plan')),'maximumAdditionalMainReviews':1}
        task.pop('error', None);task['status'] = 'queued';engine.save(task)
    engine.launch(tid)
    return engine.get(tid)


def execute(task, engine):
    import source_main_cutout as cutout
    scope = task[FIELD];old = scope['originalSnapshot']
    if scope['phase']=='suite_resuming':return True
    if (scope['phase'] != 'queued' or not eligible(old) or digest(old) != scope['originalDigest']
            or digest(task['request']) != scope['requestDigest'] or task.get('results')):
        raise ValueError('原取景纠正已经开始或原证据变化，只核对原任务')
    artifact = task['sourceMainArtifacts']['0'];files = artifact['files']
    source, sha = engine.asset(artifact['sourceUrl']);mask, mask_sha = engine.asset(files['sourceMask']['url'])
    if sha != artifact['sourceSha256'] or mask_sha != files['sourceMask']['sha256']:
        raise ValueError('原衣料或选区字节变化')
    response = task['sourceMainMaskReviews']['0']
    proof = {'backgroundMatte': artifact['backgroundMatte'], 'foregroundAlphaUrl': files['foregroundAlpha']['url'],
             'foregroundAlphaSha256': files['foregroundAlpha']['sha256'], 'whiteCompositeUrl': files['whiteComposite']['url'],
             'whiteCompositeSha256': files['whiteComposite']['sha256'],
             'geometry': {'independentGarmentBox': response['garmentBox']}, 'response': response}
    white = cutout.verify_matte(proof, engine, source, mask)
    scope['phase'] = 'local_framing';engine.save(task)
    shot = task['plan']['shots'][0]
    row = cutout.finish(task, shot, artifact['sourceUrl'], mask, white, response, engine)
    if task['request']['count']==7:
        row['shot']['camera']='Actual source pose; complete sold garment under user-authorized commercial framing, exact uniform scale, no lost garment pixels or redraw.'
    task['results'] = [row];scope['phase'] = 'independent_review';engine.save(task)
    engine.review(task, row, artifact['sourceUrl'])
    if passed(row)and task['request']['count']==7:
        __import__('source_main_candidate_proof').preserved_main_proof(task,row,engine)
        task['sourceSuiteFidelityResume']={'slot':1,'failedSourceIndex':old['plan']['shots'][1]['sourceIndex'],'originalTaskDigest':scope['originalDigest'],'originalError':old['error'],
            'retainedResultsDigest':digest(task['results']),'providerSlots':[],'originalCorrectionCount':len(old.get('automaticCorrections',[])),
            'localAnalysisScope':'user_commercial_verified_foreground_framing','useVerifiedMainSourceMask':True,'newMainImageGenerations':0,'originalPlanAndRequestsUnchanged':True}
        scope['phase']='suite_resuming';engine.save(task);return True
    scope['phase'] = 'completed' if passed(row) else 'needs_revision'
    task.update(status='completed' if passed(row) else 'needs_revision', completed=time.time())
    engine.save(task)
    return False
