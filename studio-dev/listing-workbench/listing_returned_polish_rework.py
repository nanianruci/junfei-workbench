"""One targeted repair of returned polish; original draft/polish are never replayed."""
import copy
import hashlib
import json
import re
import uuid
from datetime import datetime
import app_paths

import listing_jobs as jobs
import provider

ERROR = '润色结果包含内部核实说明'
FORMAT_ERROR='产品描述未按“产品小标题、逐行属性、包装行、Notes”格式返回，未覆盖已有文案'


def normalize_returned_attribute_paragraph(candidate, package_contents, market):
    value=copy.deepcopy(candidate);description=value['description']
    try:provider.format_listing_description(description,package_contents,market)
    except ValueError as error:
        if str(error)!=FORMAT_ERROR:raise
    else:raise ValueError('原返回描述没有此格式失败')
    body=description.split('\nNotes:',1)[0];lines=body.splitlines()
    indices=[i for i,line in enumerate(lines) if i and line.strip() and ':' not in line and not line.startswith('Product:')]
    if len(indices)!=1 or len(lines[indices[0]])>500 or not lines[indices[0]].strip():
        raise ValueError('仅可给唯一未标记的原属性段添加Style字段名')
    lines[indices[0]]='Style: '+lines[indices[0]]
    formatted=provider.format_listing_description('\n'.join(lines)+'\nNotes:'+description.split('\nNotes:',1)[1],package_contents,market)
    # Only the field label/whitespace and the existing canonical Notes change.
    # The existing formatter also moves a long measurement-label qualifier
    # after its colon; words, punctuation other than colons and numbers stay.
    original_tokens=re.findall(r'[^:\s]+',description);new_tokens=re.findall(r'[^:\s]+',formatted.replace('Style: ','',1))
    if original_tokens!=new_tokens:raise ValueError('属性格式修复改变了原字段内容')
    value['description']=formatted
    return value


def queue_returned_format(conn,job,data):
    scope=job['returnedPolishRework']
    if scope.get('descriptionFormatRecovery'):
        if job.get('error','').startswith('后台词去重后为 '):
            return __import__('listing_returned_backend_finalization').finish(conn,job)
        return jobs.public(job,include_result=True,reused=True)
    if (job['status']!='needs_review' or scope.get('phase')!='needs_review' or scope.get('error')!=FORMAT_ERROR
            or len(scope.get('stageResponses',[]))!=1 or job.get('result') or jobs.result_path(job).exists()):
        return jobs.public(job,include_result=True,reused=True)
    step=scope['stageResponses'][0];raw=(jobs.DB.parent/'listing-responses'/(step['receiptId']+'.json')).read_bytes()
    record=json.loads(raw);expected={'jobId':job['id'],'owner':job['owner'],'productId':job['productId'],
        'inputDigest':job['inputDigest'],'returnedPolishReworkId':scope['id']}
    if (record.get('listingTask')!=expected or record.get('purpose')!='listing_returned_polish_targeted_rework'
            or record['response']['choices'][0].get('finish_reason')!='stop'
            or provider.response_json(record['response'])!=scope.get('returnedRepair')):
        raise ValueError('原局部返工完整回执不一致，不重复模型调用')
    all_records=[]
    for path in (jobs.DB.parent/'listing-responses').glob('*.json'):
        if json.loads(path.read_text('utf8')).get('listingTask',{}).get('jobId')==job['id']:all_records.append(path.stem)
    if set(all_records)!={r['id'] for r in scope['originalReceipts']}|{step['receiptId']}:
        raise ValueError('原任务已有后续或未知审校，不能重放')
    revision,state=jobs.workspace(conn);proof=metadata_proof(job,state) if scope.get('metadataReconciliation') else None
    if proof is None and jobs.digest(jobs.input_snapshot(state,jobs.product_for(state,job['productId']),job['market']))!=job['inputDigest']:
        raise ValueError('原商品或文案变化')
    candidate=normalize_returned_attribute_paragraph(scope['candidatePolish'],job['inputSnapshot']['product'].get('packageContents'),job['market'])
    scope['descriptionFormatRecovery']={'id':uuid.uuid4().hex,'phase':'queued','originalError':scope['error'],
        'returnedReceiptId':step['receiptId'],'returnedReceiptSha256':hashlib.sha256(raw).hexdigest(),
        'candidate':candidate,'newInitialCalls':0,'newPolishCalls':0,'newTargetedRepairCalls':0}
    job.update(status='queued',runOwner=jobs.RUNTIME,stage='原返回描述仅添加属性名并接续完整审校')
    jobs.write_outcome(conn,state,revision,job);jobs.save(conn,job);jobs.ACTIVE.add(job['id'])
    jobs.THREAD_FACTORY(target=execute_returned_format,args=(job['owner'],job['id']),daemon=True).start()
    return jobs.public(job,reused=True)


