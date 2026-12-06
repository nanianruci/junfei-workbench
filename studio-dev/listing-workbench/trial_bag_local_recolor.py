"""Build review candidates from the current AI hero using real SKU colors."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
from local_mask_recolor import recolor

root=Path('data/batch-20261030')
out=root/'ai-master-bag'/'local-recolor-trial'
out.mkdir(exist_ok=True)
source=Image.open(root/'ai-master-bag'/'1.png').convert('RGB')
a=np.asarray(source)
# This hero has a white seamless backdrop. Limit the selection to dark fabric,
# preserving white background, ground shadow, and bright silver zipper hardware.
dark=(a.max(axis=2)<155)
fabric=(a[:,:,0].astype(int)-a[:,:,1].astype(int)>5)
mask=Image.fromarray((dark & fabric).astype('uint8')*255).filter(ImageFilter.GaussianBlur(.55))
mask.save(out/'hero-mask.png')
refs=json.loads((root/'bag-detail'/'colors.json').read_text(encoding='utf-8'))
sheet=Image.new('RGB',(1500,620),'white')
draw=ImageDraw.Draw(sheet)
manifest={'masterId':'611a7374e4f84a1fa85f2c5485882201','method':'local_mask_reference_quantile','paidGeneration':False,'status':'mask_and_color_review_required','images':[]}
for n,ref in enumerate(refs):
    target=Image.open(root/'bag-detail'/('color-'+str(n)+'.image')).convert('RGB')
    result=source.copy() if n==1 else recolor(source,mask,target,(255,555,505,705))
    name=ref['english'].lower()+'.png'
    result.save(out/name)
    thumb=result.copy();thumb.thumbnail((295,460));sheet.paste(thumb,(n*300,30))
    real=target.copy();real.thumbnail((140,140));sheet.paste(real,(n*300+80,475))
    draw.text((n*300+12,8),ref['english']+' / LOCAL REVIEW',fill='black')
    manifest['images'].append({'color':ref['english'],'file':name,'sourceReference':ref['url'],'mask':'hero-mask.png','status':'needs_manual_mask_review'})
sheet.save(out/'contact.jpg',quality=94)
(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(out.resolve())
