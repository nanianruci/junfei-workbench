"""One bounded reframing of an incomplete, already-white product photograph."""
import copy
import hashlib
import json
import time
import uuid
from contextlib import closing

import cv2
import numpy as np
from PIL import Image

from image_engine_suite_revision import digest
import source_main_measurement as measurement

POLICY = 'original-white-complete-silhouette-framing-v1'
FIELD = 'sourceMainCompleteFramingRecovery'


def eligible(base):
    request = base.get('request', {})
    review = base.get('sourceMainMaskReviews', {}).get('0', {})
    artifact = base.get('sourceMainArtifacts', {}).get('0', {})
    return (base.get('status') == 'failed' and request.get('count') == 1
            and request.get('mode') == 'suite' and request.get('mainProductionPolicy') == 'original-source-main-v1'
            and not any(request.get(key) for key in (FIELD, 'sourceMainSelectionRecovery', 'sourceMainBackgroundPolicy',
                                                     'recheckWhiteSourceMeasurement', 'recheckSourceMaterialMask'))
            and not any(base.get(key) for key in ('pending', 'results', 'attempts', 'automaticCorrections', 'skuBinding'))
            and base.get('sourceMainProductionStarted') == {'0': True}
            and bool(base.get('sourceDetailContract'))
            and bool(base.get('plannerProposal')) and len(base.get('plan', {}).get('shots', [])) == 1
            and artifact.get('proof', {}).get('version') == 'source-pixel-main-geometry-v2-component-evidence'
            and review.get('completeVisibleGarmentRetained') is False and bool(review.get('issues'))
            and all(review.get(key) is True for key in measurement.FLAGS if key != 'completeVisibleGarmentRetained'))


def candidate(source, old_mask):
    """Find the connected, contrasting object inside a uniform white border."""
    from image_main_framing import frame

    if source.size != old_mask.size or source.width != source.height:
        raise ValueError('完整原片取景只接续同尺寸方形原片')
    rgb = np.asarray(source.convert('RGB'))
    border = np.concatenate((rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]))
    if not np.all(border.min(axis=1) >= 245):
        raise ValueError('原照片边界包含非白色内容，不能推断完整独立商品')
    contrast = (255 - rgb.astype(np.int16)).max(axis=2) > 30
    count, labels, stats, _ = cv2.connectedComponentsWithStats(contrast.astype('uint8'), connectivity=8)
    if count < 2:
        raise ValueError('白底原片没有可辨认的完整商品轮廓')
    largest = 1 + int(stats[1:, cv2.CC_STAT_AREA].argmax())
    selected = labels == largest
    old = np.asarray(old_mask.convert('L')) > 240
    # The silhouette is a hypothesis, requiring a fresh independent ownership review.
    if not old.any() or np.count_nonzero(old & selected) / np.count_nonzero(old) < .95:
        raise ValueError('完整轮廓没有覆盖原已核实衣料，保留原失败')
    mask = Image.fromarray(selected.astype('uint8') * 255)
    ys, xs = np.nonzero(selected)
    bounds = [xs.min() / source.width, ys.min() / source.height,
              (xs.max() + 1) / source.width, (ys.max() + 1) / source.height]
    output, geometry = frame(source, mask, [float(value) for value in bounds], margin_ratio=.03)
    eroded = cv2.erode(selected.astype('uint8'), np.ones((3, 3), dtype='uint8'))
    mapped = Image.fromarray(eroded * 255).crop(tuple(geometry['sourceBox'])).resize(output.size, Image.Resampling.NEAREST)
    overlay = source.convert('RGB').copy()
    overlay.paste('#ff1478', (0, 0, *source.size), mask.point(lambda value: round(value * .38)))
    return output, mask, mapped, overlay, geometry


