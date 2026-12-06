"""Assemble the inspected images into a review bundle; never marks production complete."""
import hashlib
import html
import json
from pathlib import Path
import zipfile
from PIL import Image, ImageOps, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/chizhe-952542058876-50x100'
PRODUCT = '1688-952542058876-CLEAR-15-50X100'
SLOTS = [
    ('main', '05-ai-main-image.png', 'task_01M6DJ4K8M39EADPQHCXRW2M26'),
    ('size', '04-ai-size-guide-calibration.png', 'task_01M6DHRFQWMMB330W6YWG4ZTDR'),
    ('desk', '06-ai-desk-scene.png', 'task_01M6DJBY9PJXDZZE7Y8GCCPXKY'),
    ('transparency', '07-ai-transparency-revision1.png', 'task_01M6DJJW5SXVM40CMWBGRJ5EBW'),
    ('corner', '08-ai-rounded-corner-revision1.png', 'task_01M6DJJXZVZKGGFHSE8NY6Z9ME'),
    ('table', '09-ai-table-scene-revision1.png', 'task_01M6DJJZWJCEF7CW57Z5R31DJC'),
    ('measure', '10-ai-measure-guide.png', 'task_01M6DJC2RA3GTNYS74H18JC9R0'),
]

def main():
    budget = json.loads((ROOT/'automation/data/chizhe-gallery-budget-20261102.json').read_text(encoding='utf-8'))
    reservations = [r for r in budget['reservations'] if r['productId'] == PRODUCT]
    assert len(reservations) == 10
    ids = {r['externalId'] for r in reservations}
    images = []
    sheet = Image.new('RGB', (1600, 900), '#edf1f5')
    draw = ImageDraw.Draw(sheet)
    for index, (role, file, job) in enumerate(SLOTS):
        assert job in ids
        raw = (OUT/file).read_bytes()
        with Image.open(OUT/file) as im:
            assert im.size == (2048, 2048) and im.format == 'PNG'
            thumb = ImageOps.contain(im.convert('RGB'), (380, 380))
            x, y = index % 4 * 400 + 10, index // 4 * 450 + 30
            sheet.paste(thumb, (x, y))
            draw.text((x, y + 387), f'{index+1:02d} {role}', fill='#122b32')
        images.append(dict(slot=index, role=role, file=file, externalJobId=job,
            sha256=hashlib.sha256(raw).hexdigest(), dimensions=[2048,2048],
            visualInspection='Codex: composition, visible marks and readable text checked',
            status='review_candidate', humanReviewed=False, productionApproved=False,
            illustrationOnly=role in ('size', 'measure')))
    sheet.save(OUT/'gallery-review-contact.jpg', quality=92)
    manifest = dict(accountId=1, productId=PRODUCT, sku='WYJ20261102142256',
        status='seven_image_review_bundle', productionApproved=False, humanReviewed=False,
        selectionPassed=False, erpSaved=False, published=False,
        sourceUrl='https://detail.1688.com/offer/952542058876.html',
        imageUseBasis='user_default_supplier_use_not_supplier_license', rightsVerified=False,
        reservedFen=sum(r['reservedFen'] for r in reservations), actualCostCny=None,
        imageCount=7, generationRequests=10, images=images,
        supersededFiles=['07-ai-transparency.png','08-ai-rounded-corner.png','09-ai-table-scene.png'],
        limitations=['AI imagery is illustrative; physical sample fidelity not established.',
                    'Independent nominal 50x100cm variant; not original 9x25in candidate.',
                    'Workbench delivery_export does not yet consume these asset jobs.',
                    'ERP product library save failed twice (422); no third submission.'])
    (OUT/'gallery-review-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    cards = ''.join('<figure><a href="'+html.escape(r['file'])+'"><img src="'+html.escape(r['file'])+'"></a><figcaption>'+str(r['slot']+1)+' · '+r['role']+'</figcaption></figure>' for r in images)
    (OUT/'gallery-review.html').write_text('<!doctype html><meta charset="utf-8"><title>七图预览 · WYJ20261102142256</title><style>body{font:16px sans-serif;background:#edf1f5;margin:28px;color:#15343d}main{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}figure{margin:0;padding:12px;background:white;border-radius:12px}img{width:100%}figcaption{padding:8px}p{max-width:1100px;line-height:1.7}</style><h1>透明PVC桌垫 · 标称50×100cm · 七图预览</h1><p>账号1 / SKU WYJ20261102142256。2048×2048，共10次生成，选出7张供审核。预留¥1.20，实际费用待账单核实。AI画面已检查构图、可见标识及文字，实物一致性仍待核对。尚未通过整款生产审核，未保存ERP新品，未发布。工作台标准导出尚未衔接这些图片；此包为独立审核资料。</p><main>'+cards+'</main>',encoding='utf-8')
    with zipfile.ZipFile(OUT/'WYJ20261102142256-review-bundle.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name in [r['file'] for r in images]+['gallery-review.html','gallery-review-manifest.json','gallery-review-contact.jpg','listing-draft.json','listing-en.md','source-manifest.json','keyword-research.json']:
            z.write(OUT/name, name)
    with zipfile.ZipFile(OUT/'WYJ20261102142256-review-bundle.zip') as z:
        assert z.testzip() is None
        for row in images:
            assert hashlib.sha256(z.read(row['file'])).hexdigest() == row['sha256']
    print(json.dumps(dict(images=7,reservedFen=manifest['reservedFen'],zipVerified=True)))

if __name__ == '__main__':
    main()
