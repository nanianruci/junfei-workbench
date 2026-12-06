"""Recheck unchanged artwork when the set review lacked the other source views."""
import copy
import time

from image_engine_suite_revision import digest, passed
from lifestyle_variety import POLICY, review_set, validate_plan


def start(data, product, engine):
    if set(data) != {'productId', 'recheckLifestyleSourceViews'} or data['productId'] != product['id']:
        raise ValueError('种草组审原片接续参数无效')
    task_id = data['recheckLifestyleSourceViews']
    with engine.LOCK:
        task = engine.get(task_id)
        if task['productId'] != product['id']:
            raise ValueError('原组审不属于当前商品')
        if task.get('lifestyleSourceViewRecheck'):
            return task
        request, rows = task['request'], task['results']
        previous = task.get('lifestyleSetReview') or {}
        if (task_id in engine.ACTIVE or task['status'] != 'needs_revision' or task.get('pending')
                or not request.get('suiteRevision') or not request.get('sourceDetailPolicy')
                or len(request.get('references', [])) < 2 or len(rows) != 7 or not all(map(passed, rows))
                or previous.get('policy') != POLICY or previous.get('blocking') is not True
                or previous.get('sourceViews') or not previous.get('issues')):
            raise ValueError('只接续原组审缺少其他真实原片且全部单图已过检的七图')
        slots = [shot['index'] for shot in validate_plan(task['plan'])]
        actual = [{'index': rows[i]['index'], 'image': rows[i]['image'],'providerJobId': rows[i].get('providerJobId')}
                  for i in slots]
        pairs = previous.get('pairs', [])
        if (slots != [3, 4, 5] or previous.get('actualImages') != actual or len(pairs) != 3
                or any(pair.get(key) is not True for pair in pairs
                       for key in ('sceneDistinct', 'modelDistinct', 'presentationDistinct'))):
            raise ValueError('原组审仍有逐对展示问题或原始图片身份不符')
        engine.assert_assets(task)
        engine.require_codex()
        task['lifestyleSourceViewRecheck'] = {
            'originalReview': copy.deepcopy(previous), 'resultsDigest': digest(rows),
            'sourceViews': copy.deepcopy(request['references']), 'newImageSubmissions': 0, 'reviewCount': 1,
        }
        task['status'] = 'queued'
        engine.save(task)
        engine.launch(task_id)
    return engine.get(task_id)


def execute(task, engine):
    scope = task['lifestyleSourceViewRecheck']
    if (scope.get('startedAt') or digest(task['results']) != scope['resultsDigest']
            or task['request']['references'] != scope['sourceViews']
            or task.get('lifestyleSetReview') != scope['originalReview']):
        raise ValueError('原组审或图片已变化，或复核已开始，须先对账')
    task['status'] = 'reviewing'
    from suite_source_contract import resolve
    resolve(task, engine)
    scope['startedAt'] = time.time()
    engine.save(task)
    task['lifestyleSetReview'] = review_set(task, engine.json_model)
    task.update(status='needs_revision' if task['lifestyleSetReview']['blocking'] else 'completed',
                completed=time.time())
    engine.save(task)
