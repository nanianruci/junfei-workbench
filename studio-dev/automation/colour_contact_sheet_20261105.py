"""Read local workbench colour results and make a visual review sheet."""
import json,sqlite3
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'listing-workbench/data'
with sqlite3.connect((DATA/'colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:
    sets=[json.loads(r[0]) for r in c.execute('SELECT body FROM sets WHERE product_id=?',('IMP-US-B0HQ6T361R',))]
prepared=json.loads((ROOT/'outputs/brown-colour-review-prepared-20261105.json').read_text(encoding='utf8'))
for s in sets:
    panels=[('SUPPLIER '+s['color'],s['reference'])]
    panels.extend((str(i['slot']+1)+' '+i['status'],i['image']) for i in s['items'] if i.get('image'))
    sheet=Image.new('RGB',(300*4,440*((len(panels)+3)//4)),'white');draw=ImageDraw.Draw(sheet)
    for n,(label,url) in enumerate(panels):
        if not url.startswith('/uploads/'):continue
        im=Image.open(DATA/url.lstrip('/')).convert('RGB');im.thumbnail((290,400))
        x=(n%4)*300;y=(n//4)*440
        sheet.paste(im,(x+(300-im.width)//2,y+30));draw.text((x+5,y+5),label,fill='black')
    target=ROOT/'outputs/brown-colour-gallery-20261105';target.mkdir(exist_ok=True)
    out=target/(s['color'].replace(' ','-')+'-contact.jpg');sheet.save(out,quality=92)
    print(str(out))
