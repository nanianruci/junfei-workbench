"""Actual source pixels selected by the returned visual plan; never agent coordinates."""
import math

POLICY='planner-detail-anchor-v1'

def extract(image,shot):
    crop=shot.get('sourceCrop')
    if shot.get('layout')!='detail' or not isinstance(crop,list)or len(crop)!=4:
        raise ValueError('原片纹理参考须来自真实detail策划和sourceCrop')
    if any(type(x)not in(int,float)or not math.isfinite(x)for x in crop):raise ValueError('纹理参考坐标须为有限数值')
    x,y,w,h=crop
    if min(x,y)<0 or min(w,h)<=0 or x+w>1.000001 or y+h>1.000001:raise ValueError('纹理参考超出真实原片')
    box=(round(x*image.width),round(y*image.height),round((x+w)*image.width),round((y+h)*image.height))
    if not 0<=box[0]<box[2]<=image.width or not 0<=box[1]<box[3]<=image.height or min(box[2]-box[0],box[3]-box[1])<16:
        raise ValueError('原片纹理参考像素不足或越界，不生成虚构细节')
    anchor=image.crop(box)
    return anchor,box,{'policy':POLICY,'sourceIndex':shot.get('sourceIndex'),'sourcePixelBox':list(box),
                       'sourceSize':list(image.size),'anchorSize':list(anchor.size),
                       'modelSelectedRegion':True,'agentSelectedCoordinates':False,'resized':False,'retouched':False,
                       'limitedSourceResolution':min(anchor.size)<256}
