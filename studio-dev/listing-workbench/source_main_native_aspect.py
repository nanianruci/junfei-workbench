"""Bounded native-aspect layout for a fully verified, narrow source garment.

No garment pixels, masks, QA thresholds, or prior failures are changed. This
implements the documented portrait-canvas option after square-only layout fails.
"""
import copy
import hashlib
import json
import math
import time
import uuid
from contextlib import closing

import cv2
import numpy as np
from PIL import Image

import source_main_measurement as measurement
from image_engine_suite_revision import digest, passed

POLICY = 'verified-source-native-aspect-layout-v1'
FIELD = 'sourceMainNativeAspectRecovery'
METHOD = 'automatic_native_aspect_crop_then_uniform_integer_lanczos'
GEOMETRY = 'original-white-native-aspect-framing-v1'


def eligible(base):
    request = base.get('request', {})
    rows = base.get('results', [])
    if (base.get('status') != 'needs_revision' or base.get('pending') or base.get('skuBinding')
            or request.get('mode') != 'suite' or request.get('count') != 1
            or request.get('mainProductionPolicy') != 'original-source-main-v1'
            or not request.get('sourceMainCompleteFramingRecovery') or request.get(FIELD)
            or request.get('sourceMainBackgroundPolicy') or len(rows) != 1
            or not measurement.verified(base.get('sourceMainMaskReviews', {}).get('0'))):
        return False
    result = rows[0]
    semantic = result.get('review', {}).get('semanticReview', {})
    composition = result.get('compositionReview', {})
    return (result.get('productionMethod') == 'verified-source-pixel-main-v1'
            and result.get('providerJobId') is None
            and semantic.get('blocking') is False and semantic.get('issues') == []
            and all(semantic.get(key) is True for key in
                    ('identityPreserved', 'sourceStructureMatched', 'patternPlacementMatched', 'sourceColourMatched'))
            and composition.get('pass') is False
            and {issue.get('code') for issue in composition.get('issues', [])} == {'SUBJECT_TOO_SMALL'}
            and result.get('sourcePixelMainProof', {}).get('taskId') == base.get('id')
            and measurement.verified(result.get('sourcePixelMainProof', {}).get('response')))


def frame(source, mask, independent_box, *, minimum_short_side=1600):
    if source.size != mask.size or type(minimum_short_side) is not int or not 64 <= minimum_short_side <= 4096:
        raise ValueError('原生比例取景尺寸无效')
    if (not isinstance(independent_box, list) or len(independent_box) != 4
            or any(type(v) not in (float, int) or not math.isfinite(v) or not 0 <= v <= 1 for v in independent_box)
            or not independent_box[0] < independent_box[2] or not independent_box[1] < independent_box[3]):
        raise ValueError('缺少原完整衣料的独立范围')
    rgb = np.asarray(source.convert('RGB'))
    border = np.concatenate((rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]))
    if not np.all(border.min(axis=1) >= 245):
        raise ValueError('原片边界不是中性白底，不能裁决原生比例')
    selected = np.asarray(mask.convert('L')) > 8
    ys, xs = np.nonzero(selected)
    w, h = source.size
    if len(xs) < w*h*.05:
        raise ValueError('完整衣料证据不足')
    bounds = [min(int(xs.min()), math.floor(independent_box[0]*w)),
              min(int(ys.min()), math.floor(independent_box[1]*h)),
              max(int(xs.max())+1, math.ceil(independent_box[2]*w)),
              max(int(ys.max())+1, math.ceil(independent_box[3]*h))]
    bw, bh = bounds[2]-bounds[0], bounds[3]-bounds[1]
    if max(bw, bh)/min(bw, bh) < 1.25:
        raise ValueError('原衣料并非狭长主体，不能使用原生比例接续')
    pad = math.ceil(max(bw, bh)*.03)
    box = [bounds[0]-pad, bounds[1]-pad, bounds[2]+pad, bounds[3]+pad]
    if not (0 <= box[0] < box[2] <= w and 0 <= box[1] < box[3] <= h):
        raise ValueError('原片缺少完整衣料与原安全边距')
    cw, ch = box[2]-box[0], box[3]-box[1]
    # Integer scaling makes scaleX == scaleY exact, including pixel-grid rounding.
    scale = math.ceil(minimum_short_side/min(cw, ch))
    size = [cw*scale, ch*scale]
    if max(size) > 4096:
        raise ValueError('原生比例超出既定交付尺寸，不能拉伸或裁衣料')
    output = source.convert('RGB').crop(tuple(box)).resize(tuple(size), Image.Resampling.LANCZOS)
    geometry = {'version': GEOMETRY, 'method': METHOD, 'sourceSize': [w, h], 'sourceBox': box,
                'detectedGarmentBounds': bounds, 'independentGarmentBox': independent_box,
                'safetyMarginPixels': pad, 'marginRatio': .03, 'outputSize': size,
                'minimumShortSide': minimum_short_side, 'scaleX': scale, 'scaleY': scale,
                'stretched': False, 'selectedGarmentPixelsLost': 0, 'generatedPixelsAdded': 0,
                'manualCoordinates': False, 'sourceRgbInsideCropUnchanged': True,
                'backgroundReplacement': False}
    return output, geometry


