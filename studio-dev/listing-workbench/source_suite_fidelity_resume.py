"""Resume unsent template slots after source-only colour measurement fails."""
import copy
from contextlib import closing
import math
import re

from image_engine_suite_revision import digest, passed


BOUNDARY_ERROR = '衣料边界与独立衣料证据仍冲突，不能自动换色'
DETAIL_SELECTION_ERROR = '未识别到该产品的衣服区域，请检查原图是否清晰、主体是否完整'
DETAIL_CONTOUR_ERROR = '人体或衣物轮廓识别不足，已停止自动扩展选区'


def local_analysis_scope(task, slot):
    """A frozen same-product macro need not contain a whole garment mask.

    This only selects an optional source anchor. It never approves an image,
    alters the source, or replaces the independent colour/structure review.
    """
    if task.get('error') == BOUNDARY_ERROR:
        return 'source_boundary_conflict'
    if task.get('error') not in (DETAIL_SELECTION_ERROR,DETAIL_CONTOUR_ERROR):
        raise ValueError('原任务不是可接续的本地衣料分析故障')
    request = task['request']
    shot = task.get('plan', {}).get('shots', [])[slot]
    index = shot.get('sourceIndex')
    refs = request.get('apparelSuite', {}).get('references', [])
    matches = [ref for ref in refs if ref.get('sourceIndex') == index
               and ref.get('role') == 'detail' and ref.get('sameProduct') is True]
    if (shot.get('layout') != 'detail' or shot.get('apparelKind') != 'seller'
            or type(index) is not int or not 0 <= index < len(request.get('references', []))
            or len(matches) != 1
            or matches[0].get('url') != request['references'][index]
            or matches[0].get('sha256') != request['referenceSha256'][index]
            or not any(index in part['sourceIndices'] for part in task['sourceDetailContract']['parts'])):
        raise ValueError('完整衣服识别失败仅能接续已核实同款的细节原片')
    crop = shot.get('sourceCrop')
    if (not isinstance(crop, list) or len(crop) != 4
            or any(type(value) not in (int, float) or not math.isfinite(value) for value in crop)
            or not (0 <= crop[0] < 1 and 0 <= crop[1] < 1 and crop[2] > 0 and crop[3] > 0
                    and crop[0] + crop[2] <= 1 and crop[1] + crop[3] <= 1)):
        raise ValueError('细节原片缺少有效的冻结参考区域')
    return 'verified_detail_macro_without_whole_garment_mask'


def settled_boundary_scope(task, engine, *, require_passed_main=True, product=None):
    import image_engine_gallery as gallery
    import image_provider
    import source_detail_contract

    request, rows = task['request'], task['results']
    slot = len(rows)
    shots = task.get('plan', {}).get('shots', [])
    if (task['id'] in engine.ACTIVE or task['status'] != 'failed'
            or request.get('mode') != 'suite' or request.get('count') != 7
            or request.get('templateExecutionPolicy') != 'official-artwork-v1'
            or request.get('sourceDetailPolicy') != source_detail_contract.POLICY
            or not request.get('fidelityPolicy') or request.get('preserveSourcePixels')
            or not 1 <= slot <= 5 or len(shots) != 7 or not shots[slot].get('officialTemplate')
            or [row['index'] for row in rows] != list(range(slot))
            or not all(map(passed, rows if require_passed_main else rows[1:]))
            or (rows[0].get('productionMethod') != 'verified-source-pixel-main-v1' and not request.get('referenceMainSuiteRecovery'))
            or str(slot) in task.get('renderPromptFormats', {})):
        raise ValueError('仅接续原片主图已过检、下一个模板图位尚未提交的本地分析故障')
    engine.assert_assets(task)
    source_detail_contract.assert_contract(task['sourceDetailContract'], request['referenceSha256'])
    local_analysis = local_analysis_scope(task, slot)
    generated_main=bool(request.get('referenceMainSuiteRecovery'))
    if generated_main:
        if not isinstance(product,dict)or product.get('id')!=task['productId']:raise ValueError('生成式母版须核对当前同商品事实')
        __import__('reference_main_suite_recovery').verify_main_result(task,rows[0],product,engine)
    elif require_passed_main:
        from source_main_candidate_proof import preserved_main_proof
        preserved_main_proof(task, rows[0], engine)
    jobs = {job['id']: job for job in image_provider.jobs()['jobs']}
    prefix = 'image-engine-' + task['id'] + '-'
    expected = set()
    if generated_main:
        gallery.provider_checked(rows[0],jobs)
        expected.add(prefix+'0')
        if rows[0].get('automaticAttempt')==2:expected.add(prefix+'0-automatic-quality-correction-1')
    for row in [*rows[1:], *task.get('attempts', [])]:
        gallery.provider_checked(row, jobs)
        if not 0 < row['index'] < slot:
            raise ValueError('未提交图位存在原成图回执')
        gallery.template_checked(row)
        suffix = '-automatic-quality-correction-1' if row.get('automaticAttempt') == 2 else ''
        expected.add(prefix + str(row['index']) + suffix)
    with closing(image_provider.storage()) as db:
        attempts = dict(db.execute('SELECT slot,state FROM submission_attempts WHERE product_id=? AND slot LIKE ?',
                                   (task['productId'], prefix + '%')))
    pending = task.get('pending')
    if (set(attempts) != expected or any(state != 'recorded' for state in attempts.values())
            or pending and (pending.get('slot') not in expected
                            or task.get('providerJobId') != rows[-1].get('providerJobId'))):
        raise ValueError('存在未核实图位或提供方提交意图，停止接续')
    return {
        'slot': slot, 'failedSourceIndex': shots[slot]['sourceIndex'], 'originalTaskDigest': digest(task),
        'originalError': task['error'], 'settledPending': copy.deepcopy(pending),
        'retainedResultsDigest': digest(rows), 'providerSlots': sorted(expected),
        'originalCorrectionCount': len(task.get('automaticCorrections', [])),
        'localAnalysisScope': local_analysis,
    }


def start(data, product, engine):
    if set(data) != {'productId', 'resumeSourceSuiteFidelity'} or data['productId'] != product['id']:
        raise ValueError('原套图衣料分析接续参数无效')
    task_id = data['resumeSourceSuiteFidelity']
    if not isinstance(task_id, str) or not re.fullmatch('[a-f0-9]{32}', task_id):
        raise ValueError('缺少原套图任务编号')
    with engine.LOCK:
        task = engine.get(task_id)
        if task['productId'] != product['id']:
            raise ValueError('原套图不属于当前商品')
        if task.get('sourceSuiteFidelityResume'):
            return task
        scope = settled_boundary_scope(task, engine,product=product)
        engine.require_codex()
        task['sourceSuiteFidelityResume'] = scope
        task.pop('error')
        task.pop('pending', None)
        task['status'] = 'queued'
        engine.save(task)
        engine.launch(task_id)
    return engine.get(task_id)


def source_crop(task, shot, truth):
    """Use only an existing source-only crop as optional template input."""
    crop = next((candidate['sourceCrop'] for candidate in task['plan']['shots']
                 if candidate['sourceIndex'] == shot['sourceIndex'] and candidate.get('sourceCrop')), None)
    if crop is None:
        return None
    x, y, w, h = crop
    box = (round(x * truth.width), round(y * truth.height),
           round((x + w) * truth.width), round((y + h) * truth.height))
    if not (0 <= box[0] < box[2] <= truth.width and 0 <= box[1] < box[3] <= truth.height):
        raise ValueError('冻结的原片参考区域无效')
    return truth.crop(box), box
