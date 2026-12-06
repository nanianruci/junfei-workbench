"""Template-directed real-photo detail layouts after returned redraw failures.

Codex plans the layout from actual template artwork. Only source photograph
pixels are resampled; every result still needs the original independent QA.
"""
import copy
import time

from PIL import Image, ImageDraw, ImageOps
from image_engine_suite_revision import digest, passed

VERSION = 'verified-source-detail-layout-v1'


def compose(source, layers, texts=None):
    import image_source_layers
    image_source_layers.validate_layers({'sourceLayers': layers})
    if any(layer['kind'] != 'detail' for layer in layers):
        raise ValueError('细节原片排版仅接受真实照片裁切')
    canvas = Image.new('RGB', (1600, 1600), 'white')
    coverage = Image.new('L', canvas.size)
    for layer in layers:
        photo = source
        if isinstance(source,dict):
            index=layer.get('sourceIndex')
            if type(index)is not int or index not in source:raise ValueError('细节图层没有绑定实际原片')
            photo=source[index]
        x, y, w, h = layer['crop']
        crop = (round(x * photo.width), round(y * photo.height),
                round((x + w) * photo.width), round((y + h) * photo.height))
        x, y, w, h = layer['box']
        box = (round(x * 1600), round(y * 1600), round((x + w) * 1600), round((y + h) * 1600))
        if not (0 <= crop[0] < crop[2] <= photo.width and 0 <= crop[1] < crop[3] <= photo.height
                and 0 <= box[0] < box[2] <= 1600 and 0 <= box[1] < box[3] <= 1600):
            raise ValueError('细节原片裁切/排版区域无效')
        piece = ImageOps.fit(photo.crop(crop).convert('RGB'), (box[2] - box[0], box[3] - box[1]),
                             method=Image.Resampling.LANCZOS)
        mask = Image.new('L', piece.size, 255)
        if layer.get('shape', 'rectangle') == 'ellipse':
            mask = Image.new('L', piece.size)
            ImageDraw.Draw(mask).ellipse((0, 0, piece.width - 1, piece.height - 1), fill=255)
        canvas.paste(piece, box[:2], mask);coverage.paste(255, box, mask)
    if coverage.getextrema() != (255, 255):
        raise ValueError('细节照片须连续铺满画布，不能用空白卡片凑图')
    if texts:
        from size_chart_layouts import face
        if not isinstance(texts,list) or not 1<=len(texts)<=4:raise ValueError('模板文字数量无效')
        draw=ImageDraw.Draw(canvas)
        for item in texts:
            text=item.get('text');box=item.get('box');style=item.get('style')
            image_source_layers.normalized_box(box,'模板文字位置')
            if (not isinstance(text,str)or not text.strip()or len(text)>70 or '\n'in text
                    or style not in ('heading','caption')):raise ValueError('模板文字须为短小的已核实商品事实')
            x,y,w,h=box;size=72 if style=='heading' else 42
            font=face(size,True);lines=[];line=''
            for word in text.split():
                candidate=(line+' '+word).strip()
                if draw.textlength(word,font=font)>w*1600:raise ValueError('模板文字不可清晰排版')
                if draw.textlength(candidate,font=font)>w*1600:lines.append(line);line=word
                else:line=candidate
            if line:lines.append(line)
            if len(lines)*(size+8)>h*1600:raise ValueError('模板文字超出实际区域')
            draw.multiline_text((round(x*1600),round(y*1600)),'\n'.join(lines),font=font,fill='#222222',spacing=8,
                                stroke_width=2,stroke_fill='white')
    return canvas


