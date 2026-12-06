"""Preserve selected actual model pixels after returned generative identity failures.

One background plate, a recorded AI layout, original automatic matting, and
unchanged complete delivery QA. No person/product pixels are generated.
"""
import copy
import hashlib
import time
import numpy as np
from PIL import Image,ImageOps
from image_engine_suite_revision import digest,passed

VERSION='verified-selected-person-source-scene-v1'


def compose(task,engine):
    import image_source_layers as layers
    scope=task['sourcePersonScene'];canvas,_=engine.asset(scope['plate']['image']);proof=[]
    wire=(scope.get('graphicReflow')or{}).get('wireRecovery')or{}
    if wire.get('transparentOverscan'):
        source,sha=engine.asset(scope['selectedPerson']['url'])
        _,alpha,_,_=layers.prepare(source,sha,task['request']['fidelityPolicy']['garmentKind'])
        if overscan_proof(scope['plan']['sourceLayers'][0]['box'],source.size,alpha)!=wire['transparentOverscan']:
            raise ValueError('原片透明边界越界证明改变，不能裁切人物')
    for layer in scope['plan']['sourceLayers']:
        index=layer['sourceIndex'];url=(scope['selectedPerson']['url']if index==1 else task['request']['references'][index])
        source,sha=engine.asset(url)
        if index==1:
            fg,alpha,mask,receipt=layers.prepare(source,sha,task['request']['fidelityPolicy']['garmentKind'])
        else:
            # A photographic macro needs no whole-garment segmentation.
            fg=np.asarray(source.convert('RGB')).astype('float32')/255;alpha=np.ones((source.height,source.width),dtype='float32')
            mask=Image.new('L',source.size,255);receipt={'sourceSha256':sha,'method':'unmodified_actual_detail_photograph'}
        canvas,_,placements=layers.compose(source,canvas,[layer],fg,alpha,mask)
        proof.append({'sourceIndex':index,'sourceSha256':sha,'preparation':receipt,'placements':placements})
    graphic=scope.get('graphicReflow')or{}
    if graphic.get('icons'):
        original,sha=engine.asset(scope['cleanup']['originalPlate']['image'])
        for icon in graphic['icons']:
            x,y,w,h=icon['crop'];a,b,c,d=icon['box']
            crop=(round(x*original.width),round(y*original.height),round((x+w)*original.width),round((y+h)*original.height))
            box=(round(a*1600),round(b*1600),round((a+c)*1600),round((b+d)*1600))
            piece=ImageOps.fit(original.crop(crop).convert('RGB'),(box[2]-box[0],box[3]-box[1]),method=Image.Resampling.LANCZOS)
            canvas.paste(piece,box[:2]);proof.append({'kind':'illustrative_template_icon','sourceSha256':sha,'crop':list(crop),'box':list(box)})
    return canvas,proof


def validate_plan(value,*,allow_overscan=False):
    import image_source_layers as layers
    checked=copy.deepcopy(value)
    if allow_overscan:checked['sourceLayers'][0]['box']=[0,0,1,1]
    rows=layers.validate_layers(checked)
    if (len(rows)!=2 or rows[0].get('kind')!='wearer'or rows[0].get('sourceIndex')!=1
            or rows[0].get('crop')!=[0,0,1,1] or rows[1].get('kind')!='detail'
            or rows[1].get('sourceIndex')!=2 or rows[1].get('shape')!='ellipse'):
        raise ValueError('必须保留选定人物完整原片和一张真实面料圆形特写')
    if not isinstance(value.get('reason'),str)or not value['reason'].strip():raise ValueError('缺原模板与真实姿势的选用理由')


def contained_box(box,size):
    """Canonicalize an oversize contain container to its exact, unchanged pixels."""
    if (not isinstance(box,list)or len(box)!=4 or any(type(v)not in(int,float)or not 0<=v<=1 for v in box)
            or box[2]<=0 or box[3]<=0):raise ValueError('无效原片容纳框')
    x,y,w,h=box;left,top,right,bottom=[round(v*1600)for v in(x,y,x+w,y+h)]
    scale=min((right-left)/size[0],(bottom-top)/size[1]);width,height=[max(1,round(v*scale))for v in size]
    px=left+(right-left-width)//2;py=top+(bottom-top-height)//2
    if not(0<=px<px+width<=1600 and 0<=py<py+height<=1600):
        raise ValueError('原框会实际裁切人物，不能格式接续')
    return [px/1600,py/1600,width/1600,height/1600]


