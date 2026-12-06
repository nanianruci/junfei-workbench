"""Resume review of a returned result without resetting its correction budget."""

import copy
import json
import re
import time
from contextlib import closing

from PIL import Image

from reference_generated_main import POLICY, verify


LOCAL_MASK_ERROR = '未识别到该产品的衣服区域，请检查原图是否清晰、主体是否完整'
LOCAL_BOUNDARY_ERROR='自动识别候选均未通过模型边界检查，请检查原图；未使用错误语义选区替代'


def start(data, product, engine):
    import image_engine_gallery as gallery
    import image_provider
    import source_detail_contract

    task_id = data.get('resumeGeneratedMainReview')
    if (set(data) != {'productId', 'resumeGeneratedMainReview'} or data['productId'] != product['id']
            or not isinstance(task_id, str) or not re.fullmatch('[a-f0-9]{32}', task_id)):
        raise ValueError('主图原回执接续参数无效')
    with engine.LOCK:
        task = engine.get(task_id)
        if task['productId'] != product['id']:
            raise ValueError('原主图不属于当前商品')
        if task.get('generatedMainReviewResume'):
            return task
        req = task['request']
        grant = req.get('referenceGeneratedMain') or {}
        results = task.get('results', [])
        shots = task.get('plan', {}).get('shots', [])
        if (task['status'] != 'failed' or task_id in engine.ACTIVE or task.get('error') not in (LOCAL_MASK_ERROR,LOCAL_BOUNDARY_ERROR)
                or grant.get('version') != POLICY or grant.get('confirmed') is not True
                or grant.get('maximumGenerations') != 2 or req.get('count') != 1
                or req.get('mode') != 'suite' or req.get('preserveSourcePixels') or req.get('reusedGeneration')
                or not req.get('nativeMainFraming') or not req.get('fidelityPolicy')
                or len(results) != 1 or len(shots) != 1 or shots[0].get('apparelKind') != 'white'
                ):
            raise ValueError('仅接续已返回而本地识别中断的原生成式主图')
        row = results[0]
        attempt = row.get('automaticAttempt', 1)
        prior = task.get('attempts', [])
        corrections = task.get('automaticCorrections', [])
        if attempt == 1:
            if prior or corrections:
                raise ValueError('首次成图存在不一致的纠正记录')
        elif attempt == 2:
            if (len(prior) != 1 or len(corrections) != 1 or corrections[0].get('slot') != 0
                    or prior[0].get('automaticAttempt', 1) != 1
                    or not prior[0].get('review', {}).get('blocking')
                    or row.get('derivedFromFailedProviderJobId') != prior[0].get('providerJobId')
                    or prior[0].get('references') != row.get('references')):
                raise ValueError('第二次成图与原失败及纠正记录不一致')
        else:
            raise ValueError('原两次生成预算之外的结果不能从此入口接续')
        pending = task.get('pending') or {}
        slot = 'image-engine-' + task_id + '-0'
        pending_slot = slot + ('-automatic-quality-correction-1' if attempt == 2 else '')
        if (row.get('index') != 0 or row.get('aspectValid') is not True or row.get('review')
                or row.get('rawModelOutput')
                or not row.get('providerJobId') or row['providerJobId'] != task.get('providerJobId')
                or pending.get('slot') != pending_slot or pending.get('productId') != product['id']
                or pending.get('prompt') != row.get('prompt') or pending.get('references') != row.get('references')
                or not row.get('references') or not row.get('prompt')
                or pending.get('expectedReferenceSha256') != [engine.asset(url)[1] for url in row['references']]):
            raise ValueError('原始成图、参考图或提交回执未完全对账')
        source_detail_contract.assert_contract(task['sourceDetailContract'], req['referenceSha256'])
        engine.assert_assets(task)
        groups = gallery.variant_colours.catalog(product)
        colour = grant['colourKey']
        if (colour not in groups or not groups[colour].get('ready')
                or grant.get('sourceReferenceSha256') != req['referenceSha256']
                or req['referenceSha256'][0] not in gallery.source_hash(product, colour, groups)):
            raise ValueError('当前真实同色原片或尺码变体已变化')
        gallery.provider_checked(row, {job['id']: job for job in image_provider.jobs()['jobs']})
        verify(req, row, colour)
        native, _ = engine.asset(row['raw'])
        delivered, delivered_sha = engine.asset(row['image'])
        if (delivered.size != (1600, 1600) or delivered.convert('RGB').tobytes()
                != native.resize(delivered.size, Image.Resampling.LANCZOS).convert('RGB').tobytes()):
            raise ValueError('初次交付图与提供方原始图不一致')
        with closing(image_provider.storage()) as conn:
            attempts = conn.execute('SELECT slot,state,body FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
                                    (product['id'], slot + '%')).fetchall()
        expected = {slot: prior[0]['providerJobId'] if attempt == 2 else row['providerJobId']}
        if attempt == 2:
            expected[pending_slot] = row['providerJobId']
        if (len(attempts) != len(expected) or any(state != 'recorded'
                or json.loads(body).get('externalId') != expected.get(name) for name, state, body in attempts)):
            raise ValueError('原主图存在未核对提交或次数不符，停止接续')
        engine.require_codex()
        task['generatedMainReviewResume'] = {'phase': 'queued', 'originalError': task['error'],
            'originalResult': copy.deepcopy(row), 'originalPending': copy.deepcopy(pending),
            'originalStatus': task['status'], 'imageSha256': delivered_sha}
        task.pop('error')
        task.pop('pending')
        task['status'] = 'queued'
        engine.save(task)
        engine.launch(task_id)
    return engine.get(task_id)


def execute(task, engine):
    scope = task['generatedMainReviewResume']
    row = task['results'][0]
    if (scope['phase'] != 'queued' or row != scope['originalResult']
            or engine.asset(row['image'])[1] != scope['imageSha256']):
        raise ValueError('原成图已变化或接续已启动，请核对原回执')
    scope['phase'] = 'reviewing_original'
    row['shot'] = copy.deepcopy(task['plan']['shots'][0])
    row['fidelity'] = {'colourCorrectionApplied': False, 'nativePixelsRetained': True,
        'localCorrectionError': scope['originalError'], 'reviewRequired': True, 'qualityApproved': False}
    engine.save(task)
    source = task['request']['references'][row['shot']['sourceIndex']]
    engine.review(task, row, source)
    engine.save(task)
    scope['phase'] = 'original_review_returned'
    engine.save(task)
    final = engine.automatic_image_correction(task, row, row['prompt'], row['references'], source)
    from image_engine_suite_revision import passed
    scope['phase'] = 'settled'
    task.update(status='completed' if passed(final) else 'needs_revision', completed=time.time())
    task.pop('pending', None)
    engine.save(task)
