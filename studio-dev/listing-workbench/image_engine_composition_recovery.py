"""One remaining automatic correction for a real local composition failure.

The unchanged technical gate discovers the defect server-side. Both independent
semantic QA and technical composition must pass after the one original retry.
"""
import copy,json,re,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,passed,ORDER

VERSION='bounded-suite-composition-recovery-v1'

def correction_directive():
    return ('AUTOMATIC COMPOSITION CORRECTION: override prior full-length framing with head-to-upper-thigh view; '
        'keep complete source-supported garment, neckline, cuffs and hem prominent. Same adult model/hair, outfit, '
        'scene, original template hierarchy/copy, construction, shade and fine texture. Less trousers/background. '
        'No stretching, carrier frames, new parts/views or template changes. Generate one native image, not a crop of old pixels.')


def preguard_format_evidence(task,parent,journal_rows,engine):
    from image_correction_prompt import LOCAL_ERROR,compile_correction
    scope=task.get('request',{}).get('compositionRecovery')or{};slots=scope.get('revisionSlots')or[]
    if (task.get('status')!='failed'or task.get('error')!=LOCAL_ERROR or not task.get('compositionRecoveryFrom')
        or len(slots)!=1 or task.get('providerJobId')or task.get('pending')or journal_rows
        or task.get('localCompositionFormatRecovery')or digest(parent)!=scope.get('parentDigest')
        or task['compositionRecoveryFrom']!=parent.get('id')or task.get('productId')!=parent.get('productId')):
        raise ValueError('未核实构图纠正提交前的本地长度错误，不重发未知请求')
    slot=slots[0];rows=[r for r in task.get('results',[])if r.get('index')==slot];prior=[r for r in parent.get('results',[])if r.get('index')==slot]
    if (len(rows)!=1 or len(prior)!=1 or any(r.get('slot')==slot for r in task.get('automaticCorrections',[]))
        or any(r.get('index')==slot for r in task.get('attempts',[]))or rows[0].get('automaticAttempt',1)!=1):
        raise ValueError('原图位的纠正额度不明确或已消耗')
    row=rows[0];old=prior[0];checked=row.get('review')or{};report=checked.get('compositionReview')or{}
    if (checked.get('blocking')is not True or checked.get('semanticReview')!=old.get('review')
        or not passed(old) or report.get('pass')is not False
        or {x.get('code')for x in report.get('issues',[])}!={'GARMENT_TOO_SMALL'}
        or any(row.get(k)!=old.get(k)for k in ('index','image','raw','rawSha256','providerJobId','prompt','references','shot'))
        or engine.asset(row['image'])[1]!=report.get('sha256')):
        raise ValueError('原图字节、失败事实或参考顺序已变化')
    prompt,policy=compile_correction(row['prompt']+'\n'+correction_directive(),checked)
    return {'originalStatus':task['status'],'originalError':task['error'],'slot':slot,'failedResult':copy.deepcopy(row),
        'originalPending':{'references':copy.deepcopy(row['references'])},'prompt':prompt,'preGuardFormat':True,
        'correctedShot':copy.deepcopy(task['plan']['shots'][slot]),'promptFormatPolicy':policy,
        'providerSubmissionJournalRows':0,'knownPreJournalValidation':True,'correctionCountReset':False,
        'completeOriginalPromptPreserved':prompt.startswith(row['prompt']),'qualityThresholdsChanged':False}

