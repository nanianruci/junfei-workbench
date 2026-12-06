"""Recheck an unchanged conservative mask separately from its complete white photo."""
import copy
import hashlib
import json
import time
import uuid
from contextlib import closing

import numpy as np

import source_main_measurement as measurement
from image_engine_suite_revision import digest


FIELD = 'recheckWhiteSourceMeasurement'
POLICY = 'verified-white-photo-conservative-mask-context-v1'
REVIEW_CONTEXT = (
    ' Here the grayscale and tinted maps are a conservative lower bound for counting garment-owned pixels only. '
    'They do not remove or change any pixel in the delivered photograph. Inspect the actual delivered photograph '
    'independently for every complete visible garment edge including the collar, shoulders, cuffs and hem. Omitted '
    'countable garment edges may be warnings only when still visible in the actual photo. Any missing product '
    'edge in the delivered photograph or any unsupported counted pixel is blocking. Do not assume any previous approval.'
)


def single_candidate(task):
    request = task.get('request', {})
    artifact = task.get('sourceMainArtifacts', {}).get('0', {})
    counts = request.get('apparelSuite', {}).get('counts', {})
    return (not task.get('skuBinding') and not request.get('referenceGeneratedMain')
            and type(counts.get('white')) is int and counts['white'] == 1
            and not any(value for kind, value in counts.items() if kind != 'white')
            and request.get('referenceSha256') == [artifact.get('sourceSha256')]
            and request.get('references') == [artifact.get('sourceUrl')])


def eligible(task):
    request = task.get('request', {})
    review = task.get('sourceMainMaskReviews', {}).get('0', {})
    artifact = task.get('sourceMainArtifacts', {}).get('0', {})
    issues = review.get('issues') or []
    return (task.get('status') == 'failed' and task.get('sourceMainProductionStarted') == {'0': True}
            and request.get('mainProductionPolicy') == 'original-source-main-v1' and request.get('count') in (1, 7)
            and request.get('mode') == 'suite' and not request.get('sourceMainBackgroundPolicy') and FIELD not in request
            and not any(task.get(key) for key in ('results', 'attempts', 'pending', 'providerJobId', 'automaticCorrections'))
            and bool(task.get('plannerProposal')) and len(task.get('plan', {}).get('shots', [])) == request['count']
            and (request['count'] == 7 or [s.get('apparelKind') for s in task['plan']['shots']] == ['white'])
            and (request['count'] == 7 or single_candidate(task))
            and set(artifact.get('files', {})) == {'image', 'sourceMask', 'mappedMask', 'overlay'}
            and artifact.get('proof', {}).get('geometry', {}).get('method') == 'automatic_square_crop_then_uniform_lanczos'
            and all(review.get(flag) is True for flag in measurement.FLAGS)
            and bool(issues) and all(isinstance(issue, str) and issue.lower().startswith(('the selection omits ', 'the selection misses '))
                                      and any(word in issue.lower() for word in ('collar', 'shoulder', 'cuff', 'sleeve', 'hem', 'hood')) for issue in issues))


def checked_artifact(task, engine):
    artifact = task['sourceMainArtifacts']['0']
    images = {}
    for role, file in artifact['files'].items():
        image, sha = engine.asset(file['url'])
        if sha != file['sha256']:
            raise ValueError('原白底照片、选区或取景证据已改变')
        images[role] = image
    if not .25 <= (np.asarray(images['mappedMask'].convert('L')) == 255).mean() <= .95:
        raise ValueError('原衣料计测面积不足，保留原失败')
    return artifact, images


def derive(scope, source_sha, engine):
    task = engine.get(scope['sourceTaskId'])
    if scope['policy'] != POLICY or not eligible(task) or digest(task) != scope['baseDigest']:
        raise ValueError('原适用范围或失败回执已经变化')
    artifact, images = checked_artifact(task, engine)
    if source_sha != artifact['sourceSha256'] or scope['imageSha256'] != artifact['files']['image']['sha256']:
        raise ValueError('当前复审没有绑定同一原照片')
    return (*[images[key] for key in ('image', 'sourceMask', 'mappedMask', 'overlay')], copy.deepcopy(artifact['proof']))


def start(data, product, engine):
    import image_engine_gallery as gallery
    import source_detail_contract

    parent_id = data.get(FIELD)
    if set(data) != {'productId', FIELD} or data['productId'] != product['id'] or not isinstance(parent_id, str):
        raise ValueError('原白底计测复审必须绑定当前原商品')
    key = hashlib.sha256((POLICY + ':' + product['id'] + ':' + parent_id).encode()).hexdigest()
    with engine.LOCK, closing(engine.db()) as connection:
        existing = connection.execute('SELECT body FROM tasks WHERE request_id=?', (key,)).fetchone()
        if existing:
            return json.loads(existing[0])
        base = engine.get(parent_id)
        if base.get('productId') != product['id'] or not eligible(base):
            raise ValueError('原任务尚未确认白底照片完整，或包含真实误选问题')
        artifact, _ = checked_artifact(base, engine)
        request = copy.deepcopy(base['request'])
        source_detail_contract.assert_contract(base['sourceDetailContract'], request['referenceSha256'])
        if request['count'] == 7:
            groups = gallery.variant_colours.catalog(product)
            colour = gallery.variant_colours.resolve(groups, product.get('masterColor'))
            if artifact['sourceSha256'] not in gallery.source_hash(product, colour, groups):
                raise ValueError('原片不再属于已核实的实际母版颜色')
            gallery.size_checked(product, request['apparelSuite'], groups)
        elif not single_candidate(base):
            raise ValueError('单图计测复核仅用于同一原片候选，不授予颜色或SKU绑定')
        engine.assert_assets(base)
        engine.require_codex()
        request[FIELD] = {'policy': POLICY, 'sourceTaskId': parent_id, 'baseDigest': digest(base),
                          'imageSha256': artifact['files']['image']['sha256'], 'maxNewMaskReviews': 1, 'newImageGenerationsForMain': 0,
                          'candidateOnly': request['count'] == 1}
        request['reusedPlan'] = {'proposal': copy.deepcopy(base['plannerProposal'])}
        task = copy.deepcopy(base)
        for field in ('error', 'completed', 'leaseUntil', 'sourceMainProductionStarted', 'sourceMainArtifacts', 'sourceMainMaskReviews'):
            task.pop(field, None)
        task['sourceMainSelectionHistory'] = [{'sourceTaskId': parent_id, 'response': base['sourceMainMaskReviews']['0'],
                                               'originalError': base['error']}]
        task.update(id=uuid.uuid4().hex, requestId=key, request=request, signature=digest(request), status='queued', created=time.time())
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])
