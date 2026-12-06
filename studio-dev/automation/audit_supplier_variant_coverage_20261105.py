"""Read account-1 current products and prepare evidence-backed coverage records.

Never changes workspace data, task state, review flags, or provider submissions.
"""
from datetime import datetime, timezone
from pathlib import Path
import copy
import hashlib
import json
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'listing-workbench'))
import account_spaces
import agent_review
import supplier_variants

if account_spaces.legacy_owner() != 1:
    raise SystemExit('This audit is scoped to the confirmed legacy account 1 only')
with sqlite3.connect((ROOT / 'listing-workbench/data/studio.sqlite3').as_uri() + '?mode=ro', uri=True) as db:
    revision, raw = db.execute('SELECT revision, body FROM workspace WHERE id=1').fetchone()
state = json.loads(raw)
ids = ['IMP-US-B0HQ6T361R', 'IMP-US-B0HPSZWBCT', 'IMP-US-B0HNP3KW79']
before = [next(p for p in state['products'] if p['id'] == pid) for pid in ids]
products = copy.deepcopy(before)


def evidence(name):
    path = ROOT / 'outputs' / name
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


brown, brown_sha = evidence('brown-supplier-live-attributes-20261105.json')
colours = {'黄色': 'Yellow', '浅粉色': 'Light Pink', '深棕色': 'Brown', '驼色': 'Camel'}
rows = re.findall(r'(黄色|浅粉色|深棕色|驼色)\t(S|M|L|XL)\t45\t30\t3\t4050\t450', brown['text'])
assert len(rows) == 16 and len(set(rows)) == 16, 'Source packaging table changed'
products[0]['supplierVariantCoverage'] = {
    'productId': ids[0], 'sourceUrl': brown['url'], 'checkedAt': brown['checkedAt'],
    'supplierObservedColors': list(colours.values()), 'supplierObservedSizes': ['S', 'M', 'L', 'XL'],
    'supplierObservedVariants': [{'color': colours[c], 'size': s} for c, s in rows],
    'supplierColourLabels': colours, 'evidence': 'outputs/brown-supplier-live-attributes-20261105.json',
    'evidenceSha256': brown_sha, 'status': 'visible_options_and_packaging_rows_recorded_not_stock_confirmation',
    'scope': 'Actual sixteen colour/size packaging rows; no invented stock or purchase guarantee.'}
review = products[0].get('agentDraftReview')
if review:
    assert review['productSha256'] == agent_review.product_digest(before[0]), 'Existing draft review is stale'
    review['evidence'].append(str(ROOT / 'outputs/brown-supplier-live-attributes-20261105.json'))
    review['productSha256'] = agent_review.product_digest(products[0])

velvet, velvet_sha = evidence('velvet-supplier-available-colours-20261105.json')
tail = velvet['observation']['text'].rsplit('尺码', 1)[1].split('立即下单', 1)[0]
sizes = re.findall(r'(?m)^(S|M|L|XL|XXL|XXXL)$', tail)
assert sizes == ['S', 'M', 'L', 'XL', 'XXL', 'XXXL'], 'Source size options changed'
products[1]['supplierVariantCoverage']['supplierObservedSizes'] = sizes
products[1]['supplierVariantCoverage']['evidenceSha256'] = velvet_sha

report = {'accountId': 1, 'checkedAt': datetime.now(timezone.utc).isoformat(), 'workspaceRevision': revision,
          'workspaceModified': False, 'deployedToLiveService': False, 'products': []}
for old, new in zip(before, products):
    current = supplier_variants.inspect(old)
    prepared = supplier_variants.inspect(new)
    report['products'].append({'productId': new['id'], 'sku': new['sku'], 'current': current, 'prepared': prepared})
stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
target = ROOT / 'outputs' / ('supplier-variant-coverage-audit-' + stamp + '.json')
target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
prepared_path = ROOT / 'outputs' / ('supplier-variant-coverage-prepared-' + stamp + '.json')
prepared_path.write_text(json.dumps({'accountId': 1, 'revision': revision, 'beforeProducts': before,
    'products': products, 'reviewFlags': state.get('reviews'), 'applied': False}, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps({'audit': str(target), 'prepared': str(prepared_path), 'revision': revision,
    'products': [{'id': p['productId'], 'children': p['prepared']['observedChildCount'],
                  'uncoveredChildren': len(p['prepared']['uncoveredChildren']),
                  'issues': p['prepared']['issues']} for p in report['products']],
    'workspaceModified': False, 'stockVerified': False}, ensure_ascii=False))