def start(data, product, engine):
    scope = data.get('reworkSourceDetailLayouts')
    if (set(data) != {'productId', 'reworkSourceDetailLayouts'} or data['productId'] != product['id']
            or not isinstance(scope, dict) or set(scope) != {'sourceTaskId', 'slots', 'userInstruction'}
            or scope.get('slots') != [1, 2] or not isinstance(scope.get('userInstruction'), str)
            or not 8 <= len(scope['userInstruction']) <= 2000):
        raise ValueError('须明确沿原七图用真实原片返工两张细节图')
    with engine.LOCK:
        task = engine.get(scope['sourceTaskId'])
        if task['productId'] != product['id']:
            raise ValueError('原七图不属于当前商品')
        if task.get('sourceDetailLayoutRework'):
            if task['sourceDetailLayoutRework']['grant'] != scope:
                raise ValueError('原片细节返工已存在，不换指令重复执行')
            return task
        rows, req = task.get('results', []), task.get('request', {})
        if (task['id'] in engine.ACTIVE or task['status'] != 'needs_revision' or task.get('pending')
                or not task.get('explicitSuiteRework', {}).get('completed') or len(rows) != 7
                or req.get('preserveSourcePixels') or not passed(rows[0]) or not passed(rows[6])
                or any(rows[slot].get('automaticAttempt') != 3 or passed(rows[slot]) for slot in (1, 2))):
            raise ValueError('仅处理原七图已返回的第三次细节重绘失败，未知不继续')
        import source_detail_contract
        source_detail_contract.assert_contract(task['sourceDetailContract'], req['referenceSha256'])
        for slot in (1, 2):
            card = task['plan']['shots'][slot];index = card['sourceIndex']
            refs = req.get('apparelSuite', {}).get('references', [])
            if (card.get('apparelKind') != 'seller' or card.get('layout') != 'detail'
                    or not any(ref.get('sourceIndex') == index and ref.get('role') == 'detail'
                               and ref.get('sameProduct') is True and ref.get('sha256') == req['referenceSha256'][index]
                               for ref in refs)):
                raise ValueError('细节返工缺少真实同款近照及其冻结SHA')
        engine.require_codex();engine.assert_assets(task)
        task['sourceDetailLayoutRework'] = {'version': VERSION, 'grant': copy.deepcopy(scope),
            'priorResultsDigest': digest(rows), 'priorPlanDigest': digest(task['plan']),
            'originalResults': copy.deepcopy(rows), 'originalPlan': copy.deepcopy(task['plan']),
            'originalAutomaticCorrections': copy.deepcopy(task.get('automaticCorrections', [])),
            'layouts': {}, 'newImageGenerationCalls': 0, 'qualityThresholdsChanged': False}
        task['status'] = 'queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def execute(task, engine):
    scope = task['sourceDetailLayoutRework']
    if scope.get('started') or digest(task['results']) != scope['priorResultsDigest'] or digest(task['plan']) != scope['priorPlanDigest']:
        raise ValueError('本轮真实原片排版已开始或原记录改变，只能对账')
    scope['started'] = True;engine.save(task)
    for slot in (1, 2):
        old = copy.deepcopy(task['results'][slot]);card = copy.deepcopy(old['shot'])
        source_url = task['request']['references'][card['sourceIndex']]
        source, sha = engine.asset(source_url);template = card['officialTemplate']
        scope['layouts'][str(slot)] = {'intentAt': time.time(), 'source': source_url, 'sourceSha256': sha,
                                      'templateId': template['id'], 'templateSha256': template['sha256'],
                                      'completeOriginalPrompt': template['prompt']}
        engine.save(task)
        proposed = engine.json_model(
            'Plan ONE square real-source-photo detail layout, using supplied original template artwork for hierarchy. '
            'Return JSON {sourceLayers:[{kind:"detail",box:[x,y,w,h],crop:[x,y,w,h],shape:"rectangle"|"ellipse"}],reason:str}. '
            'Use 1–4 real source-image layers; coordinates normalized 0..1. Source image 1 is the ONLY merchandise '
            'photograph; reference image 2 is the template, never merchandise. All output pixels must be covered '
            'by these actual photographic layers. Use a full-canvas base or tiling, and template-directed detail '
            'insets as appropriate. No text, generated fabric, invented seams, people or accessories. Crop out '
            'supplier captions and empty source borders; do not turn them into artwork. Keep actual '
            'source-visible neckline/rib/edge details large, naturally proportioned and legible. Circles may '
            'overlay a full photo. No white/grey slabs containing small photographs. Crops may intentionally '
            'focus on a detail; they cannot invent a missing view. Retain a different buyer question for each slot.',
            {'slot': slot, 'sourceSize': [source.width, source.height], 'originalShot': card,
             'completeOriginalTemplatePrompt': template['prompt'], 'actualPriorFailures': old['review']['issues'],
             'sourceOnlyDetails': task['sourceDetailContract']}, [source_url, template['url']],
            'source_photo_detail_layout_rework_' + str(slot))
        layers = proposed.get('sourceLayers');output = compose(source, layers)
        scope['layouts'][str(slot)].update(proposal=copy.deepcopy(proposed), sourceLayers=copy.deepcopy(layers))
        saved = engine.cache(output)
        card.update(sourceLayers=copy.deepcopy(layers), copy=[],
                    scene='Real source photograph pixels arranged with the assigned original template hierarchy; no product redraw.')
        result = {'index': slot, 'image': saved['url'], 'raw': saved['url'], 'rawModelOutput': source_url,
                  'source': source_url, 'sourceSha256': sha, 'sha256': saved['sha256'], 'aspectValid': True,
                  'shot': card, 'productionMethod': VERSION, 'originTaskId': task['id'], 'originResultIndex': slot,
                  'sourceLayoutReview': True, 'sourceLayoutPlanDigest': digest(proposed), 'humanReviewed': False,
                  'templateExecution': {'policy': 'official-artwork-v1', 'mode': 'source-pixel-layout',
                                        'templateId': template['id'], 'imageSha256': template['sha256'],
                                        'promptSha256': template['promptSha256'], 'artworkReferenceSubmitted': True,
                                        'completeOriginalPromptSubmitted': True}}
        old['candidateRole'] = 'superseded_redrawn_detail_after_user_requested_rework'
        task.setdefault('attempts', []).append(old);task['results'][slot] = result
        task['plan']['shots'][slot] = copy.deepcopy(card);engine.save(task)
        engine.review(task, result, source_url);engine.save(task)
    if any(task['results'][slot] != scope['originalResults'][slot] for slot in (0, 3, 4, 5, 6)):
        raise ValueError('本轮不得修改细节以外的原图片')
    scope['completed'] = time.time()
    task.update(status='completed' if all(map(passed, task['results']))
                and task.get('lifestyleSetReview', {}).get('blocking') is False else 'needs_revision', completed=time.time())
    engine.save(task)


