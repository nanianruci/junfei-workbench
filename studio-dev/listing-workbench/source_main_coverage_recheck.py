"""Independently check additional source garment pixels on an unchanged main."""
import copy
import hashlib
import json
import time
import uuid
from contextlib import closing

import cv2
import numpy as np
from PIL import Image

from image_engine_suite_revision import ORDER, digest, passed

POLICY = 'source-main-consensus-coverage-recheck-v1'
REVIEW_FLAGS = ('matchesOriginalSource', 'additionalPixelsOnlyGarment',
                'excludesSkinHairOtherClothesAndBackground', 'allVisibleGarmentRetained')


def candidate(record, original_mask, engine):
    import garment_auto
    source, _ = engine.asset(record['sourceUrl'])
    alpha, _ = engine.asset(record['foregroundAlphaUrl'])
    with garment_auto.LOCK:
        human = garment_auto.human_parser()
        cloth = garment_auto.parser()
        if {'human': human.manifest, 'cloth': cloth.manifest} != record['models']:
            raise ValueError('原片衣料解析模型已变化')
        upper = (human.predict(source) == 4) & (cloth.predict(source) == 1)
    upper &= np.asarray(alpha.convert('L')) == 255
    left, top, right, bottom = record['geometry']['detectedGarmentBounds']
    interior = np.zeros(upper.shape, dtype='uint8')
    interior[top:bottom, left:right] = upper[top:bottom, left:right]
    interior = cv2.erode(interior, np.ones((9, 9), dtype='uint8')) == 1
    new_pixels = interior & ~(np.asarray(original_mask.convert('L')) > 240)
    extra = Image.fromarray(new_pixels.astype('uint8') * 255)
    return source, extra


def mapped_mask(base, extra, record):
    crop = record['geometry']['sourceBox']
    interior = cv2.erode((np.asarray(extra.convert('L')) == 255).astype('uint8'),
                        np.ones((3, 3), dtype='uint8'))
    mapped = Image.fromarray(interior * 255).crop(tuple(crop)).resize(base.size, Image.Resampling.NEAREST)
    return Image.fromarray(np.maximum(np.asarray(base.convert('L')), np.asarray(mapped)))


def mask_review_passed(value):
    return (isinstance(value, dict) and value.get('issues') == []
            and all(value.get(flag) is True for flag in REVIEW_FLAGS)
            and isinstance(value.get('observations'), str) and bool(value['observations'].strip()))


def lifestyle_review_passed(value):
    return (value.get('blocking') is False and not value.get('issues') and len(value.get('pairs', [])) == 3
            and all(all(pair.get(key) is True for key in ('sceneDistinct', 'modelDistinct', 'presentationDistinct'))
                    for pair in value['pairs']))


def supplemental_measurement(record, base, engine):
    import source_main_measurement as measurement
    native_sha = (record.get('encodingParent') or {}).get('imageSha256', record['imageSha256'])
    with closing(measurement.storage()) as db:
        stored = db.execute('SELECT body FROM source_consensus_measurements WHERE sha=?', (native_sha,)).fetchone()
    if not stored:
        return base, None
    proof = json.loads(stored[0])
    expected = proof.get('digest')
    core = {key: value for key, value in proof.items() if key != 'digest'}
    original = engine.get(proof['baseTaskId'])
    original_certificate = original['results'][0]['sourcePixelMainProof']
    shared = ('taskId', 'sourceSha256', 'sourceMaskSha256', 'mappedMaskSha256', 'geometry', 'foregroundAlphaSha256')
    if (expected != digest(core) or proof['policy'] != POLICY or proof['nativeImageSha256'] != native_sha
            or digest(original) != proof['baseDigest'] or original_certificate['imageSha256'] != native_sha
            or any(original_certificate.get(field) != record.get(field) for field in shared)
            or not mask_review_passed(proof['review'])):
        raise ValueError('补充衣料计测与原片或独立复核不一致')
    extra, sha = engine.asset(proof['maskUrl'])
    if sha != proof['maskSha256'] or list(extra.size) != record['geometry']['sourceSize']:
        raise ValueError('补充衣料证据字节已变化')
    after = mapped_mask(base, extra, record)
    if hashlib.sha256(after.tobytes()).hexdigest() != proof['mappedMaskPixelSha256']:
        raise ValueError('补充衣料计测不能按原裁切重放')
    return after, proof


