"""Resume only a proven pre-provider prompt validation failure, on the SAME task."""
import copy,hashlib,json,re,time
from contextlib import closing
import source_detail_contract as details
import render_prompt_format

LOCAL_PROVIDER_GUARD='请选择支持的图片模型，并填写 1–12000 字的图片要求'

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def freeze(task,product_id,engine,attempts):
    request=task.get('request')or{};pending=task.get('pending')or{};rows=task.get('results')or[];slot=len(rows)
    if task.get('status')=='failed'and task.get('error')==render_prompt_format.ERROR:
        if task.get('request',{}).get('count')==7 and len(task.get('results',[]))==1:
            return __import__('source_suite_input_recovery').freeze(task,product_id,engine,attempts)
        return freeze_unsubmitted_compiler_failure(task,product_id,engine,attempts)
    if (task.get('productId')!=product_id or task.get('status')!='submission_unknown'
        or task.get('error')!=LOCAL_PROVIDER_GUARD or request.get('mode')!='suite'
        or request.get('sourceDetailPolicy')!=details.POLICY or task.get('localSourcePromptFormatRecovery')
        or not 0<=slot<request.get('count',0) or len(task.get('plan',{}).get('shots',[]))!=request.get('count')
        or [x.get('index')for x in rows]!=list(range(slot))
        or pending.get('slot')!='image-engine-'+task['id']+'-'+str(slot)
        or pending.get('productId')!=product_id or len(pending.get('prompt',''))<=12000
        or not pending.get('references') or attempts):
        raise ValueError('未证明为原图渲染提交前的本地长度故障；不得重发未知模型')
    config=engine.require_codex()
    if pending.get('model')!=config.get('model'):raise ValueError('提供方模型配置已改变，不能按长度故障接续')
    engine.assert_assets(task);details.assert_contract(task.get('sourceDetailContract'),request['referenceSha256'])
    if pending.get('expectedReferenceSha256')!=[engine.asset(u)[1]for u in pending['references']]:raise ValueError('原待提交参考像素已变化')
    shot=task['plan']['shots'][slot];template=shot.get('officialTemplate')or{}
    compiled,receipt=render_prompt_format.compile_prompt(pending['prompt'],request['brief'],template.get('prompt',''))
    return {'slot':slot,'originalError':task['error'],'originalStatus':task['status'],
            'originalPending':copy.deepcopy(pending),'originalTaskDigest':digest(task),
            'compiledPrompt':compiled,'formatReceipt':receipt,
            'priorResultsDigest':digest(rows),'priorAttemptsDigest':digest(task.get('attempts',[])),
            'priorCorrectionsDigest':digest(task.get('automaticCorrections',[])),
            'imageSubmissionProvenAbsent':True,'retryCountersReset':False}

