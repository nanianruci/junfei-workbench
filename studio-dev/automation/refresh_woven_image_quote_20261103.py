"""Refresh only observed model prices and today's BOC conversion evidence."""
import json
from decimal import Decimal
from pathlib import Path
root=Path(__file__).resolve().parents[1]
data=Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
price=json.loads((root/'automation/data/woven-apimart-price-20261103.json').read_text(encoding='utf-8'))
fx=json.loads((root/'automation/data/woven-boc-price-20261103.json').read_text(encoding='utf-8'))
section=price['text'].split('GPT-IMAGE-2-EXT')[1].split('GPT-IMAGE-2.5-EXT')[0]
assert '0.15Credits/张' in section and '~$0.015/张' in section
row=next(x for x in fx['text'].splitlines() if x.startswith('美元\t')).split('\t')
assert row[6]=='2026/11/03'
rate=str(Decimal(row[3])/100)
path=data/'image-price-quotes.json'
old=json.loads(path.read_text(encoding='utf-8'))
backup=root/'automation/data/image-quotes-before-woven-20261103.json'
if backup.exists():raise RuntimeError('Quote refresh already recorded; inspect instead of replay')
backup.write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding='utf-8')
for q in old['quotes']:
    if q['provider']=='APIMart' and q['model']=='gpt-image-2' and q['resolution']=='2K' and q['size']=='1:1':
        q.update(maximumUsd='0.015',verifiedAt='2026-11-03',validUntil='2026-11-03',sourceEvidence=str(root/'automation/data/woven-apimart-price-20261103.json'))
        q['fx']={'currency':'USD/CNY','rate':rate,'rateType':'bank_sell_per_usd','date':'2026-11-03','source':fx['url'],'sourceEvidence':str(root/'automation/data/woven-boc-price-20261103.json')}
path.write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'usdPerImage':'0.015','bocSellRate':rate,'rawRow':row,'onlyUpdated':'gpt-image-2 1:1 2K','generationCalls':0},ensure_ascii=False))
