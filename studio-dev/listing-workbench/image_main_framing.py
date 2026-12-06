"""Deterministic garment framing of one existing native model output."""
import math
import numpy as np
from PIL import Image

VERSION = 'native-output-garment-framing-v1'


def apply(result, engine, garment_kind, *, native_input=False):
    """Only fix measurable whitespace; complete independent QA follows later."""
    import image_composition
    import image_fidelity
    if result.get('shot', {}).get('apparelKind') != 'white' or result.get('automaticMainFraming'):
        return False
    native = result.get('rawModelOutput') or result['raw']
    image, sha = engine.asset(native)
    report = image_composition.inspect(__import__('image_provider').local_image(native), role='main', garment_kind=garment_kind,**({'native_input':True}if native_input else{}))
    if report.get('pass') is True:
        return False
    if {r.get('code') for r in report.get('issues', [])} != {'SUBJECT_TOO_SMALL'}:
        return False
    record = {'version':VERSION,'nativeUrl':native,'nativeSha256':sha,
              'originalComposition':report,'modelGenerationCalls':0,'applied':False}
    result['automaticMainFraming'] = record
    try:
        mask, selection = image_fidelity.selection(image, garment_kind)
        independent = image_composition._garment(image, garment_kind,**({'native_input':True}if native_input else{}))
        output, geometry = frame(image, mask, independent['box'],margin_ratio=.03 if native_input else .04)
        candidate = engine.cache(output)
        check = image_composition.inspect(__import__('image_provider').local_image(candidate['url']), role='main', garment_kind=garment_kind,**({'native_input':True}if native_input else{}))
        record.update(geometry=geometry, selectionReceipt=selection, independentGarment=independent,
                      candidate=candidate, candidateComposition=check)
        if check.get('pass') is not True:
            record['reason']='候选仍未通过原构图门禁；保留原交付与失败'
            return False
        result.update(image=candidate['url'], pixelGeometry=geometry,
                      productionMethod='automatic-native-output-framing')
        record.update(applied=True, semanticReviewRequired=True, humanReviewed=False)
        return True
    except (ValueError, RuntimeError, OSError) as error:
        record['reason']=str(error)
        return False


def frame(image, mask, independent_box, *, output_size=1600, margin_ratio=.04):
    if image.size != mask.size or image.width != image.height:
        raise ValueError('自动取景仅处理原生方图与同尺寸自动衣料范围')
    selected = np.asarray(mask.convert('L')) > 8
    ys, xs = np.nonzero(selected)
    if len(xs) < image.width * image.height * .05:
        raise ValueError('自动衣料证据不足，不猜测取景范围')
    if (not isinstance(independent_box, list) or len(independent_box) != 4
            or any(type(x) not in (float, int) or not 0 <= x <= 1 for x in independent_box)
            or not independent_box[0] < independent_box[2]
            or not independent_box[1] < independent_box[3]):
        raise ValueError('缺少独立服装范围证据')
    w,h=image.size
    bounds=[min(int(xs.min()),math.floor(independent_box[0]*w)),
            min(int(ys.min()),math.floor(independent_box[1]*h)),
            max(int(xs.max())+1,math.ceil(independent_box[2]*w)),
            max(int(ys.max())+1,math.ceil(independent_box[3]*h))]
    # Retain both complete automatic bounds. Native-input close framing uses
    # 3% photograph padding; the frozen older delivery design retains 4%.
    if margin_ratio not in(.03,.04):raise ValueError('自动取景边距策略无效')
    pad=math.ceil(max(bounds[2]-bounds[0],bounds[3]-bounds[1])*margin_ratio)
    padded=[bounds[0]-pad,bounds[1]-pad,bounds[2]+pad,bounds[3]+pad]
    if padded[0]<0 or padded[1]<0 or padded[2]>w or padded[3]>h:
        raise ValueError('无法保留完整衣料与安全边距，停止自动取景')
    edge=max(padded[2]-padded[0],padded[3]-padded[1])
    if edge >= min(w,h)*.97:
        raise ValueError('没有足够可移除的外围背景，不做无效取景')
    left=max(0,min(w-edge,round((padded[0]+padded[2]-edge)/2)))
    top=max(0,min(h-edge,round((padded[1]+padded[3]-edge)/2)))
    crop=(left,top,left+edge,top+edge)
    if not(crop[0]<=padded[0] and crop[1]<=padded[1] and crop[2]>=padded[2] and crop[3]>=padded[3]):
        raise ValueError('方形取景不能覆盖完整服装与边距')
    output=image.crop(crop).resize((output_size,output_size),Image.Resampling.LANCZOS)
    return output, {'version':VERSION,'sourceSize':[w,h],'sourceBox':list(crop),
        'detectedGarmentBounds':bounds,'independentGarmentBox':independent_box,
        'safetyMarginPixels':pad,'marginRatio':margin_ratio,'outputSize':[output_size,output_size],
        'scaleX':output_size/edge,'scaleY':output_size/edge,'stretched':False,
        'selectedGarmentPixelsLost':0,'method':'automatic_square_crop_then_uniform_lanczos',
        'generatedPixelsAdded':0,'manualCoordinates':False}