def resume(data,product):
    import image_engine as engine,image_provider
    if set(data)!={'productId','continueSourcePromptFormat'}or data['productId']!=product['id']:
        raise ValueError('渲染格式接续须绑定当前商品和原任务')
    task=engine.get(data['continueSourcePromptFormat'])
    if task.get('localSourcePromptFormatRecovery'):
        return task # No implicit re-launch of a previously resumed/unknown task.
    slot=(task.get('pending')or{}).get('slot')or('image-engine-'+task['id']+'-'+str(len(task.get('results',[])))if task.get('error')==render_prompt_format.ERROR else None)
    with closing(image_provider.storage())as c:
        attempts=c.execute('SELECT id FROM submission_attempts WHERE slot=? OR json_extract(body,\'$.imageEngineTaskId\')=? AND slot=?',
                           (slot,task['id'],slot)).fetchall()
    scope=freeze(task,product['id'],engine,attempts)
    if scope.get('updatedPriorResults')is not None:
        task.setdefault('technicalCompositionRecheckHistory',[]).append({'originalResults':copy.deepcopy(task['results']),'recheck':copy.deepcopy(scope['technicalMainRecheck'])})
        task['results']=copy.deepcopy(scope['updatedPriorResults'])
    task['localSourcePromptFormatRecovery']=scope
    task.setdefault('priorExecutionErrors',[]).append({'error':task['error'],'status':task['status'],'at':time.time(),'pending':copy.deepcopy(task.get('pending')),'renderInputReconstructed':scope.get('reconstructedFromSavedPlan',False)})
    task.update(status='queued',error=None,pending=None);engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def reconstruct(task,engine):
    import apparel_suite,image_engine_prompts as prompts
    request=copy.deepcopy(task['request']);plan=copy.deepcopy(task['plan']);plan=apparel_suite.normalize_plan(plan,request['apparelSuite']);shot=plan['shots'][0]
    anchor=shot.get('constructionAnchor')
    if request.get('sourcePatternAnchor'):
        import source_pattern_anchor
        source=engine.asset(request['references'][shot['sourceIndex']])[0];pixels,box,_=source_pattern_anchor.extract(source,shot)
        saved,sha=engine.asset(anchor['url'])
        if sha!=anchor.get('sha256')or saved.size!=pixels.size or saved.convert('RGBA').tobytes()!=pixels.convert('RGBA').tobytes():raise ValueError('已保存真实纹理参考像素改变')
    records=apparel_suite.render_references(request['apparelSuite'],shot,construction_anchor=anchor);shot['apparelReferenceRoles']=records;refs=[r['url']for r in records]
    prompt=prompts.compile_shot(plan,shot,request['brief'],no_text=request['noText'])+details.prompt(task['sourceDetailContract'])
    extras=[r for r in request['apparelSuite']['references']if r['sameProduct']and r['role']in('primary','same_sku','detail')and r['url']not in refs]
    for extra in extras:refs.append(extra['url']);shot['apparelReferenceRoles'].append({**extra,'referenceImageIndex':len(refs),'purpose':'additional actual same-product structure truth; not layout or a second panel'})
    if extras:prompt+='\n[ADDITIONAL ACTUAL PRODUCT REFERENCES] '+json.dumps(shot['apparelReferenceRoles'][-len(extras):],ensure_ascii=False)
    return prompt,refs,shot['officialTemplate']

def freeze_unsubmitted_compiler_failure(task,product_id,engine,attempts):
    request=task.get('request')or{}
    if(task.get('productId')!=product_id or task.get('status')!='failed'or task.get('error')!=render_prompt_format.ERROR
        or task.get('pending')or task.get('results')or task.get('attempts')or task.get('automaticCorrections')
        or task.get('localSourcePromptFormatRecovery')or attempts or request.get('mode')!='suite'or request.get('count')!=1
        or request.get('sourceDetailPolicy')!=details.POLICY or not request.get('apparelSuite')or len(task.get('plan',{}).get('shots',[]))!=1):raise ValueError('未证明为完整计划后的首次图片提交前格式故障')
    engine.assert_assets(task);details.assert_contract(task.get('sourceDetailContract'),request['referenceSha256'])
    prompt,refs,template=reconstruct(task,engine)
    if len(prompt)<=12000:raise ValueError('原完整渲染编译未复现长度故障')
    compiled,receipt=render_prompt_format.compile_prompt(prompt,request['brief'],template['prompt'])
    return {'slot':0,'originalError':task['error'],'originalStatus':task['status'],'originalTaskDigest':digest(task),
            'originalPending':{'references':refs,'origin':'reconstructed_from_saved_plan_before_provider','prompt':prompt},
            'originalPendingWasAbsent':True,'reconstructedFromSavedPlan':True,'compiledPrompt':compiled,'formatReceipt':receipt,
            'priorResultsDigest':digest(task.get('results',[])),'priorAttemptsDigest':digest(task.get('attempts',[])),
            'priorCorrectionsDigest':digest(task.get('automaticCorrections',[])),'imageSubmissionProvenAbsent':True,'retryCountersReset':False}
