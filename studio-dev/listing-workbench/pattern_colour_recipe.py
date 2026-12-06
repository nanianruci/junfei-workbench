"""Compile original GPU RGB curves from checked source fabric and raw target pixels.

No output pixels, image model call, manual colour or selection thresholds here.
"""
import hashlib
import cv2
import numpy as np
from PIL import Image
import material_colour_witness as witness

POLICY='source-target-pattern-curves-v1'

def curves(source_palette,target_palette):
 result={}
 for channel,key in enumerate(('Rchannel','Gchannel','Bchannel')):
  a,b=[source_palette[k]['rgb'][channel]for k in('darkerMaterial','brighterMaterial')]
  c,d=[target_palette[k]['rgb'][channel]for k in('darkerMaterial','brighterMaterial')]
  if not(1<=a<b<=254)or b-a<8 or not(0<=c<d<=255):raise ValueError('双色像素不支持可靠的原GPU单调曲线，未猜色')
  result[key]=[{'x':0.,'y':0.},{'x':float(a),'y':float(c)},{'x':float(b),'y':float(d)},{'x':255.,'y':255.}]
 return result

def compile(data,product,engine,tools):
 if data.get('patternWitnessToolTaskId'):
  task=tools.get(data['patternWitnessToolTaskId'])
  if task.get('productId')!=product['id']or task.get('kind')!='material_witness'or task.get('status')!='completed':raise ValueError('真实衣料证据未在当前商品完成独立复核')
  target_url=task['inputs']['source'];target_sha=task['assetSha256']['source'];w=witness.assert_witness(task['result']['witness'],target_url,target_sha,engine.asset);master_url=data.get('source')
 else:
  task=engine.get(data.get('patternWitnessTaskId',''))
  if task.get('productId')!=product['id']or task.get('request',{}).get('generatedColourVariant',{}).get('version')!='source-grounded-target-witness-v4':raise ValueError('双色GPU取色需要当前商品已有的真实衣料证据任务')
  v=task['request']['generatedColourVariant'];target_url=task['request']['references'][1];target_sha=v['targetReferenceSha256'];w=witness.assert_witness(task.get('targetMaterialWitness'),target_url,target_sha,engine.asset);master_url=task['request']['references'][0]
 source,source_sha=engine.asset(data.get('source'));mask,mask_sha=engine.asset(data.get('mask'));reference,_=engine.asset(data.get('reference'))
 old_source,_=engine.asset(master_url);target,_=engine.asset(w['targetUrl'])
 if source.size!=old_source.size or source.convert('RGBA').tobytes()!=old_source.convert('RGBA').tobytes():raise ValueError('双色曲线未绑定原已过检母版')
 if reference.size!=target.size or reference.convert('RGBA').tobytes()!=target.convert('RGBA').tobytes():raise ValueError('双色曲线真实参考图像素改变')
 if source.size!=mask.size:raise ValueError('双色曲线选区尺寸不符')
 selected=tools.selected_receipt(data,{'productId':product['id'],'garmentKind':__import__('garment_auto').category(product)})
 if not selected or selected.get('accepted')is not True or selected.get('verified')is not True:raise ValueError('双色曲线需要已独立过检的原选区，不接受手填蒙版')
 a=np.asarray(mask.convert('L'));rgb=np.asarray(source.convert('RGB'))
 core=cv2.erode((a>240).astype('uint8'),np.ones((5,5),'uint8'))>0
 if np.count_nonzero(core)<500:raise ValueError('实际衣料核心像素不足')
 samples=rgb[core];samples=samples[::max(1,len(samples)//30000)]
 source_palette=witness.palette(Image.fromarray(samples[:,None,:]))
 mapping=curves(source_palette,w['palette'])
 settings={'1':{'radius':0},'2':{'sigma':0},'3':{'sigma':0},'4':{'enable':0},'5':{'enable':0},'6':{'enable':0},'7':{'enable':0},'8':{**mapping,'enable':1},'9':{'enable':0},'10':{'enable':0}}
 target_rgb=w['palette']['brighterMaterial']['rgb'];target_hex='#'+''.join(f'{x:02x}'for x in target_rgb)
 return {'target':target_hex,'settings':settings,'audit':{'policy':POLICY,'sourceSha256':source_sha,'maskSha256':mask_sha,'sourceCorePixels':int(core.sum()),'selectionTaskId':data['selectionTaskId'],'targetWitnessTaskId':task['id'],'targetWitnessLedger':'image_tools'if data.get('patternWitnessToolTaskId')else'image_engine','targetReferenceSha256':target_sha,'targetWitnessSha256':w['sha256'],'sourcePalette':source_palette,'targetPalette':w['palette'],'agentColourValues':False,'manualMask':False,'generativeImageSubmitted':False,'qualityThresholdsChanged':False}}
