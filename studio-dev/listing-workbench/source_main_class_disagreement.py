"""Recover a white coat's collapsed inner-layer measurement, on the SAME task.

Cross-class parser evidence proposes a mask only. The original independent
source-mask review and complete main QA still decide ownership and delivery.
"""
import copy,hashlib,json,re,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from image_engine_suite_revision import digest,passed
FIELD='whiteSourceClassRecovery'
ENTRY='resumeWhiteSourceClassDisagreement'
POLICY='white-coat-cross-class-measurement-v1'
INSTANCE='whiteSourceInstanceCorrection'
INSTANCE_ENTRY='correctWhiteSourceGarmentInstance'


def current(task):return task.get(INSTANCE)or task.get(FIELD)or{}


def instance_eligible(task):
    req=task.get('request')or{};scope=task.get(FIELD)or{};qa=(task.get('sourceMainMaskReviews')or{}).get('0')or{}
    return(task.get('status')=='failed'and not task.get(INSTANCE)and scope.get('phase')=='producing'
        and scope.get('photoProductionIntent')is True and bool(scope.get('originalSnapshot'))
        and eligible(scope['originalSnapshot'])and digest(scope['originalSnapshot'])==scope.get('originalDigest')
        and digest(req)==scope.get('requestDigest')and digest(task.get('plan'))==scope.get('planDigest')
        and not any(task.get(k)for k in('results','attempts','pending','automaticCorrections','sourceMainInstanceSelection'))
        and bool((task.get('sourceMainArtifacts')or{}).get('0'))and bool(qa.get('issues'))
        and all(qa.get(k)is True for k in('targetCategoryCorrect','maskExcludesBackground','neutralWhiteBackgroundAlreadyPresent'))
        and qa.get('completeVisibleGarmentRetained')is False and qa.get('maskOnlyTargetGarment')is False)


def eligible(task):
    req=task.get('request')or{}
    return (task.get('status')=='failed' and task.get('error')=='服装主体证据不足'
        and req.get('mode')=='suite' and req.get('count')in(1,7)
        and req.get('mainProductionPolicy')=='original-source-main-v1'
        and req.get('fidelityPolicy',{}).get('garmentKind')=='upper'
        and not req.get('sourceMainBackgroundPolicy') and not task.get(FIELD)
        and task.get('sourceMainProductionStarted')=={'0':True}
        and not any(task.get(k)for k in ('results','attempts','pending','automaticCorrections','sourceMainArtifacts','sourceMainMaskReviews','providerJobId'))
        and len(task.get('plan',{}).get('shots',[]))==req['count']
        and bool(task.get('plannerProposal'))and bool(task.get('sourceDetailContract'))
        and task['plan']['shots'][0].get('apparelKind')=='white'
        and bool(re.search(r'外套|\b(?:coat|jacket)\b',task.get('productName',''),re.I)))


def candidate(source):
    import garment_auto,image_fidelity
    with garment_auto.LOCK:
        human=garment_auto.human_parser().predict(source);cloth=garment_auto.parser().predict(source)
        models={'human':copy.deepcopy(garment_auto.human_parser().manifest),'cloth':copy.deepcopy(garment_auto.parser().manifest)}
    old,receipt=image_fidelity.selection(source,'upper')
    original=np.asarray(old.convert('L'))>8
    alternate=cloth==3
    overlap=alternate&(human==4)
    if (original.mean()>=.05 or alternate.mean()<.2 or overlap.sum()/max(1,alternate.sum())<.8
            or not original.any() or float((cloth[original]==1).mean())<.8):
        raise ValueError('未证实内搭小选区与外套跨类别解析冲突')
    # Reuse the fixed source-pixel refinement and hard skin/accessory protection.
    mask,refinement=image_fidelity.refine_supported(source,overlap)
    area=float((np.asarray(mask)>8).mean())
    if area<.05:raise ValueError('跨类别衣料候选仍不足，未调用复核')
    return mask,{'policy':POLICY,'sourceRgbaSha256':hashlib.sha256(source.convert('RGBA').tobytes()).hexdigest(),
        'oldMaskPixelSha256':hashlib.sha256(old.convert('L').tobytes()).hexdigest(),
        'candidateMaskPixelSha256':hashlib.sha256(mask.convert('L').tobytes()).hexdigest(),
        'oldSelectedFraction':float(original.mean()),'alternateClassFraction':float(alternate.mean()),
        'dualParserSupportedFraction':float(overlap.mean()),'candidateFraction':area,
        'models':models,'refinement':refinement,'originalSelectionReceipt':receipt,
        'maskOwnershipApproved':False,'sourcePhotoEdited':False,'manualCoordinates':False,'qualityThresholdsChanged':False}


