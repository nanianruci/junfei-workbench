"""Restore the locked master's non-product denim pixels in the neck artwork."""
from pathlib import Path
import json,sqlite3,hashlib
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'listing-workbench/data'
with sqlite3.connect((DATA/'colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:
    s=json.loads(c.execute('SELECT body FROM sets WHERE id=?',('3212b3b0c1b74eca90384086e81f64c6',)).fetchone()[0])
item=s['items'][2];assert s['status']=='needs_attention' and item['status']=='needs_revision'
source=Image.open(DATA/item['sourceUpload'].lstrip('/')).convert('RGB');edited=Image.open(DATA/item['image'].lstrip('/')).convert('RGB')
assert source.size==edited.size==(2048,2048)
rgb=np.array(source).astype(float)
regions=Image.new('L',source.size);d=ImageDraw.Draw(regions)
d.rectangle((900,1250,1940,2047),fill=255);d.rectangle((120,1670,580,1960),fill=255)
denim=(rgb[:,:,1]>.85*rgb[:,:,0])&(rgb[:,:,2]>.6*rgb[:,:,0])&(np.array(regions)>0)
mask=Image.fromarray(np.where(denim,255,0).astype('uint8')).filter(ImageFilter.GaussianBlur(.5))
result=Image.composite(source,edited,mask);target=ROOT/'outputs/brown-colour-gallery-20261105';path=target/'Light-Pink03-local-denim-repair.png';result.save(path)
mask.save(target/'Light-Pink03-protected-regions.png')
overlay=Image.blend(source,Image.new('RGB',source.size,'cyan'),.5)
Image.composite(overlay,source,mask).resize((1024,1024)).save(target/'Light-Pink03-protected-regions-review.jpg')
record={'setId':s['id'],'slot':2,'previousImage':item['image'],'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'sourceSha256':item['sourceSha256'],
 'note':'Restored original neutral denim and background pixels within two explicit non-product regions; the locked master itself already contains wavy denim weave. Pink cardigan pixels are excluded by the original-colour mask. Needs fresh QC, no image generation.',
 'status':'local_candidate_not_accepted','humanReviewed':False}
(target/'Light-Pink03-local-repair.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(record,ensure_ascii=False))
