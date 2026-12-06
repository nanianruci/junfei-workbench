"""Explicit new-template design, assembled from independently checked bytes.

This never generates or retouches an image and never resets an old retry. A new
single-image design must finish through the normal engine before it can replace
one failed lifestyle slot. The combined set still needs real pairwise QA.
"""
import copy,hashlib,json,re,time,uuid
from contextlib import closing

VERSION='explicit-new-template-suite-revision-v1'
ORDER=['white','seller','seller','ins','ins','ins','size']

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def passed(row):
    review=row.get('review')or{}
    return (review.get('blocking')is False and review.get('identityPreserved')is True
        and not review.get('issues') and row.get('aspectValid')is True)

def replacement_entries(scope):
    if 'replacements' in scope:
        return scope['replacements']
    return [{'slot': scope['slot'], 'replacementTaskId': scope['replacementTaskId']}]


def replacement_digest(scope, task_id):
    if 'replacements' in scope:
        return scope['replacementDigests'][task_id]
    return scope['replacementDigest']


def replacement_lineage(scope):
    if 'replacements' in scope:
        return {'suiteRevisionReplacementTasks': copy.deepcopy(scope['replacements'])}
    return {'suiteRevisionReplacementTaskId': scope['replacementTaskId']}


def freeze(data, product, engine, gallery, jobs):
    if isinstance(data, dict) and data.get('changeType') == 'market-text-localization':
        return __import__('image_engine_market_text').freeze(data, product, engine, gallery, jobs)
    common = {'baseTaskId', 'changeType', 'userInstruction'}
    if (not isinstance(data, dict)
            or set(data) not in (common | {'replacementTaskId', 'slot'}, common | {'replacements'})
            or data.get('changeType') != 'new-template-design'
            or not isinstance(data.get('userInstruction'), str) or not 10 <= len(data['userInstruction']) <= 2000):
        raise ValueError('新方案须明确授权、更换原模板和指定图位，不能重置原重试次数')
    entries = replacement_entries(data)
    if (not isinstance(entries, list) or not 1 <= len(entries) <= 3
            or any(not isinstance(entry, dict) or set(entry) != {'slot', 'replacementTaskId'}
                   or type(entry['slot']) is not int or entry['slot'] not in (3, 4, 5)
                   or not isinstance(entry['replacementTaskId'], str) for entry in entries)):
        raise ValueError('种草替换图位或单图任务编号无效')
    slots = [entry['slot'] for entry in entries]
    leaf_ids = [entry['replacementTaskId'] for entry in entries]
    if slots != sorted(set(slots)) or len(set(leaf_ids)) != len(leaf_ids):
        raise ValueError('每个失败图位须对应一个独立新方案')

    base = engine.get(data['baseTaskId'])
    old = base.get('request') or {}
    rows = base.get('results') or []
    old_shots = (base.get('plan') or {}).get('shots') or []
    if (base.get('productId') != product['id'] or base.get('status') != 'needs_revision'
            or base.get('pending') or base.get('suiteRevisionFrom') or old.get('mode') != 'suite'
            or old.get('count') != 7 or old.get('preserveSourcePixels')):
        raise ValueError('只可组合当前商品明确失败的完整七图和已过检的新单图方案')
    if ([r.get('index') for r in rows] != list(range(7)) or [s.get('apparelKind') for s in old_shots] != ORDER
            or [i for i, row in enumerate(rows) if not passed(row)] != slots
            or any(rows[slot].get('review', {}).get('blocking') is not True for slot in slots)):
        raise ValueError('只能替换实际未通过的种草图位，其余原图须独立过检')

    source = old.get('referenceSha256')
    plan = copy.deepcopy(base['plan'])
    leaves = {}
    for slot, leaf_id in zip(slots, leaf_ids):
        leaf = engine.get(leaf_id)
        new = leaf.get('request') or {}
        after = leaf.get('results') or []
        if (leaf.get('productId') != product['id'] or leaf.get('status') != 'completed' or leaf.get('pending')
                or new.get('mode') != 'suite' or new.get('count') != 1 or new.get('preserveSourcePixels')
                or len(after) != 1 or after[0].get('index') != 0 or not passed(after[0])):
            raise ValueError('替换图须是当前商品已独立过检的新单图')
        card = after[0].get('shot') or {}
        if (leaf.get('plan') or {}).get('shots') != [card] or card.get('apparelKind') != 'ins':
            raise ValueError('替换图须绑定真实新种草策划')
        if (not source or source != new.get('referenceSha256')
                or (old.get('apparelSuite') or {}).get('productFacts') != (new.get('apparelSuite') or {}).get('productFacts')
                or old.get('noText') != new.get('noText') or old.get('templateExecutionPolicy') != 'official-artwork-v1'
                or new.get('templateExecutionPolicy') != 'official-artwork-v1'):
            raise ValueError('新方案必须沿同款原图、商品事实及完整原模板执行策略')
        if old.get('sourceDetailPolicy'):
            import source_detail_contract as details
            if new.get('sourceDetailPolicy') != old['sourceDetailPolicy']:
                raise ValueError('新方案原图细节策略已改变')
            details.assert_contract(base.get('sourceDetailContract'), source)
            details.assert_contract(leaf.get('sourceDetailContract'), source)
        template = card.get('officialTemplate') or {}
        if not template.get('id') or template['id'] == (old_shots[slot].get('officialTemplate') or {}).get('id'):
            raise ValueError('原模板未改变，不能冒充新方案绕过一次纠正上限')
        plan['shots'][slot] = {**copy.deepcopy(card), 'index': slot}
        leaves[leaf_id] = leaf

    from lifestyle_variety import validate_plan
    validate_plan(plan)
    groups = gallery.variant_colours.catalog(product)
    master_key = gallery.variant_colours.resolve(groups, product.get('masterColor'))
    if source[0] not in gallery.source_hash(product, master_key, groups):
        raise ValueError('原片不是当前商品已核实母版色样')
    gallery.size_checked(product, old['apparelSuite'], groups)

    kept = [row for row in rows if row['index'] not in slots]
    pictures = [(base, kept)] + [(leaf, leaf['results']) for leaf in leaves.values()]
    for task, results in pictures:
        for row in results:
            if row.get('productionMethod') == 'verified-source-pixel-main-v1':
                from source_main_candidate_proof import preserved_main_proof
                preserved_main_proof(task, row, engine)
            elif row.get('shot', {}).get('apparelKind') != 'size':
                gallery.provider_checked(row, jobs)
            if row.get('shot', {}).get('apparelKind') in ('seller', 'ins'):
                gallery.template_checked(row)

    assets = {}
    for task, results in pictures:
        request = task['request']
        inputs = dict(request.get('assetSha256', {}))
        inputs.update(zip(request['references'], request['referenceSha256']))
        for url, sha in inputs.items():
            if engine.asset(url)[1] != sha:
                raise ValueError('原输入文件哈希已改变')
            assets[url] = sha
        for row in results:
            for url in (row['image'], row.get('rawModelOutput') or row.get('raw')):
                if url:
                    assets[url] = engine.asset(url)[1]

    recipe = copy.deepcopy(old)
    for key in ('postprocessRecovery', 'lifestyleRecovery', 'reusedGeneration', 'reusedPlan', 'reusedPlates'):
        recipe.pop(key, None)
    labels = ', '.join(str(slot + 1) for slot in slots)
    recipe['brief'] += '\n[USER-AUTHORISED NEW DESIGN, overriding only the old slot ' + labels + ' template instruction]\n' + data['userInstruction']
    recipe['assetSha256'].update(assets)
    recipe['officialTemplates'] = [copy.deepcopy(shot['officialTemplate']) for shot in plan['shots'] if shot.get('officialTemplate')]
    apparel = recipe['apparelSuite']
    apparel['brief'] = recipe['brief']
    for slot in slots:
        apparel['slots'][slot]['officialTemplate'] = copy.deepcopy(plan['shots'][slot]['officialTemplate'])
    apparel['lifestyleTemplateIds'] = [shot['officialTemplate']['id'] for shot in plan['shots'] if shot['apparelKind'] == 'ins']
    plan['apparelSuite'] = copy.deepcopy(apparel)
    digests = {leaf_id: digest(leaf) for leaf_id, leaf in leaves.items()}
    lineage = {'replacementDigests': digests} if 'replacements' in data else {'replacementDigest': digests[leaf_ids[0]]}
    recipe['suiteRevision'] = {'version': VERSION, **copy.deepcopy(data), 'baseDigest': digest(base),
        **lineage, 'productTruthSha256': digest(gallery.product_truth(product)), 'plan': plan,
        'oldFailuresPreserved': True, 'paidImageRetriesReset': False, 'qualityThresholdsChanged': False}
    return recipe