def start(data,product,engine):
    instance=INSTANCE_ENTRY in data;entry=INSTANCE_ENTRY if instance else ENTRY;field=INSTANCE if instance else FIELD
    if set(data)!={'productId',entry}or data['productId']!=product['id']or not re.fullmatch('[a-f0-9]{32}',str(data[entry])):
        raise ValueError('须提供当前商品和唯一原任务，不接受手工选点或蒙版')
    with engine.LOCK:
        task=engine.get(data[entry])
        if task['productId']!=product['id']:raise ValueError('原图片任务归属不符')
        if task.get(field):return task
        if task['id']in engine.ACTIVE or not(instance_eligible(task)if instance else eligible(task)):raise ValueError('不符合零出图的内搭选区技术失败')
        engine.assert_assets(task)
        __import__('source_detail_contract').assert_contract(task['sourceDetailContract'],task['request']['referenceSha256'])
        shot=task['plan']['shots'][0];source,sha=engine.asset(task['request']['references'][shot['sourceIndex']])
        if sha!=task['request']['referenceSha256'][shot['sourceIndex']]:raise ValueError('原来源图变化')
        proof={'policy':'native_source_grounded_instance_correction','maximumAutomaticAttempts':2,'previousMaskReview':copy.deepcopy(task['sourceMainMaskReviews']['0'])}if instance else candidate(source)[1]
        engine.require_codex();old=copy.deepcopy(task)
        task[field]={'policy':POLICY,'phase':'queued','originalSnapshot':old,'originalDigest':digest(old),
            'requestDigest':digest(task['request']),'planDigest':digest(task['plan']),'candidate':proof,
            'additionalSourceAnalyses':0,'additionalSuitePlans':0,'mainImageGenerations':0,
            'originalIndependentMaskReviewUnspent':not instance,'historicalIndependentMainMaskReviews':1 if instance else 0,
            'maximumAutomaticSelectionAttempts':2 if instance else 0,
            'oldFailuresAndCountsPreserved':True,'qualityThresholdsChanged':False}
        task.update(status='queued');task.pop('error',None);engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])


def allowed(task):
    scope=current(task)
    return(scope.get('phase')=='producing'and not scope.get('photoProductionIntent'))


def selection(task,source,engine):
    scope=current(task)
    if not allowed(task):raise ValueError('原照片技术接续已经执行或未知，不重试')
    scope['photoProductionIntent']=True;engine.save(task)
    if task.get(INSTANCE):
        import automatic_garment_selection as automatic,app_paths
        def vision(instruction,context,images):
            row={'ordinal':len(scope.setdefault('visionCalls',[]))+1,'state':'intent','contextDigest':digest(context)}
            scope['visionCalls'].append(row);engine.save(task)
            urls=[engine.cache(im)['url']for im in images]
            result=engine.json_model(instruction,context,urls,'white_source_instance_correction_'+str(row['ordinal']))
            row.update(state='returned',resultDigest=digest(result));engine.save(task);return result
        try:
            mask,receipt=automatic.prepare(source,'upper',vision=vision,cache_root=app_paths.DATA/'source-main-instance-selection',
                vision_metadata={'provider':'current_account_codex_tools','taskId':task['id'],'policy':'same_task_white_source_instance_correction'},
                subject={'productName':task['productName'],'role':'source_garment'},
                initial_feedback={'independentMainMaskReview':scope['candidate']['previousMaskReview'],
                    'purpose':'Select complete actual outer coat including its source-visible raised collar; exclude inner black turtleneck, jeans, belt and skin. Preserve all original protections.'},max_attempts=2)
        except automatic.SelectionRejected as error:
            scope['instanceSelection']=copy.deepcopy(error.receipt);engine.save(task);raise
        scope['instanceSelection']=copy.deepcopy(receipt);engine.save(task)
        if receipt.get('verified')is not True or receipt.get('accepted')is not True:raise ValueError('实际外套选区没有通过完整独立复核')
        return mask
    mask,proof=candidate(source)
    if proof!=scope['candidate']:raise ValueError('跨类别候选与原技术接续意图不符')
    return mask


