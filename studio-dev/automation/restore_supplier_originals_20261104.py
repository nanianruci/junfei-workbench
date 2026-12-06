"""Resolve observed public CDN thumbnail variants to their original objects.

Keep original collection intact. Downloads are additional source assets, never
automatically approved or substituted into production artwork.
"""
import concurrent.futures,hashlib,io,json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
from PIL import Image

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
rows=json.loads((OUT/'collected-images-download-receipts.json').read_text(encoding='utf-8'))
selected=[r for r in rows if 'supplier-' in r.get('path','') and r.get('width',0)<=80]

def one(row):
    url=row['url'];assert urlsplit(url).hostname=='cbu01.alicdn.com' and url.endswith('_sum.jpg')
    original=url.removesuffix('_sum.jpg')
    target=Path(row['path']).with_name(Path(row['path']).stem.replace('supplier-','supplier-original-')+'.jpg')
    record={'asin':row['asin'],'observedThumbnailUrl':url,'resolvedOriginalUrl':original,
            'sourceProductPage':{'B0HQ6T361R':'https://detail.1688.com/offer/1071423095677.html',
             'B0HPSZWBCT':'https://detail.1688.com/offer/1090211573139.html',
             'B0HNP3KW79':'https://detail.1688.com/offer/1088906118508.html'}[row['asin']],
            'path':str(target),'productionApproved':False,'basis':'observed_cdn_thumbnail_original_object_verified_by_download'}
    try:
        if target.exists():raw=target.read_bytes();record['existingFile']=True
        else:
            with urlopen(Request(original,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as response:
                raw=response.read(20*1024*1024+1)
            if len(raw)>20*1024*1024:raise ValueError('Image too large')
        with Image.open(io.BytesIO(raw)) as img:
            if img.width*img.height>40_000_000:raise ValueError('Pixel limit')
            img.load();record.update(width=img.width,height=img.height,format=img.format)
        if record['width']<=80 or record['height']<=80:raise ValueError('Only thumbnail returned')
        if not target.exists():target.write_bytes(raw)
        record.update(status='downloaded_pending_visual_match',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    except Exception as error:record.update(status='failed',error=str(error))
    return record

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(one,selected))
(OUT/'supplier-original-download-receipts.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps([{k:r.get(k) for k in ('asin','status','width','height','error')} for r in results],ensure_ascii=False))
