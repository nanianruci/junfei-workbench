import io,json,urllib.request,concurrent.futures
from pathlib import Path
from PIL import Image,ImageDraw
OUT=Path(__file__).resolve().parents[1]/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
read=lambda n:json.loads((OUT/n).read_text(encoding='utf-8'))
entries=[{'label':'Amazon purple candidate','url':read('detail-B0HPFXNV7P.json')['image']},{'label':'Amazon same family ranked','url':read('search-B0HPFXNV7P-visible.json')['products'][0]['image']}]
seen=set()
for c in read('supplier-purple-global-image-sales.json')['cards']:
 if c['id'] in seen:continue
 seen.add(c['id'])
 if '绒' in c['text'] or '缎面' in c['text']:entries.append({'label':c['id'],'url':c['image']})
def fetch(e):
 try:
  with urllib.request.urlopen(urllib.request.Request(e['url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=15) as r:b=r.read()
  return Image.open(io.BytesIO(b)).convert('RGB')
 except:return None
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:images=list(ex.map(fetch,entries))
sheet=Image.new('RGB',(1500,((len(entries)+4)//5)*330),'white');d=ImageDraw.Draw(sheet)
for i,(e,img) in enumerate(zip(entries,images)):
 x=i%5*300;y=i//5*330;d.text((x+5,y+5),e['label'],fill='black')
 if img:img.thumbnail((290,300));sheet.paste(img,(x+(300-img.width)//2,y+26))
sheet.save(OUT/'reference-purple-source-sheet.png')
(OUT/'reference-purple-source-sheet-provenance.json').write_text(json.dumps({'purpose':'research-only-not-production','entries':entries},ensure_ascii=False,indent=2),encoding='utf-8')
print(len(entries),'reference images')
