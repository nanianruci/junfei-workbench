"""Use actual supplier button pixels for two explicitly rejected detail images."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import sqlite3,json,hashlib
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'listing-workbench/data';OUT=ROOT/'outputs/brown-colour-local-quality-20261105'
specs=[('Light Pink','3212b3b0c1b74eca90384086e81f64c6',3,'63e0aa0e319f410db4aa1d8d3dbcf99a.webp',(266,413,291,445),[(1585,1284,31,43),(1610,1753,37,45),(396,1207,9,13),(407,1344,9,12)]),
 ('Yellow','007cee33e8044a97918b11bc389efadb',2,'3e85452a0b2d4a4f818e39a29ffcf191.webp',(381,479,408,510),[(1345,845,29,42),(1375,1120,33,40),(425,1090,24,37),(350,1634,10,15),(357,1752,10,15)])]
records=[]
for color,sid,slot,reference,box,locations in specs:
 with sqlite3.connect((DATA/'colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:s=json.loads(c.execute('SELECT body FROM sets WHERE id=?',(sid,)).fetchone()[0])
 item=s['items'][slot];assert item['status']=='needs_revision'
 # Pink caption/background were repaired locally but have not yet been submitted.
 path=OUT/('Light-Pink04.png') if color=='Light Pink' else DATA/item['image'].lstrip('/')
 result=Image.open(path).convert('RGB');ref=Image.open(DATA/'uploads'/reference).convert('RGB');button=ref.crop(box)
 for x,y,rx,ry in locations:
  patch=button.resize((rx*2,ry*2),Image.Resampling.LANCZOS)
  mask=Image.new('L',patch.size);d=ImageDraw.Draw(mask);d.ellipse((1,1,rx*2-2,ry*2-2),fill=255);mask=mask.filter(ImageFilter.GaussianBlur(.7))
  result.paste(patch,(x-rx,y-ry),mask)
 stem=color.replace(' ','-')+str(slot+1).zfill(2)+'-supplier-buttons';target=OUT/(stem+'.png');result.save(target)
 result.resize((900,900)).save(OUT/(stem+'-review.jpg'))
 records.append({'setId':sid,'slot':slot,'previousImage':item['image'],'path':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
 'note':'Replaced only button faces with actual pixels cropped from this colour\'s supplier photo, retaining the existing button positions and proportions. Source crop '+str(box)+'. '+('Neutralised obsolete caption and restored clean master background pixels.' if color=='Light Pink' else 'Original denim and knit correction retained.'),'buttonSource':'/uploads/'+reference,'buttonCrop':box,'humanReviewed':False})
(OUT/'button-transfers.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'candidates':len(records)},ensure_ascii=False))
