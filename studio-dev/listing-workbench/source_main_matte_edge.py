"""Recover a failed white composite with photographed scene spill below the garment."""
import copy
import hashlib
import json
import math
import time
import uuid
from contextlib import closing

import numpy as np
from PIL import Image

import source_main_cutout as cutout
import source_main_foreground_context as context
from image_engine_suite_revision import digest


POLICY = 'source-matte-below-garment-scene-edge-v1'
FIELD = 'sourceMainMatteEdgeRecovery'
FAILED_FLAGS = {'whiteBackgroundCorrect', 'backgroundRemovedCleanly'}


def eligible(base):
    req = base.get('request', {})
    review = base.get('sourceMainMaskReviews', {}).get('0', {})
    artifacts = base.get('sourceMainArtifacts', {})
    issues = review.get('issues') or []
    return (base.get('status') == 'failed' and req.get('mode') == 'suite' and req.get('count') == 7
            and req.get('sourceMainBackgroundPolicy') == cutout.POLICY and not req.get(FIELD)
            and base.get('sourceMainMaskReviewContextVersion') == context.POLICY
            and base.get('sourceMainProductionStarted') == {'0': True}
            and set(artifacts) == {'0'} and not artifacts['0'].get('geometry')
            and not any(base.get(key) for key in ('results', 'attempts', 'pending', 'providerJobId', 'automaticCorrections'))
            and len(base.get('plan', {}).get('shots', [])) == 7 and bool(base.get('plannerProposal'))
            and cutout.valid_box(review.get('garmentBox'))
            and all(review.get(flag) is (flag not in FAILED_FLAGS) for flag in cutout.FLAGS)
            and len(issues) == 1 and isinstance(issues[0], str)
            and all(word in issues[0].casefold() for word in ('warm', 'fring', 'jeans', 'edge', 'lower-left')))


def refine(source, mask, alpha, box):
    if not cutout.valid_box(box) or source.size != alpha.size or source.size != mask.size:
        raise ValueError('原片、前景和衣料边界尺寸不一致')
    before = np.asarray(alpha.convert('L'))
    rgb = np.asarray(source.convert('RGB'), dtype=np.int16)
    after = before.copy()
    first_row = math.ceil(box[3] * source.height) + 1
    for y in range(first_row, source.height):
        foreground = np.flatnonzero(before[y] > 0)
        if not len(foreground):
            continue
        for x in range(int(foreground[0]), min(source.width, int(foreground[0]) + 10)):
            r, g, b = rgb[y, x]
            if before[y, x] == 0 or before[y, x] > 150 or r - g < 5 or r - b < 12:
                break
            after[y, x] = 0
    changed = (before != after)
    rows, cols = np.nonzero(changed)
    if not 0 < len(rows) <= before.size * .0025 or np.any(changed & (np.asarray(mask.convert('L')) > 0)):
        raise ValueError('背景消边未局限于独立核实的衣料以外暗边')
    stats = {'pixels': len(rows), 'minChangedRow': int(rows.min()), 'maxChangedAlpha': int(before[rows, cols].max()),
             'inputAlphaPixelsSha256': hashlib.sha256(before.tobytes()).hexdigest(),
             'outputAlphaPixelsSha256': hashlib.sha256(after.tobytes()).hexdigest()}
    return Image.fromarray(after), stats


def replay(record, engine, source, mask, alpha):
    proof = record['backgroundMatte']['edgeCleanup']
    base = engine.get(proof['sourceTaskId'])
    if not eligible(base) or digest(base) != proof['baseDigest']:
        raise ValueError('原独立白底失败回执发生变化')
    old = base['sourceMainArtifacts']['0']
    flags = base['sourceMainMaskReviews']['0']
    if (proof['version'] != POLICY or record['sourceSha256'] != old['sourceSha256']
            or record['sourceMaskSha256'] != old['files']['sourceMask']['sha256']
            or {key: value for key, value in record['backgroundMatte'].items() if key != 'edgeCleanup'} != old['backgroundMatte']):
        raise ValueError('消边证明与实际原片和选区不一致')
    cleaned, stats = refine(source, mask, alpha, flags['garmentBox'])
    if (stats != proof['alphaChanges'] or not cutout.verified(record['response'])
            or math.ceil(record['response']['garmentBox'][3] * source.height) >= stats['minChangedRow']):
        raise ValueError('白底消边未通过独立产品完整性检查或不能按原输入重放')
    return cleaned


