"""Repair this agent's malformed candidate fields, preserving existing products."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
from datetime import datetime, timezone

root = Path(__file__).resolve().parents[1]
data = Path('C:/Users/ExampleUser00/AmazonListingWorkbenchData')
sys.path.insert(0, str(root/'listing-workbench'))
import importer

db = sqlite3.connect(data/'studio.sqlite3')
target = root/'automation/data/woven-before-schema-repair-20261103.sqlite3'
if target.exists():
    raise RuntimeError('Backup already exists; reconcile before rerun')
backup = sqlite3.connect(target)
db.backup(backup)
backup.close()
with db:
    db.execute('BEGIN IMMEDIATE')
    revision, body = db.execute('SELECT revision,body FROM workspace WHERE id=1').fetchone()
    state = json.loads(body)
    product = next(p for p in state['products'] if p['id']=='IMP-US-B0GY4WTGN1')
    assert product['owner']=='示例用户' and product['sourceUrl']=='https://detail.1688.com/offer/841842937008.html'
    assert product['colorNames']==['黑色'] and product.get('sizesNames')==['Y1859#']
    others = [json.dumps(p,sort_keys=True,ensure_ascii=False) for p in state['products'] if p is not product]
    product['colorNames']='黑色'
    product['sizeNames']='Y1859#'
    del product['sizesNames']
    importer.autofill_supplier(product)
    assert product['colors']==1 and product['sizes']==1
    assert product['supplierSourceObservation']['formalSelection'] is False
    assert others==[json.dumps(p,sort_keys=True,ensure_ascii=False) for p in state['products'] if p is not product]
    db.execute('UPDATE workspace SET revision=?,body=? WHERE id=1',(revision+1,json.dumps(state,ensure_ascii=False)))
record={'checkedAt':datetime.now(timezone.utc).isoformat(),'accountId':1,'productId':product['id'],
    'sku':product['sku'],'revision':revision+1,'existingProductsUnchanged':True,'formalSelection':False,
    'repair':'colorNames list changed to text; sizesNames typo corrected to sizeNames text; importer applied successfully',
    'backup':str(target),'paidCalls':0,'erpWrites':0}
(root/'automation/data/woven-workbench-candidate-saved-20261103.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record,ensure_ascii=False))
