"""Choose the target subtype from saved, source-bound model points, never an agent mask."""
import hashlib
import cv2
import numpy as np
VERSION='source-point-subtype-disambiguation-v1'

def rebind(source,evidence,plan):
 primary,audit=propose(evidence,plan)
 if primary is None:return evidence,audit
 import automatic_garment_selection as s
 value=s._local_evidence(source,evidence['kind'],evidence['cloth'],evidence['human'],None,primary_override=primary)
 # Target ownership changes; original model labels and hard protection do not.
 value['protected']=evidence['protected'].copy();value['other']=evidence['other'].copy()
 from PIL import Image
 value['coarse']=Image.fromarray((primary&~value['protected']).astype('uint8')*255)
 return value,audit

def propose(evidence,plan):
 audit={'version':VERSION,'applied':False,'certifiesSelection':False,'newCoordinatesAdded':0,'qualityThresholdsChanged':False}
 if evidence['kind']!='upper':return None,audit
 if not isinstance(plan,dict):raise ValueError('商品类别归属须使用原完整模型计划')
 import automatic_garment_selection as s
 cloth,human=evidence['cloth'],evidence['human'];size=(cloth.shape[1],cloth.shape[0]);positive=[];negative=[]
 for row in plan.get('foreground',[]):
  if not isinstance(row,dict)or not s._evidence(row):raise ValueError('Subtype grounding needs original evidenced points')
  x,y=s._point(row['point'],size);box=(slice(max(0,y-2),y+3),slice(max(0,x-2),x+3))
  if evidence['protected'][y,x]or not evidence['opaqueSource'][y,x]or np.isin(human[box],[4,7]).mean()<.6:continue
  votes=[label for label in(1,3)if(cloth[box]==label).mean()>=.6]
  if len(votes)==1:positive.append(votes[0])
 for row in plan.get('background',[]):
  if not isinstance(row,dict)or not s._evidence(row):raise ValueError('Subtype exclusion needs original evidenced points')
  if row.get('kind')!='other_garment':continue
  x,y=s._point(row['point'],size);box=(slice(max(0,y-2),y+3),slice(max(0,x-2),x+3))
  if(cloth[box]==1).mean()>=.6 and(human[box]==4).mean()>=.6:negative.append(1)
 audit.update(positiveVotes={str(k):positive.count(k)for k in(1,3)},ordinarySubtypeOtherGarmentWitnesses=len(negative))
 if len(positive)<4 or positive.count(3)/len(positive)<.8 or len(negative)<2:return None,audit
 # Select a parser subtype from independent point agreement, then retain its
 # native source extent. As in the original requested-kind path, the human
 # parser may misname a hanging hem; original hard protection still applies.
 primary=(cloth==3)&evidence['opaqueSource']
 core=cv2.erode(primary.astype('uint8'),np.ones((5,5),'uint8'))>0
 if core.sum()<max(50,primary.size*.001):return None,audit
 audit.update(applied=True,targetParserSubtype=3,productKindUnchanged='upper',primaryPixels=int(primary.sum()),originalPrimaryPixels=int(evidence['primary'].sum()),primaryPixelSha256=hashlib.sha256(primary.astype('uint8').tobytes()).hexdigest(),originalHardProtectionUnchanged=True,originalModelLabelsUnchanged=True)
 return primary,audit

def other_instance(evidence,plan,review):
 """Protect a distinct parsed inner garment with plan AND independent-review ownership."""
 from PIL import Image
 import automatic_garment_selection as s
 empty=Image.new('L',(evidence['cloth'].shape[1],evidence['cloth'].shape[0]));audit={'method':'grounded_other_subtype_dual_parser_component','certifiesSelection':False,'acceptedComponents':[],'newCoordinatesAdded':0}
 if not review or review.get('accepted')is not False:return empty,audit
 primary,binding=propose(evidence,plan)
 if primary is None:return empty,audit
 shape=evidence['cloth'].shape;size=(shape[1],shape[0]);domain=(evidence['cloth']==1)&(evidence['human']==4)&evidence['opaqueSource'];n,labels=cv2.connectedComponents(domain.astype('uint8'))
 positive=[s._point(v['point'],size)for v in plan.get('foreground',[])if s._evidence(v)]
 negatives=[s._point(v['point'],size)for v in plan.get('background',[])if v.get('kind')=='other_garment'and s._evidence(v)]
 witnesses=[s._point(v['point'],size)for v in review.get('leaks',[])if v.get('kind')=='other_garment'and s._evidence(v)]
 mask=np.zeros(shape,bool)
 for label in range(1,n):
  raw=labels==label;seeds=[p for p in negatives if raw[p[1],p[0]]];proofs=[p for p in witnesses if raw[p[1],p[0]]]
  if len(seeds)<2 or not proofs or any(raw[y,x]for x,y in positive):continue
  interior=cv2.erode(raw.astype('uint8'),np.ones((3,3),'uint8'))>0
  if not any(interior[y,x]for x,y in seeds)or not interior.any():continue
  mask|=interior;audit['acceptedComponents'].append({'component':label,'originalPlanNegativeWitnesses':len(seeds),'independentReviewWitnesses':len(proofs),'protectedPixels':int(interior.sum()),'containsTargetForeground':False})
 audit['protectedPixels']=int(mask.sum());return Image.fromarray(mask.astype('uint8')*255),audit
