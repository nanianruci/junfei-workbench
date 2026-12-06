"""Catalogue facts from the frozen same-supplier quarter-zip observation."""
import hashlib
import json
import re


def derive(product, source, schema):
    goods = source.get('goods', {})
    text = str(goods.get('description', '')).replace('<br/>', '\n').replace('<br>', '\n')
    lines = text.splitlines()
    def line(label):
        values = [row[len(label)+1:].strip() for row in lines if row.startswith(label+':')]
        return values[0] if len(values) == 1 else ''
    style = line('Style')
    if not re.search(r'\bquarter[- ]zip\b', style, re.I):
        return None
    supplier = product.get('sourceImport', {}).get('supplier', {})
    attrs = supplier.get('attributes') or {}
    facts = source.get('publicationFacts') or {}
    bound = facts.get('boundSupplierSource') or {}
    url = goods.get('sourceUrl')
    digest = hashlib.sha256(json.dumps({'url': supplier.get('url'),
        'title': supplier.get('title'), 'attributes': attrs}, ensure_ascii=False,
        sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    fit_values = {'修身型': 'Slim', '宽松型': 'Loose', '合体型': 'Fitted', '直筒型': 'Straight'}
    raw_fit = attrs.get('版型')
    if (product.get('id') != source.get('productId') or product.get('cat') != '服装'
            or str(product.get('targetAudience', '')).lower() not in ('men', '男士', '男性')
            or not re.fullmatch(r'https://detail\.1688\.com/offer/\d+\.html', str(url))
            or product.get('sourceUrl') != url or supplier.get('url') != url
            or bound.get('source') != 'bound_supplier_source' or bound.get('sourceUrl') != url
            or bound.get('sourceFactsSha256') != digest or not supplier.get('retrievedAt')
            or attrs.get('货号') != facts.get('supplierModelNumber') or not attrs.get('货号')
            or attrs.get('领型') != '立领' or raw_fit not in fit_values
            or attrs.get('款式') != '套头' or attrs.get('袖长') != '长袖'
            or not re.search(r'男士|男式|男装', str(supplier.get('title', '')))
            or not re.search(r'\bmen(?:[\u2019\x27]s|s)?\b', str(goods.get('title', '')), re.I)
            or not re.search(r'stand[- ]collar', style, re.I)
            or not re.search(r'polyester', line('Material'), re.I)
            or not re.search(r'聚酯|涤纶', str(attrs.get('主面料成分', '')))
            or re.search(r'电池|电热|电加热|\bbattery\b|\belectric\b|\bheated\b',
                         str(supplier.get('title', ''))+' '+str(goods.get('title', '')), re.I)
            or schema.get('country_code') != 'US' or schema.get('locale') != 'en_US'
            or schema.get('product_type_name') != 'SWEATSHIRT' or not schema.get('hash')):
        raise ValueError('半拉链卫衣缺少原冻结同货源、男士立领、版型或普通无电服装依据')
    return {'source': 'bound_supplier_quarter_zip_sweatshirt', 'productId': product['id'],
        'sourceUrl': url, 'sourceFactsSha256': digest, 'schemaHash': schema['hash'],
        'observedAt': supplier['retrievedAt'], 'supplierModel': attrs['货号'],
        'frozenStyle': style, 'frozenMaterial': line('Material'),
        'neck': {'field': '领型', 'raw': '立领', 'value': 'Collared Neck'},
        'fit': {'field': '版型', 'raw': raw_fit, 'value': fit_values[raw_fit]},
        'wearer': {'department': 'Mens', 'gender': 'male', 'ageRange': 'Adult',
                   'source': 'same_supplier_mens_title_and_frozen_mens_product'},
        'dangerousGoods': {'value': 'not_applicable', 'supplierVerified': False,
                          'source': 'ordinary_unpowered_textile_catalogue_classification'},
        'batteriesRequired': {'value': False, 'supplierVerified': False,
                             'source': 'ordinary_unpowered_textile_catalogue_declaration'},
        'humanReviewed': False}
