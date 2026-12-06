"""Explicit generated-main successor of an unsent, failed source-white suite.

The original source/alpha failure stays immutable. Reuse its returned source
analysis and storyboard; the new main gets one generation plus one correction,
and all seven slots still require their original complete quality checks.
"""
import copy,hashlib,json,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,ORDER

FIELD='referenceMainSuiteRecovery'
VERSION='explicit-reference-main-unsent-suite-successor-v1'
COUNTS={'white':1,'model':0,'seller':2,'ins':3,'size':1}

def eligible(base):
    req=base.get('request',{})
    return (base.get('status')=='failed' and req.get('mode')=='suite' and req.get('count')==7
        and req.get('sourceMainBackgroundPolicy')=='source-foreground-to-white-v1'
        and req.get('mainProductionPolicy')=='original-source-main-v1'
        and not req.get('preserveSourcePixels')
        and req.get('sourceDetailPolicy')=='source-grounded-details-v1'
        and req.get('lifestyleModelPolicy')=='same-model-distinct-scenes-v1'
        and req.get('apparelSuite',{}).get('counts')==COUNTS
        and not req.get(FIELD) and not req.get('referenceGeneratedMain')
        and not any(base.get(k) for k in ('results','attempts','automaticCorrections','pending','providerJobId'))
        and base.get('sourceMainProductionStarted')=={'0':True}
        and set(base.get('sourceMainArtifacts',{}))=={'0'}
        and not base['sourceMainArtifacts']['0'].get('geometry')
        and str(base.get('error','')).startswith('原片前景/衣料/白底独立核实未通过：')
        and bool(base.get('sourceMainMaskReviews',{}).get('0',{}).get('issues'))
        and [s.get('apparelKind') for s in base.get('plan',{}).get('shots',[])]==ORDER
        and len(base.get('plannerProposal',{}).get('shots',[]))==7
        and bool(base.get('sourceDetailContract')))

def verify_scope(req,product,engine):
    import image_engine_gallery as gallery
    scope=req.get(FIELD) or {};base=engine.get(scope.get('sourceTaskId',''))
    if (scope.get('version')!=VERSION or not eligible(base) or digest(base)!=scope.get('baseDigest')
        or base.get('productId')!=product['id'] or req.get('referenceSha256')!=base['request'].get('referenceSha256')
        or req.get('officialTemplates')!=base['request'].get('officialTemplates')
        or req.get('apparelSuite')!=base['request'].get('apparelSuite')
        or scope.get('newSourceAnalyses')!=0 or scope.get('newSuitePlans')!=0
        or scope.get('maximumMainGenerations')!=2 or scope.get('qualityThresholdsChanged')is not False):
        raise ValueError('生成式主图接续的原失败、真实原图、原模板或完整商品事实不符')
    if scope.get('productTruthSha256')!=digest(gallery.product_truth(product)):
        from source_truth_refresh import reconcile
        proof=reconcile(scope.get('productTruthSha256'),product,engine)
        return {**scope,'sourceContextRefreshProof':proof}
    return scope

def main_request(task,row):
    req=task['request'];adopt=task.get('lifestyleSceneReplacement')
    if not adopt:return req
    prior=adopt.get('priorRequest')or{};slot=adopt.get('grant',{}).get('slot')
    original=adopt.get('originalResults')or[]
    if(adopt.get('phase')!='completed' or slot not in (3,4,5)or len(original)!=7 or len(task.get('results',[]))!=7
       or adopt.get('priorSignature')!=digest(prior)or adopt['grant'].get('sourceTaskId')!=task['id']
       or row!=original[0]or any(task['results'][i]!=original[i]for i in range(7)if i!=slot)
       or task.get('automaticCorrections',[])!=adopt.get('originalAutomaticCorrections')
       or any(req.get(k)!=prior.get(k)for k in ('mode','count','references','referenceSha256',FIELD,'mainProductionPolicy','referenceGeneratedMain'))):
        raise ValueError('新场景接续不能修改已过检主图、真实来源、授权或原主图请求')
    return prior

