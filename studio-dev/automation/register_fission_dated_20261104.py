import json
import sys
from pathlib import Path
from pipeline import Pipeline
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'outputs/fission30-20261104'
config=json.loads((ROOT/'automation/config.json').read_text(encoding='utf-8'))
p=Pipeline(ROOT/'automation/data/pipeline.sqlite3',config)
path=out/'pipeline-candidates.json';records=json.loads(path.read_text(encoding='utf-8'));known={r['asin'] for r in records}
for asin in sys.argv[1:] or ['B0HPJNKW5D','B0HPXQJYSJ','B0HQ2V69BQ']:
    if asin in known:continue
    row=p.db.execute('SELECT id,status FROM jobs WHERE market=? AND source_id=?',('US',asin)).fetchone()
    if row:records.append({'asin':asin,'job_id':row['id'],'status':'existing_'+row['status']})
    else:
        job=p.add('US',asin,config['defaults']['profile']);claim=p.claim(job)
        records.append({'asin':asin,'job_id':job,'token':claim['token'],'status':'running','date_evidence':str(out/'all-store-dates-1.json' if asin in ['B0HPJNKW5D','B0HPXQJYSJ'] else out/'all-store-dates-3.json' if asin=='B0HQ2V69BQ' else ROOT/'automation/data/fission-30-kunghe-20261103.json')})
path.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8');p.db.close()
batch_path=out/'batch.json';batch=json.loads(batch_path.read_text(encoding='utf-8'));batch.update(status='researching_after_login',date_recheck='Date is available for some ASINs; 3 new dated observations identified after full storefront pool lookup.');batch_path.write_text(json.dumps(batch,ensure_ascii=False,indent=2),encoding='utf-8')
print('Dated candidates registered without resetting existing jobs.')
