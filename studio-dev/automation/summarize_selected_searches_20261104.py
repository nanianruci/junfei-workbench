import json
from pathlib import Path
o=Path(__file__).resolve().parents[1]/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
for asin in ['B0HQ6T361R','B0HPSZWBCT','B0HNP3KW79']:
 p=o/f'search-{asin}-visible.json';d=json.loads(p.read_text(encoding='utf8'));print('\n',asin,d['keyword'])
 for r in d['products']:print(r['asin'],r.get('title'),r.get('price'),r.get('ranks'),r.get('image'))
