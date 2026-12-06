"""Revise a returned original Listing after verified supplier scope completion.

The original task/snapshot and every old failure remain immutable. This is one
new source-bound revision, followed by the normal current review, not a replay
of initial generation or polishing. Unknown calls cannot be resubmitted here.
"""
import copy,hashlib,json,re,uuid
import app_paths,production_quality_policy as quality,supplier_variants

FIELD='supplierScopeContinuation'


def authorize(product_id):
    c=json.loads((app_paths.DATA/'continuous-production-controller.json').read_text('utf-8-sig'))
    if (not quality.active()or not c.get('enabled')or c.get('accountId')!=1
        or c.get('activeProductId')!=product_id or c.get('schedulerEnabled')is not False
        or c.get('storeOperationHold',{}).get('enabled')):raise ValueError('当前原档案串行授权或商用标准不可用')
    manifest=__import__('pathlib').Path(c['batchCheckpoint']).parent/'backlog-with-original-jobs.json'
    if product_id not in {r['id']for r in json.loads(manifest.read_text('utf8'))}:raise ValueError('不是本批原交接档案')
    return quality.current()


def source_scope(job,product,*,applied=False):
    old=job['inputSnapshot']['product'];supplier=product.get('sourceImport',{}).get('supplier')or{}
    coverage=product.get('supplierVariantCoverage')or{};chart=product.get('supplierSizeEvidence')or{}
    if (product.get('id')!=job['productId']or product.get('sku')!=old.get('sku')
        or product.get('sourceUrl')!=old.get('sourceUrl')or supplier.get('url')!=old.get('sourceUrl')
        or product.get('material')!=old.get('material')or product.get('packageContents')!=old.get('packageContents')
        or not product.get('sourceFactRefreshHistory')or not coverage.get('supplierObservedVariants')
        or not re.fullmatch('[a-f0-9]{64}',str(chart.get('sha256','')))
        or not chart.get('currentSourceRecheck')or not supplier_variants.production_readiness(product)['ready']):
        raise ValueError('原父SKU、同货源、材质包装或完整规格/实测图证据不符，不启动新模型')
    original_refs={r.get('sha256')for r in old.get('supplierColorReferences',[])if r.get('sha256')}
    current_refs={r.get('sha256')for r in product.get('supplierColorReferences',[])if r.get('sha256')}
    if applied and not original_refs:
        original_refs={r.get('sha256')for r in old.get('assets',[])if r.get('sha256')and r.get('sourceSupplierUrl')==old['sourceUrl']}
        current_refs|={r.get('sha256')for r in product.get('assets',[])if r.get('sha256')and r.get('sourceSupplierUrl')==product['sourceUrl']}
    if not original_refs or not original_refs.issubset(current_refs):raise ValueError('原真值颜色照片未保留')
    # Bind the actual current observation file, not a client assertion that a
    # larger list of sizes/colours is now usable.
    raw=__import__('pathlib').Path(coverage['evidence']).read_bytes();observation=json.loads(raw)
    if observation.get('productId')!=product['id']or observation.get('sourceUrl')!=product['sourceUrl']:
        raise ValueError('当前逐色货源观察不是本品')
    actual={(r['supplierColor'],r['supplierSize']):r for o in observation['observations']for r in o['rows']}
    if set(actual)!={(r['supplierColor'],r['supplierSize'])for r in coverage['supplierObservedVariants']}:
        raise ValueError('当前观察的实际规格没有全部记入供货范围，不静默丢弃组合')
    for row in coverage['supplierObservedVariants']:
        found=actual.get((row['supplierColor'],row['supplierSize']))
        if not found or found['stock']!=row['stock']or str(found['unitPriceCny'])!=str(row['unitPriceCny']):raise ValueError('当前供货行与真实逐色观察不符')
    from pathlib import Path
    chart_proof_path=Path(chart['currentSourceRecheck']['downloadProof']);chart_proof=json.loads(chart_proof_path.read_text('utf8'))
    chart_raw=(chart_proof_path.parent/'current-source-size-chart.jpg').read_bytes()
    chart_dom=json.loads(Path(chart_proof['DOMObservation']).read_text('utf8'))
    if (chart_proof.get('sha256')!=chart['sha256']or hashlib.sha256(chart_raw).hexdigest()!=chart['sha256']
        or chart_proof['sourcePage'].split('?',1)[0]!=product['sourceUrl']
        or not any(i.get('url')==chart_proof['observedURL']for i in chart_dom['images'])):
        raise ValueError('实际尺码图原始字节、原页面观察和摘要不符')
    return {'sourceURL':product['sourceUrl'],'originalProductDigest':hashlib.sha256(json.dumps(old,sort_keys=True).encode()).hexdigest(),
        'actualObservationFile':coverage['evidence'],'actualObservationSHA256':hashlib.sha256(raw).hexdigest(),
        'sizeChartSHA256':chart['sha256'],'originalPhotoSHAsPreserved':True,'supplierScopeReady':True}


