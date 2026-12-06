"""Render the actual 28 selected/cached final images for visual delivery review."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sqlite3,json
ROOT=Path(__file__).resolve().parent.parent;DATA=ROOT/'listing-workbench/data'
master=json.loads((ROOT/'outputs/brown-selected-gallery-20261105.json').read_text(encoding='utf8'))
rows=[('Brown',[r['localUrl'] for r in master['items']])]
with sqlite3.connect((DATA/'colour_sets.sqlite3').as_uri()+'?mode=ro',uri=True) as c:
 for color,sid in [('Camel','089b8f687dfb409c80112d40b3b425ba'),('Light Pink','3212b3b0c1b74eca90384086e81f64c6'),('Yellow','007cee33e8044a97918b11bc389efadb')]:
  s=json.loads(c.execute('SELECT body FROM sets WHERE id=?',(sid,)).fetchone()[0]);assert s['status']=='awaiting_manual' and len(s['items'])==7
  assert all(i['qc']['pass'] is True and not i['qc']['issues'] for i in s['items'])
  rows.append((color,[i['image'] for i in sorted(s['items'],key=lambda x:x['slot'])]))
sheet=Image.new('RGB',(1680,1280),'white');draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
for r,(color,urls) in enumerate(rows):
 for col,url in enumerate(urls):
  im=Image.open(DATA/url.lstrip('/')).convert('RGB');assert im.size==(2048,2048);im.thumbnail((234,282))
  x=col*240;y=r*320;sheet.paste(im,(x+(240-im.width)//2,y+32));draw.text((x+8,y+7),color+' '+str(col+1)+(' MAIN' if col==0 else ''),font=font,fill='#203b56')
path=ROOT/'outputs/WYJ20261104131157-four-colours-28-images-preview.jpg';sheet.save(path,quality=94)
print(str(path))
