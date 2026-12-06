"""Keep reviewed qualification/import evidence distinct from discovery checkpoints."""
import csv,json
from pathlib import Path
from pipeline import Pipeline
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
qualified=read(OUT/'qualified-products.json');claims=read(OUT/'pipeline-candidates.json')
for q in qualified:
    f=OUT/('verification-'+q['asin']+'.json')
    if f.exists() and not read(f).get('qualified'):
        archive=OUT/('verification-'+q['asin']+'-prior-unqualified.json')
        if not archive.exists():archive.write_bytes(f.read_bytes())
    save(f,q)
    c=next(r for r in claims if r['asin']==q['asin']);c.update(status='selection_and_sourcing_completed',public_brand_pending=False,qualified=True,imported=q['imported'],library_product_id=q['library_product_id'])
decision={'asin':'B0HQ56SGQ9','qualified':False,'imported':False,'status':'blocked_no_exact_ranked_match_in_reviewed_results',
    'reason':'已看候选及Cicy Bell排名款图片；候选为长款宽松、左肩斜排四扣，Cicy Bell为短款修身、正中五扣麻花结构，不是同款，不能用其99336名放行。其他已查结果未建立同款证据；并非宣称全站没有同款。',
    'evidence':['candidate-offshoulder.png','ranked-offshoulder.png','search-B0HQ56SGQ9-visible.json','search-B0HQ56SGQ9-buttons.json']}
save(OUT/'verification-B0HQ56SGQ9.json',decision)
p=Pipeline(ROOT/'automation/data/pipeline.sqlite3',read(ROOT/'automation/config.json'))
c=next(r for r in claims if r['asin']=='B0HQ56SGQ9');j=p.get(c['job_id'])
if j['stage']==0 and j['status']=='running':p.hold(c['job_id'],j['token'],'blocked',decision['reason'])
c.update(status='blocked',qualified=False,imported=False,reason=decision['reason']);p.db.close();save(OUT/'pipeline-candidates.json',claims)
with (OUT/'selected-products-progress.csv').open('w',encoding='utf-8-sig',newline='') as s:
    fields=['asin','name','seller_name','supplier_variant','purchase_rmb','market_price_usd','estimated_profit_rmb','formula_price_usd','rank','supplier_url','library_product_id']
    w=csv.DictWriter(s,fieldnames=fields);w.writeheader()
    for q in qualified:w.writerow({**{f:q.get(f,'') for f in fields},'estimated_profit_rmb':q['selected_quote']['profit_at_market_price_rmb'],'formula_price_usd':q['selected_quote']['formula_price_usd'],'rank':q['matched_rank'],'supplier_url':'https://detail.1688.com/offer/'+q['supplier_id']+'.html'})
print(json.dumps({'qualified':len(qualified),'imported':sum(bool(q['imported']) for q in qualified),'goal':10,'complete':False},ensure_ascii=False))
