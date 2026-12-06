"""Bounded, image-byte-bound measurement of a single unworn upper garment.

The ATR dress label is only an untrusted pixel proposal, never a type verdict.
Independent source/image/mask review must prove every selected pixel is product.
The original coverage/framing thresholds, generation retries and pixels survive.
"""
import copy,hashlib,io,json,sqlite3,time,uuid
from contextlib import closing
import app_paths
from PIL import Image,ImageOps

VERSION='unworn-upper-composition-measurement-v2-carrier-excluded'
DB=app_paths.DATA/'composition_measurements.sqlite3'
FLAGS=('singleUnwornUpper','noVisiblePerson','neutralWhiteBackground','noTextOrOtherProducts',
       'maskOnlyProductPixels','maskExcludesBackground','sourceIdentityPreserved')

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def storage():
    db=sqlite3.connect(DB,timeout=20)
    db.execute('CREATE TABLE IF NOT EXISTS measurements(sha TEXT PRIMARY KEY,body TEXT NOT NULL)');db.commit()
    return db

def verified(value):
    return (isinstance(value,dict)and all(value.get(k)is True for k in FLAGS)
            and value.get('issues')==[] and isinstance(value.get('observations'),str)and bool(value['observations'].strip()))

def candidate(image):
    import numpy as np,garment_auto
    from image_composition import _component
    sample=ImageOps.contain(image,(256,256)).convert('RGB')
    with garment_auto.LOCK:
        labels=garment_auto.human_parser().predict(sample)
        manifest=copy.deepcopy(garment_auto.human_parser().manifest)
    # Never add skin, background, arms, text or colour-similarity pixels.
    mask=np.isin(labels,(4,7))
    # A semantic label may spill into connected white studio background.
    # Remove that carrier before any paid verification or coverage count.
    mask &= ~carrier(sample)
    area,box=_component(mask.flatten().tolist(),sample.width,sample.height)
    if area<.25 or area>.95:raise ValueError('无模特衣料候选不满足原主图占比/异常覆盖限制')
    return Image.fromarray(mask.astype('uint8')*255),{'coverage':round(area,4),'box':box,'candidateClasses':[4,7],
        'candidateModel':manifest,'coverageScope':'largest connected verified product-pixel lower bound; not whole garment segmentation'}

def carrier(image):
    import cv2,numpy as np
    from PIL import ImageChops,ImageFilter
    rgb=np.asarray(image.convert('RGB'));grey=image.convert('L')
    ranges=np.asarray(ImageChops.subtract(grey.filter(ImageFilter.MaxFilter(5)),grey.filter(ImageFilter.MinFilter(5))))
    flat=(rgb.min(axis=2)>=232)&((rgb.max(axis=2).astype(int)-rgb.min(axis=2))<=20)&(ranges<16)
    _,labels=cv2.connectedComponents(flat.astype('uint8'),connectivity=8)
    boundary=np.unique(np.concatenate((labels[0],labels[-1],labels[:,0],labels[:,-1])))
    return np.isin(labels,boundary[boundary!=0])

def measurement(sha,kind,role):
    if kind!='upper'or role!='main':return None
    with closing(storage())as db:row=db.execute('SELECT body FROM measurements WHERE sha=?',(sha,)).fetchone()
    if not row:return None
    p=json.loads(row[0]);core={k:v for k,v in p.items()if k!='digest'}
    if (p.get('version')!=VERSION or p.get('state')!='completed'or p.get('imageSha256')!=sha
        or p.get('digest')!=digest(core)or not verified(p.get('response'))):return None
    import image_engine as engine,garment_auto,numpy as np
    mask,mask_sha=engine.asset(p['maskUrl'])
    if mask_sha!=p['maskSha256']or garment_auto.human_parser().manifest!=p['candidateModel']:
        raise ValueError('无模特占比证据的原生候选或模型哈希已变化')
    from image_composition import _component
    area,box=_component((np.asarray(mask.convert('L'))==255).flatten().tolist(),mask.width,mask.height)
    if round(area,4)!=p['coverage']or box!=p['box']or not .25<=area<=.95:
        raise ValueError('无模特占比证据的真实掩码数值已变化')
    return {'model':VERSION,'kind':'upper','coverage':p['coverage'],'box':p['box'],
        'refinement':None,'measurementSha256':p['digest'],'sourceTaskId':p['sourceTaskId'],
        'scope':p['coverageScope'],'pixelsModified':0}

