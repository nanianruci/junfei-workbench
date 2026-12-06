"""One automatic framing of a truth-passed first output; no image replay."""
import copy,hashlib,json,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,passed
VERSION='existing-single-main-first-output-framing-v1'
MISSING='未识别到该产品的衣服区域，请检查原图是否清晰、主体是否完整'

def freeze(source_id,product,engine,gallery,jobs):
    base=engine.get(source_id);req=base.get('request')or{};rows=base.get('results')or[];prior=base.get('attempts')or[]
    if (base.get('productId')!=product['id']or base.get('status')!='needs_revision'or base.get('pending')
        or req.get('automaticMainFramingRecovery')or req.get('preserveSourcePixels')
        or req.get('mode')!='suite'or req.get('count')!=1 or not req.get('nativeMainFraming')
        or req.get('sourceDetailPolicy')!='source-grounded-details-v1'
        or len(rows)!=1 or len(prior)!=1 or any(r.get('index')!=0 for r in rows+prior)
        or rows[0].get('automaticAttempt')!=2 or prior[0].get('automaticAttempt',1)!=1
        or rows[0].get('providerJobId')==prior[0].get('providerJobId')
        or len(base.get('automaticCorrections',[]))!=1 or base['automaticCorrections'][0].get('slot')!=0
        or rows[0].get('review',{}).get('blocking')is not True):
        raise ValueError('只接续已用原一次纠正、无未知提交的单色主图首次真实输出')
    first=prior[0];review=first.get('review')or{};semantic=review.get('semanticReview')or{};composition=first.get('compositionReview')or{}
    if (first.get('shot',{}).get('apparelKind')!='white' or first.get('aspectValid')is not True
        or semantic.get('blocking')is not False or semantic.get('issues')
        or any(semantic.get(k)is not True for k in('identityPreserved','sourceStructureMatched','patternPlacementMatched','sourceColourMatched'))
        or {x.get('code')for x in composition.get('issues',[])}!={'COMPOSITION_UNAVAILABLE'}
        or len(composition['issues'])!=1 or MISSING not in composition['issues'][0].get('message','')
        or review.get('issues')!=['Technical composition gate: '+x['message']for x in composition['issues']]
        or first.get('automaticMainFraming') or first.get('references')!=rows[0].get('references')):
        raise ValueError('首次输出必须原保真完整通过，且唯一失败为已复现的低分辨率衣料识别')
    engine.assert_assets(base)
    groups=gallery.variant_colours.catalog(product)
    valid={sha for key in groups for sha in gallery.source_hash(product,key,groups)}
    if len(req.get('referenceSha256',[]))!=1 or req['referenceSha256'][0]not in valid:raise ValueError('真实同款色样改变')
    for row in rows+prior:gallery.provider_checked(row,jobs)
    recipe=copy.deepcopy(req);recipe['nativeMainMeasurementPolicy']='original-parser-input-v1'
    for row in rows+prior:
        for url in(row.get('image'),row.get('raw'),row.get('rawModelOutput')):
            if url:recipe['assetSha256'][url]=engine.asset(url)[1]
    recipe['automaticMainFramingRecovery']={'version':VERSION,'sourceTaskId':source_id,'baseDigest':digest(base),
        'selectedProviderJobId':first['providerJobId'],'selectedGenerationAttempt':1,
        'totalImageGenerationAttempts':2,'newImageGenerations':0,'qualityThresholdsChanged':False}
    return recipe,base

def start(data,product):
    import image_engine as engine,image_engine_gallery as gallery,image_provider
    scope=data['automaticMainFramingRecovery']
    with engine.LOCK,closing(engine.db())as connection:
        base=engine.get(scope['sourceTaskId'])
        if base.get('productId')!=product['id']or not base.get('attempts'):raise ValueError('缺少原首次输出')
        rid=hashlib.sha256((VERSION+':'+product['id']+':'+str(base['attempts'][0].get('providerJobId'))).encode()).hexdigest()
        old=connection.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if old:return json.loads(old[0])
        engine.require_codex();recipe,base=freeze(base['id'],product,engine,gallery,{j['id']:j for j in image_provider.jobs()['jobs']})
        import source_detail_contract as details
        details.assert_contract(base.get('sourceDetailContract'),recipe['referenceSha256'])
        task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product.get('name',''),'requestId':rid,
            'signature':digest(recipe),'version':VERSION,'status':'queued','created':time.time(),'request':recipe,
            'results':[],'humanReviewed':False,'usage':'creative_candidate','skuBinding':None,
            'sourceDetailContract':copy.deepcopy(base['sourceDetailContract'])}
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    scope=task['request']['automaticMainFramingRecovery'];base=engine.get(scope['sourceTaskId'])
    if digest(base)!=scope['baseDigest']or task.get('mainFramingConsumed'):raise ValueError('原回执变化或本地取景已消费')
    first=copy.deepcopy(base['attempts'][0]);first.update(originTaskId=base['id'],originGenerationAttempt=1,totalImageGenerationAttempts=2)
    task.update(plan=copy.deepcopy(base['plan']),results=[first],attempts=copy.deepcopy(base['attempts']),
        automaticCorrections=copy.deepcopy(base['automaticCorrections']),
        sourceAnalysisAttemptHistory=copy.deepcopy(base.get('sourceAnalysisAttemptHistory',[])),
        sourceGenerationLedger=[{'providerJobId':base['attempts'][0]['providerJobId'],'attempt':1},
                               {'providerJobId':base['results'][0]['providerJobId'],'attempt':2}],
        mainFramingConsumed=True,deliveryFramingHistory=copy.deepcopy(base['attempts']+base['results']))
    engine.save(task)
    from image_main_framing import apply
    if not apply(first,engine,task['request']['fidelityPolicy']['garmentKind'],native_input=True):
        task.update(status='needs_revision',completed=time.time());engine.save(task);return
    first.pop('review',None);first.pop('compositionReview',None)
    engine.save(task);engine.review(task,first,task['request']['references'][first['shot']['sourceIndex']]);engine.save(task)
    task['mainFramingAudit']={'imageGenerations':0,'totalImageGenerationAttempts':2,'originGenerationAttempt':1,
        'localFramingAttempts':1,'oldFailuresAndCountsPreserved':True,'latestFailedGenerationUsed':False,
        'manualCoordinates':False,'qualityThresholdsChanged':False}
    task.update(status='completed'if passed(first)else'needs_revision',completed=time.time());task.pop('pending',None);engine.save(task)
