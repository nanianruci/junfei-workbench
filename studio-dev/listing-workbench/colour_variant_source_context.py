"""Server-bound same-offer colour labels for construction-only other-colour views.

Photo ownership/declared variant identity is metadata, not structural approval.
One original unsent source-analysis failure may use this genuinely new context.
"""
import copy,hashlib,json,re,time
from contextlib import closing
from datetime import datetime
import app_paths
from image_engine_suite_revision import digest
VERSION='verified-same-offer-colour-construction-context-v1'
FIELD='clarifyColourVariantSourceContext'
REQUEST='verifiedColourVariantSourceContext'

def build(req,product):
    import image_engine_gallery as gallery,variant_colours
    single=bool(req.get('referenceGeneratedMain'))and req.get('count')==1
    suite=req.get('mode')=='suite'and req.get('count')==7 and req.get('sourceDetailPolicy')=='source-grounded-details-v1'and req.get('apparelSuite',{}).get('counts',{}).get('white')==1
    if not(single or suite)or len(req.get('references',[]))<2:return None
    url=product.get('sourceUrl');supplier=product.get('sourceImport',{}).get('supplier',{})
    if not re.fullmatch(r'https://detail\.1688\.com/offer/\d+\.html',str(url))or supplier.get('url')!=url:raise ValueError('颜色原片缺少当前同货源绑定')
    groups=variant_colours.catalog(product);key=req['referenceGeneratedMain']['colourKey']if single else variant_colours.resolve(groups,product.get('masterColor'));records=[]
    if key not in groups or not groups[key].get('ready'):raise ValueError('目标色真实子SKU不完整')
    for index,(ref,sha)in enumerate(zip(req['references'],req['referenceSha256'])):
        rows=[row for row in product.get('supplierColorReferences',[])if row.get('sha256')==sha and row.get('sourceSupplierUrl')==url]
        colours={variant_colours.resolve(groups,row.get('color'))for row in rows}
        if len(colours)!=1:raise ValueError('每张参考须有唯一实际供应商颜色绑定，不能猜测')
        colour=next(iter(colours))
        if colour not in groups or not groups[colour].get('ready')or sha not in gallery.source_hash(product,colour,groups):raise ValueError('参考颜色缺少同款有货子SKU及实际原图SHA')
        roles=[r for r in req['apparelSuite']['references']if r['sourceIndex']==index]
        if len(roles)!=1 or not roles[0]['sameProduct']or (index and colour!=key and roles[0]['role']!='detail'):raise ValueError('异色同款只能作为明确的结构细节参考')
        records.append({'index':index,'url':ref,'sha256':sha,'supplierColourKey':colour,'role':roles[0]['role'],
            'usage':'sole target exterior colour and actual product truth'if index==0 else'same-offer declared colour variant, construction/visible openings only; NOT target exterior colour',
            'supplierPhotoProof':[{k:row.get(k)for k in ('url','sha256','color','originUrl','sourceSupplierUrl','supplierImageIndex')}for row in rows]})
    if records[0]['supplierColourKey']!=key:raise ValueError('主参考不属于实际目标颜色')
    if all(row['supplierColourKey']==key for row in records):return None
    value={'version':VERSION,'productId':product['id'],'parentSku':product['sku'],'sourceOfferUrl':url,'targetColourKey':key,
        'productTruthSha256':digest(gallery.product_truth(product)),'references':records,
        'meaning':'Supplier archive declares these as colour variants of one offer. This resolves ownership/colour labels only; genuine source-visible geometry conflicts remain blocking.',
        'primaryColourOnly':True,'qualityThresholdsChanged':False}
    value['digest']=digest(value);return value

def checked_context(value,refs,hashes):
    if(value.get('version')!=VERSION or value.get('digest')!=digest({k:v for k,v in value.items()if k!='digest'})
       or [r.get('url')for r in value.get('references',[])]!=refs or [r.get('sha256')for r in value['references']]!=hashes
       or value.get('primaryColourOnly')is not True or value.get('qualityThresholdsChanged')is not False):raise ValueError('真实变体原图说明与有序原片SHA不符')
    return value

def old_receipt(task):
    import provider
    found=[];prefix='真实同款参考存在未解决的结构冲突：'
    for path in (app_paths.DATA/'listing-responses').glob('*.json'):
        if not task['created']-2<=path.stat().st_mtime<=task['updated']+2:continue
        raw=path.read_bytes();record=json.loads(raw)
        if record.get('purpose')!='source_only_product_detail_contract':continue
        answer=provider.response_json(record['response'])
        if prefix+'; '.join(answer.get('conflicts',[]))==task.get('error'):
            found.append({'id':path.stem,'sha256':hashlib.sha256(raw).hexdigest(),'purpose':record['purpose'],
              'linkEvidence':'Exact original native error equality and unique receipt within task lifecycle window; legacy visual receipt has no task ID.'})
    if len(found)!=1:raise ValueError('原分析完整回执不能唯一对账，不重复调用')
    return found[0]

def start(data,product,engine):
    import image_provider
    if set(data)!={'productId',FIELD}or data['productId']!=product['id']or not isinstance(data[FIELD],str):raise ValueError('须绑定原颜色主图任务')
    with engine.LOCK:
        task=engine.get(data[FIELD]);req=task['request']
        if task['productId']!=product['id']:raise ValueError('原颜色任务不属于当前商品')
        if task.get('colourVariantContextRecovery'):return task
        if(task['id']in engine.ACTIVE or task['status']!='failed'or not task.get('error','').startswith('真实同款参考存在未解决的结构冲突：')
           or not any(word in task['error']for word in ('colour variants','different products','contrasting regions of one garment'))
           or any(task.get(k)for k in ('results','attempts','automaticCorrections','pending','providerJobId','plannerProposal','plan','sourceDetailContract'))
           or req.get('sourceDetailPolicy')!='source-grounded-details-v1'or req.get(REQUEST)):
            raise ValueError('只澄清原片颜色标签身份尚不明确、尚无策划或图片提交的唯一失败')
        with closing(image_provider.storage())as db:count=db.execute('SELECT count(*) FROM submission_attempts WHERE product_id=? AND slot LIKE ?',(product['id'],'image-engine-'+task['id']+'-%')).fetchone()[0]
        if count:raise ValueError('原颜色任务已有图像提交或未知结果')
        context=build(req,product)
        if context is None:raise ValueError('没有真实异色结构参考需要澄清')
        receipt=old_receipt(task);engine.assert_assets(task);engine.require_codex()
        task['colourVariantContextRecovery']={'version':VERSION,'phase':'queued','originalError':task['error'],'originalReceipt':receipt,
            'originalSnapshot':copy.deepcopy(task),
            'originalRequestDigest':digest(req),'originalSignature':task['signature'],'originalSourceAnalysisCalls':1,
            'maximumAdditionalSourceAnalysisCalls':1,'imageGenerationsBeforeRecovery':0,'qualityThresholdsChanged':False}
        req[REQUEST]=context;task['signature']=hashlib.sha256(json.dumps(req,sort_keys=True).encode()).hexdigest()
        task.pop('error');task['status']='queued';engine.save(task);engine.launch(task['id']);return task

def before_analysis(task,engine):
    scope=task.get('colourVariantContextRecovery')
    if scope:
        if scope['phase']!='queued':raise ValueError('已执行同款颜色澄清，不再次分析')
        scope['phase']='analysis_intent';engine.save(task)

