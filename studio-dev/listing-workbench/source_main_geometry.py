"""Automatic original-photo framing. No manual points, warping or generation."""
import copy,hashlib
import cv2,numpy as np
from PIL import Image
VERSION='source-pixel-main-geometry-v2-component-evidence'

def remove_proven_noise(mask,human,cloth,kind):
 a=np.asarray(mask.convert('L')).copy();human=np.asarray(human);cloth=np.asarray(cloth)
 if a.shape!=human.shape or a.shape!=cloth.shape:raise ValueError('原选区与独立语义尺寸不符')
 count,labels,stats,_=cv2.connectedComponentsWithStats((a>8).astype('uint8'),connectivity=8)
 if count<2:raise ValueError('原图没有服装选区')
 largest=1+stats[1:,cv2.CC_STAT_AREA].argmax();main=labels==largest;area=int(main.sum())
 support=None
 if area<a.size*.05:
  targets={'upper':(4,),'lower':(5,6,7),'full':(4,7)}[kind];target={'upper':1,'lower':2,'full':3}[kind];components=[]
  for label in range(1,count):
   region=labels==label;n=int(region.sum())
   if n<max(50,round(a.size*.0001)):continue
   human_support=float(np.isin(human[region],targets).mean());cloth_support=float((cloth[region]==target).mean())
   if human_support>=.8 and cloth_support>=.8:components.append({'component':label,'pixels':n,'humanTargetFraction':human_support,'clothTargetFraction':cloth_support})
  supported=sum(row['pixels']for row in components)
  if supported<a.size*.05:raise ValueError('服装主体证据不足')
  support={'method':'separate_dual_parser_supported_garment_components','components':components,'supportedPixels':supported,'requiredSourceFraction':.05,'largestComponentPixels':area,'garmentOwnershipNotYetApproved':True,'maskPixelsChanged':0}

 distance=cv2.distanceTransform((~main).astype('uint8'),cv2.DIST_L2,5)
 targets={'upper':(4,),'lower':(5,6,7),'full':(4,7)}[kind];cloth_target={'upper':1,'lower':2,'full':3}[kind]
 records=[];removed=0
 for label in range(1,count):
  region=labels==label;n=int(region.sum());minimum_distance=float(distance[region].min())
  positive=float(np.isin(human[region],targets).mean());negative=float(np.isin(human[region],(0,9,10,11,12,13,14,15,16,17)).mean())
  no_cloth=float((cloth[region]!=cloth_target).mean());shoes=float(np.isin(human[region],(9,10)).mean())
  # Never blanket-drop small components. Nearby fibres, a target semantic vote,
  # conflicting evidence or substantial detached pieces remain protected.
  far=minimum_distance>=min(mask.size)*.04
  # A one/two-pixel detached fleck can sit near a hem on a boot. Require BOTH
  # parsers to reject it and keep all target-voted or touching fibres. This is
  # only the conservative measurement mask; photograph RGB is never erased.
  near_dual_negative=(n<=2 and minimum_distance>=max(4,min(mask.size)*.005)and no_cloth==1)
  noise=bool(label!=largest and n<=16 and n<=area*.0002 and(far or near_dual_negative)
         and positive==0 and negative>=.9 and(no_cloth>=.9 or shoes>=.9))
  if noise:a[region]=0;removed+=n
  records.append({'area':n,'box':[int(x)for x in stats[label,:4]],'distanceFromMain':round(minimum_distance,3),'humanTargetFraction':positive,'humanNegativeFraction':negative,'clothNonTargetFraction':no_cloth,'shoeFraction':shoes,'removed':noise,'reason':('tiny_far_component_independently_non_target'if far else'one_or_two_detached_pixels_both_parsers_non_target')if noise else'preserved_no_independent_noise_proof'})
 if removed>area*.001:raise ValueError('零散误选超过有界噪点范围，不自动裁决')
 return Image.fromarray(a),{**({'supportedGarmentComponents':support}if support else{}),'version':VERSION,'components':records,'removedPixels':removed,'retainedTargetOrUncertainComponents':sum(not x['removed']for x in records),'manualCoordinates':False,'wholeSmallComponentRemoval':False}

def derive(image,kind,mask=None):
 import image_fidelity,image_composition,garment_auto
 if mask is None:mask,selection=image_fidelity.selection(image,kind)
 else:selection={'suppliedAutomaticMask':True}
 with garment_auto.LOCK:
  human=garment_auto.human_parser().predict(image);cloth=garment_auto.parser().predict(image)
  manifests={'human':copy.deepcopy(garment_auto.human_parser().manifest),'cloth':copy.deepcopy(getattr(garment_auto.parser(),'manifest',{}))}
 cleaned,noise=remove_proven_noise(mask,human,cloth,kind)
 independent=image_composition._garment(image,kind,native_input=True)
 if image.width==image.height:
  from image_main_framing import frame
  output,geometry=frame(image,cleaned,independent['box'],margin_ratio=.03)
 else:
  from source_main_rectangular import frame
  output,geometry=frame(image,cleaned,independent['box'])
 left,top,right,bottom=geometry['sourceBox']
 lower_bound=Image.fromarray((cv2.erode((np.asarray(cleaned)>240).astype('uint8'),np.ones((3,3),'uint8'))*255).astype('uint8'))
 mapped=lower_bound.crop((left,top,right,bottom)).resize(output.size,Image.Resampling.NEAREST)
 # Reconstruct from the exact same photo transform; never touch garment RGB.
 if image.width==image.height:
  assert output.tobytes()==image.crop((left,top,right,bottom)).resize(output.size,Image.Resampling.LANCZOS).tobytes()
 else:
  from source_main_rectangular import reconstruct
  assert output.tobytes()==reconstruct(image,cleaned,geometry).tobytes()
 overlay=image.convert('RGB').copy();tint=Image.new('RGB',image.size,(255,20,120));alpha=cleaned.point(lambda v:round(v*.38));overlay.paste(tint,mask=alpha)
 return output,cleaned,mapped,overlay,{'version':VERSION,'selection':selection,'noise':noise,'independentSourceGarment':independent,'models':manifests,'geometry':geometry,'sourceRgbSha256':hashlib.sha256(image.convert('RGB').tobytes()).hexdigest(),'originalPixelsRetainedByExactCropAndUniformResampling':True,'backgroundReplacement':False,'newImageGenerations':0,'manualRetouch':0,'sourceResolutionLimitation':list(image.size)}