def start(data,product):
    import image_engine as engine,image_engine_gallery as gallery,image_provider
    if set(data)!={'productId','requestId','suiteRevision'}or data['productId']!=product['id']:
        raise ValueError('新模板组合只接收当前商品、请求号与明确的新方案')
    request_id=data.get('requestId')
    if not isinstance(request_id,str)or not re.fullmatch('[a-f0-9-]{20,64}',request_id):raise ValueError('缺少有效请求编号')
    with engine.LOCK,closing(engine.db())as db:
        row=db.execute('SELECT body FROM tasks WHERE request_id=?',(request_id,)).fetchone()
        if row:
            prior=json.loads(row[0]);saved=prior['request'].get('suiteRevision')or{}
            if prior['productId']!=product['id']or any(saved.get(k)!=v for k,v in data['suiteRevision'].items()):
                raise ValueError('请求号已用于不同的新方案')
            return prior # Read only: interrupted/unknown tasks are never relaunched.
        engine.require_codex()
        recipe=freeze(data['suiteRevision'],product,engine,gallery,{j['id']:j for j in image_provider.jobs()['jobs']})
        task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product.get('name',''),
            'requestId':request_id,'signature':digest(recipe),'version':VERSION,'status':'queued','created':time.time(),
            'request':recipe,'results':[],'humanReviewed':False,'usage':'creative_candidate','skuBinding':None}
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])


