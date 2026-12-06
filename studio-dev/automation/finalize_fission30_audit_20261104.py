"""Persist actual blocked results; never import or mark products selected."""
import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from pipeline import Pipeline

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/fission30-20261104'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
now=datetime.now(timezone.utc).isoformat()

# Historical imports remain excluded even if no longer present in the library.
ledger_path=ROOT/'outputs/fbm-selected-products.csv'
with ledger_path.open(encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f);fields=reader.fieldnames;ledger=list(reader)
keys={(r['marketplace'],r['asin']) for r in ledger}
historical=read(ROOT/'automation/data/fission-30-library-import-20261103.json')
for product in historical['products']:
    asin=re.search(r'B[A-Z0-9]{9}',product['id']).group()
    if ('US',asin) not in keys:
        ledger.append(dict(marketplace='US',asin=asin,selected_at=historical['checkedAt'],source='automation/data/fission-30-library-import-20261103.json; historical import exclusion only',status='validation_candidate'))
        keys.add(('US',asin))
if not (OUT/'selected-ledger-before-history-migration.csv').exists():
    (OUT/'selected-ledger-before-history-migration.csv').write_bytes(ledger_path.read_bytes())
with ledger_path.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(ledger)

# Recorder is idempotent and only claims newly reviewed records.
import record_fission30_20261104
pool=read(OUT/'raw-pool.json')
mat=read(OUT/'detail-B0HHQPNYM2.json')
if not any(r['asin']=='B0HHQPNYM2' for r in pool):
    pool.append(dict(asin='B0HHQPNYM2',marketplace='US',title=mat['title'],imageUrl=mat['image'],brand='Generic',seller_id='A1W0RBT2IJ870P',collection_date='2026-11-04',status='candidate_needs_validation',detail_evidence=str(OUT/'detail-B0HHQPNYM2.json'),source_url=mat['url'],discovery_note='Historical candidate rechecked at Amazon; currently sold and shipped by Kunghe. Not discovered using SellerSprite in this batch.'))
dates=read(OUT/'primary-candidate-date-check.json')
date_lookup={r['asin']:next((c['text'] for c in r['cells'] if c['i']==14),'') for r in dates['rows']}
decisions=[]
for item in pool:
    if 'detail_evidence' not in item:continue
    asin=item['asin'];reasons=[]
    if item['status']=='previously_collected_excluded':reasons.append('Previously collected; excluded across batches.')
    elif item.get('brand')!='Generic':reasons.append('Public Amazon Brand field is not Generic.')
    else:
        if asin=='B0HHQPNYM2':
            item.update(listed_date='2026-10-30',date_evidence=str(ROOT/'automation/data/fission-30-kunghe-20261103.json'))
            reasons.extend(['Supplier 778319507460 offers ivory, black and khaki, not target Light Green 38cm; exact variant not verified.','External exact/strong same-product rank not established.','No exact-variant packaged cost or positive-profit calculation.'])
        elif asin in date_lookup:
            item.update(listed_date_raw=date_lookup[asin],date_evidence=str(OUT/'primary-candidate-date-check.json'))
            reasons.append('SellerSprite listing date returned --; cannot verify <=30 days.')
        else:reasons.append('No usable SellerSprite listing date established for this candidate.')
        if asin=='B0HQ75D579':reasons.append('Title includes Dreamsnug; third-party brand conflict requires review.')
        if asin!='B0HHQPNYM2':reasons.append('Remaining same-product, supplier and profit requirements not passed; do not import.')
    item['decision']='blocked';item['blocked_reasons']=reasons
    decisions.append(dict(asin=asin,brand=item.get('brand'),status='blocked',reasons=reasons,evidence=item['detail_evidence'],design_patent={'status':'skipped_by_user','searchPerformed':False},utility_patent={'status':'skipped_by_user','searchPerformed':False}))
write(OUT/'raw-pool.json',pool)
write(OUT/'verification-decisions.json',decisions)

config=read(ROOT/'automation/config.json');p=Pipeline(ROOT/'automation/data/pipeline.sqlite3',config)
records_path=OUT/'pipeline-candidates.json';records=read(records_path)
byasin={r['asin']:r for r in records}
for d in decisions:
    if d['asin'] not in byasin:
        existing=p.db.execute('SELECT id,status FROM jobs WHERE market=? AND source_id=?',('US',d['asin'])).fetchone()
        if existing:
            record=dict(asin=d['asin'],job_id=existing['id'],status='existing_'+existing['status'],evidence=d['evidence'])
        else:
            job=p.add('US',d['asin'],config['defaults']['profile']);claim=p.claim(job)
            record=dict(asin=d['asin'],job_id=job,token=claim['token'],status='running',evidence=d['evidence'])
        records.append(record);byasin[d['asin']]=record
    record=byasin[d['asin']]
    if record['status']=='running':
        reason=' '.join(d['reasons'])+' Evidence: '+str(OUT/'verification-decisions.json')
        p.hold(record['job_id'],record['token'],'blocked',reason)
        record.update(status='blocked',reason=reason)
