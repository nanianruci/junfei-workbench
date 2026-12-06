"""A different factual chart layout; six passed photographs remain unchanged."""
import copy,hashlib,json,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,passed,ORDER
VERSION='source-data-size-table-new-layout-v1'

def align_context(task,engine):
    """Freeze the actual new design and recover only its unchanged source contract."""
    import source_detail_contract as details
    chart=task['request']['apparelSuite']['sizeChart']
    if chart.get('style')!='measurement-table-v1':raise ValueError('并非完整真实尺寸表版式')
    task.setdefault('sizeLayoutPriorBrief',task['request']['brief'])
    old='Use editorial-split-v1 and the current passed product preview.'
    new='Use measurement-table-v1: a complete full-canvas size table with no product photograph. The former split-preview layout is intentionally replaced ONLY for the size slot.'
    task['request']['brief']=task['request']['brief'].replace(old,new)
    task['request']['apparelSuite']['brief']=task['request']['brief']
    if not task.get('sourceDetailContract'):
        scope=task['request'].get('sizeTableLayoutRevision')or{}
        parent=engine.get(scope['sourceTaskId']);worn=parent['request'].get('sourceWornMainRevision')or{}
        source=engine.get(worn['baseTaskId'])
        if source['productId']!=task['productId']:raise ValueError('原图证据属于其他商品')
        details.assert_contract(source.get('sourceDetailContract'),task['request']['referenceSha256'])
        task['sourceDetailContract']=copy.deepcopy(source['sourceDetailContract'])
        task['sourceContractInheritance']={'sourceTaskId':source['id'],'sourceContractDigest':source['sourceDetailContract']['digest'],'originalFailuresUnchanged':True}
    details.assert_contract(task['sourceDetailContract'],task['request']['referenceSha256'])

def start(data,product):
    import image_engine as engine,image_engine_gallery as gallery,image_provider
    if set(data)!={'productId','sizeTableLayoutRevision'}or data['productId']!=product['id']or set(data['sizeTableLayoutRevision'])!={'sourceTaskId'}:raise ValueError('真实尺寸表新排版参数无效')
    parent_id=data['sizeTableLayoutRevision']['sourceTaskId'];rid=hashlib.sha256((VERSION+':'+parent_id).encode()).hexdigest()
    with engine.LOCK,closing(engine.db())as db:
        existing=db.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if existing:return json.loads(existing[0])
        parent=engine.get(parent_id);req=parent.get('request')or{};rows=parent.get('results')or[]
        if (parent.get('status')!='needs_revision'or parent.get('pending')or parent.get('productId')!=product['id']
            or req.get('count')!=7 or req.get('mode')!='suite'or req.get('preserveSourcePixels')or req.get('sizeTableLayoutRevision')
            or [r.get('index')for r in rows]!=list(range(7))or [s.get('apparelKind')for s in parent.get('plan',{}).get('shots',[])]!=ORDER
            or any(not passed(r)for r in rows[:6])or passed(rows[6])
            or rows[6].get('productionMethod')!='verified-size-data-typesetting'
            or req.get('apparelSuite',{}).get('sizeChart',{}).get('style')!='editorial-split-v1'):
            raise ValueError('仅接受六张照片完整过检、原商品预览尺码排版明确失败的同款七图')
        groups=gallery.variant_colours.catalog(product);old=gallery.size_checked(product,req['apparelSuite'],groups)
        jobs={j['id']:j for j in image_provider.jobs()['jobs']}
        for row in rows[:6]:
            gallery.provider_checked(row,jobs)
            if row['index']in(1,2,3,4,5):gallery.template_checked(row)
        recipe=copy.deepcopy(req);recipe.pop('sourceWornMainRevision',None)
        chart=recipe['apparelSuite']['sizeChart'];chart['style']='measurement-table-v1';chart.pop('preview',None)
        if any(chart.get(k)!=old.get(k)for k in('columns','rows','units','source','sourceEvidence')):raise ValueError('尺码原始数值或来源变化')
        recipe['sizeTableLayoutRevision']={'version':VERSION,'sourceTaskId':parent_id,'parentDigest':digest(parent),
            'sourceTableDigest':digest({k:old[k]for k in('columns','rows','units','source','sourceEvidence')}),
            'oldFailurePreserved':True,'thresholdsChanged':False,'imageRetriesReset':False}
        task=copy.deepcopy(parent);task.update(id=uuid.uuid4().hex,requestId=rid,version=VERSION,status='queued',created=time.time(),request=recipe)
        align_context(task,engine)
        task['signature']=digest(task['request']);task.pop('completed',None);task.pop('leaseUntil',None);engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    from shared_size_chart import render_candidate,layout_contract
    scope=task['request']['sizeTableLayoutRevision'];parent=engine.get(scope['sourceTaskId'])
    if digest(parent)!=scope['parentDigest']:raise ValueError('原六图/失败尺码回执已变化')
    chart=task['request']['apparelSuite']['sizeChart']
    if digest({k:chart[k]for k in('columns','rows','units','source','sourceEvidence')})!=scope['sourceTableDigest']:raise ValueError('真实尺码数据变化')
    old=copy.deepcopy(task['results'][6]);old['candidateRole']='superseded_explicit_size_layout';task.setdefault('attempts',[]).append(old)
    source,_=engine.asset(task['request']['references'][0]);row=render_candidate(chart,source,6,engine.cache)
    shot=copy.deepcopy(old['shot']);task['archivedSizeLayoutPlannerOriginal']=shot.pop('sizeLayoutPlannerOriginal',None)
    shot['scene']=layout_contract(chart);shot['camera']='Exact complete sourced size table, no photograph or invented garment view.'
    shot['copy']=['SIZE GUIDE','Garment measurements / '+chart['units'],'Compare with a similar garment before choosing your size.'];row['shot']=shot
    task['plan']['shots'][6]=copy.deepcopy(shot);task['plan']['apparelSuite']=copy.deepcopy(task['request']['apparelSuite']);task['results'][6]=row;engine.save(task)
    engine.review(task,row,task['request']['references'][0]);engine.save(task)
    task['sizeTableLayoutRevisionFrom']=parent['id'];task['sizeLayoutRevisionAudit']={'imageModelSubmissions':0,'sixPhotoPixelsChanged':0,
        'sourceMeasurementsChanged':False,'oldFailurePreserved':True,'oldCorrectionCountsReset':False,'humanReviewed':False}
    task.update(status='completed'if all(passed(r)for r in task['results'])else'needs_revision',completed=time.time());engine.save(task)

