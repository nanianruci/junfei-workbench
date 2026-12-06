"""Assemble genuinely new detail-template designs without retouch or retry reset."""
import copy,hashlib,json,re,time,uuid
from contextlib import closing
import source_detail_contract as details
from image_engine_suite_revision import passed,ORDER

VERSION='source-checked-detail-template-revision-v1'
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def set_passed(value):
    return (isinstance(value,dict)and value.get('blocking')is False and not value.get('issues')
        and len(value.get('pairs',[]))==3 and all(all(p.get(k)is True for k in('sceneDistinct','modelDistinct','presentationDistinct'))for p in value['pairs']))

def freeze(config,product,engine,gallery,jobs):
    if (not isinstance(config,dict)or not {'baseTaskId','replacements','userInstruction'}.issubset(config)or set(config)-{'baseTaskId','replacements','userInstruction','colourFeasibilityFailureTaskId'}
        or not isinstance(config['userInstruction'],str)or not 10<=len(config['userInstruction'])<=2000
        or not isinstance(config['replacements'],list)or not 1<=len(config['replacements'])<=2):raise ValueError('须明确原七图和不同模板的新细节方案')
    base=engine.get(config['baseTaskId']);old=base.get('request')or{};rows=base.get('results')or[];cards=base.get('plan',{}).get('shots')or[]
    feasibility=None
    if config.get('colourFeasibilityFailureTaskId'):
        import template_colour_feasibility as colour
        feasibility=colour.failure(config['colourFeasibilityFailureTaskId'],base,engine)
    if (base.get('productId')!=product['id']or base.get('status')!=('completed'if feasibility else'needs_revision')or base.get('pending')
        or((base.get('detailTemplateRevisionFrom')or base.get('suiteRevisionFrom'))and not feasibility)
        or old.get('mode')!='suite'or old.get('count')!=7 or old.get('preserveSourcePixels')
        or old.get('sourceDetailPolicy')!=details.POLICY or [r.get('index')for r in rows]!=list(range(7))
        or [s.get('apparelKind')for s in cards]!=ORDER or not set_passed(base.get('lifestyleSetReview'))):
        raise ValueError('细节新方案仅组合完整七图、已过检且不变的三张种草和明确失败的细节')
    details.assert_contract(base.get('sourceDetailContract'),old['referenceSha256'])
    replacements={}
    for handle in config['replacements']:
        if not isinstance(handle,dict)or set(handle)!={'slot','taskId'}or type(handle['slot'])is not int or handle['slot']not in(1,2)or handle['slot']in replacements:
            raise ValueError('细节替换只允许唯一的第2/3图位')
        replacements[handle['slot']]=engine.get(handle['taskId'])
    if feasibility:
        if any(not passed(row)for row in rows)or sorted(replacements)!=[feasibility['slot']]:raise ValueError('颜色可执行性改版仅替换有失败证据的一张模板，其余六图须过检')
    elif sorted(replacements)!=[i for i,row in enumerate(rows)if not passed(row)]:raise ValueError('新方案须精确替换全部失败细节，不能隐藏其他失败')
    plan=copy.deepcopy(base['plan']);selected=copy.deepcopy(rows);assets={};leaves={}
    for slot,leaf in replacements.items():
        new=leaf.get('request')or{};after=leaf.get('results')or[]
        if (leaf.get('productId')!=product['id']or leaf.get('status')!='completed'or leaf.get('pending')
            or new.get('mode')!='suite'or new.get('count')!=1 or new.get('preserveSourcePixels')
            or new.get('sourceDetailPolicy')!=details.POLICY or len(after)!=1 or after[0].get('index')!=0 or not passed(after[0])
            or new.get('referenceSha256')!=old.get('referenceSha256')or new.get('noText')!=old.get('noText')
            or new.get('apparelSuite',{}).get('productFacts')!=old.get('apparelSuite',{}).get('productFacts')):
            raise ValueError('新细节必须是同账号商品原片、相同事实和原质检独立通过的单图')
        details.assert_contract(leaf.get('sourceDetailContract'),new['referenceSha256'])
        card=after[0].get('shot')or{}
        if (card.get('apparelKind')!='seller'or leaf.get('plan',{}).get('shots')!=[card]
            or not card.get('officialTemplate',{}).get('id')
            or card['officialTemplate']['id']==cards[slot].get('officialTemplate',{}).get('id')):
            raise ValueError('原模板必须实际改变，不能通过新编号重置原纠正次数')
        previous=cards[slot]['officialTemplate'];current=card['officialTemplate']
        if (not current.get('promptSha256')or current['promptSha256']==previous.get('promptSha256')
            or (current.get('originalSha256')or current.get('sha256'))==(previous.get('originalSha256')or previous.get('sha256'))):
            raise ValueError('模板原配图和完整原文都必须实际改变')
        row=copy.deepcopy(after[0]);row.update(index=slot,originTaskId=leaf['id'],originResultIndex=0)
        card=copy.deepcopy(card);card['index']=slot;row['shot']=card;selected[slot]=row;plan['shots'][slot]=card
        leaves[str(slot)]={'taskId':leaf['id'],'digest':digest(leaf)}
    groups=gallery.variant_colours.catalog(product);key=gallery.variant_colours.resolve(groups,product.get('masterColor'))
    if old['referenceSha256'][0]not in gallery.source_hash(product,key,groups):raise ValueError('商品真实母版色或同款原图已改变')
    gallery.size_checked(product,old['apparelSuite'],groups)
    for slot,row in enumerate(selected):
        if any(row.get('review',{}).get(k)is not True for k in details.FLAGS):raise ValueError('任一新旧图的真实结构/图案/颜色检查未通过')
        if slot!=6:gallery.provider_checked(row,jobs)
        if slot in(1,2,3,4,5):gallery.template_checked(row)
        assets[row['image']]=engine.asset(row['image'])[1]
        original=row.get('rawModelOutput')or row.get('raw')
        if original:assets[original]=engine.asset(original)[1]
    for task in[base,*replacements.values()]:
        engine.assert_assets(task)
        for url,sha in zip(task['request']['references'],task['request']['referenceSha256']):
            if engine.asset(url)[1]!=sha:raise ValueError('原图哈希已改变')
            assets[url]=sha
        for url,sha in task['request'].get('assetSha256',{}).items():
            if engine.asset(url)[1]!=sha:raise ValueError('模板或冻结输入哈希已改变')
            assets[url]=sha
    recipe=copy.deepcopy(old)
    for name in('suiteRevision','postprocessRecovery','lifestyleRecovery','reusedGeneration','reusedPlan','reusedPlates','compositionRecovery'):
        recipe.pop(name,None)
    recipe['brief']+='\n[USER-REQUESTED TOOL REVISION; only the listed detail templates are superseded]\n'+config['userInstruction']
    recipe['assetSha256'].update(assets)
    recipe['officialTemplates']=[copy.deepcopy(c['officialTemplate'])for c in plan['shots']if c.get('officialTemplate')]
    apparel=recipe['apparelSuite'];apparel['brief']=recipe['brief']
    for slot in replacements:apparel['slots'][slot]['officialTemplate']=copy.deepcopy(plan['shots'][slot]['officialTemplate'])
    apparel['pointTemplateIds']=[c['officialTemplate']['id']for c in plan['shots']if c['apparelKind']=='seller']
    plan['apparelSuite']=copy.deepcopy(apparel)
    recipe['detailTemplateRevision']={'version':VERSION,**copy.deepcopy(config),'baseDigest':digest(base),'leaves':leaves,
        'plan':plan,'selectedRows':selected,'productTruthSha256':digest(gallery.product_truth(product)),
        'oldFailuresPreserved':True,'retryCountersReset':False,'retouchedPixels':0,'qualityThresholdsChanged':False,
        **({'colourFeasibilityEvidence':feasibility}if feasibility else{})}
    return recipe