def start(owner,data,jobs):
    if isinstance(data,dict)and 'appliedSourceReceiptId'in data:
        return __import__('listing_applied_supplier_scope').start(owner,data,jobs)
    if (set(data)!={'id','requestId','sourceFactsReconciliation','currentInputDigest','exhaustedContinuationId'}
        or data['sourceFactsReconciliation']is not True or not re.fullmatch('[A-Za-z0-9_-]{16,100}',str(data['requestId']))):
        raise ValueError('须绑定原Listing、原完整回执范围和本次真实供货资料摘要')
    jobs.account(owner)
    with jobs.LOCK,jobs.database()as conn:
        conn.execute('BEGIN IMMEDIATE');job=jobs.owned(conn,owner,data['id'])
        if job.get(FIELD):return jobs.public(job,include_result=True,reused=True)
        if job['id']in jobs.ACTIVE or job.get('exhaustedContinuation',{}).get('id')!=data['exhaustedContinuationId']:
            raise ValueError('原任务正在运行或原修订身份变化')
        policy=authorize(job['productId']);revision,state=jobs.workspace(conn);product=jobs.product_for(state,job['productId'])
        snapshot=jobs.input_snapshot(state,product,job['market'])
        if jobs.digest(snapshot)!=data['currentInputDigest']:raise ValueError('当前产品、稿件或字段锁已变化')
        # Reconstruct under the original strict rules; old failed reviews are
        # historical facts, never relabelled as passed under today's policy.
        records,candidate,_,_=quality.strict_replay(__import__('listing_measurement_audit').returned_bundle)(job,jobs)
        proof=source_scope(job,product);identity=jobs.provider.exhausted_model_identity(jobs.provider.text_settings())
        if identity!=job['exhaustedContinuation']['modelIdentity']:raise ValueError('当前模型与原已返回稿不同')
        old=copy.deepcopy(job)
        job[FIELD]={'id':uuid.uuid4().hex,'requestId':data['requestId'],'phase':'queued','authorizedAt':jobs.stamp(),
            'originalSnapshot':old,'originalSnapshotDigest':jobs.digest(old),'authorizedInputDigest':jobs.digest(snapshot),
            'currentInputSnapshot':snapshot,'sourceProof':proof,'qualityPolicy':policy,'modelIdentity':identity,
            'originalCandidate':candidate,'originalCandidateDigest':jobs.digest(candidate),
            'initialRaw':records[0]['response'],'initialReceiptId':job['exhaustedContinuation']['receipts'][0]['id'],
            'historicalReceiptsRetained':len(records),'newInitialCalls':0,'newPolishCalls':0,
            'intents':[],'stageResponses':[],'newRevisionCalls':0}
        job.update(status='queued',runOwner=jobs.RUNTIME,stage='原稿按完整供货规格接续修订',message='复用原稿和研究；原任务与全部历史次数保留')
        jobs.write_outcome(conn,state,revision,job);jobs.save(conn,job);jobs.ACTIVE.add(job['id'])
    try:jobs.THREAD_FACTORY(target=execute,args=(owner,job['id'],jobs),daemon=True,name='listing-supplier-scope-'+job['id'][:8]).start()
    except Exception:
        jobs.ACTIVE.discard(job['id']);raise
    return jobs.public(job,reused=False)


