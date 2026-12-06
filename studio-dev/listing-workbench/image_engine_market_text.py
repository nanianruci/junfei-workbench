"""Assemble checked English artwork without regenerating the main or size chart."""
import copy
import re
import time
from contextlib import closing

import source_detail_contract
from image_engine_suite_revision import ORDER, VERSION, digest, passed


CHANGE = 'market-text-localization'
CJK = re.compile('[\u3400-\u9fff]')


def needs_english(row):
    return any(CJK.search(value) for value in row.get('shot', {}).get('copy', []))


def slots_for(results):
    return [row['index'] for row in results if needs_english(row) or not passed(row)]


def close_interrupted_localization_origin(data, product, engine):
    """Retain a returned non-English card whose review was interrupted."""
    import image_engine_gallery as gallery
    import image_provider

    if set(data) != {'productId', 'closeInterruptedMarketTextOrigin'} or data['productId'] != product['id']:
        raise ValueError('仅可沿当前商品中断的语言图位对账')
    scope = data['closeInterruptedMarketTextOrigin']
    if not isinstance(scope, dict) or set(scope) != {'sourceTaskId'} or not isinstance(scope['sourceTaskId'], str):
        raise ValueError('仅接收原图片任务编号')
    with engine.LOCK:
        base = engine.get(scope['sourceTaskId'])
        if base.get('productId') != product['id']:
            raise ValueError('原图片任务不属于当前商品')
        if base.get('marketTextInterruptedOrigin'):
            return base
        extra = base.get('lifestyleCompositionExtra') or {}
        pending = base.get('pending') or {}
        snapshot = base.get('providerSnapshot') or {}
        results = base.get('results') or []
        slot = extra.get('slot')
        if (base.get('status') != 'interrupted' or base['id'] in engine.ACTIVE
                or base.get('leaseUntil', 0) >= time.time() or slot not in (3, 5)
                or not extra.get('executionStarted') or len(results) != 7
                or [row['index'] for row in results] != list(range(7))
                or pending.get('slot') != f'image-engine-{base["id"]}-{slot}-explicit-lifestyle-composition-attempt-3'):
            raise ValueError('原本地复审必须已中断并对账，活动调用不得更换')
        row = results[slot]
        if (row.get('totalAttempt') != 3 or row.get('review') or not needs_english(row)
                or any(not passed(item) for item in results if item['index'] != slot)
                or not row.get('providerJobId') or snapshot.get('id') != row['providerJobId']
                or snapshot.get('status') != 'completed' or row['providerJobId'] != base.get('providerJobId')):
            raise ValueError('仅封存已经返回的非英文图，不采纳其中断的质检')
        with closing(image_provider.storage()) as db:
            entries = db.execute('SELECT id FROM submission_attempts WHERE slot=?', (pending['slot'],)).fetchall()
        if len(entries) != 1 or entries[0][0] != snapshot['id']:
            raise ValueError('旧提供方原回执对账未通过')
        gallery.provider_checked(row, {j['id']:j for j in image_provider.jobs()['jobs']})
        engine.assert_assets(base)
        base['marketTextInterruptedOrigin'] = {'originalTaskDigest':digest(base), 'interruptedSlot':slot,
            'originalError':base.get('error'), 'providerJobId':snapshot['id'],
            'priorPending':copy.deepcopy(pending), 'reviewReturned':False, 'additionalImageCalls':0,
            'priorFailuresPreserved':True, 'closedAt':time.time()}
        base.pop('pending')
        base.update(status='needs_revision', error='中断的非英文附图已对账封存，不能用于交付；待已核实英文图替换')
        return engine.save(base)