def overscan_proof(box,size,alpha):
    """Allow off-canvas bytes only when their actual paste alpha is exactly zero."""
    from image_source_layers import source_cut_edges
    if (not isinstance(box,list)or len(box)!=4 or any(type(v)not in(int,float)or not 0<=v<=1 for v in box)
            or box[2]<=0 or box[3]<=0):raise ValueError('无效原片容纳框')
    x,y,w,h=box;left,top,right,bottom=[round(v*1600)for v in(x,y,x+w,y+h)]
    cuts=source_cut_edges(alpha);scale=min((right-left)/size[0],(bottom-top)/size[1])
    if cuts['top']and cuts['bottom']:scale=max(scale,1600/size[1])
    width,height=[max(1,round(v*scale))for v in size]
    if width>1600 or height>1600:raise ValueError('原片整体尺寸超画布，不能越界接续')
    px=left+(right-left-width)//2;py=top+(bottom-top-height)//2
    if cuts['top']:py=0
    if cuts['bottom']:py=1600-height
    if cuts['left']!=cuts['right']:px=0 if cuts['left'] else 1600-width
    scaled=Image.fromarray(np.rint(alpha*255).clip(0,255).astype('uint8')).resize((width,height),Image.Resampling.LANCZOS)
    array=np.asarray(scaled);outside=np.ones(array.shape,dtype=bool)
    outside[max(0,-py):min(height,1600-py),max(0,-px):min(width,1600-px)]=False
    count=int(np.count_nonzero(array[outside]))
    if count:raise ValueError('越界部分含实际人物像素，不能裁切或接续')
    return {'method':'exact_native_alpha_zero_outside_canvas','boxPixels':[px,py,width,height],
            'sourceSize':list(size),'alphaSha256':hashlib.sha256(array.tobytes()).hexdigest(),
            'outsideNontransparentPixels':count,'actualPersonPixelsClipped':0}


