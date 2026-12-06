"""Bind a new native foreground correction to a real original Amazon rejection.

The original commercially reviewed task is immutable. This is not a retry of
an unknown generation or an override of an old failed visual review.
"""
import copy
import json
import re
import app_paths

REVIEW_RULE = (' This original MAIN was actually rejected by Amazon for background and watermark. '
               'Independently return mainPureWhiteBackground:bool and mainNoTextOrWatermark:bool. '
               'Gray panels or retained supplier text/URLs are blocking for this repair. '
               'Keep the same real garment and wearer; unrelated styling may be naturally cropped '
               'only when every visible garment edge, cuff, collar and hem remains complete. '
               'Do not approve merely because a previous commercial review passed.')


def require_review(result):
    review = result.get('review', {})
    for key in ('mainPureWhiteBackground', 'mainNoTextOrWatermark'):
        if type(review.get(key)) is not bool:
            raise ValueError('Amazon原主图拒绝修复缺少真实复核结论：' + key)
        if not review[key]:
            review['blocking'] = True
            review.setdefault('issues', []).append('原Amazon主图拒绝未修复：' + key)


def freeze(scope, recipe, product_id, engine):
    if (not isinstance(scope, dict) or set(scope) != {'sourceTaskId', 'publicationJobId', 'marketplace'}
            or scope['marketplace'] != 'UK'
            or any(not re.fullmatch(r'[a-f0-9]{32}', str(scope[k])) for k in ('sourceTaskId', 'publicationJobId'))):
        raise ValueError('须绑定原图任务、原刊登及实际英国主图拒绝')
    parent = engine.get(scope['sourceTaskId'])
    req = parent.get('request', {})
    results = parent.get('results', [])
    if (parent.get('productId') != product_id or parent.get('status') != 'completed'
            or parent.get('pending') or len(results) != 1
            or results[0].get('shot', {}).get('apparelKind') != 'white'
            or results[0].get('productionMethod') != 'commercially-reviewed-original-photo-v1'
            or req.get('referenceSha256') != recipe.get('referenceSha256')
            or req.get('sourceDetailPolicy') != 'source-grounded-details-v1'):
        raise ValueError('原商用原片、同款来源或已知完整结果不符')
    folder = app_paths.DATA / 'publication-flow' / scope['publicationJobId']
    packet = json.loads((folder / 'input.json').read_text('utf8'))['input']
    receipt = json.loads((folder / 'receipt.json').read_text('utf8'))
    failure = receipt.get('ukPublish', {}).get('failureObservation', {})
    if (receipt.get('jobId') != scope['publicationJobId'] or receipt.get('productId') != product_id
            or receipt.get('accountId') != 1 or packet.get('accountId') != 1
            or receipt.get('snapshotSha256') != packet.get('sha256')
            or failure.get('failed') is not True or failure.get('identityVerified') is not True
            or not failure.get('responseFingerprint') or not failure.get('skus')):
        raise ValueError('未取得原账号真实Amazon拒绝回执，不能另建纠正')
    affected = set(failure['skus'])
    actual_codes = set()
    for message in failure.get('messages', []):
        code = message.get('code')
        if code == '18448' and message.get('severity') == 'WARNING':
            continue
        if (message.get('sku') not in affected or code not in ('100581', '100588')
                or message.get('severity') != 'ERROR'):
            raise ValueError('存在未适配的原刊登错误，不能只按主图处理')
        actual_codes.add(code)
    if actual_codes != {'100581', '100588'}:
        raise ValueError('必须有真实背景与文字水印两项拒绝')
    for sku in affected:
        row = next((r for r in packet['goodsItems'] if r['sku'] == sku), None)
        asset = packet['assets'][row['imageIndices'][0]] if row else {}
        if (asset.get('taskId') != parent['id'] or asset.get('resultIndex') != 0
                or asset.get('image') != results[0]['image']):
            raise ValueError('失败SKU主图不属于该原图任务')
    return {**copy.deepcopy(scope), 'version': 'original-amazon-main-rejection-v1',
            'publishId': failure['publishId'], 'failureFingerprint': failure['responseFingerprint'],
            'originalFailureObservation': copy.deepcopy(failure),
            'originalImage': results[0]['image'], 'affectedSkus': sorted(affected),
            'oldFailuresAndCountsPreserved': True, 'newGarmentGenerationsAllowed': False}
