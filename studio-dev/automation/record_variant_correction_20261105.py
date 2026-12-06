"""Append the user's clarification without discarding the original ERP stop."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent.parent
path=ROOT/'outputs/erp-user-correction-20261105.json'
record=json.loads(path.read_text(encoding='utf8'))
if record['status']=='awaiting_target_or_field_correction':
    original={k:v for k,v in record.items() if k!='history'}
    record.setdefault('history',[]).append(original)
    record.update(status='clarified_and_browser_resumed',stopFurtherErpMutations=False,
        resolution='User screenshot clarified variant properties are maintained with +添加属性 in the variant header; user then confirmed 继续. Target shop unchanged.',
        verification='outputs/brown-erp-variant-mapping-20261105.json',
        imageBinding='outputs/brown-erp-image-binding-20261105.json',publishedByThisRun=False)
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
print(record['status'])