def start(data,product,engine):
    grant=data.get('useSelectedPersonSourceScene')
    if (set(data)!={'productId','useSelectedPersonSourceScene'}or data['productId']!=product['id']
            or not isinstance(grant,dict)or set(grant)!={'taskId','userInstruction'}
            or not isinstance(grant.get('userInstruction'),str)or not 8<=len(grant['userInstruction'])<=2000):
        raise ValueError('原片人物场景须沿原任务并绑定用户返工指令')
    with engine.LOCK:
        task=engine.get(grant['taskId']);prior=task.get('lifestyleModelRework',{})
        if task['productId']!=product['id']:raise ValueError('原场景不属于当前商品')
        if task.get('sourcePersonScene'):
            if task['sourcePersonScene']['grant']!=grant:raise ValueError('已存在一次原片人物场景，不重复')
            return task
        rows=task.get('results',[]);refs=task['request']['references']
        if (task['id']in engine.ACTIVE or task['status']!='needs_revision'
                or prior.get('phase')!='completed'or len(rows)!=1 or rows[0].get('automaticAttempt')!=3
                or rows[0]['review'].get('modelConsistencyPreserved')is not False
                or not any('tattoo'in str(x).lower()for x in rows[0]['review'].get('issues',[]))
                or len(refs)!=3):
            raise ValueError('仅处理明确返回的第三次人物标记失败')
        import source_detail_contract,image_engine_gallery,image_provider
        engine.assert_assets(task);engine.require_codex()
        selected=task['request']['apparelSuite']['consistency']['modelReference']
        if engine.asset(selected['url'])[1]!=selected['sha256']:raise ValueError('选定人物原片SHA变化')
        source_detail_contract.assert_contract(task['sourceDetailContract'],task['request']['referenceSha256'])
        image_engine_gallery.provider_checked(rows[0],{j['id']:j for j in image_provider.jobs()['jobs']})
        pending=task.get('pending')
        if pending:
            from contextlib import closing
            with closing(image_provider.storage())as db:
                journal=db.execute('select state from submission_attempts where product_id=? and slot=?',
                    (product['id'],pending.get('slot'))).fetchall()
            expected='image-engine-'+task['id']+'-0-explicit-lifestyle-model-rework-once-v1'
            if (pending.get('slot')!=expected or not journal or any(state!='recorded'for(state,)in journal)
                    or task.get('providerJobId')!=rows[0].get('providerJobId')
                    or pending.get('prompt')!=rows[0].get('prompt')or pending.get('references')!=rows[0].get('references')):
                raise ValueError('原待提交意图未与实际完成提供方逐字对账')
        task['sourcePersonScene']={'version':VERSION,'grant':copy.deepcopy(grant),'phase':'queued',
            'originalResult':copy.deepcopy(rows[0]),'priorResultDigest':digest(rows[0]),
            'originalRequest':copy.deepcopy(task['request']),
            'selectedPerson':copy.deepcopy(selected),
            'reconciledPriorPending':copy.deepcopy(pending),
            'maximumBackgroundGenerations':1,'productImageGenerations':0,'personPixelsGenerated':False,
            'qualityThresholdsChanged':False,'authorisedAt':time.time()}
        task.pop('pending',None);task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task,engine):
    if task.get('sourcePersonScene',{}).get('phase')=='graphic_reflow_queued':
        return execute_reflow(task,engine)
    if task.get('sourcePersonScene',{}).get('phase')=='composition_resume_queued':
        scope=task['sourcePersonScene'];scope['phase']='composition_resuming';engine.save(task)
        old=copy.deepcopy(scope['originalResult']);shot=copy.deepcopy(old['shot'])
        shot.update(sourceIndex=1,sourceLayers=copy.deepcopy(scope['plan']['sourceLayers']),
            scene='Seaside cafe; exact selected source man in his real raised-arm pose, no person or garment redraw.')
        return finish(task,engine,old,shot,scope['plate'],scope['cleanup']['originalPlate']['prompt'])
    if task.get('sourcePersonScene',{}).get('cleanup',{}).get('phase')=='queued':
        return execute_cleanup(task,engine)
    import image_source_layers as layers
    scope=task['sourcePersonScene'];old=copy.deepcopy(task['results'][0]);shot=copy.deepcopy(old['shot'])
    if scope['phase']!='queued'or digest(old)!=scope['priorResultDigest']:raise ValueError('原片人物场景已开始或旧结果改变，只能对账')
    scope['phase']='layout_intent';engine.save(task);req=task['request'];refs=req['references'];template=shot['officialTemplate']
    old_pose='One relaxed frontal standing or slight leaning pose with hands down or resting on railing below the hem, NOT hand behind head.'
    if req['brief'].count(old_pose)!=1:raise ValueError('原场景姿势边界不明确，不能改写其他指令')
    req['brief']=req['brief'].replace(old_pose,'Preserve the selected real source1 man in his actual raised-arm hand-behind-head pose, with his actual face, hair, build and visible tattoos. This documented source-person design revision changes only the old generated pose.')
    req['apparelSuite']['brief']=req['brief'];task['signature']=digest(req);engine.save(task)
    person=scope['selectedPerson']['url'];source=engine.asset(person)[0];macro=engine.asset(refs[2])[0]
    plan=engine.json_model(
        'Plan one C46 square artwork using REAL SOURCE PERSON pixels, not a redraw. Return '
        '{sourceLayers:[{kind:"wearer",sourceIndex:1,crop:[0,0,1,1],box:[x,y,w,h],shape:"rectangle"},'
        '{kind:"detail",sourceIndex:2,crop:[x,y,w,h],box:[x,y,w,h],shape:"ellipse"}],reason:str}. '
        'All coordinates normalized0..1 on a1600x1600 square. Reference1 is the ACTUAL selected man, including '
        'face, exact tattoos, raised image-right arm/hand behind head, actual fine-rib tank and complete hem. '
        'KEEP his actual pose and all actual pixels. The automatic compositor contains the entire source wearer '
        'uniformly and keeps the real lower photo cut at the canvas bottom. Allocate a LARGE right-hand hero, '
        'with its full head, raised arm, neckline, full tank and hem inside the frame. No person replacement or '
        'missing-part generation. Reference2 is the real flat cloth macro: choose one caption-free fabric circle '
        'at upper left. Reference3 is the ACTUAL original C46 template. Preserve its right hero, left detail '
        'circle and three compact feature rows, large top headline, continuous seaside cafe architecture. '
        'The actual garment must remain prominent, not a small full-body figure. Preserve safe clear spaces '
        'for the exact original four short labels; do not cover face or garment with type. The source-pose '
        'change is an explicit design revision after actual model tattoo failure, different from existing '
        'arms-down park and studio scenes. Read the complete actual original template prompt.',
        {'originalShot':shot,'sourceSize':source.size,'macroSize':macro.size,'completeOriginalTemplatePrompt':template['prompt'],
         'actualFailures':old['review']['issues']},[person,refs[2],template['url']],'selected_person_source_scene_layout')
    validate_plan(plan);scope['plan']=copy.deepcopy(plan);scope['phase']='background_intent';engine.save(task)
    shot.update(sourceIndex=1,sourceLayers=copy.deepcopy(plan['sourceLayers']),
        scene='Seaside cafe; exact selected source man in his real raised-arm pose, no person or garment redraw.')
    prompt=layers.plate_prompt(task['plan'],shot,template,
        req['brief']+'\nCURRENT SOURCE-PERSON METHOD: the actual selected person from original source1, with his exact visible tattoos and native raised-arm pose, is composited later. Generate only the empty C46 seaside-cafe setting and exact factual typography. No people/products/placeholders.',False)
    plate=engine.paid_image(task,prompt,[person,template['url']],scope=VERSION+'-background',result_index=0)
    scope['plate']=copy.deepcopy(plate);scope['phase']='background_check_intent';engine.save(task)
    check=layers.check_plate(engine,plate['image']);scope['emptyPlateCheck']=copy.deepcopy(check);engine.save(task)
    if check.get('clear')is not True:raise ValueError('原片人物场景背景残留商品或人物，不能合成')
    finish(task,engine,old,shot,plate,prompt)


