"""Remove an unsupported unit count from two returned stages, retaining their receipts."""
import copy
import hashlib
import json
import re

import provider

SCOPE = 'continue_returned_unknown_quantity_format'


def normalized(record, contents, market):
    """Only remove the explicit one-unit packaging token; never rewrite a product fact."""
    if market not in ('US', 'UK') or provider.confirmed_package_quantity(contents) is not None:
        raise ValueError('仅适用于美英未知包装数量')
    value = provider.response_json(record['response'])
    try:
        provider.format_listing_description(value['description'], contents, market)
    except ValueError as error:
        if str(error) != '包装数量缺少依据，产品描述应使用无数量包装行':
            raise
    else:
        raise ValueError('原返回描述没有此未知数量失败')
    original = copy.deepcopy(value)
    changes = []
    rules = [
        (r'(?m)^1\s+Pcs\s*[x×]\s+(?=\S)', 'Product: '),
        (r'(?m)^1\s*件\s*[x×]\s+(?=\S)', '产品：'),
        (r'(?i)(\bPackage contents:\s*)one\s+(?=\S)', r'\1'),
        (r'(?i)(\bThe package contains\s+)one\s+(?=\S)', r'\1'),
        (r'(包装内容[：:]\s*|包装内含)一件(?=\S)', r'\1'),
    ]
    def edit(parent, key, path):
        if not isinstance(parent, dict) or not isinstance(parent.get(key), str):
            return
        before = parent[key];after = before
        for pattern, replacement in rules:
            after, count = re.subn(pattern, replacement, after)
            if count:
                changes.append({'path':path,'pattern':pattern,'count':count})
        parent[key] = after
    for key in ('description', 'bullets', 'zh'):
        edit(value, key, key)
    for key in ('description', 'bullets'):
        edit(value.get('translations'), key, 'translations.'+key)
    provider.format_listing_description(value['description'], contents, market)
    if original == value or any(re.search(r'(?im)^\d+\s*(?:Pcs|件)\s*[x×]|(?:package contents:|the package contains)\s*(?:one|two|\d+)\b|(?:包装内容[：:]|包装内含)\s*(?:一件|两件|\d+件)', str(v))
                                for k,v in value.items() if k in ('description','bullets','zh','translations')):
        raise ValueError('数量规范化未完整且唯一地去除无依据包装计数')
    derived = copy.deepcopy(record['response'])
    derived['choices'][0]['message']['content'] = json.dumps(value, ensure_ascii=False)
    proof = {'originalContentSha256':hashlib.sha256(json.dumps(original,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
             'derivedContentSha256':hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
             'changes':changes,'kind':'deterministic_removal_of_unverified_unit_count',
             'originalProviderReceiptChanged':False,'newInitialCalls':0,'newPolishCalls':0,'newRepairCalls':0}
    return derived, proof


def prepare(job, state, records, jobs):
    product = jobs.product_for(state, job['productId'])
    snapshot = jobs.input_snapshot(state, product, job['market'])
    evidence = product.get('packageContentsEvidence', {})
    supplier = product.get('sourceImport', {}).get('supplier', {})
    if (snapshot != job['inputSnapshot'] or jobs.digest(snapshot) != job['inputDigest']
            or evidence.get('quantityVerified') is not False
            or evidence.get('sourceUrl') != supplier.get('url') or not supplier.get('url')
            or not evidence.get('observedAt') or not evidence.get('raw')
            or provider.confirmed_package_quantity(product.get('packageContents')) is not None):
        raise ValueError('原资料变化或缺少明确未知包装数量的来源记录')
    proof = {}
    for stage, record in records.items():
        _, proof[stage] = normalized(record, product.get('packageContents'), job['market'])
    return snapshot, proof