def freeze(data, product, engine, gallery, jobs):
    if (set(data) != {'baseTaskId', 'localizedTaskId', 'changeType', 'userInstruction'}
            or data['changeType'] != CHANGE or not isinstance(data['userInstruction'], str)
            or not 10 <= len(data['userInstruction']) <= 2000):
        raise ValueError('英文配图接续须绑定原七图、已过检英文任务和实际站点用途')
    base = engine.get(data['baseTaskId'])
    localized = engine.get(data['localizedTaskId'])
    old = base['request']
    new = localized['request']
    original_rows = base['results']
    localized_rows = localized['results']
    if (base['id'] == localized['id'] or any(task['productId'] != product['id'] or task.get('pending') for task in (base, localized))
            or base['status'] not in ('needs_revision', 'completed') or base.get('suiteRevisionFrom')
            or localized['status'] != 'completed' or old.get('mode') != new.get('mode') or old.get('mode') != 'suite'
            or old.get('count') != 7 or len(original_rows) != 7 or [row['index'] for row in original_rows] != list(range(7))
            or [row['shot'].get('apparelKind') for row in original_rows] != ORDER
            or not any(needs_english(row) for row in original_rows)
            or any(request.get('sourceDetailPolicy') != source_detail_contract.POLICY or request.get('preserveSourcePixels')
                   or request.get('templateExecutionPolicy') != 'official-artwork-v1' for request in (old, new))
            or new.get('noText') != old.get('noText') or new.get('referenceSha256') != old.get('referenceSha256')):
        raise ValueError('原七图、当前英语模板与同序原图不一致')
    slots = slots_for(original_rows)
    if (len(slots) != len(localized_rows) or any(slot not in (1, 2, 3, 4, 5) for slot in slots)
            or [row['index'] for row in localized_rows] != list(range(len(slots)))
            or any(not passed(row) or needs_english(row) for row in localized_rows)):
        raise ValueError('仅替换确需英文或实际未过检的附图，所有新英文附图仍须独立过检')
    for task in (base, localized):
        engine.assert_assets(task)
        source_detail_contract.assert_contract(task['sourceDetailContract'], old['referenceSha256'])
    group = gallery.variant_colours.catalog(product)
    key = gallery.variant_colours.resolve(group, product.get('masterColor'))
    if old['referenceSha256'][0] not in gallery.source_hash(product, key, group):
        raise ValueError('原主图不属于当前实际颜色')
    gallery.size_checked(product, old['apparelSuite'], group)
    from source_main_candidate_proof import preserved_main_proof
    preserved_main_proof(base, original_rows[0], engine)
    plan = copy.deepcopy(base['plan'])
    for slot, result in zip(slots, localized_rows):
        shot = result['shot']
        original_template = original_rows[slot]['shot']['officialTemplate']
        template = shot.get('officialTemplate') or {}
        if (shot.get('apparelKind') != ORDER[slot] or any(template.get(key) != original_template.get(key)
                for key in ('id', 'promptSha256', 'originalSha256', 'sha256'))):
            raise ValueError('英文附图须保留对应原版模板和真实图位')
        plan['shots'][slot] = {**copy.deepcopy(shot), 'index':slot}
    from lifestyle_variety import validate_plan
    validate_plan(plan)
    recipe = copy.deepcopy(old)
    recipe.pop('reusedPlan', None)
    recipe['brief'] = 'English artwork for Amazon US and UK. Preserve the actual original garment and the source size data.'
    assets = recipe.setdefault('assetSha256', {})
    selected = dict(zip(slots, localized_rows))
    for slot, original in enumerate(original_rows):
        result = selected.get(slot, original)
        if not passed(result) or any(result['review'].get(flag) is not True for flag in source_detail_contract.FLAGS):
            raise ValueError('新旧图仍有结构、图案、颜色或实际审核问题')
        if 1 <= slot <= 5:
            gallery.provider_checked(result, jobs)
            gallery.template_checked(result)
        assets[result['image']] = engine.asset(result['image'])[1]
    recipe['suiteRevision'] = {'version':VERSION, **copy.deepcopy(data), 'baseDigest':digest(base),
        'localizedDigest':digest(localized), 'localizedSlots':slots, 'plan':plan,
        'oldFailuresPreserved':True, 'paidImageRetriesReset':False, 'qualityThresholdsChanged':False}
    return recipe


def sources(task, engine):
    scope = task['request']['suiteRevision']
    base = engine.get(scope['baseTaskId'])
    localized = engine.get(scope['localizedTaskId'])
    if (scope.get('changeType') != CHANGE or scope.get('version') != VERSION
            or digest(base) != scope['baseDigest'] or digest(localized) != scope['localizedDigest']):
        raise ValueError('原套图或英语配图检查记录已改变')
    return scope, base, localized


def expected_rows(task, scope, base, localized):
    replacement = dict(zip(scope['localizedSlots'], localized['results']))
    rows = []
    for slot, original in enumerate(base['results']):
        owner = localized if slot in replacement else base
        row = copy.deepcopy(replacement.get(slot, original))
        row.update(index=slot, originTaskId=owner['id'], originResultIndex=row['index'])
        if slot in replacement:
            row['shot'] = copy.deepcopy(scope['plan']['shots'][slot])
        if slot == 0:
            row['sourceMainAssemblyProof'] = {'version':'source-main-completed-suite-assembly-v1',
                'sourceTaskId':base['id'], 'sourceResultIndex':0, 'sourceTaskDigest':scope['baseDigest'],
                'sourceRowDigest':digest(original), 'assembledTaskId':task['id']}
        rows.append(row)
    return rows


def source_contract(task, engine):
    scope, base, localized = sources(task, engine)
    rows = expected_rows(task, scope, base, localized)
    if (task.get('suiteRevisionFrom') != base['id'] or task.get('plan') != scope['plan']
            or task.get('results') != rows or any(engine.asset(row['image'])[1] != task['request']['assetSha256'].get(row['image']) for row in rows)):
        raise ValueError('英语套图的图片位置、文件或原检查记录已改变')
    hashes = task['request']['referenceSha256']
    for origin in (base, localized):
        source_detail_contract.assert_contract(origin['sourceDetailContract'], hashes)
        references = origin['request']['references']
        if len(references) != len(hashes) or any(engine.asset(url)[1] != sha for url, sha in zip(references, hashes)):
            raise ValueError('英文附图的真实原图已改变')
    original = base['sourceDetailContract']
    if task.get('sourceDetailContract') != original:
        raise ValueError('英语套图的同源事实契约已改变')
    return copy.deepcopy(original), {'version':'market-text-localized-suite-source-v1','sourceTaskId':base['id'],
        'localizedTaskId':localized['id'],'sourceSha256':hashes,'resultDigests':[digest(row) for row in rows]}


def execute(task, engine):
    scope, base, localized = sources(task, engine)
    if task.get('pairReviewIntendedAt'):
        raise ValueError('整套英语配图已有独立复核意图，只沿原任务对账')
    rows = expected_rows(task, scope, base, localized)
    task.update(status='reviewing', suiteRevisionFrom=base['id'], plan=copy.deepcopy(scope['plan']), results=rows,
        sourceDetailContract=copy.deepcopy(base['sourceDetailContract']), pairReviewIntendedAt=time.time())
    engine.save(task)
    task['sourceDetailContractAssemblyProof'] = source_contract(task, engine)[1]
    from lifestyle_variety import review_set
    task['lifestyleSetReview'] = review_set(task, engine.json_model)
    task.update(status='needs_revision' if task['lifestyleSetReview']['blocking'] else 'completed', completed=time.time())
    engine.save(task)
