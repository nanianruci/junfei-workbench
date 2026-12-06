"""One same-record local frame repair, retaining every original failure/count.

Only a verified source foreground with a narrow-canvas failure and an unsent
template stopped by the known empty colour-statistics bug can use this entry.
"""
import copy
import re
import time
from contextlib import closing

from image_engine_suite_revision import digest, passed

FIELD='foregroundNativeFrameRecovery'
POLICY='same-record-verified-foreground-native-frame-v1'
SEMANTIC=('identityPreserved','sourceStructureMatched','patternPlacementMatched','sourceColourMatched')


def eligible(base):
    import source_main_cutout as cutout
    req=base.get('request')or{};rows=base.get('results')or[]
    error=str(base.get('error',''))
    if (base.get('status')!='failed' or not error.startswith('OpenCV(')
            or "in function 'cv::kmeans'" not in error or 'K > 0' not in error
            or base.get(FIELD) or base.get('pending') or base.get('providerJobId')
            or base.get('attempts') or base.get('automaticCorrections') or base.get('skuBinding')
            or req.get('mode')!='suite' or req.get('count')!=7
            or req.get('mainProductionPolicy')!='original-source-main-v1'
            or req.get('sourceMainBackgroundPolicy')!=cutout.POLICY
            or req.get('sourceDetailPolicy')!='source-grounded-details-v1'
            or req.get('templateExecutionPolicy')!='official-artwork-v1'
            or len(rows)!=1 or len(base.get('plan',{}).get('shots',[]))!=7
            or base.get('renderPromptFormats') or not req.get('fidelityPolicy')):
        return False
    row=rows[0];review=row.get('review')or{};semantic=review.get('semanticReview')or{}
    composition=row.get('compositionReview')or{};proof=row.get('sourcePixelMainProof')or{}
    shots=base['plan']['shots']
    return (row.get('index')==0 and row.get('productionMethod')=='verified-source-pixel-main-v1'
        and row.get('providerJobId')is None and row.get('sourceMainTaskId')==base['id']
        and row.get('shot',{}).get('apparelKind')=='white'
        and review.get('blocking')is True and semantic.get('blocking')is False
        and semantic.get('issues')==[] and all(semantic.get(k)is True for k in SEMANTIC)
        and all(review.get(k)is True for k in SEMANTIC)
        and composition.get('pass')is False
        and {i.get('code')for i in composition.get('issues',[])}=={'SUBJECT_TOO_SMALL'}
        and proof.get('version')==cutout.CERTIFICATE and proof.get('taskId')==base['id']
        and proof.get('kind')==req['fidelityPolicy'].get('garmentKind')
        and cutout.verified(proof.get('response'))
        and cutout.verified(base.get('sourceMainMaskReviews',{}).get('0'))
        and proof.get('response')==base['sourceMainMaskReviews']['0']
        and shots[1].get('apparelKind')=='seller' and shots[1].get('layout')=='detail'
        and shots[1].get('sourceIndex')==shots[0].get('sourceIndex')
        and bool(shots[1].get('officialTemplate')))


def assert_no_image_submissions(task):
    import image_provider
    prefix='image-engine-'+task['id']+'-%'
    with closing(image_provider.storage())as db:
        rows=list(db.execute('SELECT slot,state FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
                             (task['productId'],prefix)))
    if rows:raise ValueError('存在已发送或未知图片意图，不能使用未提交图位技术接续')


def start(data,product,engine):
    if (set(data)!={'productId','resumeForegroundMainFraming'} or data['productId']!=product['id']
            or not isinstance(data['resumeForegroundMainFraming'],str)
            or not re.fullmatch('[a-f0-9]{32}',data['resumeForegroundMainFraming'])):
        raise ValueError('白底技术接续只接受当前商品和原任务ID')
    tid=data['resumeForegroundMainFraming']
    import foreground_compliance_frame_recovery as compliance
    candidate=engine.get(tid)
    if compliance.eligible(candidate) or candidate.get(compliance.FIELD):return compliance.start(data,product,engine)
    with engine.LOCK:
        task=engine.get(tid)
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if task.get(FIELD):return task
        if tid in engine.ACTIVE or not eligible(task):
            raise ValueError('原任务不符合已核实窄主图和未提交本地取色故障条件')
        engine.assert_assets(task)
        import source_main_measurement as measured,source_main_cutout as cutout,source_detail_contract
        source_detail_contract.assert_contract(task['sourceDetailContract'],task['request']['referenceSha256'])
        proof=task['results'][0]['sourcePixelMainProof'];measured.verify(proof,engine)
        source,source_sha=engine.asset(proof['sourceUrl']);mask,_=engine.asset(proof['sourceMaskUrl'])
        if source_sha!=task['request']['referenceSha256'][task['plan']['shots'][0]['sourceIndex']]:
            raise ValueError('主图证书与原请求的来源不同')
        white=cutout.verify_matte(proof,engine,source,mask)
        from foreground_native_frame import frame
        _,geometry=frame(white,mask,proof['response']['garmentBox'])
        assert_no_image_submissions(task)
        engine.require_codex()
        original=copy.deepcopy(task)
        task[FIELD]={'policy':POLICY,'phase':'queued','originalSnapshot':original,
                     'originalDigest':digest(original),'requestDigest':digest(task['request']),
                     'planDigest':digest(task['plan']),'geometry':geometry,
                     'maximumLocalLayouts':1,'maximumAdditionalMainReviews':1,
                     'newImageGenerationsForMain':0,'newSourceAnalyses':0,'newPlanningCalls':0,
                     'oldFailuresAndCountsPreserved':True,'qualityThresholdsChanged':False}
        task.pop('error',None);task['status']='queued';engine.save(task)
    engine.launch(tid)
    return engine.get(tid)