def reconstruct(source, mask, geometry):
    if geometry.get('version') != GEOMETRY or geometry.get('method') != METHOD:
        raise ValueError('未知原生比例来源')
    output, actual = frame(source, mask, geometry.get('independentGarmentBox'),
                           minimum_short_side=geometry.get('minimumShortSide'))
    if geometry != actual:
        raise ValueError('原生比例几何不能从原衣料完整重放')
    return output


def derive(scope, source, source_sha, engine):
    base = engine.get(scope['sourceTaskId'])
    if not eligible(base) or digest(base) != scope['baseDigest']:
        raise ValueError('原方形排版失败或完整核实记录已变化')
    record = base['results'][0]['sourcePixelMainProof']
    measurement.verify(record, engine)
    mask, mask_sha = engine.asset(record['sourceMaskUrl'])
    if source_sha != record['sourceSha256'] or mask_sha != record['sourceMaskSha256']:
        raise ValueError('原片或已核实衣料选区变化')
    output, geometry = frame(source, mask, record['geometry']['independentGarmentBox'])
    if geometry != scope['geometry']:
        raise ValueError('原生比例与原接续意图不符')
    eroded = Image.fromarray(cv2.erode((np.asarray(mask.convert('L')) > 240).astype('uint8'),
                                      np.ones((3, 3), dtype='uint8'))*255)
    mapped = eroded.crop(tuple(geometry['sourceBox'])).resize(output.size, Image.Resampling.NEAREST)
    overlay = source.convert('RGB').copy()
    overlay.paste('#ff1478', (0, 0, *source.size), mask.convert('L').point(lambda v: round(v*.38)))
    proof = copy.deepcopy(base['sourceMainArtifacts']['0']['proof'])
    proof.update(geometry=geometry, selection={'method': POLICY, 'originalMaskSha256': mask_sha,
                 'maskPixelsChanged': 0, 'manualCoordinates': False})
    return output, mask, mapped, overlay, proof


