"""Same-original-photo framing after rejected internal measurement masks.

The masks remain failed and are never used. An independent source framing
response identifies the complete sold top; native crop/padding preserves all
retained RGB. A separate final review still checks merchandise and MAIN rules.
"""
import copy,math,re
from PIL import Image
VERSION='commercial-source-garment-photo-frame-v1'
RULE=(' This main is an automatically framed ORIGINAL PHOTO, not a garment-mask edit. '
    'Old internal measurement masks remain rejected and were not used. Require the complete sold garment, '
    'same actual visible wearer and source-colour/pattern. Return mainPureWhiteBackground:bool and '
    'mainNoTextOrWatermark:bool; any supplier URL/watermark, wrong garment/colour or serious garment crop blocks.')


def eligible(task):
    req=task.get('request')or{}
    sel=(task.get('sourceReviewCoordinateRecovery')or{}).get('replayReceipt')or task.get('sourceMainInstanceSelection')or{}
    rows=sel.get('attempts')or[]
    return(task.get('status')=='failed'and req.get('mode')=='suite'and req.get('count')in(1,7)
        and req.get('fidelityPolicy',{}).get('garmentKind')=='upper'
        and req.get('sourceMainBackgroundPolicy')=='source-foreground-to-white-v1'
        and not any(task.get(k)for k in('pending','results','attempts','automaticCorrections','providerJobId','sourceMainArtifacts'))
        and sel.get('state')=='rejected'and sel.get('imageGenerationSubmitted')is False and len(rows)==2
        and all(a.get('state')=='rejected'and a.get('quality',{}).get('accepted')is True
            and a.get('independentReview',{}).get('accepted')is False and not a['independentReview'].get('misses')
            and bool(a['independentReview'].get('leaks'))
            and all(v.get('kind')in ('other_garment','hair','skin','accessory')for v in a['independentReview']['leaks'])for a in rows)
        and all(r.get('state')=='returned'for r in task.get('sourceMainInstanceVision',[])))


def fresh_authorized(task):
    import commercial_image_review as commercial
    req=task.get('request')or{};policy=commercial.policy(task)
    return(bool(policy)and req.get('sourceMainFramingPolicy')==VERSION
        and req.get('sourceMainFramingPolicyAuthorization')==policy and req.get('count')==1
        and req.get('fidelityPolicy',{}).get('garmentKind')=='upper'
        and req.get('apparelSuite',{}).get('counts',{}).get('white')==1
        and all(k in ('white','seller','ins','model','size')and v==(1 if k=='white'else 0)
            for k,v in req.get('apparelSuite',{}).get('counts',{}).items()))


def initial_count_format_failure(task):
    return(task.get('status')=='failed'and fresh_authorized(task)
        and task.get('error')=='缺显式新原片取景或已核实内部测量失败及当前商用授权'
        and task.get('sourceMainProductionStarted')=={'0':True}
        and not any(task.get(k)for k in ('commercialPhotoIntents','pending','results','attempts','automaticCorrections','providerJobId','sourceMainArtifacts'))
        and len(task.get('plan',{}).get('shots',[]))==1 and bool(task.get('sourceDetailContract')))


def returned_styling_only(response):
    issues=response.get('issues')
    return(isinstance(issues,list)and all(isinstance(s,str)and re.fullmatch(
        r'White shorts remain visible as styling context; they are not part of the sold top\.',s)for s in issues))


