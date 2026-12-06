"""Prepare current source observations for the three explicit products; no writes to DB."""
import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'listing-workbench'))
import agent_review

inputs = json.loads((ROOT / 'outputs/three-production-live-inputs-after-colours-20261105.json').read_text(encoding='utf8'))
products = copy.deepcopy(inputs['products'])
for p in products:
    if p['id'] == 'IMP-US-B0HQ6T361R':
        assert p['agentDraftReview']['productSha256'] == agent_review.product_digest(p)
        erp = json.loads((ROOT / 'outputs/brown-erp-source-field-correction-20261105.json').read_text(encoding='utf8'))
        assert erp['status'] == 'saved_and_reopened_verified' and erp['published'] is False
        p['material'] = '供应商面料名称为腈纶（Acrylic）；实际纤维比例未核实，材质成分“其它100%”不作为成分证明。'
        p['packageContents'] = '1件开衫；货源组合形式为单件，不包含造型搭配的其他服装或饰品。'
        p['copyNotes'] = '四色28张图片和16个子款ERP草稿已完成并保存，未发布；当前为智能体草稿审核，文案/图片人工审核仍未通过。按货源修正ERP面料及包装属性，450g、45×30×3cm，选择Migrated Template。售价仍为条件估算，物流适用性、现行报价、附加费及实际国内运费待核实。MOQ2保留，未下单；Camel供应商SKU预览带AI生成提示，仅作颜色指南，仍缺实物对色证明。'
        p['erpProductionDraft']['attributeVerification'] = 'outputs/brown-erp-source-field-correction-20261105.json'
        p['agentDraftReview']['reviewedAt'] = datetime.now(timezone.utc).isoformat()
        p['agentDraftReview']['evidence'].append(str(ROOT / 'outputs/brown-erp-source-field-correction-20261105.json'))
        p['agentDraftReview']['productSha256'] = agent_review.product_digest(p)
    else:
        filename = ('velvet-supplier-available-colours-20261105.json' if p['id'] == 'IMP-US-B0HPSZWBCT'
                    else 'argyle-supplier-available-variants-20261105.json')
        obs = json.loads((ROOT / 'outputs' / filename).read_text(encoding='utf8'))
        p['supplierVariantCoverage'] = {k: v for k, v in obs.items() if k != 'observation'}
        p['supplierVariantCoverage']['sourceUrl'] = obs['observation']['url']
        p['supplierVariantCoverage']['evidence'] = 'outputs/' + filename
        p['supplierVariantCoverage']['status'] = 'partial_visible_options_not_stock_confirmation'
        note = '2026-11-05复查：当前货源可见颜色未覆盖Amazon全部已采集颜色；尚缺供货依据：' + ', '.join(obs['unverifiedSupplierColors'])
        if obs.get('unverifiedSupplierSizes'):
            note += '；尺码' + ', '.join(obs['unverifiedSupplierSizes'])
        p['copyNotes'] += '\n' + note + '。保留全部采集变体，不删除、不记为有库存或可发布；当前选项观察也不等于逐SKU库存保证。'

output = {'revision': inputs['revision'], 'beforeProducts': inputs['products'], 'products': products}
with (ROOT / 'outputs/production-source-recheck-prepared-20261105.json').open('x', encoding='utf8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)
print(json.dumps({'revision': inputs['revision'], 'productIds': [p['id'] for p in products], 'humanApprovalChanged': False}, ensure_ascii=False))
