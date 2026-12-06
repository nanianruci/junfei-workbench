"""Close the observed 422 save attempt using its completed response and UI query.

Does not retry or create another execution identity.
"""
import hashlib,json,os
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
receipt=ROOT/'automation/data/ego-library-draft-executions/1-WYJ20261102142256.json'
raw=receipt.read_bytes();record=json.loads(raw)
query=json.loads((ROOT/'automation/data/library-save-sku-query-20261102.json').read_text(encoding='utf-8'))
network=json.loads((ROOT/'automation/data/library-save-finished-network-20261102.json').read_text(encoding='utf-8'))
assert record['status']=='library_save_unknown' and record['sku']=='WYJ20261102142256'
assert query['sku']==record['sku'] and query['noData'] is True and query['rows']==[]
assert network['skuFilter']==record['sku'] and network['noData'] is True
assert len(network['saveRequests'])==1
response=network['saveRequests'][0]
assert response['url']=='https://app.junfeikuajing.com/api/product/store' and response['responseStatus']==422 and response['responseEnd']>response['startTime']
lockpath=ROOT/'automation/data/ego-workbench.lock';lock=json.loads(lockpath.read_text(encoding='utf-8'))
assert lock['accountId']==1 and lock['productId']==record['productId'] and Path(lock['receipt'])==receipt
archive=receipt.with_name(receipt.stem+'-attempt1-unknown.json')
with archive.open('xb') as h:h.write(raw);h.flush();os.fsync(h.fileno())
record['previousAttempts']=[{'sha256':hashlib.sha256(raw).hexdigest(),'archive':str(archive),'status':record['status'],'error':record.get('error'),'httpStatus':422}]
record.update(status='library_save_rejected_reconciled_no_record',saved=False,storeDraftCreated=False,published=False,
 reconciliation={'at':datetime.now(timezone.utc).isoformat(),'queryEvidence':'automation/data/library-save-sku-query-20261102.json','networkEvidence':'automation/data/library-save-finished-network-20261102.json','conclusion':'Save HTTP 422 completed; exact SKU query shows no product. No retry performed. Exact validation message was not captured and must not be invented.'})
tmp=receipt.with_suffix('.tmp')
with tmp.open('w',encoding='utf-8') as h:json.dump(record,h,ensure_ascii=False,indent=2);h.flush();os.fsync(h.fileno())
tmp.replace(receipt);lockpath.unlink()
print(json.dumps({'status':record['status'],'archived':str(archive),'lockReleasedAfterReconciliation':True,'retried':False},ensure_ascii=False))
