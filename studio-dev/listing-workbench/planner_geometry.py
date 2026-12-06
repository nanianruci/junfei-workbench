"""Lossless crop-unit adaptation, retaining strict original-frame bounds.

Never selects a new region, clamps geometry, repairs absent evidence or approves
image quality. Native integer xywh is accepted only with actual source dimensions.
"""
import math

def normalize_source_crop(shot,dimensions,reference_count):
    crop=shot.get('sourceCrop')
    if not isinstance(crop,list) or len(crop)!=4:
        return  # Existing strict normalizer supplies the public rejection.
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in crop):
        raise ValueError('细节坐标必须为有限真实数值')
    if all(0<=v<=1 for v in crop):
        return  # Original normalized geometry remains byte-for-byte as supplied.
    idx=shot.get('sourceIndex')
    if (type(idx)is not int or not 0<=idx<reference_count
            or not isinstance(dimensions,(list,tuple)) or len(dimensions)!=reference_count):
        raise ValueError('像素细节坐标缺少当前真值图的真实尺寸')
    size=dimensions[idx]
    if (not isinstance(size,(list,tuple)) or len(size)!=2
            or any(type(v)is not int or not 16<=v<=12000 for v in size)):
        raise ValueError('像素细节坐标的源图尺寸无效')
    x,y,w,h=crop;sw,sh=size
    if (any(type(v)is not int for v in crop) or x<0 or y<0
            or w<16 or h<16 or x+w>sw or y+h>sh):
        raise ValueError('像素细节坐标不是当前原片内完整整数xywh矩形')
    shot['sourceCropOriginal']=list(crop)
    shot['sourceCrop']=[x/sw,y/sh,w/sw,h/sh]
    shot['sourceCropUnitConversion']={'policy':'native-integer-xywh-to-normalized-v1',
        'sourceIndex':idx,'actualSourceDimensions':list(size),'originalUnit':'pixel',
        'outputUnit':'normalized','clamped':False,'regionChanged':False}
