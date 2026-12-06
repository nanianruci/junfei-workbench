"""One user-requested rework of failed suite slots; keep passed pixels intact.

All original outputs, automatic attempts and provider submissions remain in
the same task. A distinct durable provider scope prevents replaying old calls.
This grants additional work, never a quality exception or publication approval.
"""
import copy
import re
import time
from contextlib import closing

from image_engine_suite_revision import ORDER, digest, passed

VERSION = 'explicit-failed-suite-slots-rework-once-v1'
SIZE_HEADER_ERROR = '尺码列标题超长，拒绝缩成不可读文字'


def plan_scope(task, slots):
    req, rows = task.get('request') or {}, task.get('results') or []
    shots = task.get('plan', {}).get('shots') or []
    missing_size = len(rows) == 6 and task.get('error') == SIZE_HEADER_ERROR
    if (task.get('status') not in ('failed', 'needs_revision')
            or req.get('mode') != 'suite' or req.get('count') != 7 or req.get('preserveSourcePixels')
            or [shot.get('apparelKind') for shot in shots] != ORDER
            or [row.get('index') for row in rows] != list(range(len(rows)))
            or len(rows) != 7 and not missing_size
            or (task.get('lifestyleSetReview', {}).get('blocking') is True and not (
                req.get('referenceMainSuiteRecovery') and task['lifestyleSetReview'].get('issues')==['单图未过检']
                and task['lifestyleSetReview'].get('pairs')==[]))
            or not rows or not passed(rows[0])):
        raise ValueError('仅返工明确失败、主图已过检且无整组身份冲突的原七图')
    failed = [row['index'] for row in rows if not passed(row)]
    if (not isinstance(slots, list) or not slots or slots != failed
            or any(type(slot) is not int or slot not in (1, 2, 3, 4, 5) for slot in slots)):
        raise ValueError('返工须精确对应当前未通过的非主图照片图位')
    for slot in slots:
        row = rows[slot]
        first = [item for item in task.get('attempts', []) if item.get('index') == slot]
        corrections = [item for item in task.get('automaticCorrections', []) if item.get('slot') == slot]
        if (row.get('automaticAttempt') != 2 or len(first) != 1 or len(corrections) != 1
                or not row.get('review', {}).get('issues') or row['review'].get('blocking') is not True
                or not row.get('providerJobId') or row.get('references') != first[0].get('references')):
            raise ValueError('须先核对原首次和一次自动纠正的实际回执')
    return {'slots': slots, 'renderMissingSize': missing_size,
            'resultsDigest': digest(rows), 'attemptsDigest': digest(task.get('attempts', [])),
            'correctionsDigest': digest(task.get('automaticCorrections', []))}


