"""Preserve newly observed public supplier photos; never use competitor photos."""
import json,sys,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageOps,ImageDraw
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'listing-workbench'))
import app_paths,openai_image_provider
app_paths.DATA=ROOT/'listing-workbench/data'
data=json.loads((ROOT/'outputs/brown-supplier-current-images-20261105.json').read_text(encoding='utf8'))
photos=[]
for r in data['images']:
    if r['width'] in (600,1276) and r['src'] not in [p['src'] for p in photos]:photos.append(r)
folder=ROOT/'outputs/brown-supplier-extra-20261105';folder.mkdir(exist_ok=True)
receipt=folder/'receipts.json'
if receipt.exists():raise SystemExit('Existing collection: reconcile before rerunning')
def download(pair):
    i,row=pair
    asset=openai_image_provider.remote_image(row['src'])
    source=app_paths.DATA/asset['url'].lstrip('/')
    target=folder/('source-'+str(i+1).zfill(2)+source.suffix)
    if target.exists():raise RuntimeError('Existing artifact '+str(target))
    shutil.copyfile(source,target)
    return {**row,'asset':asset,'path':str(target),'sourceProductUrl':data['url']}
with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(download,enumerate(photos)))
with receipt.open('x',encoding='utf8') as f:json.dump({'images':results,'productionApproved':False},f,ensure_ascii=False,indent=2)
sheet=Image.new('RGB',(1200,500*((len(results)+3)//4)),'#ddd');draw=ImageDraw.Draw(sheet)
for i,r in enumerate(results):
    photo=Image.open(r['path']).convert('RGB');photo.thumbnail((290,460))
    x=(i%4)*300;y=(i//4)*500
    draw.text((x+8,y+8),str(i+1)+' '+str(r['width'])+'x'+str(r['height']),fill='black')
    sheet.paste(photo,(x+(300-photo.width)//2,y+30))
sheet.save(folder/'contact-sheet.jpg')
print(json.dumps({'count':len(results),'sheet':str(folder/'contact-sheet.jpg')},ensure_ascii=False))
