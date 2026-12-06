"""Record observed APIMart quote and compile the first Brown cardigan main image."""
from pathlib import Path
import json,sys,hashlib
from decimal import Decimal
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'listing-workbench'))
import ivyea_pipeline
price=json.loads((ROOT/'outputs/apimart-price-20261105.json').read_text(encoding='utf-8'))
section=price['text'].split('GPT-IMAGE-2-EXT')[1].split('GPT-IMAGE-2.5-EXT')[0]
assert '(gpt-image-2)' in section and '2K' in section and '0.15Credits/张\n~$0.015/张' in section
fx=json.loads((ROOT/'outputs/boc-fx-20261105.json').read_text(encoding='utf-8'))
row=next(r for r in fx['text'].splitlines() if r.startswith('美元\t')).split('\t')
assert row[6]=='2026/11/05'
rate=str(Decimal(row[3])/100)
quote={'provider':'APIMart','model':'gpt-image-2','endpoint':'https://api.apimart.ai/v1','size':'1:1','resolution':'2K','quantity':1,
 'currency':'USD','maximumUsd':'0.015','verified':True,'verifiedAt':'2026-11-05','validUntil':'2026-11-05','source':price['url'],
 'sourceEvidence':str(ROOT/'outputs/apimart-price-20261105.json'),'fx':{'currency':'USD/CNY','rate':rate,'rateType':'bank_sell_per_usd','date':'2026-11-05','source':fx['url'],'sourceEvidence':str(ROOT/'outputs/boc-fx-20261105.json')}}
path=ROOT/'listing-workbench/data/image-price-quotes.json'
existing=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'quotes':[]}
if path.exists():
 backup=ROOT/'outputs/apimart-quotes-before-test-20261105.json'
 assert not backup.exists();backup.write_bytes(path.read_bytes())
existing['quotes']=[q for q in existing['quotes'] if not all(q.get(k)==quote[k] for k in ('provider','model','size','resolution','endpoint'))]+[quote]
path.write_text(json.dumps(existing,ensure_ascii=False,indent=2),encoding='utf-8')
source=ROOT/'outputs/cyclic30-A1CL1EHU54VFT9-20261104/collected-images/B0HQ6T361R/supplier-original-004.jpg'
project=json.loads((ROOT/'outputs/codex-tools-image-shot-plan-20261104.json').read_text(encoding='utf-8'))['project'];plan=project['uiPlan']
plan['product_lock']='Image 1 shows the sole sellable product identity: the brown V-neck knitted cardigan. Preserve all visible construction. The ivory underlayer and denim skirt are styling, not included products.'
plan['product_profile']={'category_family':'women V-neck knit cardigans','object_behavior':'soft_goods','product_colours':['deep chocolate brown'],
 'fidelity_anchors':['deep chocolate brown fuzzy-look knit surface','V neckline and ribbed front button band','four dark round buttons in the original positions, partially open lower front','dropped shoulders, relaxed long sleeves and ribbed cuffs and hem','preserve all visible front panel outlines, stitch texture and original garment proportions'],
 'uncertainties':['fiber composition, hidden back construction, precise garment measurements and pocket function are not established by this photograph']}
plan['style'].update(lighting='neutral soft studio light preserving original deep brown knit hue',product_colours=['deep chocolate brown'])
plan['images'][0].update(visual_concept='A clean front-view worn product photograph of the exact brown V-neck knit cardigan on a pure white background.',camera_direction='Keep the original visible front orientation, natural loose drape and hands positioned in the denim lower-garment pockets. Frame from lower face to upper thighs so all cardigan edges, sleeves, neckline and hem remain inside the canvas.',product_treatment='Preserve the four dark buttons and exact visible placket opening, front outlines, knit texture, dropped shoulder shape, ribbed cuffs and hem. Preserve garment hue precisely. Keep the ivory underlayer and denim skirt subdued as styling only. Do not invent extra cardigan pockets or buttons, back views, logos or accessories. Remove background and any added source graphics; add no text.')
request={'productId':'IMP-US-B0HQ6T361R','slot':'Brown-白底主图','model':'gpt-image-2','size':'1:1','resolution':'2K','prompt':ivyea_pipeline.compile_project(project,0),'references':[]}
evidence={'accountId':1,'source':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'project':project,'request':request,'quote':quote,'productionApproved':False}
(ROOT/'outputs/apimart-brown-test-plan-20261105.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'quoteUsd':'0.015','fxRate':rate,'sourceSha256':evidence['sha256'],'promptCharacters':len(request['prompt'])}))
