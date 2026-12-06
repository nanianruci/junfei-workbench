"""Record this batch's real storefront observations without qualifying products."""
import csv
import hashlib
import json
from pathlib import Path
import re
from pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/fission30-20261104'
config = json.loads((ROOT/'automation/config.json').read_text(encoding='utf-8'))
ledger = list(csv.DictReader((ROOT/'outputs/fbm-selected-products.csv').open(encoding='utf-8-sig')))
excluded = {row['asin'] for row in ledger if row['marketplace']=='US'}
existing = json.loads((OUT/'existing-account1-products.json').read_text(encoding='utf-8'))
excluded.update(match.group(0) for row in existing['products'] if (match:=re.search(r'B[A-Z0-9]{9}',row['id'])))
pool = {}
for path in sorted(OUT.glob('store-*.json')):
    store = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(store,dict) or not store.get('sellerId'):continue
    for position, product in enumerate(store.get('products',[]),1):
        asin = product['asin']
        pool.setdefault(asin,{**product,'marketplace':'US','seller_id':store['sellerId'],
            'source_url':store['url'],'collection_date':'2026-11-04','store_position':position,
            'captured_at':store.get('capturedAt'),'status':'previously_collected_excluded' if asin in excluded else 'unverified_storefront_observation'})
        pool[asin].setdefault('source_observations',[]).append({'seller_id':store['sellerId'],'url':store['url'],'evidence':str(path.resolve())})
        detail_path = OUT/f'detail-{asin}.json'
        if detail_path.exists():
            detail = json.loads(detail_path.read_text(encoding='utf-8'))
            brand = str(detail.get('byline','')).removeprefix('Brand: ').strip()
            pool[asin].update(brand=brand,detail_evidence=str(detail_path.resolve()),
                status='previously_collected_excluded' if asin in excluded else 'brand_excluded' if brand!='Generic' else 'candidate_needs_validation')
(OUT/'raw-pool.json').write_text(json.dumps(list(pool.values()),ensure_ascii=False,indent=2),encoding='utf-8')
records_path = OUT/'pipeline-candidates.json'
records = json.loads(records_path.read_text(encoding='utf-8')) if records_path.exists() else []
known = {row['asin'] for row in records}
pipeline = Pipeline(ROOT/'automation/data/pipeline.sqlite3',config)
for asin,item in pool.items():
    if asin in known or item['status'] not in ('brand_excluded','candidate_needs_validation'):continue
    row=pipeline.db.execute('SELECT id,status FROM jobs WHERE market=? AND source_id=?',('US',asin)).fetchone()
    if row:
        records.append({'asin':asin,'job_id':row['id'],'status':'existing_'+row['status'],'evidence':item['detail_evidence']})
        known.add(asin)
        continue
    job_id=pipeline.add('US',asin,config['defaults']['profile'])
    claim=pipeline.claim(job_id)
    record={'asin':asin,'job_id':job_id,'token':claim['token'],'status':'running','evidence':item['detail_evidence']}
    if item['status']=='brand_excluded':
        reason=f"Amazon brand field is {item['brand']}; Generic-only rule excludes this product. Evidence: {item['detail_evidence']}"
        pipeline.hold(job_id,claim['token'],'blocked',reason)
        record.update(status='blocked',reason=reason)
    records.append(record)
    known.add(asin)
    records_path.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
pipeline.db.close()
records_path.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
batch_path=OUT/'batch.json';batch=json.loads(batch_path.read_text(encoding='utf-8'))
batch.update(raw_unique_asins=len(pool),raw_style_count=None,style_count_note='ASIN count is not a count of distinct styles',
             excluded_previous=sum(x['status']=='previously_collected_excluded' for x in pool.values()),
             brand_excluded=sum(x['status']=='brand_excluded' for x in pool.values()),
             detail_reviewed=sum('detail_evidence' in x for x in pool.values()),
             selected_ledger_sha256=hashlib.sha256((ROOT/'outputs/fbm-selected-products.csv').read_bytes()).hexdigest())
batch_path.write_text(json.dumps(batch,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:batch[k] for k in ('raw_unique_asins','detail_reviewed','brand_excluded','excluded_previous')},ensure_ascii=False))