def execute_returned_format(owner,jid):
    try:
        with jobs.LOCK,jobs.database() as conn:
            job=jobs.owned(conn,owner,jid);scope=job['returnedPolishRework'];fmt=scope['descriptionFormatRecovery']
            if fmt['phase']!='queued' or job['status']!='queued' or job.get('runOwner')!=jobs.RUNTIME:return
            fmt['phase']='reviewing';job['status']='running';jobs.save(conn,job)
        def saved(receipt_id,record):
            with jobs.LOCK,jobs.database() as conn:
                current=jobs.owned(conn,owner,jid);current['returnedPolishRework']['stageResponses'].append(
                    {'receiptId':receipt_id,'purpose':record.get('purpose'),'createdAt':record['createdAt']});jobs.save(conn,current)
        identity={'jobId':jid,'owner':owner,'productId':job['productId'],'inputDigest':job['inputDigest'],
                  'returnedPolishReworkId':scope['id'],'descriptionFormatRecoveryId':fmt['id']}
        derived=copy.deepcopy(scope['polishRaw']);derived['choices'][0]['message']['content']=json.dumps(fmt['candidate'],ensure_ascii=False)
        with provider.listing_response_scope(identity,saved):
            result=provider.resume_listing_format(copy.deepcopy(job['inputSnapshot']['product']),job['market'],
                initial_raw=scope['initialRaw'],polished_raw=derived,receipt_id=scope['originalReceipts'][0]['id'])
        result['copy']['generationEngine']['descriptionFormatRecovery']={k:v for k,v in fmt.items() if k!='candidate'}
        jobs.save_result_receipt(job,result)
        with jobs.LOCK,jobs.database() as conn:
            conn.execute('BEGIN IMMEDIATE');current=jobs.owned(conn,owner,jid)
            current['returnedPolishRework']['descriptionFormatRecovery']['phase']='completed'
            current['returnedPolishRework']['phase']='completed';current.update(status='ready',result=result,responseReceipt=result.get('responseReceipt'))
            jobs.safe_apply_result(conn,current)
    except Exception as error:
        with jobs.LOCK,jobs.database() as conn:
            current=jobs.owned(conn,owner,jid);current['returnedPolishRework']['descriptionFormatRecovery'].update(phase='needs_review',error=str(error)[:2000])
            current.update(status='needs_review',error=str(error)[:2000],stage='原描述格式接续待核对');jobs.save(conn,current)
    finally:jobs.ACTIVE.discard(jid)


