"""One new actual-source analysis on an original main with zero image submissions.

New same-colour front views replace contradictory other-colour construction
views. All original requests/receipts survive, with the same image intent/cap.
"""
import copy,hashlib,json,re
from contextlib import closing
from pathlib import PureWindowsPath
import app_paths
from image_engine_suite_revision import digest

FIELD='reviseUnsubmittedMainSources'
VERSION='original-unsent-main-new-source-evidence-v1'

def eligible(task):
    req=task.get('request',{});grant=req.get('referenceGeneratedMain',{})
    return (task.get('status')=='failed' and req.get('mode')=='suite' and req.get('count')==1
        and req.get('sourceDetailPolicy')=='source-grounded-details-v1'
        and req.get('mainProductionPolicy')=='explicit-reference-generated-colour-main-v1'
        and grant.get('confirmed')is True and grant.get('maximumGenerations')==2
        and not task.get('unsubmittedMainSourceRevision')
        and task.get('error','').startswith('真实同款参考存在未解决的结构冲突：')
        and not any(task.get(k) for k in ('pending','results','attempts','automaticCorrections','providerJobId',
            'sourceDetailContract','plannerProposal','plan','backgroundPlates','colourVariantContextRecovery')))

def assert_unsent(product_id,task_id,images):
    with closing(images.storage())as db:
        count=db.execute('SELECT count(*) FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
            (product_id,'image-engine-'+task_id+'-%')).fetchone()[0]
    if count:raise ValueError('原主图已有图片提交或未知结果，禁止重做来源分析')

def bound_roles(req):
    refs=req['references'];hashes=req['referenceSha256'];roles=req['apparelSuite']['references']
    if len(refs)!=3 or len(hashes)!=3 or len(roles)!=3:raise ValueError('参考角色数量不符')
    result=[]
    for i,row in enumerate(roles):
        if(row.get('sourceIndex')!=i or row.get('role')!=('primary' if i==0 else 'detail')
            or row.get('sameProduct')is not True or row.get('url',refs[i])!=refs[i]
            or row.get('sha256',hashes[i])!=hashes[i]):raise ValueError('参考角色不是同一有序原片，不修写真实来源')
        result.append({**copy.deepcopy(row),'url':refs[i],'sha256':hashes[i]})
    return result

def aligned_plan(task):
    import apparel_suite
    req=task['request'];original=task['unsubmittedMainSourceRevision']['originalRequest']
    recipe=copy.deepcopy(req['apparelSuite']);plan=copy.deepcopy(task['plan'])
    historical=copy.deepcopy(req);historical['apparelSuite']['references']=task['sourceRoleBindingRecovery']['originalRoles']
    if hashlib.sha256(json.dumps(historical,sort_keys=True).encode()).hexdigest()!=task['sourceRoleBindingRecovery']['originalSignature']:
        raise ValueError('来源修订后原请求除已记录地址字段外改变，停止')
    if recipe.get('brief')not in (req['brief'],original['brief']):raise ValueError('服装要求不属于原请求或已授权来源修订')
    without=lambda value:{k:v for k,v in value.items()if k not in ('brief','references')}
    if without(plan.get('apparelSuite',{}))!=without(recipe):raise ValueError('原分镜除本地参考字段外还有变化，不接续')
    recipe['brief']=req['brief'];recipe['references']=bound_roles(req);plan['apparelSuite']=recipe
    compiled=[]
    for source_shot in plan['shots']:
        shot=copy.deepcopy(source_shot)
        shot['apparelReferenceRoles']=apparel_suite.render_references(recipe,shot,construction_anchor=shot.get('constructionAnchor'))
        compiled.append(apparel_suite.compile_shot(plan,shot,req['brief'],no_text=req.get('noText',False)))
    if len(compiled)!=1 or not compiled[0]:raise ValueError('原单图完整编译预检未通过')
    return recipe,plan,compiled