def verify_main_result(task,row,product,engine):
    import image_provider,reference_generated_main as generated
    req=main_request(task,row)
    verified_scope=verify_scope(req,product,engine)
    prior=[r for r in task.get('attempts',[]) if r.get('index')==0]
    corrections=[c for c in task.get('automaticCorrections',[]) if c.get('slot')==0]
    attempt=row.get('automaticAttempt',1);slot='image-engine-'+task['id']+'-0'
    if (row.get('index')!=0 or attempt not in (1,2) or len(prior)!=attempt-1 or len(corrections)!=attempt-1
        or attempt==2 and (prior[0].get('automaticAttempt',1)!=1 or prior[0].get('review',{}).get('blocking')is not True
            or row.get('derivedFromFailedProviderJobId')!=prior[0].get('providerJobId'))):
        raise ValueError('七图接续主图的原两次生成上限或失败回执不一致')
    expected={slot:prior[0]['providerJobId'] if prior else row['providerJobId']}
    if attempt==2:expected[slot+'-automatic-quality-correction-1']=row['providerJobId']
    with closing(image_provider.storage()) as db:
        records=db.execute('SELECT slot,state,body FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
            (product['id'],slot+'%')).fetchall()
    if len(records)!=attempt or any(state!='recorded' or json.loads(body).get('externalId')!=expected.get(name) for name,state,body in records):
        raise ValueError('主图提供方次数或已完成提交台账不符')
    proof=generated.verify(req,row,req['referenceGeneratedMain']['colourKey'])
    if isinstance(verified_scope,dict) and isinstance(verified_scope.get('sourceContextRefreshProof'),dict):
        proof={**proof,'sourceContextRefreshProof':verified_scope['sourceContextRefreshProof']}
    return proof

