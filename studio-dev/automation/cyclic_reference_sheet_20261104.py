"""Render observed public reference images for visual research, never production art."""
import io,json,urllib.request,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
OUT=Path(__file__).resolve().parents[1]/'outputs/cyclic30-A1CL1EHU54VFT9-20261104'
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
if len(sys.argv)>1:
    asin=sys.argv[1];suffix=sys.argv[2] if len(sys.argv)>2 else 'visible';stem='reference-'+asin+'-'+suffix+'-sheet'
    entries=[{'label':'Candidate '+asin,'url':read('detail-'+asin+'.json')['image']}]
    entries += [{'label':x['asin'],'url':x['image']} for x in read('search-'+asin+'-'+suffix+'.json')['products'][:16]]
else:
    stem='reference-green-and-velvet'
    entries=[{'label':'Candidate green argyle','url':read('detail-B0HNP3KW79.json')['image']}]
    entries += [{'label':x['asin'],'url':x['image']} for x in read('search-B0HQ49VW3S-visible.json')['products'][:12]]
canvas=Image.new('RGB',(1400,((len(entries)+3)//4)*410),'white');draw=ImageDraw.Draw(canvas)
for i,e in enumerate(entries):
    x=(i%4)*350;y=(i//4)*410;draw.text((x+5,y+5),e['label'],fill='black')
    try:
        with urllib.request.urlopen(urllib.request.Request(e['url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=20) as r:data=r.read()
        image=Image.open(io.BytesIO(data)).convert('RGB');image.thumbnail((340,375));canvas.paste(image,(x+(350-image.width)//2,y+27))
        path=OUT/('reference-'+e['label'].replace(' ','-')+'.jpg');path.write_bytes(data);e['path']=str(path)
    except Exception as err:e['error']=str(err);draw.text((x+5,y+40),type(err).__name__,fill='red')
canvas.save(OUT/(stem+'.png'))
(OUT/(stem+'-provenance.json')).write_text(json.dumps({'purpose':'visual-research-only-not-production','entries':entries},ensure_ascii=False,indent=2),encoding='utf-8')
print('Rendered',len(entries),'observed references')
