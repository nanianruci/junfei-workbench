"""Record completed read-only screening, keeping both candidates blocked."""
import csv
import hashlib
import io
import json
from pathlib import Path
import pipeline

root = Path(__file__).resolve().parents[1]
evidence = root/'automation/data/selection-lighten-two-bags-review-20261103.json'
review = json.loads(evidence.read_text(encoding='utf-8'))
config = json.loads((root/'automation/config.json').read_text(encoding='utf-8'))
app = pipeline.Pipeline(root/'automation/data/pipeline.sqlite3', config)
for candidate in review['candidates']:
    row = app.get(candidate['jobId'])
    reason = (candidate['status']+'; current CN/FBM and SellerSprite date 2026-10-29 verified; '
              'no exact/strong external match established in reviewed images, no matched numeric rank; '
              'evidence '+str(evidence))
    if row['status'] == 'running':
        app.hold(row['id'], row['token'], 'blocked', reason)
    elif row['status'] != 'blocked':
        raise RuntimeError('Unexpected candidate status; do not rewrite')
path = root/'outputs/同行店铺记忆库.csv'
raw = path.read_bytes()
backup = root/'automation/data/store-pool-before-lighten-review-20261103.csv'
if not backup.exists():
    backup.write_bytes(raw)
rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
row = next(r for r in rows if r['seller_id']=='A168WFB5CP3N0N' and r['marketplace']=='US')
note = '2026-11-03: ego核查SellerSprite首屏60条及Amazon卖家资料CN；牛纹/黑色包两候选未确认exact/strong同款，正式入选0。见selection-lighten-two-bags-review-20261103.json。保持reference，不因CN/FBM单项通过升级裂变队列。'
row.update(seller_country='CN',seller_country_confidence='high',
           seller_country_evidence='https://www.amazon.com/sp?seller=A168WFB5CP3N0N ; Detailed Seller Information Business Address CN; 2026-11-03; automation/data/selection-LightenMing-country-20261103.json',
           fulfillment_type='FBM',fulfillment_evidence='SellerSprite当前产品配送栏FBM；automation/data/selection-LightenMing-current-20261103.json',visited_at='2026-11-03')
if note not in row['notes']:
    row['notes'] += '; '+note
stream = io.StringIO(newline='')
writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
writer.writeheader(); writer.writerows(rows)
path.write_text(stream.getvalue(),encoding='utf-8-sig',newline='')
print(json.dumps({'candidatesBlocked':2,'formalSelections':0,'storePoolUpdated':True,'storePoolSha256':hashlib.sha256(path.read_bytes()).hexdigest(),'paidCalls':0,'erpWrites':0},ensure_ascii=False))
