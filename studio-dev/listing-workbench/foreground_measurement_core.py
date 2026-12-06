"""One conservative measurement-only correction; foreground/photo stay fixed."""
import copy,re,time,hashlib
import numpy as np,cv2
from PIL import Image
from image_engine_suite_revision import digest,passed
FIELD='foregroundMeasurementCoreCorrection'
ENTRY='correctForegroundMeasurementCore'
POLICY='single-conservative-measurement-core-v1'
BAD={'maskOnlyTargetGarment','maskExcludesBackground','selectedPixelsSupportedBySource'}

def candidate(mask):
    old=np.asarray(mask.convert('L'))>240
    new=cv2.erode(old.astype('uint8'),np.ones((3,3),'uint8'))>0
    retained=float(new.sum()/old.sum())if old.any()else 0
    if not .98<=retained<1 or (new&~old).any():raise ValueError('单次保守核心处理超出2%计量范围')
    return Image.fromarray(new.astype('uint8')*255),{'policy':POLICY,'kernel':[3,3],'iterations':1,
        'originalPixels':int(old.sum()),'retainedPixels':int(new.sum()),'omittedMeasurementPixels':int((old&~new).sum()),
        'candidatePixelSha256':hashlib.sha256((new.astype('uint8')*255).tobytes()).hexdigest(),
        'manualCoordinates':False,'photoPixelsEdited':0,'foregroundAlphaPixelsEdited':0,'qualityApproved':False}

def eligible(task):
    import source_main_cutout as cutout
    req=task.get('request')or{};qa=(task.get('sourceMainMaskReviews')or{}).get('0')or{}
    issues=qa.get('issues')or[];a=(task.get('sourceMainArtifacts')or{}).get('0')or{}
    return (task.get('status')=='failed'and not task.get(FIELD)and req.get('count')==1
        and req.get('mode')=='suite'and req.get('sourceMainBackgroundPolicy')==cutout.POLICY
        and req.get('sourceMainFramingPolicy')=='verified-foreground-native-frame-v1'
        and req.get('fidelityPolicy',{}).get('garmentKind')=='lower'
        and task.get('sourceMainProductionStarted')=={'0':True}and not a.get('geometry')
        and not any(task.get(k)for k in ('results','attempts','automaticCorrections','pending','providerJobId'))
        and task.get('sourceMainInstanceSelection',{}).get('accepted')is True
        and len(task.get('sourceMainInstanceSelection',{}).get('attempts',[]))==1
        and len(issues)==1 and 'thin selected streak'in issues[0]and 'source background'in issues[0]
        and all(qa.get(k)is (k not in BAD)for k in cutout.FLAGS)and cutout.valid_box(qa.get('garmentBox')))

def old_record(task):
    a=task['sourceMainArtifacts']['0'];files=a['files'];qa=task['sourceMainMaskReviews']['0']
    return {'sourceSha256':a['sourceSha256'],'backgroundMatte':copy.deepcopy(a['backgroundMatte']),
        'foregroundAlphaUrl':files['foregroundAlpha']['url'],'foregroundAlphaSha256':files['foregroundAlpha']['sha256'],
        'whiteCompositeUrl':files['whiteComposite']['url'],'whiteCompositeSha256':files['whiteComposite']['sha256'],
        'geometry':{'independentGarmentBox':qa['garmentBox']},'response':qa}

def protection_mask(record,engine,source,measurement_mask):
    scope=engine.get(record['taskId'])[FIELD];old=scope['originalSnapshot']
    if digest(old)!=scope['originalDigest']or not eligible(old)or record.get(FIELD)!=scope['certificate']:
        raise ValueError('计量核心证书未绑定原失败和单次纠正')
    a=old['sourceMainArtifacts']['0'];file=a['files']['sourceMask'];original,sha=engine.asset(file['url'])
    expected,stats=candidate(original)
    if sha!=file['sha256']or stats!=scope['candidate']or expected.tobytes()!=measurement_mask.convert('L').tobytes():raise ValueError('计量核心不是原mask一次固定收紧')
    original_record=old_record(old)
    for key in ('sourceSha256','backgroundMatte','foregroundAlphaUrl','foregroundAlphaSha256','whiteCompositeUrl','whiteCompositeSha256'):
        if record.get(key)!=original_record[key]:raise ValueError('计量纠正不能改变原前景或白底照片')
    if source.size!=original.size:raise ValueError('原片计量尺寸变化')
    return original

