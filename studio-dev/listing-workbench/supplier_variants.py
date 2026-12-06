"""Compare original seller SKUs with recorded supplier options and availability."""
from datetime import datetime
from decimal import Decimal, InvalidOperation
import re
from urllib.parse import urlsplit


def _offer(value):
    if not isinstance(value, str):
        return None
    try:
        u = urlsplit(value)
        if (u.scheme != 'https' or u.hostname != 'detail.1688.com'
                or u.port not in (None, 443) or u.username or u.password):
            return None
    except ValueError:
        return None
    match = re.fullmatch(r'/offer/([1-9][0-9]*)\.html', u.path)
    return match[1] if match else None


def _colour(value):
    return ' '.join(value.split()).casefold() if isinstance(value, str) else ''


def _size(value):
    if not isinstance(value, str):
        return ''
    s = re.sub(r'[\s_-]+', '', value).casefold()
    aliases = {'xsmall': 'xs', 'xxsmall': '2xs', 'xxs': '2xs',
               'small': 's', 'medium': 'm', 'large': 'l', 'xlarge': 'xl',
               'xxlarge': '2xl', 'xxl': '2xl', 'xxxlarge': '3xl', 'xxxl': '3xl'}
    if s in aliases:
        return aliases[s]
    match = re.fullmatch(r'([2-9][0-9]*)x(?:large|l)', s)
    return match[1] + 'xl' if match else s


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _timestamp(value):
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00')).tzinfo is not None
    except (AttributeError, TypeError, ValueError):
        return False


def _positive_quote(value):
    try:
        price = Decimal(str(value))
        return price.is_finite() and price > 0
    except InvalidOperation:
        return False


def _variant_key(color, size):
    return _colour(color), _size(size)


def _label(row):
    return f"{row.get('color') or '缺颜色'} / {row.get('size') or '缺尺码'}"


def _availability_rows(product, offer, issues):
    coverage = product.get('supplierVariantCoverage')
    availability = product.get('supplierAvailabilityEvidence')
    if (not offer or not isinstance(coverage, dict) or not isinstance(availability, dict)
            or coverage.get('productId') != product.get('id')
            or any(_offer(record.get('sourceUrl')) != offer for record in (coverage, availability))
            or not _timestamp(coverage.get('checkedAt')) or not _timestamp(availability.get('observedAt'))
            or not _text(coverage.get('evidence'))
            or not any(_text(availability.get(key)) for key in ('raw', 'rawFile', 'rawEvidenceFile', 'evidenceFile'))):
        issues.append('请在原货源逐色核对规格、库存和报价，保存观察时间及原始证据。')
        return {}
    rows = coverage.get('supplierObservedVariants')
    if not isinstance(rows, list) or not rows:
        issues.append('缺少逐颜色尺码组合的供货记录。')
        return {}

    result = {}
    for row in rows:
        if not isinstance(row, dict):
            issues.append('货源规格记录格式无效。')
            continue
        key = _variant_key(row.get('color'), row.get('size'))
        label = _label(row)
        if not all(key) or key in result:
            issues.append(f'{label} 的货源颜色尺码缺失或重复。')
            continue
        result[key] = row
        stock = row.get('stock')
        if not (type(stock) is int and stock >= 0):
            issues.append(f'{label} 缺少有效的实际库存。')
        elif stock > 0 and not _positive_quote(row.get('unitPriceCny')):
            issues.append(f'{label} 缺少有效的人民币采购报价。')

    for field, axis, normalize, label in (('supplierObservedColors', 0, _colour, '颜色'),
                                           ('supplierObservedSizes', 1, _size, '尺码')):
        domain = coverage.get(field)
        if (not isinstance(domain, list) or not domain or any(not normalize(value) for value in domain)
                or {normalize(value) for value in domain} != {key[axis] for key in result}):
            issues.append(f'逐规格记录与原货源已观察的{label}清单不一致。')
    available = sum(type(row.get('stock')) is int and row['stock'] > 0 for row in result.values())
    observed_counts = [availability[key] for key in ('combinationCount', 'observedCombinations') if key in availability]
    raw = availability.get('raw')
    if not observed_counts and _text(raw):
        count = len(re.findall(r'^[ \t]*库存[ \t]*\d+[ \t]*件[ \t\r]*$', raw, flags=re.MULTILINE))
        if count:
            observed_counts.append(count)
    if not observed_counts:
        issues.append('缺少原货源可供或全部规格的观察总数，不能核对规格是否录全。')
    # Existing capture summaries count available rows. They may omit sold-out rows.
    if any(type(count) is not int or count not in (len(result), available) for count in observed_counts):
        issues.append('售卖规格总数与原货源观察汇总不一致。')
    if 'colourCount' in availability and (type(availability['colourCount']) is not int
            or availability['colourCount'] != len({color for color, _ in result})):
        issues.append('货源颜色总数与原货源观察汇总不一致。')
    if 'sizeCountPerColour' in availability:
        expected = availability['sizeCountPerColour']
        sizes_by_colour = {}
        for color, _ in result:
            sizes_by_colour[color] = sizes_by_colour.get(color, 0) + 1
        if type(expected) is not int or any(count != expected for count in sizes_by_colour.values()):
            issues.append('逐色尺码总数与原货源观察汇总不一致。')
    return result


