"""Reusable account-scoped candidate collections; no SKU/publication mutation."""
import json,hashlib,time,uuid
from contextlib import closing
from PIL import Image
import app_paths
import image_engine as engine
import image_fidelity as fidelity
from colour_transfer import transfer

VERSION='verified-palette-seven-v2-lineage'


def start_candidate(product,mode,brief,recipe):
    signature=hashlib.sha256(json.dumps(recipe,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    request_id=hashlib.sha256((product['id']+VERSION+signature).encode()).hexdigest()
    with closing(engine.db()) as c:
        row=c.execute('SELECT body FROM tasks WHERE request_id=?',(request_id,)).fetchone()
    if row:return json.loads(row[0])
    task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product.get('name',''),
          'requestId':request_id,'signature':signature,'version':VERSION,'status':'processing','created':time.time(),
          'request':{'mode':mode,'brief':brief,'references':recipe.get('references',[]),'count':7,'collectionRecipe':recipe},
          'results':[],'humanReviewed':False,'usage':'review_collection','skuBinding':None}
    return engine.save(task)


def store_master(product,records):
    if [r['slot'] for r in records]!=list(range(1,8)):raise ValueError('首色必须完整七图')
    recipe={'references':[r['image'] for r in records],'sha256':[r['sha256'] for r in records],'kind':'master'}
    task=start_candidate(product,'suite','Brown新版完整七图；逐张来源、色温与流苏复查',recipe)
    task['results']=[{**r,'index':i,'reviewPending':True} for i,r in enumerate(records)]
    task.update(status='needs_revision',error='成图已保存，正在逐张对比原图；尚未作为正式母版')
    return engine.save(task)


def recolour_set(product,records,palette):
    reference,reference_hash=engine.asset(palette['image']);reference_mask,_=engine.asset(palette['maskImage'])
    expected=palette.get('cachedSha256')
    if expected and expected!=reference_hash:raise ValueError('真实颜色参考图片已改变')
    target=tuple(palette['target']['rgb'])
    recipe={'references':[r['image'] for r in records],'sourceSha256':[r['sha256'] for r in records],
            'palette':{k:palette[k] for k in ('name','image','maskImage','sourceSha256','target')},'kind':'recolour-seven'}
    task=start_candidate(product,'colour',palette['name']+'完整七图，按真实变体主图衣料取色',recipe)
    if len(task.get('results',[]))==7:return task
    engine.ACTIVE.add(task['id'])
    try:
        for i,record in enumerate(records):
            if i<len(task['results']):continue
            source,source_hash=engine.asset(record['image'])
            if record['slot']==7:
                # Shared verified measurements must remain pixel-identical.
                asset=engine.cache(source)
                result={'index':i,'image':asset['url'],'raw':asset['url'],'sha256':asset['sha256'],
                        'source':record['image'],'sourceSha256':source_hash,'method':'shared_exact_size_table','outsideChangedPixels':0}
            else:
                if record.get('garmentMask'):
                    mask,mask_hash=engine.asset(record['garmentMask'])
                    if mask_hash!=record['garmentMaskSha256']:raise ValueError('继承原片选区的文件内容变化')
                    mask_receipt=record['maskProvenance']
                else:
                    mask,mask_receipt=fidelity.selection(source,'lower',allow_full_frame=record.get('method')=='original_pixel_crop')
                protection,hardware=fidelity.hardware_protection(source,mask)
                out,stats=transfer(source,mask,target,protected=protection,reference=reference,reference_mask=reference_mask)
                asset=engine.cache(out)
                result={'index':i,'image':asset['url'],'raw':asset['url'],'sha256':asset['sha256'],
                        'source':record['image'],'sourceSha256':source_hash,'method':'verified_reference_photo_local_transfer',
                        'stats':stats,'mask':engine.cache(mask),'protected':engine.cache(protection),
                        'maskReceipt':mask_receipt,'hardwareProtection':hardware,'paletteReference':palette['image'],
                        'paletteEvidenceSha256':palette['sourceSha256']}
            result['name']=record['name'];result['reviewPending']=True;result['humanReviewed']=False
            task['results'].append(result);engine.save(task)
        task.update(status='needs_revision',error='七图已保存，逐张真实原图对比尚未全部结束')
        return engine.save(task)
    except Exception as e:
        task.update(status='failed',error=str(e));engine.save(task);raise
    finally:engine.ACTIVE.discard(task['id'])