def evidence_for(product,task,evidence_id,engine):
    import image_engine_gallery as gallery,variant_colours
    evidence=next((x for x in product.get('supplementarySupplierImageEvidence',[])if x.get('id')==evidence_id),None)
    req=task['request'];key=req['referenceGeneratedMain']['colourKey'];groups=variant_colours.catalog(product)
    offer=product.get('sourceUrl');match=re.fullmatch(r'https://detail\.1688\.com/offer/(\d+)\.html',str(offer))
    if (not match or not evidence or evidence.get('productId')!=product['id'] or evidence.get('sourceUrl')!=offer
        or evidence.get('purpose')!='new_same_colour_front_source_analysis'
        or evidence.get('colourKey')!=key or evidence.get('sameOfferAndColourObserved')is not True
        or evidence.get('primarySourceSha256')!=req['referenceSha256'][0]
        or req['referenceSha256'][0]not in gallery.source_hash(product,key,groups)
        or not groups[key].get('ready')):raise ValueError('缺少原商品同货源同色的新正面原图依据')
    capture_id=evidence.get('sourceCaptureId')
    if not re.fullmatch('[a-f0-9]{64}',str(capture_id)):raise ValueError('来源采集文件标识无效')
    capture_path=app_paths.DATA/'source-evidence'/(capture_id+'.json')
    raw=capture_path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=capture_id:raise ValueError('原货源图片采集文件已变更')
    index=json.loads(raw.decode('utf-8-sig'));photos=evidence.get('photos',[])
    if not isinstance(index,list)or len(photos)!=2:raise ValueError('须提供两张有原采集索引的真实本色正面图')
    refs=[req['references'][0]];hashes=[req['referenceSha256'][0]]
    for photo in photos:
        rows=[r for r in index if r.get('index')==photo.get('supplierImageIndex')]
        if(len(rows)!=1 or photo.get('sourceUrl')!=offer or rows[0].get('url')!=photo.get('originUrl')
            or PureWindowsPath(rows[0].get('path','')).parent.name!=match[1]
            or engine.asset(photo.get('url'))[1]!=photo.get('sha256')):raise ValueError('新增原片与原采集索引、同款来源或实际文件SHA不符')
        origin=engine.get(photo.get('sourceTaskId',''));origin_req=origin.get('request',{})
        if (origin.get('productId')!=product['id'] or origin_req.get('referenceSha256')!=[photo['sha256']]
            or origin_req.get('references')!=[photo['url']]or origin_req.get('mainProductionPolicy')!='original-source-main-v1'):
            raise ValueError('新增依据不是该商品原生原片候选的实际输入')
        refs.append(photo['url']);hashes.append(photo['sha256'])
    if len(set(hashes))!=3 or any(h in req['referenceSha256'][1:] for h in hashes[1:]):
        raise ValueError('须是真正新增的不同原图，不能换名重试原参考')
    return copy.deepcopy(evidence),refs,hashes

