"""Persist AI storyboard and generate one reference-guided master, with no blind retries."""
import json, sqlite3, time
from pathlib import Path
import visual_studio as visual
import studio_bridge as bridge

root=Path('data/batch-20261030')
target=root/'pouch-ai-master-plan.json'
with sqlite3.connect('data/studio.sqlite3') as db:
    state=json.loads(db.execute('SELECT body FROM workspace WHERE id=1').fetchone()[0])
product=next(p for p in state['products'] if p['id']=='IMP-US-B0HJH859M9')
colors=json.loads((root/'pouch-colors/colors.json').read_text(encoding='utf-8'))
if target.exists():
    p=visual.get_project(json.loads(target.read_text(encoding='utf-8'))['id'])
else:
    p=visual.plan({'references':[colors[0]['url']], 'count':4, 'deliverable':'gallery', 'language':'en', 'productionMode':'ai_master', 'brief':
        'Create a genuinely AI-generated four-image master gallery for the EXACT blue knitted leopard-motif clutch in reference image 1. First inspect its real silhouette, motif, texture, opening and visible construction. Four distinct buyer questions: clean white-background main; tasteful adult fashion lifestyle showing this exact clutch held naturally without unsupported size claims; close-up knit and actual motif with whole-product context; curved clutch silhouette as a styling accent in an editorial still life. Use generate_once for supported shots. This is NOT captioned supplier-photo layout. Preserve exact blue palette, motif scale and arrangement, curved profile, folds, opening, and visible construction. Do not invent handles, shoulder straps, logos, extra closures or jewelry attached to the product. Supplier confirms polyester outer and lining and magnetic closure, but do not invent a hidden mechanism or interior view without visual evidence. Package measurements 30x23x3 cm are SHIPPING dimensions, never product dimensions. Do not claim capacity, body dimensions, waterproofing, certifications, sustainability, durability, gift suitability or unverified performance. No other color/pattern variants in this master. Use coordinated polished fashion editorial direction and concise supported buyer-facing English copy. Include a complete camera/scene instruction, selling point and evidence for each image. Other SKU patterns must later preserve their actual evidence; do not fabricate them by arbitrary hue shifts.'},product,state['copy'][product['id']+'-US'])
    target.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
report=['# Knitted clutch AI master storyboard','']
for i,im in enumerate(p['uiPlan']['images']):
    report.extend([f'## {i+1}',json.dumps(im,ensure_ascii=False,indent=2),visual.compile_prompt(p,i),''])
(root/'pouch-ai-master-instructions.md').write_text('\n'.join(report),encoding='utf-8')
print('STORYBOARD',p['id'],flush=True)
if any(im.get('production_method')=='blocked' for im in p['uiPlan']['images']):
    raise SystemExit('Unsupported slot: inspect storyboard before submission.')
p['confirmed']=True
visual.save_project(p)
out=root/'ai-master-pouch';out.mkdir(exist_ok=True)
for slot in range(len(p['plan']['slots'])):
    prior=[r for r in visual.list_projects(product['id'])['runs'] if r['projectId']==p['id'] and r['slot']==slot and not (r.get('failureStage')=='local_reference_validation' and r.get('providerSubmitted') is False)]
    if prior:
        r=prior[0]
        if r['status'] not in ('generating','reviewing','approved','awaiting_manual'):
            raise SystemExit('Existing run requires inspection; no repeat submit: '+r['id']+' '+r['status'])
    else:
        r=visual.generate({'id':p['id'],'slot':slot,'model':'gpt-image-2','size':'1:1','resolution':'2K','autoRepair':False})
        print('SUBMITTED',slot,r['id'],flush=True)
    started=time.time();last=''
    while True:
        r=visual.get_run(r['id'])
        if r['status']!=last:print('STATUS',slot,r['status'],flush=True);last=r['status']
        if r['status'] in bridge.TERMINAL:break
        if time.time()-started>1200:raise SystemExit('Task retained; do not resubmit.')
        time.sleep(5)
    if r['status'] not in ('approved','awaiting_manual'):
        print('QC_STOP',json.dumps(r.get('qc',[]),ensure_ascii=True),flush=True)
        raise SystemExit(1)
    raw,mime=bridge.result_image(r['id'])
    (out/(str(slot+1)+('.png' if mime=='image/png' else '.jpg'))).write_bytes(raw)
    print('PASSED',slot,flush=True)
task=bridge.review_set({'deliverable':'gallery'},product)
print('SET_REVIEW',task['id'],flush=True)
while bridge.get_view(product)['jobs'].get('review_set',{}).get('status')=='running':time.sleep(2)
print('SET_QA',json.dumps(visual.get_project(p['id']).get('set_qa'),ensure_ascii=True),flush=True)
from PIL import Image,ImageDraw
canvas=Image.new('RGB',(1200,1240),'white')
draw=ImageDraw.Draw(canvas)
for slot in range(len(p['plan']['slots'])):
    files=list(out.glob(str(slot+1)+'.*'))
    if not files:continue
    im=Image.open(files[0]).convert('RGB');im.thumbnail((590,590))
    x=slot%2*600;y=slot//2*620
    canvas.paste(im,(x,y+25));draw.text((x+10,y+6),str(slot+1),fill='black')
canvas.save(out/'contact.jpg',quality=94)
