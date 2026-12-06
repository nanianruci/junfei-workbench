"""One source-bound foreground continuation when an original was not white."""

import copy
import hashlib
import json
import time
import uuid
from contextlib import closing

import image_engine_source_main as original_main
import source_main_cutout as foreground
from image_engine_suite_revision import digest


POLICY = 'source-main-original-nonwhite-background-recovery-v1'


def eligible(base):
    request = base.get('request') or {}
    checks = (base.get('sourceMainMaskReviews') or {}).get('0') or {}
    artifacts = base.get('sourceMainArtifacts') or {}
    shots = (base.get('plan') or {}).get('shots') or []
    return (
        base.get('status') == 'failed'
        and request.get('mode') == 'suite'
        and request.get('count') == 7
        and request.get('mainProductionPolicy') == original_main.POLICY
        and request.get('sourceDetailPolicy') == 'source-grounded-details-v1'
        and request.get('fidelityPolicy', {}).get('garmentKind') == 'upper'
        and request.get('apparelSuite', {}).get('counts', {}).get('white') == 1
        and not request.get('preserveSourcePixels')
        and not any(request.get(key) for key in (
            'sourceMainBackgroundPolicy', 'sourceMainBackgroundRecovery', 'reusedPlan',
            'reusedGeneration', 'reusedPlates', 'sourceMainSelectionRecovery', 'recheckSourceMaterialMask',
            'recheckWhiteSourceMeasurement'))
        and not any(base.get(key) for key in (
            'pending', 'results', 'attempts', 'automaticCorrections', 'providerJobId',
            'sourceMainInstanceVision', 'sourceGenerationLedger'))
        and len(shots) == len((base.get('plannerProposal') or {}).get('shots') or []) == 7
        and shots[0].get('apparelKind') == 'white'
        and shots[0].get('sourceIndex') == 0
        and base.get('sourceMainProductionStarted') == {'0': True}
        and set(artifacts) == {'0'}
        and artifacts['0'].get('proof', {}).get('originalPixelsRetainedByExactCropAndUniformResampling') is True
        and bool(base.get('sourceDetailContract'))
        and checks.get('targetCategoryCorrect') is True
        and checks.get('completeVisibleGarmentRetained') is True
        and checks.get('neutralWhiteBackgroundAlreadyPresent') is False
        and bool(checks.get('issues'))
        and str(base.get('error', '')).startswith('原片主图独立选区/完整性核实未通过：')
    )


def checked_source(base, product, engine):
    import image_engine_gallery as gallery
    import source_detail_contract

    request = base['request']
    engine.assert_assets(base)
    source_detail_contract.assert_contract(base['sourceDetailContract'], request['referenceSha256'])
    group = gallery.variant_colours.catalog(product)
    master = gallery.variant_colours.colour_key(product.get('masterColor'))
    if master not in group or request['referenceSha256'][0] not in gallery.source_hash(product, master, group):
        raise ValueError('原片不属于当前商品已核实母版颜色')
    files = base['sourceMainArtifacts']['0']['files']
    for row in files.values():
        if engine.asset(row['url'])[1] != row['sha256']:
            raise ValueError('原失败的图片或选区字节已变化')


def start(data, product, engine):
    import source_main_instance_selection as instance
    import source_main_measurement_purpose as measurement

    scope = data.get('sourceMainBackgroundRecovery')
    if (set(data) != {'productId', 'sourceMainBackgroundRecovery'} or data['productId'] != product['id']
            or not isinstance(scope, dict) or set(scope) != {'sourceTaskId'}
            or not isinstance(scope['sourceTaskId'], str)):
        raise ValueError('只能接续当前商品原白底失败任务，不接收手工选区或替换原图')
    base_id = scope['sourceTaskId']
    request_id = hashlib.sha256(f'{POLICY}:{product["id"]}:{base_id}'.encode()).hexdigest()
    with engine.LOCK, closing(engine.db()) as conn:
        existing = conn.execute('SELECT body FROM tasks WHERE request_id=?', (request_id,)).fetchone()
        if existing:
            return json.loads(existing[0])
        base = engine.get(base_id)
        if base.get('productId') != product['id'] or not eligible(base):
            raise ValueError('仅接续原片确实不是白底且完整的已核实终态，原调用未知或已经生成附图时拒绝')
        reference = base['request']['referenceSha256'][0]
        for (raw,) in conn.execute('SELECT body FROM tasks'):
            prior = json.loads(raw)
            request = prior.get('request') or {}
            if (prior.get('productId') == product['id'] and request.get('referenceSha256', [])[:1] == [reference]
                    and request.get('sourceMainBackgroundPolicy')):
                raise ValueError('同一原片已沿前景策略执行，只能对账')
        engine.require_codex()
        checked_source(base, product, engine)
        request = copy.deepcopy(base['request'])
        request.update(sourceMainBackgroundPolicy=foreground.POLICY, sourceMainBriefPolicy=foreground.BRIEF_POLICY,
                       foregroundSelectionPolicy=instance.POLICY, sourceMainSelectionPurpose=measurement.POLICY)
        request['sourceMainBackgroundRecovery'] = {
            'version': POLICY, 'sourceTaskId': base_id, 'baseDigest': digest(base),
            'maximumForegroundSelectionAttempts': 1, 'newMainImageGenerations': 0,
            'newSourceAnalyses': 0, 'newSuitePlans': 0,
            'oldFailureAndCallsPreserved': True, 'qualityThresholdsChanged': False,
        }
        request['reusedPlan'] = {
            'proposal': copy.deepcopy(base['plannerProposal']), 'parentTaskId': base_id,
            'sourceDetailContract': copy.deepcopy(base['sourceDetailContract']),
        }
        task = {key: copy.deepcopy(base[key]) for key in ('productId', 'productName', 'version')}
        task.update(id=uuid.uuid4().hex, requestId=request_id, signature=digest(request), request=request,
                    status='queued', created=time.time(), results=[], sourceMainBackgroundParentId=base_id)
        engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])


def selection_feedback(task, engine):
    scope = task['request']['sourceMainBackgroundRecovery']
    base = engine.get(scope['sourceTaskId'])
    if (not eligible(base) or scope['baseDigest'] != digest(base) or base['productId'] != task['productId']
            or scope.get('version') != POLICY
            or base['request']['referenceSha256'] != task['request']['referenceSha256']):
        raise ValueError('原失败或原图变化，不能接续白底前景')
    return {
        'independentSourceMaskReview': copy.deepcopy(base['sourceMainMaskReviews']['0']),
        'purpose': 'Choose only the actual garment on this unchanged source. Preserve visible cuffs and exclude the mannequin or stand. The scene is processed separately by the fixed original-RGB foreground matte.',
    }
