"""Account-local selection/supplier handoff. Import and reuse perform no network I/O.

The caller supplies observations, never publication approvals. Raw receipts stay with
the archive; missing sections do not fall back to paid queries or supplier scraping.
"""
import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_CEILING

import importer
import product_archive

VERSION = 1


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def timestamp(value):
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.tzinfo is None:
            raise ValueError()
    except (ValueError, TypeError, AttributeError):
        raise ValueError('交接资料缺少带时区的采集时间')
    return value


def draft_pricing(bundle):
    """Carry the selection quote into the native ERP draft input without re-querying."""
    quote = bundle.get('procurementQuote')
    if quote is None:
        return None
    if not isinstance(quote, dict) or quote.get('sourceUrl') != bundle['supplier']['url'] or not quote.get('raw'):
        raise ValueError('采购报价缺少当前货源及原始回执')
    timestamp(quote.get('capturedAt'))
    profit = bundle.get('profit', {})
    inputs = profit.get('inputs', {})
    try:
        purchase, domestic, freight, total, price = [Decimal(str(v)) for v in (
            quote['purchaseCny'], quote['domesticFreightCny'], profit['internationalFreight'], profit['total'], profit['targetUsd'])]
        fx, fee, markup = [Decimal(str(inputs[k])) for k in ('exchangeRate', 'platformFee', 'markup')]
        if (bundle['market'] != 'US' or any(not v.is_finite() for v in (purchase, domestic, freight, total, price, fx, fee, markup))
                or min(purchase, total, price, fx) <= 0 or min(domestic, freight, fee, markup) < 0 or fee >= 1
                or abs(purchase + domestic + freight - total) > Decimal('.000001')):
            raise ValueError()
        expected = (total * (1 + markup) / (fx * (1 - fee))).quantize(Decimal('.01'), rounding=ROUND_CEILING)
        if price != expected or purchase != Decimal(bundle['facts']['purchasePrice']['value']):
            raise ValueError()
    except (InvalidOperation, ValueError, TypeError, KeyError, ZeroDivisionError):
        raise ValueError('报价、国内运费、总成本或公式售价不一致，未交接ERP价格')
    return {'marketplace': 'US', 'currency': 'USD', 'price': str(price), 'purchaseCny': str(purchase),
            'sourceUrl': quote['sourceUrl'], 'checkedAt': quote['capturedAt'],
            'scope': 'quote_based_draft_base_scenario', 'basisSha256': digest({'quote': quote, 'profit': profit}),
            'source': 'selection_handoff', 'finalPriceVerified': False,
            'warnings': ['沿用选品报价情景；优惠资格、汇率和渠道报价有效性仍依原始来源条件。']}