def local_format_evidence(task,journal_rows):
    """Prove the exact known pre-journal error; absence alone is insufficient."""
    if (task.get('status')!='submission_unknown'or task.get('error')!='请选择支持的图片模型，并填写 1–12000 字的图片要求'
        or not task.get('compositionRecoveryFrom')or task.get('providerJobId')or journal_rows
        or task.get('localCompositionFormatRecovery')):
        raise ValueError('未证实为本地长度校验故障，未知模型请求不能重发')
    pending=task.get('pending')or{};scope=task['request'].get('compositionRecovery')or{}
    slots=scope.get('revisionSlots')or[]
    if len(slots)!=1:raise ValueError('长度接续仅处理一个明确未提交的纠正图位')
    slot=slots[0];rows=[r for r in task.get('attempts',[])if r.get('index')==slot]
    if not rows or sum(r.get('slot')==slot for r in task.get('automaticCorrections',[]))!=1:
        raise ValueError('原一次纠正记录不完整，不能重置额度')
    row=rows[-1];checked=row.get('review')or{};suffix=json.dumps(checked,ensure_ascii=False)
    if (not checked.get('semanticReview')or not checked.get('compositionReview')
        or len(pending.get('prompt','').strip())<=12000 or not pending['prompt'].endswith(suffix)
        or not pending['prompt'].startswith(row.get('prompt',''))or not row.get('prompt')
        or pending.get('slot')!='image-engine-'+task['id']+'-'+str(slot)+'-automatic-quality-correction-1'
        or pending.get('references')!=row.get('references')or pending.get('productId')!=task['productId']
        or any(r.get('index')==slot for r in task['results'])):
        raise ValueError('原长度错误、参考顺序或未提交图位无法精确核对')
    short={k:v for k,v in checked.items()if k!='semanticReview'}
    prompt=pending['prompt'][:-len(suffix)]+json.dumps(short,ensure_ascii=False)
    if not 1<=len(prompt.strip())<=12000:raise ValueError('只去除重复的原语义通过记录后仍超长，停止')
    return {'originalStatus':task['status'],'originalError':task['error'],'originalPending':copy.deepcopy(pending),
        'originalPendingSha256':digest(pending),'prompt':prompt,'slot':slot,'failedResult':copy.deepcopy(row),
        'providerSubmissionJournalRows':0,'knownPreJournalValidation':True,'correctionCountReset':False,
        'completeOriginalPromptPreserved':prompt.startswith(row['prompt']),'qualityThresholdsChanged':False}

def resume_local_format(data,product):
    import image_engine as engine,image_provider
    if (set(data)!={'productId','continueCompositionFormat'}or data['productId']!=product['id']
        or not isinstance(data['continueCompositionFormat'],str)):
        raise ValueError('本地格式接续参数无效')
    with engine.LOCK:
        task=engine.get(data['continueCompositionFormat'])
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if task.get('localCompositionFormatRecovery'):return task # Never replay this resume.
        with closing(image_provider.storage())as db:
            rows=db.execute("SELECT id FROM submission_attempts WHERE json_extract(body,'$.imageEngineTaskId')=? OR slot=?",
                (task['id'],task.get('pending',{}).get('slot'))).fetchall()
        from image_correction_prompt import LOCAL_ERROR
        scope=(preguard_format_evidence(task,engine.get(task['compositionRecoveryFrom']),rows,engine)
            if task.get('status')=='failed'and task.get('error')==LOCAL_ERROR else local_format_evidence(task,rows))
        if not scope.get('preGuardFormat')and engine.require_codex()['model']!=scope['originalPending']['model']:raise ValueError('实际模型已变化，不沿此入口重发')
        engine.require_codex()
        engine.assert_assets(task)
        task['localCompositionFormatRecovery']=scope;task['status']='queued';task.pop('error',None)
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute_local_format(task,engine):
    import image_composition,image_provider
    scope=task['localCompositionFormatRecovery'];slot=scope['slot'];old=scope['failedResult']
    if scope.get('preGuardFormat'):
        if any(r.get('slot')==slot for r in task.get('automaticCorrections',[])):raise ValueError('同图位已领取原一次纠正，不重发')
        failed=copy.deepcopy(old);failed['candidateRole']='superseded_automatic_attempt'
        task.setdefault('attempts',[]).append(failed)
        task['results']=[r for r in task['results']if r.get('index')!=slot]
        task.setdefault('automaticCorrections',[]).append({'slot':slot,'reason':copy.deepcopy(old['review']),
            'maximumRetries':1,'sourceReferencesUnchanged':True,'promptFormatPolicy':scope['promptFormatPolicy']})
        engine.save(task)
    retry=engine.paid_image(task,scope['prompt'],scope['originalPending']['references'],scope='automatic-quality-correction-1',result_index=slot)
    retry.update(automaticAttempt=2,derivedFromFailedProviderJobId=old['providerJobId'],
        shot=copy.deepcopy(scope.get('correctedShot')or task['plan']['shots'][slot]),templateExecution=copy.deepcopy(old['templateExecution']))
    task['results'].append(retry);task['results'].sort(key=lambda r:r['index']);engine.save(task)
    engine.review(task,retry,task['request']['references'][0]);engine.save(task)
    retry['compositionReview']=image_composition.check(image_provider.local_image(retry['image']),slot=slot,
        product=task['request']['compositionRecovery']['product'],detail=False,size_chart=False)
    if retry['compositionReview'].get('pass')is not True:
        retry['semanticReview']=copy.deepcopy(retry['review']);retry['review']['blocking']=True
        retry['review'].setdefault('issues',[]).extend('Technical composition gate: '+e['message']for e in retry['compositionReview']['issues'])
    from lifestyle_variety import review_set
    task['lifestyleSetReview']=review_set(task,engine.json_model);engine.save(task)
    blocking=task['lifestyleSetReview'].get('blocking')is not False or any(not passed(r)for r in task['results'])
    scope['completed']=True;task.update(status='needs_revision'if blocking else'completed',completed=time.time());task.pop('pending',None);engine.save(task)

