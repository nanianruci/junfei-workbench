"""One QC-only continuation for proven upstream Connect failure, no rendering."""
import copy,hashlib,json,re,time,uuid
from contextlib import closing
from image_engine_suite_revision import digest,passed
VERSION='existing-framing-qc-connect-recovery-v1'

def freeze(source_id,product,engine,gallery,jobs):
    base=engine.get(source_id);req=base.get('request')or{};rows=base.get('results')or[]
    if (base.get('productId')!=product['id']or base.get('status')!='failed' or base.get('pending')
        or req.get('mainFramingReviewRecovery')or req.get('count')!=1 or req.get('mode')!='suite'
        or req.get('automaticMainFramingRecovery',{}).get('version')!='existing-single-main-first-output-framing-v1'
        or base.get('mainFramingConsumed')is not True or len(rows)!=1 or rows[0].get('index')!=0
        or rows[0].get('review')is not None or rows[0].get('compositionReview')is not None
        or rows[0].get('automaticMainFraming',{}).get('applied')is not True
        or rows[0].get('automaticMainFraming',{}).get('candidateComposition',{}).get('pass')is not True
        or req.get('nativeMainMeasurementPolicy')!='original-parser-input-v1'):
        raise ValueError('只恢复已生成取景文件、无任何质检结论的明确连接前失败')
    match=re.fullmatch(r'Codex Tools HTTP 502：([^|]+)；错误记录 ([a-f0-9]{32})，未自动重试',base.get('error',''))
    if not match or '请求上游失败: error sending request: client error (Connect):'not in match[1]:raise ValueError('未证实连接前失败，不重发超时或已返回的质检')
    import app_paths
    diagnostic=json.loads((app_paths.DATA/'image-errors'/(match[2]+'.json')).read_text('utf-8'))
    if (diagnostic.get('id')!=match[2]or diagnostic.get('httpStatus')!=502 or diagnostic.get('path')!='/v1/chat/completions'
        or diagnostic.get('provider')!='Codex Tools'or diagnostic.get('message')!=match[1]
        or diagnostic.get('rawResponseSaved')is not False):raise ValueError('原连接失败诊断不完整')
    engine.assert_assets(base);gallery.provider_checked(rows[0],jobs)
    import source_detail_contract as details
    details.assert_contract(base.get('sourceDetailContract'),req['referenceSha256'])
    groups=gallery.variant_colours.catalog(product)
    if req['referenceSha256'][0]not in{sha for key in groups for sha in gallery.source_hash(product,key,groups)}:raise ValueError('原图已不属于当前真实同款颜色')
    image_sha=engine.asset(rows[0]['image'])[1]
    if rows[0]['automaticMainFraming']['candidateComposition'].get('sha256')!=image_sha:raise ValueError('原构图门禁未绑定实际新文件')
    recipe=copy.deepcopy(req);recipe['assetSha256'][rows[0]['image']]=image_sha
    recipe['mainFramingReviewRecovery']={'version':VERSION,'sourceTaskId':source_id,'baseDigest':digest(base),
        'imageSha256':image_sha,'diagnostic':diagnostic,'maximumAdditionalQcTransportAttempts':1,
        'newImageGenerations':0,'newSourceAnalyses':0,'oldFailuresPreserved':True}
    return recipe,base

def start(data,product):
    import image_engine as engine,image_engine_gallery as gallery,image_provider
    scope=data['automaticMainFramingRecovery']
    if set(scope)!={'sourceTaskId','reviewAfterConnectFailure'}or scope.get('reviewAfterConnectFailure')is not True:raise ValueError('质检连接接续参数无效')
    rid=hashlib.sha256((VERSION+':'+product['id']+':'+scope['sourceTaskId']).encode()).hexdigest()
    with engine.LOCK,closing(engine.db())as connection:
        old=connection.execute('SELECT body FROM tasks WHERE request_id=?',(rid,)).fetchone()
        if old:return json.loads(old[0])
        engine.require_codex();recipe,base=freeze(scope['sourceTaskId'],product,engine,gallery,{j['id']:j for j in image_provider.jobs()['jobs']})
        task={k:copy.deepcopy(v)for k,v in base.items()if k not in('id','requestId','signature','request','status','error','created','updated','completed','leaseUntil')}
        task.update(id=uuid.uuid4().hex,requestId=rid,signature=digest(recipe),request=recipe,version=VERSION,status='queued',created=time.time())
        engine.save(task)
    engine.launch(task['id']);return engine.get(task['id'])

def execute(task,engine):
    scope=task['request']['mainFramingReviewRecovery'];base=engine.get(scope['sourceTaskId'])
    if digest(base)!=scope['baseDigest']or task.get('framingQcConnectRetryStarted'):raise ValueError('原记录改变或质检接续已开始，不重发未知结果')
    row=task['results'][0]
    if engine.asset(row['image'])[1]!=scope['imageSha256']:raise ValueError('原取景文件字节改变')
    task['framingQcConnectRetryStarted']=True;engine.save(task)
    engine.review(task,row,task['request']['references'][row['shot']['sourceIndex']]);engine.save(task)
    task['framingQcConnectAudit']={'qcRequestAttempts':2,'firstAttempt':'failed_before_upstream_connection',
        'imageBytesUnchanged':True,'newImageGenerations':0,'newSourceAnalyses':0,'qualityThresholdsChanged':False}
    task.update(status='completed'if passed(row)else'needs_revision',completed=time.time());task.pop('pending',None);engine.save(task)
