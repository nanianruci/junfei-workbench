"""One explicitly authorized third main attempt, never an automatic retry loop."""
import copy
import hashlib
import json
import time
import uuid
from contextlib import closing
from image_engine_suite_revision import digest, passed, ORDER

VERSION = 'explicit-one-extra-main-correction-v1'


def validate_grant(value):
    if (not isinstance(value, dict) or set(value) != {
            'sourceTaskId', 'slot', 'maximumTotalAttempts', 'confirmed', 'userInstruction'}
            or value.get('slot') != 0 or type(value.get('slot')) is not int
            or value.get('maximumTotalAttempts') not in (3, 4, 5)
            or type(value.get('maximumTotalAttempts')) is not int
            or value.get('confirmed') is not True
            or not isinstance(value.get('userInstruction'), str)
            or not 10 <= len(value['userInstruction']) <= 2000):
        raise ValueError('额外纠正须明确确认仅主图一次、累计三次并保留原质检与历史')


def request_id(product_id, provider_id):
    return hashlib.sha256((VERSION + ':' + product_id + ':' + provider_id + ':3').encode()).hexdigest()


def freeze(grant, product, engine, gallery, jobs):
    validate_grant(grant)
    if grant['maximumTotalAttempts'] != 3:
        raise ValueError('完整七图额外主图纠正仍累计三次')
    base = engine.get(grant['sourceTaskId'])
    req = base.get('request') or {}
    rows = base.get('results') or []
    if (base.get('productId') != product['id'] or base.get('status') != 'needs_revision'
            or base.get('pending') or 'authorizedExtraCorrection' in req
            or req.get('mode') != 'suite' or req.get('count') != 7
            or req.get('preserveSourcePixels')
            or [r.get('index') for r in rows] != list(range(7))
            or [s.get('apparelKind') for s in base.get('plan', {}).get('shots', [])] != ORDER
            or [i for i, row in enumerate(rows) if not passed(row)] != [0]):
        raise ValueError('仅支持完整七图中唯一失败的真实主图，未知、递归或其他失败不得扩展')
    failed = rows[0]
    initial = [r for r in base.get('attempts', []) if r.get('index') == 0]
    corrections = [r for r in base.get('automaticCorrections', []) if r.get('slot') == 0]
    if (failed.get('automaticAttempt') != 2 or failed.get('review', {}).get('blocking') is not True
            or len(initial) != 1 or len(corrections) != 1
            or not failed.get('providerJobId') or not failed.get('review', {}).get('issues')
            or initial[0].get('automaticAttempt', 1) != 1
            or initial[0].get('providerJobId') == failed['providerJobId']
            or failed.get('references') != initial[0].get('references')):
        raise ValueError('原首次加一次自动纠正的完整次数与引用未核实，不能追加')
    groups = gallery.variant_colours.catalog(product)
    key = gallery.variant_colours.resolve(groups, product.get('masterColor'))
    if req['referenceSha256'][0] not in gallery.source_hash(product, key, groups):
        raise ValueError('实际母版色样或原图哈希已变化')
    gallery.size_checked(product, req['apparelSuite'], groups)
    for row in rows + initial:
        if row.get('shot', {}).get('apparelKind') != 'size':
            gallery.provider_checked(row, jobs)
        if row.get('shot', {}).get('apparelKind') in ('seller', 'ins'):
            gallery.template_checked(row)
    variety = base.get('lifestyleSetReview') or {}
    if (variety.get('blocking') is not False or variety.get('issues')
            or len(variety.get('pairs', [])) != 3
            or any(any(p.get(k) is not True for k in
                       ('sceneDistinct', 'modelDistinct', 'presentationDistinct')) for p in variety['pairs'])):
        raise ValueError('原三张种草图差异检查不完整')
    engine.assert_assets(base)
    from image_correction_prompt import compile_correction
    # Recompile from the FIRST original prompt; do not stack prior verbose QA.
    review = failed['review']
    # Full QA stays in the old record and grant. The wire sends each actual
    # defect once, without duplicated semantic/technical prose and file stats.
    defects = {k: copy.deepcopy(v) for k, v in review.items()
               if k in ('blocking', 'identityPreserved', 'issues') or v is False}
    defects['issues'] = list(dict.fromkeys(defects['issues']))
    technical = review.get('compositionReview') or {}
    if technical.get('pass') is False:
        defects['technicalPass'] = False
        for issue in technical.get('issues', []):
            message = issue.get('message')
            if message and not any(message in s for s in defects['issues']):
                defects['issues'].append(message)
    prompt, policy = compile_correction(initial[0]['prompt'], defects)
    recipe = copy.deepcopy(req)
    for name in ('reusedGeneration', 'reusedPlan', 'reusedPlates', 'postprocessRecovery', 'lifestyleRecovery'):
        recipe.pop(name, None)
    recipe.setdefault('assetSha256', {})
    for row in rows + initial:
        for url in (row.get('image'), row.get('raw'), row.get('rawModelOutput')):
            if url:
                recipe['assetSha256'][url] = engine.asset(url)[1]
    for ref in failed['references']:
        recipe['assetSha256'][ref] = engine.asset(ref)[1]
    recipe['authorizedExtraCorrection'] = {
        'version': VERSION, **copy.deepcopy(grant), 'baseDigest': digest(base),
        'failedProviderJobId': failed['providerJobId'],
        'productTruthSha256': digest(gallery.product_truth(product)),
        'compiledPrompt': prompt, 'promptFormatPolicy': policy,
        'originalFailureAndTotalCountsPreserved': True, 'qualityThresholdsChanged': False,
        'additionalImageSubmissions': 1, 'furtherAutomaticCorrectionAllowed': False}
    return recipe, base


