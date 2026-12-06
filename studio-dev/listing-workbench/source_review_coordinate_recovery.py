"""Resume the unspent second mask review after a proven local units error."""
import copy,time,re
from pathlib import Path
import app_paths
from image_engine_suite_revision import digest,passed
FIELD='sourceReviewCoordinateRecovery'
ENTRY='resumeSourceReviewCoordinateFormat'


def eligible(task):
    from source_review_coordinates import known_failure
    return(task.get('status')=='failed'and known_failure(task.get('sourceMainInstanceSelection')or{})
        and task.get('request',{}).get('sourceMainBackgroundPolicy')=='source-foreground-to-white-v1'
        and task['request'].get('foregroundSelectionPolicy')=='source-main-product-instance-selection-v1'
        and task['request'].get('count')in(1,7)and not task.get(FIELD)
        and task.get('sourceMainProductionStarted')=={'0':True}
        and not any(task.get(k)for k in('results','pending','attempts','automaticCorrections','sourceMainArtifacts','providerJobId'))
        and len(task.get('sourceMainInstanceVision',[]))==3
        and all(r.get('state')=='returned'for r in task['sourceMainInstanceVision'])
        and len(task.get('plan',{}).get('shots',[]))==task['request']['count'])


def start(data,product,engine):
    retry=data.get('repairLocalReplayPath')is True
    if set(data)!=({'productId',ENTRY,'repairLocalReplayPath'}if retry else{'productId',ENTRY})or data['productId']!=product['id']or not re.fullmatch('[a-f0-9]{32}',str(data[ENTRY])):
        raise ValueError('原坐标格式技术接续只接受同商品原任务ID')
    with engine.LOCK:
        task=engine.get(data[ENTRY])
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if task.get(FIELD):
            if not retry:return task
            scope=task[FIELD]
            from source_review_coordinates import path_retry_origin
            if (task['id']in engine.ACTIVE or task['status']!='failed'or scope['phase']!='local_replay_failed'
                or scope.get('pathReplayRetryHistory')or not path_retry_origin(scope.get('replayReceipt')or{})
                or len(task.get('sourceMainInstanceVision',[]))!=4 or any(r['state']!='returned'for r in task['sourceMainInstanceVision'])):
                raise ValueError('不是已知缓存路径读取问题或已有接续/未知调用，不重试')
            __import__('production_quality_policy').assert_business_enabled();engine.assert_assets(task)
            scope['pathReplayRetryHistory']=[{'originalTaskSnapshot':copy.deepcopy(task),'error':task.get('error'),
                'duplicateFirstReviewRetained':copy.deepcopy(task['sourceMainInstanceVision'][-1]),'newGlobalSelectionPlans':0}]
            scope.update(phase='queued',visionCountBeforePathRetry=4);task.update(status='queued');task.pop('error',None);engine.save(task)
            engine.launch(task['id']);return engine.get(task['id'])
        if task['id']in engine.ACTIVE or not eligible(task):raise ValueError('不是已证实的复核像素坐标读取故障，未知或其他失败不接续')
        __import__('production_quality_policy').assert_business_enabled();engine.assert_assets(task)
        __import__('foreground_main_recovery').assert_no_image_submissions(task)
        sel=task['sourceMainInstanceSelection'];folder=Path(sel['runPath']).resolve();cache=(app_paths.DATA/'source-main-instance-selection').resolve()
        if not folder.is_relative_to(cache):raise ValueError('原选区不属于当前账号')
        import automatic_garment_selection as auto
        info=auto.local_failure_resume_info(sel,folder,cache)
        if not info['eligible']or info['reason']!='known_review_pixel_coordinate_format':raise ValueError('原模型计划或复核存在未知请求')
        old=copy.deepcopy(task);task[FIELD]={'phase':'queued','originalSnapshot':old,'originalDigest':digest(old),
            'requestDigest':digest(task['request']),'planDigest':digest(task['plan']),'newGlobalSelectionPlans':0,
            'maximumAdditionalSelectionReviews':1,'originalVisionCalls':3,'oldFailuresAndCountsPreserved':True,
            'qualityThresholdsChanged':False,'rawModelReviewUnchanged':True}
        task.update(status='queued');task.pop('error',None);engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])


def ensure_main(task,engine):
    scope=task[FIELD]
    if scope['phase']=='suite_resuming':return True
    old=scope['originalSnapshot']
    if(scope['phase']!='queued'or not eligible(old)or digest(old)!=scope['originalDigest']
        or digest(task['request'])!=scope['requestDigest']or digest(task['plan'])!=scope['planDigest']):
        raise ValueError('原坐标技术接续已运行或证据变化，只核对原记录')
    import automatic_garment_selection as auto
    from source_main_measurement_purpose import adapt
    shot=task['plan']['shots'][0];url=task['request']['references'][shot['sourceIndex']];source,sha=engine.asset(url)
    if sha!=task['request']['referenceSha256'][shot['sourceIndex']]:raise ValueError('实际源图变化')
    scope['phase']='local_replay_intent';task['status']='processing';engine.save(task)
    def vision(instruction,context,images):
        if context.get('phase')!='automatic_instance_selection_review'and 'numericGate'not in context:
            raise ValueError('原两次计划必须复用，不追加选区分析')
        count=scope.get('visionCountBeforePathRetry',3)
        if len(task['sourceMainInstanceVision'])!=count:raise ValueError('原未用的第二次独立复核已有意图，不重发')
        row={'ordinal':count+1,'phase':'original_second_selection_review','state':'intent'};task['sourceMainInstanceVision'].append(row);engine.save(task)
        instruction,context=adapt(instruction,context)
        result=engine.json_model(instruction,context,[engine.cache(im)['url']for im in images],'source_main_product_instance_'+str(count+1))
        row.update(state='returned',resultDigest=digest(result));engine.save(task);return result
    oldsel=old['sourceMainInstanceSelection']
    try:
        mask,receipt=auto.prepare(source,oldsel['kind'],vision=vision,cache_root=app_paths.DATA/'source-main-instance-selection',
            vision_metadata=oldsel['vision'],subject=oldsel['subject'],max_attempts=2,resume_local_error=True)
    except auto.SelectionRejected as error:
        scope.update(phase='local_replay_failed',replayReceipt=copy.deepcopy(error.receipt));engine.save(task);raise
    scope['replayReceipt']=copy.deepcopy(receipt);task['sourceMainInstanceSelection']=copy.deepcopy(receipt);engine.save(task)
    if not receipt.get('accepted')or not receipt.get('verified'):raise ValueError('原第二次选区没有实际独立通过')
    scope['phase']='foreground_review_intent';engine.save(task)
    import source_main_cutout as cutout
    row=cutout.render_source(task,shot,url,engine,source,sha,oldsel['kind'],mask,receipt)
    task['results']=[row];scope['phase']='main_review_intent';engine.save(task);engine.review(task,row,url);engine.save(task)
    if not passed(row):scope['phase']='main_needs_revision';task['status']='needs_revision';engine.save(task);return False
    task['sourceSuiteFidelityResume']={'slot':1,'failedSourceIndex':shot['sourceIndex'],'originalTaskDigest':scope['originalDigest'],
        'originalError':old['error'],'retainedResultsDigest':digest(task['results']),'providerSlots':[],
        'originalCorrectionCount':len(old.get('automaticCorrections',[])),'localAnalysisScope':FIELD,'useVerifiedMainSourceMask':True,
        'newMainImageGenerations':0,'originalPlanAndRequestsUnchanged':True}
    scope['phase']='suite_resuming';engine.save(task);return True