def freeze(parent,product,engine,gallery,composition,jobs):
    req=parent.get('request')or{};rows=parent.get('results')or[]
    if (parent.get('productId')!=product['id']or parent.get('status')!='completed'or parent.get('pending')
        or parent.get('compositionRecoveryFrom')or req.get('mode')!='suite'or req.get('count')!=7
        or req.get('preserveSourcePixels')or [r.get('index')for r in rows]!=list(range(7))
        or [s.get('apparelKind')for s in parent.get('plan',{}).get('shots',[])]!=ORDER
        or any(not passed(r)for r in rows)):
        raise ValueError('构图接续仅适用于完整且独立内容检查通过的当前七图，未知任务不能接续')
    if req.get('sourceDetailPolicy'):
        import source_detail_contract as details
        details.assert_contract(parent.get('sourceDetailContract'),req['referenceSha256'])
        if any(any(r.get('review',{}).get(k)is not True for k in details.FLAGS)for r in rows):raise ValueError('原图细节检查未通过，不进行构图接续')
    source=req.get('referenceSha256')or[];groups=gallery.variant_colours.catalog(product)
    key=gallery.variant_colours.resolve(groups,product.get('masterColor'))
    if not source or source[0]not in gallery.source_hash(product,key,groups):raise ValueError('当前母版色或原片已改变')
    gallery.size_checked(product,req['apparelSuite'],groups)
    reports={};bad=[];assets={}
    used={x['slot']for x in parent.get('automaticCorrections',[])}
    for row in rows:
        i=row['index']
        if i!=6:gallery.provider_checked(row,jobs)
        if i in(1,2,3,4,5):gallery.template_checked(row)
        raw=gallery.image_provider.local_image(row['image'])
        report=composition.check(raw,slot=i,product=product,detail=i in(1,2),size_chart=i==6);reports[str(i)]=report
        if report.get('sha256')!=engine.asset(row['image'])[1]:raise ValueError('构图检查没有绑定实际图像字节')
        assets[row['image']]=report['sha256']
        if report.get('pass')is not True:
            if (i not in(3,4,5)or report.get('garment',{}).get('kind')!='upper'
                or {e.get('code')for e in report.get('issues',[])}!={'GARMENT_TOO_SMALL'}
                or i in used or row.get('automaticAttempt',1)>=2):
                raise ValueError('实际失败超出当前构图纠正范围或已用完原一次纠正额度')
            bad.append(i)
    if not bad:raise ValueError('没有实际构图失败，不能额外生图')
    for url,sha in zip(req['references'],source):
        if engine.asset(url)[1]!=sha:raise ValueError('原商品真值SHA已改变')
        assets[url]=sha
    recipe=copy.deepcopy(req)
    for key in('detailTemplateRevision','suiteRevision','postprocessRecovery','lifestyleRecovery','reusedGeneration','reusedPlan','reusedPlates'):
        recipe.pop(key,None)
    recipe['assetSha256'].update(assets)
    recipe['compositionRecovery']={'version':VERSION,'sourceTaskId':parent['id'],'parentDigest':digest(parent),
        'reports':reports,'revisionSlots':bad,'qualityThresholdsChanged':False,'paidImageRetriesReset':False,
        'product':{k:product.get(k)for k in('name','title','productName','category','categoryName')},
        'productTruthSha256':digest(gallery.product_truth(product))}
    return recipe