def start(data, product, engine):
    scope = data.get('sourceMainContextRecovery')
    if (set(data) != {'productId', 'sourceMainContextRecovery'} or data['productId'] != product['id']
            or not isinstance(scope, dict) or set(scope) != {'sourceTaskId'}):
        raise ValueError('原生比例仅接续原记录，不接受尺寸、点位或蒙版输入')
    with engine.LOCK, closing(engine.db()) as db:
        base = engine.get(scope['sourceTaskId'])
        if base.get('productId') != product['id'] or not eligible(base):
            raise ValueError('原图未完成全部真实保真检查，或原生比例接续已经用过')
        source_sha = base['request']['referenceSha256'][0]
        rid = hashlib.sha256((POLICY+':'+product['id']+':'+source_sha).encode()).hexdigest()
        old = db.execute('SELECT body FROM tasks WHERE request_id=?', (rid,)).fetchone()
        if old:
            task = json.loads(old[0])
            if task['request'][FIELD]['sourceTaskId'] != base['id']:
                raise ValueError('同原片已有其他原生比例接续，只查询原任务')
            return task
        for raw, in db.execute('SELECT body FROM tasks WHERE product_id=?', (product['id'],)):
            req = json.loads(raw).get('request', {})
            if req.get(FIELD) and req.get('referenceSha256', [None])[0] == source_sha:
                raise ValueError('同原片已经使用原生比例接续，不换任务号重试')
        engine.assert_assets(base)
        record = base['results'][0]['sourcePixelMainProof']
        measurement.verify(record, engine)
        source, actual_sha = engine.asset(record['sourceUrl'])
        mask, _ = engine.asset(record['sourceMaskUrl'])
        if base['request']['references'] != [record['sourceUrl']] or actual_sha != source_sha:
            raise ValueError('原照片与原任务冻结来源不同')
        _, geometry = frame(source, mask, record['geometry']['independentGarmentBox'])
        engine.require_codex()
        request = copy.deepcopy(base['request'])
        request[FIELD] = {'version': POLICY, 'sourceTaskId': base['id'], 'baseDigest': digest(base),
            'geometry': geometry, 'originalImageSha256': record['imageSha256'],
            'originalMaskSha256': record['sourceMaskSha256'], 'maximumNativeAspectLayouts': 1,
            'newImageGenerations': 0, 'newSourceAnalyses': 0, 'newPlanningCalls': 0,
            'oldFailuresAndCountsPreserved': True, 'qualityThresholdsChanged': False}
        request['brief'] += ('\nNATIVE-ASPECT PHOTO LAYOUT: Retain the original full front photograph, '
            'the independently verified complete garment mask and its three-percent safety margin. '
            'Use the automatic garment-bounds portrait canvas and one exact uniform integer scale. '
            'The source camera, garment RGB and mask are unchanged. No square canvas is required '
            'for this photographic derivative. Apply every original fidelity and numeric QA gate.')
        task = copy.deepcopy(base)
        history = {'sourceTaskId': base['id'], 'results': copy.deepcopy(base['results']),
                   'artifacts': copy.deepcopy(base['sourceMainArtifacts']),
                   'maskReviews': copy.deepcopy(base['sourceMainMaskReviews'])}
        for key in ('error', 'completed', 'leaseUntil', 'sourceMainProductionStarted',
                    'sourceMainArtifacts', 'sourceMainMaskReviews'):
            task.pop(key, None)
        task.setdefault('sourceMainNativeAspectHistory', []).append(history)
        task.update(id=uuid.uuid4().hex, requestId=rid, signature=digest(request), request=request,
                    status='queued', created=time.time(), results=[])
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task, engine):
    from image_engine_source_main import produce
    scope = task['request'][FIELD]
    base = engine.get(scope['sourceTaskId'])
    if not eligible(base) or digest(base) != scope['baseDigest']:
        raise ValueError('原方形排版失败记录发生变化，不重复调用')
    shot = copy.deepcopy(base['results'][0]['shot'])
    shot['camera'] = ('Preserve the actual original front view. Use the complete verified source '
                      'garment bounds, original safety margin and a native portrait canvas; uniform scaling only.')
    task['plan']['shots'][0] = shot
    source = task['request']['references'][shot['sourceIndex']]
    result = produce(task, shot, source, engine)
    task['results'] = [result]; engine.save(task)
    engine.review(task, result, source); engine.save(task)
    task['sourceMainAudit'] = {'method': POLICY, 'originalTaskId': base['id'],
        'newImageGenerations': 0, 'newSourceAnalyses': 0, 'newPlanningCalls': 0,
        'newNativeAspectLayouts': 1, 'newIndependentMaskReviews': 1, 'newCompleteImageReviews': 1,
        'originalFramingCorrections': base['request']['sourceMainCompleteFramingRecovery']['maximumFramingCorrections'],
        'oldFailuresAndCountsPreserved': True, 'sourceMaskPixelsChanged': 0,
        'qualityThresholdsChanged': False, 'furtherAutomaticRetryAllowed': False}
    task.update(status='completed' if passed(result) else 'needs_revision', completed=time.time())
    task.pop('pending', None); engine.save(task)
