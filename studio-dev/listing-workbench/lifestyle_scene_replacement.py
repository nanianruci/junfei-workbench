"""Adopt one checked new-template scene into its original seven-image task."""
import copy
import time

from image_engine_suite_revision import digest, passed, ORDER


def validate(base, leaf, slot):
    rows=base.get('results',[]);req=base.get('request',{});new=leaf.get('request',{})
    if (type(slot)is not int or slot not in(3,4,5)or base['productId']!=leaf['productId']
            or base.get('status')!='needs_revision'or base.get('pending')or len(rows)!=7
            or [i for i,row in enumerate(rows)if not passed(row)]!=[slot]
            or [card.get('apparelKind')for card in base.get('plan',{}).get('shots',[])]!=ORDER
            or leaf.get('status')!='completed'or leaf.get('pending')or len(leaf.get('results',[]))!=1
            or not passed(leaf['results'][0])or new.get('mode')!='suite'or new.get('count')!=1
            or leaf['results'][0].get('shot',{}).get('apparelKind')!='ins'
            or req.get('referenceSha256')!=new.get('referenceSha256')
            or req.get('lifestyleModelPolicy')!='same-model-distinct-scenes-v1'
            or new.get('lifestyleModelPolicy')!=req.get('lifestyleModelPolicy')
            or req.get('apparelSuite',{}).get('productFacts')!=new.get('apparelSuite',{}).get('productFacts')
            or req.get('apparelSuite',{}).get('consistency',{}).get('modelReference',{}).get('sha256')
                !=new.get('apparelSuite',{}).get('consistency',{}).get('modelReference',{}).get('sha256')):
        raise ValueError('只组合原七图唯一失败场景与同款同模特已过检的单图新方案')
    old_template=rows[slot]['shot']['officialTemplate'];template=leaf['results'][0]['shot']['officialTemplate']
    if (template['id']==old_template['id']or template['id']in{
            rows[i]['shot']['officialTemplate']['id']for i in(3,4,5)if i!=slot}):
        raise ValueError('场景模板须为不同的新方案，不能重复原失败提交')


