"""Remeasure a white knit garment on an already-white mannequin photograph."""
import copy
import hashlib
import json
import time
import uuid
from contextlib import closing

import cv2
import numpy as np
from PIL import Image

import source_main_measurement as measurement
from image_engine_suite_revision import digest


POLICY = 'neutral-knit-texture-measurement-on-original-white-v1'
FIELD = 'recheckSourceMaterialMask'


def eligible(base):
    request = base.get('request', {})
    artifact = base.get('sourceMainArtifacts', {}).get('0', {})
    review = base.get('sourceMainMaskReviews', {}).get('0', {})
    rejected = {'maskOnlyTargetGarment', 'maskExcludesSkinShoesBagAndOtherClothes', 'selectedPixelsSupportedBySource'}
    text = ' '.join(review.get('issues', [])).casefold()
    return (base.get('status') == 'failed' and request.get('count') == 7 and request.get('mode') == 'suite'
            and request.get('mainProductionPolicy') == 'original-source-main-v1'
            and request.get('fidelityPolicy', {}).get('garmentKind') == 'upper'
            and not any(request.get(key) for key in ('sourceMainBackgroundPolicy', 'sourceMainSelectionRecovery', FIELD))
            and not any(base.get(key) for key in ('results', 'attempts', 'pending', 'providerJobId', 'automaticCorrections'))
            and base.get('sourceMainProductionStarted') == {'0': True}
            and len(base.get('plan', {}).get('shots', [])) == 7 and bool(base.get('plannerProposal'))
            and artifact.get('proof', {}).get('geometry', {}).get('version') == 'original-white-rectangular-framing-v1'
            and all(review.get(flag) is (flag not in rejected) for flag in measurement.FLAGS)
            and all(phrase in text for phrase in ('mannequin', 'shoulder', 'ribbed', 'missing', 'selection')))