def start(data,product):
    import image_engine as engine,image_engine_gallery as gallery,image_provider
    if set(data)!={'productId','requestId','detailTemplateRevision'}or data['productId']!=product['id']or not re.fullmatch('[a-f0-9-]{20,64}',str(data.get('requestId',''))):
        raise ValueError('新细节组合须绑定当前商品与原请求编号')
    with engine.LOCK,closing(engine.db())as c:
        old=c.execute('SELECT body FROM tasks WHERE request_id=?',(data['requestId'],)).fetchone()
        if old:
            task=json.loads(old[0]);scope=task['request'].get('detailTemplateRevision')or{}
            if task['productId']!=product['id']or any(scope.get(k)!=v for k,v in data['detailTemplateRevision'].items()):raise ValueError('请求编号已用于其他新细节组合')
            return task
        engine.require_codex()
        recipe=freeze(data['detailTemplateRevision'],product,engine,gallery,{j['id']:j for j in image_provider.jobs()['jobs']})
        task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product.get('name',''),'requestId':data['requestId'],
            'signature':digest(recipe),'version':VERSION,'status':'queued','created':time.time(),'request':recipe,
            'results':[],'humanReviewed':False,'usage':'creative_candidate','skuBinding':None}
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    scope=task['request']['detailTemplateRevision'];base=engine.get(scope['baseTaskId'])
    if digest(base)!=scope['baseDigest']or any(digest(engine.get(leaf['taskId']))!=leaf['digest']for leaf in scope['leaves'].values()):raise ValueError('原任务或新细节回执已改变，停止组合')
    if scope.get('colourFeasibilityEvidence'):
        import template_colour_feasibility as colour
        evidence=scope['colourFeasibilityEvidence']
        if colour.digest(engine.get(evidence['taskId']))!=evidence['digest']:raise ValueError('原颜色失败回执改变，停止新版模板组合')
    rows=copy.deepcopy(scope['selectedRows']);slots={int(s)for s in scope['leaves']}
    for i,row in enumerate(rows):
        if i not in slots:row.update(originTaskId=base['id'],originResultIndex=i)
    task.update(plan=copy.deepcopy(scope['plan']),results=rows,sourceDetailContract=copy.deepcopy(base['sourceDetailContract']),
        lifestyleSetReview=copy.deepcopy(base['lifestyleSetReview']),lifestyleReviewReusedFrom=base['id'],
        detailTemplateRevisionFrom=base['id'],automaticCorrections=copy.deepcopy(base.get('automaticCorrections',[])),
        attempts=copy.deepcopy(base.get('attempts',[]))+[{**copy.deepcopy(base['results'][i]),'candidateRole':'superseded_detail_template_design'}for i in sorted(slots)],
        newDesignAutomaticCorrections={s:copy.deepcopy(engine.get(leaf['taskId']).get('automaticCorrections',[]))for s,leaf in scope['leaves'].items()},
        revisionAudit={'retouchedPixels':0,'newImagesSubmittedByAssembly':0,'oldTasksUnchanged':True,'newTemplateSlots':sorted(slots),'humanReviewed':False,**({'reason':'colour_feasibility','failureTaskId':scope['colourFeasibilityEvidence']['taskId']}if scope.get('colourFeasibilityEvidence')else{})})
    if not set_passed(task['lifestyleSetReview'])or any(not passed(r)or any(r.get('review',{}).get(k)is not True for k in details.FLAGS)for r in rows):raise ValueError('组合不能放行未过检的图像')
    task.update(status='completed',completed=time.time());task.pop('pending',None);engine.save(task)
