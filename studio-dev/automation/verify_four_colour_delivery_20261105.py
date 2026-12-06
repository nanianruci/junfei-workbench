"""Verify workbench's actual ZIP, 28 image files and all 16 observed child rows."""
from pathlib import Path
import json,zipfile,io,csv,hashlib
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parent.parent;path=ROOT/'outputs/WYJ20261104131157-four-colours-delivery-20261105.zip'
with zipfile.ZipFile(path) as z:
 manifest=json.loads(z.read('WYJ20261104131157/image-manifest.json'));assert not manifest['missing'] and not manifest['excluded'];images=manifest['images']
 assert len(images)==28 and Counter(i['color'] for i in images)==dict.fromkeys(['Brown','Camel','Light Pink','Yellow'],7)
 entries=[]
 for i in images:
  raw=z.read(i['file']);sha=hashlib.sha256(raw).hexdigest()
  with Image.open(io.BytesIO(raw)) as im:assert im.size==(2048,2048)
  if i.get('sha256'):assert i['sha256']==sha
  entries.append({'file':i['file'],'color':i['color'],'slot':i['slot'],'sha256':sha,'dimensions':[2048,2048],'sourceSetId':i.get('setId'),'jobId':i.get('jobId'),'status':i.get('status'),'humanReviewed':False})
 rows=list(csv.DictReader(io.StringIO(z.read('WYJ20261104131157/variants.csv').decode('utf-8-sig'))))
 assert len(rows)==16 and len({r['sku'] for r in rows})==16
 for row in rows:
  own=sorted((i for i in images if i['color']==row['color']),key=lambda i:i['slot'])
  assert row['main_image']==own[0]['file'] and int(row['image_count'])==7 and row['generated_images'].split('|')==[i['file'] for i in own]
  assert row['source_asin']
 result={'accountId':1,'productId':'IMP-US-B0HQ6T361R','parentSku':'WYJ20261104131157','zip':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,'imageCount':28,'variantCount':16,'colors':['Brown','Camel','Light Pink','Yellow'],'images':entries,'variants':rows,'published':False,'humanReviewed':False,'reviewScope':'draft_only'}
with (ROOT/'outputs/brown-four-colour-delivery-verification-20261105.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps({k:result[k] for k in ['imageCount','variantCount','bytes','published']},ensure_ascii=False))