def verify_result(row, engine):
    task = engine.get(row['originTaskId']);scope = task.get('sourceDetailLayoutRework') or {}
    if row.get('sourceLayoutRound')==2:
        return verify_correction_result(row,task,scope,engine)
    slot = row.get('originResultIndex');record = scope.get('layouts', {}).get(str(slot), {})
    if (task['status'] != 'completed' or scope.get('version') != VERSION or not scope.get('completed')
            or slot not in (1, 2) or task['results'][slot] != row or not passed(row)
            or row.get('source') != record.get('source') or row.get('sourceSha256') != record.get('sourceSha256')
            or row.get('rawModelOutput') != row.get('source')
            or row.get('shot',{}).get('sourceLayers') != record.get('sourceLayers')
            or record.get('proposal',{}).get('sourceLayers') != record.get('sourceLayers')
            or row.get('shot',{}).get('officialTemplate',{}).get('id') != record.get('templateId')
            or row.get('shot',{}).get('officialTemplate',{}).get('sha256') != record.get('templateSha256')
            or row.get('shot',{}).get('officialTemplate',{}).get('prompt') != record.get('completeOriginalPrompt')
            or digest(record.get('proposal')) != row.get('sourceLayoutPlanDigest')):
        raise ValueError('原片细节排版的来源、实际过检结果或规划已改变')
    source, sha = engine.asset(row['source']);actual, _ = engine.asset(row['image'])
    if sha != row['sourceSha256'] or compose(source, record['sourceLayers']).tobytes() != actual.convert('RGB').tobytes():
        raise ValueError('细节成图不等于冻结真实原片的确定排版')
    return {'sourceTaskId': task['id'], 'sourceSha256': sha, 'pixelsReconstructed': True, 'garmentPixelsGenerated': False}


