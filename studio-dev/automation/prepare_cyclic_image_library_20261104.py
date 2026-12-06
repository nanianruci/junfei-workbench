"""Save observed collected images and their provenance, without producing listing art."""
import json,hashlib,urllib.request,io,re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parents[1]/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
def read(n):return json.loads((O/n).read_text(encoding='utf8'))
def download(row):
 p=O/'collected-images'/row['asin']/row['filename'];p.parent.mkdir(parents=True,exist_ok=True)
 try:
  if not p.exists():
   with urllib.request.urlopen(urllib.request.Request(row['url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as r:b=r.read()
   im=Image.open(io.BytesIO(b));im.verify();p.write_bytes(b)
  b=p.read_bytes()
  with Image.open(p) as im:row.update(width=im.width,height=im.height)
  row.update(path=str(p),sha256=hashlib.sha256(b).hexdigest(),saved=True)
 except Exception as e:row.update(saved=False,error=str(e))
 return row
patch=[];downloads=[]
for a,sid in [('B0HQ6T361R','1071423095677'),('B0HPSZWBCT','1090211573139'),('B0HNP3KW79','1088906118508')]:
 d=read('collected-images-'+a+'.json');v=read('full-variants-'+a+'-parsed.json')['fields']['variationValues'][0]
 assert set(v['color_name'])=={x['color'] for x in d['colors']},'Missing Amazon colors'
 refs={};bindings={}
 for c in d['colors']:
  for u in c['gallery']:
   refs.setdefault(u,[]).append(c['color'])
 for u,colors in refs.items():
  if len(set(colors))==1:bindings[u]=colors[0]
 try:supplier=read('supplier-'+sid+'-all-colors.json');su=[x['image'] for x in supplier['colors'] if x.get('image')]
 except FileNotFoundError:
  supplier=read('supplier-'+sid+'-green.json');su=[x.get('url') or x.get('src') for x in supplier['images'] if '_sum.jpg' in (x.get('url') or x.get('src') or '')]
 q=next(x for x in read('qualified-products.json') if x['asin']==a)
 if q.get('supplier_image'):su.insert(0,q['supplier_image'])
 physical={}
 for u in su:physical.setdefault(re.sub(r'\.jpg.*$','.jpg',u),u)
 su=list(physical.values())
 item={'asin':a,'amazonImages':list(refs),'amazonColorGalleries':d['colors'],'supplierImages':su,'assetColorBindings':bindings,'purpose':'collected_originals_reference_only','supplierUrl':'https://detail.1688.com/offer/'+sid+'.html'};patch.append(item)
 for typ,urls in [('amazon',list(refs)),('supplier',su)]:
  for i,u in enumerate(urls):downloads.append({'asin':a,'source':typ,'url':u,'filename':typ+'-'+str(i+1).zfill(3)+'.jpg','scope':'collected_original_not_generated_or_approved_production_image'})
with ThreadPoolExecutor(max_workers=8) as pool:receipts=list(pool.map(download,downloads))
for p in patch:
 p['downloadedFiles']=[r for r in receipts if r['asin']==p['asin']];print(p['asin'],'colors',len(p['amazonColorGalleries']),'Amazon',len(p['amazonImages']),'supplier',len(p['supplierImages']),'saved',sum(r['saved'] for r in p['downloadedFiles']))
(O/'library-collected-images-patch.json').write_text(json.dumps({'accountId':1,'products':patch},ensure_ascii=False,indent=2),encoding='utf8')
(O/'collected-images-download-receipts.json').write_text(json.dumps(receipts,ensure_ascii=False,indent=2),encoding='utf8')
if any(not r['saved'] for r in receipts):raise SystemExit('Some images failed; see receipts')