def resume_dispatch(data,product,engine):
    if set(data)!={'productId','resumeFailedSuiteAssembly'} or data['productId']!=product['id']:
        raise ValueError('图库组合接续须绑定原商品和任务')
    with engine.LOCK:
        task=engine.get(data['resumeFailedSuiteAssembly']);req=task['request'];scope=req.get('suiteRevision')or{}
        if task['productId']!=product['id'] or scope.get('version')!=VERSION:
            raise ValueError('原任务并非当前商品的新模板组合')
        if task.get('suiteDispatchRecovery'):
            return task
        if (task['status']!='failed' or task.get('error')!='list index out of range'
            or not req.get('sourceMainCoverageRecheck') or task.get('signature')!=digest(req)
            or task.get('results')!=[] or any(key in task for key in
                ('pending','providerJobId','plan','suiteRevisionFrom','sourceCoverageReviewStarted','pairReviewIntendedAt','lifestyleSetReview'))):
            raise ValueError('仅接续误路由且在任何生成或审校前停止的原组合任务')
        base=engine.get(scope['baseTaskId']);leaf=engine.get(scope['replacementTaskId'])
        if digest(base)!=scope['baseDigest'] or digest(leaf)!=scope['replacementDigest']:
            raise ValueError('原七图及新单图已变化，不能接续')
        engine.require_codex()
        task.update(status='queued',suiteDispatchRecovery={'originalStatus':task['status'],
            'originalError':task.pop('error'),'originalUpdatedAt':task['updated'],
            'requestSignature':task['signature'],'previousReviewCalls':0})
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])


def execute(task,engine):
    scope=task['request']['suiteRevision']
    if scope.get('changeType') == 'market-text-localization':
        return __import__('image_engine_market_text').execute(task,engine)
    base=engine.get(scope['baseTaskId'])
    entries=replacement_entries(scope)
    leaves={entry['slot']:engine.get(entry['replacementTaskId']) for entry in entries}
    if digest(base)!=scope['baseDigest'] or any(digest(leaf)!=replacement_digest(scope,leaf['id']) for leaf in leaves.values()):
        raise ValueError('原七图或新单图回执已改变，停止组合')
    rows=copy.deepcopy(base['results'])
    for row in rows:
        row.update(originTaskId=base['id'],originResultIndex=row['index'])
        if row.get('productionMethod')=='verified-source-pixel-main-v1':
            row['sourceMainAssemblyProof']={'version':'source-main-completed-suite-assembly-v1',
                'sourceTaskId':base['id'],'sourceResultIndex':row['index'],'sourceTaskDigest':scope['baseDigest'],
                'sourceRowDigest':digest(base['results'][row['index']]),'assembledTaskId':task['id']}
    for slot,leaf in leaves.items():
        new=copy.deepcopy(leaf['results'][0]);new.update(index=slot,originTaskId=leaf['id'],originResultIndex=0)
        new['shot']=copy.deepcopy(scope['plan']['shots'][slot]);rows[slot]=new
    if 'replacements' in scope:
        audit={'newDesignSlots':list(leaves)}
        corrections={str(slot):leaf.get('automaticCorrections',[]) for slot,leaf in leaves.items()}
    else:
        audit={'newDesignSlot':scope['slot']}
        corrections=leaves[scope['slot']].get('automaticCorrections',[])
    task.update(plan=copy.deepcopy(scope['plan']),results=rows,status='reviewing',suiteRevisionFrom=base['id'],
        **replacement_lineage(scope),automaticCorrections=copy.deepcopy(base.get('automaticCorrections',[])),
        attempts=copy.deepcopy(base.get('attempts',[])),newDesignAutomaticCorrections=copy.deepcopy(corrections),
        revisionAudit={'retouchedPixels':0,'newImagesSubmittedByAssembly':0,'oldFailedTaskUnchanged':True,
            'reusedSlots':[i for i in range(7) if i not in leaves],**audit,'humanReviewed':False})
    if task['request'].get('sourceDetailPolicy'):
        from suite_source_contract import resolve
        contract,provenance=resolve(task,engine)
        task['sourceDetailContract']=contract
        task['sourceDetailContractAssemblyProof']=provenance
    engine.save(task)
    from lifestyle_variety import review_set
    if task.get('pairReviewIntendedAt'):
        raise ValueError('整组独立审校已发起，禁止重发未知请求')
    task['pairReviewIntendedAt']=time.time();engine.save(task)
    task['lifestyleSetReview']=review_set(task,engine.json_model);engine.save(task)
    blocked=task['lifestyleSetReview'].get('blocking')is not False or any(not passed(r)for r in rows)
    task.update(status='needs_revision'if blocked else'completed',completed=time.time());engine.save(task)
