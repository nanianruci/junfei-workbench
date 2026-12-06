"""Explicit bounded source-analysis service recovery with cumulative history."""
import copy,hashlib,json,re,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest
VERSION='explicit-source-analysis-service-retry-v1'
RENEWAL='explicit-source-analysis-service-retry-total-three-v2'

def scope_kind(scope):
    base={'sourceTaskId','confirmed','userInstruction'}
    renewal=isinstance(scope,dict)and set(scope)==base|{'maximumTotalAnalysisAttempts'}
    if (not isinstance(scope,dict)or set(scope)not in(base,base|{'maximumTotalAnalysisAttempts'})
        or scope.get('confirmed')is not True or not isinstance(scope.get('userInstruction'),str)
        or not (1 if renewal else 10)<=len(scope['userInstruction'])<=2000
        or renewal and(type(scope['maximumTotalAnalysisAttempts'])is not int or scope['maximumTotalAnalysisAttempts']!=3)):
        raise ValueError('分析接续须明确确认一次新增机会，保留累计记录；不支持无限重试')
    return renewal

def diagnostic_for(base):
    match=re.fullmatch(r'Codex Tools HTTP 502：(.+)；错误记录 ([a-f0-9]{32})，未自动重试',base.get('error',''))
    if not match:raise ValueError('原错误不是明确记录的502；不重试未知、额度或其他故障')
    import app_paths
    diagnostic=json.loads((app_paths.DATA/'image-errors'/(match[2]+'.json')).read_text('utf-8'))
    if (diagnostic.get('id')!=match[2]or diagnostic.get('httpStatus')!=502
        or diagnostic.get('provider')!='Codex Tools'or diagnostic.get('path')!='/v1/chat/completions'
        or diagnostic.get('message')!=match[1]or diagnostic.get('retrySubmitted')is not False
        or diagnostic.get('rawResponseSaved')is not False):raise ValueError('原错误回执不符或存在可恢复原响应')
    return diagnostic

def freeze(scope,product,engine,gallery,images):
    renewal=scope_kind(scope)
    base=engine.get(scope['sourceTaskId']);req=base.get('request')or{}
    if (base.get('productId')!=product['id']or base.get('status')!='failed'
        or not renewal and req.get('sourceAnalysisServiceRetry')
        or req.get('mode')!='suite'or not (req.get('count')==1 or req.get('count')==3 and req.get('lifestyleModelPolicy')=='same-model-distinct-scenes-v1')
        or req.get('preserveSourcePixels')or req.get('sourceDetailPolicy')!='source-grounded-details-v1'
        or [s.get('kind')for s in req.get('apparelSuite',{}).get('slots',[])] not in (['white'],['ins','ins','ins'])
        or any(base.get(k)for k in('results','attempts','automaticCorrections','pending','providerJobId','plan','plannerProposal','sourceDetailContract','backgroundPlates'))):
        raise ValueError('只可接续尚无分析结果、策划或图片提交的单色主图原图分析502')
    diagnostic=diagnostic_for(base);root=base
    if renewal:
        prior=req.get('sourceAnalysisServiceRetry')or{};history=base.get('sourceAnalysisAttemptHistory')or[]
        if (prior.get('version')!=VERSION or prior.get('originalAnalysisAttempts')!=1
            or prior.get('maximumAdditionalAnalysisAttempts')!=1 or base.get('sourceAnalysisRetryStarted')is not True
            or [x.get('attempt')for x in history]!=[1,2]or history[-1].get('taskId')!=base['id']
            or history[0].get('taskId')!=prior.get('sourceTaskId')
            or 'client error (Connect)'not in diagnostic['message']):
            raise ValueError('仅可对已明确失败的第二次连接故障单独追加至累计三次')
        root=engine.get(prior['sourceTaskId'])
        if (root.get('productId')!=product['id']or digest(root)!=prior.get('baseDigest')
            or {k:v for k,v in req.items()if k!='sourceAnalysisServiceRetry'}!=root.get('request')
            or root.get('status')!='failed'or any(root.get(k)for k in('pending','results','providerJobId','sourceDetailContract'))):
            raise ValueError('前两次原始记录、输入或商品关系改变，停止')
        diagnostic_for(root);engine.assert_assets(root)
    engine.assert_assets(base)
    groups=gallery.variant_colours.catalog(product)
    valid={sha for key in groups for sha in gallery.source_hash(product,key,groups)}
    if not 1<=len(req['referenceSha256'])<=3 or req['referenceSha256'][0]not in valid:raise ValueError('原分析图片不属于当前真实同款颜色')
    with closing(images.storage())as connection:
        for previous in {base['id'],root['id']}:
            sent=connection.execute('SELECT 1 FROM submission_attempts WHERE slot LIKE ? LIMIT 1',('image-engine-'+previous+'-%',)).fetchone()
            if sent:raise ValueError('已有生图提交意图，不能按分析失败重开任务')
    recipe=copy.deepcopy(req)
    recipe['sourceAnalysisServiceRetry']={'version':RENEWAL if renewal else VERSION,**copy.deepcopy(scope),
        'originalError':base['error'],'diagnostic':diagnostic,'baseDigest':digest(base),
        'sourceSha256':req['referenceSha256'][0],'originalAnalysisAttempts':2 if renewal else 1,
        'maximumAdditionalAnalysisAttempts':1,'imageSubmissionsBeforeRetry':0,
        'qualityThresholdsChanged':False,'imageCorrectionCapReset':False}
    if renewal:recipe['sourceAnalysisServiceRetry'].update(rootTaskId=root['id'],priorGrant=copy.deepcopy(req['sourceAnalysisServiceRetry']))
    return recipe

