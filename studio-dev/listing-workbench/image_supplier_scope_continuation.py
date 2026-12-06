"""Same-ID storyboard amendment for a completed real supplier scope.

No old mask, review or counter is approved/reset. This only revises unsent
artwork to current measured sizes and the user's same-wearer instruction.
"""
import copy,hashlib,json,time
from pathlib import Path
import commercial_image_review as commercial
import commercial_foreground_photo as foreground
import listing_supplier_scope_continuation as source_scope
from image_engine_suite_revision import digest,ORDER
FIELD='supplierScopeImageContinuation'

def current_photo_binding(asset,observed,engine):
    from PIL import Image,ImageChops,ImageStat
    origin=asset.get('originUrl');sha=asset.get('sha256')
    original,actual_sha=engine.asset(asset['url'])
    if actual_sha!=sha:raise ValueError('原主图文件摘要变化')
    for o in observed['observations']:
        url=o.get('image',{}).get('url')
        if not origin or url not in (origin,origin+'_.webp'):continue
        path=Path(o['file']);raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=o['sha256']:raise ValueError('当前实际颜色照片字节变化')
        current=Image.open(path).convert('RGB');old=original.convert('RGB')
        if current.size!=old.size:raise ValueError('原照片与当前编码变体尺寸不同，不能推断同片')
        means=ImageStat.Stat(ImageChops.difference(current,old)).mean
        if max(means)>3:raise ValueError('原片与当前实际编码变体像素差异过大，保留原任务核对')
        return {'originalURL':origin,'observedURL':url,'originalSHA256':sha,'currentObservedSHA256':o['sha256'],'sameDimensions':list(old.size),'meanAbsoluteRGBEncodingDifference':means,'originalBytesUnchanged':True}
    raise ValueError('当前原货源未观察到原主图照片或其明确CDN编码变体')

def amended_request(task,product,engine):
    source_scope.authorize(product['id'])
    req=task.get('request')or{};suite=req.get('apparelSuite')or{}
    if(task.get('status')!='failed'or not foreground.measurement_only_upper(task)
       or req.get('count')!=7 or [s.get('apparelKind')for s in task.get('plan',{}).get('shots',[])]!=ORDER
       or req.get('mainProductionPolicy')!='original-source-main-v1'or req.get('sourceDetailPolicy')!='source-grounded-details-v1'
       or not task.get('sourceDetailContract')or req.get('templateExecutionPolicy')!='official-artwork-v1'
       or len(req.get('officialTemplates',[]))!=5 or not commercial.authorization(product['id'])
       or task.get(commercial.FIELD)):raise ValueError('不是未生成的原上衣计量选区故障，不能改任务或重置次数')
    # Use the original photo/contract. Its exact original supplier URL must still
    # be present among the independently observed current real-colour photos.
    primary=req['references'][0];sha=req['referenceSha256'][0];assets=product.get('assets')or[]
    asset=next((a for a in assets if a.get('url')==primary and a.get('sha256')==sha),None)
    coverage=product.get('supplierVariantCoverage')or{};path=Path(coverage['evidence']);raw=path.read_bytes();observed=json.loads(raw)
    if not asset or asset.get('sourceSupplierUrl')!=product['sourceUrl']:raise ValueError('原主图不是本品原供应商照片')
    if observed.get('productId')!=product['id']or observed.get('sourceUrl')!=product['sourceUrl']:raise ValueError('当前原货源不是本品')
    photo_binding=current_photo_binding(asset,observed,engine)
    # Validate actual rows, chart bytes, same parent and all current SKU support.
    probe={'productId':product['id'],'inputSnapshot':{'product':product}}
    proof=source_scope.source_scope(probe,product)
    chart=__import__('shared_size_chart').from_product(product);chart['style']='measurement-table-v1'
    if chart['rows']==suite.get('sizeChart',{}).get('rows')and req.get('lifestyleModelPolicy')=='same-model-distinct-scenes-v1':raise ValueError('没有真实新规格或模特要求，不重复策划')
    updated=copy.deepcopy(req);s=updated['apparelSuite']
    instructions=('Use the SAME actual source-visible adult woman in every wearing image, including supporting panels. '
        'Preserve visible dark hair, lower face, skin and build; retain the source upper-face crop rather than invent an unseen full face. '
        'The sheer high-neck inner layer, necklaces, bracelets and dark bottoms are styling only, not sold. '
        'The three lifestyle images must differ in setting, pose, framing and composition; original template example people are layout only.')
    brief=req['brief'].replace('Show three different adult models in different scenes and presentations,',
        'Show the same source-visible adult woman in three different scenes and presentations,').replace('use the supplied true XL garment measurements.',
        'use all current supplied real garment measurement rows.')
    brief+='\nCURRENT SOURCE-SCOPE AMENDMENT: '+instructions+' Exact current chart in cm: '+json.dumps({'columns':chart['columns'],'rows':chart['rows']},ensure_ascii=False)+'. All previous internal measurement masks remain rejected and are not used to edit or certify the new main.'
    updated['brief']=s['brief']=brief;s['sizeChart']=chart
    s['consistency']={'sameModelAcrossModelShots':True,'exactScene':False,'instructions':instructions,'modelReference':{'url':primary,'sha256':sha}}
    s['sameModelLifestyle']=True;updated['assetSha256'][primary]=sha
    updated.update(lifestyleModelPolicy='same-model-distinct-scenes-v1',lifestyleVarietyPolicy='distinct-template-presentation-v1',lifestylePromptPolicy='explicit-presentation-v1',commercialImageReviewPolicy=commercial.authorization(product['id']),sizeRenderingPolicy='verified-typeset-v1',sizeLayoutCompiler='layout-contract-v2')
    engine.assert_assets({**task,'request':updated})
    return updated,{'sourceProof':proof,'originalPrimaryURL':asset['originUrl'],'originalPrimarySHA256':sha,'currentPhotoBinding':photo_binding,'currentObservationSHA256':hashlib.sha256(raw).hexdigest(),'oldSizeRows':suite['sizeChart']['rows'],'newSizeRows':chart['rows'],'sameModelReference':primary,'oldFailuresAndCountsPreserved':True,'newSourceAnalyses':0,'newMainGenerations':0}