def metadata_proof(job, state):
    """Accept only unchanged model facts plus verified source-photo metadata edits."""
    original=job['inputSnapshot']
    current=jobs.input_snapshot(state,jobs.product_for(state,job['productId']),job['market'])
    def canonical(value):
        if isinstance(value,dict):return {k:canonical(v) for k,v in value.items()}
        if isinstance(value,list):return [canonical(v) for v in value]
        if isinstance(value,str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)',value):
            return ('iso-instant',datetime.fromisoformat(value.replace('Z','+00:00')).timestamp())
        return value
    before,after=original['product'],current['product']
    allowed={'assets','supplierColorReferences','assetColorBindings','sourceAssetCorrectionHistory'}
    stable=lambda p:canonical({k:v for k,v in p.items() if k not in allowed})
    if (stable(before)!=stable(after) or original['copy']!=current['copy'] or original['review']!=current['review']
            or provider.listing_fact_context(before,job['market'])!=provider.listing_fact_context(after,job['market'])):
        raise ValueError('除等价时间格式和原图元数据外，原商品、模型事实、文案或锁已变化')
    old={a['url']:a for a in before.get('assets',[])};new={a['url']:a for a in after.get('assets',[])}
    removed=set(old)-set(new);added=set(new)-set(old)
    history=after.get('sourceAssetCorrectionHistory',[])
    if not removed or any(not any(canonical(h.get('asset'))==canonical(old[url]) and h.get('reason') for h in history) for url in removed):
        raise ValueError('移除原图须保留具体原行和纠正原因')
    if any(canonical(old[url])!=canonical(new[url]) for url in set(old)&set(new)):
        raise ValueError('不能改写已提交原图元数据')
    if canonical(after.get('supplierColorReferences'))!=canonical([a for a in before.get('supplierColorReferences',[]) if a.get('url') not in removed]):
        raise ValueError('颜色参考仅可移除有历史的非商品原图')
    if after.get('assetColorBindings')!={k:v for k,v in before.get('assetColorBindings',{}).items() if k not in removed}:
        raise ValueError('真实颜色绑定另有变化')
    for url in added:
        row=new[url]
        if (row.get('referenceType')!='supplier_product_detail' or row.get('sourceSupplierUrl')!=after['sourceUrl']
                or not re.fullmatch(r'/uploads/[a-zA-Z0-9_-]+\.(?:png|jpg|jpeg|webp)',url)
                or row.get('garmentColourNotUsed') is not True
                or hashlib.sha256((app_paths.DATA/url.lstrip('/')).read_bytes()).hexdigest()!=row.get('sha256')):
            raise ValueError('新增细节参考须为同货源真实文件，不能授权新颜色或改商品事实')
    return {'originalInputDigest':job['inputDigest'],'authorizedInputDigest':jobs.digest(current),
            'modelFactContextSha256':jobs.digest(provider.listing_fact_context(after,job['market'])),
            'removedSourceUrls':sorted(removed),'addedDetailUrls':sorted(added),'newModelCalls':0}


def returned(job):
    records = []
    for path in (jobs.DB.parent / 'listing-responses').glob('*.json'):
        raw = path.read_bytes();record = json.loads(raw)
        if record.get('listingTask', {}).get('jobId') == job['id']:
            record['_receiptFileId'] = path.stem
            records.append((record, hashlib.sha256(raw).hexdigest()))
    records.sort(key=lambda pair: pair[0]['createdAt'])
    identity = {'jobId': job['id'], 'owner': job['owner'], 'productId': job['productId'], 'inputDigest': job['inputDigest']}
    if (len(records) != 2 or [record.get('purpose') for record, _ in records] != [None, 'listing_unslop']
            or any(record.get('listingTask') != identity or record.get('market') != job['market']
                   or record['response']['choices'][0].get('finish_reason') != 'stop' for record, _ in records)):
        raise ValueError('只接续两份完整原初稿/润色，已有后续回执或未知不得重放')
    settings=provider.text_settings()
    if any(record.get('provider')!=provider.text_provider_name(settings)
           or record['response'].get('model')!=settings['model']for record,_ in records):
        raise ValueError('原初稿/润色与当前模型身份不一致')
    return records


def normalized_polish(edited):
    value = copy.deepcopy(edited)
    description = value.get('description', '')
    if description.count('Supplier size labels:') == 1:
        value['description'] = description.replace('Supplier size labels:', 'Size labels:')
    elif len(re.findall(r'^Sizes?:[^\r\n]+ \(supplier labels\)$',description,re.M)) == 1:
        value['description'] = re.sub(r'^(Sizes?:[^\r\n]+) \(supplier labels\)$',r'\1',description,flags=re.M)
    else:
        raise ValueError('仅移除唯一尺码标签的来源词，不改数值或其他断言')
    translated = value.get('translations', {}).get('description', '')
    if '供应商尺码标签：' in translated:
        value['translations']['description'] = translated.replace('供应商尺码标签：', '尺码标签：')
    elif '（供应商标识）' in translated:
        value['translations']['description'] = translated.replace('（供应商标识）','')
    # Run the existing prohibition unchanged; any remaining internal text blocks.
    provider.merge_polished_listing({}, value)
    return value


