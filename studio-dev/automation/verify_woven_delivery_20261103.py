"""Verify the actual draft export and persist its publication blockers."""
import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
import pipeline

root = Path(__file__).resolve().parents[1]
out = root / 'outputs/WYJ20261103103550'
archive = out / 'WYJ20261103103550-review-draft.zip'
selection = json.loads((root / 'automation/data/woven-final-gallery-selection-20261103.json').read_text(encoding='utf-8'))
checks = []
canvas = Image.new('RGB', (1200, 650), '#eeeeee')
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    manifest = json.loads(z.read('WYJ20261103103550/image-manifest.json'))
    assert len(manifest['images']) == 7 and not manifest['missing']
    for i, row in enumerate(manifest['images']):
        expected = selection['selection']['items'][i]
        raw = z.read(row['file'])
        assert row['jobId'] == expected['jobId']
        assert hashlib.sha256(raw).hexdigest() == row['sha256']
        assert row.get('sourceSha256', row['sha256']) == expected['sha256']
        assert len(raw) < 5 * 1024 * 1024
        assert row['humanReviewed'] is False and row['productionApproved'] is False
        with Image.open(io.BytesIO(raw)) as im:
            assert im.size == (2048, 2048)
            thumb = ImageOps.contain(im.convert('RGB'), (280, 280))
            canvas.paste(thumb, ((i % 4) * 300 + 10, (i // 4) * 325 + 5))
        checks.append({'file': row['file'], 'sha256': row['sha256'], 'jobId': row['jobId'], 'bytes': len(raw), 'dimensions': row['dimensions']})
        ImageDraw.Draw(canvas).text(((i % 4) * 300 + 12, (i // 4) * 325 + 292), 'Image ' + str(i + 1), fill='black')
    text = z.read('WYJ20261103103550/WYJ20261103103550-listing.txt').decode('utf-8-sig')
    assert 'Woven Hobo Bag for Women, Black Matte PU Tote Handbag' in text
    (out / 'listing.txt').write_text(text, encoding='utf-8')
canvas.save(out / 'final-contact.jpg', quality=90)
record = {'checkedAt': datetime.now(timezone.utc).isoformat(), 'accountId': 1, 'productId': 'IMP-US-B0GY4WTGN1', 'sku': 'WYJ20261103103550', 'archive': str(archive), 'archiveSha256': hashlib.sha256(archive.read_bytes()).hexdigest(), 'images': checks, 'copyDraftExported': True, 'imageDraftExported': True, 'publicationAuthorized': True, 'erpWrites': 0, 'published': False, 'imageCalls': 8, 'imageReservedRmb': 1.04, 'imageActualBilling': 'unsettled', 'packagingUserReply': '暂无', 'blockers': ['No packaged gross weight or dimensions: eligible freight and final selling price unavailable.', 'Design/trade dress screening incomplete; USD1113143S1 is a search lead, not a finding of infringement.', 'No product-specific ERP binding or category validation.'], 'selectionQualified': False}
(root / 'automation/data/woven-delivery-verification-20261103.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
(out / '交付状态.md').write_text('# 黑色编织包交付状态\n\nSKU：WYJ20261103103550。文案及7张2048×2048图片已导出为待审核草稿；第2张使用返工结果，失败原图不在交付包中。\n\n生图8次，预留费用¥1.04，实际账单尚未结算。\n\n已记录本款发布授权，但尚未提交ERP或亚马逊。包装毛重与包装尺寸暂无，无法核算实际运费和最终售价；外观检索待完成图样比对；本款ERP绑定和类目字段尚未完成。未标记选品通过、生产批准或在售。\n', encoding='utf-8')
config = json.loads((root / 'automation/config.json').read_text(encoding='utf-8'))
progress = json.loads((root / 'automation/data/woven-selection-progress-20261103.json').read_text(encoding='utf-8'))
app = pipeline.Pipeline(root / 'automation/data/pipeline.sqlite3', config)
with app.transaction():
    row = app.get(progress['jobId'])
    assert row['status'] == 'blocked' and row['attempts'] == 1
    app.event(row['id'], 'selection', 'draft_delivery_verified_no_selection_promotion', {'evidence': str(root / 'automation/data/woven-delivery-verification-20261103.json'), 'published': False, 'packaging': 'user replied unavailable'})
print(json.dumps({'verifiedImages': len(checks), 'draftZipVerified': True, 'published': False, 'blocked': record['blockers']}, ensure_ascii=False))