def context_start(data,product):
    import image_engine as engine
    if set(data)!={'productId','continueSizeTableContext'}or data['productId']!=product['id']:raise ValueError('尺寸表上下文接续参数无效')
    pid=data['continueSizeTableContext'];rid=hashlib.sha256(('size-table-context-wire-v1:'+pid).encode()).hexdigest()
    with engine.LOCK,closing(engine.db())as db:
        existing=db.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if existing:return json.loads(existing[0])
        parent=engine.get(pid);rows=parent.get('results')or[];req=parent.get('request')or{}
        issues=rows[6].get('review',{}).get('issues')if len(rows)==7 else None
        if (parent.get('productId')!=product['id']or parent.get('status')!='needs_revision'or parent.get('pending')
            or not req.get('sizeTableLayoutRevision')or req.get('sizeTableContextRecovery')
            or len(rows)!=7 or any(not passed(r)for r in rows[:6])
            or not isinstance(issues,list)or len(issues)!=1 or 'editorial-split'not in issues[0]
            or req.get('apparelSuite',{}).get('sizeChart',{}).get('style')!='measurement-table-v1'):
            raise ValueError('并非明确的新尺寸版式/旧质检上下文冲突；不重复其他失败检查')
        import io
        from PIL import Image
        from shared_size_chart import table
        from size_chart_layouts import measurement_table
        chart=req['apparelSuite']['sizeChart'];raw,_=measurement_table(table(chart));expected=Image.open(io.BytesIO(raw)).resize((1600,1600),Image.Resampling.LANCZOS)
        actual,sha=engine.asset(rows[6]['image'])
        if expected.convert('RGB').tobytes()!=actual.convert('RGB').tobytes():raise ValueError('现有尺寸图不是原数值的确定排版，不能沿上下文接续')
        engine.require_codex();task=copy.deepcopy(parent);task.update(id=uuid.uuid4().hex,requestId=rid,status='queued',created=time.time())
        task['request']['sizeTableContextRecovery']={'sourceTaskId':pid,'parentDigest':digest(parent),'imageSha256':sha,
            'originalReview':copy.deepcopy(rows[6]['review']),'pixelsChanged':0,'newImageModels':0,'thresholdsChanged':False}
        align_context(task,engine);shot=task['results'][6]['shot'];task['archivedSizeLayoutPlannerOriginal']=shot.pop('sizeLayoutPlannerOriginal',None)
        task['plan']['shots'][6]=copy.deepcopy(shot);task['plan']['apparelSuite']=copy.deepcopy(task['request']['apparelSuite'])
        task['signature']=digest(task['request']);task.pop('completed',None);task.pop('leaseUntil',None);engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def context_execute(task,engine):
    scope=task['request']['sizeTableContextRecovery'];parent=engine.get(scope['sourceTaskId'])
    if digest(parent)!=scope['parentDigest']or engine.asset(task['results'][6]['image'])[1]!=scope['imageSha256']:raise ValueError('原失败或尺码图字节已变化')
    engine.review(task,task['results'][6],task['request']['references'][0]);engine.save(task)
    task['contextRecoveryAudit']={'pixelsChanged':0,'newImageModels':0,'oldFailurePreserved':True,'sourceDataChanged':False,
        'oldRetriesReset':False,'thresholdsChanged':False,'humanReviewed':False}
    task.update(status='completed'if all(passed(r)for r in task['results'])else'needs_revision',completed=time.time());engine.save(task)


