import json,re
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
for f in OUT.glob('full-variants-*-raw.json'):
 d=json.loads(f.read_text(encoding='utf8'));s='\n'.join(d.get('scripts',[])); result={'url':d['url'],'checkedAt':d['checkedAt'],'fields':{}}
 for key in ['dimensionValuesDisplayData','asinVariationValues','variationValues','dimensions','colorImages','parentAsin']:
  found=[]
  for m in re.finditer(r'["\x27]'+key+r'["\x27]\s*:',s):
   try:v=json.JSONDecoder().raw_decode(s[m.end():].lstrip())[0]
   except ValueError:continue
   if v not in found:found.append(v)
  result['fields'][key]=found
 target=f.with_name(f.name.replace('-raw','-parsed'));target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 print(f.name, json.dumps({k:(v if k not in ['colorImages','asinVariationValues','dimensionValuesDisplayData'] else {'entries':len(v[0]) if v else 0,'sample':str(v)[:1200]}) for k,v in result['fields'].items()},ensure_ascii=False))