def candidate(original, original_mask, geometry):
    import garment_auto
    from source_main_rectangular import reconstruct

    with garment_auto.LOCK:
        parser = garment_auto.parser()
        cloth = parser.predict(original)
        manifest = copy.deepcopy(parser.manifest)
    rgb = np.asarray(original.convert('RGB'), dtype=np.uint8)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    variance = cv2.blur(gray ** 2, (11, 11)) - cv2.blur(gray, (11, 11)) ** 2
    neutral = (rgb.max(axis=2) - rgb.min(axis=2)) < 10
    selected = ((cloth == 1) & neutral & (rgb.mean(axis=2) < 247) & (variance > 1.3 ** 2))
    mask = cv2.morphologyEx(selected.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    noise = np.flatnonzero((stats[:, cv2.CC_STAT_AREA] < 70) & (np.arange(count) != 0))
    mask[np.isin(labels, noise)] = 0
    left, top, right, bottom = geometry['detectedGarmentBounds']
    bounded = np.zeros_like(mask)
    bounded[top:bottom, left:right] = mask[top:bottom, left:right]
    source_mask = Image.fromarray(bounded * 255)
    output = reconstruct(original, original_mask, geometry)
    core = cv2.erode(bounded, np.ones((3, 3), np.uint8)) * 255
    mapped = Image.fromarray(core).crop(tuple(geometry['sourceBox'])).resize(output.size, Image.Resampling.NEAREST)
    if not .25 <= np.asarray(mapped).mean() / 255 <= .95:
        raise ValueError('纹理和颜色支持的独立衣料面积不足，未发起复审')
    stats = {'maskPixelsSha256': hashlib.sha256(source_mask.tobytes()).hexdigest(),
             'model': manifest, 'nativeRGBEdited': False, 'usedManualCoordinates': False}
    return output, source_mask, mapped, stats


def original_artifact(scope, engine):
    base = engine.get(scope['sourceTaskId'])
    if scope['version'] != POLICY or not eligible(base) or digest(base) != scope['baseDigest']:
        raise ValueError('原白底取景独立失败回执已经变化')
    return base['sourceMainArtifacts']['0']


def framing_mask(artifact, engine):
    file = artifact['files']['sourceMask']
    original, sha = engine.asset(file['url'])
    if sha != file['sha256']:
        raise ValueError('原白底取景坐标证据已变化')
    return original


def verify(record, engine, source, actual_mask):
    scope = record['sourceMaterialMask']
    old = original_artifact(scope, engine)
    old_photo = old['files']['image']
    if (record['sourceSha256'] != old['sourceSha256'] or record['geometry'] != old['proof']['geometry']
            or record.get('encodingParent', record)['imageSha256'] != old_photo['sha256']
            or scope['imageSha256'] != old_photo['sha256']):
        raise ValueError('纹理测量证书未绑定同一真实原片和出图字节')
    original_mask = framing_mask(old, engine)
    _, expected, _, stats = candidate(source, original_mask, record['geometry'])
    if stats != scope['candidate'] or expected.tobytes() != actual_mask.convert('L').tobytes():
        raise ValueError('白色针织蒙版不能按冻结原输入重放')
    return original_mask


def derive(scope, source, source_sha, engine):
    old = original_artifact(scope, engine)
    if source_sha != old['sourceSha256']:
        raise ValueError('当前主图源SHA已变化')
    output, mask, mapped, stats = candidate(source, framing_mask(old, engine), old['proof']['geometry'])
    if stats != scope['candidate']:
        raise ValueError('纹理测量与原提交意图不一致')
    overlay = source.convert('RGB').copy()
    overlay.paste('#ff1478', (0, 0, *source.size), mask.point(lambda value: round(value * .38)))
    proof = copy.deepcopy(old['proof'])
    proof.update(selection=stats, noise={'method': POLICY, 'originalPhotoSha256': scope['imageSha256']})
    return output, mask, mapped, overlay, proof


def start(data, product, engine):
    import image_engine_gallery as gallery
    import source_detail_contract

    parent_id = data.get(FIELD)
    if set(data) != {'productId', FIELD} or data['productId'] != product['id'] or not isinstance(parent_id, str):
        raise ValueError('白色针织纹理只接续一个实际失败的图片任务')
    key = hashlib.sha256((POLICY + ':' + product['id'] + ':' + parent_id).encode()).hexdigest()
    with engine.LOCK, closing(engine.db()) as conn:
        row = conn.execute('SELECT body FROM tasks WHERE request_id=?', (key,)).fetchone()
        if row:
            return json.loads(row[0])
        base = engine.get(parent_id)
        if base.get('productId') != product['id'] or not eligible(base):
            raise ValueError('原任务没有已确认的白底原片和对人台与针织布料的选区冲突')
        engine.assert_assets(base)
        req = copy.deepcopy(base['request'])
        source_detail_contract.assert_contract(base['sourceDetailContract'], req['referenceSha256'])
        groups = gallery.variant_colours.catalog(product)
        colour = gallery.variant_colours.resolve(groups, product.get('masterColor'))
        artifact = base['sourceMainArtifacts']['0']
        source, sha = engine.asset(artifact['sourceUrl'])
        if (colour.casefold() != 'white' or sha != artifact['sourceSha256']
                or sha not in gallery.source_hash(product, colour, groups)):
            raise ValueError('只处理当前真实白色的同款针织原片')
        gallery.size_checked(product, req['apparelSuite'], groups)
        output, _, _, stats = candidate(source, framing_mask(artifact, engine), artifact['proof']['geometry'])
        old_photo, image_sha = engine.asset(artifact['files']['image']['url'])
        if image_sha != artifact['files']['image']['sha256'] or old_photo.convert('RGB').tobytes() != output.tobytes():
            raise ValueError('实际原裁切出图与新测量互相冲突')
        engine.require_codex()
        req[FIELD] = {'version': POLICY, 'sourceTaskId': parent_id, 'baseDigest': digest(base),
                      'imageSha256': image_sha, 'candidate': stats}
        req['reusedPlan'] = {'proposal': copy.deepcopy(base['plannerProposal'])}
        task = copy.deepcopy(base)
        for field in ('error', 'completed', 'leaseUntil', 'sourceMainProductionStarted', 'sourceMainArtifacts', 'sourceMainMaskReviews'):
            task.pop(field, None)
        task['sourceMainSelectionHistory'] = [{'sourceTaskId': parent_id, 'response': base['sourceMainMaskReviews']['0'],
                                                'originalError': base['error']}]
        task.update(id=uuid.uuid4().hex, requestId=key, signature=digest(req), request=req, status='queued', created=time.time())
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])