def ensure_main(task,engine):
    scope=task[FIELD]
    if scope.get('phase')=='suite_resuming':return True
    if scope.get('phase')!='queued':raise ValueError('原主图接续已经开始，只能核对原记录')
    old=scope['originalSnapshot']
    if (not eligible(old) or digest(old)!=scope['originalDigest']
            or digest(task['request'])!=scope['requestDigest'] or digest(task['plan'])!=scope['planDigest']
            or task.get('results')!=old.get('results') or task.get('attempts')!=old.get('attempts')
            or task.get('automaticCorrections')!=old.get('automaticCorrections')):
        raise ValueError('原分镜、请求或失败/次数记录变化，停止接续')
    import cv2,numpy as np
    from PIL import Image
    import source_main_cutout as cutout,source_main_measurement as measured
    from foreground_native_frame import frame
    proof=old['results'][0]['sourcePixelMainProof'];measured.verify(proof,engine)
    source,_=engine.asset(proof['sourceUrl']);mask,_=engine.asset(proof['sourceMaskUrl'])
    white=cutout.verify_matte(proof,engine,source,mask)
    output,geometry=frame(white,mask,proof['response']['garmentBox'])
    if geometry!=scope['geometry']:raise ValueError('原生取景意图与原文件不符')
    scope['phase']='rendering';task['status']='processing';engine.save(task)
    mapped=Image.fromarray(cv2.erode((np.asarray(mask.convert('L'))>240).astype('uint8'),
        np.ones((3,3),'uint8'))*255).crop(tuple(geometry['sourceBox'])).resize(output.size,Image.Resampling.NEAREST)
    image=engine.cache(output);mapped_file=engine.cache(mapped)
    new_proof={k:copy.deepcopy(v)for k,v in proof.items()if k!='digest'}
    new_proof.update(imageUrl=image['url'],imageSha256=image['sha256'],mappedMaskUrl=mapped_file['url'],
                     mappedMaskSha256=mapped_file['sha256'],geometry=geometry)
    certificate=measured.register(new_proof,engine)
    row=copy.deepcopy(old['results'][0])
    for key in ('review','compositionReview','imageSha256'):row.pop(key,None)
    row.update(image=image['url'],width=output.width,height=output.height,sourcePixelMainProof=certificate,
               pixelGeometry=geometry,aspectValid=True,localSourceFrameRevision=POLICY)
    row['shot']['camera']='Actual source perspective and pose; verified complete garment on a native portrait crop with the unchanged three-percent source safety margin and one exact uniform scale.'
    row['automaticMainFraming']={'version':POLICY,'applied':True,'geometry':geometry,'modelGenerationCalls':0}
    task['results']=[row]
    artifact=task['sourceMainArtifacts']['0'];artifact['files'].update(image=image,mappedMask=mapped_file);artifact['geometry']=geometry
    scope.update(phase='review_started',newImageSha256=image['sha256'],newMeasurementDigest=certificate['digest'],mainReviewStarted=True)
    engine.save(task)
    engine.review(task,row,proof['sourceUrl'])
    scope['mainReviewReturned']=True;scope['mainReview']=copy.deepcopy(row.get('review'))
    engine.save(task)
    if not passed(row):
        scope['phase']='main_still_needs_revision';task.update(status='needs_revision',completed=time.time());engine.save(task);return False
    from source_main_candidate_proof import preserved_main_proof
    preserved_main_proof(task,row,engine)
    task['sourceSuiteFidelityResume']={'slot':1,'failedSourceIndex':old['plan']['shots'][1]['sourceIndex'],
        'originalTaskDigest':scope['originalDigest'],'originalError':old['error'],
        'retainedResultsDigest':digest(task['results']),'providerSlots':[],
        'originalCorrectionCount':len(old.get('automaticCorrections',[])),
        'localAnalysisScope':POLICY,'useVerifiedMainSourceMask':True,
        'newMainImageGenerations':0,'originalPlanAndRequestsUnchanged':True}
    scope['phase']='suite_resuming';engine.save(task);return True