def production_readiness(product):
    """Compare the observed supplier matrix and exact seller SKU mappings in both directions."""
    source = product.get('sourceImport')
    source = source if isinstance(source, dict) else {}
    amazon = source.get('amazon')
    amazon = amazon if isinstance(amazon, dict) else {}
    offer = _offer(product.get('sourceUrl'))
    required = (bool(product.get('selectionHandoff')) or 'supplierAvailabilityEvidence' in product
                or bool(offer and ('variants' in amazon or 'supplierVariantCoverage' in product)))
    result = {'required': required, 'ready': True, 'issues': [], 'missing': [], 'excluded': [],
              'observedCount': 0, 'skuCount': 0}
    if not required:
        return result
    issues = result['issues']
    supplier = source.get('supplier')
    supplier = supplier.get('url') if isinstance(supplier, dict) else None
    if supplier and _offer(supplier) != offer:
        issues.append('档案采集货源与当前货源不一致。')
    rows = _availability_rows(product, offer, issues)
    result['observedCount'] = len(rows)
    if not rows:
        result['ready'] = False
        return result

    from delivery_export import export_variant_scope
    try:
        scoped, _ = export_variant_scope({**product, 'sourceImport': {**source, 'amazon': amazon}})
        children = scoped['sourceImport']['amazon'].get('variants')
    except TypeError:
        children = None
    matched, skus = set(), set()
    if not isinstance(children, list) or not children:
        issues.append('原父体缺少明确的可刊登子 SKU。')
        children = []
    known = [(child.get('sku'), child.get('asin')) for child in children if isinstance(child, dict)]
    selections = amazon.get('listingEligibleVariants')
    if selections is not None and (not isinstance(selections, list) or any(
            not isinstance(selection, dict) or not (selection.get('sku') or selection.get('asin'))
            or not any((not selection.get('sku') or selection['sku'] == sku)
                       and (not selection.get('asin') or selection['asin'] == asin) for sku, asin in known)
            for selection in selections)):
        issues.append('刊登规格选择包含无法匹配到原档案的子 SKU 或 ASIN。')
    for child in children:
        if not isinstance(child, dict):
            issues.append('原父体子 SKU 记录格式无效。')
            continue
        sku = child.get('sku')
        key = _variant_key(child.get('color_name') or child.get('color'), child.get('size_name') or child.get('size'))
        if not _text(sku) or not all(key) or sku in skus or key in matched:
            issues.append('原父体存在缺失或重复的子 SKU / 颜色尺码。')
            continue
        skus.add(sku)
        matched.add(key)
        row = rows.get(key)
        if not row or row.get('stock') == 0 or _text(row.get('exclusionReason')):
            issues.append(f'{sku} 没有可用于刊登的同色同尺码原货源记录。')
    result['skuCount'] = len(skus)

    for key, row in rows.items():
        reason = row.get('exclusionReason')
        if row.get('stock') == 0 or _text(reason):
            result['excluded'].append({'color': row['color'], 'size': row['size'],
                                       'reason': reason if _text(reason) else '原货源售罄'})
        elif key not in matched:
            result['missing'].append({'color': row['color'], 'size': row['size']})
    if result['missing']:
        labels = '、'.join(_label(row) for row in result['missing'][:4])
        issues.append(f"原父体缺少 {len(result['missing'])} 个已观察供货规格（{labels}）。")
    result['issues'] = list(dict.fromkeys(issues))
    result['ready'] = not result['issues']
    return result


def require_production_readiness(product):
    result = production_readiness(product)
    if not result['ready']:
        raise ValueError('货源规格待核对：' + ' '.join(result['issues']))