write(records_path,records);p.db.close()

# Merge storefront visits without upgrading reference stores lacking a match chain.
storepath=ROOT/'outputs/同行店铺记忆库.csv'
with storepath.open(encoding='utf-8-sig',newline='') as f:
    reader=csv.DictReader(f);sf=reader.fieldnames;stores=list(reader)
storeids={r['seller_id'] for r in stores}
if 'A1W0RBT2IJ870P' not in storeids:
    country=read(OUT/'country-Kunghe.json');detail=read(OUT/'detail-B0HKND8RP2.json')
    row={k:'' for k in sf}
    row.update(marketplace='US',seller_id='A1W0RBT2IJ870P',seller_name='Kunghe',seller_country='CN',seller_country_evidence=str(OUT/'country-Kunghe.json'),seller_country_confidence='explicit_front_page',store_url=country['url'],newest_url='https://www.amazon.com/s?me=A1W0RBT2IJ870P&s=date-desc-rank',discovery_depth='0',match_confidence='seed',match_evidence=str(OUT/'detail-B0HKND8RP2.json'),fulfillment_type='FBM',fulfillment_evidence=detail['shipsSold'],first_seen_at=country['checkedAt'],status='visited',notes='Historical seller seed revalidated on Amazon; 0 products fully qualified this batch.')
    stores.append(row)
observed={read(f)['sellerId'] for f in OUT.glob('store-*.json') if isinstance(read(f),dict) and read(f).get('sellerId')}
for store in stores:
    if store['seller_id'] in observed:
        store['visited_at']='2026-11-04'
        note='2026-11-04 storefront observed; no fully qualified products; batch evidence outputs/fission30-20261104/verification-decisions.json'
        if note not in store['notes']:store['notes']+='; '+note
        if store['status']=='queued':store['status']='visited'
with storepath.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=sf);w.writeheader();w.writerows(stores)

batch=read(OUT/'batch.json');batch.update(status='blocked_data_quality',updatedAt=now,qualified_count=0,library_imported_count=0,raw_unique_asins=len(pool),stores_observed=len(observed),new_trusted_stores=2,detail_reviewed=len(decisions),brand_excluded=sum(d['brand']!='Generic' for d in decisions),missing_date_rows=sum(v=='--' for v in date_lookup.values()),stop_reason='Insufficient verifiable listing-date coverage and no exact supplier/profit-qualified variants. Scout skill permits stopping on data-quality insufficiency.',user_policy='Complete all verification before importing 30 products; no waiver.',remaining_target=30,library_final_evidence='library-final-observation.json')
write(OUT/'batch.json',batch)
report=f'''# 裂变选品核验记录（未完成）

目标：30款全部核验后采集到账号1产品库。实际通过：0款；本批入库：0款。

从Amazon同行店铺发现产品，已观察{len(observed)}家店铺，保存{len(pool)}个去重ASIN观察记录（不等于款式数），详情核验{len(decisions)}条。新增2家有外部同款排名、中国卖家和FBM证据的同行店铺，已写入记忆库。

阻断原因：12条日期核验返回“--”；不符合Generic规则的产品已排除；有历史日期的浅绿色38cm餐垫未找到目标变体的匹配货源，现有1688页面仅象牙白、黑色和卡其色。未用这些变体替代目标成本，未计算虚构利润。

本轮按技能的数据质量不足停止条件保留断点，没有完成30款任务。未生成正式选品表，未执行产品库导入、作图或ERP刊登。账号1产品库仍为22款、revision 202；详见library-final-observation.json。历史导入过的2个ASIN补录到跨批次排重台账，不算本批入选。

核验细节：verification-decisions.json；原始记录：raw-pool.json；任务状态：pipeline-candidates.json。已把本批领取的未通过任务记为blocked，没有重置已有running/uncertain任务。专利按用户要求未检索。
'''
(OUT/'核验进度.md').write_text(report,encoding='utf-8')
print(json.dumps({k:batch[k] for k in ['status','stores_observed','raw_unique_asins','detail_reviewed','brand_excluded','missing_date_rows','qualified_count','library_imported_count']},ensure_ascii=False))