def start(owner, data):
    jobs.account(owner)
    if (set(data) != {'id', 'requestId', 'returnedPolishRework', 'userInstruction'}
            or data.get('returnedPolishRework') is not True
            or not re.fullmatch('[A-Za-z0-9_-]{8,100}', str(data.get('requestId', '')))
            or not isinstance(data.get('userInstruction'), str) or not 8 <= len(data['userInstruction']) <= 2000):
        raise ValueError('须明确绑定原润色失败任务与本次返工指令')
    with jobs.LOCK, jobs.database() as conn:
        conn.execute('BEGIN IMMEDIATE');job = jobs.owned(conn, owner, data['id'])
        if job.get('returnedPolishRework'):
            if job['returnedPolishRework']['requestId'] != data['requestId']:
                raise ValueError('该返回润色稿已有一次返工，不能换请求号重复调用')
            return queue_returned_format(conn,job,data)
        if (job['id'] in jobs.ACTIVE or job['status'] != 'needs_review' or job.get('result')
                or jobs.result_path(job).exists() or ERROR not in job.get('error', '')):
            raise ValueError('原润色须完整返回并明确失败，未知或已有成稿不能返工')
        records = returned(job)
        draft, polish = [provider.response_json(record['response']) for record, _ in records]
        try:provider.merge_polished_listing(draft, polish)
        except ValueError as error:
            if str(error) != ERROR:raise
        else:raise ValueError('原润色没有此实际失败')
        prepared = normalized_polish(polish)
        revision, state = jobs.workspace(conn)
        metadata=None
        if jobs.digest(jobs.input_snapshot(state, jobs.product_for(state, job['productId']), job['market'])) != job['inputDigest']:
            metadata=metadata_proof(job,state)
        job['returnedPolishRework'] = {'id': uuid.uuid4().hex, 'requestId': data['requestId'],
            'userInstruction': data['userInstruction'], 'phase': 'queued', 'originalError': job['error'],
            'originalReceipts': [{'id': record['_receiptFileId'], 'sha256': sha} for record, sha in records],
            'initialRaw': records[0][0]['response'], 'polishRaw': records[1][0]['response'],
            'preparedPolish': prepared, 'originalPolishDigest': jobs.digest(polish),
            'modelIdentity': provider.exhausted_model_identity(provider.text_settings()),
            'stageResponses': [], 'initialCalls': 0, 'polishCalls': 0, 'targetedRepairCalls': 1}
        if metadata:job['returnedPolishRework']['metadataReconciliation']=metadata
        job.update(status='queued', runOwner=jobs.RUNTIME, stage='原润色稿局部返工并接续完整审校')
        jobs.write_outcome(conn, state, revision, job);jobs.save(conn, job);jobs.ACTIVE.add(job['id'])
    try:jobs.THREAD_FACTORY(target=execute, args=(owner, job['id']), daemon=True).start()
    except Exception:
        jobs.ACTIVE.discard(job['id']);raise
    return jobs.public(job, reused=False)


