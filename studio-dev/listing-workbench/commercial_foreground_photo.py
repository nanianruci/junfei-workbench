"""Same-task foreground photo recovery when only a measurement mask failed.

The rejected masks remain rejected. They are not used to edit or certify the
photo. Original RGB plus the fixed local foreground alpha is reviewed afresh.
"""
import copy,hashlib,json,re
from pathlib import Path
import numpy as np
from PIL import Image
import app_paths,foreground_matting as matting

VERSION='commercial-original-foreground-photo-v1'
REVIEW_RULE=(' The current main uses the original complete photograph and fixed local foreground alpha only. '
    'The old rejected clothing measurement masks are not used and have not been approved. '
    'Independently require the complete source-visible sold outfit, same visible wearer, source colour and construction. '
    'Return mainPureWhiteBackground:bool and mainNoTextOrWatermark:bool; non-white panels, supplier text/URLs, '
    'seriously missing clothing or wrong colour remain blocking. Styling shoes/bag are not supplied merchandise.')


def require_review(result):
    review=result.get('review')or{}
    for key in ('mainPureWhiteBackground','mainNoTextOrWatermark'):
        if type(review.get(key))is not bool:raise ValueError('原片前景实际复核缺少明确结论：'+key)
        if not review[key]:
            review['blocking']=True;review.setdefault('issues',[]).append('原片前景主图未通过：'+key)


def fresh_authorized(task):
    import commercial_image_review as commercial
    req=task.get('request')or{};p=commercial.policy(task);variant=req.get('sourceVariant')or{}
    return(bool(p)and req.get('sourceMainFramingPolicy')==VERSION and req.get('sourceMainFramingPolicyAuthorization')==p
        and req.get('mode')=='suite'and req.get('count')==1 and req.get('fidelityPolicy',{}).get('garmentKind')=='upper'
        and req.get('sourceMainBackgroundPolicy')=='source-foreground-to-white-v1'
        and req.get('mainProductionPolicy')=='original-source-main-v1'
        and req.get('apparelSuite',{}).get('counts',{}).get('white')==1
        and all(k in ('white','seller','ins','model','size')and v==(1 if k=='white'else 0)for k,v in req['apparelSuite']['counts'].items())
        and variant.get('productId')==task.get('productId')and variant.get('referenceType')=='supplier_product_image'
        and bool(variant.get('children'))and len(req.get('references')or[])==1 and len(req.get('referenceSha256')or[])==1
        and variant.get('sourceUpload')==req['references'][0]and variant.get('sourceSha256')==req['referenceSha256'][0]
        and bool(re.fullmatch('[a-f0-9]{64}',str(variant.get('receiptId','')))))


def eligible(task):
    req=task.get('request',{});sel=task.get('sourceMainInstanceSelection')or{}
    attempts=sel.get('attempts')or[]
    if measurement_only_upper(task):return True
    return (req.get('mode')=='suite'and req.get('count')==1
        and req.get('sourceMainBackgroundPolicy')=='source-foreground-to-white-v1'
        and task.get('error')=='自动选区在2次有界分析后仍未通过，未交付未核实蒙版'
        and not task.get('sourceMainArtifacts')and sel.get('state')=='rejected'
        and sel.get('verified')is False and sel.get('accepted')is False
        and sel.get('imageGenerationSubmitted')is False and len(attempts)==2
        and all(a.get('state')=='rejected'and a.get('quality',{}).get('accepted')is True
                and a.get('independentReview',{}).get('accepted')is False
                and not a['independentReview'].get('misses')
                and len(a['independentReview'].get('leaks')or[])==1
                and a['independentReview']['leaks'][0].get('kind')=='other_garment'
                and 'shoe' in a['independentReview']['leaks'][0].get('evidence','').lower() for a in attempts))


def measurement_only_upper(task):
    """Failed measurement masks are never reused as foreground alpha or approval."""
    req=task.get('request')or{};sel=task.get('sourceMainInstanceSelection')or{};rows=sel.get('attempts')or[]
    return(req.get('mode')=='suite'and req.get('count')in(1,7)and req.get('fidelityPolicy',{}).get('garmentKind')=='upper'
        and req.get('sourceMainBackgroundPolicy')=='source-foreground-to-white-v1'
        and task.get('error')=='自动选区在2次有界分析后仍未通过，未交付未核实蒙版'
        and not any(task.get(k)for k in ('sourceMainArtifacts','pending','results','attempts','automaticCorrections','providerJobId'))
        and sel.get('state')=='rejected'and sel.get('verified')is False and sel.get('accepted')is False
        and sel.get('imageGenerationSubmitted')is False and len(rows)==2
        and all(a.get('state')=='rejected'and a.get('quality',{}).get('accepted')is False
            and a['quality'].get('issues')==['independent_cloth_core_not_covered']
            and a.get('independentReview',{}).get('accepted')is False and not a['independentReview'].get('misses')
            and bool(a['independentReview'].get('leaks'))
            and all(v.get('kind')=='other_garment'for v in a['independentReview']['leaks'])for a in rows)
        and len(task.get('sourceMainInstanceVision',[]))==4
        and all(r.get('state')=='returned'for r in task['sourceMainInstanceVision']))


