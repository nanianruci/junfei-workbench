"""Download only media URLs actually observed in this supplier's page DOM."""
import json, hashlib, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/chizhe-952542058876-50x100/source'
observation=json.loads((ROOT/'automation/data/chizhe-media-observation-20261102.json').read_text(encoding='utf-8'))
records=[]
for i,item in enumerate(observation['media']['videos'],1):
    url=item['src']
    dest=OUT/f'supplier-video-{i}.mp4'
    if dest.exists():
        raise SystemExit(f'Already downloaded: {dest}; inspect instead of repeating')
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req,timeout=30) as response:
        data=response.read(80*1024*1024+1)
    if len(data)>80*1024*1024: raise ValueError('Video exceeds limit')
    dest.write_bytes(data)
    records.append({'url':url,'path':str(dest),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'rightsBasis':'user_default_supplier_use_not_supplier_license','visualReviewed':False})
(OUT.parent/'video-manifest.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(records,ensure_ascii=False,indent=2))
