"""AI storyboard -> paid reference-guided master -> persisted single-image QC."""
import json,sqlite3,time,sys
from pathlib import Path
import visual_studio as visual
import studio_bridge
root=Path('data/batch-20261030');target=root/'bag-ai-master-plan.json'
with sqlite3.connect('data/studio.sqlite3') as db:state=json.loads(db.execute('SELECT body FROM workspace WHERE id=1').fetchone()[0])
product=next(p for p in state['products'] if p['id']=='IMP-US-B0G6LGTCTS')
listing=state['copy'][product['id']+'-US']
colors=json.loads((root/'bag-detail/colors.json').read_text(encoding='utf-8'))
details=json.loads((root/'bag-detail/observed-urls.json').read_text(encoding='utf-8'))['detailImages']
if target.exists():p=visual.get_project(json.loads(target.read_text(encoding='utf-8'))['id'])
else:
    p=visual.plan({'references':[colors[1]['url'],details[3],details[18],details[1]],'count':5,'deliverable':'gallery','language':'en','productionMode':'ai_master','brief':'The user requests a genuinely AI-generated master gallery, not captioned supplier photos. Inspect the exact coffee-colored plaid bow bag and create five distinct selling compositions: white main; natural shoulder-carry lifestyle showing scale; checked fabric and twin-bow style detail with whole-product context; body dimensions 30 cm wide x 13 cm deep x 23 cm high; a distinct supported practical feature or styling image chosen after inspection. Buyer benefits must be specific, evidence-backed and naturally worded, not instructions like See the product. Nylon outer and lining are supplier facts, not performance claims. One coffee color only. Preserve the actual grid spacing, two bows, strap shape and hardware, zipper, proportions and natural soft drape. Do not invent capacity, water resistance, reinforced construction, extra pockets, opening mechanics, strap lengths, accessories, brand, certifications, gifts or durability claims. Do not copy supplier watermarks or incidental photo props into main. Use a coordinated polished fashion-editorial design with readable concise English copy and distinct image hierarchy. Every supported shot must be generate_once, with complete visual concept, camera instruction, exact copy and evidence. Other colors will later reuse this master using local tools; do not generate variants now.'},product,listing)
    target.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    report=['# Coffee plaid bow bag — AI master storyboard','']
    for i,im in enumerate(p['uiPlan']['images']):
        report.extend([f'## {i+1}. '+im.get('role',''),'- Buyer question: '+im.get('buyer_question',''),'- Selling point: '+im.get('selling_point',''),'- Evidence: '+im.get('evidence',''),'- Artwork: '+im.get('headline','')+' / '+im.get('subline',''),'',visual.compile_prompt(p,i),''])
    (root/'bag-ai-master-instructions.md').write_text('\n'.join(report),encoding='utf-8')
print('STORYBOARD',p['id'],flush=True)
for i,im in enumerate(p['uiPlan']['images']):print('SHOT',i,im.get('headline'),im.get('production_method'),flush=True)
if any(im.get('production_method')=='blocked' for im in p['uiPlan']['images']):raise SystemExit('Unsupported storyboard slot; no paid submission.')
p['confirmed']=True;p['analysis']['paidRenderingStarted']=True;visual.save_project(p)
for slot in range(len(p['plan']['slots'])):
    prior=[r for r in visual.list_projects(product['id'])['runs'] if r['projectId']==p['id'] and r['slot']==slot]
    if prior:
        r=prior[0]
        if r['status'] in ('approved','awaiting_manual'):print('ALREADY_PASSED',slot,flush=True);continue
        if r['status']=='needs_revision' and slot==0 and len(prior)==1 and '--repair-main' in sys.argv:
            p=visual.get_project(p['id'])
            im=p['uiPlan']['images'][0]
            im['source_reference_indices']=[0]
            im['visual_concept']='Faithful studio rephotograph of reference image 1, retaining its exact soft collapsed shape, muted fine tan grid, asymmetrical sewn strap attachments and narrow strap. Do not brighten grid lines to white. Do not add a metal ring at the upper right strap attachment: that strap is sewn directly into its fabric loop as in the reference. Preserve every actual attachment and only improve clean white studio presentation. No product redesign or invented stiff structure.'
            im['camera_direction']='Match the original source photograph angle and proportions, complete bag and strap visible, neutral exposure and soft lighting, no exaggerated sharpness or contrast.'
            visual.save_project(p);target.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
            r=visual.generate({'id':p['id'],'slot':slot,'model':'gpt-image-2','size':'1:1','resolution':'2K','autoRepair':False})
            print('TARGETED_REPAIR_SUBMITTED',slot,r['id'],r.get('jobId'),flush=True)
        elif r['status']!='generating':raise SystemExit('Existing run needs review, no repeat submission: '+r['id']+' '+r['status'])
    else:
        r=visual.generate({'id':p['id'],'slot':slot,'model':'gpt-image-2','size':'1:1','resolution':'2K','autoRepair':False})
        print('SUBMITTED',slot,r['id'],r.get('jobId'),flush=True)
    started=time.time();last=''
    while True:
        r=visual.get_run(r['id'])
        if r['status']!=last:print('STATUS',slot,r['status'],flush=True);last=r['status']
        if r['status'] in studio_bridge.TERMINAL:break
        if time.time()-started>1200:raise SystemExit('Still processing; saved task retained, do not repeat.')
        time.sleep(5)
    if r['status'] not in ('approved','awaiting_manual'):
        print('REVIEW_STOP',json.dumps(r.get('qc',[]),ensure_ascii=True),r.get('error',''),flush=True);raise SystemExit(1)
    raw,mime=studio_bridge.result_image(r['id'])
    out=root/'ai-master-bag';out.mkdir(exist_ok=True)
    (out/(str(slot+1)+('.png' if mime=='image/png' else '.jpg'))).write_bytes(raw)
    print('PASSED',slot,flush=True)
print('AI_MASTER_COMPLETED',p['id'],flush=True)
