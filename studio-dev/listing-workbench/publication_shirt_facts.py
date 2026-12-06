"""Bind the archived cold-shoulder top facts to an unsaved US schema check."""

import copy
import hashlib
import json
import re
import time
import uuid


def derive_tank(product, source, meta):
    bundle = product.get('selectionHandoff', {}).get('bundle', {})
    original = bundle.get('sourceEvidence', {}).get('observations', {}).get('supplierOriginal', {})
    raw = original.get('text', '')
    goods, facts = source['goods'], source.get('publicationFacts', {})
    url = goods['sourceUrl']
    required = {'Style: Sleeveless with wide shoulder straps', 'Texture: Fine vertical ribs',
                'Neckline: Round with a bound edge', 'Intended wearer: Adult men'}
    if (product['id'] != source['productId'] or original.get('url', '').split('?', 1)[0] != url
            or product.get('sourceImport', {}).get('supplier', {}).get('url') != url
            or not original.get('at') or facts.get('specialSizeType') != 'Standard'
            or facts.get('supplierModelNumberEvidence', {}).get('sourceUrl') != url
            or not facts.get('supplierModelNumber') or facts['supplierModelNumber'] not in raw
            or not re.search(r'版型\s+合体型(?:\s|$)', raw)
            or not re.search(r'产品类别\s+运动背心(?:\s|$)', raw)
            or not re.search(r'面料名称\s+螺纹布(?:\s|$)', raw)
            or '男士' not in raw or not required.issubset(goods['description'].splitlines())
            or not re.search(r'>\s*Men\s*>[\s\S]*>\s*Tank Tops\s*$',
                             source.get('destination', {}).get('categoryHints', {}).get('path', ''))):
        raise ValueError('男士罗纹背心缺少同货源合体版型、完整冻结款式或男士分类依据')
    return {'source': 'bound_supplier_mens_ribbed_tank', 'productId': product['id'],
            'sourceUrl': url, 'schemaHash': meta['hash'], 'supplierModel': facts['supplierModelNumber'],
            'observedAt': original['at'], 'archiveSha256': hashlib.sha256(raw.encode()).hexdigest(),
            'style': 'Ribbed Sleeveless Tank Top', 'fit': {'raw': '合体型', 'value': 'Fitted'},
            'wearer': {'department': 'Mens', 'targetGender': 'male', 'ageRange': 'Adult'}}


def derive(product, source, meta):
    bundle = product.get('selectionHandoff', {}).get('bundle', {})
    original = bundle.get('sourceEvidence', {}).get('observations', {}).get('supplierOriginal', {})
    raw = original.get('text', '')
    table = '\n'.join(original.get('tables') or [])
    goods, facts = source['goods'], source.get('publicationFacts', {})
    url = goods['sourceUrl']
    desc = goods['description'].splitlines()
    required = {'Neckline: Standing mock neck', 'Shoulders: Open panels',
                'Sleeves: Long, sheer gathered mesh', 'Body: Ribbed', 'Material: Polyester'}
    sku_model = facts.get('supplierModelNumber')
    supplier = product.get('sourceImport', {}).get('supplier', {})
    photo = next((row for row in product.get('supplierColorReferences', [])
                  if row.get('color') == source.get('masterColor') and row.get('sourceSupplierUrl') == url), {})
    if (product['id'] != source['productId'] or product.get('cat') != '服装' or not sku_model
            or supplier.get('url') != url or bundle.get('supplier', {}).get('url') != url
            or original.get('url', '').split('?', 1)[0] != url or not original.get('at')
            or not re.search(r'货号\s+' + re.escape(sku_model) + r'(?:\s|$)', table)
            or not re.search(r'版型\s+宽松型(?:\s|$)', table)
            or not re.search(r'袖长\s+长袖(?:\s|$)', table)
            or not re.search(r'领型\s+圆领(?:\s|$)', table)
            or '立领露肩长袖' not in raw or not required.issubset(desc)
            or not re.fullmatch(r'[a-f0-9]{64}', photo.get('sha256', ''))
            or not re.fullmatch(r'/uploads/[a-zA-Z0-9_-]+\.(?:jpg|jpeg|png|webp)', photo.get('url', ''))):
        raise ValueError('露肩网纱上衣的同货源版型、袖长或已核实立领照片缺少依据')
    return {'source': 'bound_supplier_cold_shoulder_shirt', 'productId': product['id'], 'sourceUrl': url,
            'schemaHash': meta['hash'], 'supplierModel': sku_model, 'observedAt': original['at'],
            'archiveSha256': hashlib.sha256(raw.encode()).hexdigest(),
            'photo': {'url': photo['url'], 'sha256': photo['sha256']},
            'style': 'Cold Shoulder Ribbed Top with Sheer Mesh Sleeves',
            'fit': {'raw': '宽松型', 'value': 'Relaxed'},
            'neck': {'rawTaxonomy': '圆领', 'sourceTitle': '立领露肩长袖', 'value': 'Mock Neck'},
            'sleeve': {'raw': '长袖', 'type': 'Cold Shoulder Sleeve', 'length': 'long_sleeve'}}


def append(user, job, folder, packet, product, write_json):
    source = packet['input']
    receipt = json.loads((folder / 'receipt.json').read_text('utf-8'))
    prepared = receipt.get('usPrepare') or {}
    meta = prepared.get('schemaObservation') or {}
    validation = prepared.get('schemaValidation') or {}
    required = {'Missing required property: ' + key for key in ('style', 'fit_type', 'neck', 'sleeve')}
    messages = {error.get('message') for error in validation.get('errors', [])}
    tank_required = {'Missing required property: ' + key for key in
                     ('style', 'fit_type', 'department', 'target_gender', 'age_range_description')}
    tank = messages == tank_required | {'Value does not satisfy schema rule: not'}
    if (any(row.get('accountId') != user for row in (job, source, receipt))
            or any(row.get('jobId') != job['id'] or row.get('productId') != job['productId'] for row in (source, receipt))
            or receipt.get('snapshotSha256') != source['sha256'] or receipt.get('phase') != 'us_preparation'
            or receipt.get('usPublish') or meta.get('country_code') != 'US' or meta.get('locale') != 'en_US'
            or meta.get('product_type_name') != 'SHIRT' or not meta.get('hash')
            or any(prepared.get(key) for key in ('saveIntendedAt', 'requestSent', 'submitted', 'response'))
            or validation.get('passed') is not False
            or not (messages == required or tank)):
        raise ValueError('只追加原美国上衣保存前的完整目录字段，保留旧预检回执')
    evidence = derive_tank(product, source, meta) if tank else derive(product, source, meta)
    updated = copy.deepcopy(packet)
    slot = updated['input'].setdefault('usPreparation', {})
    if 'shirtFacts' in slot:
        if slot['shirtFacts'] != evidence:
            raise ValueError('原上衣目录事实已冻结')
        return
    slot['shirtFacts'] = evidence
    identity = uuid.uuid4().hex
    kind = 'us_shirt_supplier_facts'
    write_json(folder / 'amendments' / (identity + '.json'), {
        'at': time.time(), 'kind': kind, 'evidence': evidence,
        'previousInput': packet, 'previousUsPreparation': prepared})
    write_json(folder / 'input.json', updated)
    job.setdefault('amendments', []).append({'id': identity, 'kind': kind, 'evidence': evidence})