def start(data,product):
    import image_engine as engine,image_engine_gallery as gallery,image_provider
    if set(data)!={'productId','confirmedSourceAnalysisRetry'}or data['productId']!=product['id']:raise ValueError('分析接续参数无效')
    scope=data['confirmedSourceAnalysisRetry'];renewal=scope_kind(scope)
    if not isinstance(scope.get('sourceTaskId'),str):raise ValueError('缺少原失败分析任务')
    with engine.LOCK,closing(engine.db())as connection:
        base=engine.get(scope['sourceTaskId'])
        identity=(RENEWAL+':'+str(base.get('request',{}).get('sourceAnalysisServiceRetry',{}).get('sourceTaskId'))+':3')if renewal else VERSION+':'+scope['sourceTaskId']
        rid=hashlib.sha256(identity.encode()).hexdigest()
        old=connection.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if old:
            task=json.loads(old[0]);saved=task['request']['sourceAnalysisServiceRetry']
            if task['productId']!=product['id']or any(saved.get(k)!=v for k,v in scope.items()):raise ValueError('原分析已有唯一后继，不换参数重试')
            return task
        engine.require_codex();recipe=freeze(scope,product,engine,gallery,image_provider)
        history=copy.deepcopy(base['sourceAnalysisAttemptHistory'])if renewal else [{'taskId':base['id'],'attempt':1,'status':'failed_http_502','error':base['error'],'resultAvailable':False}]
        if renewal:history[-1].update(status='failed_http_502',error=base['error'],resultAvailable=False)
        task={'id':uuid.uuid4().hex,'productId':product['id'],'productName':product.get('name',''),
            'requestId':rid,'signature':digest(recipe),'version':RENEWAL if renewal else VERSION,'status':'queued','created':time.time(),
            'request':recipe,'results':[],'humanReviewed':False,'usage':'creative_candidate','skuBinding':None,
            'sourceAnalysisAttemptHistory':history}
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def before_analysis(task,engine):
    scope=task['request']['sourceAnalysisServiceRetry'];base=engine.get(scope['sourceTaskId'])
    if digest(base)!=scope['baseDigest']or task.get('sourceAnalysisRetryStarted'):raise ValueError('原分析改变或一次额外分析已开始；先对账，禁止重复')
    task['sourceAnalysisRetryStarted']=True
    task['sourceAnalysisAttemptHistory'].append({'taskId':task['id'],'attempt':scope['originalAnalysisAttempts']+1,'status':'started','additionalAttempt':1})
    engine.save(task)