def finish(task,engine,old,shot,plate,prompt):
    scope=task['sourcePersonScene'];req=task['request'];person=scope['selectedPerson']['url'];template=shot['officialTemplate']
    plan=scope['plan']
    template_origin=(scope.get('cleanup')or{}).get('originalPlate',plate)
    canvas,proof=compose(task,engine);saved=engine.cache(canvas);scope['pixelProof']=proof
    row={'index':0,'image':saved['url'],'sha256':saved['sha256'],'raw':saved['url'],'rawModelOutput':plate['raw'],
        'source':person,'sourceSha256':scope['selectedPerson']['sha256'],'aspectValid':True,'shot':shot,
        'productionMethod':VERSION,'originTaskId':task['id'],'originResultIndex':0,'sourceLayoutReview':True,
        'sourceScenePlanDigest':digest(plan),'humanReviewed':False,'automaticAttempt':4,'totalAttempt':4,
        'templateExecution':{'policy':'official-artwork-v1','mode':'source-pixel-layout','templateId':template['id'],
            'imageSha256':template['sha256'],'promptSha256':template['promptSha256'],
            'artworkReferenceSubmitted':template['url']in template_origin['references'],
            'completeOriginalPromptSubmitted':template['prompt']in template_origin['prompt'],
            'backgroundTemplateOriginProviderJobId':template_origin['providerJobId']}}
    old['candidateRole']='superseded_generated_model_after_tattoo_failure';task.setdefault('attempts',[]).append(old)
    task['results'][0]=row;task['plan']['shots'][0]=copy.deepcopy(shot);scope['phase']='full_review_intent';engine.save(task)
    engine.review(task,row,person);engine.save(task)
    task['lifestyleSetReview']=__import__('consistent_lifestyle').review_set(task,engine.json_model)
    scope.update(phase='completed',completed=time.time())
    scope['recordedBackgroundPending']=copy.deepcopy(task.get('pending'));task.pop('pending',None)
    task.update(status='completed'if passed(row)and task['lifestyleSetReview'].get('blocking')is False else'needs_revision',completed=time.time());engine.save(task)


