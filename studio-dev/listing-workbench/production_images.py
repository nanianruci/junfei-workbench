"""Build the normal seven-image handoff using recorded supplier originals."""
import hashlib
import json
from contextlib import closing

import image_engine as engine
import image_engine_gallery as gallery
import variant_colours


def sources(product, key, groups):
    allowed = gallery.source_hash(product, key, groups)
    seen = set()
    for row in product.get('supplierColorReferences', []):
        url, sha = row.get('url', ''), row.get('sha256')
        if not variant_colours.has_reference(groups[key], url) or sha not in allowed or sha in seen:
            continue
        if url.startswith('/uploads/'):
            picture, actual = engine.asset(url)
            if actual != sha:
                raise ValueError('已保存供应商原图与原哈希不一致')
            if min(picture.size) < 800:
                continue
        seen.add(sha)
        yield url, sha


def local_source(url, sha):
    if url.startswith('/uploads/'):
        return url
    from image_provider import remote_reference
    from openai_image_provider import cache_image
    raw, _ = remote_reference(url)
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('远端原图与产品档案记录的哈希不一致')
    local = cache_image(raw)['url']
    if min(engine.asset(local)[0].size) < 800:
        raise ValueError('真实商品原图至少需要 800×800 像素')
    return local


def preflight(product):
    from garment_auto import category
    from shared_size_chart import from_product
    if category(product) == 'auto':
        raise ValueError('该商品需要先在商品作图中准备可交付图库；自动七图目前用于已识别的服装')
    groups = variant_colours.catalog(product)
    if not groups or any(not group['ready'] for group in groups.values()):
        raise ValueError('请先补齐真实颜色、尺码、子 SKU 和同款供货记录')
    master = variant_colours.resolve(groups, product.get('masterColor'))
    if not master:
        raise ValueError('请先核对母版颜色')
    evidence = gallery.current_size_evidence(product)
    chart = from_product({**product, 'supplierSizeEvidence': {
        **evidence, 'sourcePage': evidence.get('sourceUrl') or evidence.get('sourcePage')},
        'competitorSizeEvidence': None})
    chart['style'] = 'measurement-table-v1'
    gallery.size_checked(product, {'sizeChart': chart}, groups)
    return groups, master, chart


def candidates(product):
    with closing(engine.db()) as conn:
        rows = conn.execute('SELECT body FROM tasks WHERE product_id=? ORDER BY updated DESC', (product['id'],))
        return [json.loads(row[0]) for row in rows]


def fits_master(task, product, key, groups, chart):
    request = task['request']
    recipe = request.get('apparelSuite') or {}
    if (request.get('preserveSourcePixels') or not request.get('referenceSha256')
            or request['referenceSha256'][0] not in gallery.source_hash(product, key, groups)
            or request.get('lifestyleVarietyPolicy') != 'distinct-template-presentation-v1'):
        return False
    try:
        gallery.master_results(task, True)
        gallery.size_checked(product, recipe, groups)
    except ValueError:
        return False
    return (recipe['sizeChart']['rows'] == chart['rows'] and len(task['results']) == 7
            and all(result.get('review', {}).get('blocking') is False for result in task['results']))


def fits_main(task, product, key, groups):
    from image_engine_shared_main import verify
    if len(task.get('results', [])) != 1:
        return False
    try:
        result = task['results'][0]
        verify(task, result, product, key, groups, engine, gallery.source_hash)
        gallery.reviewed(task, result)
        return True
    except (ValueError, OSError, KeyError):
        return False


def obtain(job, product, key, groups, chart, tasks, master):
    count = 7 if master else 1
    hashes = gallery.source_hash(product, key, groups)
    request_id = hashlib.sha256(f"production:{job['id']}:{key}:{count}".encode()).hexdigest()
    matches = [task for task in tasks if task['requestId'] == request_id or (
        task['request'].get('mode') == 'suite' and task['request'].get('count') == count
        and (task['request'].get('referenceSha256') or [None])[0] in hashes)]
    for task in matches:
        if task['status'] == 'completed' and (
                fits_master(task, product, key, groups, chart) if master else fits_main(task, product, key, groups)):
            return task['id']
    for task in matches:
        if task['status'] not in engine.TERMINAL or task['status'] in ('submission_unknown', 'interrupted'):
            current = engine.poll(task['id'])
            if current['status'] not in engine.TERMINAL:
                return None
            raise ValueError('原作图任务待核对：' + task['id'] + ' · ' + (current.get('error') or current['status']))
    if matches:
        original = matches[0]
        raise ValueError('请在商品作图中处理原任务 ' + original['id'] + ' · ' + (original.get('error') or '现有成图未满足交付检查'))

    photos = list(sources(product, key, groups))
    if not photos:
        raise ValueError('缺少清晰且有原文件哈希的同色供应商图：' + groups[key]['color'])
    # Source roles beyond the actual primary remain unverified unless an original
    # image task has independently established their relationship.
    reference = local_source(*photos[0])
    counts = {'white': 1, 'seller': 2, 'ins': 3, 'size': 1} if master else {'white': 1}
    suite = {'counts': counts, 'shotOrder': gallery.ORDER if master else ['white'],
             'useLifestyleTemplates': master, 'artDirection': 'template-led-v1'}
    if master:
        suite['sizeChart'] = chart
    engine.start({'productId': product['id'], 'requestId': request_id, 'mode': 'suite',
                  'count': count, 'references': [reference], 'noText': False, 'apparelSuite': suite,
                  'sourceDetailPolicy': 'source-grounded-details-v1',
                  'sourceMainBackgroundPolicy': 'source-foreground-to-white-v1',
                  'brief': ('Show only the actual same-colour merchandise as the product. Preserve its visible structure, '
                            'material, pattern, colour, hems and cuffs. Keep the complete item on white, using the real '
                            'photo. For a full gallery use the original templates, two distinct supported details, '
                            'three distinct scenes, adults and presentations, and only verified size data. Use the '
                            'marketplace language for any buyer-facing text.')}, product)
    return None


def selection(job, product, prepared, checkpoint):
    groups, master, chart = prepared
    tasks = candidates(product)
    master_id = obtain(job, product, master, groups, chart, tasks, True)
    if not master_id:
        return None
    variants = []
    selection = {'masterTaskId': master_id, 'masterColorKey': master, 'variants': variants,
                 'variantImagePolicy': gallery.SHARED_SECONDARY}
    validation = gallery.digest([master_id, gallery.product_truth(product), chart])
    if job.get('masterValidation') != validation:
        gallery.freeze(selection, product, master_only=True)
        checkpoint(job, masterValidation=validation)
    for key in groups:
        if key == master:
            continue
        task_id = obtain(job, product, key, groups, chart, tasks, False)
        if not task_id:
            return None
        variants.append({'colorKey': key, 'slots': [{'taskId': task_id, 'resultIndex': 0}]})
    return selection