def start(data, product):
    import image_engine as engine
    import image_engine_gallery as gallery
    import image_provider
    if set(data) != {'productId', 'authorizedExtraCorrection'} or data['productId'] != product['id']:
        raise ValueError('额外纠正请求字段无效')
    grant = data['authorizedExtraCorrection']
    validate_grant(grant)
    if engine.get(grant['sourceTaskId']).get('request',{}).get('count')==1:
        import image_engine_single_extra_correction
        return image_engine_single_extra_correction.start(data,product)
    with engine.LOCK, closing(engine.db()) as connection:
        base = engine.get(grant['sourceTaskId'])
        if base.get('productId') != product['id'] or not base.get('results'):
            raise ValueError('原任务不属于当前商品')
        rid = request_id(product['id'], base['results'][0].get('providerJobId', ''))
        prior = connection.execute('SELECT body FROM tasks WHERE request_id=?', (rid,)).fetchone()
        if prior:
            existing = json.loads(prior[0])
            saved = existing['request']['authorizedExtraCorrection']
            if any(saved.get(k) != v for k, v in grant.items()):
                raise ValueError('该真实失败已存在唯一额外纠正，不能换父任务或指令重发')
            return existing
        engine.require_codex()
        recipe, base = freeze(grant, product, engine, gallery,
                              {j['id']: j for j in image_provider.jobs()['jobs']})
        import source_detail_contract as details
        details.assert_contract(base.get('sourceDetailContract'), recipe['referenceSha256'])
        task = {'id': uuid.uuid4().hex, 'productId': product['id'],
                'productName': product.get('name', ''), 'requestId': rid,
                'signature': digest(recipe), 'version': VERSION, 'status': 'queued',
                'created': time.time(), 'request': recipe, 'results': [],
                'humanReviewed': False, 'usage': 'creative_candidate', 'skuBinding': None,
                'sourceDetailContract': copy.deepcopy(base['sourceDetailContract'])}
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task, engine):
    scope = task['request']['authorizedExtraCorrection']
    if scope.get('version')=='explicit-one-extra-single-colour-main-v1':
        import image_engine_single_extra_correction
        image_engine_single_extra_correction.execute(task,engine);return
    base = engine.get(scope['sourceTaskId'])
    if digest(base) != scope['baseDigest']:
        raise ValueError('原失败任务或六张合格附图已变化，停止')
    # A restarted/unknown worker must never spend this authorization again.
    if task.get('extraCorrectionSubmitConsumed'):
        raise ValueError('额外一次提交已有意图，须对账原提供方任务，不能重复提交')
    task.update(plan=copy.deepcopy(base['plan']), results=copy.deepcopy(base['results']),
                attempts=copy.deepcopy(base.get('attempts', [])),
                automaticCorrections=copy.deepcopy(base.get('automaticCorrections', [])),
                lifestyleSetReview=copy.deepcopy(base['lifestyleSetReview']))
    old = copy.deepcopy(task['results'][0])
    old['candidateRole'] = 'superseded_explicit_extra_attempt'
    task['attempts'].append(old)
    task['extraCorrectionSubmitConsumed'] = True
    task['explicitCorrections'] = [{'slot': 0, 'attempt': 3, 'authorization': copy.deepcopy(scope),
                                   'actualPriorReview': copy.deepcopy(old['review'])}]
    engine.save(task)
    result = engine.paid_image(task, scope['compiledPrompt'], old['references'],
                               scope='explicit-user-authorized-attempt-3', result_index=0)
    result.update(automaticAttempt=3, totalAttempt=3,
                  derivedFromFailedProviderJobId=old['providerJobId'],
                  shot=copy.deepcopy(old['shot']),
                  explicitUserAuthorizedExtraAttempt=True)
    task['results'][0] = result
    engine.save(task)
    # Identical original independent source/colour/structure + composition QA.
    engine.review(task, result, task['request']['references'][old['shot']['sourceIndex']])
    engine.save(task)
    task['extraCorrectionAudit'] = {'imageSubmissions': 1, 'totalMainAttempts': 3,
        'unchangedSecondarySlots': [1, 2, 3, 4, 5, 6], 'oldFailuresPreserved': True,
        'originalAutomaticCorrectionsUnchanged': True, 'furtherRetryAllowed': False,
        'manualRetouch': 0, 'qualityThresholdsChanged': False}
    task.update(status='completed' if all(passed(r) for r in task['results']) else 'needs_revision',
                completed=time.time())
    task.pop('pending', None)
    engine.save(task)