def execute(owner,jid,jobs):
    try:
        with jobs.LOCK,jobs.database()as conn:
            job=jobs.owned(conn,owner,jid);scope=job[FIELD]
            if job['status']!='queued'or scope['phase']!='queued'or scope['intents']:return
            scope['phase']='revising';job['status']='running';jobs.save(conn,job)
        scope_id=scope['id'];provider=jobs.provider
        def check(conn):
            current=jobs.owned(conn,owner,jid);s=current[FIELD];revision,state=jobs.workspace(conn)
            if (s['id']!=scope_id or current.get('runOwner')!=jobs.RUNTIME or current['status']!='running'
                or jobs.digest(jobs.input_snapshot(state,jobs.product_for(state,current['productId']),current['market']))!=s['authorizedInputDigest']):
                raise ValueError('原供货接续身份、稿件、字段锁或商品资料发生变化')
            authorize(current['productId']);return current,s
        def checkpoint(phase,details):
            with jobs.LOCK,jobs.database()as conn:
                current,s=check(conn);s['intents'].append({'phase':phase,'details':copy.deepcopy(details),'at':jobs.stamp()});jobs.save(conn,current)
        def saved(rid,record):
            raw=(jobs.DB.parent/'listing-responses'/(rid+'.json')).read_bytes()
            with jobs.LOCK,jobs.database()as conn:
                current,s=check(conn);s['stageResponses'].append({'receiptId':rid,'sha256':hashlib.sha256(raw).hexdigest(),'purpose':record.get('purpose')});jobs.save(conn,current)
        product=scope['currentInputSnapshot']['product'];context=provider.listing_fact_context(product,job['market']);facts=context['facts']
        identity={'jobId':jid,'owner':owner,'productId':job['productId'],'inputDigest':job['inputDigest'],
            'supplierScopeContinuationId':scope_id,'authorizedInputDigest':scope['authorizedInputDigest']}
        instruction=(provider.listing_instructions()+'\n'+provider.description_locale_instruction(job['market'])+'\n'+quality.RULE+
            '\nCURRENT STAGE: SOURCE-SCOPE REVISION OF AN EXISTING RETURNED LISTING. Reuse the supplied complete original copy and research. '
            'Update only what the verified current supplier facts require, including complete actual colour/size options and exact chart numbers. '
            'Keep accurate original wording. Correct actual unsupported claims. Do not invent missing larger sizes, performance, pockets, care or accessories. '
            'Retain the description template and fixed Notes. Return title, highlights, exactly five newline-separated bullets, description, terms and faithful Chinese translations. '
            'Use plain useful copy; minor repetition and former minimum lengths are advisory. Backend terms must remain below250UTF8 bytes. Internal evidence, stock, offer codes and exclusions stay in warnings, not buyer copy.')
        with provider.listing_response_scope(identity,saved):
            edited,rid=provider._exhausted_text_json(instruction,{'market':job['market'],'original_copy':scope['originalCandidate'],
                'confirmed_product_facts':facts,'source_scope':{'actualColourNames':product.get('colorNames'),'actualSizeNames':product.get('sizeNames'),
                'exactMeasurementColumns':product['supplierSizeEvidence']['columns'],'exactMeasurementRows':product['supplierSizeEvidence']['rows']}},
                market=job['market'],purpose='listing_verified_supplier_scope_revision',operation='supplier_scope_revision',settings=provider.text_settings(),checkpoint=checkpoint)
            provider.merge_polished_listing(scope['originalCandidate'],edited)
            with jobs.LOCK,jobs.database()as conn:
                current,s=check(conn);s.update(returnedRevision=copy.deepcopy(edited),revisionReceiptId=rid,newRevisionCalls=1,phase='reviewing');jobs.save(conn,current)
            result=provider.generate_listing(product,job['market'],_returned_draft={'initialRaw':scope['initialRaw'],
                'receiptId':scope['initialReceiptId'],'edited':edited,'forbidExtraFormatCalls':True},_stage_checkpoint=checkpoint)
        with jobs.LOCK,jobs.database()as conn:
            current,s=check(conn);s.update(phase='completed',completedAt=jobs.stamp())
            result['copy']['generationEngine'][FIELD]={'id':s['id'],'sourceProof':s['sourceProof'],'originalTaskId':jid,
                'historicalReceiptsRetained':s['historicalReceiptsRetained'],'newInitialCalls':0,'newPolishCalls':0,
                'newRevisionCalls':1,'actualNewReceipts':copy.deepcopy(s['stageResponses'])}
            result['responseReceipt']=s['stageResponses'][-1]['receiptId'];jobs.save_result_receipt(current,result)
            current['result']=result;current['status']='ready';jobs.apply_result(conn,current);jobs.save(conn,current)
    except Exception as error:
        with jobs.LOCK,jobs.database()as conn:
            current=jobs.owned(conn,owner,jid);s=current[FIELD];s.update(phase='needs_reconciliation',error=str(error),failedAt=jobs.stamp())
            current.update(status='needs_review',error=str(error),stage='原供货范围接续保留回执，等待核对');jobs.save(conn,current)
    finally:jobs.ACTIVE.discard(jid)
