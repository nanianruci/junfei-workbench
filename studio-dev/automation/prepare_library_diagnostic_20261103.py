"""Prepare a local review package; no browser, bindings, uploads or save calls."""
import hashlib
import json
from pathlib import Path
import zipfile
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
TASK = '4e3684d3e4cc43bdbac2ce2f4b64bb74'
folder = DATA / 'agent-results' / TASK
plan_path = folder / 'junfei-preflight/products.json'
plan = json.loads(plan_path.read_text(encoding='utf-8'))[0]
old_path = ROOT / 'automation/data/ego-library-draft-executions/1-WYJ20261102142256.json'
old_raw = old_path.read_bytes()
old = json.loads(old_raw)
assert plan['parentSku'] == old['sku'] and old['attemptNumber'] == 2
assert old['status'] == 'library_save_rejected_reconciled_attempt_limit'
assert plan['store'] == old['targetStore'] and plan['marketplace'] == 'US'
request = dict(old['request'])
request.update(title=plan['title'], description=plan['description'], bullets=plan['bullets'],
               terms=plan['searchTerms'], notes='产品库草稿；基础情景估价；未加入店铺、未发布')
request['evidence'] = {key: f'Account 1; original task {TASK}; current exported plan {plan_path}'
                       for key in ('sourceUrl', 'title', 'description', 'bullets', 'terms')}
variants = [{key: v[key] for key in ('sku','color','size','price')} for v in plan['variants']]
request['commerce'] = {'currency':'USD','price':variants[0]['price'],'variants':variants,
    'evidence':{'price':'Current quote-based plan; draft_estimate_only, not final live price',
                'variants':f'Original task {TASK}; unchanged exported child SKU'}}
assets, bindings, seen = [], [], {}
with zipfile.ZipFile(folder / 'delivery.zip') as archive:
    for variant in plan['variants']:
        indices = []
        for name in [variant['mainImage'], *variant['images']]:
            path = folder / 'junfei-preflight' / name
            raw = path.read_bytes()
            assert raw == archive.read(name)
            sha = hashlib.sha256(raw).hexdigest()
            if sha not in seen:
                with Image.open(path) as image:
                    width, height = image.size
                    image.verify()
                assert min(width,height) >= 1600 and len(raw) < 5*1024*1024
                seen[sha] = len(assets)
                assets.append(dict(path=str(path),sha256=sha,width=width,height=height,
                    purpose='reviewed_product_image',reviewed=True,reviewerType='agent',reviewScope='draft_only',
                    rightsBasis='user_default_supplier_use_not_supplier_license',
                    sourceUrl=plan['sourceUrl'],noUnauthorizedMarks=True,
                    evidence=f'Original task {TASK} image review/export; exact delivery ZIP bytes'))
            indices.append(seen[sha])
        bindings.append({'sku':variant['sku'],'indices':indices})
result = {'scope':'offline_diagnostic_only_not_authorized_for_retry',
          'originalTaskId':TASK,'previousLedgerSha256':hashlib.sha256(old_raw).hexdigest(),
          'previousAttemptCount':2,'backend422Cause':'unknown',
          'candidate':{'request':request,'assets':assets,'bindings':bindings},
          'pricingBasis':plan['pricingBasis'],
          'changes':{'price':{'before':'','proposed':request['commerce']['price']},
                     'images':{'before':0,'proposed':len(assets)},
                     'variants':{'before':'not filled','proposed':variants}},
          'erpUploads':0,'erpSaves':0,'published':False}
assert old_path.read_bytes() == old_raw
target = ROOT / 'automation/data/library-diagnostic-candidate-20261103.json'
target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'path':str(target),'images':len(assets),'sku':old['sku'],'price':variants[0]['price']}))
