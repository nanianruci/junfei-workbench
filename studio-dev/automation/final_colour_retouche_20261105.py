"""Correct two concrete remaining defects; no generation or review mutation."""
import sqlite3,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,cv2
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'listing-workbench/data';OUT=ROOT/'outputs/brown-colour-local-quality-20261105'
records=[]
for color,sid,slot in [('Light Pink','3212b3b0c1b74eca90384086e81f64c6',3),('Yellow','007cee33e8044a97918b11bc389efadb',2)]:
 with sqlite3.connect((DATA/'colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:s=json.loads(c.execute('SELECT body FROM sets WHERE id=?',(sid,)).fetchone()[0])
 item=s['items'][slot];assert s['status']=='needs_attention' and item['status']=='needs_revision'
 im=Image.open(DATA/item['image'].lstrip('/')).convert('RGB');a=np.array(im)
 if color=='Light Pink':
  original=Image.open(DATA/'uploads/de04319135c94137a9bae113b5008783.png').convert('RGB')
  im.paste(original.crop((451,1445,493,1498)),(451,1445));a=np.array(im)
  # Reconstruct the simple background plane from adjacent clean pixels. This
  # removes the entire old caption imprint instead of blurring its letter edges.
  y,x=np.mgrid[220:380,55:1100];pixels=a[220:380,55:1100]
  clean=(np.min(pixels,axis=2)>190)&(np.max(pixels,axis=2)-np.min(pixels,axis=2)<55)
  xx=x/2048;yy=y/2048;terms=np.stack([np.ones_like(xx),xx,yy,xx*xx,yy*yy,xx*yy],axis=-1)
  coeff=np.linalg.lstsq(terms[clean],pixels[clean].astype(float),rcond=None)[0]
  plane=np.clip(terms@coeff,0,255).astype(np.uint8)
  a[250:350,55:1100]=plane[30:130]
  im=Image.fromarray(a);draw=ImageDraw.Draw(im)
  draw.text((70,260),'Buttons along a ribbed placket',font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',62),fill=(44,35,27))
  note='Reconstructed only the plain caption background from adjacent clean background pixels and re-rendered the same neutral caption; restored the original open buttonhole pixels in the inset, removing the prior flat white retouch. Actual supplier button faces retained.'
 else:
  hsv=cv2.cvtColor(a,cv2.COLOR_RGB2HSV)
  mask=np.array(Image.open(OUT/'Yellow03-mask.png'))>0
  selected=mask&(hsv[:,:,0]>17)&(hsv[:,:,0]<39)&(hsv[:,:,1]>55)
  hsv[selected,1]=np.rint(hsv[selected,1].astype(float)*.9).astype(np.uint8)
  changed=cv2.cvtColor(hsv,cv2.COLOR_HSV2RGB);a[selected]=changed[selected];im=Image.fromarray(a)
  note='Reduced saturation by 10% only within the existing yellow garment mask and yellow hue range, matching the muted mustard reference; left actual supplier button faces, skin, text and denim unchanged.'
 stem=color.replace(' ','-')+str(slot+1).zfill(2)+'-final';path=OUT/(stem+'.png');im.save(path);im.resize((900,900)).save(OUT/(stem+'-review.jpg'))
 records.append({'setId':sid,'slot':slot,'previousImage':item['image'],'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'note':note,'humanReviewed':False})
(OUT/'final-retouches.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8');print('Prepared 2 local corrections')
