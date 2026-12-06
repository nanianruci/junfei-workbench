"""Byte-bound independent verification of a conservative unworn set mask."""
import copy
import hashlib
import io
import json
import sqlite3
import time
import uuid
from contextlib import closing

import app_paths
from PIL import Image, ImageOps
from image_engine_suite_revision import digest, passed

VERSION = 'independently-verified-unworn-set-v1'
FLAGS = ('sameSourceProduct', 'exactlyTwoUnwornPieces', 'noPersonOrAccessories',
         'maskOnlyGarmentPixels', 'maskExcludesBackgroundAndShadows', 'sourceColourAndStructurePreserved')


def storage():
    conn = sqlite3.connect(app_paths.DATA / 'unworn-set-measurements.sqlite3', timeout=20)
    conn.execute('CREATE TABLE IF NOT EXISTS proofs(pixels TEXT PRIMARY KEY, body TEXT NOT NULL)')
    conn.commit()
    return conn


def pixel_digest(image):
    return hashlib.sha256(str(image.size).encode() + image.convert('RGB').tobytes()).hexdigest()


def valid(review):
    return isinstance(review, dict) and all(review.get(k) is True for k in FLAGS) and review.get('issues') == []


def for_pixels(image, kind):
    with closing(storage()) as conn:
        row = conn.execute('SELECT body FROM proofs WHERE pixels=?', (pixel_digest(image),)).fetchone()
    if not row:
        return None
    proof = json.loads(row[0])
    if (proof.get('status') != 'completed' or proof['kind'] != kind or not valid(proof.get('review'))
            or digest({k:v for k,v in proof.items() if k != 'digest'}) != proof.get('digest')):
        return None
    import image_engine as engine
    import numpy as np
    mask, sha = engine.asset(proof['maskUrl'])
    if sha != proof['maskSha256']:
        raise ValueError('独立两件套衣料范围字节已变化')
    selected = np.asarray(mask.convert('L')) == 255
    ys, xs = np.nonzero(selected)
    coverage = float(selected.mean())
    box = [float(xs.min()/mask.width), float(ys.min()/mask.height), float((xs.max()+1)/mask.width), float((ys.max()+1)/mask.height)]
    if coverage != proof['coverage'] or box != proof['box'] or not .25 <= coverage <= .95:
        raise ValueError('独立衣料范围占比与原数值不符')
    return {'model': VERSION, 'kind': kind, 'coverage': coverage, 'box': box, 'refinement': None,
            'measurementSha256': proof['digest'], 'sourceTaskId': proof['sourceTaskId'], 'pixelsModified': 0}


