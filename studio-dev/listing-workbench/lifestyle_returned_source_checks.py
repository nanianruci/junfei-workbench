"""One full source-contract review of already-returned lifestyle bytes.

The helper omitted the top-level source-detail policy. Do not generate again or
inherit a pass: bind the exact original source contract, then run complete QA.
"""
import copy,time
from image_engine_suite_revision import digest,passed

def validate(task,base):
    req=task['request'];rows=task.get('results',[]);prior=base['request']
    if(task['productId']!=base['productId']or task['status']!='completed'or task.get('pending')
       or req.get('mode')!='suite'or req.get('count')!=1 or req.get('sourceDetailPolicy')or task.get('sourceDetailContract')
       or len(rows)!=1 or not passed(rows[0])or rows[0].get('shot',{}).get('apparelKind')!='ins'
       or req.get('lifestyleModelPolicy')!='same-model-distinct-scenes-v1'
       or req.get('referenceSha256')!=prior.get('referenceSha256')
       or req.get('apparelSuite',{}).get('productFacts')!=prior.get('apparelSuite',{}).get('productFacts')
       or req.get('apparelSuite',{}).get('consistency',{}).get('modelReference',{}).get('sha256')!=prior.get('apparelSuite',{}).get('consistency',{}).get('modelReference',{}).get('sha256')
       or prior.get('sourceDetailPolicy')!='source-grounded-details-v1'
       or rows[0]['review'].get('templateFollowed')is not True or rows[0]['review'].get('modelConsistencyPreserved')is not True
       or any(k in rows[0]['review']for k in ('sourceStructureMatched','patternPlacementMatched','sourceColourMatched'))):
        raise ValueError('仅补齐同源同模特单图尚未执行的原片专项检查，不重检已有失败')

def start(data,product,engine):
    import image_engine_gallery as gallery,image_provider,image_composition,source_detail_contract as details
    grant=data.get('completeReturnedLifestyleSourceChecks')
    if(set(data)!={'productId','completeReturnedLifestyleSourceChecks'}or data['productId']!=product['id']
       or not isinstance(grant,dict)or set(grant)not in ({'taskId','sourceContractTaskId'},{'taskId','sourceContractTaskId','useUnusedAutomaticCorrection'})
       or 'useUnusedAutomaticCorrection'in grant and grant['useUnusedAutomaticCorrection']is not True):raise ValueError('须绑定原单图和原同款真实原图契约')
    original_grant={k:grant[k]for k in ('taskId','sourceContractTaskId')}
    with engine.LOCK:
        task=engine.get(grant['taskId']);base=engine.get(grant['sourceContractTaskId'])
        if task['productId']!=product['id']or base['productId']!=product['id']:raise ValueError('原图契约或单图不属于当前商品')
        if task.get('returnedLifestyleSourceChecks'):
            if task['returnedLifestyleSourceChecks']['grant']!=original_grant:raise ValueError('原唯一专项检查意图不变')
            if grant.get('useUnusedAutomaticCorrection'):return queue_unused(task,base,engine)
            return task
        if task['id']in engine.ACTIVE or base['id']in engine.ACTIVE:raise ValueError('原任务仍在执行')
        validate(task,base);details.assert_contract(base['sourceDetailContract'],task['request']['referenceSha256'])
        engine.assert_assets(task);engine.assert_assets(base);row=task['results'][0]
        gallery.provider_checked(row,{j['id']:j for j in image_provider.jobs()['jobs']});gallery.template_checked(row)
        report=image_composition.inspect(image_provider.local_image(row['image']),role='supporting',garment_kind=task['request']['fidelityPolicy']['garmentKind'])
        if report.get('pass')is not True:raise ValueError('实际构图不合格，不通过补检查放行')
        engine.require_codex()
        task['returnedLifestyleSourceChecks']={'phase':'queued','grant':copy.deepcopy(original_grant),'originalRequest':copy.deepcopy(task['request']),
            'originalResult':copy.deepcopy(row),'originalSourceContractDigest':base['sourceDetailContract']['digest'],
            'imageSha256':engine.asset(row['image'])[1],'newImageGenerations':0,'newSourceAnalyses':0,'maximumFullReviews':1,'qualityThresholdsChanged':False}
        task['status']='queued';engine.save(task);engine.launch(task['id']);return task

def execute(task,engine):
    if task['returnedLifestyleSourceChecks'].get('unusedAutomaticCorrection'):
        return execute_unused(task,engine)
    scope=task['returnedLifestyleSourceChecks'];base=engine.get(scope['grant']['sourceContractTaskId']);row=task['results'][0]
    if(scope['phase']!='queued'or row!=scope['originalResult']or engine.asset(row['image'])[1]!=scope['imageSha256']
       or base['sourceDetailContract']['digest']!=scope['originalSourceContractDigest']):raise ValueError('原图片、原图契约或已执行阶段改变，只能对账')
    scope['phase']='full_review_intent';task['request']['sourceDetailPolicy']='source-grounded-details-v1'
    engine.assert_assets(task);engine.assert_assets(base)
    task['sourceDetailContract']=copy.deepcopy(base['sourceDetailContract']);task['signature']=digest(task['request']);engine.save(task)
    engine.review(task,row,task['request']['references'][row['shot']['sourceIndex']]);engine.save(task)
    if engine.asset(row['image'])[1]!=scope['imageSha256']:raise ValueError('专项检查不能改变原图片字节')
    scope.update(phase='completed',completed=time.time());task.update(status='completed'if passed(row)else'needs_revision',completed=time.time());engine.save(task)

