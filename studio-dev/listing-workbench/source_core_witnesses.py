"""Read-only source-class disagreement witnesses. Never edits a candidate mask."""
import copy,hashlib,json
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
VERSION='source-core-independent-nontarget-witness-v1'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pixel_sha(array):return sha(np.ascontiguousarray(array).tobytes())
def load(receipt):
 import automatic_garment_selection as automatic
 root=Path(receipt['runPath']);last=receipt['attempts'][-1]
 if(receipt.get('accepted')is not False or receipt.get('verified')is not False or receipt.get('maxAttempts')!=2
  or len(receipt.get('attempts',[]))!=2 or last.get('state')!='rejected'
  or last.get('quality',{}).get('issues')!=['independent_cloth_core_not_covered']
  or any(x.get('sourceSubtypeGrounding',{}).get('applied') for x in receipt['attempts'])):raise ValueError('仅处理原两次已完成、唯一衣料核心归属分歧，不重跑未知或其他失败')
 source=Image.open(root/'source.png').convert('RGBA');mask=Image.open(root/'attempt-02/mask.png').convert('L');protection=Image.open(root/'attempt-02/protection.png').convert('L');labels=np.load(root/'local-labels.npz',allow_pickle=False)
 if pixel_sha(np.asarray(source))!=receipt['sourcePixelSha256']:raise ValueError('原片像素改变')
 evidence=automatic._local_evidence(source,receipt['kind'],labels['cloth'],labels['human'],Image.new('L',source.size));evidence,_=automatic._recover_domain(source,evidence,last['points'],protection)
 quality=automatic._quality(mask,source,last['points'],protection,evidence)
 if quality!=last['quality']:raise ValueError('原数值故障不能从原标签、点和原mask精确重放')
 proof={'version':VERSION,'sourcePixelSha256':receipt['sourcePixelSha256'],'maskPngSha256':sha((root/'attempt-02/mask.png').read_bytes()),'protectionPngSha256':sha((root/'attempt-02/protection.png').read_bytes()),'labelsSha256':sha((root/'local-labels.npz').read_bytes()),'originalReceiptSha256':sha((root/'receipt.json').read_bytes()),'originalNumericGate':copy.deepcopy(quality),'originalGlobalPlans':2,'newGlobalPlans':0,'newLocalMasks':0,'originalMaskPixelSha256':pixel_sha(np.asarray(mask))}
 return source,mask,protection,evidence,proof
def build(source,mask,protection,evidence,proof):
 if source.size!=mask.size or mask.size!=protection.size:raise ValueError('原图、原mask及保护区尺寸不符')
 alpha=np.asarray(mask);core=cv2.erode(evidence['primary'].astype('uint8'),np.ones((5,5),'uint8'))>0;core&=np.asarray(protection)==0
 # Disagreement is only a hypothesis. Classification sees the actual source,
 # not a desired gate score. Only EXACT ZERO-mask regions can be protected.
 candidates=core&(alpha==0);count,labels,stats,_=cv2.connectedComponentsWithStats(candidates.astype('uint8'),8)
 ordered=sorted(range(1,count),key=lambda n:(-int(stats[n,cv2.CC_STAT_AREA]),n));ordered=[n for n in ordered if stats[n,cv2.CC_STAT_AREA]>=9]
 if len(ordered)>32:raise ValueError('来源分歧块超过单次完整核实上限，停止而不漏审')
 regions=[];masks={};previews=[];font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',24)
 for ordinal,n in enumerate(ordered,1):
  selected=labels==n;ys,xs=np.nonzero(selected);box=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)];pad=max(60,round(max(box[2]-box[0],box[3]-box[1])*.25));window=[max(0,box[0]-pad),max(0,box[1]-pad),min(source.width,box[2]+pad),min(source.height,box[3]+pad)];identity=f'R{ordinal:02}';masks[identity]=selected
  row={'id':identity,'pixels':int(selected.sum()),'pixelMaskSha256':pixel_sha(selected),'box':box,'contextBox':window,'allCurrentMaskPixelsZero':True};regions.append(row)
  original=source.convert('RGB').crop(window);col=np.asarray(source.convert('RGB')).copy();col[selected]=(col[selected]*.35+np.array([255,0,0])*.65).astype('uint8');marked=Image.fromarray(col).crop(window)
  panel=Image.new('RGB',(600,350),'white');draw=ImageDraw.Draw(panel);draw.text((12,5),identity+' / source and RED attribution hypothesis',font=font,fill='black')
  for i,im in enumerate((original,marked)):
   im.thumbnail((290,300));panel.paste(im,(i*300+(300-im.width)//2,45))
  previews.append(panel)
 montage=Image.new('RGB',(1200,max(1,(len(previews)+1)//2)*350),'#eeeeee')
 for i,panel in enumerate(previews):montage.paste(panel,((i%2)*600,(i//2)*350))
 return {**copy.deepcopy(proof),'regions':regions,'unreviewedSmallDisagreementPixels':int(candidates.sum())-sum(x['pixels']for x in regions),'imagePixelsChanged':0,'maskPixelsChanged':0},masks,montage
def apply_classification(witness,masks,decisions,mask,protection):
 if not isinstance(decisions,dict)or set(decisions)!={'regions'}or not isinstance(decisions['regions'],list):raise ValueError('缺少逐块原片归属核实')
 byid={r['id']:r for r in witness['regions']};seen=set();approved=[];extra=np.zeros(np.asarray(mask).shape,bool)
 for row in decisions['regions']:
  if (not isinstance(row,dict)or set(row)!={'id','classification','nonProductType','evidence'}or row['id']not in byid or row['id']in seen
   or row['classification']not in('garment','non_product','uncertain')or not isinstance(row['evidence'],str)or not row['evidence'].strip()):raise ValueError('归属只能引用原像素块ID，不接收新坐标或缺项')
  seen.add(row['id']);selected=masks[row['id']]
  if(pixel_sha(selected)!=byid[row['id']]['pixelMaskSha256']or selected.shape!=extra.shape or np.any(np.asarray(mask)[selected]!=0)):raise ValueError('归属区域与原零选区像素不一致，不能改动选区')
  if row['classification']=='non_product':
   if row['nonProductType']not in('background','inner_top','other_clothing','skin','hair','accessory'):raise ValueError('非商品类别未知，不排除')
   extra|=selected;approved.append(copy.deepcopy(row))
  elif row['nonProductType']is not None:raise ValueError('不确定或商品衣料必须保持原核心证据')
 if seen!=set(byid):raise ValueError('逐块归属漏审，停止而不按部分结果凑通过')
 if not approved:raise ValueError('没有独立证实的非商品块，不改变核心归属')
 if pixel_sha(np.asarray(mask))!=witness['originalMaskPixelSha256']:raise ValueError('原mask像素变化')
 result=np.maximum(np.asarray(protection),extra.astype('uint8')*255)
 return Image.fromarray(result),{'version':VERSION,'independentlyConfirmedNonProduct':approved,'newProtectedPixels':int((extra&(np.asarray(protection)==0)).sum()),'nonProductProtectionPixelSha256':pixel_sha(extra),'maskPixelsChanged':0,'newGlobalPlans':0,'newLocalMasks':0,'thresholdsChanged':False}
