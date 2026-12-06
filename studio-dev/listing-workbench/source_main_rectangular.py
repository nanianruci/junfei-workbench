"""Deterministic square framing of an already-white rectangular photograph.

Only canvas beyond the source bounds is white. No in-photo pixel is erased,
masked, repaired or redrawn. Independent source-white and full image QA remain
mandatory in image_engine_source_main / source_main_measurement.
"""
import math
import numpy as np
from PIL import Image

VERSION='original-white-rectangular-framing-v1'
METHOD='automatic_square_crop_with_external_white_canvas_then_uniform_lanczos'

def white_crop(image,box):
    left,top,right,bottom=box
    output=Image.new('RGB',(right-left,bottom-top),'white')
    intersection=(max(0,left),max(0,top),min(image.width,right),min(image.height,bottom))
    if intersection[0]>=intersection[2]or intersection[1]>=intersection[3]:raise ValueError('原片取景没有真实照片')
    output.paste(image.convert('RGB').crop(intersection),(intersection[0]-left,intersection[1]-top))
    return output

def frame(image,mask,independent_box,*,output_size=1600):
    if image.size!=mask.size or image.width==image.height:raise ValueError('矩形取景仅处理真实矩形原片及同尺寸自动衣料范围')
    if type(output_size)is not int or output_size<64 or output_size>4096:raise ValueError('成图尺寸无效')
    a=np.asarray(mask.convert('L'))>8;ys,xs=np.nonzero(a);w,h=image.size
    if len(xs)<w*h*.05:raise ValueError('自动衣料证据不足，不猜测取景范围')
    if(not isinstance(independent_box,list)or len(independent_box)!=4
       or any(type(v)not in(float,int)or not math.isfinite(v)or not 0<=v<=1 for v in independent_box)
       or not independent_box[0]<independent_box[2]or not independent_box[1]<independent_box[3]):raise ValueError('缺少独立服装范围证据')
    bounds=[min(int(xs.min()),math.floor(independent_box[0]*w)),min(int(ys.min()),math.floor(independent_box[1]*h)),
            max(int(xs.max())+1,math.ceil(independent_box[2]*w)),max(int(ys.max())+1,math.ceil(independent_box[3]*h))]
    pad=math.ceil(max(bounds[2]-bounds[0],bounds[3]-bounds[1])*.03)
    padded=[bounds[0]-pad,bounds[1]-pad,bounds[2]+pad,bounds[3]+pad]
    # Canvas cannot invent source-visible garment edges or a missing safety
    # margin. Those must ALREADY fit within the real original photograph.
    if padded[0]<0 or padded[1]<0 or padded[2]>w or padded[3]>h:raise ValueError('真实原片未保留完整衣料与安全边距，白色画布不能补造')
    edge=max(padded[2]-padded[0],padded[3]-padded[1])
    if edge>=max(w,h)*.97:raise ValueError('没有足够原片背景保留完整安全取景')
    def origin(low,high,length):
        centre=round((low+high-edge)/2)
        return max(0,min(length-edge,centre))if edge<=length else centre
    left=origin(padded[0],padded[2],w);top=origin(padded[1],padded[3],h);box=[left,top,left+edge,top+edge]
    if not(left<=padded[0]and top<=padded[1]and box[2]>=padded[2]and box[3]>=padded[3]):raise ValueError('方形取景没有保留完整自动衣料与边距')
    intersection=max(0,min(w,box[2])-max(0,left))*max(0,min(h,box[3])-max(0,top))
    added=edge*edge-intersection
    output=white_crop(image,box).resize((output_size,output_size),Image.Resampling.LANCZOS)
    return output,{'version':VERSION,'sourceSize':[w,h],'sourceBox':box,'detectedGarmentBounds':bounds,
        'independentGarmentBox':independent_box,'safetyMarginPixels':pad,'marginRatio':.03,'outputSize':[output_size,output_size],
        'scaleX':output_size/edge,'scaleY':output_size/edge,'stretched':False,'selectedGarmentPixelsLost':0,
        'method':METHOD,'generatedPixelsAdded':0,'backgroundCanvasPixelsAdded':added,'canvasColour':[255,255,255],
        'sourceRgbInsideCropUnchanged':True,'backgroundReplacement':False,'manualCoordinates':False}

def reconstruct(image,mask,geometry):
    if geometry.get('method')!=METHOD or geometry.get('version')!=VERSION:raise ValueError('未知原片矩形取景方法')
    output_size=geometry.get('outputSize')
    if not isinstance(output_size,list)or len(output_size)!=2 or output_size[0]!=output_size[1]:raise ValueError('矩形原片交付尺寸无效')
    output,actual=frame(image,mask,geometry.get('independentGarmentBox'),output_size=output_size[0])
    if actual!=geometry:raise ValueError('矩形原片取景不能从原选区完整重放')
    return output
