"""One explicit same-task correction of the newly verified model mismatch."""
import copy
import time
from contextlib import closing
from image_engine_suite_revision import digest,passed


def start(data,product,engine):
    grant=data.get('reworkLifestyleModel')
    if (set(data)!={'productId','reworkLifestyleModel'}or data['productId']!=product['id']
            or not isinstance(grant,dict)or set(grant)!={'taskId','userInstruction'}
            or not isinstance(grant.get('userInstruction'),str)or not 8<=len(grant['userInstruction'])<=2000):
        raise ValueError('模特返工须绑定原场景及用户指令')
    with engine.LOCK:
        task=engine.get(grant['taskId']);rows=task.get('results',[]);prior=task.get('establishedLifestyleReview',{})
        if task['productId']!=product['id']:raise ValueError('原场景不属于当前商品')
        if task.get('lifestyleModelRework'):
            if task['lifestyleModelRework']['grant']!=grant:raise ValueError('已追加一次模特返工，不重复')
            return task
        if (task['id']in engine.ACTIVE or task['status']!='needs_revision'or task.get('pending')
                or prior.get('phase')!='completed'or prior.get('deliveryThresholdsChanged')is not False
                or len(rows)!=1 or rows[0].get('automaticAttempt')!=2 or passed(rows[0])
                or rows[0]['review'].get('modelConsistencyPreserved')is not False
                or any(rows[0]['review'].get(k)is not True for k in ['sourceStructureMatched','patternPlacementMatched','sourceColourMatched','templateFollowed'])
                or not any('tattoo'in str(x).lower()for x in rows[0]['review'].get('issues',[]))):
            raise ValueError('仅返工原标准完整复核返回的实际纹身身份不一致')
        engine.assert_assets(task);engine.require_codex()
        import source_detail_contract,image_engine_gallery,image_provider,image_correction_prompt
        source_detail_contract.assert_contract(task['sourceDetailContract'],task['request']['referenceSha256'])
        image_engine_gallery.provider_checked(rows[0],{j['id']:j for j in image_provider.jobs()['jobs']})
        with closing(image_provider.storage())as db:
            journal=db.execute('select state from submission_attempts where product_id=? and slot like ?',
                (product['id'],'image-engine-'+task['id']+'-%')).fetchall()
        if not journal or any(state!='recorded'for(state,)in journal):raise ValueError('原提交尚未对账')
        prompt=rows[0]['prompt']
        from lifestyle_established_policy_review import DRAWING_AIM
        prompt=prompt.replace(DRAWING_AIM,'Use established supporting-image composition rules and keep the full tank prominent.')
        prompt,policy=image_correction_prompt.compile_correction(prompt,rows[0]['review'],
            max_chars=__import__('image_input_contract').current()['maxPromptCharacters'])
        prompt+='\n[EXPLICIT USER MODEL CORRECTION] Match ALL actual visible tattoos from the selected actual source man, including the image-right forearm inner tattoo. Do not erase it or invent a neck tattoo. Same face, short black hair and build; preserve all garment pixels/design/colour and original C46 artwork hierarchy. Use the actual reference photographs, not another model.'
        if len(prompt)>__import__('image_input_contract').current()['maxPromptCharacters']:raise ValueError('完整返工指令超过接口上限')
        task['lifestyleModelRework']={'grant':copy.deepcopy(grant),'phase':'queued','priorResultDigest':digest(rows[0]),
            'originalResult':copy.deepcopy(rows[0]),'prompt':prompt,'correctionPolicy':policy,
            'references':copy.deepcopy(rows[0]['references']),'maximumAdditionalImageGenerations':1,
            'qualityThresholdsChanged':False,'authorisedAt':time.time()}
        task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task,engine):
    scope=task['lifestyleModelRework']
    if scope['phase']!='queued'or digest(task['results'][0])!=scope['priorResultDigest']:
        raise ValueError('原模特返工已开始或结果改变，只能对账')
    scope['phase']='generation_intent';engine.save(task)
    old=copy.deepcopy(task['results'][0]);row=engine.paid_image(task,scope['prompt'],scope['references'],
        scope='explicit-lifestyle-model-rework-once-v1',result_index=0)
    row.update(shot=copy.deepcopy(old['shot']),automaticAttempt=3,totalAttempt=3,
        explicitUserAuthorizedExtraAttempt=True,derivedFromFailedProviderJobId=old['providerJobId'],
        templateExecution=copy.deepcopy(old['templateExecution']))
    old['candidateRole']='superseded_after_actual_model_tattoo_mismatch'
    task.setdefault('attempts',[]).append(old);task['results'][0]=row;scope['phase']='full_review_intent';engine.save(task)
    engine.review(task,row,task['request']['references'][row['shot']['sourceIndex']]);engine.save(task)
    task['lifestyleSetReview']=__import__('consistent_lifestyle').review_set(task,engine.json_model)
    scope.update(phase='completed',completed=time.time())
    task.update(status='completed'if passed(row)and task['lifestyleSetReview'].get('blocking')is False else'needs_revision',completed=time.time())
    engine.save(task)
