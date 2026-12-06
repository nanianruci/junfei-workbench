"""Model-selected raw target fabric pixels and a separately reviewed palette witness.

No source/output recolouring or agent coordinates. A failed witness stops before
image generation; it never grants approval to a generated colour variant.
"""
import copy,hashlib,json,math
import cv2
import numpy as np

POLICY='target-pattern-pixels-v1'

def extract(image,region):
 if not isinstance(region,list)or len(region)!=4 or any(type(n)not in(int,float)or not math.isfinite(n)for n in region):raise ValueError('真实色料区域坐标无效')
 x,y,w,h=region
 if min(x,y)<0 or min(w,h)<=0 or x+w>1 or y+h>1:raise ValueError('真实色料区域越界')
 box=[round(x*image.width),round(y*image.height),round((x+w)*image.width),round((y+h)*image.height)]
 if min(box[2]-box[0],box[3]-box[1])<64:raise ValueError('真实色料区域像素不足')
 return image.crop(box),box

def palette(image):
 rgb=np.asarray(image.convert('RGB'));samples=rgb.reshape(-1,3);samples=samples[::max(1,len(samples)//20000)]
 lab=cv2.cvtColor(samples.astype('float32')[None]/255,cv2.COLOR_RGB2LAB)[0]
 centres=np.asarray([np.percentile(lab,25,axis=0),np.percentile(lab,75,axis=0)])
 for _ in range(20):
  labels=np.argmin(np.linalg.norm(lab[:,None]-centres,axis=2),axis=1)
  if min(np.sum(labels==0),np.sum(labels==1))<len(lab)*.05:raise ValueError('真实区域没有可分辨的两种衣料色，不能猜测图案颜色')
  new=np.asarray([np.median(lab[labels==i],axis=0)for i in(0,1)])
  if np.max(abs(new-centres))<.01:break
  centres=new
 order=np.argsort(centres[:,0]);colours=[]
 for i in order:
  colour=np.rint(cv2.cvtColor(centres[i].astype('float32')[None,None],cv2.COLOR_LAB2RGB)[0,0]*255).clip(0,255).astype(int)
  colours.append({'rgb':colour.tolist(),'lab':[round(float(v),3)for v in centres[i]],'sampleFraction':round(float(np.mean(labels==i)),4)})
 if np.linalg.norm(centres[0]-centres[1])<8:raise ValueError('真实区域双色对比证据不足')
 return {'method':'deterministic_two_cluster_Lab_median','darkerMaterial':colours[0],'brighterMaterial':colours[1],'calibratedPhysicalColour':False}

def create(target_url,target_sha,asset,cache,json_model):
 image,sha=asset(target_url)
 if sha!=target_sha:raise ValueError('真实目标色图哈希改变')
 plan=json_model('Choose ONE rectangular patch inside the ACTUAL target garment fabric, with representative midtone ground AND leopard motifs. Return JSON {region:[x,y,width,height],evidence:str,limitations:[str]}. Coordinates are normalized to original image. At least 64x64 original pixels. Include several real motifs and their ground; exclude skin, hair, hands, trousers, inner top, background, edge mixtures, plain trim, deep folds/shadows and highlights. Do not infer RGB or change pixels. This is colour/material evidence only, not a complete recolour mask.',{'purpose':POLICY,'targetSha256':sha},[target_url],'target_material_witness_plan')
 if not isinstance(plan,dict)or not isinstance(plan.get('evidence'),str)or not plan['evidence'].strip()or not isinstance(plan.get('limitations'),list):raise ValueError('真实色料区域缺少来源说明')
 crop,box=extract(image,plan.get('region'));saved=cache(crop);crop_sha=asset(saved['url'])[1];stats=palette(crop)
 review=json_model('Independently compare image 1 ACTUAL target photograph and image 2 its unretouched original-pixel crop. Return JSON {accepted:bool,onlyTargetFabric:bool,groundAndMotifsPresent:bool,representativeMidtones:bool,issues:[str],warnings:[str]}. Every flag must be explicit true and issues empty to accept. Check image2 contains only the saved target garment cloth and representative ground PLUS motifs, no skin/hair/inner garment/background/plain trim, no dominant shadow or clipped highlight. Neither planner assertion, cluster RGB nor source parser can waive a visual defect. This certifies only a raw target colour witness, never a generated output.',{'plan':plan,'sourcePixelBox':box,'targetSha256':sha,'palette':stats},[target_url,saved['url']],'independent_target_material_witness')
 if not isinstance(review,dict)or any(review.get(k)is not True for k in('accepted','onlyTargetFabric','groundAndMotifsPresent','representativeMidtones'))or review.get('issues')!=[]:raise ValueError('真实双色衣料证据未通过独立检查：'+json.dumps(review,ensure_ascii=False))
 return {'policy':POLICY,'targetUrl':target_url,'targetSha256':sha,'url':saved['url'],'sha256':crop_sha,'plan':copy.deepcopy(plan),'sourcePixelBox':box,'sourceSize':list(image.size),'palette':stats,'review':review,'modelSelectedRegion':True,'agentCoordinates':False,'resized':False,'retouchedPixels':0}

def assert_witness(value,target_url,target_sha,asset):
 if not isinstance(value,dict)or value.get('policy')!=POLICY or value.get('targetUrl')!=target_url or value.get('targetSha256')!=target_sha:raise ValueError('真实色料证据来源不符')
 image,sha=asset(target_url);crop,box=extract(image,value['plan']['region']);actual,crop_sha=asset(value['url'])
 if sha!=target_sha or crop_sha!=value.get('sha256')or box!=value.get('sourcePixelBox')or actual.convert('RGBA').tobytes()!=crop.convert('RGBA').tobytes()or actual.size!=crop.size:raise ValueError('真实色料区域不是绑定原图的原像素')
 if value.get('palette')!=palette(crop):raise ValueError('双色统计不是实际原像素')
 q=value.get('review')or{}
 if any(q.get(k)is not True for k in('accepted','onlyTargetFabric','groundAndMotifsPresent','representativeMidtones'))or q.get('issues')!=[]:raise ValueError('真实色料区域未通过独立检查')
 return value
