"""Freeze a completed, visually inspected colour set for guarded ERP upload."""
from pathlib import Path
import json,sys,sqlite3,hashlib,argparse
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT/'listing-workbench'))
import generated_gallery,colour_master
parser=argparse.ArgumentParser();parser.add_argument('--color',required=True,choices=['Camel','Light Pink','Yellow']);args=parser.parse_args()
expected={'Camel':'089b8f687dfb409c80112d40b3b425ba','Light Pink':'3212b3b0c1b74eca90384086e81f64c6','Yellow':'007cee33e8044a97918b11bc389efadb'}
data=ROOT/'listing-workbench/data'
with sqlite3.connect((data/'colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:
    s=json.loads(c.execute('SELECT body FROM sets WHERE id=?',(expected[args.color],)).fetchone()[0])
p=json.loads((ROOT/'outputs/brown-colour-review-prepared-20261105.json').read_text(encoding='utf8'))['product']
assert s['productId']==p['id'] and s['masterId']==colour_master.selection_id(p) and s['color']==args.color
assert s['status']=='awaiting_manual' and len(s['items'])==7 and sorted(i['slot'] for i in s['items'])==list(range(7))
target=ROOT/'outputs/brown-colour-erp-media-20261105';target.mkdir(exist_ok=True)
receipt=target/(args.color.replace(' ','-')+'-assets.json')
if receipt.exists():raise SystemExit('Prepared media already exists; reconcile instead of overwrite')
assets=[]
for item in sorted(s['items'],key=lambda i:i['slot']):
    assert item['status']=='awaiting_manual' and item['qc']['pass'] is True and item['qc']['issues']==[]
    assert item['image'].startswith('/uploads/')
    source=data/item['image'].lstrip('/');raw=source.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    delivery,info=generated_gallery.prepare_delivery(raw)
    ext={'image/png':'.png','image/jpeg':'.jpg','image/webp':'.webp'}[info['mime']]
    name=args.color.replace(' ','-')+str(item['slot']+1).zfill(2)
    original=ROOT/'outputs/brown-colour-gallery-20261105'/(name+source.suffix)
    if original.exists():assert original.read_bytes()==raw
    else:original.write_bytes(raw)
    path=target/(name+ext)
    with path.open('xb') as stream:stream.write(delivery)
    assets.append({'path':str(path),'sha256':info['sha256'],'width':info['dimensions'][0],'height':info['dimensions'][1],
      'purpose':'reviewed_product_image','reviewed':True,'reviewerType':'agent','reviewScope':'draft_only','color':args.color,'slot':item['slot'],
      'rightsBasis':'user_default_supplier_use_not_supplier_license','sourceUrl':p['sourceUrl'],'noUnauthorizedMarks':True,
      'evidence':'Codex source and colour-contact-sheet inspection; shape, garment colour and short neutral artwork checked. No human or publication approval.',
      'sourceSetId':s['id'],'sourceJobId':item.get('jobId'),'sourceImage':item['image'],'sourceSha256':sha,'delivery':info,'qc':item['qc'],
      'referenceWarnings':s.get('referenceWarnings',[]),'localCorrection':item.get('localCorrection')})
with receipt.open('x',encoding='utf8') as stream:json.dump({'accountId':1,'productId':p['id'],'draftId':'172581550','color':args.color,'assets':assets,'productionApproved':False},stream,ensure_ascii=False,indent=2)
print(json.dumps({'color':args.color,'images':len(assets),'manifest':str(receipt)},ensure_ascii=False))