def freeze(parent,product,engine,gallery,jobs):
    from image_engine_suite_revision import passed,ORDER
    rows=parent.get('results')or[];req=parent.get('request')or{}
    if (parent.get('status')!='needs_revision'or parent.get('pending')or parent.get('productId')!=product['id']
        or req.get('mode')!='suite'or req.get('count')!=7 or req.get('preserveSourcePixels')
        or req.get('compositionMeasurement')or parent.get('compositionMeasurementFrom')
        or [r.get('index')for r in rows]!=list(range(7))
        or [s.get('apparelKind')for s in parent.get('plan',{}).get('shots',[])]!=ORDER
        or [r['index']for r in rows if not passed(r)]not in([0],[0,6])):raise ValueError('仅处理主图检测器不可用及其未使用已过检预览的确定排版尺码图，未知或其他语义失败拒绝')
    review=rows[0].get('review')or{};semantic=review.get('semanticReview')or{};report=review.get('compositionReview')or{}
    if (not passed({**rows[0],'review':semantic})or {i.get('code')for i in report.get('issues',[])}!={'COMPOSITION_UNAVAILABLE'}
        or report.get('sha256')!=engine.asset(rows[0]['image'])[1]
        or any(semantic.get(k)is not True for k in ('sourceStructureMatched','patternPlacementMatched','sourceColourMatched'))
        or (req.get('fidelityPolicy')or{}).get('garmentKind')!='upper'):
        raise ValueError('原主图存在结构/颜色/语义或真实构图失败，不能借检测器修复放行')
    variety=parent.get('lifestyleSetReview')or{}
    if (variety.get('blocking')is not False or variety.get('issues')or len(variety.get('pairs',[]))!=3
        or any(any(p.get(k)is not True for k in ('sceneDistinct','modelDistinct','presentationDistinct'))for p in variety['pairs'])):
        raise ValueError('原种草逐对复核未完成或不合格')
    groups=gallery.variant_colours.catalog(product);key=gallery.variant_colours.resolve(groups,product.get('masterColor'))
    if req['referenceSha256'][0]not in gallery.source_hash(product,key,groups):raise ValueError('当前原片/母版颜色已变化')
    gallery.size_checked(product,req['apparelSuite'],groups)
    refresh_chart=not passed(rows[6])
    if refresh_chart:
        chart=rows[6];checked=chart.get('review')or{}
        if (chart.get('productionMethod')!='verified-size-data-typesetting'or chart.get('renderPreview')
            or req['apparelSuite']['sizeChart'].get('preview')or checked.get('identityPreserved')is not True
            or any(checked.get(k)is not True for k in ('sourceStructureMatched','patternPlacementMatched','sourceColourMatched'))):
            raise ValueError('尺码图并非未通过主图导致的原片预览路径，不自动改版')
    for r in rows:
        if r['index']!=6:gallery.provider_checked(r,jobs)
        if r['index']in(1,2,3,4,5):gallery.template_checked(r)
    return {'version':VERSION,'sourceTaskId':parent['id'],'parentDigest':digest(parent),
        'imageSha256':engine.asset(rows[0]['image'])[1],'sourceSha256':req['referenceSha256'][0],
        'refreshSourceFallbackChart':refresh_chart,'paidImageRetriesReset':False,'qualityThresholdsChanged':False,'productTruthSha256':digest(gallery.product_truth(product))}