def execute(owner, jid):
    try:
        with jobs.LOCK, jobs.database() as conn:
            job = jobs.owned(conn, owner, jid);scope = job['returnedPolishRework']
            if scope['phase'] != 'queued' or job['status'] != 'queued' or job['runOwner'] != jobs.RUNTIME:return
            if provider.exhausted_model_identity(provider.text_settings()) != scope['modelIdentity']:
                raise ValueError('原返工模型配置变化')
            scope['phase'] = 'repair_intent';job['status'] = 'running';jobs.save(conn, job)
        def saved(receipt_id, record):
            with jobs.LOCK, jobs.database() as conn:
                current = jobs.owned(conn, owner, jid)
                current['returnedPolishRework']['stageResponses'].append({'receiptId': receipt_id,
                    'purpose': record.get('purpose'), 'createdAt': record['createdAt']})
                jobs.save(conn, current)
        identity = {'jobId': jid, 'owner': owner, 'productId': job['productId'],
                    'inputDigest': job['inputDigest'], 'returnedPolishReworkId': scope['id']}
        with provider.listing_response_scope(identity, saved):
            context = provider.listing_fact_context(job['inputSnapshot']['product'], job['market'])
            revised = __import__('visual_studio').model_json(
                'Repair the title, five bullets and description from this returned listing. Return JSON '
                '{title:str,bullets:str,description:str,translations:{title:str,bullets:str,description:str}}. Title 60–75 characters inclusive; '
                'five newline-separated bullets, each 250–500 characters including short [Heading]. '
                'This is ONE parent product: keep title colour-agnostic. Use only '
                'confirmed facts, no performance or invented fabric claims. No supplier/evidence/verification '
                'language in buyer copy. Keep five distinct, useful buyer decisions derived from the actual '
                'confirmed facts: material appearance, cut and visible construction, supported fit and '
                'actual size measurements, genuine available colour choices, and concrete optional coordination. '
                'Use the actual colour and size counts in the facts, never another product\'s counts or design. '
                'Do not repeat measurements, texture or benefits across bullets. Do not use '
                'package figures or obvious garment consequences to fill length. No US size conversion. '
                'Description under1800 characters: a short product name, one explicit Material: line with '
                'the exact confirmed material, factual cut/lining/closure/pockets/fit, ALL real colours '
                'and size labels, the confirmed garment measurements and manual variation, original Product: '
                'line without inventing quantity, then the original two Notes lines unchanged. Omit package '
                'dimensions and weights: those are shipping facts and may vary by size. No supplier labels, '
                'internal verification, negative comparisons or unsupported properties. '
                'Every sentence must add a distinct fact or useful decision; delete redundant paraphrases. '
                'Chinese translations must faithfully match the final English. Preserve all protected keywords.',
                {'market': job['market'], 'confirmed_product_facts': context['facts'],
                 'returnedTitle': scope['preparedPolish']['title'], 'returnedBullets': scope['preparedPolish']['bullets'],
                 'returnedDescription': scope['preparedPolish']['description'],
                 'userInstruction': scope['userInstruction']}, [], purpose='listing_returned_polish_targeted_rework')
            if (set(revised) != {'title', 'bullets', 'description', 'translations'} or not isinstance(revised['translations'], dict)
                    or set(revised['translations']) != {'title', 'bullets','description'}):
                raise ValueError('原润色返工须返回标题、完整五点、描述及其翻译')
            prepared = copy.deepcopy(scope['preparedPolish'])
            prepared.update(title=revised['title'], bullets=revised['bullets'],description=revised['description'])
            prepared.setdefault('translations', {}).update(revised['translations'])
            provider.merge_polished_listing({}, prepared)
            with jobs.LOCK, jobs.database() as conn:
                current = jobs.owned(conn, owner, jid);current['returnedPolishRework'].update(
                    phase='reviewing', returnedRepair=copy.deepcopy(revised), candidatePolish=copy.deepcopy(prepared))
                jobs.save(conn, current)
            derived = copy.deepcopy(scope['polishRaw'])
            derived['choices'][0]['message']['content'] = json.dumps(prepared, ensure_ascii=False)
            result = provider.resume_listing_format(copy.deepcopy(job['inputSnapshot']['product']), job['market'],
                initial_raw=scope['initialRaw'], polished_raw=derived, receipt_id=scope['originalReceipts'][0]['id'])
        result['copy']['generationEngine']['returnedPolishRework'] = {'id': scope['id'],
            'originalReceipts': scope['originalReceipts'], 'initialCalls': 0, 'polishCalls': 0,
            'localNormalization': 'Remove unique size-label source annotation; numbers unchanged',
            'targetedFields': ['title', 'bullets','description'], 'normalFullReviewRequired': True}
        jobs.save_result_receipt(job, result)
        with jobs.LOCK, jobs.database() as conn:
            conn.execute('BEGIN IMMEDIATE');current = jobs.owned(conn, owner, jid)
            current['returnedPolishRework']['phase'] = 'completed'
            current.update(status='ready', result=result, responseReceipt=result.get('responseReceipt'))
            jobs.safe_apply_result(conn, current)
    except Exception as error:
        with jobs.LOCK, jobs.database() as conn:
            current = jobs.owned(conn, owner, jid)
            if current['status'] != 'applied':
                current['returnedPolishRework'].update(phase='needs_review', error=str(error)[:2000])
                current.update(status='needs_review', error=str(error)[:2000], stage='原润色返工待核对')
                revision, state = jobs.workspace(conn);jobs.write_outcome(conn, state, revision, current);jobs.save(conn, current)
    finally:jobs.ACTIVE.discard(jid)
