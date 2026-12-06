"""Persist matched-rank progress without promoting an unverified candidate."""
import json
from pathlib import Path
import pipeline

root = Path(__file__).resolve().parents[1]
evidence = root/'automation/data/woven-matched-rank-20261103.json'
rank = json.loads(evidence.read_text(encoding='utf-8'))
assert len(rank['rows'])==1 and 'B0FSKPCM3C' in rank['rows'][0]['product']
parsed = int(rank['rows'][0]['rankRaw'].splitlines()[0].replace(',','').strip())
assert parsed == 206944
summary = {'checkedDate':'2026-11-03','candidateAsin':'B0GY4WTGN1','jobId':'0e39ab36b9dc4a69',
    'sellerId':'A168WFB5CP3N0N','sellerName':'LightenMing','sellerCountry':'CN','fulfillment':'FBM',
    'productListedDate':'2026-10-29','freshnessScope':'sellersprite_product_listing',
    'matchedAsin':'B0FSKPCM3C','match':'strong','matchedSellerId':'A2R1D6UL8DAYP',
    'matchedSellerName':'Sumrains','bsr':parsed,'bsrSource':'SellerSprite same-product search',
    'rankEvidence':str(evidence),'rankSourceUrl':rank['url'],'rankCheckedAt':rank['checkedAt'],
    'frontSearchEvidence':'automation/data/woven-front-search-20261103.json',
    'visualReview':'tmp/woven-selection/comparison.png','status':'blocked_sourcing_captcha_and_ip_pending',
    'unresolved':['1688 source match and exact variant facts','brand/trademark and design/utility screening','source image review and global quota recheck before formal selection'],
    'formalSelection':False,'candidateRankRead':False,'paidCalls':0,'erpWrites':0}
target = root/'automation/data/woven-selection-progress-20261103.json'
target.write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
app = pipeline.Pipeline(root/'automation/data/pipeline.sqlite3',json.loads((root/'automation/config.json').read_text(encoding='utf-8')))
row = app.get(summary['jobId'])
if row['status']=='ready':
    claimed = app.claim(row['id'])
    app.hold(row['id'],claimed['token'],'blocked','CN/FBM and product date 2026-10-29 verified; strong other-seller match B0FSKPCM3C with SellerSprite rank206944; 1688 captcha handed to user, source/IP still incomplete. Evidence '+str(target))
elif row['status']!='blocked':
    raise RuntimeError('Unexpected task state; do not reset')
print(json.dumps({'jobId':row['id'],'matchedRank':parsed,'status':'blocked','formalSelection':False,'paidCalls':0,'erpWrites':0}))