def start(data,product,engine):
    if set(data)!={'productId','reconcileOriginalImageSupplierScope'}or data['productId']!=product['id']:raise ValueError('须绑定当前商品和原图片任务')
    with engine.LOCK:
        task=engine.get(data['reconcileOriginalImageSupplierScope'])
        if task['productId']!=product['id']:raise ValueError('原图片商品不符')
        if task.get(FIELD):return task
        if task['id']in engine.ACTIVE:raise ValueError('原图片仍在运行，仅查询原ID')
        request,proof=amended_request(task,product,engine);old=copy.deepcopy(task)
        task[FIELD]={'phase':'queued','originalSnapshot':old,'originalDigest':digest(old),'originalRequestDigest':digest(old['request']),'originalPlanDigest':digest(old['plan']),'currentRequestDigest':digest(request),'proof':proof,'newStoryboardCalls':0,'originalAllCountersUnchanged':True}
        task['request']=request;task['signature']=hashlib.sha256(json.dumps(request,sort_keys=True).encode()).hexdigest();task['status']='queued';task.pop('error',None);engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def prepare(task,engine):
    scope=task[FIELD]
    if scope['phase']=='completed':return
    if scope['phase']!='queued'or digest(task['request'])!=scope['currentRequestDigest']or digest(scope['originalSnapshot'])!=scope['originalDigest']:raise ValueError('原规格策划已提交或输入变化，仅核对原回执')
    req=task['request'];official=req['officialTemplates'];scope.update(phase='storyboard_intent',storyboardIntendedAt=time.time());engine.save(task)
    context={'count':7,'brief':req['brief'],'noText':req['noText'],'previousReturnedStoryboard':scope['originalSnapshot']['plannerProposal'],
        'sourceOnlyDetails':task['sourceDetailContract'],'productReferenceCount':len(req['references']),
        'officialTemplateReferences':[{'id':r['id'],'style':r['style'],'referenceImageIndex':len(req['references'])+i+1,'originalPrompt':r['prompt']}for i,r in enumerate(official)]}
    context.update(__import__('apparel_suite').planning_context(req['apparelSuite']))
    instruction=(__import__('image_engine_prompts').director_for(req)+'\n'+__import__('consistent_lifestyle').DIRECTOR_RULE+
        '\nCURRENT STAGE: REVISE THE EXISTING UNSENT SEVEN-SHOT STORYBOARD FOR REAL COMPLETE SOURCE SIZE SCOPE AND SAME WEARER. '
        'Keep assigned original templates in original order and source-visible garment construction. Return the complete seven-shot JSON schema. '
        'Every shot evidence is one nonempty plain string; copy is zero to four strings, each <=120 chars. Use sourceIndex0 on the data-only final size slot; actual measurements come only from provided chart. '
        'For every ins return templateDesign and lifestylePresentation with settingFamily, modelAppearance, pose, framing, composition, styling. '
        'All visible models are the same selected source woman. Different template example people must not replace her. Never repeat the obsolete three-different-model instruction.')
    proposal=engine.json_model(instruction,context,req['references']+[r['url']for r in official],'original_image_verified_supplier_scope_storyboard_revision')
    scope.update(returnedStoryboard=copy.deepcopy(proposal),newStoryboardCalls=1,phase='storyboard_returned');engine.save(task)
    plan=engine.normalize_shots(__import__('size_plan_wire').canonicalize(proposal,req),7,len(req['references']),req['noText'],reference_dimensions=[engine.asset(u)[0].size for u in req['references']])
    plan=__import__('apparel_suite').normalize_plan(plan,req['apparelSuite'])
    for card in plan['shots']:
        if card['apparelKind']=='size':__import__('shared_size_chart').apply_layout(card,req['apparelSuite']['sizeChart'])
    __import__('lifestyle_variety').validate_plan(plan,same_model=True)
    if [s.get('apparelKind')for s in plan['shots']]!=ORDER:raise ValueError('新实际分镜七图图位不符')
    task.update(plannerProposal=proposal,plan=plan,status='failed',error=scope['originalSnapshot']['error']);scope.update(phase='completed',completedAt=time.time(),newPlanDigest=digest(plan));engine.save(task)
    if not commercial.eligible(task):raise ValueError('原计量故障商业复核入口未匹配，保留新分镜不冒充已出图')
    snapshot=copy.deepcopy(task)
    task[commercial.FIELD]={'phase':'queued','policy':commercial.authorization(task['productId']),'originalSnapshot':snapshot,'originalDigest':digest(snapshot),'requestDigest':digest(req),'planDigest':digest(plan),'oldFailuresAndCountsPreserved':True,'mainImageGenerations':0,'newSourceAnalyses':0,'newSuitePlanningCalls':1,'newSuitePlanningReason':'real complete source size scope and current same-model instruction'}
    task['status']='queued';task.pop('error',None);engine.save(task)