def start(data,product,engine):
    if set(data)!={'productId',ENTRY}or data['productId']!=product['id']or not re.fullmatch('[a-f0-9]{32}',str(data[ENTRY])):raise ValueError('须绑定原商品与主图任务，不接受坐标或蒙版')
    with engine.LOCK:
        task=engine.get(data[ENTRY])
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if task.get(FIELD):return task
        if task['id']in engine.ACTIVE or not eligible(task):raise ValueError('不是有剩余一次额度的细线计量归属失败')
        engine.assert_assets(task)
        a=task['sourceMainArtifacts']['0'];source,_=engine.asset(a['sourceUrl']);mask,sha=engine.asset(a['files']['sourceMask']['url'])
        if sha!=a['files']['sourceMask']['sha256']:raise ValueError('原失败mask变化')
        import source_main_cutout as cutout
        cutout.verify_matte(old_record(task),engine,source,mask)
        _,stats=candidate(mask);engine.require_codex();old=copy.deepcopy(task)
        task[FIELD]={'phase':'queued','originalSnapshot':old,'originalDigest':digest(old),'requestDigest':digest(task['request']),
            'candidate':stats,'maximumAdditionalMaskReviews':1,'totalMaskReviewsAfter':2,'newImageGenerations':0,
            'newSourceAnalyses':0,'newPlanningCalls':0,'qualityThresholdsChanged':False,
            'certificate':{'policy':POLICY,'originalTaskId':task['id'],'originalMaskSha256':sha,'originalReviewDigest':digest(task['sourceMainMaskReviews']['0'])}}
        task.pop('error',None);task['status']='queued';engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    scope=task[FIELD];old=scope['originalSnapshot']
    if scope['phase']!='queued'or digest(old)!=scope['originalDigest']or digest(task['request'])!=scope['requestDigest']:
        raise ValueError('计量纠正已开始或原证据变化，只能对账')
    a=task['sourceMainArtifacts']['0'];files=a['files'];source,_=engine.asset(a['sourceUrl']);mask,_=engine.asset(files['sourceMask']['url'])
    import source_main_cutout as cutout
    white=cutout.verify_matte(old_record(old),engine,source,mask);new,stats=candidate(mask)
    if stats!=scope['candidate']:raise ValueError('单次计量核心与意图不同')
    overlay=source.convert('RGB').copy();overlay.paste('#ff1478',(0,0,*source.size),new.point(lambda v:round(v*.38)))
    files['sourceMask']=engine.cache(new);files['overlay']=engine.cache(overlay)
    a['noise']={'originalNoiseEvidence':copy.deepcopy(a['noise']),'conservativeMeasurementCorrection':stats}
    scope['phase']='mask_review_intent';task['status']='reviewing';engine.save(task)
    response=engine.json_model(__import__('source_main_foreground_context').instruction(),
        {'kind':a['kind'],'sourceSize':list(source.size),'measurementCorrection':stats,'priorApprovalAssumed':False},
        [a['sourceUrl'],files['sourceMask']['url'],files['overlay']['url'],files['foregroundAlpha']['url'],files['whiteComposite']['url']],
        'independent_source_foreground_measurement_core_correction')
    scope['newMaskReview']=copy.deepcopy(response);task['sourceMainMaskReviews']['0']=response;engine.save(task)
    if not cutout.verified(response):
        scope['phase']='mask_still_rejected';task.update(status='needs_revision',completed=time.time());engine.save(task);return
    row=cutout.finish(task,task['plan']['shots'][0],a['sourceUrl'],new,white,response,engine)
    task['results']=[row];scope['phase']='main_review_intent';engine.save(task)
    engine.review(task,row,a['sourceUrl']);scope['phase']='completed'
    task.update(status='completed'if passed(row)else'needs_revision',completed=time.time());engine.save(task)
