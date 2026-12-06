"""Prepare the seven visually inspected Brown draft images for ERP upload."""
import json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'listing-workbench'))
import generated_gallery
selection=json.loads((ROOT/'outputs/brown-selected-gallery-20261105.json').read_text(encoding='utf8'))
target=ROOT/'outputs/brown-erp-media-20261105';target.mkdir(exist_ok=True)
receipt=target/'assets.json'
if receipt.exists():raise SystemExit('Existing delivery: reconcile, do not rebuild blindly')
assets=[]
for i,item in enumerate(selection['items']):
    path=ROOT/'listing-workbench/data'/item['localUrl'].lstrip('/')
    raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==item['sha256']
    delivered,info=generated_gallery.prepare_delivery(raw)
    ext={ 'image/png':'.png','image/jpeg':'.jpg','image/webp':'.webp'}[info['mime']]
    output=target/('Brown'+str(i+1).zfill(2)+ext)
    with output.open('xb') as f:f.write(delivered)
    assets.append({'path':str(output),'sha256':info['sha256'],'width':info['dimensions'][0],'height':info['dimensions'][1],
      'purpose':'reviewed_product_image','reviewed':True,'reviewerType':'agent','reviewScope':'draft_only',
      'rightsBasis':'user_default_supplier_use_not_supplier_license','sourceUrl':'https://detail.1688.com/offer/1071423095677.html','noUnauthorizedMarks':True,
      'evidence':'Codex visual inspection of source plus seven selected outputs: outputs/brown-gallery-20261105/revision-contact-sheet.jpg. Brown appearance, visible front construction and artwork copy checked. Human approval and publication approval not granted.',
      'sourceJobId':item['jobId'],'sourceSha256':item['sha256'],'delivery':info})
with receipt.open('x',encoding='utf8') as f:json.dump({'accountId':1,'productId':selection['productId'],'assets':assets,'productionApproved':False},f,ensure_ascii=False,indent=2)
print(json.dumps({'images':len(assets),'allUnder5MB':all(Path(a['path']).stat().st_size<5*1024*1024 for a in assets),'manifest':str(receipt)},ensure_ascii=False))