def resume_composition(data,product,engine):
    if set(data)!={'productId','resumeSelectedPersonComposition'}or data['productId']!=product['id']:
        raise ValueError('原片合成接续参数无效')
    with engine.LOCK:
        task=engine.get(data['resumeSelectedPersonComposition']);scope=task.get('sourcePersonScene',{})
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if scope.get('compositionRecovery'):return task
        if (task['id']in engine.ACTIVE or task['status']!='failed'or task.get('error')!="name 'plan' is not defined"
                or scope.get('cleanup',{}).get('phase')!='completed'or scope.get('emptyPlateCheck',{}).get('clear')is not True
                or digest(task['results'][0])!=scope['priorResultDigest']):
            raise ValueError('仅接续背景及原片已完成的明确本地变量错误')
        import image_engine_gallery,image_provider
        engine.assert_assets(task);engine.require_codex()
        image_engine_gallery.provider_checked(scope['plate'],{j['id']:j for j in image_provider.jobs()['jobs']})
        scope['compositionRecovery']={'originalError':task['error'],'newImageCalls':0,'maximumLocalResumes':1}
        scope['phase']='composition_resume_queued';task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def reflow(data,product,engine):
    if set(data)!={'productId','reflowSelectedPersonScene'}or data['productId']!=product['id']:
        raise ValueError('原片场景排版返工参数无效')
    with engine.LOCK:
        task=engine.get(data['reflowSelectedPersonScene']);scope=task.get('sourcePersonScene',{});row=task['results'][0]
        if task['productId']!=product['id']:raise ValueError('原场景不属于当前商品')
        if scope.get('graphicReflow'):return task
        if (task['id']in engine.ACTIVE or task['status']!='needs_revision'or task.get('pending')
                or scope.get('phase')!='completed'or row.get('productionMethod')!=VERSION
                or any(row['review'].get(k)is not True for k in ['identityPreserved','modelConsistencyPreserved','sourceStructureMatched','patternPlacementMatched','sourceColourMatched'])
                or row['review'].get('templateFollowed')is not False
                or not any(x.get('code')=='GARMENT_TOO_SMALL'for x in row.get('compositionReview',{}).get('issues',[]))):
            raise ValueError('仅调整人物和商品已保真的排版遮挡、模板图标及实际占比失败')
        engine.assert_assets(task);engine.require_codex()
        scope['graphicReflow']={'phase':'queued','originalResult':copy.deepcopy(row),'originalPlan':copy.deepcopy(scope['plan']),
            'originalPixelProof':copy.deepcopy(scope['pixelProof']),'maximumReflows':1,'newImageGenerations':0,
            'qualityThresholdsChanged':False,'priorResultDigest':digest(row)}
        scope['phase']='graphic_reflow_queued';task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def execute_reflow(task,engine):
    import image_source_layers as layers
    scope=task['sourcePersonScene'];reflow=scope['graphicReflow'];old=copy.deepcopy(task['results'][0])
    if reflow['phase']not in('queued','wire_recovery_queued')or digest(old)!=reflow['priorResultDigest']:raise ValueError('本次版面调整已开始，只能对账')
    reflow['phase']='layout_intent';engine.save(task);template=old['shot']['officialTemplate']
    original_plate=scope['cleanup']['originalPlate'];plate=scope['plate'];person=scope['selectedPerson']['url']
    plan=(copy.deepcopy(reflow['wireRecovery']['canonicalPlan'])if reflow.get('wireRecovery')else engine.json_model(
        'Repair ONLY layer placement for this C46 source-person poster. Return {sourceLayers:[same two source '
        'layers with unchanged kinds, sourceIndex, crops and shapes but corrected box:[x,y,w,h]],'
        'icons:[{crop:[x,y,w,h],box:[x,y,w,h],label:str}],reason:str}. All coordinates normalized0..1, square1600. '
        'Reference1 current failed composite; reference2 accepted CLEAN background whose text positions are FIXED; '
        'reference3 ORIGINAL background before removal, containing three small circular outlined feature pictograms; '
        'reference4 actual complete selected person; reference5 actual original C46 artwork. Keep the full real '
        'person in his raised-arm source pose; source crop must remain [0,0,1,1]. ENLARGE the actual wearer enough '
        'to correct measured garment coverage10.42% below established12% minimum, without clipping full head, '
        'raised arm, neckline or hem. His head can move closer beneath the headline; retain real bottom photo cut '
        'at the canvas bottom. Keep the person sufficiently RIGHT that no skin or product covers any left labels. '
        'Move the real cloth circle UP/LEFT clear of SLEEVELESS CUT. The three left labels on the clean background '
        'must remain entirely legible. Restore exactly THREE compact circular line-art icons from reference3, '
        'one immediately to the left of each existing corresponding text label. These are schematic factual '
        'pictograms, not product photos. Crop ONLY those icons and their narrow surrounding background, excluding '
        'all typography, fabric swatches, people and product photography. Do not use the old generated fabric '
        'photo. labels exactly SLEEVELESS CUT, WIDE SHOULDERS, ROUND NECK; one icon per corresponding label. '
        'Do not change background, fixed text, selected person or actual garment pixels. Preserve C46 hierarchy.',
        {'oldPlan':scope['plan'],'actualFailures':old['review']['issues'],'backgroundSize':[1600,1600],
         'selectedSourceSize':engine.asset(person)[0].size,'completeOriginalTemplatePrompt':template['prompt']},
        [old['image'],plate['image'],original_plate['image'],person,template['url']],'selected_person_scene_layer_reflow'))
    validate_plan(plan,allow_overscan=bool(reflow.get('wireRecovery',{}).get('transparentOverscan')))
    for new,prior in zip(plan['sourceLayers'],scope['plan']['sourceLayers']):
        if {k:v for k,v in new.items()if k!='box'}!={k:v for k,v in prior.items()if k!='box'}:
            raise ValueError('版面调整不得改变任何真实原片裁切或图层类型')
    icons=plan.get('icons')
    if (not isinstance(icons,list)or len(icons)!=3 or {x.get('label')for x in icons}!=
            {'SLEEVELESS CUT','WIDE SHOULDERS','ROUND NECK'}):raise ValueError('缺完整三项原模板图标对应')
    original,_=engine.asset(original_plate['image']);cropped=[]
    for icon in icons:
        layers.normalized_box(icon.get('crop'),'图标来源');layers.normalized_box(icon.get('box'),'图标位置')
        x,y,w,h=icon['crop'];piece=original.crop((round(x*original.width),round(y*original.height),round((x+w)*original.width),round((y+h)*original.height)))
        cropped.append(engine.cache(piece)['url'])
    check=engine.json_model('Inspect these three actual graphic crops. Return {illustrativeIconsOnly:bool,issues:[str]}. '
        'True only for schematic circular line-art pictograms representing a sleeveless top, shoulder width and '
        'round neck respectively. Reject ANY photographed garment/product/fabric swatch, person, extra wording, '
        'logo, unsupported claim or crop containing portions of another feature row. These small layout icons '
        'are not merchandise photographs; do not demand removal merely because an illustrative icon depicts a top.',
        {'labels':[x['label']for x in icons]},cropped,'selected_person_scene_icon_source_check')
    reflow.update(proposal=copy.deepcopy(plan),iconSourceCheck=copy.deepcopy(check));engine.save(task)
    if check.get('illustrativeIconsOnly')is not True or check.get('issues'):raise ValueError('原模板图标裁切含非图标内容')
    reflow['icons']=copy.deepcopy(icons);scope['plan']=copy.deepcopy(plan);shot=copy.deepcopy(old['shot'])
    shot['sourceLayers']=copy.deepcopy(plan['sourceLayers']);reflow['phase']='composing';engine.save(task)
    finish(task,engine,old,shot,plate,original_plate['prompt']);reflow['phase']='completed';engine.save(task)