def derive(scope, source, source_sha, engine):
    base = engine.get(scope['sourceTaskId'])
    if not eligible(base) or digest(base) != scope['baseDigest']:
        raise ValueError('原片完整性失败记录已变化')
    artifact = base['sourceMainArtifacts']['0']
    old_mask, sha = engine.asset(artifact['files']['sourceMask']['url'])
    if source_sha != artifact['sourceSha256'] or sha != artifact['files']['sourceMask']['sha256']:
        raise ValueError('原片或原选区字节已变化')
    output, mask, mapped, overlay, geometry = candidate(source, old_mask)
    if hashlib.sha256(mask.tobytes()).hexdigest() != scope['candidateMaskPixelSha256']:
        raise ValueError('自动完整轮廓不能按原证据重放')
    proof = copy.deepcopy(artifact['proof'])
    proof.update(geometry=geometry, selection={'method': POLICY, 'manualCoordinates': False},
                 noise={'method': POLICY, 'originalTaskId': base['id'], 'independentOwnershipRequired': True})
    return output, mask, mapped, overlay, proof


def start(data, product, engine):
    scope = data.get('sourceMainSelectionRecovery')
    if (set(data) != {'productId', 'sourceMainSelectionRecovery'} or data['productId'] != product['id']
            or not isinstance(scope, dict) or set(scope) != {'sourceTaskId'}):
        raise ValueError('完整原片取景仅接续原任务，不接受手绘范围或蒙版')
    request_id = hashlib.sha256((POLICY + ':' + scope['sourceTaskId']).encode()).hexdigest()
    with engine.LOCK, closing(engine.db()) as db:
        existing = db.execute('SELECT body FROM tasks WHERE request_id=?', (request_id,)).fetchone()
        if existing:
            task = json.loads(existing[0])
            if task['productId'] != product['id']:
                raise ValueError('原恢复任务不属于当前商品')
            return task
        base = engine.get(scope['sourceTaskId'])
        if base.get('productId') != product['id'] or not eligible(base):
            raise ValueError('原白底任务没有唯一可接续的完整取景失败')
        engine.assert_assets(base)
        import source_detail_contract
        source_detail_contract.assert_contract(base['sourceDetailContract'], base['request']['referenceSha256'])
        for file in base['sourceMainArtifacts']['0']['files'].values():
            if engine.asset(file['url'])[1] != file['sha256']:
                raise ValueError('原选区失败证据字节已变化')
        for raw, in db.execute('SELECT body FROM tasks WHERE product_id=?', (product['id'],)):
            request = json.loads(raw).get('request', {})
            if request.get(FIELD) and request.get('referenceSha256') == base['request']['referenceSha256']:
                raise ValueError('该原片已经使用完整取景纠正，只查询原结果')
        artifact = base['sourceMainArtifacts']['0']
        source, source_sha = engine.asset(artifact['sourceUrl'])
        old_mask, _ = engine.asset(artifact['files']['sourceMask']['url'])
        if source_sha != artifact['sourceSha256']:
            raise ValueError('原商品照片已变化')
        if (base['request']['references'] != [artifact['sourceUrl']]
                or base['request']['referenceSha256'] != [source_sha]):
            raise ValueError('恢复原片与冻结的唯一来源不一致')
        _, mask, _, _, _ = candidate(source, old_mask)
        engine.require_codex()
        request = copy.deepcopy(base['request'])
        request[FIELD] = {'policy': POLICY, 'sourceTaskId': base['id'], 'baseDigest': digest(base),
                          'candidateMaskPixelSha256': hashlib.sha256(mask.tobytes()).hexdigest(),
                          'maximumFramingCorrections': 1, 'newImageGenerations': 0,
                          'newSourceAnalyses': 0, 'qualityThresholdsChanged': False}
        request['reusedPlan'] = {'proposal': copy.deepcopy(base['plannerProposal'])}
        task = copy.deepcopy(base)
        for key in ('error', 'completed', 'leaseUntil', 'sourceMainProductionStarted', 'sourceMainArtifacts', 'sourceMainMaskReviews'):
            task.pop(key, None)
        task['sourceMainFramingHistory'] = [{'sourceTaskId': base['id'], 'error': base.get('error'),
                                            'artifacts': copy.deepcopy(base['sourceMainArtifacts']),
                                            'maskReviews': copy.deepcopy(base['sourceMainMaskReviews'])}]
        task.update(id=uuid.uuid4().hex, requestId=request_id, request=request, signature=digest(request),
                    status='queued', created=time.time())
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])