def start(data,product,engine):
    grant=data.get('replaceFailedLifestyleScene')
    if (set(data)!={'productId','replaceFailedLifestyleScene'}or data['productId']!=product['id']
            or not isinstance(grant,dict)or set(grant)!={'sourceTaskId','replacementTaskId','slot','userInstruction'}
            or not isinstance(grant.get('userInstruction'),str)or not 8<=len(grant['userInstruction'])<=2000):
        raise ValueError('须绑定原任务、具体失败场景和用户返工指令')
    with engine.LOCK:
        task=engine.get(grant['sourceTaskId']);leaf=engine.get(grant['replacementTaskId'])
        if task['productId']!=product['id']:raise ValueError('原七图不属于当前商品')
        if task.get('lifestyleSceneReplacement'):
            if task['lifestyleSceneReplacement']['grant']!=grant:raise ValueError('该场景新方案已有原接续，不换任务重复执行')
            scope=task['lifestyleSceneReplacement']
            if (task['status']=='failed'and task.get('error')=='本次排版缺陷修复已开始或结果改变，只能对账'
                    and scope.get('phase')=='queued'and not scope.get('dispatchRecovery')
                    and task['id']not in engine.ACTIVE and digest(task['results'])==scope['priorResultsDigest']
                    and digest(task['plan'])==scope['priorPlanDigest']and digest(leaf)==scope['leafDigest']):
                scope['dispatchRecovery']={'originalError':task['error'],'newImageGenerations':0,
                    'reason':'Completed source-detail scope must not intercept queued scene adoption.'}
                task['status']='queued';engine.save(task);engine.launch(task['id'])
            return task
        if task['id']in engine.ACTIVE or leaf['id']in engine.ACTIVE:raise ValueError('原图片任务仍在执行')
        validate(task,leaf,grant['slot']);engine.assert_assets(task);engine.assert_assets(leaf)
        import source_detail_contract as details
        for item in(task,leaf):details.assert_contract(item['sourceDetailContract'],item['request']['referenceSha256'])
        import image_engine_gallery as gallery,image_provider
        gallery.provider_checked(leaf['results'][0],{j['id']:j for j in image_provider.jobs()['jobs']})
        gallery.template_checked(leaf['results'][0])
        if any(leaf['results'][0]['review'].get(flag)is not True for flag in details.FLAGS):
            raise ValueError('新场景真实原图结构、纹理或颜色未过检')
        engine.require_codex()
        task['lifestyleSceneReplacement']={'grant':copy.deepcopy(grant),'phase':'queued',
            'originalError':task.get('error'),
            'leafDigest':digest(leaf),'priorResultsDigest':digest(task['results']),
            'priorPlanDigest':digest(task['plan']),'priorRequest':copy.deepcopy(task['request']),
            'priorSignature':task['signature'],'originalResults':copy.deepcopy(task['results']),
            'originalAutomaticCorrections':copy.deepcopy(task.get('automaticCorrections',[])),
            'newDesignAutomaticCorrections':copy.deepcopy(leaf.get('automaticCorrections',[])),
            'newImageSubmissionsByAssembly':0,'qualityThresholdsChanged':False}
        task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task,engine):
    scope=task['lifestyleSceneReplacement'];leaf=engine.get(scope['grant']['replacementTaskId']);slot=scope['grant']['slot']
    if (scope['phase']!='queued'or digest(leaf)!=scope['leafDigest']
            or digest(task['results'])!=scope['priorResultsDigest']or digest(task['plan'])!=scope['priorPlanDigest']):
        raise ValueError('原场景组合已开始或图片来源已改变，只能对账')
    scope['phase']='pair_review_intent'
    old=copy.deepcopy(task['results'][slot]);old['candidateRole']='superseded_user_requested_new_template'
    task.setdefault('attempts',[]).append(old)
    row=copy.deepcopy(leaf['results'][0]);row['index']=slot;row['shot']['index']=slot
    row['reusedFromTaskId']=leaf['id'];row['reusedFromResultIndex']=0
    task['results'][slot]=row;task['plan']['shots'][slot]=copy.deepcopy(row['shot'])
    req=task['request'];old_id=old['shot']['officialTemplate']['id'];template=row['shot']['officialTemplate']
    req['officialTemplates']=[copy.deepcopy(template)if item['id']==old_id else item for item in req['officialTemplates']]
    recipe=req['apparelSuite'];recipe['slots'][slot]['officialTemplate']=copy.deepcopy(template)
    recipe['lifestyleTemplateIds']=[task['plan']['shots'][i]['officialTemplate']['id']for i in(3,4,5)]
    req['assetSha256'].update(leaf['request'].get('assetSha256',{}))
    req['assetSha256'].update(zip(leaf['request']['references'],leaf['request']['referenceSha256']))
    req['assetSha256'][row['image']]=engine.asset(row['image'])[1]
    req['brief']+='\n[USER-REQUESTED NEW TEMPLATE FOR SLOT '+str(slot)+', OVERRIDING ONLY ITS OLD TEMPLATE/FRAMING]\n'+leaf['request']['brief']
    recipe['brief']=req['brief'];task['plan']['apparelSuite']=copy.deepcopy(recipe)
    task['signature']=digest(req);engine.save(task)
    from lifestyle_variety import validate_plan
    validate_plan(task['plan'],same_model=True)
    task['lifestyleSetReview']=__import__('consistent_lifestyle').review_set(task,engine.json_model)
    if any(task['results'][i]!=scope['originalResults'][i]for i in range(7)if i!=slot):
        raise ValueError('新场景组合不得修改其他六张图片')
    scope.update(phase='completed',completed=time.time(),originalAutomaticCorrectionsPreserved=
                 task.get('automaticCorrections',[])==scope['originalAutomaticCorrections'])
    task.update(status='completed'if all(map(passed,task['results']))and task['lifestyleSetReview'].get('blocking')is False
                else'needs_revision',completed=time.time())
    if task['status']=='completed':task.pop('error',None)
    engine.save(task)
