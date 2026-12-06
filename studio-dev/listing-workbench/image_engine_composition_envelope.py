"""One same-pixel recheck after a proven pale-clothing envelope measurement bug."""
import copy,hashlib,json,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,passed
VERSION='native-garment-envelope-recheck-v1'

def start(data,product):
    import image_engine as engine,image_composition as composition,image_provider,image_engine_gallery as gallery
    if set(data)!={'productId','continueCompositionEnvelope'}or data['productId']!=product['id']:raise ValueError('真实衣料包围框复核参数无效')
    parent_id=data['continueCompositionEnvelope'];rid=hashlib.sha256((VERSION+':'+parent_id).encode()).hexdigest()
    with engine.LOCK,closing(engine.db())as db:
        existing=db.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if existing:return json.loads(existing[0])
        parent=engine.get(parent_id);req=parent.get('request')or{};rows=parent.get('results')or[]
        kind=rows[0].get('shot',{}).get('apparelKind') if len(rows)==1 else None
        if (parent.get('status')!='needs_revision'or parent.get('productId')!=product['id']or parent.get('pending')
            or req.get('mode')!='suite'or req.get('count')!=1 or req.get('compositionEnvelopeRecheck')
            or req.get('preserveSourcePixels')or kind not in('white','ins')):
            raise ValueError('只可接续明确失败的原生白底或种草单图，不接未知或其他语义失败')
        row=rows[0];old=row.get('review')or{};semantic=old.get('semanticReview')or{};report=old.get('compositionReview')or{}
        if not passed({**row,'review':semantic})or any(semantic.get(k)is not True for k in('sourceStructureMatched','patternPlacementMatched','sourceColourMatched')):
            raise ValueError('同像素构图复核要求原独立产品检查已通过')
        issues={item.get('code')for item in report.get('issues',[])}
        if kind=='white':
            if report.get('policy')!='product-composition-v6-bound-unworn-measurement' or issues!={'SUBJECT_TOO_SMALL'}:
                raise ValueError('原失败并非旧白衣测量包围框错误')
            slot,method=0,'same_native_garment_component_extends_texture_envelope'
        else:
            if report.get('role')!='supporting' or issues!={'BOXED_SMALL_PHOTO'}:
                raise ValueError('原失败并非种草图满高照片的构图误判')
            gallery.template_checked(row)
            slot,method=3,'full_height_photo_with_prominent_garment'
        raw=image_provider.local_image(row['image']);current=composition.check(raw,slot=slot,product=product)
        if (current.get('pass')is not True or current.get('sha256')!=report.get('sha256')
            or current.get('frameEnvelopeRefinement',{}).get('method')!=method
            or current.get('garment',{}).get('coverage',0)<.25):raise ValueError('新工具未以同一真实衣料证据通过原门槛，不重复生图')
        groups=gallery.variant_colours.catalog(product)
        if not any(req['referenceSha256'][0]in gallery.source_hash(product,k,groups)for k in groups):raise ValueError('实际原片颜色已变化')
        gallery.provider_checked(row,{j['id']:j for j in image_provider.jobs()['jobs']});engine.require_codex()
        task=copy.deepcopy(parent);task.update(id=uuid.uuid4().hex,requestId=rid,version=VERSION,status='queued',created=time.time())
        task['request']['compositionEnvelopeRecheck']={'version':VERSION,'sourceTaskId':parent_id,'parentDigest':digest(parent),
            'originalReport':report,'measuredReport':current,'imageSha256':current['sha256'],'retriesReset':False,'thresholdsChanged':False}
        task['signature']=digest(task['request']);task.pop('completed',None);task.pop('leaseUntil',None);engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    scope=task['request']['compositionEnvelopeRecheck'];parent=engine.get(scope['sourceTaskId'])
    if digest(parent)!=scope['parentDigest']:raise ValueError('原失败与完整回执已变化')
    row=task['results'][0]
    if engine.asset(row['image'])[1]!=scope['imageSha256']:raise ValueError('原图片字节已变化')
    row['priorEnvelopeReview']=copy.deepcopy(row['review'])
    engine.review(task,row,task['request']['references'][row.get('shot',{}).get('sourceIndex',0)]);engine.save(task)
    task['compositionEnvelopeRecheckFrom']=parent['id'];task['recheckAudit']={'pixelsChanged':0,'newImageModelSubmissions':0,
        'originalFailurePreserved':True,'automaticCorrectionsReset':False,'thresholdsChanged':False,'humanReviewed':False}
    task.update(status='completed'if passed(row)else'needs_revision',completed=time.time());engine.save(task)
