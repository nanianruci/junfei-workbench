"""Reconcile an agent-added numeric drawing aim with unchanged delivery QA.

Only the exact C46 candidate whose sole old failure cites that 35% aim is
eligible. The normal supporting-image detector must already pass, and a fresh
full source/template/person review is still required. No pixels are changed.
"""
import copy
import time

from image_engine_suite_revision import digest, passed

DRAWING_AIM = 'The actual tank alone should fill about35 percent of the entire square, excluding skin, face, trousers and background.'
TEMPLATE_ID = '2095034510415441921'


def normalized_brief(brief, issues):
    if (not isinstance(brief,str)or brief.count(DRAWING_AIM)!=1 or not issues
            or any(not isinstance(issue,str)or '35%'not in issue for issue in issues)):
        raise ValueError('并非已确认的额外35%绘图目标冲突，不能重检其他实际失败')
    return brief.replace(DRAWING_AIM,
        'Use the workbench established supporting-image composition policy and full independent visual review. '
        'The short tank must remain prominent and readable at thumbnail size. The production aim does not '
        'replace the unchanged byte-bound detector or source/template/model checks.')


def start(data,product,engine):
    grant=data.get('reviewLifestyleAtEstablishedPolicy')
    if (set(data)!={'productId','reviewLifestyleAtEstablishedPolicy'}or data['productId']!=product['id']
            or not isinstance(grant,dict)or set(grant)!={'taskId','sourceContractTaskId'}):
        raise ValueError('构图目标核对须绑定同款实际候选和原图契约')
    with engine.LOCK:
        task=engine.get(grant['taskId']);base=engine.get(grant['sourceContractTaskId'])
        if task['productId']!=product['id']or base['productId']!=product['id']:raise ValueError('场景来源不属于当前商品')
        if task.get('establishedLifestyleReview'):
            if task['establishedLifestyleReview']['grant']!=grant:raise ValueError('该候选已有一次原标准核对，不重复审校')
            return task
        req=task.get('request',{});rows=task.get('results',[])
        if (task['id']in engine.ACTIVE or task['status']!='needs_revision'or task.get('pending')
                or req.get('mode')!='suite'or req.get('count')!=1 or len(rows)!=1
                or rows[0].get('shot',{}).get('apparelKind')!='ins'
                or rows[0]['shot'].get('officialTemplate',{}).get('id')!=TEMPLATE_ID
                or rows[0].get('review',{}).get('templateFollowed')is not True
                or rows[0]['review'].get('identityPreserved')is not True
                or rows[0]['review'].get('modelConsistencyPreserved')is not True
                or req.get('sourceDetailPolicy')or req.get('referenceSha256')!=base['request']['referenceSha256']):
            raise ValueError('只补核对该完整返回的同模特C46单场景，不放行其他失败')
        brief=normalized_brief(req['brief'],rows[0]['review'].get('issues'))
        import source_detail_contract as details,image_composition,image_provider
        details.assert_contract(base['sourceDetailContract'],req['referenceSha256'])
        engine.assert_assets(task);engine.assert_assets(base)
        report=image_composition.inspect(image_provider.local_image(rows[0]['image']),role='supporting',
                                         garment_kind=req['fidelityPolicy']['garmentKind'])
        if report.get('pass')is not True:raise ValueError('实际场景仍未通过原构图门禁，不能仅澄清绘图目标')
        engine.require_codex()
        task['establishedLifestyleReview']={'grant':copy.deepcopy(grant),'phase':'queued',
            'originalRequest':copy.deepcopy(req),'originalResult':copy.deepcopy(rows[0]),
            'priorResultDigest':digest(rows[0]),'imageSha256':engine.asset(rows[0]['image'])[1],
            'sourceContractDigest':base['sourceDetailContract']['digest'],'compositionProof':report,
            'normalisedBrief':brief,'pixelsChanged':0,'newImageGenerations':0,'maximumFullReviews':1,
            'deliveryThresholdsChanged':False,'reason':'Agent-added drawing aim is not the established delivery threshold.'}
        task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task,engine):
    scope=task['establishedLifestyleReview'];base=engine.get(scope['grant']['sourceContractTaskId'])
    if (scope['phase']!='queued'or digest(task['results'][0])!=scope['priorResultDigest']
            or engine.asset(task['results'][0]['image'])[1]!=scope['imageSha256']
            or base['sourceDetailContract']['digest']!=scope['sourceContractDigest']):
        raise ValueError('原候选、原图契约或审校阶段改变，只能对账')
    scope['phase']='full_review_intent'
    task['request']['brief']=scope['normalisedBrief'];task['request']['apparelSuite']['brief']=scope['normalisedBrief']
    task['request']['sourceDetailPolicy']=__import__('source_detail_contract').POLICY
    task['sourceDetailContract']=copy.deepcopy(base['sourceDetailContract'])
    task['sourceContractInheritance']={'sourceTaskId':base['id'],'sourceContractDigest':scope['sourceContractDigest'],
                                      'sourceSha256':copy.deepcopy(task['request']['referenceSha256'])}
    task['signature']=digest(task['request']);engine.save(task)
    row=task['results'][0]
    engine.review(task,row,task['request']['references'][row['shot']['sourceIndex']]);engine.save(task)
    if engine.asset(row['image'])[1]!=scope['imageSha256']:raise ValueError('原标准核对不得改动图片像素')
    task['lifestyleSetReview']=__import__('consistent_lifestyle').review_set(task,engine.json_model)
    scope.update(phase='completed',completed=time.time())
    task.update(status='completed'if passed(row)and task['lifestyleSetReview'].get('blocking')is False
                else'needs_revision',completed=time.time());engine.save(task)
