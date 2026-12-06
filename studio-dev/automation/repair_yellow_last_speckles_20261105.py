"""Remove located dark retouch artifacts and restore the untouched sleeve edge."""
from pathlib import Path
import sqlite3,json,hashlib
import cv2,numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'listing-workbench/data';OUT=ROOT/'outputs/brown-colour-local-quality-20261105'
with sqlite3.connect((DATA/'colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:s=json.loads(c.execute('SELECT body FROM sets WHERE id=?',('007cee33e8044a97918b11bc389efadb',)).fetchone()[0])
i=s['items'][2];assert s['status']=='needs_attention' and i['status']=='needs_revision'
a=np.array(Image.open(DATA/i['image'].lstrip('/')).convert('RGB'))
gray=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY).astype(float)
dark=(cv2.GaussianBlur(gray,(0,0),9)-gray)>13
roi=np.zeros(gray.shape,np.uint8);roi[1160:1440,1680:1850]=1
mask=(dark&roi.astype(bool)).astype(np.uint8)*255
count,labels,stats,_=cv2.connectedComponentsWithStats(mask)
for n in range(1,count):
 if stats[n,cv2.CC_STAT_AREA]<4:mask[labels==n]=0
mask=cv2.dilate(mask,np.ones((3,3),np.uint8));a=cv2.inpaint(a,mask,4,cv2.INPAINT_TELEA)
initial=np.array(Image.open(DATA/'uploads/75c4f1e65c0c4d64bee4caebda916d89.png').convert('RGB'))
hsv=cv2.cvtColor(initial,cv2.COLOR_RGB2HSV);yellow=(hsv[:,:,0]>17)&(hsv[:,:,0]<39)&(hsv[:,:,1]>55)
hsv[yellow,1]=np.rint(hsv[yellow,1].astype(float)*.9).astype(np.uint8)
corrected=cv2.cvtColor(hsv,cv2.COLOR_HSV2RGB);initial[yellow]=corrected[yellow]
alpha=np.clip((np.arange(2048)-1940)/65,0,1)[None,:,None]
a=np.rint(a*(1-alpha)+initial*alpha).astype(np.uint8)
path=OUT/'Yellow03-speckles-fixed.png';Image.fromarray(a).save(path);Image.fromarray(a).resize((900,900)).save(OUT/'Yellow03-speckles-review.jpg');Image.fromarray(mask).save(OUT/'Yellow03-speckles-mask.png')
record={'setId':s['id'],'slot':2,'previousImage':i['image'],'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'note':'Removed isolated dark speckling only inside the explicit right-body region (1680,1160)-(1850,1440); restored the untouched original colour-edit sleeve edge in a feathered 108px strip, retaining the corrected muted hue. No other image changes and no generation.','humanReviewed':False}
(OUT/'yellow-speckles-repair.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8');print('Prepared yellow local correction')