TEXT_ONLY_POLICY = 'verified-text-only-measurement-review-once-v1'


def text_only_evidence(task, engine):
    import io
    from PIL import Image
    from shared_size_chart import table
    from size_chart_layouts import measurement_table
    from source_detail_contract import FLAGS

    rows = task.get('results') or []
    recipe = task['request'].get('apparelSuite') or {}
    chart = recipe.get('sizeChart') or {}
    if (len(rows) != 7 or [row.get('index') for row in rows] != list(range(7))
            or [shot.get('apparelKind') for shot in task['plan']['shots']] != ORDER
            or not task.get('sourceDetailContract') or chart.get('style') != 'measurement-table-v1'
            or task.get('pending') or any(row.get('slot') == 6 for row in task.get('automaticCorrections', []))
            or any(row.get('index') == 6 for row in task.get('attempts', []))):
        raise ValueError('原七图已使用尺码复审或未采用真实无产品照的测量表')
    row = rows[6]
    review = row.get('review') or {}
    composition = row.get('compositionReview') or {}
    flags_only = {'真实原图独立检查未通过：' + flag for flag in FLAGS}
    if (row.get('productionMethod') != 'verified-size-data-typesetting' or row.get('providerJobId')
            or row.get('sizeLayout', {}).get('productPreviewIncluded') is not False
            or row.get('sizeDataSha256') != hashlib.sha256(json.dumps(chart, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            or review.get('blocking') is not True or review.get('identityPreserved') is not True
            or set(review.get('issues', [])) != flags_only or any(review.get(flag) is not False for flag in FLAGS)
            or composition.get('pass') is not True):
        raise ValueError('该尺码图包含其他实际问题，不能按无商品照上下文接续')
    raw, layout = measurement_table(table(chart))
    native = Image.open(io.BytesIO(raw))
    original, wire_sha = engine.asset(row['raw'])
    delivered, image_sha = engine.asset(row['image'])
    if (layout != row['sizeLayout'] or original.convert('RGB').tobytes() != native.convert('RGB').tobytes()
            or delivered.convert('RGB').tobytes() != native.resize((1600, 1600), Image.Resampling.LANCZOS).convert('RGB').tobytes()
            or composition.get('sha256') != image_sha):
        raise ValueError('现有尺码图与已确认的唯一原数据排版不符')
    return {'policy': TEXT_ONLY_POLICY, 'resultsDigest': digest(rows), 'sizeDataSha256': row['sizeDataSha256'],
            'wireSha256': wire_sha, 'imageSha256': image_sha, 'newImageGenerationCalls': 0, 'maximumNewReviews': 1}


def text_only_start(data, product, engine):
    import image_engine_gallery as gallery

    if set(data) != {'productId', 'continueTextOnlySizeReview'} or data['productId'] != product['id']:
        raise ValueError('无产品照的尺码复审仅处理一个原商品任务')
    with engine.LOCK:
        task = engine.get(data['continueTextOnlySizeReview'])
        if task['productId'] != product['id']:
            raise ValueError('原尺码任务不属于当前产品')
        if task.get('textOnlySizeReview'):
            return task
        if task['status'] != 'needs_revision':
            raise ValueError('原尺码图未完成或无失败待核对')
        evidence = text_only_evidence(task, engine)
        gallery.size_checked(product, task['request']['apparelSuite'], gallery.variant_colours.catalog(product))
        engine.assert_assets(task)
        engine.require_codex()
        task.update(textOnlySizeReview=evidence, status='queued', error=None)
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])


def text_only_execute(task, engine):
    scope = task['textOnlySizeReview']
    if scope.get('started') or scope != text_only_evidence(task, engine):
        raise ValueError('原尺码复审意图已开始或原回执变化，仅沿原任务对账')
    scope['started'] = True
    row = task['results'][6]
    failed = {**copy.deepcopy(row), 'candidateRole': 'superseded_size_chart_applicability_review'}
    task.setdefault('attempts', []).append(failed)
    task.setdefault('automaticCorrections', []).append({'slot': 6, 'policy': TEXT_ONLY_POLICY,
        'reason': failed['review'], 'maximumRetries': 1, 'newImageGenerationCalls': 0})
    engine.save(task)
    engine.review(task, row, task['request']['references'][row['shot']['sourceIndex']])
    scope['returned'] = True
    task['lifestyleSetReview'] = __import__('lifestyle_variety').review_set(task, engine.json_model)
    task.update(status='completed' if all(passed(result) for result in task['results'])
                and task['lifestyleSetReview'].get('blocking') is False else 'needs_revision', completed=time.time())
    engine.save(task)
