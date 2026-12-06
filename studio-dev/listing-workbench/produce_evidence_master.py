"""Resume an evidence-led AI master without repeating ambiguous provider submissions."""
import argparse
import json
import sqlite3
import time
from pathlib import Path
from PIL import Image, ImageDraw
import studio_bridge as bridge
import visual_studio as visual

ROOT = Path('data/batch-20261030')
CONFIGS = {
    'mesh': {
        'asin': 'B0HH6LTTHZ',
        'brief': '''Create an AI-designed four-image selling storyboard and real generated master gallery for exactly ONE WHITE mesh upright zip toiletry organizer shown in references 0 and 1. These are actual product references, not layouts to copy. Preserve its tall narrow rounded rectangular outline, white mesh walls, white zipper running around the opening, small top fabric tab, actual visible internal retaining bands and front low pocket. Pink references 2 and 3 only support construction; do not show pink in this white master. Four distinct buyer questions: single empty organizer on pure white; upright open organizer at an adult bathroom vanity with a few unbranded generic brushes/toothbrushes as clearly styling props; one clear whole-product-plus-closeup composition explaining visible mesh and actual retaining bands, without adding compartments; restrained travel packing scene with the white pouch next to an open adult travel bag. All cosmetics in supplier images are third-party branded styling props: remove every logo, label and recognizable branded package. Do not imply cosmetics are included. Source says EVA; do not claim waterproof, leakproof, antibacterial, drying performance, capacity, exact dimensions, four-piece set or package quantity. Actual price quantity and dimensions are unverified and are internal holds, never buyer copy. Main shows only one EMPTY pouch, no other products. No invented hanging hook, handle, straps, hidden pockets or expanded rigid body. Secondary copy should explain only visible organization, mesh visibility, zip access and travel placement, short precise English with coherent premium clean editorial layout. Generate_once for supported frames. No paid color variants; local masked recolor only after verified SKU references.''',
    },
    'cover': {
        'asin': 'B0DPRTMHSS',
        'brief': '''Inspect the actual BLACK rectangular outdoor furniture cover in the source photographs. Have AI design four distinct selling images and then render a genuinely AI-generated master, not captioned supplier photos. Preserve exact plain black soft fabric, rectangular top, long hanging sides, seams and visible lower securing ties. References show covered furniture, not the hidden furniture or interior cover details. Four buyer questions: complete covered-product presentation on pure white without copy or unrelated props; restrained patio lifestyle showing the actual covered rectangular table/chair grouping; a context/detail composition showing the actual fabric drape and hem without inventing unseen coatings, stitching, buckles or air vents; a second distinct organized patio storage scene focusing on the unified rectangular silhouette. Supplier states Oxford cloth only. Do NOT claim waterproof, windproof, UV resistance, weatherproof, 210D performance, easy cleaning, durability or protection tests. Do not add rain drops, weather shields, icon badges or test diagrams implying these claims. Supplier sizes exist but no selected size is proven by these photos: no size diagram or exact dimensions. Do not use conflicting shipping weights or package dimensions. Only BLACK is confirmed in stock; never invent another color. Remove source Chinese supplier watermarks and before/after labels from artwork, not product details. No fabricated rear/interior view or exploded view. Main must show only the sold cover, no extra separate cover or accessories; a minimal implied support is permitted to show the draped cover shape, do not imply furniture is included. Short precise supported English copy, polished home/outdoor editorial direction, distinct camera/composition for each frame. Generate_once for supported shots. No paid variants. Unknown IP and freight facts remain internal publication holds, not buyer copy.''',
    },
    'jewelry': {
        'asin': 'B0HGFGJW9Q',
        'brief': '''Inspect the actual TEAL fabric zip jewelry pouch at the FRONT of reference 1; that single teal pouch is the only master color. Other pouches in source collages are different SKU references and must not appear in the output. Preserve exact square shape, rounded corners, woven crosshatch texture, matching teal tassel, gold-color zipper and real ivory accordion dividers visible in supporting references. Have AI plan four distinct buyer questions, evidence-backed selling points and camera directions, then generate a coherent polished master gallery: white single-pouch closed main; open accordion organization scene supported by actual open teal reference; fabric/zipper/tassel detail with whole-product context; restrained dressing-table or travel packing scene using exactly one teal pouch. Do not invent compartment count, capacity, protective performance, anti-tarnish properties, padding, material fiber, leather, waterproofing, dimensions or package quantity. Supplier says fabric, not genuine leather or velvet. Show jewelry only as clearly styling props in secondary images; no jewelry or extra pouches in main and never imply a set of pouches. Do not use supplier JIUXING brand or create branding. No new straps, buttons, mirrors, hard-shell shape or missing closure changes. Do not invent hidden pocket construction or an unsupported back view. Concise supported buyer-facing English, specific useful sales story, distinct editorial compositions, generate_once for supported shots. No other color/pattern variants now; colors will use a masked local tool only with actual SKU evidence. Price, package count, brand rights and IP checks remain publication holds.''',
    },
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('name', choices=CONFIGS)
    parser.add_argument('--plan-only', action='store_true')
    args = parser.parse_args()
    config = CONFIGS[args.name]
    product_id = 'IMP-US-' + config['asin']
    path = ROOT / (args.name + '-ai-master-plan.json')
    with sqlite3.connect('data/studio.sqlite3') as db:
        state = json.loads(db.execute('SELECT body FROM workspace WHERE id=1').fetchone()[0])
    product = next(p for p in state['products'] if p['id'] == product_id)
    source = json.loads((ROOT / ('supplier-' + config['asin'] + '.json')).read_text(encoding='utf-8'))
    if path.exists():
        project = visual.get_project(json.loads(path.read_text(encoding='utf-8'))['id'])
    else:
        project = visual.plan({'references':source.get('referenceImages', source.get('images')), 'count':4, 'deliverable':'gallery', 'language':'en', 'productionMode':'ai_master', 'brief':config['brief']}, product, state['copy'][product_id + '-US'])
        path.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding='utf-8')
    report = ['# AI master storyboard: ' + args.name, '']
    for index, image in enumerate(project['uiPlan']['images']):
        selected = image.get('source_reference_indices', [])
        if not isinstance(selected, list) or any(type(i) is not int or not 0 <= i < len(project['references']) for i in selected):
            raise ValueError('Invalid reference indices; no paid submission: ' + str(selected))
        if image.get('production_method') != 'generate_once':
            raise ValueError('Inspect unsupported production method before rendering: ' + str(index))
        report.extend(['## ' + str(index + 1), json.dumps(image, ensure_ascii=False, indent=2), visual.compile_prompt(project, index), ''])
    (ROOT / (args.name + '-ai-master-instructions.md')).write_text('\n'.join(report), encoding='utf-8')
    print('STORYBOARD', project['id'], flush=True)
    if args.plan_only:
        return
    project['confirmed'] = True
    visual.save_project(project)
    out = ROOT / ('ai-master-' + args.name)
    out.mkdir(exist_ok=True)
    blocked = []
    for slot in range(len(project['plan']['slots'])):
        previous = [r for r in visual.list_projects(product_id)['runs'] if r['projectId'] == project['id'] and r['slot'] == slot]
        if previous:
            run = previous[0]
            if run['status'] not in ('generating', 'reviewing', 'approved', 'awaiting_manual'):
                blocked.append({'slot':slot,'runId':run['id'],'status':run['status']})
                print('RETAINED_FOR_REVIEW', slot, run['id'], run['status'], flush=True)
                continue
        else:
            run = visual.generate({'id':project['id'], 'slot':slot, 'model':'gpt-image-2', 'size':'1:1', 'resolution':'2K', 'autoRepair':False})
            print('SUBMITTED', slot, run['id'], flush=True)
        started, last = time.time(), None
        while True:
            run = visual.get_run(run['id'])
            if run['status'] != last:
                print('STATUS', slot, run['status'], flush=True)
                last = run['status']
            if run['status'] in bridge.TERMINAL:
                break
            if time.time() - started > 1200:
                raise ValueError('Task retained; do not resubmit')
            time.sleep(4)
        if run['status'] not in ('approved', 'awaiting_manual'):
            blocked.append({'slot':slot,'runId':run['id'],'status':run['status'],'qc':run.get('qc')})
            print('QC_RETAINED',slot,json.dumps(run.get('qc'),ensure_ascii=True),flush=True)
            continue
        raw, mime = bridge.result_image(run['id'])
        (out / (str(slot + 1) + '.png')).write_bytes(raw)
    if blocked:
        (out / 'needs-review.json').write_text(json.dumps(blocked,ensure_ascii=False,indent=2),encoding='utf-8')
        print('INCOMPLETE_REVIEW_REQUIRED',json.dumps(blocked,ensure_ascii=True),flush=True)
        return
    (out / 'needs-review.json').unlink(missing_ok=True)
    task = bridge.review_set({'deliverable':'gallery'}, product)
    print('SET_REVIEW', task['id'], flush=True)
    while True:
        job = bridge.get_view(product)['jobs'].get('review_set', {})
        if job.get('status') != 'running':
            break
        time.sleep(2)
    if job.get('status') != 'done':
        raise ValueError('Set review failed, images retained: ' + str(job.get('error')))
    project = visual.get_project(project['id'])
    path.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding='utf-8')
    print('SET_QA', json.dumps(project.get('set_qa'), ensure_ascii=True), flush=True)
    sheet = Image.new('RGB', (1200,1240), 'white')
    draw = ImageDraw.Draw(sheet)
    for slot in range(4):
        image = Image.open(out / (str(slot + 1) + '.png')).convert('RGB')
        image.thumbnail((590,590))
        x,y = slot % 2 * 600, slot // 2 * 620
        sheet.paste(image, (x,y + 25))
        draw.text((x + 8,y + 6), str(slot + 1), fill='black')
    sheet.save(out / 'contact.jpg', quality=94)

if __name__ == '__main__':
    main()
