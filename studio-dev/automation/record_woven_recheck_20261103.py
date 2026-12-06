"""Record actual resumed observations without retrying or promoting the job."""
import json
from datetime import datetime, timezone
from pathlib import Path
import pipeline

root = Path(__file__).resolve().parents[1]
now = datetime.now(timezone.utc).isoformat()
record = {
    'checkedAt': now, 'accountId': 1, 'productId': 'IMP-US-B0GY4WTGN1',
    'sku': 'WYJ20261103103550', 'taskSpaceId': 11, 'captchaResolved': True,
    'source': {'url': 'https://detail.1688.com/offer/841842937008.html',
               'variant': 'Y1859#黑色', 'priceRmb': 68, 'moq': 1,
               'salesRaw': '已售3500+个', 'salesScope': 'offer detail sold count',
               'supplierTenureYears': 12, 'fulfillmentRateRaw': '99.4%',
               'weightRaw': '包装信息 / 商品件重尺 / Y1859#黑色 / 重量(g) 650',
               'weightInterpretation': 'Supplier listed item weight under packaging section; not explicitly packaged gross weight.',
               'packagedGrossWeightG': None, 'packagedDimensionsCm': None,
               'evidence': 'automation/data/woven-postverification-facts-20261103.json'},
    'designReview': {'patent': 'USD1113143S1', 'status': 'needs-data',
                     'rule': 'Only an obvious overall appearance match blocks; generic weave or isolated detail similarity does not.',
                     'drawingLinksLocated': 8, 'drawingsRead': 0, 'httpStatuses': [403] * 8,
                     'infringementFinding': False, 'cleared': False,
                     'evidence': 'automation/data/woven-patent-drawings-20261103.json'},
    'paidCalls': 0, 'erpWrites': 0, 'published': False,
    'existingImageCalls': 8, 'existingImageReservedRmb': 1.04,
    'jobStatus': 'blocked', 'attemptsUnchanged': 1,
}
path = root / 'automation/data/woven-resumed-recheck-20261103.json'
path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
config = json.loads((root / 'automation/config.json').read_text(encoding='utf-8'))
app = pipeline.Pipeline(root / 'automation/data/pipeline.sqlite3', config)
with app.transaction():
    row = app.get('0e39ab36b9dc4a69')
    assert row['status'] == 'blocked' and row['attempts'] == 1
    reason = ('Workspace11 resumed. Source Y1859 black RMB68, sold3500+, listed item weight650g; '
              'packaged gross weight/dimensions unavailable. USD1113143S1 eight drawing URLs '
              'return403, no visual comparison or infringement finding. Evidence: ' + str(path))
    app.event(row['id'], 'selection', 'evidence_updated_no_retry', {'reason': reason, 'evidence': str(path)})
    app.db.execute('UPDATE jobs SET reason=?,updated_at=? WHERE id=?', (reason, pipeline.now(), row['id']))
print(json.dumps({'evidence': str(path), 'status': 'blocked', 'attempts': 1, 'paidCalls': 0, 'erpWrites': 0}))