def start(data, product, engine):
    import image_engine_gallery as gallery
    import source_detail_contract
    import source_main_measurement as measurement
    if set(data) != {'productId', 'continueSourceCoverage'} or data['productId'] != product['id']:
        raise ValueError('主图计测接续须绑定原商品和任务')
    parent_id = data['continueSourceCoverage']
    rid = hashlib.sha256((POLICY + ':' + parent_id).encode()).hexdigest()
    with engine.LOCK, closing(engine.db()) as db:
        existing = db.execute('SELECT body FROM tasks WHERE request_id=?', (rid,)).fetchone()
        if existing:
            return json.loads(existing[0])
        base = engine.get(parent_id)
        if base.get('productId') != product['id']:
            raise ValueError('原套图不属于当前商品')
        req, rows = base['request'], base.get('results', [])
        resume = None
        if base.get('status') == 'failed':
            from source_suite_fidelity_resume import settled_boundary_scope
            resume = settled_boundary_scope(base, engine, require_passed_main=False)
        elif base.get('status') != 'needs_revision' or base.get('pending'):
            raise ValueError('原套图当前没有可核实的构图故障')
        count = resume['slot'] if resume else 7
        if (base.get('sourceSuiteFidelityResume')
                or req.get('sourceMainCoverageRecheck') or req.get('sourceMainBackgroundPolicy') != 'source-foreground-to-white-v1'
                or req.get('mode') != 'suite' or req.get('count') != 7 or req.get('fidelityPolicy', {}).get('garmentKind') != 'upper'
                or [row.get('index') for row in rows] != list(range(count))
                or [shot.get('apparelKind') for shot in base.get('plan', {}).get('shots', [])] != ORDER
                or passed(rows[0])):
            raise ValueError('只接续已全部出图的原套图主图计测问题')
        row = rows[0]
        record = row.get('sourcePixelMainProof') or {}
        semantic = row.get('review', {}).get('semanticReview') or {}
        report = row.get('compositionReview') or {}
        if (row.get('productionMethod') != 'verified-source-pixel-main-v1' or record.get('taskId') != parent_id
                or report.get('sha256') != record.get('imageSha256')
                or {issue['code'] for issue in report.get('issues', [])} != {'GARMENT_TOO_SMALL'}
                or not passed({**row, 'review': semantic})
                or not all(semantic.get(key) is True for key in source_detail_contract.FLAGS)):
            raise ValueError('原主图须仅存在衣料计测占比问题')
        groups = gallery.variant_colours.catalog(product)
        key = gallery.variant_colours.resolve(groups, product.get('masterColor'))
        if record['sourceSha256'] not in gallery.source_hash(product, key, groups):
            raise ValueError('原片已经不是当前真实母版颜色')
        gallery.size_checked(product, req['apparelSuite'], groups)
        base_mask = measurement.verify(record, engine)
        original_mask, _ = engine.asset(record['sourceMaskUrl'])
        _, extra = candidate(record, original_mask, engine)
        updated = mapped_mask(base_mask, extra, record)
        coverage = float((np.asarray(updated) == 255).mean())
        if not .25 <= coverage <= .95:
            raise ValueError('两种原片解析一致的新增衣料仍不足，未发起额外模型核实')
        engine.require_codex()
        mask = engine.cache(extra)
        scope = {'policy': POLICY, 'sourceTaskId': parent_id, 'baseDigest': digest(base),
                 'nativeImageSha256': record['imageSha256'], 'maskUrl': mask['url'],
                 'maskSha256': mask['sha256'], 'mappedMaskPixelSha256': hashlib.sha256(updated.tobytes()).hexdigest(),
                 'newImageGenerations': 0, 'thresholdsChanged': False}
        if resume:
            scope['settledTemplateBoundary'] = resume
        task = copy.deepcopy(base)
        task.update(id=uuid.uuid4().hex, requestId=rid, status='queued', created=time.time(), version=POLICY, error=None)
        task.pop('completed', None)
        task.pop('leaseUntil', None)
        task.pop('pending', None)
        task.pop('providerJobId', None)
        task['request']['sourceMainCoverageRecheck'] = scope
        task['request']['assetSha256'][mask['url']] = mask['sha256']
        task['signature'] = digest(task['request'])
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task, engine):
    import source_main_measurement as measurement
    scope = task['request']['sourceMainCoverageRecheck']
    original = engine.get(scope['sourceTaskId'])
    if digest(original) != scope['baseDigest'] or task.get('sourceCoverageReviewStarted'):
        raise ValueError('原任务或新增核实意图已变化，只查原回执')
    row = task['results'][0]
    cert = row['sourcePixelMainProof']
    source, _ = engine.asset(cert['sourceUrl'])
    extra, _ = engine.asset(scope['maskUrl'])
    overlay = source.convert('RGB')
    overlay.paste('#ff3f80', (0, 0, source.width, source.height), extra.convert('L').point(lambda value: round(value * .56)))
    mark = engine.cache(overlay)
    task.update(status='reviewing', sourceCoverageReviewStarted=True)
    engine.save(task)
    review = engine.json_model(
        'Independently verify additional pixels for garment-only measurement. Ref 1 is the original source, Ref 2 shows exactly the hypothesis mask in pink on that source, and Ref 3 is the original white result. No scoring threshold is supplied. Reject any pink area containing background, skin, hair, trousers, another object, or unidentifiable material. Verify only the depicted sellable garment, including its actual cuffs and hem. Return JSON with booleans: '
        + ', '.join(REVIEW_FLAGS) + ', issues (string array), observations (specific text).',
        {'product': task['productName'], 'sourceSha256': cert['sourceSha256'], 'additionalMaskSha256': scope['maskSha256']},
        [cert['sourceUrl'], mark['url'], cert['imageUrl']], POLICY)
    task['sourceCoverageIndependentReview'] = review
    engine.save(task)
    if not mask_review_passed(review):
        raise ValueError('补充衣料选区未独立通过，原图和失败回执已保留')
    proof = {**scope, 'baseTaskId': scope['sourceTaskId'], 'review': review}
    proof['digest'] = digest(proof)
    with closing(measurement.storage()) as db, db:
        db.execute('INSERT INTO source_consensus_measurements VALUES (?,?)',
                   (scope['nativeImageSha256'], json.dumps(proof, ensure_ascii=False)))
    row.update(sourceMainTaskId=task['id'], sourceCoverageProofSha256=proof['digest'])
    task['originalMainReview'] = copy.deepcopy(row['review'])
    engine.review(task, row, cert['sourceUrl'])
    resume = scope.get('settledTemplateBoundary')
    if resume and passed(row):
        from source_main_candidate_proof import preserved_main_proof
        preserved_main_proof(task, row, engine)
        task['sourceSuiteFidelityResume'] = {**resume, 'retainedResultsDigest': digest(task['results'])}
        engine.save(task)
        return True
    complete = all(passed(item) for item in task['results']) and lifestyle_review_passed(task.get('lifestyleSetReview') or {})
    task.update(status='completed' if complete else 'needs_revision', completed=time.time())
    engine.save(task)
    return False