def start(data, product, engine):
    import image_engine_gallery as gallery
    import image_provider
    if set(data) != {'productId', 'measureUnwornSet'} or data['productId'] != product['id']:
        raise ValueError('无模特两件套测量参数无效')
    parent = engine.get(data['measureUnwornSet'])
    request_id = hashlib.sha256((VERSION + ':' + parent['id']).encode()).hexdigest()
    with engine.LOCK, closing(engine.db()) as conn:
        existing = conn.execute('SELECT body FROM tasks WHERE request_id=?', (request_id,)).fetchone()
        if existing:
            return json.loads(existing[0])
        rows = parent.get('results', [])
        if (parent['productId'] != product['id'] or parent['status'] != 'needs_revision' or parent.get('pending')
                or len(rows) != 1 or parent['request'].get('count') != 1 or parent['request'].get('unwornSetMeasurement')):
            raise ValueError('只核对已完整返回的单张两件套主图')
        row = rows[0]
        semantic = row.get('review', {}).get('semanticReview') or {}
        if (row.get('shot', {}).get('apparelKind') != 'white' or semantic.get('blocking') is not False
                or semantic.get('issues') or any(semantic.get(k) is not True for k in
                    ('identityPreserved', 'sourceStructureMatched', 'patternPlacementMatched', 'sourceColourMatched'))
                or {i['code'] for i in row.get('compositionReview', {}).get('issues', [])} != {'COMPOSITION_UNAVAILABLE'}):
            raise ValueError('原主图结构颜色未过检或存在真实构图失败，不进行测量恢复')
        gallery.provider_checked(row, {j['id']:j for j in image_provider.jobs()['jobs']})
        engine.assert_assets(parent)
        engine.require_codex()
        task = copy.deepcopy(parent)
        task.update(id=uuid.uuid4().hex, requestId=request_id, status='queued', created=time.time())
        task.pop('completed', None)
        task['request']['unwornSetMeasurement'] = {'sourceTaskId': parent['id'], 'parentDigest': digest(parent)}
        task['signature'] = digest(task['request'])
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task, engine):
    import cv2
    import numpy as np
    import garment_auto
    from image_composition_unworn import carrier
    scope = task['request']['unwornSetMeasurement']
    if digest(engine.get(scope['sourceTaskId'])) != scope['parentDigest'] or task.get('measurementStarted'):
        raise ValueError('原回执变化或测量已经开始')
    task['measurementStarted'] = True
    engine.save(task)
    row = task['results'][0]
    image, sha = engine.asset(row['image'])
    sample = ImageOps.contain(image, (256, 256)).convert('RGB')
    with garment_auto.LOCK:
        human = garment_auto.human_parser().predict(sample)
        cloth = garment_auto.parser().predict(sample)
    mask = ((cloth > 0) | np.isin(human, [4, 5, 6, 7])) & ~carrier(sample)
    mask = cv2.erode(mask.astype('uint8'), np.ones((3, 3), 'uint8')) > 0
    ys, xs = np.nonzero(mask)
    area = float(mask.mean())
    if not .25 <= area <= .95:
        raise ValueError('真实衣料候选未满足原占比，不放宽阈值')
    ref = engine.cache(Image.fromarray(mask.astype('uint8') * 255))
    proof = {'sourceTaskId': scope['sourceTaskId'], 'imageSha256': sha, 'kind': task['request']['fidelityPolicy']['garmentKind'],
        'maskUrl': ref['url'], 'maskSha256': engine.asset(ref['url'])[1], 'coverage': area,
        'box': [float(xs.min()/sample.width), float(ys.min()/sample.height), float((xs.max()+1)/sample.width), float((ys.max()+1)/sample.height)],
        'status': 'pending', 'model': VERSION}
    key = pixel_digest(image)
    with closing(storage()) as conn, conn:
        conn.execute('INSERT INTO proofs VALUES(?,?)', (key, json.dumps(proof)))
    task['measurementIntent'] = copy.deepcopy(proof)
    engine.save(task)
    proof['review'] = engine.json_model(
        'Independently verify a fixed conservative measurement mask. Source photographs first, current unchanged main second-last, binary mask last. '
        'WHITE mask pixels count, BLACK pixels do not. Every white pixel must be actual fabric of one of the TWO sellable unworn pieces. '
        'Reject any background, drop shadow, skin, person, props, text or ambiguity inside white pixels. Mask may omit fabric because it is only a lower bound. '
        'Do not infer a pass from numeric coverage. Check both main pieces against the real sources. '
        'Return explicit boolean fields ' + ','.join(FLAGS) + ', issues:[str], observations:str.',
        {'sourceViewCount': len(task['request']['references']), 'measurementOnly': True},
        task['request']['references'] + [row['image'], ref['url']], VERSION)
    proof['status'] = 'completed' if valid(proof['review']) else 'failed'
    proof['digest'] = digest(proof)
    with closing(storage()) as conn, conn:
        conn.execute('UPDATE proofs SET body=? WHERE pixels=?', (json.dumps(proof), key))
    task['measurementReceipt'] = proof
    engine.save(task)
    if proof['status'] != 'completed':
        raise ValueError('原图成图与保守衣料范围独立核验未通过')
    row['priorTechnicalReview'] = copy.deepcopy(row['review'])
    engine.review(task, row, task['request']['references'][row['shot']['sourceIndex']])
    task.update(status='completed' if passed(row) else 'needs_revision', completed=time.time())
    engine.save(task)
