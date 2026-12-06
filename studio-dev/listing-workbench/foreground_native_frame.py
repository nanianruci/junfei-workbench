"""Exact portrait layout of an already verified foreground white composite."""
import math
import numpy as np
from PIL import Image

VERSION = 'verified-foreground-native-frame-v1'
COMPLIANCE_VERSION = 'verified-foreground-compliance-frame-v2'
METHOD = 'verified_white_composite_native_crop_uniform_integer_scale'


def frame(white, mask, independent_box, minimum_short_side=1600, *, compliance=False):
    if (white.size != mask.size or type(minimum_short_side) is not int
            or not 64 <= minimum_short_side <= 4096):
        raise ValueError('白底原生取景尺寸无效')
    if (not isinstance(independent_box, list) or len(independent_box) != 4
            or any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1
                   for v in independent_box)
            or not independent_box[0] < independent_box[2]
            or not independent_box[1] < independent_box[3]):
        raise ValueError('缺少独立完整衣料范围')
    w, h = white.size
    ys, xs = np.nonzero(np.asarray(mask.convert('L')) > 8)
    if len(xs) < w*h*.05:
        raise ValueError('原完整衣料选区证据不足')
    bounds = [min(int(xs.min()), math.floor(independent_box[0]*w)),
              min(int(ys.min()), math.floor(independent_box[1]*h)),
              max(int(xs.max())+1, math.ceil(independent_box[2]*w)),
              max(int(ys.max())+1, math.ceil(independent_box[3]*h))]
    bw, bh = bounds[2]-bounds[0], bounds[3]-bounds[1]
    if not compliance and max(bw,bh)/min(bw,bh) < 1.25:
        raise ValueError('衣料不是狭长主体，不适用原生比例接续')
    margin = .005 if compliance else .03
    pad = math.ceil(max(bw,bh)*margin)
    box = [bounds[0]-pad,bounds[1]-pad,bounds[2]+pad,bounds[3]+pad]
    if not compliance and not (0 <= box[0] < box[2] <= w and 0 <= box[1] < box[3] <= h):
        raise ValueError('原片缺少完整衣料与原安全边距')
    cw,ch = box[2]-box[0],box[3]-box[1]
    scale = math.ceil(minimum_short_side/min(cw,ch))
    size = [cw*scale,ch*scale]
    integer_fit=None
    if compliance and max(size)>4096:
        limit=4096//max(cw,ch)
        if limit<1:raise ValueError('原完整衣料超出原交付尺寸，不能裁衣料或拉伸')
        required=math.ceil(minimum_short_side/limit)
        original_box=list(box)
        if cw<=ch and cw<required:
            extra=required-cw;box[0]-=extra//2;box[2]+=extra-extra//2
        elif ch<cw and ch<required:
            extra=required-ch;box[1]-=extra//2;box[3]+=extra-extra//2
        cw,ch=box[2]-box[0],box[3]-box[1]
        scale=math.ceil(minimum_short_side/min(cw,ch));size=[cw*scale,ch*scale]
        integer_fit={'originalBox':original_box,'expandedShortSideMinimum':required,'scaleLimit':limit,'maximumLongSide':4096,'operation':'expand_context_only_to_fit_uniform_integer_scale'}
    if max(size)>4096:
        raise ValueError('原生比例超出原交付尺寸，不能裁衣料或拉伸')
    if compliance:
        intersection=[max(0,box[0]),max(0,box[1]),min(w,box[2]),min(h,box[3])]
        canvas=Image.new('RGB',(cw,ch),'white')
        canvas.paste(white.convert('RGB').crop(tuple(intersection)),(intersection[0]-box[0],intersection[1]-box[1]))
    else:canvas=white.convert('RGB').crop(tuple(box))
    output=canvas.resize(tuple(size),Image.Resampling.LANCZOS)
    geometry={'version':COMPLIANCE_VERSION if compliance else VERSION,'method':METHOD,'sourceSize':[w,h],'sourceBox':box,
              'detectedGarmentBounds':bounds,'independentGarmentBox':independent_box,
              'safetyMarginPixels':pad,'marginRatio':margin,'outputSize':size,
              'minimumShortSide':minimum_short_side,'scaleX':scale,'scaleY':scale,
              'stretched':False,'selectedGarmentPixelsLost':0,'generatedPixelsAdded':0,
              'manualCoordinates':False,'whiteCompositeRgbInsideCropUnchanged':True,
              'maskPixelsChanged':0,'foregroundAlphaChanged':False}
    if compliance:geometry.update(outsideSourceCanvas='white_only',sourceIntersection=intersection)
    if integer_fit:geometry['integerCanvasFit']=integer_fit
    return output,geometry


def reconstruct(white,mask,geometry):
    if geometry.get('version') not in (VERSION,COMPLIANCE_VERSION) or geometry.get('method')!=METHOD:
        raise ValueError('未知白底原生取景几何')
    output,replayed=frame(white,mask,geometry.get('independentGarmentBox'),geometry.get('minimumShortSide'),compliance=geometry.get('version')==COMPLIANCE_VERSION)
    if geometry!=replayed:raise ValueError('白底原生几何不能从原文件精确重放')
    return output
