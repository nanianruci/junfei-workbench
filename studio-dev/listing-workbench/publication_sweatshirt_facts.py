"""Append catalog facts to the original failed pre-save US sweatshirt task."""

import copy
import hashlib
import json
import time
import uuid


def derive(product, source, schema):
    from publication_womens_half_zip import derive as womens_half_zip
    womens=womens_half_zip(product,source,schema)
    if womens is not None:return womens
    from publication_quarter_zip_sweatshirt import derive as quarter_zip
    quarter = quarter_zip(product, source, schema)
    if quarter is not None:
        return quarter
    supplier = product.get('sourceImport', {}).get('supplier', {})
    archived = product.get('selectionHandoff', {}).get('bundle', {}).get('supplier', {})
    raw = archived.get('rawObservation', {}).get('page', {}).get('text', '')
    goods, saved = source['goods'], source.get('publicationFacts', {})
    url = goods['sourceUrl']
    fields = [line.strip() for line in raw.splitlines() if line.strip()]
    def observations(label):
        return [fields[index + 1] for index, line in enumerate(fields[:-1]) if line == label]

    def observed(label):
        values = observations(label)
        return values[0] if len(values) == 1 else None

    description = goods['description'].splitlines()
    reversible_style = 'Reversible, hooded, mid-length jacket'
    if 'Style: ' + reversible_style in description:
        attrs = supplier.get('attributes', {})
        if (product['id'] != source.get('productId') or product.get('cat') != '服装' or not url
                or any(item.get('url') != url for item in (supplier, archived))
                or observed('货号') != saved.get('supplierModelNumber') or not observed('货号')
                or not archived.get('capturedAt') or attrs.get('领型') != '连帽' or '连帽' not in observations('领型')
                or attrs.get('版型') != '宽松型' or observed('版型') != '宽松型'
                or attrs.get('门襟') != '拉链' or observed('门襟') != '拉链'
                or attrs.get('面料名称') != '涤纶' or '涤纶' not in observations('面料名称')
                or 'Closure: Front zipper' not in description or 'Material: Polyester' not in description
                or saved.get('waterResistanceLevelSource', {}).get('basis', {}).get('classification') != 'ordinary_apparel'):
            raise ValueError('双面拉链款的原货源、目录版型或冻结商品资料未能核实')
        return {'source': 'bound_supplier_reversible_hooded_zip', 'productId': product['id'], 'sourceUrl': url,
                'schemaHash': schema['hash'], 'observedAt': archived['capturedAt'],
                'archiveTextSha256': hashlib.sha256(raw.encode()).hexdigest(), 'supplierModel': observed('货号'),
                'neck': {'field': '领型', 'raw': '连帽', 'value': 'Hooded Neck'},
                'fit': {'field': '版型', 'raw': '宽松型', 'value': 'Loose'},
                'style': {'value': reversible_style, 'closure': '拉链'},
                'dangerousGoods': {'value': 'not_applicable', 'source': 'ordinary_apparel_catalogue_classification',
                                   'material': '涤纶', 'supplierVerified': False}}

    material = '涤纶（聚酯纤维）:100%'
    if (product['id'] != source.get('productId') or product.get('cat') != '服装' or not url
            or any(item.get('url') != url for item in (supplier, archived))
            or observed('领型') != '带帽领' or observed('版型') != '宽松型' or observed('材质成分') != material
            or observed('货号') != saved.get('supplierModelNumber')
            or observed('洗涤方式') != '手洗' or saved.get('careInstructions') != 'Hand Wash Only'
            or 'Style: Hooded pullover with dropped shoulders' not in goods['description'].splitlines()
            or 'Material: 100% polyester' not in goods['description'].splitlines()
            or saved.get('waterResistanceLevelSource', {}).get('basis', {}).get('classification') != 'ordinary_apparel'
            or not archived.get('capturedAt')):
        raise ValueError('美国卫衣版型、领型或纤维缺少与原档案一致的同货源依据')
    return {'source': 'bound_supplier_sweatshirt_observation', 'productId': product['id'], 'sourceUrl': url,
            'schemaHash': schema['hash'], 'observedAt': archived['capturedAt'],
            'archiveTextSha256': hashlib.sha256(raw.encode()).hexdigest(),
            'neck': {'field': '领型', 'raw': '带帽领', 'value': 'Hooded Neck'},
            'fit': {'field': '版型', 'raw': '宽松型', 'value': 'Loose'},
            'dangerousGoods': {'value': 'not_applicable', 'source': 'ordinary_apparel_catalogue_classification',
                               'material': material, 'supplierVerified': False}}


def append(user, job, folder, packet, product, write_json):
    source = packet['input']
    receipt = json.loads((folder / 'receipt.json').read_text(encoding='utf-8'))
    prepared = receipt.get('usPrepare') or {}
    schema = prepared.get('schemaObservation') or {}
    if (any(row.get('accountId') != user for row in (job, source, receipt))
            or any(row.get('jobId') != job['id'] or row.get('productId') != job['productId'] for row in (source, receipt))
            or receipt.get('snapshotSha256') != source['sha256'] or receipt.get('phase') != 'us_preparation'
            or receipt.get('usPublish') or schema.get('country_code') != 'US' or schema.get('locale') != 'en_US'
            or schema.get('product_type_name') != 'SWEATSHIRT' or not schema.get('hash')
            or any(prepared.get(key) for key in ('saveIntendedAt', 'requestSent', 'submitted', 'response'))
            or prepared.get('schemaValidation', {}).get('passed') is not False):
        raise ValueError('只追加原美国卫衣预检缺项，禁止覆盖已保存或已提交的任务')
    evidence = derive(product, source, schema)
    updated = copy.deepcopy(packet)
    slot = updated['input'].setdefault('usPreparation', {})
    if 'sweatshirtFacts' in slot:
        if slot['sweatshirtFacts'] != evidence:
            raise ValueError('原卫衣属性依据不一致')
        return
    slot['sweatshirtFacts'] = evidence
    identity = uuid.uuid4().hex
    write_json(folder / 'amendments' / (identity + '.json'), {'at': time.time(), 'kind': 'us_sweatshirt_supplier_facts',
               'evidence': evidence, 'previousInput': packet, 'previousUsPreparation': prepared})
    write_json(folder / 'input.json', updated)
    job.setdefault('amendments', []).append({'id': identity, 'kind': 'us_sweatshirt_supplier_facts', 'evidence': evidence})
