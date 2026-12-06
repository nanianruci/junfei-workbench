"""Review a returned template detail whose local garment mask stopped its review."""

import copy
import hashlib
import json
import re
import time
import uuid
from contextlib import closing

from PIL import Image

from image_engine_suite_revision import digest, passed
from reference_generated_main_resume import LOCAL_MASK_ERROR


VERSION = 'returned-template-detail-review-v1'


def start(data, product, engine):
    import image_engine_gallery as gallery
    import image_provider
    import official_image_templates as library
    import source_detail_contract as details

    selection = data.get('reviewReturnedDetail')
    if (set(data) != {'productId', 'reviewReturnedDetail'} or data['productId'] != product['id']
            or not isinstance(selection, dict) or set(selection) != {'originTaskId', 'sourceEvidenceTaskId'}
            or any(not isinstance(v, str) or not re.fullmatch('[a-f0-9]{32}', v) for v in selection.values())):
        raise ValueError('原成图细节复核参数无效')
    origin_id = selection['originTaskId']
    request_id = hashlib.sha256((VERSION + ':' + origin_id).encode()).hexdigest()
    with engine.LOCK, closing(engine.db()) as conn:
        existing = conn.execute('SELECT body FROM tasks WHERE request_id=?', (request_id,)).fetchone()
        if existing:
            task = json.loads(existing[0])
            if task['productId'] != product['id'] or task['request']['returnedDetailReview']['sourceEvidenceTaskId'] != selection['sourceEvidenceTaskId']:
                raise ValueError('原细节已有唯一复核记录')
            return task
        origin = engine.get(origin_id)
        evidence = engine.get(selection['sourceEvidenceTaskId'])
        req = origin['request']
        rows = origin.get('results', [])
        if (origin['productId'] != product['id'] or evidence['productId'] != product['id']
                or origin.get('status') != 'failed' or origin.get('error') != LOCAL_MASK_ERROR
                or origin_id in engine.ACTIVE or req.get('templateExecutionPolicy') != 'official-artwork-v1'
                or req.get('mode') != 'suite' or req.get('preserveSourcePixels') or len(rows) != 1):
            raise ValueError('仅复核原模板细节已返回且因识别故障尚未审查的成图')
        row = copy.deepcopy(rows[0])
        shot = copy.deepcopy(origin['plan']['shots'][row['index']])
        pending = origin.get('pending') or {}
        if (row['index'] != 0 or row.get('review') or row.get('rawModelOutput') or row.get('aspectValid') is not True
                or shot.get('apparelKind') != 'seller' or row.get('providerJobId') != origin.get('providerJobId')
                or pending.get('prompt') != row.get('prompt') or pending.get('references') != row.get('references')
                or not row.get('references') or pending.get('expectedReferenceSha256') != [engine.asset(url)[1] for url in row['references']]):
            raise ValueError('原细节提供方回执、实际提交参考或图位不完整')
        base_slot = 'image-engine-' + origin_id + '-0'
        prior = origin.get('attempts', [])
        corrected = row.get('automaticAttempt') == 2
        expected = {base_slot: row['providerJobId']}
        if corrected and len(prior) == 1 and len(origin.get('automaticCorrections', [])) == 1:
            expected = {base_slot: prior[0]['providerJobId'], base_slot + '-automatic-quality-correction-1': row['providerJobId']}
        elif corrected or prior or origin.get('automaticCorrections'):
            raise ValueError('原细节纠正次数不完整')
        with closing(image_provider.storage()) as ledger:
            submissions = ledger.execute('SELECT slot,state,body FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
                (product['id'], 'image-engine-' + origin_id + '-%')).fetchall()
        recorded = {slot: json.loads(raw).get('externalId') for slot, state, raw in submissions if state == 'recorded'}
        if len(submissions) != len(expected) or recorded != expected or expected.get(pending.get('slot')) != row['providerJobId']:
            raise ValueError('原细节存在未核对的提交，未发起复核')
        jobs = {job['id']: job for job in image_provider.jobs()['jobs']}
        for attempt in [*prior, row]:
            gallery.provider_checked(attempt, jobs)
        native, _ = engine.asset(row['raw'])
        delivered, delivered_sha = engine.asset(row['image'])
        if (delivered.size != (1600, 1600) or delivered.convert('RGB').tobytes()
                != native.resize(delivered.size, Image.Resampling.LANCZOS).convert('RGB').tobytes()):
            raise ValueError('原细节交付图不等于提供方原图的等比缩放')
        engine.assert_assets(origin)
        engine.assert_assets(evidence)
        sources = evidence['request']['references']
        hashes = evidence['request']['referenceSha256']
        groups = gallery.variant_colours.catalog(product)
        colour = gallery.variant_colours.resolve(groups, product.get('masterColor'))
        if (not colour or hashes[0] not in gallery.source_hash(product, colour, groups)
                or req['referenceSha256'] != hashes[:len(req['referenceSha256'])]
                or hashes[shot['sourceIndex']] != req['referenceSha256'][shot['sourceIndex']]):
            raise ValueError('原图与当前真实母版、复核来源不匹配')
        details.assert_contract(evidence.get('sourceDetailContract'), hashes)
        template = shot['officialTemplate']
        original = library.get(template['id'])
        if (template['url'] not in row['references'] or template['prompt'] not in row['prompt']
                or original['asset']['sha256'] != template.get('originalSha256')
                or original['modelPrompts'][0] != template['prompt']
                or hashlib.sha256(template['prompt'].encode()).hexdigest() != template['promptSha256']
                or engine.asset(template['url'])[1] != template['sha256']):
            raise ValueError('原模板配图、完整原文或实际提交证据不符')
        if row.get('shot') and row['shot'] != shot:
            raise ValueError('原成图策划已变化')
        row['shot'] = shot
        row['templateExecution'] = {'policy': 'official-artwork-v1', 'mode': 'official-template-generation',
            'templateId': template['id'], 'imageSha256': template['sha256'], 'promptSha256': template['promptSha256'],
            'artworkReferenceSubmitted': True, 'completeOriginalPromptSubmitted': True}
        recipe = {'mode': 'suite', 'count': 1, 'brief': req['brief'], 'references': sources,
            'referenceSha256': hashes, 'sourceDetailPolicy': details.POLICY, 'apparelSuite': req['apparelSuite'],
            'templateExecutionPolicy': 'official-artwork-v1', 'fidelityPolicy': req['fidelityPolicy'],
            'assetSha256': {template['url']: template['sha256'], row['image']: delivered_sha},
            'returnedDetailReview': {**selection, 'originDigest': digest(origin), 'originalError': origin['error'],
                'imageGenerations': 0, 'maximumIndependentReviews': 1}}
        engine.require_codex()
        task = {'id': uuid.uuid4().hex, 'requestId': request_id, 'signature': digest(recipe), 'productId': product['id'],
            'productName': origin['productName'], 'version': VERSION, 'status': 'queued', 'created': time.time(),
            'request': recipe, 'results': [row], 'plan': {'shots': [shot]}, 'humanReviewed': False,
            'sourceDetailContract': copy.deepcopy(evidence['sourceDetailContract'])}
        engine.save(task)
        engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task, engine):
    req = task['request']
    scope = req['returnedDetailReview']
    if task.get('returnedDetailReviewStarted') or digest(engine.get(scope['originTaskId'])) != scope['originDigest']:
        raise ValueError('原细节复核已经开始或原回执变化')
    task['returnedDetailReviewStarted'] = True
    engine.save(task)
    row = task['results'][0]
    engine.review(task, row, req['references'][row['shot']['sourceIndex']])
    task.update(status='completed' if passed(row) else 'needs_revision', completed=time.time())
    engine.save(task)
