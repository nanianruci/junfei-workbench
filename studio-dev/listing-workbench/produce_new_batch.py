"""Resume-safe local listing and image planning; never submits image renders."""
import json
import sqlite3
import time
import sys
from pathlib import Path
import provider
import visual_studio

ROOT = Path('data/batch-20261030')

def save_product(product, listing):
    with sqlite3.connect('data/studio.sqlite3', timeout=30) as db:
        db.execute('BEGIN IMMEDIATE')
        revision, body = db.execute('SELECT revision,body FROM workspace WHERE id=1').fetchone()
        state = json.loads(body)
        current = next(p for p in state['products'] if p['id'] == product['id'])
        for key in ('material','dimensions','packageDimensions','packageWeight','productWeight','packageContents','sizeNames','copyNotes','competitorResearch'):
            if key in product:
                current[key] = product[key]
        state.setdefault('copy', {})[product['id']+'-US'] = listing
        db.execute('UPDATE workspace SET revision=?,body=? WHERE id=1', (revision+1,json.dumps(state,ensure_ascii=False)))

for evidence_path in sorted(ROOT.glob('supplier-*.json')):
    if evidence_path.stem.startswith('supplier-candidate-'):
        continue
    facts = json.loads(evidence_path.read_text(encoding='utf-8'))
    asin = facts.get('asin') or facts['referenceAsin']
    if len(sys.argv)>1 and asin not in sys.argv[1:]:
        continue
    keyword_path = ROOT / ('keywords-'+asin+'.json')
    if not keyword_path.exists():
        continue
    with sqlite3.connect('data/studio.sqlite3') as db:
        state = json.loads(db.execute('SELECT body FROM workspace WHERE id=1').fetchone()[0])
    product = next((p for p in state['products'] if p['id']=='IMP-US-'+asin),None)
    if not product:
        continue
    attrs = facts.get('attributes',{})
    product['material'] = facts.get('material') or attrs.get('material','')
    product['competitorResearch'] = {'US': json.loads(keyword_path.read_text(encoding='utf-8'))}
    sizes = facts.get('sizes') or list(facts.get('sizePricesCny',{}))
    if sizes:
        product['sizeNames'] = ','.join(sizes)
    if facts.get('productDimensionsCm'):
        product['dimensions'] = ' x '.join(map(str,facts['productDimensionsCm']))+' cm'
    package = facts.get('packageCm') or attrs.get('packagingCm')
    if package:
        product['packageDimensions'] = ' x '.join(map(str,package))+' cm'
    if facts.get('productWeightG'):
        product['productWeight'] = str(facts['productWeightG'])+' g'
    weight = facts.get('packageWeightG') or attrs.get('packageWeightG')
    if weight:
        product['packageWeight'] = str(weight)+' g'
    product['copyNotes'] = '仅使用货源事实。竞品尺寸、套装数量、功能不得照抄。不同花型不得描述成纯色。包装尺寸不是产品尺寸。待核实事项：'+json.dumps(facts.get('holds') or facts.get('notes'),ensure_ascii=False)
    listing_path = ROOT / ('listing-'+asin+'.json')
    try:
        if listing_path.exists():
            listing = json.loads(listing_path.read_text(encoding='utf-8'))
        else:
            print('LISTING',asin,flush=True)
            listing = provider.generate_listing(product,'US')
            listing_path.write_text(json.dumps(listing,ensure_ascii=False,indent=2),encoding='utf-8')
        listing = listing.get('copy', listing)
        if not all(isinstance(listing.get(k), str) and listing[k].strip() for k in ('title','bullets','description','terms')):
            raise ValueError('Listing fields incomplete')
        save_product(product,listing)
        print('ACTIVE_LISTING_SAVED',asin,flush=True)
        refs = facts.get('referenceImages') or facts.get('images',[])
        plan_path = ROOT / ('plan-'+asin+'.json')
        marker=ROOT/'visual-service-unavailable.json'
        vision_ready=not marker.exists() or json.loads(marker.read_text(encoding='utf-8')).get('status')=='recovered_verified'
        if refs and not plan_path.exists() and vision_ready:
            print('PLAN',asin,flush=True)
            plan = visual_studio.plan({'references':refs[:1],'count':5,'deliverable':'gallery','language':'en',
                'brief':'先分析实物，再策划有明确卖点的一套母版。每张回答不同购买问题；优先真实素材排版。不同印花只使用对应实物照片，不换成虚构颜色。资料不足就标记blocked，不虚构结构、性能、尺寸或配件。主图白底无文字。'},product,listing)
            plan_path.write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
            print('PLAN_SAVED',asin,flush=True)
    except Exception as error:
        # No automatic retry after ambiguous external calls.
        print('FAILED',asin,type(error).__name__,str(error)[:220],flush=True)