def reconcile_layout(data,product,engine):
    grant=data.get('reconcileSelectedPersonLayout')
    if (set(data)!={'productId','reconcileSelectedPersonLayout'}or data['productId']!=product['id']
            or not isinstance(grant,dict)or set(grant)!={'taskId','receiptId','sha256'}):raise ValueError('原版面响应接续参数无效')
    with engine.LOCK:
        task=engine.get(grant['taskId']);scope=task.get('sourcePersonScene',{});reflow=scope.get('graphicReflow',{})
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if reflow.get('wireRecovery'):return task
        if (task['id']in engine.ACTIVE or task['status']!='failed'or task.get('error')!='原片图层的画面位置需要有效归一化坐标'
                or reflow.get('phase')!='layout_intent'or digest(task['results'][0])!=reflow['priorResultDigest']):
            raise ValueError('仅核对已返回但尚未合成的容纳框格式错误')
        import re,json,listing_jobs,provider
        if not re.fullmatch('[a-f0-9]{32}',str(grant['receiptId'])):raise ValueError('原响应编号无效')
        raw=(listing_jobs.DB.parent/'listing-responses'/(grant['receiptId']+'.json')).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=grant['sha256']:raise ValueError('原规划回执SHA变化')
        record=json.loads(raw)
        if record.get('purpose')!='selected_person_scene_layer_reflow':raise ValueError('原回执阶段不符')
        from datetime import datetime
        at=datetime.fromisoformat(record['createdAt'].replace('Z','+00:00')).timestamp()
        if not task['created']<=at<=task['updated']+5:raise ValueError('原回执时间不符')
        original=provider.response_json(record['response']);canonical=copy.deepcopy(original)
        box=canonical['sourceLayers'][0]['box']
        if box[0]+box[2]<=1 and box[1]+box[3]<=1:raise ValueError('并非容纳框越界')
        source,sha=engine.asset(scope['selectedPerson']['url']);transparent=None
        try:canonical['sourceLayers'][0]['box']=contained_box(box,source.size)
        except ValueError:
            import image_source_layers
            _,alpha,_,_=image_source_layers.prepare(source,sha,task['request']['fidelityPolicy']['garmentKind'])
            transparent=overscan_proof(box,source.size,alpha)
        validate_plan(canonical,allow_overscan=bool(transparent));engine.assert_assets(task);engine.require_codex()
        reflow['wireRecovery']={'grant':copy.deepcopy(grant),'originalPlan':original,'canonicalPlan':canonical,
            'newModelCalls':0,'method':'exact_uniform_contain_pixel_box','transparentOverscan':transparent,'qualityThresholdsChanged':False}
        reflow['phase']='wire_recovery_queued';scope['phase']='graphic_reflow_queued';task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def clean(data,product,engine):
    if set(data)!={'productId','cleanSelectedPersonSceneBackground'}or data['productId']!=product['id']:
        raise ValueError('背景清理须绑定原商品和任务')
    with engine.LOCK:
        task=engine.get(data['cleanSelectedPersonSceneBackground']);scope=task.get('sourcePersonScene',{})
        if task['productId']!=product['id']:raise ValueError('原任务不属于当前商品')
        if scope.get('cleanup'):return task
        if (task['id']in engine.ACTIVE or task['status']!='failed'
                or task.get('error')!='原片人物场景背景残留商品或人物，不能合成'
                or scope.get('phase')!='background_check_intent'or scope.get('emptyPlateCheck',{}).get('clear')is not False):
            raise ValueError('不是已返回的空背景残留，不能重新生成背景')
        import image_engine_gallery,image_provider
        engine.assert_assets(task);engine.require_codex()
        image_engine_gallery.provider_checked(scope['plate'],{j['id']:j for j in image_provider.jobs()['jobs']})
        pending=task.get('pending')or{};plate=scope['plate']
        from contextlib import closing
        with closing(image_provider.storage())as db:
            states=db.execute('select state from submission_attempts where product_id=? and slot=?',
                (product['id'],pending.get('slot'))).fetchall()
        if (not states or any(state!='recorded'for(state,)in states)
                or pending.get('prompt')!=plate['prompt']or pending.get('references')!=plate['references']
                or task.get('providerJobId')!=plate['providerJobId']):
            raise ValueError('原背景提交尚未与实际完成回执对账')
        scope['cleanup']={'phase':'queued','originalPlate':copy.deepcopy(plate),
            'originalCheck':copy.deepcopy(scope['emptyPlateCheck']),'recordedPriorPending':copy.deepcopy(pending),
            'maximumCleanupCalls':1,'method':'original-removal-template-99'}
        task.pop('pending',None);task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def execute_cleanup(task,engine):
    import official_image_templates as library,image_source_layers as layers
    scope=task['sourcePersonScene'];cleanup=scope['cleanup'];cleanup['phase']='cleanup_intent';engine.save(task)
    prompt,expert=library.expert_prompt('99',
        'Remove every photographed fabric swatch from the left circle and ALL garment-outline feature icons. '
        'Remove ALL people, bodies, products, garments, silhouettes and texture samples. Keep the existing '
        'empty seaside cafe architecture, exact four English text labels, text positions, lighting and perspective. '
        'Leave the photographic circle area clean continuous setting, with no placeholder outline; actual source '
        'detail is composited later. Do not add any objects or draw a person/product. This is an empty plate.',[])
    plate=engine.paid_image(task,prompt,[cleanup['originalPlate']['raw']],scope=VERSION+'-removal-template99',result_index=0)
    cleanup.update(plate=copy.deepcopy(plate),officialRepair=copy.deepcopy(expert));scope['plate']=copy.deepcopy(plate);engine.save(task)
    check=layers.check_plate(engine,plate['image']);cleanup['emptyPlateCheck']=copy.deepcopy(check);scope['emptyPlateCheck']=copy.deepcopy(check);engine.save(task)
    if check.get('clear')is not True:raise ValueError('原模板一次清理后背景仍有商品，不能继续合成')
    cleanup['phase']='completed';old=copy.deepcopy(scope['originalResult']);shot=copy.deepcopy(old['shot'])
    shot.update(sourceIndex=1,sourceLayers=copy.deepcopy(scope['plan']['sourceLayers']),
        scene='Seaside cafe; exact selected source man in his real raised-arm pose, no person or garment redraw.')
    # Actual template artwork/full original prompt were submitted to the
    # original background; the cleanup derives from that exact native result.
    template=shot['officialTemplate'];template_prompt=cleanup['originalPlate']['prompt']
    finish(task,engine,old,shot,plate,template_prompt)


