"""Recheck the actual final correction with its frozen brief and safe white margin.

No new generation, manual mask, garment retouch or changed quality threshold.
"""
import copy, hashlib, json, time, uuid
from contextlib import closing
from PIL import Image, ImageOps
from image_engine_suite_revision import digest, passed

VERSION = 'frozen-main-correction-context-and-margin-v1'

def padded(image):
    if image.width != image.height:
        raise ValueError('仅处理完整原生方图，不裁切补救错误比例')
    amount = round(image.width * .04)
    return ImageOps.expand(image.convert('RGB'), border=amount, fill='white').resize(
        image.size, Image.Resampling.LANCZOS), {
            'inputSize': list(image.size), 'paddingPixels': amount,
            'outputSize': list(image.size), 'scaleX': image.width/(image.width+2*amount),
            'scaleY': image.height/(image.height+2*amount), 'garmentPixelsCropped': 0,
            'stretched': False, 'manualCoordinates': False, 'newImageGenerations': 0}

def start(data, product, engine):
    import image_provider, image_engine_gallery as gallery
    if set(data) != {'productId', 'reviewCorrectedMainContext'} or data['productId'] != product['id']:
        raise ValueError('最终主图上下文接续仅接受原任务号')
    parent_id = data['reviewCorrectedMainContext']
    with engine.LOCK, closing(engine.db()) as conn:
        rid = hashlib.sha256((VERSION+':'+str(parent_id)).encode()).hexdigest()
        old = conn.execute('SELECT body FROM tasks WHERE request_id=?', (rid,)).fetchone()
        if old:
            return json.loads(old[0])
        base = engine.get(parent_id)
        req = base['request']; grant = req.get('authorizedExtraCorrection') or {}
        rows = base.get('results', [])
        if (base['productId'] != product['id'] or base['status'] != 'needs_revision'
                or base.get('pending') or req.get('correctedMainContext')
                or req.get('count') != 1 or len(rows) != 1
                or rows[0].get('automaticAttempt') != 4
                or rows[0].get('shot', {}).get('apparelKind') != 'white'
                or rows[0].get('compositionReview', {}).get('pass') is not True
                or rows[0].get('review', {}).get('blocking') is not True
                or grant.get('maximumTotalAttempts') != 4 or not grant.get('userInstruction')
                or [x.get('attempt') for x in base.get('sourceGenerationLedger', [])] != [1,2,3,4]):
            raise ValueError('仅接续完整四次、构图数值已过检且旧上下文未更新的原主图')
        engine.assert_assets(base)
        gallery.provider_checked(rows[0], {j['id']:j for j in image_provider.jobs()['jobs']})
        import reference_generated_main
        reference_generated_main.verify(req, rows[0], req['referenceGeneratedMain']['colourKey'])
        recipe = copy.deepcopy(req)
        original_sha = engine.asset(rows[0]['image'])[1]
        recipe['assetSha256'][rows[0]['image']] = original_sha
        recipe['correctedMainContext'] = {'version': VERSION, 'sourceTaskId': parent_id,
            'parentDigest': digest(base), 'originalImageSha256': original_sha,
            'originalBrief': req['brief'], 'finalCorrectionInstruction': grant['userInstruction'],
            'newImageGenerations': 0, 'maximumAdditionalReviews': 1,
            'qualityThresholdsChanged': False}
        recipe['brief'] = (req['brief'] + '\n\n[CURRENT FROZEN CORRECTION OVERRIDES EARLIER LAYOUT ONLY]\n'
            + grant['userInstruction'] + '\nThe final correction replaced the initial side-by-side layout. '
            'Judge the actual arrangement for clear, natural presentation; do not require the superseded layout. '
            'Source photographs, structure, proportions, fine ribs, true colour and complete garment boundaries remain binding. '
            'Differentiate sewn physical buttons from EMPTY stitched buttonholes; inspect their actual pixels, '
            'do not count every round detail as a button and do not presume a prior count was wrong. '
            'The current delivery adds uniform 4% white canvas padding and uniformly resamples the entire original photograph, '
            'without cropping, retouching, stretching or changing garment construction. Verify the resulting margins independently.')
        task = {k:copy.deepcopy(v) for k,v in base.items() if k not in
                ('id','requestId','request','signature','status','created','updated','completed','error','leaseUntil')}
        task.update(id=uuid.uuid4().hex, requestId=rid, request=recipe, signature=digest(recipe),
                    version=VERSION, status='queued', created=time.time())
        engine.require_codex(); engine.save(task)
    engine.launch(task['id'])
    return engine.get(task['id'])

def execute(task, engine):
    scope = task['request']['correctedMainContext']; base = engine.get(scope['sourceTaskId'])
    if digest(base) != scope['parentDigest'] or task.get('correctedMainContextStarted'):
        raise ValueError('原图/回执改变或接续已执行，不重复质检')
    row = task['results'][0]
    image, sha = engine.asset(row['image'])
    if sha != scope['originalImageSha256']:
        raise ValueError('原成图字节变化')
    task['correctedMainContextStarted'] = True
    task['correctedMainContextHistory'] = [{'sourceTaskId':base['id'], 'result':copy.deepcopy(row),
                                           'originalBrief':scope['originalBrief']}]
    output, transform = padded(image)
    candidate = engine.cache(output)
    row['image'] = candidate['url']
    row['correctedContextMargin'] = {**transform, 'inputUrl':base['results'][0]['image'],
        'inputSha256':sha, 'outputSha256':engine.asset(candidate['url'])[1]}
    row['shot'] = copy.deepcopy(row['shot'])
    row['shot']['scene'] = scope['finalCorrectionInstruction']
    row.pop('review', None); row.pop('compositionReview', None)
    engine.save(task)
    engine.review(task, row, task['request']['references'][row['shot']['sourceIndex']])
    task.update(status='completed' if passed(row) else 'needs_revision', completed=time.time())
    task['correctedMainContextAudit'] = {'additionalIndependentReviews':1, 'newImageGenerations':0,
        'garmentRetouch':0, 'oldFailuresAndFourGenerationsPreserved':True,
        'qualityThresholdsChanged':False, 'furtherReviewAllowed':False}
    task.pop('pending', None); engine.save(task)
