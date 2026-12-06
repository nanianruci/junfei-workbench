"""One same-ID planner recovery after a recorded 502 and zero image intents.

Keeps the returned source analysis, original immutable recipe, failure and all
attempts. Does not claim that the failed upstream text request was unbilled.
"""
import copy
import re
import time
from contextlib import closing

from image_engine_suite_revision import digest

FIELD = 'plannerTransportRecovery'
POLICY = 'same-record-returned-source-planner-502-once-v1'


def assert_eligible(base, product, diagnostic, contract_check):
    req = base.get('request') or {}
    match = re.fullmatch(r'Codex Tools HTTP 502：(.+)；错误记录 ([a-f0-9]{32})，未自动重试', base.get('error', ''))
    if (base.get('productId') != product['id'] or base.get('status') != 'failed'
            or base.get(FIELD) or req.get('mode') != 'suite' or req.get('count') != 7
            or req.get('sourceDetailPolicy') != 'source-grounded-details-v1'
            or req.get('templateExecutionPolicy') != 'official-artwork-v1'
            or [s.get('kind') for s in req.get('apparelSuite', {}).get('slots', [])] != ['white', 'seller', 'seller', 'ins', 'ins', 'ins', 'size']
            or any(base.get(k) for k in ('results', 'pending', 'attempts', 'automaticCorrections', 'providerJobId',
                                         'plan', 'plannerProposal', 'backgroundPlates', 'sourceMainProductionStarted', 'skuBinding'))
            or not base.get('sourceDetailContract') or not match
            or diagnostic.get('id') != match[2] or diagnostic.get('httpStatus') != 502
            or diagnostic.get('provider') != 'Codex Tools' or diagnostic.get('path') != '/v1/chat/completions'
            or diagnostic.get('message') != match[1] or diagnostic.get('retrySubmitted') is not False
            or diagnostic.get('rawResponseSaved') is not False):
        raise ValueError('只接续已返回原分析、明确502且规划/图片均未返回的原七图任务')
    if not any(marker in diagnostic['message'] for marker in ('error decoding response body', 'client error (Connect)')):
        raise ValueError('不是本入口已核对的规划传输错误；超时或未知结果只对账')
    if not req.get('references') or not req.get('referenceSha256'):
        raise ValueError('缺少原参考图及SHA')
    contract_check(base['sourceDetailContract'], req['referenceSha256'])


def assert_no_image_intents(base, storage):
    with closing(storage()) as connection:
        sent = connection.execute('SELECT 1 FROM submission_attempts WHERE product_id=? AND slot LIKE ? LIMIT 1',
                                  (base['productId'], 'image-engine-' + base['id'] + '-%')).fetchone()
    if sent:
        raise ValueError('原任务已有图片提交意图，不能按规划502接续')


def start(data, product, engine):
    scope = data.get('resumePlannerAfter502')
    if (set(data) != {'productId', 'resumePlannerAfter502'} or data['productId'] != product['id']
            or not isinstance(scope, dict) or set(scope) != {'sourceTaskId', 'confirmed', 'userInstruction'}
            or scope.get('confirmed') is not True or not isinstance(scope.get('userInstruction'), str)
            or not 10 <= len(scope['userInstruction']) <= 2000):
        raise ValueError('原规划502接续须明确原ID及有界接续依据')
    import source_detail_contract
    import image_provider
    import image_engine_gallery as gallery
    import image_engine_source_analysis_retry
    with engine.LOCK:
        base = engine.get(scope['sourceTaskId'])
        if base.get(FIELD):
            if base['productId'] != product['id'] or base[FIELD]['scope'] != scope:
                raise ValueError('原规划接续已冻结，不替换范围或新增机会')
            return base
        diagnostic = image_engine_source_analysis_retry.diagnostic_for(base)
        assert_eligible(base, product, diagnostic, source_detail_contract.assert_contract)
        engine.assert_assets(base)
        groups = gallery.variant_colours.catalog(product)
        owned = {sha for key in groups for sha in gallery.source_hash(product, key, groups)}
        if base['request']['referenceSha256'][0] not in owned:
            raise ValueError('原规划主图已不属于当前同款颜色档案')
        assert_no_image_intents(base, image_provider.storage)
        engine.require_codex()
        original = copy.deepcopy(base)
        base[FIELD] = {'policy': POLICY, 'scope': copy.deepcopy(scope), 'phase': 'queued',
                       'originalSnapshot': original, 'originalDigest': digest(original),
                       'requestDigest': digest(base['request']), 'sourceContractDigest': digest(base['sourceDetailContract']),
                       'originalFailure': base['error'], 'diagnostic': copy.deepcopy(diagnostic),
                       'maximumAdditionalPlannerCalls': 1, 'newSourceAnalysisCalls': 0,
                       'imageSubmissionsBeforeRecovery': 0, 'originalUpstreamBillingKnown': False,
                       'oldFailuresAndCountsPreserved': True, 'qualityThresholdsChanged': False}
        base.pop('error', None)
        base.update(status='queued', completed=None)
        engine.save(base)
    engine.launch(base['id'])
    return engine.get(base['id'])


def plan(task, engine, direction, context, references):
    scope = task[FIELD]
    if (scope.get('policy') != POLICY or digest(scope['originalSnapshot']) != scope['originalDigest']
            or digest(task['request']) != scope['requestDigest']
            or digest(task['sourceDetailContract']) != scope['sourceContractDigest']):
        raise ValueError('原规划接续的输入、分析或失败记录变化')
    if scope.get('returnedProposal') is not None:
        if digest(scope['returnedProposal']) != scope.get('returnedProposalDigest'):
            raise ValueError('原已返回规划回执变化，未调用模型')
        return copy.deepcopy(scope['returnedProposal'])
    if scope.get('intent'):
        raise ValueError('原新增规划请求结果未知，只核对原回执，不再次调用')
    scope['intent'] = {'operation': 'one_same_record_original_template_plan', 'startedAt': time.time(),
                       'directionDigest': digest(direction), 'contextDigest': digest(context),
                       'referenceDigest': digest(references)}
    scope['phase'] = 'planner_request_unknown'
    engine.save(task)
    result = engine.json_model(direction, context, references, 'official_original_template_suite_plan')
    scope['returnedProposal'] = copy.deepcopy(result)
    scope['returnedProposalDigest'] = digest(result)
    scope['phase'] = 'planner_response_returned'
    engine.save(task)
    return result