def verify_result(row,engine):
    task=engine.get(row['originTaskId']);scope=task.get('sourcePersonScene',{})
    canonical=(task.get('results')or[{}])[0];adopted=copy.deepcopy(canonical)
    adopted.update(index=5,reusedFromTaskId=task['id'],reusedFromResultIndex=0)
    adopted['shot']['index']=5
    if (task.get('status')!='completed'or scope.get('phase')!='completed'or scope.get('version')!=VERSION
            or len(task.get('results',[]))!=1 or row not in (canonical,adopted)
            or not passed(row)or scope.get('emptyPlateCheck',{}).get('clear')is not True
            or row.get('sourceScenePlanDigest')!=digest(scope.get('plan'))
            or row.get('shot',{}).get('sourceLayers')!=scope['plan']['sourceLayers']):
        raise ValueError('选定人物原片场景的实际过检或来源规划已改变')
    import image_engine_gallery,image_provider
    jobs={j['id']:j for j in image_provider.jobs()['jobs']}
    image_engine_gallery.provider_checked(scope['plate'],jobs)
    if scope.get('cleanup'):
        cleanup=scope['cleanup']
        if cleanup.get('phase')!='completed'or cleanup['plate']!=scope['plate']:
            raise ValueError('原背景清理回执或原模板来源链已改变')
        image_engine_gallery.provider_checked(cleanup['originalPlate'],jobs)
    if scope.get('graphicReflow'):
        graphic=scope['graphicReflow']
        if (graphic.get('phase')!='completed'or graphic.get('iconSourceCheck',{}).get('illustrativeIconsOnly')is not True
                or graphic['iconSourceCheck'].get('issues')or graphic.get('icons')!=scope['plan'].get('icons')):
            raise ValueError('原模板图标或原片版面调整未完整过检')
    expected,proof=compose(task,engine);actual,_=engine.asset(row['image'])
    if expected.tobytes()!=actual.convert('RGB').tobytes()or proof!=scope['pixelProof']:
        raise ValueError('场景不是冻结真实人物、服装与背景的确定合成')
    return {'sourceTaskId':task['id'],'pixelsReconstructed':True,'personPixelsGenerated':False,'garmentPixelsGenerated':False}