def start(data,product):
    import image_engine as engine,image_engine_gallery as gallery,image_provider,image_composition
    if (set(data)!={'productId','requestId','compositionRecovery'}or data['productId']!=product['id']
        or not isinstance(data['compositionRecovery'],dict)or set(data['compositionRecovery'])!={'sourceTaskId'}):
        raise ValueError('构图接续参数无效')
    request_id=data.get('requestId')
    if not isinstance(request_id,str)or not re.fullmatch('[a-f0-9-]{20,64}',request_id):raise ValueError('缺少有效请求编号')
    with engine.LOCK,closing(engine.db())as db:
        row=db.execute('SELECT body FROM tasks WHERE request_id=?',(request_id,)).fetchone()
        if row:
            prior=json.loads(row[0]);scope=prior['request'].get('compositionRecovery')or{}
            if prior['productId']!=product['id']or scope.get('sourceTaskId')!=data['compositionRecovery']['sourceTaskId']:
                raise ValueError('请求号已用于其他输入')
            return prior
        engine.require_codex()
        recipe=freeze(engine.get(data['compositionRecovery']['sourceTaskId']),product,engine,gallery,image_composition,
            {j['id']:j for j in image_provider.jobs()['jobs']})
        task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product.get('name',''),
            'requestId':request_id,'signature':digest(recipe),'version':VERSION,'status':'queued','created':time.time(),
            'request':recipe,'results':[],'humanReviewed':False,'usage':'creative_candidate','skuBinding':None}
        if recipe.get('sourceDetailPolicy'):
            source_parent=engine.get(recipe['compositionRecovery']['sourceTaskId'])
            task['sourceDetailContract']=copy.deepcopy(source_parent['sourceDetailContract'])
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    import image_composition
    scope=task['request']['compositionRecovery'];parent=engine.get(scope['sourceTaskId'])
    if digest(parent)!=scope['parentDigest']:raise ValueError('原完整七图回执已改变，停止构图接续')
    task.update(plan=copy.deepcopy(parent['plan']),results=copy.deepcopy(parent['results']),status='reviewing',
        automaticCorrections=copy.deepcopy(parent.get('automaticCorrections',[])),attempts=copy.deepcopy(parent.get('attempts',[])),
        compositionRecoveryFrom=parent['id'],originalSetReview=copy.deepcopy(parent.get('lifestyleSetReview')))
    for row in task['results']:row['reusedFromTaskId']=parent['id']
    engine.save(task)
    for slot in scope['revisionSlots']:
        row=next(r for r in task['results']if r['index']==slot);prior=copy.deepcopy(row['review']);report=scope['reports'][str(slot)]
        # This is a truthful aggregate gate, with the original semantic pass retained.
        row['review']={'blocking':True,'identityPreserved':prior['identityPreserved'],
            'issues':['Technical composition gate: '+x['message']for x in report['issues']],
            'warnings':prior.get('warnings',[]),'semanticReview':prior,'compositionReview':report}
        card=copy.deepcopy(row['shot']);directive=correction_directive()
        card['scene']+='\n'+directive;card['camera']+='\n'+directive
        card['lifestylePresentation']['framing']='Closer head-to-upper-thigh portrait, with complete prominent source-supported garment, neckline and hem; previous full-length camera superseded by the actual composition gate.'
        task['plan']['shots'][slot]=copy.deepcopy(card)
        corrected=engine.automatic_image_correction(task,row,row['prompt']+'\n'+directive,row['references'],task['request']['references'][0],corrected_shot=card)
        corrected['compositionReview']=image_composition.check(__import__('image_provider').local_image(corrected['image']),
            slot=slot,product=scope['product'],detail=False,size_chart=False)
        if corrected['compositionReview'].get('pass')is not True:
            corrected['semanticReview']=copy.deepcopy(corrected['review']);corrected['review']['blocking']=True
            corrected['review'].setdefault('issues',[]).extend('Technical composition gate: '+e['message']for e in corrected['compositionReview']['issues'])
        task['results'].sort(key=lambda r:r['index']);engine.save(task)
    from lifestyle_variety import review_set
    task['lifestyleSetReview']=review_set(task,engine.json_model);engine.save(task)
    blocking=task['lifestyleSetReview'].get('blocking')is not False or any(not passed(r)for r in task['results'])
    task.update(status='needs_revision'if blocking else'completed',completed=time.time());task.pop('pending',None);engine.save(task)
