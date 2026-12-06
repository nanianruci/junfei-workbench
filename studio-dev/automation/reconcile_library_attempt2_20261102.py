"""Archive the second rejected save, release its lock after exact-SKU readback."""
from pathlib import Path
import json,hashlib,os
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'automation/data/ego-library-draft-executions/1-WYJ20261102142256.json'
raw=path.read_bytes();record=json.loads(raw)
proof=json.loads((ROOT/'automation/data/library-save-attempt2-query-20261102.json').read_text(encoding='utf-8'))
assert record['status']=='library_save_unknown' and record['attemptNumber']==2
assert proof['sku']==record['sku'] and proof['rows']==[] and proof['noData'] is True
assert len(proof['saveRequests'])==2 and all(r['responseStatus']==422 and r['responseEnd']>r['startTime'] for r in proof['saveRequests'])
lockpath=ROOT/'automation/data/ego-workbench.lock';lock=json.loads(lockpath.read_text(encoding='utf-8'))
assert lock['accountId']==1 and Path(lock['receipt'])==path and lock['productId']==record['productId']
archive=path.with_name(path.stem+'-attempt2-unknown.json')
with archive.open('xb') as h:h.write(raw);h.flush();os.fsync(h.fileno())
record['previousAttempts'].append({'attemptNumber':2,'archive':str(archive),'sha256':hashlib.sha256(raw).hexdigest(),'httpStatus':422,'error':record.get('error')})
record.update(status='library_save_rejected_reconciled_attempt_limit',saved=False,published=False,storeDraftCreated=False,
 reconciliation={'at':datetime.now(timezone.utc).isoformat(),'evidence':'automation/data/library-save-attempt2-query-20261102.json','conclusion':'Both save requests finished with HTTP422; fresh exact SKU query completed with no record. Maximum two save attempts reached; no further retry. Exact validation body was not captured. Response observation code improved for future valid operations.'})
tmp=path.with_suffix('.tmp')
with tmp.open('w',encoding='utf-8') as h:json.dump(record,h,ensure_ascii=False,indent=2);h.flush();os.fsync(h.fileno())
tmp.replace(path);lockpath.unlink()
print(json.dumps({'status':record['status'],'attempts':2,'saved':False,'lockReleasedAfterReadback':True}))
