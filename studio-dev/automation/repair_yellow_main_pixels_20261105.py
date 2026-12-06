"""Restore only observed non-product pixels from the locked Brown master."""
from pathlib import Path
import json,sqlite3,hashlib
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'listing-workbench/data'
with sqlite3.connect((DATA/'colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:
    s=json.loads(c.execute('SELECT body FROM sets WHERE id=?',('007cee33e8044a97918b11bc389efadb',)).fetchone()[0])
item=s['items'][0]
assert s['status']=='needs_attention' and item['status']=='needs_revision'
source=Image.open(DATA/item['sourceUpload'].lstrip('/')).convert('RGB')
edited=Image.open(DATA/item['image'].lstrip('/')).convert('RGB')
assert source.size==edited.size==(2048,2048)
rgb=np.array(source)
mask=Image.fromarray(np.where(np.min(rgb,axis=2)>245,255,0).astype('uint8'))
d=ImageDraw.Draw(mask);d.rectangle((0,0,2047,160),fill=255)
# Interior skin and lace only. The cardigan V border is deliberately excluded.
d.polygon([(780,170),(1060,170),(1080,255),(1070,332),(1040,424),(1010,515),(974,610),(934,700),(915,736),(879,685),(850,627),(808,570),(778,514),(755,445),(744,375),(747,300),(765,235)],fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(.7))
result=Image.composite(source,edited,mask)
target=ROOT/'outputs/brown-colour-gallery-20261105';target.mkdir(exist_ok=True)
path=target/'Yellow01-local-edge-repair.png'
result.save(path)
mask.save(target/'Yellow01-protected-regions.png')
overlay=Image.blend(source,Image.new('RGB',source.size,'cyan'),.5)
Image.composite(overlay,source,mask).resize((1024,1024)).save(target/'Yellow01-protected-regions-review.jpg')
record={'setId':s['id'],'slot':0,'previousImage':item['image'],'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
 'sourceSha256':item['sourceSha256'],'note':'Restored original pure-white background and interior skin/lace pixels using an explicit protected-region mask. Yellow cardigan pixels retained. Needs fresh visual QC; no image-generation call.',
 'mask':str(target/'Yellow01-protected-regions.png'),'status':'local_candidate_not_accepted','humanReviewed':False}
(target/'Yellow01-local-repair.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(record,ensure_ascii=False))