def verify(record,source,mask,engine):
    if record.get('sourceInstanceCorrection'):return verify_instance(record,source,mask,engine)
    task=engine.get(record['taskId']);scope=task[FIELD];old=scope['originalSnapshot']
    if(not eligible(old)or digest(old)!=scope['originalDigest']or digest(task['request'])!=scope['requestDigest']
            or record.get('sourceClassDisagreement')!={'policy':POLICY,'originalTaskId':task['id'],'originalDigest':scope['originalDigest'],'candidate':scope['candidate']}):
        raise ValueError('跨类别测量未绑定原任务和失败')
    expected,proof=candidate(source)
    if proof!=scope['candidate']or expected.tobytes()!=mask.convert('L').tobytes():raise ValueError('跨类别测量不能从原图与固定解析器重放')


def instance_certificate(task):
    scope=task[INSTANCE];receipt=scope['instanceSelection']
    return {'policy':'same_task_white_source_instance_correction','originalTaskId':task['id'],'originalDigest':scope['originalDigest'],
        'selectionReceiptDigest':digest(receipt),'maskPixelSha256':receipt['maskPixelSha256'],'originalIndependentMaskReviews':1,'totalIndependentMaskReviews':2}


def verify_instance(record,source,mask,engine):
    import app_paths,automatic_garment_selection as automatic
    task=engine.get(record['taskId']);scope=task[INSTANCE];old=scope['originalSnapshot'];receipt=scope['instanceSelection']
    if(not instance_eligible(old)or digest(old)!=scope['originalDigest']or digest(task['request'])!=scope['requestDigest']
            or record['sourceInstanceCorrection']!=instance_certificate(task)
            or receipt.get('accepted')is not True or receipt.get('verified')is not True
            or receipt.get('sourcePixelSha256')!=automatic._pixels(source,'RGBA')):
        raise ValueError('外套选区纠正的原任务、失败或源像素不符')
    path=Path(receipt['maskPath']).resolve();root=(app_paths.DATA/'source-main-instance-selection').resolve()
    if not path.is_relative_to(root)or hashlib.sha256(path.read_bytes()).hexdigest()!=receipt['maskPngSha256']:
        raise ValueError('原独立过检实例蒙版文件已变')
    saved=json.loads((path.parent/'receipt.json').read_text('utf-8'))
    if saved!=receipt or automatic._pixels(mask,'L')!=receipt['maskPixelSha256']or Image.open(path).convert('L').tobytes()!=mask.convert('L').tobytes():
        raise ValueError('成图测量未使用原完整实例核实的相同蒙版')


def ensure_main(task,engine):
    scope=current(task);instance=bool(task.get(INSTANCE))
    if scope['phase']=='suite_resuming':return True
    old=scope['originalSnapshot']
    if(scope['phase']!='queued'or not(instance_eligible(old)if instance else eligible(old))or digest(old)!=scope['originalDigest']
            or digest(task['request'])!=scope['requestDigest']or digest(task['plan'])!=scope['planDigest']
            or task.get('results')or (not instance and(task.get('sourceMainArtifacts')or task.get('sourceMainMaskReviews')))
            or (instance and(task.get('sourceMainArtifacts')!=old.get('sourceMainArtifacts')or task.get('sourceMainMaskReviews')!=old.get('sourceMainMaskReviews')))):
        raise ValueError('原图技术接续已开始或证据改变，只查原记录')
    if instance:
        task.setdefault('sourceMainMaskReviewHistory',[]).append({'scope':INSTANCE,'originalReview':copy.deepcopy(task['sourceMainMaskReviews']['0']),'originalArtifacts':copy.deepcopy(task['sourceMainArtifacts']['0'])})
        task.pop('sourceMainArtifacts',None);task.pop('sourceMainMaskReviews',None)
    scope['phase']='producing';task['status']='processing';engine.save(task)
    shot=task['plan']['shots'][0];source=task['request']['references'][shot['sourceIndex']]
    row=__import__('image_engine_source_main').produce(task,shot,source,engine)
    task['results']=[row];scope['phase']='original_main_review';engine.save(task)
    engine.review(task,row,source);engine.save(task)
    if not passed(row):
        scope['phase']='main_needs_revision';task.update(status='needs_revision',completed=time.time());engine.save(task);return False
    from source_main_candidate_proof import preserved_main_proof
    preserved_main_proof(task,row,engine)
    task['sourceSuiteFidelityResume']={'slot':1,'failedSourceIndex':task['plan']['shots'][min(1,len(task['plan']['shots'])-1)]['sourceIndex'],
        'originalTaskDigest':scope['originalDigest'],'originalError':old['error'],'retainedResultsDigest':digest(task['results']),
        'providerSlots':[],'originalCorrectionCount':0,'localAnalysisScope':POLICY,'useVerifiedMainSourceMask':True,
        'newMainImageGenerations':0,'originalPlanAndRequestsUnchanged':True}
    scope['phase']='suite_resuming';engine.save(task);return True