def start(data,product,engine):
    import image_provider,colour_variant_source_context
    scope=data.get(FIELD)
    if(set(data)!={'productId',FIELD}or data['productId']!=product['id']or not isinstance(scope,dict)
        or set(scope)!={'sourceTaskId','evidenceId','confirmed','userInstruction'}
        or scope.get('confirmed')is not True or not isinstance(scope.get('userInstruction'),str)
        or not 10<=len(scope['userInstruction'])<=2000):raise ValueError('原来源返工须绑定原任务、新证据及明确的有界授权')
    with engine.LOCK:
        task=engine.get(scope['sourceTaskId'])
        if task.get('productId')!=product['id']:raise ValueError('来源返工与原商品不同')
        previous=task.get('unsubmittedMainSourceRevision')
        if previous:
            if previous['evidence']['id']!=scope['evidenceId']:raise ValueError('原来源分析已使用唯一新证据机会，不更换输入重刷')
            if(task.get('status')=='failed'and task.get('error')=='原始服装要求已改变，须创建新版本'
                and previous['phase']=='source_analysis_completed'and task.get('sourceRoleBindingRecovery')
                and not task.get('sourcePlanContractRecovery')
                and not any(task.get(k)for k in ('pending','results','attempts','automaticCorrections','providerJobId'))):
                import source_detail_contract
                assert_unsent(product['id'],task['id'],image_provider)
                evidence,refs,hashes=evidence_for(product,{**task,'request':previous['originalRequest']},scope['evidenceId'],engine)
                if evidence!=previous['evidence']or refs!=task['request']['references']or hashes!=task['request']['referenceSha256']:
                    raise ValueError('编译接续的真实原片已改变')
                source_detail_contract.assert_contract(task['sourceDetailContract'],hashes)
                engine.assert_assets(task);engine.require_codex()
                recipe,plan,compiled=aligned_plan(task)
                task['sourcePlanContractRecovery']={'originalError':task['error'],'originalSignature':task['signature'],
                    'originalPlanRecipe':copy.deepcopy(task['plan']['apparelSuite']),'originalRequestRecipe':copy.deepcopy(task['request']['apparelSuite']),
                    'newSourceAnalyses':0,'newSuitePlans':0,'newImageSubmissionsBeforeResume':0,'qualityThresholdsChanged':False,
                    'compiledPromptSha256':hashlib.sha256(compiled[0].encode()).hexdigest()}
                task['request']['apparelSuite']=recipe;task['plan']=plan
                task['signature']=hashlib.sha256(json.dumps(task['request'],sort_keys=True).encode()).hexdigest()
                task.pop('error');task['status']='queued';engine.save(task);engine.launch(task['id'])
            if (task.get('status')=='failed'and task.get('error')=="'url'"and previous['phase']=='source_analysis_completed'
                and task.get('plan')and task.get('plannerProposal')and task.get('sourceDetailContract')
                and not task.get('sourceRoleBindingRecovery')
                and not any(task.get(k)for k in ('pending','results','attempts','automaticCorrections','providerJobId'))):
                import source_detail_contract
                assert_unsent(product['id'],task['id'],image_provider)
                evidence,refs,hashes=evidence_for(product,{**task,'request':previous['originalRequest']},scope['evidenceId'],engine)
                if evidence!=previous['evidence']or refs!=task['request']['references']or hashes!=task['request']['referenceSha256']:
                    raise ValueError('已通过分析的原来源改变，不续本地字段修复')
                source_detail_contract.assert_contract(task['sourceDetailContract'],hashes)
                engine.assert_assets(task);engine.require_codex()
                req=task['request'];roles=bound_roles(req)
                task['sourceRoleBindingRecovery']={'originalError':task['error'],'originalRoles':copy.deepcopy(req['apparelSuite']['references']),
                    'originalSignature':task['signature'],'newSourceAnalyses':0,'newSuitePlans':0,'newImageSubmissionsBeforeResume':0,'qualityThresholdsChanged':False}
                req['apparelSuite']['references']=roles
                task['signature']=hashlib.sha256(json.dumps(req,sort_keys=True).encode()).hexdigest()
                task.pop('error');task['status']='queued';engine.save(task);engine.launch(task['id'])
            return task
        if task['id']in engine.ACTIVE or not eligible(task):raise ValueError('只续尚未策划或提交图片的原单色来源结构冲突')
        assert_unsent(product['id'],task['id'],image_provider)
        evidence,refs,hashes=evidence_for(product,task,scope['evidenceId'],engine)
        receipt=colour_variant_source_context.old_receipt(task)
        engine.assert_assets(task);engine.require_codex()
        old_request=copy.deepcopy(task['request']);req=task['request']
        task['unsubmittedMainSourceRevision']={'version':VERSION,'phase':'queued','originalError':task['error'],
            'originalReceipt':receipt,'originalRequest':old_request,'originalSignature':task['signature'],
            'originalSourceAnalyses':1,'maximumAdditionalSourceAnalyses':1,'imageSubmissionsBeforeRevision':0,
            'evidence':evidence,'evidenceSha256':digest(evidence),'userInstruction':scope['userInstruction'],
            'qualityThresholdsChanged':False,'imageGenerationCapReset':False,'taskIdUnchanged':True}
        req['references']=refs;req['referenceSha256']=hashes
        req['referenceGeneratedMain']['sourceReferenceSha256']=copy.deepcopy(hashes)
        req.pop('verifiedColourVariantSourceContext',None)
        req.setdefault('assetSha256',{}).update(dict(zip(refs[1:],hashes[1:])))
        req['apparelSuite']['references']=[{'sourceIndex':i,'role':'primary'if i==0 else'detail','sameProduct':True,'url':refs[i],'sha256':hashes[i]}for i in range(3)]
        req['apparelSuite']['productFacts']={'verified':[{'statement':'All references originate in the same supplier offer. Primary0 remains the actual target-colour appearance anchor. New actual same-colour supplier front1 and angled-front2 views replace the other-colour construction references; this does not pre-approve consistency.','source':evidence['id']}],
            'visible':[{'statement':'The wearing view includes a hand at the pocket opening. The new product-only front and angled-front views show the complete hood, sleeve ends, zip/drawcords, welt openings and hem. Check their real visible geometry independently; any genuine mismatch remains blocking.','sourceIndex':i}for i in range(3)]}
        req['brief']='Create ONE independent, person-free front flat-lay white main of this exact target-colour coat. Primary0 anchors actual exterior colour; references1/2 are newly located actual SAME-COLOUR supplier product-only front/angled-front views, establishing complete garment geometry and visible pocket openings. Verify that the hand/pose in primary0 does not hide a real mismatch; any actual source conflict must stop production. Arrange the full hood, sleeves and hem prominently with safe margins and natural proportions. Preserve the real matte faux-suede surface, gray pile hood lining, dark zipper/drawcords, plain sleeve ends and real welt pockets. No people, mannequin, props, copy, invented seams or panels, recolouring or stretching. Only the original two image-generation opportunities remain; preserve all prior failures and the unchanged task ID. Run every normal source, colour, structure, numeric composition and white-background gate.'
        req['apparelSuite']['brief']=req['brief']
        task['signature']=hashlib.sha256(json.dumps(req,sort_keys=True).encode()).hexdigest()
        task.pop('error');task['status']='queued';engine.save(task);engine.launch(task['id']);return task

def before_analysis(task,engine):
    scope=task.get('unsubmittedMainSourceRevision')
    if scope:
        if scope['phase']!='queued' or digest(scope['evidence'])!=scope['evidenceSha256']:
            raise ValueError('唯一新来源分析已开始或依据改变，只对账不重做')
        scope['phase']='analysis_intent';engine.save(task)

def after_analysis(task,engine):
    scope=task.get('unsubmittedMainSourceRevision')
    if scope:
        if scope['phase']!='analysis_intent':raise ValueError('新来源分析阶段不符')
        scope['phase']='source_analysis_completed';engine.save(task)