def inspect(product):
    product = product if isinstance(product, dict) else {}
    source = product.get('sourceImport')
    source = source if isinstance(source, dict) else {}
    amazon = source.get('amazon') or {}
    children = amazon.get('variants') if isinstance(amazon, dict) else None
    result = {'ok': True, 'required': False, 'issues': [], 'observedChildCount': 0,
              'uncoveredChildren': [], 'stockVerified': False,
              'note': '仅比较货源可见选项，不代表逐SKU库存、同款、售价或利润已核实；保留全部采集子体。'}
    if children is None:
        return result
    if not isinstance(children, list):
        result.update(ok=False, required=True, issues=['已采集子体格式无效，不能核对货源变体覆盖'])
        return result
    result['observedChildCount'] = len(children)
    if not children:
        result.update(ok=False, required=True, issues=['已采集子体为空，不能核对全部颜色尺码'])
        return result
    if any(not isinstance(c, dict) or not _colour(c.get('color_name'))
           or not _size(c.get('size_name')) for c in children):
        result.update(ok=False, required=True, issues=['已采集子体缺少可核对的颜色尺码'])
        return result
    coverage = product.get('supplierVariantCoverage')
    if len(children) < 2 and coverage is None:
        return result
    result['required'] = True
    issues = result['issues']
    if not isinstance(coverage, dict):
        issues.append('尚未记录货源是否覆盖全部已采集颜色尺码')
        result['ok'] = False
        return result
    if coverage.get('productId') != product.get('id'):
        issues.append('货源变体观察不属于当前产品')
    selected = _offer(product.get('sourceUrl'))
    if not selected or _offer(coverage.get('sourceUrl')) != selected:
        issues.append('货源变体观察与当前货源链接不一致，需重新核对')
    supplier = source.get('supplier') if isinstance(source, dict) else None
    if isinstance(supplier, dict) and supplier.get('url') and _offer(supplier['url']) != selected:
        issues.append('采集货源与当前货源链接不一致，需重新核对')
    if not isinstance(coverage.get('evidence'), str) or not coverage['evidence'].strip():
        issues.append('缺少货源变体观察的来源证据')
    if not _timestamp(coverage.get('checkedAt')):
        issues.append('缺少有效的货源变体观察时间')

    options = {}
    for label, key, normalize in (('颜色', 'supplierObservedColors', _colour),
                                  ('尺码', 'supplierObservedSizes', _size)):
        values = coverage.get(key)
        if (not isinstance(values, list) or not values
                or any(not isinstance(v, str) or not v.strip() for v in values)):
            issues.append('尚未记录货源可见' + label + '选项')
            options[key] = set()
        else:
            options[key] = {normalize(v) for v in values}

    pairs = coverage.get('supplierObservedVariants')
    pair_keys = None
    if pairs is not None:
        if (not isinstance(pairs, list) or not pairs or any(not isinstance(p, dict)
                or not _colour(p.get('color')) or not _size(p.get('size')) for p in pairs)):
            issues.append('货源已记录的具体颜色尺码组合格式无效')
            pair_keys = set()
        else:
            pair_keys = {(_colour(p['color']), _size(p['size'])) for p in pairs}

    missing_colours, missing_sizes = {}, {}
    for child in children:
        if not isinstance(child, dict):
            issues.append('已采集子体缺少可核对的颜色尺码')
            continue
        color, size = child.get('color_name'), child.get('size_name')
        if not _colour(color) or not _size(size):
            issues.append('已采集子体缺少可核对的颜色尺码')
            continue
        missing = []
        if _colour(color) not in options['supplierObservedColors']:
            missing_colours.setdefault(_colour(color), color.strip())
            missing.append('color')
        if _size(size) not in options['supplierObservedSizes']:
            missing_sizes.setdefault(_size(size), size.strip())
            missing.append('size')
        if pair_keys is not None and (_colour(color), _size(size)) not in pair_keys:
            missing.append('combination')
        if missing:
            result['uncoveredChildren'].append({'asin': child.get('asin'), 'color': color,
                                                'size': size, 'missing': missing})
    result['unverifiedColors'] = list(missing_colours.values())
    result['unverifiedSizes'] = list(missing_sizes.values())
    if missing_colours:
        issues.append('当前货源选项未覆盖已采集颜色：' + '、'.join(missing_colours.values()))
    if missing_sizes:
        issues.append('当前货源选项未覆盖已采集尺码：' + '、'.join(missing_sizes.values()))
    if any('combination' in c['missing'] for c in result['uncoveredChildren']):
        issues.append('当前货源具体规格记录未覆盖全部已采集颜色尺码组合')
    # Missing lists supplied by a renderer are deliberately not authoritative:
    # derive every gap again from the actual collected children and observations.
    result['issues'] = list(dict.fromkeys(issues))
    result['ok'] = not result['issues']
    result['checkedAt'] = coverage.get('checkedAt')
    result['sourceUrl'] = coverage.get('sourceUrl')
    return result