def correct(data,product,engine):
    if (set(data)!={'productId','correctSourceDetailLayouts','userInstruction'} or data['productId']!=product['id']
            or not isinstance(data['userInstruction'],str)or not 8<=len(data['userInstruction'])<=2000):
        raise ValueError('须绑定原片排版的实际失败及本次返工指令')
    with engine.LOCK:
        task=engine.get(data['correctSourceDetailLayouts']);scope=task.get('sourceDetailLayoutRework')or{}
        if task['productId']!=product['id']:raise ValueError('原片排版不属于当前商品')
        if scope.get('correction'):return task
        if (task['id']in engine.ACTIVE or task['status']!='needs_revision'or task.get('pending')
                or not scope.get('completed')or len(task['results'])!=7
                or any(row.get('productionMethod')!=VERSION or passed(row)for row in task['results'][1:3])):
            raise ValueError('只纠正已返回的两张真实原片排版失败，不重复未知任务')
        engine.require_codex();engine.assert_assets(task)
        scope['correction']={'phase':'queued','originalResults':copy.deepcopy(task['results']),
            'priorResultsDigest':digest(task['results']),'priorPlanDigest':digest(task['plan']),
            'layouts':{},'userInstruction':data['userInstruction'],'maximumCorrections':1,
            'newImageGenerationCalls':0,'qualityThresholdsChanged':False}
        task['status']='queued';engine.save(task);engine.launch(task['id'])
    return engine.get(task['id'])


def execute_correction(task,engine):
    scope=task['sourceDetailLayoutRework']['correction']
    if scope['phase']=='coordinate_recovery_queued':
        engine=__import__('source_detail_coordinate_recovery').Planner(engine,scope)
    elif scope['phase']!='queued':
        raise ValueError('真实原片排版的一次纠正已开始，只能对账')
    if digest(task['results'])!=scope['priorResultsDigest']or digest(task['plan'])!=scope['priorPlanDigest']:
        raise ValueError('真实原片排版的一次纠正已开始或原资料改变，只能对账')
    scope['phase']='started';engine.save(task)
    refs=task['request']['references'];sources={i:engine.asset(refs[i])[0]for i in(0,2)}
    source_records={str(i):{'url':refs[i],'sha256':engine.asset(refs[i])[1]}for i in(0,2)}
    for slot in(1,2):
        old=copy.deepcopy(task['results'][slot]);card=copy.deepcopy(old['shot']);template=card['officialTemplate']
        scope['layouts'][str(slot)]={'intentAt':time.time(),'sources':copy.deepcopy(source_records),
            'templateId':template['id'],'templateSha256':template['sha256'],'completeOriginalPrompt':template['prompt']}
        engine.save(task)
        proposal=engine.json_model(
            'Correct ONE source-photo detail layout. Return JSON {sourceLayers:[{kind:"detail",sourceIndex:0|2,'
            'box:[x,y,w,h],crop:[x,y,w,h],shape:"rectangle"|"ellipse"}],texts:[{text:str,style:"heading"|"caption",'
            'box:[x,y,w,h]}],reason:str}. Reference1/global sourceIndex0 is the actual full front: use its REAL lower '
            'stitched hem for a hem inset, cropping out face, arms, jewellery and trousers. Reference2/global '
            'sourceIndex2 is the actual flat neckline/rib close-up: use it for the dominant view and neckline/armhole '
            'details. Reference3 is the original template artwork, not merchandise. No generated product pixels. '
            'Use 1–4 source photo layers and a full-canvas photographic base so coverage is complete. ALL crops '
            'must be physically visible in their selected source; never call rib texture a hem. Include the '
            'template headline and up to three compact factual captions (four text objects total) with readable space. Suggested exact labels: '
            'RIB KNIT DETAILS, FINE VERTICAL RIBS, ROUND NECKLINE, ARMHOLE EDGE, STITCHED HEM. Do not add performance '
            'claims, percentages or size guesses. Headings use 72px bold, captions42px at1600px; allocate enough '
            'box height for wrapped words. Text overlays source photographs, no giant empty text slab. Preserve '
            'the assigned original hierarchy. C2 has a dominant detail photo and right aligned three-circle '
            'column; C9 has a large central photo, asymmetric hotspots and compact callout type. Keep the '
            'actual hem inset distinct and clearly visible. Exclude supplier captions, faces and accessories.',
            {'slot':slot,'sourceDimensions':{str(i):[im.width,im.height]for i,im in sources.items()},
             'sourceOnlyDetails':task['sourceDetailContract'],'originalTemplatePrompt':template['prompt'],
             'actualPriorFailures':old['review']['issues']},[refs[0],refs[2],template['url']],
            'source_detail_layout_one_correction_'+str(slot))
        scope['layouts'][str(slot)]['proposal']=copy.deepcopy(proposal);engine.save(task)
        output=compose(sources,proposal.get('sourceLayers'),proposal.get('texts'))
        texts=proposal.get('texts')
        if not isinstance(texts,list)or not any(item.get('style')=='heading'for item in texts):
            raise ValueError('原模板标题未保留，不交付')
        record=scope['layouts'][str(slot)];record.update(proposal=copy.deepcopy(proposal))
        saved=engine.cache(output);card.update(sourceLayers=copy.deepcopy(proposal['sourceLayers']),
            copy=[item['text']for item in texts],scene='Actual flat detail photo with the source-backed real lower hem; original-template factual headline and captions.')
        row={'index':slot,'image':saved['url'],'raw':saved['url'],'rawModelOutput':refs[2],
             'source':refs[2],'sourceSha256':source_records['2']['sha256'],'sha256':saved['sha256'],
             'aspectValid':True,'shot':card,'productionMethod':VERSION,'originTaskId':task['id'],'originResultIndex':slot,
             'sourceLayoutReview':True,'sourceLayoutRound':2,'sourceLayoutPlanDigest':digest(proposal),
             'sourceLayoutSources':copy.deepcopy(source_records),'secondarySourceUrls':[refs[0]],
             'humanReviewed':False,'templateExecution':copy.deepcopy(old['templateExecution'])}
        old['candidateRole']='superseded_source_photo_layout_first_attempt';task.setdefault('attempts',[]).append(old)
        task['results'][slot]=row;task['plan']['shots'][slot]=copy.deepcopy(card);engine.save(task)
        engine.review(task,row,refs[2]);engine.save(task)
    if any(task['results'][i]!=scope['originalResults'][i]for i in(0,3,4,5,6)):
        raise ValueError('原片排版纠正不得改动其他图位')
    scope.update(phase='completed',completed=time.time())
    task.update(status='completed'if all(map(passed,task['results']))and task.get('lifestyleSetReview',{}).get('blocking')is False else'needs_revision',completed=time.time())
    engine.save(task)


