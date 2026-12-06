import concurrent.futures
import io
import json
import sys
from pathlib import Path
import urllib.request
from PIL import Image, ImageDraw, ImageOps

root=Path(__file__).resolve().parents[1]/'outputs/fission30-20261104'
asins=sys.argv[1:] or ['B0HQ714NK4','B0HPSSDRSM','B0HPP4NLX1']
items=[]
for row,asin in enumerate(asins):
    detail_path=root/f'detail-{asin}.json'
    if detail_path.exists():source=json.loads(detail_path.read_text(encoding='utf-8'));url=source['image']
    else:
        store=json.loads((root/'store-Kunghe-page1.json').read_text(encoding='utf-8'))
        url=next(item['imageUrl'] for item in store['products'] if item['asin']==asin)
    items.append((row,0,asin+' SOURCE',url))
    refined=root/f'front-{asin}-refined.json'
    result=json.loads((refined if refined.exists() else root/f'front-{asin}.json').read_text(encoding='utf-8'))
    for col,card in enumerate(result.get('cards',result.get('products',[]))[:8],1):items.append((row,col,card['asin'],card.get('image',card.get('imageUrl'))))
def download(item):
    row,col,label,url=item
    try:
        with urllib.request.urlopen(url,timeout=20) as response:raw=response.read()
        image=Image.open(io.BytesIO(raw)).convert('RGB');image.thumbnail((188,175))
        return row,col,label,image,None
    except Exception as error:return row,col,label,None,type(error).__name__
canvas=Image.new('RGB',(1800,220*len(asins)),'white');draw=ImageDraw.Draw(canvas)
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
    for row,col,label,img,error in executor.map(download,items):
        x,y=col*200,row*220
        if img:canvas.paste(img,(x+(200-img.width)//2,y+20))
        draw.text((x+6,y+198),label,fill='black')
        if error:draw.text((x+6,y+60),error,fill='red')
target=root/('same-product-contact-'+asins[0]+'.jpg')
canvas.save(target)
print(target)
