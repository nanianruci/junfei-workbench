"""Prepare only; applying requires fresh account state and browser control."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
rows=json.loads((OUT/'supplier-original-download-receipts.json').read_text(encoding='utf-8'))
review=json.loads((OUT/'supplier-original-visual-review.json').read_text(encoding='utf-8'))
assert review['allMatchObservedThumbnailComposition'] and review['originalAssetCount']==len(rows)
patches=[]
for asin in sorted({r['asin'] for r in rows}):
    assets=[r for r in rows if r['asin']==asin]
    assert all(r['status']=='downloaded_pending_visual_match' for r in assets)
    patches.append({'productId':'IMP-US-'+asin,'supplierOriginals':[
        {**r,'visualMatch':'matched_observed_thumbnail','productionApproved':False,
         'source':'supplier','saved':True,'filename':Path(r['path']).name,
         'url':r['resolvedOriginalUrl'],'scope':'supplier_reference_original_pending_production_qa'} for r in assets],
        'review':review['products'][asin]})
(OUT/'supplier-original-library-patch.json').write_text(json.dumps({'accountId':1,'applied':False,'products':patches},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'productCount':len(patches),'assetCount':len(rows),'applied':False}))