def validate(bundle, owner):
    if not isinstance(bundle, dict) or bundle.get('schemaVersion') != VERSION:
        raise ValueError('请选择版本1的选品交接JSON资料包')
    if type(bundle.get('accountId')) is not int or bundle['accountId'] != owner:
        raise ValueError('选品资料包不属于当前账号')
    clean = copy.deepcopy(bundle)
    market, asin = clean.get('market'), clean.get('asin')
    if market not in importer.MARKET_DOMAINS or not re.fullmatch(r'[A-Z0-9]{10}', str(asin)):
        raise ValueError('交接资料的站点或ASIN无效')
    timestamp(clean.get('collectedAt'))
    if not isinstance(clean.get('title'), str) or not clean['title'].strip():
        raise ValueError('交接资料缺少产品名称')
    supplier = clean.get('supplier')
    if not isinstance(supplier, dict):
        raise ValueError('交接资料缺少货源原始观察')
    # Reuse the existing capture boundary, including image host and quote validation.
    trial = {'products': [], 'copy': {}, 'reviews': {}}
    importer.merge_browser_capture(trial, {**supplier, 'asin': asin, 'market': market,
                                          'targetProductId': ''})
    timestamp(supplier.get('capturedAt'))
    if not isinstance(clean.get('selection'), dict):
        raise ValueError('交接资料缺少选品来源与核验记录')
    facts = clean.get('facts', {})
    allowed = {'supplierScope', 'colorNames', 'sizeNames', 'packageContents',
               'packageWeight', 'packageDimensions', 'purchasePrice', 'material',
               'style', 'features', 'dimensions', 'targetAudience'}
    if not isinstance(facts, dict) or set(facts) - allowed:
        raise ValueError('交接产品事实字段无效')
    for field, fact in facts.items():
        if (not isinstance(fact, dict) or not isinstance(fact.get('value'), str)
                or not fact['value'].strip() or not isinstance(fact.get('evidence'), str)
                or not fact['evidence'].strip() or fact.get('sourceUrl') != supplier['url']):
            raise ValueError('产品事实缺少当前货源证据：' + field)
    research = clean.get('research', {})
    if not isinstance(research, dict) or set(research) - {'competitors', 'reviews', 'reference'}:
        raise ValueError('交接研究资料格式无效')
    for key, value in research.items():
        if not isinstance(value, dict) or value.get('market') != market:
            raise ValueError('交接研究资料站点不匹配：' + key)
        if key == 'reference' and value.get('asin') != asin:
            raise ValueError('交接商品详情ASIN不匹配')
    variants = clean.get('variants', [])
    if (not isinstance(variants, list) or len(variants) > 300
            or any(not isinstance(v, dict) or not all(isinstance(v.get(k), str) and v[k].strip()
                for k in ('supplierLabel', 'color', 'size', 'evidence')) for v in variants)):
        raise ValueError('货源变体须为实际观察的颜色尺码组合，不得自动笛卡尔展开')
    chart = clean.get('sizeChart')
    if chart is not None:
        from ivyea_pipeline import size_chart_evidence
        if not isinstance(chart, dict) or chart.get('sourcePage') != supplier['url'] or not size_chart_evidence(chart):
            raise ValueError('尺码表缺少真实行列、单位或当前货源来源')
    receipts = clean.get('receipts', [])
    if not isinstance(receipts, list) or len(receipts) > 60 or any(not isinstance(r, dict) for r in receipts):
        raise ValueError('交接原始回执格式无效')
    # Credentials never belong to portable product dossiers.
    def secrets(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if str(key).casefold() in {'secret-key', 'authorization', 'api_key', 'apikey', 'password', 'cookie'}:
                    raise ValueError('资料包包含凭据，请移除后重新导入')
                secrets(item)
        elif isinstance(value, list):
            for item in value:
                secrets(item)
    secrets(clean)
    digest(clean)
    draft_pricing(clean)
    return clean


def completeness(bundle):
    supplier, research = bundle['supplier'], bundle.get('research', {})
    facts = bundle.get('facts', {})
    sections = {
        'supplierAttributes': bool(supplier.get('attributes')),
        'supplierImages': bool(supplier.get('images')),
        'supplierVariants': bool(bundle.get('variants')),
        'sizeChart': bool(bundle.get('sizeChart', {}).get('rows')),
        'purchaseQuote': all(field in facts for field in ('purchasePrice', 'packageWeight'))
                         and bool(bundle.get('profit')),
        'amazonReference': bool(research.get('reference', {}).get('title')),
        'keywords': bool(research.get('competitors', {}).get('keywords')),
        'reviews': bool(research.get('reviews', {}).get('samples')),
    }
    selection = bundle.get('selection', {})
    ranked = selection.get('rankedCompetitors', [])
    candidate_parent = selection.get('candidate_parent_asin')
    parents = {row.get('parent_asin') for row in ranked if isinstance(row, dict)
               and row.get('parent_asin') and row.get('parent_asin') != candidate_parent
               and row.get('asin') != bundle.get('asin')
               and isinstance(row.get('rank', {}).get('value'), (int, float))
               and row['rank']['value'] > 0}
    sections['rankedCompetitors'] = len(parents) >= 3
    source_status = bundle.get('sourceEvidence', {}).get('sourceStatus')
    if isinstance(source_status, dict):
        sections['completeSourceEvidence'] = source_status.get('complete') is True
    missing = [key for key, present in sections.items() if not present]
    missing.extend(item for item in selection.get('missingResearch', [])
                   if isinstance(item, str) and item not in missing)
    if isinstance(source_status, dict):
        missing.extend(item for item in source_status.get('missing', [])
                       if isinstance(item, str) and item not in missing)
    return {'sections': sections, 'missing': missing, 'complete': not missing,
            'note': '资料完整性不是生产、库存、图片审核或发布授权；缺项不会触发补采。'}


def ingest(state, user, bundle, *, replace_sha256=None):
    bundle = validate(bundle, user['id'])
    fingerprint = digest(bundle)
    market, asin = bundle['market'], bundle['asin']
    original = product_archive.find(state, market, asin)
    updating = False
    previous = None
    if original and original.get('selectionHandoff'):
        saved = original['selectionHandoff']
        if saved.get('sha256') == fingerprint:
            return {'productId': original['id'], 'reused': True, 'changed': False,
                    'sha256': fingerprint, 'completeness': saved['completeness'],
                    'remoteCalls': 0, 'chargedUnits': 0}
        if replace_sha256 != saved.get('sha256'):
            raise ValueError('该产品已有另一份交接资料，未覆盖现有事实和历史；请先核对差异')
        if bundle['supplier']['url'] != saved['bundle']['supplier']['url']:
            raise ValueError('更新交接不能更换货源，请先单独核对新货源')
        for key, old in saved['bundle'].get('facts', {}).items():
            if original.get(key) != old['value']:
                raise ValueError('原档案事实已被编辑，未覆盖：' + key)
        for section, field in [('reference', 'editorAsinReference'), ('competitors', 'competitorResearch'), ('reviews', 'reviewResearch')]:
            old = saved['bundle'].get('research', {}).get(section)
            current = original.get(field) if section == 'reference' else original.get(field, {}).get(market)
            if old and current != old:
                raise ValueError('原研究资料已被编辑，未覆盖：' + section)
        updating, previous = True, copy.deepcopy(saved)
    # Work on a copy so a failed import cannot partially mutate the caller's state.
    updated = copy.deepcopy(state)
    p, created = product_archive.ensure(updated, user,
        {'market': market, 'asin': asin, 'title': bundle['title']}, bundle['selection'])
    if p is None:
        raise ValueError('该产品曾被删除，交接不会自动恢复')
    if not created and not updating and p.get('sourceImport', {}).get('supplier'):
        raise ValueError('原档案已有货源资料，请先核对，未覆盖原记录')
    data = {**bundle['supplier'], 'market': market, 'asin': asin, 'targetProductId': p['id']}
    importer.merge_browser_capture(updated, data)
    for key, fact in bundle.get('facts', {}).items():
        if (not created and p.get(key) and p[key] != fact['value']
                and not (updating and p[key] == p.get('autoImportedFields', {}).get(key))):
            raise ValueError('现有产品字段存在差异，未覆盖：' + key)
        p[key] = fact['value']
    research = bundle.get('research', {})
    if research.get('reference'):
        p['editorAsinReference'] = copy.deepcopy(research['reference'])
        p['sourceImport']['amazon'] = copy.deepcopy(research['reference'])
    if research.get('competitors'):
        p.setdefault('competitorResearch', {})[market] = copy.deepcopy(research['competitors'])
    if research.get('reviews'):
        p.setdefault('reviewResearch', {})[market] = copy.deepcopy(research['reviews'])
    if bundle.get('sizeChart'):
        p['supplierSizeEvidence'] = {**copy.deepcopy(bundle['sizeChart']), 'sourceKind': 'supplier'}
    pricing = draft_pricing(bundle)
    if pricing:
        saved_price = p.get('erpDraftPricing', {}).get(market)
        if saved_price and saved_price.get('source') != 'selection_handoff' and saved_price != pricing:
            raise ValueError('现有ERP草稿定价已配置，未覆盖')
        p.setdefault('erpDraftPricing', {})[market] = pricing
    p['colors'] = max(1, len({v['color'] for v in bundle.get('variants', [])}))
    p['sizes'] = max(1, len({v['size'] for v in bundle.get('variants', [])}))
    p['cat'] = bundle.get('category', '服装')
    p['owner'] = user.get('name') or user['username']
    p['selectionResearch'] = {**copy.deepcopy(bundle['selection']),
        'reference': {'market': market, 'asin': asin, 'title': bundle['title']}}
    if updating:
        p.setdefault('selectionHandoffHistory', []).append(previous)
    p['selectionHandoff'] = {'schemaVersion': VERSION, 'sha256': fingerprint,
        'importedAt': datetime.now(timezone.utc).isoformat(), 'accountId': user['id'],
        'policy': 'reuse-only', 'bundle': bundle, 'completeness': completeness(bundle),
        'remoteCallsOnImport': 0, 'chargedUnitsOnImport': 0}
    # No stock, production assets, review flags or publication state are manufactured.
    state.clear()
    state.update(updated)
    return {'productId': p['id'], 'reused': False, 'changed': True, 'sha256': fingerprint,
            'completeness': p['selectionHandoff']['completeness'], 'remoteCalls': 0, 'chargedUnits': 0}


def reuse(product, section, market, asin=None, asins=None):
    handoff = product.get('selectionHandoff')
    if not handoff:
        return None
    bundle = handoff['bundle']
    if product.get('sourceUrl') != bundle['supplier']['url']:
        raise ValueError('当前货源已变化，旧交接资料不可复用，请在选品阶段重新核对')
    if market != bundle['market']:
        raise ValueError('交接资料属于其他站点，未联网补采')
    value = bundle.get('research', {}).get(section)
    if not value:
        raise ValueError('选品交接缺少此项资料，请先在选品阶段补齐；工作台未重复采集或扣次')
    if asin and value.get('asin') != asin:
        raise ValueError('ASIN与交接资料不一致，未联网补采')
    if asins is not None:
        expected = set(re.split(r'[\s,，;；]+', str(value.get('input', '')).strip())) - {''}
        supplied = set(re.split(r'[\s,，;；]+', str(asins).strip().upper())) - {''}
        if supplied != expected:
            raise ValueError('竞品ASIN与交接资料不一致，未联网补采')
    return {**copy.deepcopy(value), 'handoffReused': True, 'remoteCalls': 0, 'chargedUnits': 0}


def supplier_reuse(workspace, url):
    canonical = str(url or '').split('?', 1)[0]
    products = [p for p in workspace.get('products', []) if p.get('selectionHandoff')
                and p.get('sourceUrl') == canonical
                and p['selectionHandoff']['bundle']['supplier']['url'] == canonical]
    if not products:
        return None
    suppliers = [(p.get('sourceImport') or {}).get('supplier') for p in products]
    if any(digest(s) != digest(suppliers[0]) for s in suppliers[1:]):
        raise ValueError('同货源存在不同交接快照，请按产品档案核对，未重新采集')
    p = products[0]
    return {'status': 'collected', 'id': 'handoff:' + p['selectionHandoff']['sha256'],
            'supplier': {**copy.deepcopy(suppliers[0]), 'reused': True},
            'dataOrigin': 'selection_handoff', 'remoteCalls': 0, 'chargedUnits': 0}
