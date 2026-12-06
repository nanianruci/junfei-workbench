"""Author evidence-backed alternate-variant copy and two local graphic drafts.

No paid service or external submission. This is not a selection-gate bypass.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, html, json, re
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/chizhe-952542058876-50x100'
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def save(name,obj): (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

now=datetime.now(timezone.utc).isoformat()
source='https://detail.1688.com/offer/952542058876.html'
copy={
 'title':'Clear PVC Table Protector, Nominal 50 x 100 cm, 1.5mm Rectangle Desk Pad',
 'highlights':'Clear PVC desk pad, nominal 50 x 100 cm and 1.5mm; supplier notes size variation and shrinkage allowance.',
 'bullets':[
  'CHECK THE NOMINAL SIZE: This clear desk pad is listed as 50 x 100 cm, approximately 19.7 x 39.4 inches. The supplier notes 1-3 cm measurement variation and may leave extra material for shrinkage. It is not a precision-cut fit.',
  'KEEP YOUR TABLETOP VISIBLE: Clear PVC lets the colour and pattern of the surface underneath show through. Enjoy the look of your existing desk or table while adding a separate transparent covering.',
  'CLEAR PVC MATERIAL: This PVC desk mat has a listed thickness of 1.5mm. The supplier notes slight thickness variation. Its transparent finish keeps the surface underneath visible; the stated thickness is nominal.',
  'ROUNDED RECTANGLE: Rounded corners finish the rectangular outline. Choose this nominal 50 x 100 cm version for a measured section of a writing desk or table, allowing for the stated size variation.',
  'FOR YOUR WORK OR DINING SPACE: Use this clear desk pad as a removable covering over a suitably sized surface. Its transparent finish works with the tabletop you already have, making it easy to coordinate with your room.'
 ],
 'description': 'Keep the look of your tabletop visible with a clear PVC table protector. This transparent, rounded rectangle has a nominal size of 50 x 100 cm and a listed thickness of 1.5mm. Use it as a separate covering over a measured section of a desk or table, with the colour and pattern of the surface still visible underneath.\n\nThe long rectangular format suits a defined area of a writing desk, coffee table or dining surface. Rounded corners finish the outline, while the clear material lets the cover coordinate with the furniture you already have.\n\nBefore ordering, measure the length and width of the area you want to cover. The approximate imperial dimensions are 19.7 x 39.4 inches; the stated product dimensions are 50 x 100 cm. The supplier states 1-3 cm measurement variation, slight thickness variation, and extra cut material to allow for temporary shrinkage after unrolling. The amount of extra material is not specified. This version is not a precision-cut fit and is not an exact 20 x 40 inch cover.',
 'terms':'vinyl furniture topper office study workstation plastic sheet transparent rectangular',
 'zh':'透明PVC桌面垫，标称50×100cm、1.5mm，约19.7×39.4英寸，圆角长方形。商家标注1–3cm测量误差、厚度略有误差，裁剪可能为收缩预留余量，具体余量未给出。不是精确20×40英寸，也不是原候选9×25英寸。文案不使用供应商品牌、认证、食品接触、无毒、耐热、防滑或零收缩等未经核实的承诺。'
}
assert len(copy['title'])<=75 and len(copy['highlights'])<=125
assert len(copy['bullets'])==5 and max(map(len,copy['bullets']))<=500
assert len(copy['description'])<=2000 and len(copy['terms'].encode())<=249
counts={k:(list(map(len,v)) if isinstance(v,list) else len(v)) for k,v in copy.items() if k!='zh'}
counts['termsUtf8Bytes']=len(copy['terms'].encode())
supplier=json.loads((ROOT/'automation/data/chizhe-transparent-15mm-public-20261102.json').read_text(encoding='utf-8'))
assert '50x100cm' in supplier['data']['text'] and '1.5mm' in supplier['data']['text']
draft={
 'accountId':1,'productId':'1688-952542058876-CLEAR-15-50X100','createdAt':now,
 'status':'draft_not_selected_not_submitted', 'sourceUrl':source,
 'relatedCandidateId':'IMP-US-B0HKJ1WKT2','matchesOriginalVariant':False,
 'productFacts':{'material':'PVC','finish':'Transparent','dimensionsCm':[50,100],'approximateDimensionsIn':[19.7,39.4],'thicknessMm':1.5,'corners':'Rounded','purchasePriceCnyDisplayed':15.6,'supplierPackageRow':{'lengthCm':90,'widthCm':8,'heightCm':8,'weightG':975,'weightLabel':'重量(g)','grossWeightExplicit':False},'dimensionsNominal':True,'supplierMeasurementVariationCm':[1,3],'supplierShrinkageAllowance':'extra cut material; amount unspecified','thicknessNominal':True},
 'listing':copy,'validation':counts,
 'sources':{'supplierFacts':'automation/data/chizhe-transparent-15mm-public-20261102.json','autocomplete':'keyword-autocomplete.json','competitor':'competitor-B09X6KQP7S.json','supplierTolerance':'detail-image-review.json'},
 'factMap':{'material,finish,dimensions,thickness,corners':{'source':source,'evidence':'透明【母婴级无味1.5mm】圆角; 50x100cm','excludedMarketing':'母婴级/无味 not adopted'},'inchDimensions':{'calculation':'cm / 2.54, rounded to one decimal','approximate':True},'applicationExamples':{'basis':'supplier product title and tabletop material usage; measure-to-fit examples, no universal compatibility claim'}},
 'limitations':['No exact-match selection approval for this different size','Supplier package-table weight not explicitly gross weight','Selling price not set from competitor or old product price','Only source-derived draft graphics; no seven-image production set','No ERP draft created for this variant']
}
save('listing-draft.json',draft)
audit=read('source-manifest.json')
decisions=[('exclude','Unverified certification and performance text'),('exclude','Factory promotional image; not product view'),('exclude','Factory promotional image; not product view'),('exclude','Unverified certificates'),('reference_only','Clear PVC roll; faint partial white marking visible near lower edge on full-size review. Internal material reference only; selected thickness and cut size not proved by photo'),('exclude','Image explicitly labels 0.6mm, not selected 1.5mm'),('exclude','Frosted finish, not selected clear finish')]
audit.update(reviewed=True,reviewedAt=now,reviewer='Codex visual inspection',productionSetComplete=False)
for item,(decision,reason) in zip(audit['images'],decisions):
 assert hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()==item['sha256']
 item.update(decision=decision,reason=reason,visuallyReviewed=True,supplierLicenseObtained=False,rightsBasis='user_default_supplier_use_not_supplier_license')
save('source-image-review.json',audit)
save('video-review.json',{'reviewedAt':now,'contactSheets':['video-1-contact.jpg','video-2-contact.jpg'],'decision':'reference_only','reason':'Supplier video shows clear tabletop material but does not establish the selected 50x100cm,1.5mm variant; contains people, props, performance demonstrations and marketing. Do not export as exact-variant production photos.'})

autocomplete=read('keyword-autocomplete.json')
observed={s['value'] for r in autocomplete['results'] for s in r.get('suggestions',[])}
accepted=['clear table protector','pvc desk mat','clear desk pad','clear desk pad protector','clear desk pad mat','pvc desk mat clear']
assert all(x in observed for x in accepted)
save('keyword-research.json',{'checkedAt':now,'marketplace':'US','basis':'Actual Amazon autocomplete and actual competitor copy; relevance ranking, not measured search volume','keywords':[{'keyword':k,'priority':'primary' if i<3 else 'secondary','source':'keyword-autocomplete.json','monthlySearchVolume':None} for i,k in enumerate(accepted)],'excluded':['competitor brand terms','round / oval / custom cut','4mm','48 x 24 / 20 x 36 / 24 x 36','non-slip / heavy duty without substantiation'],'competitorMatch':{'asin':'B09X6KQP7S','relation':'similar size class, not exact size','competitorSizeCm':[50.8,101.6],'ourSizeCm':[50,100]},'coverage':[{'keyword':k,'title':k.lower() in copy['title'].lower(),'bullets':k.lower() in ' '.join(copy['bullets']).lower(),'description':k.lower() in copy['description'].lower()} for k in accepted],'seasonality':None,'salesEstimate':None})

# Native-resolution photographic reference plus sharp vector specifications.
# These are explicitly auxiliary drafts, never a substitute for a main product photograph.
fontpath='C:/Windows/Fonts/arial.ttf';boldpath='C:/Windows/Fonts/arialbd.ttf'
def font(size,bold=False):return ImageFont.truetype(boldpath if bold else fontpath,size)
ink='#183b41';teal='#087f82';muted='#52676a'
def base(title,sub):
 im=Image.new('RGB',(1600,1600),'#f4f7f6');d=ImageDraw.Draw(im)
 d.text((100,92),title,font=font(64,True),fill=ink)
 d.text((103,185),sub,font=font(32),fill=muted)
 return im,d
graphics=[]
im,d=base('Check the nominal size','Clear PVC table protector | Rounded rectangle')
d.rounded_rectangle((235,450,1365,1015),radius=28,fill='#e0eded',outline='#628e92',width=6)
d.line((235,365,1365,365),fill=teal,width=4)
for x in (235,1365):d.line((x,340,x,390),fill=teal,width=4)
d.text((520,295),'Nominal 100 cm',font=font(46,True),fill=ink)
d.line((165,450,165,1015),fill=teal,width=4)
for y in (450,1015):d.line((140,y,190,y),fill=teal,width=4)
d.text((48,690),'50',font=font(44,True),fill=ink);d.text((43,750),'cm',font=font(32),fill=ink)
d.text((280,1100),'Nominal 50 x 100 cm',font=font(72,True),fill=ink)
d.text((398,1208),'Approx. 19.7 x 39.4 inches',font=font(42),fill=muted)
d.text((170,1315),'Supplier notes 1-3 cm measurement variation.',font=font(38),fill=ink)
d.text((170,1380),'Extra material may be left for shrinkage.',font=font(38),fill=ink)
d.text((170,1445),'Not a precision-cut fit.',font=font(38),fill=ink)
d.text((103,1500),'Size illustration; colour and transparency are schematic.',font=font(25),fill=muted)
dest=OUT/'02-size-guide-draft.png';im.save(dest);graphics.append({'path':str(dest),'role':'size_guide','productionApproved':False,'nativePhotoResolution':None})
im,d=base('Clear finish. Nominal thickness.','Transparent PVC | Nominal thickness: 1.5mm')
photo=Image.open(OUT/'source/supplier-5.webp').convert('RGB');photo.thumbnail((800,800))
im.paste(photo,((1600-photo.width)//2,300))
d.rounded_rectangle((100,1155,1500,1410),radius=25,fill='white')
d.text((155,1198),'1.5mm',font=font(70,True),fill=teal)
d.text((560,1205),'Clear PVC material',font=font(45,True),fill=ink)
d.text((560,1282),'50 x 100 cm | Rounded corners',font=font(35),fill=muted)
d.text((103,1465),'Internal material reference; not a final product image.',font=font(27),fill=muted)
d.text((103,1510),'Photo does not show the selected cut size or verify thickness.',font=font(27),fill=muted)
dest=OUT/'03-material-reference-draft.png';im.save(dest);graphics.append({'path':str(dest),'role':'material_reference','productionApproved':False,'nativePhotoResolution':[800,800],'photoUpscaled':False})
for item in graphics:item['sha256']=hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()
save('graphics-manifest.json',{'createdAt':now,'status':'auxiliary_drafts_not_full_production_set','paidCostCny':0,'mainImageReady':False,'images':graphics,'sourceUrl':source,'rightsBasis':'user_default_supplier_use_not_supplier_license'})

sections=''.join('<h2>'+html.escape(label)+'</h2><p>'+html.escape(copy[key]).replace('\n','<br>')+'</p>' for key,label in [('title','Title'),('highlights','Highlights')])
sections+='<h2>Bullet points</h2><ol>'+''.join('<li>'+html.escape(b)+'</li>' for b in copy['bullets'])+'</ol>'
sections+=''.join('<h2>'+label+'</h2><p>'+html.escape(copy[key]).replace('\n','<br>')+'</p>' for key,label in [('description','Description'),('terms','Backend search terms')])
page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Clear PVC | Listing draft</title><style>body{max-width:1120px;margin:45px auto;padding:0 28px;font:17px/1.7 Arial;color:#183b41;background:#f4f7f6}h1{font-size:38px}h2{font-size:22px;margin-top:32px}.notice{background:#fff3d6;padding:20px;border-radius:12px}.copy{background:white;padding:32px;border-radius:14px;margin-top:25px}.images{display:grid;grid-template-columns:1fr 1fr;gap:20px}img{width:100%;border-radius:12px}li{margin:16px 0}small{color:#52676a}</style><h1>Clear PVC table protector</h1><p>50 x 100 cm · 1.5mm · Clear · Rounded rectangle</p><div class="notice">Working draft for a separate supplier variant. Not the original 9 x 25 inch candidate. Selection, full image production and ERP creation are incomplete.</div><section class="copy">'''+sections+'''</section><h2>Auxiliary graphic drafts</h2><p>Two source-based layouts. No paid generation; no complete seven-image set or final main photo.</p><div class="images"><img src="02-size-guide-draft.png" alt="Size guide draft"><img src="03-material-reference-draft.png" alt="Material reference draft"></div><p><small>Supplier source: '''+html.escape(source)+'''<br>Supplier images used on the user's default basis. No claim of a supplier licence. No competitor imagery used.</small></p></html>'''
(OUT/'review.html').write_text(page,encoding='utf-8')
md='# Clear PVC table protector — working draft\n\n'+ '\n\n'.join([copy['title'],*copy['bullets'],copy['description'],'Backend terms: '+copy['terms']])
(OUT/'listing-en.md').write_text(md,encoding='utf-8')
print(json.dumps({'productId':draft['productId'],'counts':counts,'graphics':len(graphics),'status':draft['status']},ensure_ascii=False))