def composite(source,rgb,alpha):
    pixels=np.clip(np.rint((rgb*alpha[:,:,None]+1-alpha[:,:,None])*255),0,255).astype('uint8')
    return Image.fromarray(pixels,'RGB')


def verify_alpha(source,proof):
    """Read the exact completed local matte; verification never reruns a worker."""
    policy=matting.identity()
    source_hash=hashlib.sha256(np.asarray(source.convert('RGBA')).tobytes()+str(source.size).encode()).hexdigest()
    key=hashlib.sha256(json.dumps({'source':source_hash,'identity':policy},sort_keys=True).encode()).hexdigest()
    folder=app_paths.DATA/'foreground-matting'/key
    completed=json.loads((folder/'completed.json').read_text('utf8'))
    output=folder/completed['directory'];receipt_path=output/'receipt.json'
    if (output.parent.resolve()!=folder.resolve()or receipt_path.resolve()!=Path(proof['receiptPath']).resolve()
            or matting.sha(receipt_path)!=completed['receiptSha256']):raise ValueError('原片前景缓存路径或回执不符')
    receipt=json.loads(receipt_path.read_text('utf8'));rgb=np.asarray(source.convert('RGB'))
    if (proof!={**receipt,'adapterVersion':matting.VERSION,'sourcePixelSha256':source_hash,
            'sourcePixelsNeverRedrawn':True,'semanticReviewStillRequired':True,'receiptPath':str(receipt_path),'humanReviewed':False}
        or receipt.get('sourceRgbSha256')!=hashlib.sha256(rgb.tobytes()).hexdigest()
        or receipt.get('sourceSize')!=list(source.size)or receipt.get('sourceRgbPreserved')is not True
        or receipt.get('workerSha256')!=policy['workerSha256']or receipt.get('weightSha256')!=policy['weightSha256']
        or matting.sha(output/'alpha.npy')!=receipt['files']['alpha.npy']['sha256']):raise ValueError('原片前景来源或固定模型不符')
    alpha=np.load(output/'alpha.npy',allow_pickle=False).astype('float64')
    if alpha.shape!=rgb.shape[:2]or not np.isfinite(alpha).all()or alpha.min()<0 or alpha.max()>1:raise ValueError('原片alpha无效')
    return rgb.astype('float64')/255,alpha


def render(source,proof=None):
    import commercial_image_review as commercial
    if proof is None:rgb,alpha,receipt=matting.matte(source)
    else:rgb,alpha=verify_alpha(source,proof);receipt=proof
    output,geometry=commercial.photo(composite(source,rgb,alpha))
    geometry.update(sourcePhotoRetouched=True,backgroundOnlyMatting=True,garmentGenerationCalls=0,
                    garmentMeasurementMaskUsed=False,foregroundPolicy=VERSION)
    return output,geometry,receipt


def produce(task,shot,source_url,engine):
    import commercial_image_review as commercial
    scope=task.get(commercial.FIELD)or{}
    if not(fresh_authorized(task)or eligible(scope.get('originalSnapshot')or{}))or not commercial.policy(task):raise ValueError('非显式真实变体原片或已核对原选区失败，或缺商用授权')
    key=str(shot['index'])
    if task.setdefault('commercialPhotoIntents',{}).get(key):raise ValueError('原片前景处理已有意图，只查原回执')
    task['commercialPhotoIntents'][key]={'source':source_url,'policy':VERSION};engine.save(task)
    source,sha=engine.asset(source_url);output,geometry,receipt=render(source);file=engine.cache(output)
    return {'index':shot['index'],'image':file['url'],'raw':source_url,'rawSha256':sha,'sourceSha256':sha,
        'references':[source_url],'width':output.width,'height':output.height,'aspectValid':True,
        'shot':copy.deepcopy(shot),'productionMethod':commercial.METHOD,'providerJobId':None,'sourceMainTaskId':task['id'],
        'sourcePhotoProof':{'sourceUrl':source_url,'sourceSha256':sha,'imageSha256':file['sha256'],
            'geometry':geometry,'authorization':copy.deepcopy(commercial.policy(task)),
            'backgroundRemoval':{'version':VERSION,'receipt':receipt}},'humanReviewed':False,
        'warnings':['原衣料计量选区失败及两次记录保留；不使用该选区。固定本地前景抠像只清背景，成图须独立商用复核。']}