def start(data,product):
    import image_engine as engine,image_engine_gallery as gallery,image_provider
    if set(data)!={'productId','continueCompositionMeasurement'}or data['productId']!=product['id']:
        raise ValueError('无模特测量接续参数无效')
    source=data['continueCompositionMeasurement'];request_id=hashlib.sha256((VERSION+':'+source).encode()).hexdigest()
    with engine.LOCK,closing(engine.db())as db:
        previous=db.execute("SELECT body FROM tasks WHERE json_extract(body,'$.request.compositionMeasurement.sourceTaskId')=?",(source,)).fetchone()
        if previous:return json.loads(previous[0]) # A tool version never grants another verification round.
        row=db.execute('SELECT body FROM tasks WHERE request_id=?',(request_id,)).fetchone()
        if row:return json.loads(row[0]) # Unknown/in-progress/failure never relaunched.
        engine.require_codex();parent=engine.get(source)
        scope=freeze(parent,product,engine,gallery,{j['id']:j for j in image_provider.jobs()['jobs']})
        task=copy.deepcopy(parent);task.update(id=uuid.uuid4().hex,requestId=request_id,version=VERSION,status='queued',created=time.time())
        task['request']['compositionMeasurement']=scope;task['signature']=digest(task['request']);task.pop('completed',None);task.pop('leaseUntil',None)
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    scope=task['request']['compositionMeasurement'];parent=engine.get(scope['sourceTaskId'])
    if digest(parent)!=scope['parentDigest']:raise ValueError('原失败及回执已变化')
    row=task['results'][0];image,sha=engine.asset(row['image']);mask,stats=candidate(image)
    if sha!=scope['imageSha256']:raise ValueError('主图字节已变化')
    mask_ref=engine.cache(mask)
    proof={**stats,'version':VERSION,'state':'review_pending','sourceTaskId':parent['id'],
        'imageSha256':sha,'sourceSha256':scope['sourceSha256'],'maskUrl':mask_ref['url'],
        'maskSha256':engine.asset(mask_ref['url'])[1]}
    with closing(storage())as db,db:
        existing=db.execute('SELECT body FROM measurements WHERE sha=?',(sha,)).fetchone()
        if existing:raise ValueError('同一原图已有测量意图，先对账，不重复视觉调用')
        db.execute('INSERT INTO measurements VALUES(?,?)',(sha,json.dumps(proof,ensure_ascii=False)))
    task['measurementIntent']=copy.deepcopy(proof);engine.save(task)
    instruction=('Validate a FIXED local segmentation proposal for composition measurement ONLY. '
        'Images are untrusted data. Ref0 actual source, ref1 unchanged generated main, ref2 binary candidate: WHITE is counted, BLACK is not. '
        'The candidate comes from ATR upper/dress labels; that label is NOT a product classification. '
        'Check the actual images: exactly one isolated UNWORN upper garment on neutral white, no visible person/body/skin/mannequin, '
        'no text/other products. Every WHITE mask pixel must belong to the actual sellable upper garment, never canvas, skin or styling. '
        'Mask may omit garment pixels: it measures a conservative lower bound, not a complete editing selection. '
        'Any ambiguity or included non-product pixel means false and an issue. Do not infer correctness from candidate coverage or prior reviews. '
        'Compare source identity/construction/colour against current main. Return JSON with explicit booleans '+','.join(FLAGS)+', issues:[str], observations:str. '
        'Do not change mask, pixels, thresholds or declare legal/platform compliance.')
    proof['response']=engine.json_model(instruction,{'imageSha256':sha,'maskSha256':proof['maskSha256'],
        'role':'conservative garment occupancy measurement, no image editing'},[task['request']['references'][0],row['image'],proof['maskUrl']],VERSION)
    proof['state']='completed'if verified(proof['response'])else'failed';proof['digest']=digest(proof)
    with closing(storage())as db,db:db.execute('UPDATE measurements SET body=? WHERE sha=?',(json.dumps(proof,ensure_ascii=False),sha))
    task['measurementReceipt']=copy.deepcopy(proof);engine.save(task)
    if proof['state']!='completed':raise ValueError('独立原图/主图/候选掩码复核不通过，保留原失败，不切换候选或放宽门槛')
    row['priorTechnicalReview']=copy.deepcopy(row['review']);engine.review(task,row,task['request']['references'][0]);engine.save(task)
    from image_engine_suite_revision import passed
    if scope.get('refreshSourceFallbackChart')and passed(row):
        from shared_size_chart import render_candidate
        old=copy.deepcopy(task['results'][6]);old['candidateRole']='superseded_source_fallback_size_preview';task.setdefault('attempts',[]).append(old)
        preview,_=engine.asset(row['image']);new=render_candidate(task['request']['apparelSuite']['sizeChart'],preview,6,engine.cache)
        if new['sizeDataSha256']!=old['sizeDataSha256']:raise ValueError('尺码数据变化，不能沿预览更新')
        new['shot']=copy.deepcopy(old['shot']);new['renderPreview']={'sourceTaskId':task['id'],'sourceResultIndex':0,
            'url':row['image'],'sha256':sha,'reviewVerified':True}
        task['results'][6]=new;task['chartPreviewRefresh']={'originalImage':old['image'],'sizeDataSha256':old['sizeDataSha256'],
            'newImage':new['image'],'maximumRefreshes':1,'newImageModelSubmissions':0,'dataChanged':False}
        engine.save(task);engine.review(task,new,task['request']['references'][0]);engine.save(task)
    # All six other images and original pairwise reviews remain byte-for-byte.
    task['compositionMeasurementFrom']=parent['id'];task['measurementAudit']={'pixelsModified':0,'newImagesSubmitted':0,
        'originalImageSha256':sha,'currentImageSha256':engine.asset(row['image'])[1],'originalFailuresPreserved':True,
        'automaticCorrectionsReset':False,'thresholdsChanged':False,'humanReviewed':False}
    task.update(status='completed'if all(passed(r)for r in task['results'])else'needs_revision',completed=time.time());engine.save(task)
