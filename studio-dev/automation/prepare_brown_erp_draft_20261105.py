"""Prepare a brand-confirmed incomplete ERP draft; no browser submission here."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
snapshot=json.loads((ROOT/'outputs/production-three-latest-20261105.json').read_text(encoding='utf8'))
p=next(p for p in snapshot['products'] if p['id']=='IMP-US-B0HQ6T361R')
copy=snapshot['copy'][p['id']+'-US']
colors=p['sourceImport']['amazon']['variationDimensions']['colors']
aliases={'Small':'S','Medium':'M','Large':'L','X-Large':'XL'}
variants=[]
for v in p['sourceImport']['amazon']['variants']:
    size=aliases[v['size_name']]
    variants.append({'sku':p['sku']+'-C'+str(colors.index(v['color_name'])+1).zfill(2)+'-'+size,'color':v['color_name'],'size':size,'price':'32.99'})
assert len(variants)==16 and len({v['sku'] for v in variants})==16
brand_evidence='2026-11-05 user confirmed KIMEETOL will be used on the goods or packaging; target shop 示例简称护照4-美国 actual sync: outputs/erp-brand-sync-20261105.json. Applies to these three product IDs only.'
request={'accountId':1,'productId':p['id'],'store':'示例简称护照4-美国','marketplace':'US','mode':'library_draft',
 'sourceUrl':p['sourceUrl'],'sku':p['sku'],'brand':'KIMEETOL','manufacturer':'KIMEETOL',
 **{k:copy[k] for k in ['title','description','terms']},'bullets':copy['bullets'].splitlines(),
 'notes':'未完成草稿：缺其他颜色成图、物流最终复核及ERP允许销售；不可发布。',
 'evidence':{**{k:'Account 1 current evidence-grounded copy and actual source observations: outputs/production-three-latest-20261105.json' for k in ['sourceUrl','title','description','bullets','terms']},'brand':brand_evidence,'manufacturer':brand_evidence},
 'commerce':{'currency':'USD','price':'32.99','variants':variants,'evidence':{
 'price':'Draft estimate only: current product pricingEstimate and authorized formula; actual channel eligibility and fees require confirmation before publication.',
 'variants':'All 16 observed Amazon child ASINs in sourceImport.amazon.variants; size aliases Small=S, Medium=M, Large=L, X-Large=XL. No supplier availability claim.'}}}
target=ROOT/'outputs/brown-erp-library-request-20261105.json'
with target.open('x',encoding='utf8') as f:json.dump(request,f,ensure_ascii=False,indent=2)
auth={'accountId':1,'productIds':[q['id'] for q in snapshot['products']],'store':'示例简称护照4-美国','marketplace':'US','brand':'KIMEETOL','userStatement':'使用 KIMEETOL，商品或包装会使用该品牌','shopSyncEvidence':str(ROOT/'outputs/erp-brand-sync-20261105.json'),'scope':'current_three_products','confirmedAt':'2026-11-05'}
with (ROOT/'outputs/brand-authorization-three-20261105.json').open('x',encoding='utf8') as f:json.dump(auth,f,ensure_ascii=False,indent=2)
print(json.dumps({'request':str(target),'variants':len(variants),'brand':request['brand'],'published':False},ensure_ascii=False))
