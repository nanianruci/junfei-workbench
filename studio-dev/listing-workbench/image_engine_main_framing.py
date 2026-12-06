"""Recover composition-only failure by automatic framing, never new generation."""
import copy,hashlib,json,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,passed,ORDER
VERSION='existing-native-main-framing-v1'

def freeze(source_id,product,engine,gallery,jobs):
    base=engine.get(source_id);req=base.get('request')or{};rows=base.get('results')or[]
    if (base.get('productId')!=product['id']or base.get('status')!='needs_revision'or base.get('pending')
        or req.get('automaticMainFramingRecovery')or req.get('preserveSourcePixels')
        or req.get('mode')!='suite'or req.get('count')!=7
        or [r.get('index')for r in rows]!=list(range(7))
        or [s.get('apparelKind')for s in base.get('plan',{}).get('shots',[])]!=ORDER
        or [i for i,r in enumerate(rows)if not passed(r)]!=[0]):
        raise ValueError('只接续完整七图唯一主图的明确取景失败')
    bad=rows[0];review=bad.get('review')or{};semantic=review.get('semanticReview')or{}
    composition=bad.get('compositionReview')or{}
    if (bad.get('automaticAttempt')!=3 or req.get('authorizedExtraCorrection',{}).get('maximumTotalAttempts')!=3
        or semantic.get('blocking')is not False or semantic.get('issues')
        or any(semantic.get(k)is not True for k in('identityPreserved','sourceStructureMatched','patternPlacementMatched','sourceColourMatched'))
        or composition.get('pass')is not False
        or {x.get('code')for x in composition.get('issues',[])}!={'SUBJECT_TOO_SMALL'}
        or review.get('issues')!=['Technical composition gate: '+x['message']for x in composition['issues']]
        or bad.get('automaticMainFraming')):
        raise ValueError('必须是原保真完整通过、仅主体偏小且没有取景后继的实际主图')
    engine.assert_assets(base)
    groups=gallery.variant_colours.catalog(product);key=gallery.variant_colours.resolve(groups,product.get('masterColor'))
    if req['referenceSha256'][0]not in gallery.source_hash(product,key,groups):raise ValueError('真实母版原片已变化')
    gallery.size_checked(product,req['apparelSuite'],groups)
    for row in rows:
        if row.get('shot',{}).get('apparelKind')!='size':gallery.provider_checked(row,jobs)
        if row.get('shot',{}).get('apparelKind')in('seller','ins'):gallery.template_checked(row)
    variety=base.get('lifestyleSetReview')or{}
    if (variety.get('blocking')is not False or variety.get('issues')or len(variety.get('pairs',[]))!=3
        or any(any(pair.get(k)is not True for k in('sceneDistinct','modelDistinct','presentationDistinct'))for pair in variety['pairs'])):
        raise ValueError('原种草三对复核未通过')
    recipe=copy.deepcopy(req);recipe.pop('authorizedExtraCorrection',None)
    recipe['assetSha256'].update({r['image']:engine.asset(r['image'])[1]for r in rows})
    native=bad.get('rawModelOutput')or bad['raw'];recipe['assetSha256'][native]=engine.asset(native)[1]
    recipe['automaticMainFramingRecovery']={'version':VERSION,'sourceTaskId':source_id,'baseDigest':digest(base),
        'nativeUrl':native,'nativeSha256':engine.asset(native)[1], 'newImageGenerations':0,
        'maximumTotalMainAttempts':3,'qualityThresholdsChanged':False}
    return recipe,base

def start(data,product):
    import image_engine as engine,image_engine_gallery as gallery,image_provider
    if set(data)!={'productId','automaticMainFramingRecovery'}or data['productId']!=product['id']:raise ValueError('自动取景参数无效')
    scope=data['automaticMainFramingRecovery']
    if isinstance(scope,dict)and scope.get('reviewAfterConnectFailure')is True:
        import image_engine_framing_qc_recovery
        return image_engine_framing_qc_recovery.start(data,product)
    if not isinstance(scope,dict)or set(scope)!={'sourceTaskId'}:raise ValueError('自动取景不接受手工坐标或新生图参数')
    if engine.get(scope['sourceTaskId']).get('request',{}).get('count')==1:
        import image_engine_single_main_framing
        return image_engine_single_main_framing.start(data,product)
    with engine.LOCK,closing(engine.db())as connection:
        base=engine.get(scope['sourceTaskId'])
        if base.get('productId')!=product['id']or not base.get('results'):raise ValueError('原任务商品不符')
        rid=hashlib.sha256((VERSION+':'+product['id']+':'+str(base['results'][0].get('providerJobId'))).encode()).hexdigest()
        old=connection.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if old:return json.loads(old[0])
        engine.require_codex()
        recipe,base=freeze(scope['sourceTaskId'],product,engine,gallery,{j['id']:j for j in image_provider.jobs()['jobs']})
        import source_detail_contract as details
        details.assert_contract(base.get('sourceDetailContract'),recipe['referenceSha256'])
        task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product.get('name',''),'requestId':rid,
            'signature':digest(recipe),'version':VERSION,'status':'queued','created':time.time(),'request':recipe,
            'results':[],'humanReviewed':False,'usage':'creative_candidate','skuBinding':None,
            'sourceDetailContract':copy.deepcopy(base['sourceDetailContract'])}
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    if task['request'].get('mainFramingReviewRecovery'):
        import image_engine_framing_qc_recovery
        image_engine_framing_qc_recovery.execute(task,engine);return
    scope=task['request']['automaticMainFramingRecovery']
    if scope.get('version')=='existing-single-main-first-output-framing-v1':
        import image_engine_single_main_framing
        image_engine_single_main_framing.execute(task,engine);return
    base=engine.get(scope['sourceTaskId'])
    if digest(base)!=scope['baseDigest']or task.get('mainFramingConsumed'):raise ValueError('原回执改变或取景已执行，不能重复')
    task.update(plan=copy.deepcopy(base['plan']),results=copy.deepcopy(base['results']),
        attempts=copy.deepcopy(base.get('attempts',[])),automaticCorrections=copy.deepcopy(base.get('automaticCorrections',[])),
        explicitCorrections=copy.deepcopy(base.get('explicitCorrections',[])),lifestyleSetReview=copy.deepcopy(base['lifestyleSetReview']),
        extraCorrectionAudit=copy.deepcopy(base['extraCorrectionAudit']),mainFramingConsumed=True,
        deliveryFramingHistory=[copy.deepcopy(base['results'][0])])
    engine.save(task)
    from image_main_framing import apply
    result=task['results'][0]
    if not apply(result,engine,(task['request'].get('fidelityPolicy')or{})['garmentKind']):
        task.update(status='needs_revision',completed=time.time());engine.save(task);return
    result.pop('review',None);result.pop('compositionReview',None)
    engine.save(task);engine.review(task,result,task['request']['references'][result['shot']['sourceIndex']]);engine.save(task)
    task['mainFramingAudit']={'imageGenerations':0,'totalMainGenerationAttempts':3,'localFramingAttempts':1,
        'unchangedSecondarySlots':[1,2,3,4,5,6],'oldFailuresAndCountsPreserved':True,
        'manualCoordinates':False,'qualityThresholdsChanged':False}
    task.update(status='completed'if all(passed(r)for r in task['results'])else'needs_revision',completed=time.time())
    task.pop('pending',None);engine.save(task)
