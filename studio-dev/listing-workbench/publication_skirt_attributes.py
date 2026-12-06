"""Source-bound US SKIRT fabric/battery repair, separate from UK SWEATSHIRT."""
import copy
import hashlib
import json
from pathlib import Path
import re
import sys


def supplier_composition(value, source):
    """Read supplier declarations bound to this immutable publication snapshot.

    The supplier's declared composition is not a manufacturer/laboratory
    certification, and does not specify separate coating or base percentages.
    """
    facts = (source or {}).get('publicationFacts', {})
    bound = facts.get('boundSupplierSource', {})
    if (value.get('sourceFactsSha256') != bound.get('sourceFactsSha256')
            or not re.fullmatch(r'[a-f0-9]{64}', value.get('sourceFactsSha256', ''))
            or value.get('sourceUrl') != bound.get('sourceUrl')
            or value.get('supplierModelNumber') != facts.get('supplierModelNumber')
            or value.get('observedAt') != bound.get('retrievedAt')
            or value.get('manufacturerVerified') is not False
            or value.get('coatingAndBaseSeparatelySpecified') is not False
            or value.get('sourceField') != '材质成分'
            or value.get('sourceValue') != '涤纶（聚酯纤维）:100%'
            or value.get('components') != [{'percent': 100, 'material': 'Polyester'}]
            or 'userMessage' in value or 'confirmedAt' in value):
        raise ValueError('货源声明必须绑定原刊登的同款原字段，不能冒充用户或厂家确认')
    artifacts = value.get('artifacts', [])
    if {a.get('role') for a in artifacts} != {'bound_supplier_facts', 'supplier_size_chart'} or len(artifacts) != 2:
        raise ValueError('缺少同款货源属性和尺码原图证据')
    for artifact in artifacts:
        if hashlib.sha256(Path(artifact['path']).read_bytes()).hexdigest() != artifact['sha256']:
            raise ValueError('货源证据文件哈希变化')
    packet = json.loads(Path(next(a['path'] for a in artifacts if a['role'] == 'bound_supplier_facts')).read_text('utf-8'))
    supplier = packet['supplier']
    raw = {k: supplier[k] for k in ('url', 'title', 'attributes')}
    sha = hashlib.sha256(json.dumps(raw, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    attrs = supplier['attributes']
    image = next(a for a in artifacts if a['role'] == 'supplier_size_chart')
    size = packet.get('supplierSizeEvidence', {})
    if (sha != value['sourceFactsSha256'] or supplier['url'] != value['sourceUrl']
            or supplier.get('retrievedAt') != value['observedAt']
            or attrs.get('货号') != value['supplierModelNumber']
            or attrs.get(value['sourceField']) != value['sourceValue']
            or attrs.get('图案') != 'PU'
            or size.get('sourceUrl') != supplier['url'] or size.get('sourceScope') != attrs['货号']
            or size.get('sha256') != image['sha256']
            or not re.search(r'^Material:\s*100% polyester; PU/faux-leather appearance\s*$', source.get('goods', {}).get('description', ''), re.M | re.I)):
        raise ValueError('货源成分、PU外观或原文案证据冲突；不能推断涂层和基布比例')


def composition(value, source_url, source=None):
    supplier_declared = isinstance(value, dict) and value.get('kind') == 'bound_supplier_declared_composition'
    if (not isinstance(value, dict) or value.get('kind') not in ('user_confirmed_source_composition', 'bound_supplier_declared_composition')
            or value.get('supplierVerified') is not False or value.get('sourceUrl') != source_url
            or (not supplier_declared and (not isinstance(value.get('userMessage'), str) or not value['userMessage'].strip()
                or not isinstance(value.get('confirmedAt'), str) or not value['confirmedAt']))
            or not isinstance(value.get('artifacts'), list) or not value['artifacts']
            or any(not a.get('path') or not re.fullmatch(r'[a-f0-9]{64}', a.get('sha256', '')) for a in value['artifacts'])
            or not isinstance(value.get('components'), list) or not 1 <= len(value['components']) <= 8):
        raise ValueError('必须有当前用户确认的同款完整成分，保留原证据及冲突')
    if supplier_declared:
        supplier_composition(value, source)
    total, seen, parts = 0, set(), []
    for item in value['components']:
        n, name = item.get('percent'), item.get('material')
        if (type(n) is not int or not 0 < n <= 100 or not isinstance(name, str)
                or not re.fullmatch(r'[A-Za-z]+(?: [A-Za-z]+)*', name) or name.lower() in seen):
            raise ValueError('成分或比例格式不正确')
        total += n
        seen.add(name.lower())
        parts.append(f'{n}% {name}')
    if total != 100:
        raise ValueError('已确认全部成分必须合计100%')
    return ', '.join(parts)


def identity(job, record, source):
    prep, pub = record.get('usPrepare', {}), record.get('usPublish', {})
    p = prep.get('preparedInput', {})
    d = p.get('destination', {})
    keys = {'accountId': job['accountId'], 'productId': job['productId'], 'jobId': job['id'],
            'snapshotSha256': source.get('sha256'), 'publishId': str(pub.get('publishId') or ''),
            'draftId': str(d.get('draftId') or ''), 'countryCode': 'US', 'marketplace': 'US',
            'erpAccountId': str(d.get('erpAccountId') or ''), 'marketId': str(d.get('marketId') or ''),
            'destinationId': d.get('destinationId'), 'store': p.get('store'),
            'parentSku': p.get('goods', {}).get('parentSku'), 'schemaHash': d.get('schemaHash')}
    if (any(not x for x in keys.values()) or prep.get('phase') != 'us_draft_verified'
            or any(source.get(k) != keys[k] or record.get(k) != keys[k] for k in ('accountId', 'productId', 'jobId'))
            or record.get('snapshotSha256') != source.get('sha256') or p.get('sha256') != source.get('sha256')
            or p.get('accountId') != job['accountId'] or p.get('productId') != job['productId']
            or p.get('marketplace') != 'US' or d.get('countryCode') != 'US'
            or d.get('marketplaceId') != 'ATVPDKIKX0DER' or d.get('languageTag') != 'en_US'
            or keys['parentSku'] != source.get('goods', {}).get('parentSku')
            or str(pub.get('identity', {}).get('publishId')) != keys['publishId']
            or str(pub.get('sourceLink', {}).get('publishId')) != keys['publishId']
            or str(pub.get('sourceLink', {}).get('draftId')) != keys['draftId']
            or not pub.get('sourceEvidence') or not pub.get('fingerprint')
            or [(x.get('sku'), x.get('color'), x.get('size')) for x in p.get('goodsItems', [])]
               != [(x.get('sku'), x.get('color'), x.get('size')) for x in source.get('goodsItems', [])]):
        raise ValueError('缺少同账号同一美国裙装原任务完整身份')
    meta = prep.get('schemaObservation', {})
    if (meta.get('product_type_name') != 'SKIRT' or meta.get('country_code') != 'US'
            or meta.get('locale') != 'en_US' or meta.get('hash') != keys['schemaHash']):
        raise ValueError('缺少实际US SKIRT schema')
    return keys, p, pub


def freeze_scope(job, record, source, request):
    keys, p, pub = identity(job, record, source)
    if (not isinstance(request, dict) or set(request) != {'sourceFingerprint', 'schemaHash', 'composition', 'batteriesRequired', 'batteryEvidence'}
            or request.get('schemaHash') != keys['schemaHash']
            or not re.fullmatch(r'[a-f0-9]{64}', str(request.get('sourceFingerprint') or ''))
            or request.get('batteriesRequired') is not False
            or request.get('batteryEvidence', {}).get('kind') != 'ordinary_non_electronic_garment'
            or request['batteryEvidence'].get('sourceUrl') != p['goods']['sourceUrl']
            or not request['batteryEvidence'].get('basis')):
        raise ValueError('裙装修复须单独冻结原指纹、真实成分和无电裙装依据')
    fabric = composition(request['composition'], p['goods']['sourceUrl'], source)
    obs = pub.get('latestObservation', {})
    if (obs.get('failed') is not True or obs.get('identityVerified') is not True
            or obs.get('verification') != 'failed' or obs.get('acceptedCount') != 0
            or obs.get('unscopedMessageCount') != 2 or obs.get('childCount') != len(p['goodsItems'])
            or obs.get('messageCount') != len(p['goodsItems']) + 2
            or set(obs.get('errorCodes', [])) not in ({'90004200', '90220'}, set())):
        raise ValueError('原任务不是完整父子面料/电池两字段失败')
    children = obs.get('children', [])
    if (len(children) != len(p['goodsItems']) or any(x.get('status') != 'failed' for x in children)
            or {x.get('sku') for x in children} != {x['sku'] for x in p['goodsItems']}
            or any(len(x.get('messages', [])) != 1 or str(x['messages'][0].get('code')) != '90004200' for x in children)):
        raise ValueError('缺少原完整子SKU面料失败范围')
    if pub.get('skirtAttributeRepair'):
        raise ValueError('已有独立裙装修复journal，不重新授权保存或重试')
    if record.get('ukPrepare', {}).get('saveIntendedAt') or record.get('ukPrepare', {}).get('preparedInput') or record.get('ukPublish', {}).get('intent') or record.get('ukPublish', {}).get('publishId'):
        raise ValueError('英国已进入保存或发布，不能自动传播本次事实')
    return {**keys, **copy.deepcopy(request), 'fabricType': fabric,
            'failureResponseFingerprint': obs['responseFingerprint'],
            'children': [{'id': str(x['childId']), 'sku': x['sku']} for x in children],
            'runtime': {'pythonExecutable': sys.executable}, 'retryOriginalTaskAfterVerifiedSave': True}


def validate_frozen(job, record, source):
    keys, p, pub = identity(job, record, source)
    a = source.get('publicationSkirtAttributeRepair', {})
    if (not a.get('id') or a.get('scope') != 'repair_original_us_skirt_fabric_battery'
            or any(a.get(k) != v for k, v in keys.items()) or type(a.get('authorizedAt')) not in (int, float)
            or a.get('retryOriginalTaskAfterVerifiedSave') is not True
            or composition(a.get('composition'), p['goods']['sourceUrl'], source) != a.get('fabricType')):
        raise ValueError('裙装修复冻结事实或身份变化')
    journal = pub.get('skirtAttributeRepair')
    if journal and journal.get('amendmentId') != a['id']:
        raise ValueError('已有其它裙装修复journal')
    return a