def start(data, product, engine):
    grant = data.get('reworkFailedSuiteSlots')
    if (set(data) != {'productId', 'reworkFailedSuiteSlots'} or data['productId'] != product['id']
            or not isinstance(grant, dict) or set(grant) != {'sourceTaskId', 'slots', 'userInstruction'}
            or not isinstance(grant.get('userInstruction'), str) or not 8 <= len(grant['userInstruction']) <= 2000
            or not re.fullmatch('[a-f0-9]{32}', str(grant.get('sourceTaskId', '')))):
        raise ValueError('须绑定原七图、实际失败图位和本次用户返工指令')
    with engine.LOCK:
        task = engine.get(grant['sourceTaskId'])
        if task['productId'] != product['id']:
            raise ValueError('原七图不属于当前商品')
        if task.get('explicitSuiteRework'):
            if task['explicitSuiteRework']['grant'] != grant:
                raise ValueError('该原七图已有一次明确返工，不换指令重复提交')
            return task
        if task['id'] in engine.ACTIVE:
            raise ValueError('原任务仍在处理，未追加返工')
        scope = plan_scope(task, grant['slots'])
        engine.assert_assets(task)
        import image_engine_gallery as gallery
        import image_provider
        import source_detail_contract
        from source_main_candidate_proof import preserved_main_proof
        source_detail_contract.assert_contract(task['sourceDetailContract'], task['request']['referenceSha256'])
        if task['request'].get('referenceMainSuiteRecovery'):
            __import__('reference_main_suite_recovery').verify_main_result(task,task['results'][0],product,engine)
        else:preserved_main_proof(task, task['results'][0], engine)
        groups = gallery.variant_colours.catalog(product)
        gallery.size_checked(product, task['request']['apparelSuite'], groups)
        jobs = {job['id']: job for job in image_provider.jobs()['jobs']}
        for row in task['results'][1:] + task.get('attempts', []):
            if row.get('productionMethod')!='verified-size-data-typesetting':gallery.provider_checked(row, jobs)
        prefix = 'image-engine-' + task['id'] + '-'
        with closing(image_provider.storage()) as db:
            journal = db.execute('SELECT slot,state FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
                                 (task['productId'], prefix + '%')).fetchall()
        if not journal or any(state != 'recorded' for _, state in journal):
            raise ValueError('原提供方仍有未知提交，只能对账')
        pending = task.get('pending')
        if pending and pending.get('slot') not in {slot for slot, _ in journal}:
            raise ValueError('原待提交记录尚未对账')
        from image_correction_prompt import compile_correction
        max_chars = __import__('image_input_contract').current()['maxPromptCharacters']
        prompts = {}
        for slot in grant['slots']:
            first = next(row for row in task['attempts'] if row['index'] == slot)
            old=task['results'][slot];directive=''
            if (task['request'].get('referenceMainSuiteRecovery') and old.get('review',{}).get('semanticReview',{}).get('blocking')is False
                and {row.get('code')for row in old.get('compositionReview',{}).get('issues',[])}=={'GARMENT_TOO_SMALL'}):
                directive=__import__('lifestyle_composition_extra').composition_profile(old)[0]
            prompt, policy = compile_correction(first['prompt']+directive, old['review'], max_chars=max_chars)
            prompts[str(slot)] = {'prompt': prompt, 'policy': policy, 'references': copy.deepcopy(first['references'])}
        # Ensure a layout-only recovery is executable before spending on photos.
        if scope['renderMissingSize']:
            from shared_size_chart import table
            from size_chart_layouts import measurement_table
            measurement_table(table(task['request']['apparelSuite']['sizeChart']))
        engine.require_codex()
        task['explicitSuiteRework'] = {**scope, 'version': VERSION, 'grant': copy.deepcopy(grant),
            'originalError': task.get('error'), 'originalPending': copy.deepcopy(pending),
            'originalResults': copy.deepcopy(task['results']), 'originalAttempts': copy.deepcopy(task.get('attempts', [])),
            'originalAutomaticCorrections': copy.deepcopy(task.get('automaticCorrections', [])),
            'compiled': prompts, 'maximumAdditionalImagesPerFailedSlot': 1,
            'qualityThresholdsChanged': False, 'passedSlotsChanged': False, 'intents': {}}
        task.pop('error', None);task.pop('pending', None)
        task['status'] = 'queued';engine.save(task)
        engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task, engine):
    scope = task['explicitSuiteRework']
    if (scope.get('started') or digest(task['results']) != scope['resultsDigest']
            or digest(task.get('attempts', [])) != scope['attemptsDigest']
            or digest(task.get('automaticCorrections', [])) != scope['correctionsDigest']):
        raise ValueError('本次返工已开始或原记录变化，只能沿原回执对账')
    scope['started'] = True;engine.save(task)
    for slot in scope['slots']:
        old = copy.deepcopy(task['results'][slot]);wire = scope['compiled'][str(slot)]
        scope['intents'][str(slot)] = {'at': time.time(), 'scope': VERSION, 'additionalImages': 1}
        engine.save(task)
        result = engine.paid_image(task, wire['prompt'], wire['references'], scope=VERSION, result_index=slot)
        result.update(shot=copy.deepcopy(old['shot']), automaticAttempt=3, totalAttempt=3,
                      explicitUserAuthorizedExtraAttempt=True, derivedFromFailedProviderJobId=old['providerJobId'])
        template = result['shot']['officialTemplate']
        result['templateExecution'] = {'policy': 'official-artwork-v1', 'mode': 'official-template-generation',
            'templateId': template['id'], 'imageSha256': template['sha256'], 'promptSha256': template['promptSha256'],
            'artworkReferenceSubmitted': template['url'] in wire['references'],
            'completeOriginalPromptSubmitted': template['prompt'] in wire['prompt']}
        old['candidateRole'] = 'superseded_user_requested_suite_rework'
        task.setdefault('attempts', []).append(old);task['results'][slot] = result;engine.save(task)
        engine.review(task, result, task['request']['references'][result['shot']['sourceIndex']]);engine.save(task)
    if scope['renderMissingSize']:
        from shared_size_chart import render_candidate
        shot = task['plan']['shots'][6];source, _ = engine.asset(task['request']['references'][shot['sourceIndex']])
        row = render_candidate(task['request']['apparelSuite']['sizeChart'], source, 6, engine.cache)
        row['shot'] = copy.deepcopy(shot);task['results'].append(row);engine.save(task)
        engine.review(task, row, task['request']['references'][shot['sourceIndex']]);engine.save(task)
    if task['request'].get('lifestyleModelPolicy'):
        task['lifestyleSetReview'] = __import__('consistent_lifestyle').review_set(task, engine.json_model)
    else:
        task['lifestyleSetReview'] = __import__('lifestyle_variety').review_set(task, engine.json_model)
    scope['completed'] = time.time()
    scope['originalAutomaticCorrectionsPreserved'] = task.get('automaticCorrections', []) == scope['originalAutomaticCorrections']
    scope['retainedPassedSlots'] = [row['index'] for row in scope['originalResults'] if passed(row)]
    if any(task['results'][slot] != scope['originalResults'][slot] for slot in scope['retainedPassedSlots']):
        raise ValueError('原通过图片发生变化，不能完成返工')
    task.update(status='completed' if len(task['results']) == 7 and all(map(passed, task['results']))
                and task['lifestyleSetReview'].get('blocking') is False else 'needs_revision', completed=time.time())
    task.pop('pending', None);engine.save(task)
