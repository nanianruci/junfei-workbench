"""Trace a stale no-measurements draft to an existing verified supplier chart.

The caller first verifies the completed failed job and every returned receipt.
This module authorizes one factual input correction, never an editorial retry
with unchanged facts, and does not approve any generated copy.
"""
import hashlib
import json
import re


def table_digest(chart):
    return hashlib.sha256(json.dumps(chart, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def dimensions(chart):
    columns, rows = chart.get('columns'), chart.get('rows')
    if (str(chart.get('units', '')).casefold() != 'cm'
            or not isinstance(columns, list) or len(columns) < 2
            or not isinstance(rows, list) or not rows
            or any(not isinstance(row, list) or len(row) != len(columns)
                   or any(not str(value).strip() for value in row) for row in rows)):
        raise ValueError('原供应商实测表数据不完整')
    text = 'Garment measurements in cm; supplier size labels. Columns: ' + ' / '.join(columns)
    text += '. Rows: ' + '; '.join(' / '.join(map(str, row)) for row in rows) + '.'
    if chart.get('notes'):
        text += ' ' + chart['notes']
    return text


def verify(job, state, jobs):
    original = job['inputSnapshot']
    current = jobs.input_snapshot(state, jobs.product_for(state, job['productId']), job['market'])
    prior, updated = original['product'], current['product']
    scope = (updated.get('sourceFactCorrections') or {}).get('garmentMeasurements') or {}
    chart = updated.get('supplierSizeEvidence') or {}
    source = prior.get('sourceUrl')
    if (not source or chart != prior.get('supplierSizeEvidence')
            or chart.get('sourceKind') != 'supplier'
            or chart.get('sourcePage') != source or chart.get('sourceUrl') != source
            or not re.fullmatch(r'/uploads/[a-f0-9]+\.[A-Za-z0-9]+', str(chart.get('sourceImage', '')))
            or not re.fullmatch('[a-f0-9]{64}', str(chart.get('sha256', '')))
            or '未提供衣长、胸围等实测尺寸' not in prior.get('dimensions', '')
            or updated.get('dimensions') != dimensions(chart)
            or scope.get('previousJobId') != job['id']
            or scope.get('sourceUrl') != source or scope.get('sourceImage') != chart['sourceImage']
            or scope.get('sourceSha256') != chart['sha256']
            or scope.get('tableSha256') != table_digest(chart)
            or scope.get('previousDimensions') != prior['dimensions']
            or scope.get('correctedDimensions') != updated['dimensions']
            or not isinstance(scope.get('userInstruction'), str) or len(scope['userInstruction']) < 8):
        raise ValueError('实测资料纠正未绑定原任务、原货源、原表和实际文字差异')
    sizes = {value.strip() for value in str(updated.get('sizeNames', '')).split(',') if value.strip()}
    if not sizes or not sizes <= {str(row[0]) for row in chart['rows']}:
        raise ValueError('原供应商实测表未覆盖全部拟售尺码')
    old_corrections = prior.get('sourceFactCorrections') or {}
    new_corrections = updated.get('sourceFactCorrections') or {}
    if (old_corrections.get('garmentMeasurements')
            or {k: v for k, v in new_corrections.items() if k != 'garmentMeasurements'} != old_corrections):
        raise ValueError('尺码事实纠正已使用或其他纠正记录已变化')
    prior_review = prior.get('productionReview') or {}
    new_review = updated.get('productionReview') or {}
    if (new_review.get('publishReady') is not False
            or {k: v for k, v in prior_review.items() if k != 'remainingIssue'}
            != {k: v for k, v in new_review.items() if k != 'remainingIssue'}):
        raise ValueError('生产校验不能由事实修订改为通过')
    old_history = prior.get('productionFactHydrationHistory') or []
    new_history = updated.get('productionFactHydrationHistory') or []
    if not isinstance(new_history, list) or new_history[:len(old_history)] != old_history:
        raise ValueError('已有事实变更记录不得改写')
    ignored = {'dimensions', 'sourceFactCorrections', 'productionFactHydrationHistory', 'productionReview'}
    stable = lambda product: {key: value for key, value in product.items() if key not in ignored}
    if (stable(prior) != stable(updated) or original.get('copy') != current.get('copy')
            or original.get('review') != current.get('review')):
        raise ValueError('原商品或文案另有实质变化，不能重用尺码纠正入口')
    # Native asset loading checks the current account-local file, not a remote URL.
    import image_engine
    if image_engine.asset(chart['sourceImage'])[1] != chart['sha256']:
        raise ValueError('供应商实测表原图字节已变化')
    return {'previousJobId': job['id'], 'originalInputDigest': job['inputDigest'],
            'basis': scope, 'scope': 'stale_dimensions_to_existing_verified_supplier_table',
            'previousTaskHistoryPreserved': True}
