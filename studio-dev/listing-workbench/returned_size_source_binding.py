"""Append a current real size-source binding without rewriting old requests."""
import copy,hashlib,json,re,time
from pathlib import Path
import app_paths
from image_engine_suite_revision import digest
FIELD='returnedSizeSourceBinding'
ENTRY='bindReturnedSizeSourceEvidence'


def proof(task,product,engine):
    if task.get('productId')!=product['id']or task.get('status')!='completed'or len(task.get('results',[]))!=7:
        raise ValueError('仅补当前账号已完成原七图的尺码来源元数据')
    chart=task['request'].get('apparelSuite',{}).get('sizeChart')or{};source=product.get('supplierSizeEvidence')or{}
    columns=source.get('columns')or[];rows=[{'size':r[0],**dict(zip(columns[1:],r[1:]))}for r in source.get('rows',[])]
    if(not rows or chart.get('columns')!=columns or chart.get('rows')!=rows or chart.get('units')!=source.get('units')
        or chart.get('source')!=source.get('sourceUrl')or source.get('sourceUrl')!=product.get('sourceUrl')
        or chart.get('sourceEvidence')or not re.fullmatch('[a-f0-9]{64}',str(source.get('sha256','')))):
        raise ValueError('原五档数值/来源不符或原已有来源字段，不补造或替换')
    row=task['results'][6];review=row.get('review')or{}
    if(row.get('index')!=6 or row.get('shot',{}).get('apparelKind')!='size'or review.get('blocking')is not False
        or review.get('identityPreserved')is not True or review.get('readableCorrectInformation')is not True):
        raise ValueError('原尺码成图没有实际正确数字复核')
    original_chart_hash=hashlib.sha256(json.dumps(chart,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    if(row.get('productionMethod')!='verified-size-data-typesetting'or row.get('sharedAcrossAllVariants')is not True
        or row.get('sizeDataSha256')!=original_chart_hash):raise ValueError('原尺码不是相同真实数据的原生确定排版')
    path=Path(source['currentSourceRecheck']['downloadProof']).resolve();artifacts=app_paths.DATA.parents[2]/'artifacts'
    if not path.is_relative_to(artifacts.resolve()):raise ValueError('真实尺码图下载证据不在当前工作区')
    download=json.loads(path.read_text('utf8'));image=path.parent/'current-source-size-chart.jpg';raw=image.read_bytes()
    dom_path=Path(download['DOMObservation']).resolve()
    if not dom_path.is_relative_to(artifacts.resolve()):raise ValueError('原货源DOM证据不在当前工作区')
    dom_raw=dom_path.read_bytes();dom=json.loads(dom_raw)
    if(hashlib.sha256(raw).hexdigest()!=source['sha256']or download.get('sha256')!=source['sha256']
        or download['sourcePage'].split('?',1)[0]!=product['sourceUrl']
        or not any(v.get('url')==download['observedURL']for v in dom['images'])):
        raise ValueError('原货源页面、实际尺码图字节和SHA未闭合')
    _,output_sha=engine.asset(row['image'])
    return {'taskId':task['id'],'productId':product['id'],'originalRequestDigest':digest(task['request']),
        'actualSizeResultDigest':digest(row),'actualSizeImageSHA256':output_sha,'originalSizeDataSHA256':original_chart_hash,'sourceURL':product['sourceUrl'],
        'sourceSHA256':source['sha256'],'columns':columns,'rows':rows,'units':source['units'],
        'downloadProofFile':str(path),'downloadProofSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'sourceImageFile':str(image),'DOMObservationFile':str(dom_path),'DOMObservationSHA256':hashlib.sha256(dom_raw).hexdigest(),
        'method':'append_current_actual_source_to_matching_returned_chart','oldRequestAndReviewsUnchanged':True,
        'newModelCalls':0,'humanReviewed':False}


def start(data,product,engine):
    if set(data)!={'productId',ENTRY}or data['productId']!=product['id']or not re.fullmatch('[a-f0-9]{32}',str(data[ENTRY])):
        raise ValueError('尺码来源补录只接受当前原商品及原图片任务')
    __import__('production_quality_policy').assert_business_enabled()
    with engine.LOCK:
        task=engine.get(data[ENTRY]);current=proof(task,product,engine)
        if task.get(FIELD):
            if task[FIELD]['proof']!=current:raise ValueError('已补录来源或原尺码结果发生变化')
            return task
        if task['id']in engine.ACTIVE:raise ValueError('原图片仍在运行，不改生产元数据')
        task[FIELD]={'at':time.time(),'proof':current};engine.save(task)
    return engine.get(task['id'])


def effective_chart(task,product,engine):
    original=task['request']['apparelSuite']['sizeChart'];binding=task.get(FIELD)or{}
    if not binding or binding.get('proof')!=proof(task,product,engine):raise ValueError('缺当前实际来源补录或原结果发生变化')
    value=copy.deepcopy(original);value['sourceEvidence']={'sha256':binding['proof']['sourceSHA256'],'sourceURL':product['sourceUrl'],
        'appendedBinding':copy.deepcopy(binding)}
    return value