def start(data,product,engine):
    import image_engine_gallery as gallery,image_provider,source_detail_contract
    import reference_generated_main as generated
    value=data.get(FIELD)
    if (set(data)!={'productId',FIELD} or data['productId']!=product['id'] or not isinstance(value,dict)
            or set(value)!={'sourceTaskId','grant'}):raise ValueError('须绑定原七图失败和该母版色明确生成授权')
    rid=hashlib.sha256((VERSION+':'+product['id']+':'+str(value['sourceTaskId'])).encode()).hexdigest()
    with engine.LOCK,closing(engine.db()) as db:
        previous=db.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if previous:
            task=json.loads(previous[0])
            if task['request'][FIELD].get('grant')!=value['grant']:raise ValueError('原接续授权已冻结，不换意图重发')
            if task.get('status')=='failed' and task.get('error')=='自动识别候选均未通过模型边界检查，请检查原图；未使用错误语义选区替代':
                return queue_returned_main(task,product,engine)
            if task.get('status')=='failed' and task.get('error')=='原始服装要求已改变，须创建新版本':
                with closing(image_provider.storage()) as ledger:
                    count=ledger.execute('SELECT count(*) FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
                        (product['id'],'image-engine-'+task['id']+'-%')).fetchone()[0]
                if count or any(task.get(k)for k in ('results','attempts','pending','providerJobId','automaticCorrections'))or task.get('localBriefContractRecovery'):
                    raise ValueError('原编译失败已有提交、恢复或未知结果，不重复')
                verify_scope(task['request'],product,engine)
                old_brief=task['request']['brief'];original=engine.get(value['sourceTaskId'])['request']['brief']
                if task['request']['apparelSuite']['brief']!=original:raise ValueError('原brief契约不符')
                task['localBriefContractRecovery']={'originalError':task['error'],'oldBrief':old_brief,
                    'oldSignature':task['signature'],'newSourceAnalyses':0,'newSuitePlans':0,'newImageCallsBeforeResume':0,
                    'reason':'Restore unchanged apparel brief; explicit generated main instruction belongs in slot0 compiler.'}
                task['request']['brief']=original;task['signature']=digest(task['request']);task['status']='queued'
                engine.save(task);engine.launch(task['id'])
            return task
        base=engine.get(value['sourceTaskId'])
        if base.get('productId')!=product['id'] or not eligible(base) or base['id'] in engine.ACTIVE:
            raise ValueError('仅接续主图白底独立核实已失败、七张均未提交且原策划完整的原任务')
        with closing(image_provider.storage()) as ledger:
            count=ledger.execute('SELECT count(*) FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
                (product['id'],'image-engine-'+base['id']+'-%')).fetchone()[0]
        if count:raise ValueError('原七图已有生成或未知请求，不重放')
        engine.assert_assets(base)
        for row in base['sourceMainArtifacts']['0'].get('files',{}).values():
            if engine.asset(row['url'])[1]!=row['sha256']:raise ValueError('原白底失败文件发生变化')
        source_detail_contract.assert_contract(base['sourceDetailContract'],base['request']['referenceSha256'])
        groups=gallery.variant_colours.catalog(product);key=gallery.variant_colours.resolve(groups,product.get('masterColor'))
        if base['request']['referenceSha256'][0] not in gallery.source_hash(product,key,groups):raise ValueError('原主图不是当前真实母版色')
        gallery.size_checked(product,base['request']['apparelSuite'],groups)
        req=copy.deepcopy(base['request'])
        req[FIELD]={'version':VERSION,'sourceTaskId':base['id'],'baseDigest':digest(base),
            'productTruthSha256':digest(gallery.product_truth(product)),'grant':copy.deepcopy(value['grant']),
            'newSourceAnalyses':0,'newSuitePlans':0,'maximumMainGenerations':2,
            'sourcePixelFailureAndCallsPreserved':True,'qualityThresholdsChanged':False}
        for name in ('sourceMainBackgroundPolicy','sourceMainBriefPolicy','foregroundSelectionPolicy','sourceMainSelectionPurpose'):
            req.pop(name,None)
        req['mainProductionPolicy']=generated.POLICY
        req['nativeMainFraming']=True
        req['referenceGeneratedMain']=generated.freeze(value['grant'],req,product,engine,rid)
        req['reusedPlan']={'proposal':copy.deepcopy(base['plannerProposal']),
            'parentTaskId':base['id'],'sourceDetailContract':copy.deepcopy(base['sourceDetailContract'])}
        engine.require_codex()
        task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':base['productName'],'requestId':rid,
            'signature':digest(req),'version':base['version'],'status':'queued','created':time.time(),
            'request':req,'results':[],'sourceDetailContract':copy.deepcopy(base['sourceDetailContract']),
            'humanReviewed':False,'usage':'creative_candidate','skuBinding':None}
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def queue_returned_main(task,product,engine):
    import image_provider,image_engine_gallery as gallery
    from PIL import Image
    if task.get('returnedMainCalibrationResume'):return task
    verify_scope(task['request'],product,engine)
    rows=task.get('results',[]);pending=task.get('pending')or{}
    if task['id']in engine.ACTIVE or len(rows)!=1 or task.get('attempts')or task.get('automaticCorrections'):
        raise ValueError('仅接续首次已返回且未审校的完整主图')
    row=rows[0];slot='image-engine-'+task['id']+'-0'
    if(row.get('index')!=0 or row.get('review')or row.get('shot')or row.get('rawModelOutput')
       or row.get('providerJobId')!=task.get('providerJobId')or pending.get('slot')!=slot
       or pending.get('prompt')!=row.get('prompt')or pending.get('references')!=row.get('references')
       or pending.get('expectedReferenceSha256')!=[engine.asset(url)[1]for url in row.get('references',[])]):
        raise ValueError('原主图返回、完整参考顺序或未完成阶段不符')
    engine.assert_assets(task);verify_main_result(task,row,product,engine)
    gallery.provider_checked(row,{j['id']:j for j in image_provider.jobs()['jobs']})
    native,native_sha=engine.asset(row['raw']);delivered,sha=engine.asset(row['image'])
    if(native_sha!=row['rawSha256']or delivered.size!=(1600,1600)
       or native.resize(delivered.size,Image.Resampling.LANCZOS).convert('RGB').tobytes()!=delivered.convert('RGB').tobytes()):
        raise ValueError('已返回主图不等于原模型输出的既定等比交付')
    task['returnedMainCalibrationResume']={'phase':'queued','originalError':task['error'],
        'originalResult':copy.deepcopy(row),'originalPending':copy.deepcopy(pending),'imageSha256':sha,
        'newImageGenerationsBeforeReview':0,'optionalColourCalibrationApplied':False,'qualityThresholdsChanged':False}
    task.pop('pending');task.pop('error');task['status']='queued';engine.save(task);engine.launch(task['id']);return task

def review_returned_main(task,engine):
    scope=task['returnedMainCalibrationResume'];row=task['results'][0]
    if scope['phase']!='queued' or row!=scope['originalResult'] or engine.asset(row['image'])[1]!=scope['imageSha256']:
        raise ValueError('已返回主图已核实过或字节变化，不重复审校')
    scope['phase']='reviewing_original';row['shot']=copy.deepcopy(task['plan']['shots'][0])
    row['fidelity']={'colourCorrectionApplied':False,'nativePixelsRetained':True,
        'localCorrectionError':scope['originalError'],'reviewRequired':True,'qualityApproved':False};engine.save(task)
    source=task['request']['references'][row['shot']['sourceIndex']]
    engine.review(task,row,source);engine.save(task)
    scope['phase']='review_returned';engine.save(task)
    engine.automatic_image_correction(task,row,row['prompt'],row['references'],source)
    scope['phase']='settled';engine.save(task)