def start(data, product, engine):
    import image_engine_gallery as gallery
    import source_detail_contract

    parent_id = data.get(FIELD)
    if set(data) != {'productId', FIELD} or data['productId'] != product['id'] or not isinstance(parent_id, str):
        raise ValueError('白底消边仅接续一个实际原套图任务')
    key = hashlib.sha256((POLICY + ':' + product['id'] + ':' + parent_id).encode()).hexdigest()
    with engine.LOCK, closing(engine.db()) as conn:
        saved = conn.execute('SELECT body FROM tasks WHERE request_id=?', (key,)).fetchone()
        if saved:
            return json.loads(saved[0])
        base = engine.get(parent_id)
        if base.get('productId') != product['id'] or not eligible(base):
            raise ValueError('原失败包含白底外缘残色以外的问题或已有接续')
        engine.assert_assets(base)
        req = copy.deepcopy(base['request'])
        source_detail_contract.assert_contract(base['sourceDetailContract'], req['referenceSha256'])
        groups = gallery.variant_colours.catalog(product)
        colour = gallery.variant_colours.resolve(groups, product.get('masterColor'))
        if base['sourceMainArtifacts']['0']['sourceSha256'] not in gallery.source_hash(product, colour, groups):
            raise ValueError('主图不是当前母版颜色的真实原片')
        gallery.size_checked(product, req['apparelSuite'], groups)
        source, mask, _, files = context.checked_artifacts(base, engine)
        alpha, _ = engine.asset(files['foregroundAlpha']['url'])
        box = base['sourceMainMaskReviews']['0']['garmentBox']
        cleaned, stats = refine(source, mask, alpha, box)
        cutout.framed(cutout.white_composite(source, cleaned), mask, box)
        engine.require_codex()
        req[FIELD] = {'version': POLICY, 'sourceTaskId': parent_id, 'baseDigest': digest(base), 'alphaChanges': stats}
        req['reusedPlan'] = {'proposal': copy.deepcopy(base['plannerProposal'])}
        task = copy.deepcopy(base)
        for field in ('error', 'completed', 'leaseUntil'):
            task.pop(field, None)
        task.update(id=uuid.uuid4().hex, requestId=key, signature=digest(req), request=req, status='queued', created=time.time())
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])


def produce(task, shot, source_url, engine):
    import image_engine_source_main

    proof = task['request'][FIELD]
    base = engine.get(proof['sourceTaskId'])
    if (shot['index'] != 0 or task.get('sourceMatteEdgeReviewStarted') or not eligible(base)
            or digest(base) != proof['baseDigest'] or source_url != base['sourceMainArtifacts']['0']['sourceUrl']):
        raise ValueError('原片消边接续上下文变化或已发起独立审核，请核对已有回执')
    source, mask, _, files = context.checked_artifacts(base, engine)
    alpha, _ = engine.asset(files['foregroundAlpha']['url'])
    old_review = base['sourceMainMaskReviews']['0']
    cleaned, stats = refine(source, mask, alpha, old_review['garmentBox'])
    if stats != proof['alphaChanges']:
        raise ValueError('白底消边像素变化无法重放')
    white = cutout.white_composite(source, cleaned)
    files.update(foregroundAlpha=engine.cache(cleaned), whiteComposite=engine.cache(white))
    artifact = task['sourceMainArtifacts']['0']
    artifact.update(files=files)
    artifact['backgroundMatte']['edgeCleanup'] = copy.deepcopy(proof)
    adapted = image_engine_source_main.source_shot(shot)
    adapted['sourceMainBackgroundPolicy'] = cutout.POLICY
    shot.clear()
    shot.update(adapted)
    task['sourceMatteEdgeReviewStarted'] = True
    task['sourceMainMaskReviewContextVersion'] = POLICY
    task['sourceMainMaskReviewHistory'] = [{'sourceTaskId': base['id'], 'response': old_review, 'originalError': base['error']}]
    engine.save(task)
    response = engine.json_model(context.instruction(), {'kind': artifact['kind'], 'sourceSha256': artifact['sourceSha256'],
        'sourceSize': list(source.size), 'backgroundPolicy': cutout.POLICY, 'reviewContextPolicy': POLICY},
        [source_url, files['sourceMask']['url'], files['overlay']['url'], files['foregroundAlpha']['url'], files['whiteComposite']['url']],
        'independent_source_matte_edge_verification')
    task['sourceMainMaskReviews']['0'] = response
    engine.save(task)
    if (not cutout.verified(response)
            or math.ceil(response['garmentBox'][3] * source.height) >= stats['minChangedRow']):
        raise ValueError('原片白底残色或商品完整性复审未通过：' + '；'.join(response.get('issues') or ['边缘与衣料独立范围相交']))
    return cutout.finish(task, shot, source_url, mask, white, response, engine)
