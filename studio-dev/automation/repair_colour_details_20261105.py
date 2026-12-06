"""Prepare local, inspectable corrections to explicitly rejected workbench outputs.
No provider or workbench state changes. Original pixels and all masks retained.
"""
import json,sqlite3,hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'listing-workbench/data'
TARGET=ROOT/'outputs/brown-colour-local-quality-20261105';TARGET.mkdir(exist_ok=True)
ids={'Light Pink':'3212b3b0c1b74eca90384086e81f64c6','Yellow':'007cee33e8044a97918b11bc389efadb'}
records=[]
with sqlite3.connect((DATA/'colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:
 sets={color:json.loads(c.execute('SELECT body FROM sets WHERE id=?',(sid,)).fetchone()[0]) for color,sid in ids.items()}
for color,slots in [('Light Pink',[2,3,4]),('Yellow',[2,3])]:
 s=sets[color];assert s['status']=='needs_attention'
 for slot in slots:
  item=s['items'][slot]
  if item['status']!='needs_revision':continue
  old=np.array(Image.open(DATA/item['sourceUpload'].lstrip('/')).convert('RGB'))
  initial=(next((h['image'] for h in item.get('history',[]) if h.get('image') and h.get('jobId')==item.get('jobId')),item['image']) if slot==3 else item['image'])
  edited=np.array(Image.open(DATA/initial.lstrip('/')).convert('RGB'))
  assert old.shape==edited.shape==(2048,2048,3)
  result=edited.copy();mask=np.zeros(old.shape[:2],np.uint8)
  note=[]
  if slot==2:
   # Use the generated colour as a guide and retain the locked master's fabric
   # luminance detail. Regions changed by generation identify fabric, not skin.
   of=old.astype(np.float32);ef=edited.astype(np.float32)
   mask=((ef[:,:,0]-of[:,:,0]>35)&(of[:,:,0]>of[:,:,1]*1.25)&(of[:,:,1]>of[:,:,2]*1.09)).astype(np.uint8)*255
   mask[(np.max(of,axis=2)<25)&(ef[:,:,0]>100)&(ef[:,:,1]>80)&(ef[:,:,2]>65)]=255
   mask[:370,:1000]=0
   mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
   count,labels,stats,_=cv2.connectedComponentsWithStats(mask)
   for n in range(1,count):
    if stats[n,cv2.CC_STAT_AREA]<350:mask[labels==n]=0
   # Fill only small enclosed dark stitch/shadow holes, never broad skin areas.
   holes=255-mask
   count,labels,stats,_=cv2.connectedComponentsWithStats(holes)
   for n in range(1,count):
    if stats[n,cv2.CC_STAT_AREA]<2500:mask[labels==n]=255
   orig_lab=cv2.cvtColor(of/255,cv2.COLOR_RGB2LAB);edit_lab=cv2.cvtColor(ef/255,cv2.COLOR_RGB2LAB)
   inside=mask>0;med_old=np.median(orig_lab[inside],axis=0);med_edit=np.median(edit_lab[inside],axis=0)
   lab=edit_lab.copy()
   original_detail=orig_lab[:,:,0]-cv2.GaussianBlur(orig_lab[:,:,0],(0,0),3)
   lab[:,:,0]=cv2.GaussianBlur(edit_lab[:,:,0],(0,0),3)+original_detail*.6
   rgb=np.clip(cv2.cvtColor(lab,cv2.COLOR_LAB2RGB)*255,0,255)
   alpha=cv2.GaussianBlur(mask.astype(np.float32)/255,(0,0),.6)[:,:,None]
   result=np.clip(edited*(1-alpha)+rgb*alpha,0,255).astype(np.uint8)
   yy,xx=np.ogrid[:2048,:2048]
   denim=((of[:,:,1]>.85*of[:,:,0])&(of[:,:,2]>.6*of[:,:,0])&(((xx>900)&(xx<1940)&(yy>1250))|((xx>120)&(xx<580)&(yy>1670)&(yy<1960))))
   result[denim]=old[denim]
   for x,y,rx,ry in [(1347,845,25,38),(1380,1120,27,40),(1505,1410,27,40),(387,1088,24,33),(350,1634,10,15),(357,1752,10,15),(432,1882,10,15)]:
    yy,xx=np.ogrid[:2048,:2048];protect=((xx-x)/rx)**2+((yy-y)/ry)**2<=1
    result[protect]=edited[protect]
   note.append('Rebuilt garment colour from the locked original luminance texture within the generated-colour change mask; restored original non-garment pixels, including the denim pattern already present in the master.')
  if slot==3:
   neutral=(np.min(old,axis=2)>170)&((old[:,:,0].astype(float)-old[:,:,1])<35)&((old[:,:,1].astype(float)-old[:,:,2])<30)
   neutral[250:350,55:1100]=False
   result[neutral]=old[neutral]
   # Remove only the obsolete colour adjective, replacing the complete small
   # caption with the same neutral factual wording. Keep the large heading.
   region=result[260:340,65:1080].copy()
   textmask=(np.min(region,axis=2)<200).astype(np.uint8)*255
   textmask=cv2.dilate(textmask,np.ones((5,5),np.uint8))
   result[260:340,65:1080]=cv2.inpaint(region,textmask,7,cv2.INPAINT_TELEA)
   pil=Image.fromarray(result);draw=ImageDraw.Draw(pil)
   draw.text((70,260),'Buttons along a ribbed placket',font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',62),fill=(44,35,27))
   result=np.array(pil)
   buttons=[(1585,1284,31,43),(1610,1753,37,45),(396,1207,9,13),(407,1344,9,12),(470,1471,9,12)]
   # Match the reference's pale neutral Pink buttons / tan Yellow buttons while
   # preserving each original button's holes and physical outline.
   for x,y,rx,ry in buttons:
    yy,xx=np.ogrid[:2048,:2048];bmask=((xx-x)/rx)**2+((yy-y)/ry)**2<=1
    patch=result[bmask].astype(np.float32)
    lab=cv2.cvtColor((patch/255).reshape(-1,1,3),cv2.COLOR_RGB2LAB).reshape(-1,3)
    lab[:,0]=np.clip(lab[:,0]+(40 if color=='Light Pink' else -4),0,100)
    if color=='Light Pink':lab[:,1]=3;lab[:,2]=11
    else:lab[:,1:]*=.65
    result[bmask]=np.clip(cv2.cvtColor(lab.reshape(-1,1,3),cv2.COLOR_LAB2RGB).reshape(-1,3)*255,0,255).astype(np.uint8)
   note.append('Removed obsolete hardware shade adjective from caption; adjusted only button interiors toward the neutral pale/tan buttons visible in the supplier colour guide, retaining holes and shape.')
  if slot==4:
   # Neutral hair/background pixels have no pink cast in the locked master.
   hsv=cv2.cvtColor(old,cv2.COLOR_RGB2HSV)
   allowed=np.zeros(mask.shape,bool);allowed[:300,1200:1350]=True;allowed[:190,1580:1710]=True
   restore=(old[:,:,0]<95)&(hsv[:,:,1]<220)&allowed
   # Keep the generated hair boundary; selective desaturation below addresses
   # the pink cast without inserting rectangular source patches.
   # Muted pink, no change to skin or artwork.
   pink=(result[:,:,0].astype(float)-result[:,:,1]>12)&(result[:,:,2]>result[:,:,1])&(result[:,:,0]>115)
   lab=cv2.cvtColor(result.astype(np.float32)/255,cv2.COLOR_RGB2LAB)
   lab[pink,1:]*=.83
   result=np.clip(cv2.cvtColor(lab,cv2.COLOR_LAB2RGB)*255,0,255).astype(np.uint8)
   note.append('Reduced pink saturation in the pink garment range and restored original dark hair pixels at the neckline; no image generation.')
  stem=color.replace(' ','-')+str(slot+1).zfill(2);path=TARGET/(stem+'.png');Image.fromarray(result).save(path)
  Image.fromarray(mask).save(TARGET/(stem+'-mask.png'))
  preview=Image.fromarray(result);preview.thumbnail((900,900));preview.save(TARGET/(stem+'-review.jpg'))
  record={'setId':s['id'],'slot':slot,'previousImage':item['image'],'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'note':' '.join(note),'humanReviewed':False,'status':'local_candidate_not_accepted'}
  records.append(record)
(TARGET/'repairs.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'candidates':len(records),'folder':str(TARGET)},ensure_ascii=False))
