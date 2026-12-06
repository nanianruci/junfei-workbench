"""Prepare local review derivatives only; no paid calls or ERP submission."""
import hashlib
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'listing-workbench'))
from generated_gallery import prepare_delivery

folder = root/'outputs/chizhe-952542058876-50x100'
target = folder/'erp-compatible-20261103'
target.mkdir(exist_ok=True)
audit = json.loads((root/'automation/data/erp-image-size-audit-20261103.json').read_text(encoding='utf-8'))
items = []
contact = Image.new('RGB', (1600, 800), 'white')
draw = ImageDraw.Draw(contact)
for slot, row in enumerate(audit):
    original = (folder/row['file']).read_bytes()
    assert len(original) == row['bytes']
    raw, info = prepare_delivery(original)
    ext = '.jpg' if info['mime']=='image/jpeg' else '.png'
    path = target/(str(slot+1).zfill(2)+ext)
    if path.exists():
        assert path.read_bytes() == raw, 'Existing derivative changed; preserve it for reconciliation'
    else:
        path.write_bytes(raw)
    assert len(raw) < 5*1024*1024
    with Image.open(path) as im:
        assert im.size == (2048, 2048)
        thumb = im.convert('RGB');thumb.thumbnail((380,350))
        x,y = (slot%4)*400, (slot//4)*400
        contact.paste(thumb,(x,y))
        draw.text((x+5,y+355),f'{slot+1}: {len(raw)/1024/1024:.2f} MiB',fill='black')
    items.append({**info,'slot':slot,'file':str(path),'bytes':len(raw),
        'sourceFile':str(folder/row['file']),
        'sourceSha256':hashlib.sha256(original).hexdigest(),
        'humanReviewed':False,'productionApproved':False})
contact.save(target/'contact.jpg',quality=92)
record = {'productId':'1688-952542058876-CLEAR-15-50X100','sku':'WYJ20261102142256',
    'accountId':1,'images':items,'paidCalls':0,'erpWrites':0,
    'scope':'local review derivatives; original workbench ZIP unchanged; source fix not deployed',
    'contactSheet':str(target/'contact.jpg')}
(target/'manifest.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
(root/'automation/data/erp-image-preparation-20261103.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'count':len(items),'converted':sum('transformation' in x for x in items),
    'maxBytes':max(x['bytes'] for x in items),'contact':str(target/'contact.jpg')}))
