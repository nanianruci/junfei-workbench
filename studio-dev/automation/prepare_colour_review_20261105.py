"""Prepare colour references and a content-bound record of actual Codex review."""
from pathlib import Path
import sys, json, uuid, hashlib, io
from urllib.request import urlopen, Request
from PIL import Image
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'listing-workbench'))
import agent_review
inputs=json.loads((ROOT/'outputs/brown-colour-live-inputs-20261105.json').read_text(encoding='utf8'))
p=next(p for p in inputs['state']['products'] if p['id']=='IMP-US-B0HQ6T361R')
assert p['brand']=='KIMEETOL' and len(p['sourceImport']['amazon']['variants'])==16
extra=json.loads((ROOT/'outputs/brown-supplier-extra-20261105/receipts.json').read_text(encoding='utf8'))['images']
url='https://cbu01.alicdn.com/img/ibank/O1CN01Z6g4MHixTII2vHAO_!!2453233572-0-cib.jpg_.webp'
with urlopen(Request(url,headers={'User-Agent':'JunfeiListing/1.0'}),timeout=40) as r: raw=r.read(15*1024*1024+1)
assert len(raw)<=15*1024*1024
im=Image.open(io.BytesIO(raw));assert im.size==(1440,1920)
ext={'WEBP':'.webp','JPEG':'.jpg','PNG':'.png'}[im.format]
name=uuid.uuid4().hex+ext
(ROOT/'listing-workbench/data/uploads'/name).write_bytes(raw)
(ROOT/'outputs/brown-supplier-extra-20261105'/('Camel-supplier-ai-preview'+ext)).write_bytes(raw)
refs=[{'url':'/uploads/9c2185bd3c73497eb57f6cb501daced7.jpg','color':'Brown','english':'Brown','referenceType':'supplier_product_image'},
      {'url':'/uploads/'+name,'color':'Camel','english':'Camel','referenceType':'supplier_ai_preview','sourceImageUrl':url,'sha256':hashlib.sha256(raw).hexdigest()},
      {'url':extra[2]['asset']['url'],'color':'Light Pink','english':'Light Pink','referenceType':'supplier_product_image','sourceImageUrl':extra[2]['src'],'sha256':extra[2]['asset']['sha256']},
      {'url':extra[0]['asset']['url'],'color':'Yellow','english':'Yellow','referenceType':'supplier_product_image','sourceImageUrl':extra[0]['src'],'sha256':extra[0]['asset']['sha256']}]
for ref in refs:ref['sourceUrl']=p['sourceUrl'];ref['rightsBasis']='user_default_supplier_use_not_supplier_license'
p['supplierColorReferences']=refs
p.setdefault('assetColorBindings',{}).update({r['url']:r['color'] for r in refs})
p['imageReferenceSelection']={'primary':refs[0]['url'],'details':[]}
p['erpProductionDraft'].update(status='editing_not_saved',draftId='172581550',colorSizeMapping='outputs/brown-erp-variant-mapping-20261105.json',brownImageBinding='outputs/brown-erp-image-binding-20261105.json')
listing=inputs['state']['copy'][p['id']+'-US']
observations=[
 'White background with source-consistent worn Brown cardigan, V neck, fuzzy knit and ribbed placket. No advertising copy.',
 'Lifestyle image preserves visible V-neck cardigan shape and brown colour. Everyday Layering copy claims no performance.',
 'V-neck image shows open V and ribbed border with source-consistent front-worn construction; no flat-lay invented button count.',
 'Button detail shows dark buttons on ribbed placket; wording does not assert total hidden button count.',
 'Cuff detail shows ribbing; full worn silhouette and same-colour crop, no size measurements.',
 'Textured Knit shows visible knit; current artwork names brown. Recolour must update that colour word only.',
 'Hem image shows ribbing and worn silhouette; no measurements or unsupported material composition.'
]
record={'version':1,'accountId':1,'scope':'draft_only','reviewerType':'agent','reviewer':'Codex source and seven-image visual comparison','reviewedAt':datetime.now(timezone.utc).isoformat(),
 'evidence':[str(ROOT/'outputs/brown-gallery-20261105/revision-contact-sheet.jpg'),str(ROOT/'outputs/brown-selected-gallery-20261105.json'),str(ROOT/'outputs/brown-supplier-live-attributes-20261105.json')],
 'copy':{'sha256':agent_review.digest(listing),'checks':dict.fromkeys(agent_review.COPY_CHECKS,True),'observations':'Visible features only; no unsupported fibre percentage, hidden button count, measurements or reviews.'},
 'images':[{'slot':i,'jobId':r['jobId'],'imageIndex':r['imageIndex'],'sourceSha256':r['sha256'],'checks':dict.fromkeys(agent_review.IMAGE_CHECKS,True),'observations':observations[i]} for i,r in enumerate(p['generatedGallerySelection']['items'])],
 'limitations':['Draft review only, not human approval or authorization to publish incomplete products.','Supplier Camel SKU preview is marked AI generated; used as colour guide only, not as physical photo.','Other colours have no finished generated set yet.']}
record['productSha256']=agent_review.product_digest(p);p['agentDraftReview']=record
out={'revision':inputs['revision'],'productId':p['id'],'product':p,'references':refs,'review':record}
(ROOT/'outputs/brown-colour-review-prepared-20261105.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'productId':p['id'],'referenceColors':[r['color'] for r in refs],'reviewScope':record['scope'],'images':len(record['images'])}))