def queue_unused(task,base,engine):
    import image_provider,source_detail_contract as details,image_correction_prompt,image_input_contract,json
    from contextlib import closing
    scope=task['returnedLifestyleSourceChecks']
    if scope.get('unusedAutomaticCorrection'):return task
    rows=task.get('results',[]);row=rows[0]if len(rows)==1 else{}
    if(task['id']in engine.ACTIVE or task['status']!='needs_revision'or task.get('pending')or scope['phase']!='completed'
       or row.get('automaticAttempt',1)!=1 or row.get('review',{}).get('blocking')is not True
       or not row.get('review',{}).get('issues')or task.get('attempts')or task.get('automaticCorrections')
       or engine.asset(row['image'])[1]!=scope['imageSha256']or task['request'].get('sourceDetailPolicy')!='source-grounded-details-v1'
       or task['sourceDetailContract']['digest']!=base['sourceDetailContract']['digest']):raise ValueError('仅使用本单图尚未消费的原一次自动纠正额度')
    engine.assert_assets(task);details.assert_contract(task['sourceDetailContract'],task['request']['referenceSha256'])
    slot='image-engine-'+task['id']+'-0'
    with closing(image_provider.storage())as db:records=db.execute('SELECT slot,state,body FROM submission_attempts WHERE product_id=? AND slot LIKE ?',(task['productId'],slot+'%')).fetchall()
    if len(records)!=1 or records[0][0]!=slot or records[0][1]!='recorded'or json.loads(records[0][2]).get('externalId')!=row['providerJobId']:raise ValueError('原累计一次生成台账不符或存在未知提交')
    refs=list(row['references']);extra=[url for url in task['request']['references']if url not in refs];refs+=extra
    prompt,policy=image_correction_prompt.compile_correction(row['prompt']+details.prompt(task['sourceDetailContract']),row['review'],max_chars=image_input_contract.current()['maxPromptCharacters'])
    engine.require_codex()
    scope['unusedAutomaticCorrection']={'phase':'queued','originalFailedResult':copy.deepcopy(row),'compiledPrompt':prompt,'promptFormatPolicy':policy,
      'references':refs,'additionalOriginalProductReferences':[{'url':url,'sha256':engine.asset(url)[1]}for url in extra],
      'originalGenerationCount':1,'additionalGenerationsAllowed':1,'maximumTotalGenerations':2,'furtherAutomaticRetryAllowed':False,'qualityThresholdsChanged':False}
    task['status']='queued';engine.save(task);engine.launch(task['id']);return task

def execute_unused(task,engine):
    scope=task['returnedLifestyleSourceChecks']['unusedAutomaticCorrection'];old=task['results'][0]
    if scope['phase']!='queued'or old!=scope['originalFailedResult']or task.get('attempts')or task.get('automaticCorrections'):
        raise ValueError('原一次纠正已开始或结果改变，只能对账')
    if any(engine.asset(row['url'])[1]!=row['sha256']for row in scope['additionalOriginalProductReferences']):raise ValueError('追加的原有同款照片发生变化')
    scope['phase']='correction_intent';failed=copy.deepcopy(old);failed['candidateRole']='superseded_original_unused_source_correction';task.setdefault('attempts',[]).append(failed)
    task.setdefault('automaticCorrections',[]).append({'slot':0,'maximumRetries':1,'reason':copy.deepcopy(old['review']),
        'sourceReferencesUnchanged':not bool(scope['additionalOriginalProductReferences']),'additionalOriginalProductReferences':copy.deepcopy(scope['additionalOriginalProductReferences']),
        'frozenProductSourcesUnchanged':True,'newSourceAnalyses':0,'maximumTotalGenerations':2});engine.save(task)
    row=engine.paid_image(task,scope['compiledPrompt'],scope['references'],scope='automatic-quality-correction-1',result_index=0)
    row.update(automaticAttempt=2,totalAttempt=2,derivedFromFailedProviderJobId=old['providerJobId'],shot=copy.deepcopy(old['shot']),templateExecution=copy.deepcopy(old['templateExecution']))
    task['results'][0]=row;engine.save(task);engine.review(task,row,task['request']['references'][row['shot']['sourceIndex']]);engine.save(task)
    scope.update(phase='completed',completed=time.time());task.update(status='completed'if passed(row)else'needs_revision',completed=time.time());task.pop('pending',None);engine.save(task)