def render(source,response):
    import source_main_cutout as cutout
    box=response.get('garmentBox')
    if (not cutout.valid_box(box)or not returned_styling_only(response)or not isinstance(response.get('observations'),str)or not response['observations'].strip()or any(response.get(k)is not True for k in
        ('completeSoldGarmentInBox','originalBackgroundIsWhite','noWatermarkInProposedCrop','sourcePersonPreserved'))):
        raise ValueError('真实原片完整商品取景、白底或水印隔离没有明确通过')
    w,h=source.size
    # Keep the original upper crop/identity; horizontal context and small lower
    # margin come only from the independently observed complete-garment box.
    left=max(0,math.floor(box[0]*w)-math.ceil(w*.005));right=min(w,math.ceil(box[2]*w)+math.ceil(w*.005))
    bottom=min(h,math.ceil(box[3]*h)+math.ceil(h*.005));crop=(left,0,right,bottom)
    if right-left<w*.3 or bottom<h*.4:raise ValueError('商品取景异常，未生成主图')
    photo=source.convert('RGB').crop(crop);side=max(photo.size);canvas=Image.new('RGB',(side,side),'white')
    offset=((side-photo.width)//2,(side-photo.height)//2);canvas.paste(photo,offset)
    return canvas.resize((1600,1600),Image.Resampling.LANCZOS),{'method':VERSION,'sourceSize':[w,h],'sourceCrop':list(crop),
        'squareSize':side,'offset':list(offset),'outputSize':[1600,1600],'sourcePhotoCropped':True,'sourcePhotoRetouched':False,
        'garmentMeasurementMaskUsed':False,'garmentGenerationCalls':0,'stretched':False}


def produce(task,shot,url,engine):
    import commercial_image_review as commercial
    scope=task.get(commercial.FIELD)or{}
    if not(fresh_authorized(task)or eligible(scope.get('originalSnapshot')or{}))or not commercial.policy(task):raise ValueError('缺显式新原片取景或已核实内部测量失败及当前商用授权')
    key=str(shot['index'])
    known=task.setdefault('commercialPhotoIntents',{}).get(key)
    if known and not scope.get('reuseKnownFraming'):raise ValueError('原片取景已有意图，只核对原回执')
    if known:
        if known.get('phase')!='framing_review_returned'or known.get('policy')!=VERSION:raise ValueError('原取景未明确返回，不重发')
        source,sha=engine.asset(url)
        if sha!=known['sourceSHA256']:raise ValueError('原片取景源图变化')
        response=copy.deepcopy(known['response'])
        image,geometry=render(source,response)
        return result(task,shot,url,engine,sha,response,image,geometry)
    source,sha=engine.asset(url);task['commercialPhotoIntents'][key]={'source':url,'sourceSHA256':sha,'policy':VERSION,'phase':'framing_review_intent'};engine.save(task)
    response=engine.json_model('Inspect this actual original supplier photo for commercially usable MAIN framing. '
        'The sold product is only the top described in the source detail contract; shorts/skin/hair are styling context. '
        'Return {garmentBox:[left,top,right,bottom],completeSoldGarmentInBox:bool,originalBackgroundIsWhite:bool,'
        'noWatermarkInProposedCrop:bool,sourcePersonPreserved:bool,observations:str,issues:[str]}. '
        'Use 0..1 ORIGINAL source coordinates, bound ALL actual collar/sleeves/cuffs/curved hem. '
        'The native crop keeps the original top image edge, extends the observed box by0.5% sideways and below, '
        'and adds external white square padding. Judge whether this rectangle excludes supplier text/watermark '
        'below the garment while retaining the complete sold top. Do not invent a bbox or approve if the garment '
        'itself has a watermark, original background is unsuitable, complete source top is missing or the proposed crop cannot exclude text. '
        'Unrelated visible shorts/skin are styling context, not an issue; put such context in observations. '
        'This is not mask approval; all old masks remain rejected.',
        {'sourceSHA256':sha,'sourceSize':list(source.size),'sourceDetailContract':task['sourceDetailContract'],'brief':task['request']['brief']},[url],'independent_original_photo_complete_garment_framing')
    task['commercialPhotoIntents'][key].update(phase='framing_review_returned',response=copy.deepcopy(response));engine.save(task)
    image,geometry=render(source,response)
    return result(task,shot,url,engine,sha,response,image,geometry)


def result(task,shot,url,engine,sha,response,image,geometry):
    import commercial_image_review as commercial
    file=engine.cache(image)
    return {'index':shot['index'],'image':file['url'],'raw':url,'rawSha256':sha,'sourceSha256':sha,'references':[url],
        'width':1600,'height':1600,'aspectValid':True,'shot':copy.deepcopy(shot),'productionMethod':commercial.METHOD,
        'providerJobId':None,'sourceMainTaskId':task['id'],'sourcePhotoProof':{'sourceUrl':url,'sourceSha256':sha,
        'imageSha256':file['sha256'],'geometry':geometry,'authorization':copy.deepcopy(commercial.policy(task)),
        'garmentFraming':{'version':VERSION,'response':copy.deepcopy(response)}},'humanReviewed':False,
        'warnings':['保留原测量蒙版失败；本图不使用该蒙版。原片自动取景保留完整真实上衣与原RGB，无主图生图。']}
