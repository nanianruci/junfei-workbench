from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
import json,argparse
ROOT=Path(__file__).resolve().parent.parent
record=json.loads((ROOT/'outputs/brown-gallery-submissions-20261105.json').read_text(encoding='utf-8'))
source=ROOT/'outputs/cyclic30-A1CL1EHU54VFT9-20261104/collected-images/B0HQ6T361R/supplier-original-004.jpg'
parser=argparse.ArgumentParser();parser.add_argument('--revisions',action='store_true');args=parser.parse_args()
entries=record['requests']
if args.revisions:
 revisions=json.loads((ROOT/'outputs/brown-gallery-revisions-20261105.json').read_text(encoding='utf-8'))['requests']
 entries=[entries[0],*revisions,entries[5]]
items=[('SOURCE',source),('01 MAIN',ROOT/'outputs/apimart-api-test-20261105/Brown-main.png')]+[(str(i+2).zfill(2)+' '+r['slot'],Path(r['output'])) for i,r in enumerate(entries) if r.get('output')]
canvas=Image.new('RGB',(1500,550*((len(items)+2)//3)),'#ddd');draw=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for i,(name,path) in enumerate(items):
 x=(i%3)*500;y=(i//3)*550
 with Image.open(path) as im:canvas.paste(ImageOps.contain(im.convert('RGB'),(490,500)),(x+5,y+40))
 draw.text((x+8,y+8),name,font=font,fill='black')
path=ROOT/'outputs/brown-gallery-20261105'/('revision-contact-sheet.jpg' if args.revisions else 'contact-sheet.jpg');canvas.save(path,quality=92);print(path)
