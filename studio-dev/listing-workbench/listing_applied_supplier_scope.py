"""Source-scope amendment of a completed original Listing, without regeneration."""
import copy,hashlib,json,re,uuid
from pathlib import Path
import listing_supplier_scope_continuation as scope

def start(owner,data,jobs):
    if(set(data)!={'id','requestId','sourceFactsReconciliation','currentInputDigest','appliedSourceReceiptId'}
       or data['sourceFactsReconciliation']is not True or not re.fullmatch('[A-Za-z0-9_-]{16,100}',str(data['requestId']))
       or not re.fullmatch('[a-f0-9]{32}',str(data['appliedSourceReceiptId']))):raise ValueError('须绑定已完成原Listing及实际新供货资料')
    jobs.account(owner)
    with jobs.LOCK,jobs.database()as conn:
        conn.execute('BEGIN IMMEDIATE');job=jobs.owned(conn,owner,data['id'])
        if job.get(scope.FIELD):return jobs.public(job,include_result=True,reused=True)
        if(job['id']in jobs.ACTIVE or job['status']!='applied'or not job.get('appliedCopy')
           or job.get('responseReceipt')!=data['appliedSourceReceiptId']):raise ValueError('原Listing不是已完成原稿或回执变化')
        policy=scope.authorize(job['productId']);revision,state=jobs.workspace(conn);product=jobs.product_for(state,job['productId']);snapshot=jobs.input_snapshot(state,product,job['market'])
        if jobs.digest(snapshot)!=data['currentInputDigest']:raise ValueError('当前供货事实或原文案发生变化')
        if snapshot['copy']!=job['appliedCopy']:raise ValueError('当前文案已人工改动，不能冒充原已应用稿')
        proof=scope.source_scope(job,product,applied=True)
        # A source-scope amendment must have a real change; unchanged successful work is reused.
        old=job['inputSnapshot']['product']
        if all(old.get(k)==product.get(k)for k in ('colorNames','sizeNames','supplierSizeEvidence')):raise ValueError('原成功稿没有新的规格事实，不重复付费')
        receipt_path=jobs.DB.parent/'listing-responses'/(data['appliedSourceReceiptId']+'.json');raw=receipt_path.read_bytes();record=json.loads(raw)
        if(record.get('market')!=job['market']or record.get('listingTask',{}).get('jobId')!=job['id']
           or record['listingTask'].get('owner')!=owner or record['listingTask'].get('productId')!=job['productId']
           or record['listingTask'].get('inputDigest')!=job['inputDigest']):raise ValueError('原成功回执账号/商品/资料摘要不符')
        previous=copy.deepcopy(job);identity=jobs.provider.exhausted_model_identity(jobs.provider.text_settings())
        job[scope.FIELD]={'id':uuid.uuid4().hex,'requestId':data['requestId'],'phase':'queued','authorizedAt':jobs.stamp(),
            'originalSnapshot':previous,'originalSnapshotDigest':jobs.digest(previous),'authorizedInputDigest':jobs.digest(snapshot),
            'currentInputSnapshot':snapshot,'sourceProof':proof,'qualityPolicy':policy,'modelIdentity':identity,
            'originalCandidate':copy.deepcopy(job['appliedCopy']),'originalCandidateDigest':jobs.digest(job['appliedCopy']),
            'initialRaw':record['response'],'initialReceiptId':data['appliedSourceReceiptId'],
            'originalAppliedReceiptSHA256':hashlib.sha256(raw).hexdigest(),'historicalReceiptsRetained':1,
            'historicalReceiptCountScope':'one bound initial response; original job usage/review counts retained in immutable snapshot',
            'newInitialCalls':0,'newPolishCalls':0,'intents':[],'stageResponses':[],'newRevisionCalls':0}
        job.update(status='queued',runOwner=jobs.RUNTIME,stage='已完成原稿按真实完整供货范围修订',message='保留原稿/研究/全部旧次数；仅修订新规格事实')
        jobs.write_outcome(conn,state,revision,job);jobs.save(conn,job);jobs.ACTIVE.add(job['id'])
    try:jobs.THREAD_FACTORY(target=scope.execute,args=(owner,job['id'],jobs),daemon=True,name='listing-applied-scope-'+job['id'][:8]).start()
    except Exception:jobs.ACTIVE.discard(job['id']);raise
    return jobs.public(job,reused=False)