def verify_correction_result(row,task,root,engine):
    scope=root.get('correction')or{};slot=row.get('originResultIndex');record=scope.get('layouts',{}).get(str(slot),{})
    proposal=record.get('proposal')or{};sources={}
    if (task['status']!='completed'or scope.get('phase')!='completed'or slot not in(1,2)
            or task['results'][slot]!=row or not passed(row)or digest(proposal)!=row.get('sourceLayoutPlanDigest')
            or row.get('sourceLayoutSources')!=record.get('sources')
            or row.get('source')!=record.get('sources',{}).get('2',{}).get('url')
            or row.get('sourceSha256')!=record.get('sources',{}).get('2',{}).get('sha256')
            or row.get('rawModelOutput')!=row.get('source')
            or row.get('secondarySourceUrls')!=[record.get('sources',{}).get('0',{}).get('url')]
            or row.get('shot',{}).get('copy')!=[item['text']for item in proposal.get('texts',[])]
            or row['shot']['officialTemplate']['id']!=record.get('templateId')
            or row['shot']['officialTemplate']['sha256']!=record.get('templateSha256')
            or row['shot']['officialTemplate']['prompt']!=record.get('completeOriginalPrompt')):
        raise ValueError('真实原片纠正的来源、规划或实际过检结果已改变')
    for index,source in record['sources'].items():
        image,sha=engine.asset(source['url'])
        if sha!=source['sha256']:raise ValueError('原片图层源文件SHA变化')
        sources[int(index)]=image
    expected=compose(sources,proposal['sourceLayers'],proposal['texts']);actual,_=engine.asset(row['image'])
    if expected.tobytes()!=actual.convert('RGB').tobytes():raise ValueError('细节成图不等于已冻结的原片及文字排版')
    return {'sourceTaskId':task['id'],'sourceSha256':[r['sha256']for r in record['sources'].values()],
            'pixelsReconstructed':True,'garmentPixelsGenerated':False}
