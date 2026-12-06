"""Read only the rank of a visually reviewed external same-product ASIN."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'listing-workbench'))
import sellersprite
OUT=ROOT/'outputs/fission30-20261104'
asin=sys.argv[1] if len(sys.argv)>1 else 'B0HKN5ZRRX'
if asin not in ('B0HKN5ZRRX','B0GWXSFRV8'):raise ValueError('This audit accepts only already reviewed same-product ASINs')
path=OUT/f'matched-rank-{asin}.json'
record={'asin':asin,'purpose':'Historical 16mm black/gold dice keyword expansion; not a final candidate',
        'matchLevel':'strong' if asin=='B0HKN5ZRRX' else 'exact','matchBasis':'Both Amazon pages show rounded black acrylic D6 dice, gold pips and 16mm size; pack quantities remain unverified for final selection' if asin=='B0HKN5ZRRX' else 'Historical B0HKJ1WKT2 and external B0GWXSFRV8 share image 71KuvTqd8WL and 9x25 inch clear 1.5mm PVC specification',
        'source':'SellerSprite same-product search','sourceUrl':sellersprite.ENDPOINT,
        'checkedAt':datetime.now(timezone.utc).isoformat(),'status':'request_unknown'}
with path.open('x',encoding='utf-8') as stream:json.dump(record,stream,ensure_ascii=False,indent=2)
try:
    result=sellersprite.Client().connect().call('asin_detail',{'marketplace':'US','asin':asin})
    record.update(status='returned',data=result)
except Exception as error:
    record.update(status='failed_or_unknown',error=str(error))
path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'asin':asin,'status':record['status'],'rank':record.get('data',{}).get('bsrRank'),'evidence':str(path)},ensure_ascii=False))
