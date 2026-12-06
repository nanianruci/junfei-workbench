"""Truthful missing-supplier-data declaration, only in a free-text UK field."""
import copy,hashlib,json,re,time,uuid
from pathlib import Path
import app_paths


def derive(product,source,schema):
    supplier=product.get('sourceImport',{}).get('supplier')or{};attrs=supplier.get('attributes')or{}
    facts=source.get('publicationFacts')or{};bound=facts.get('boundSupplierSource')or{};us=source.get('usPreparation',{}).get('sweatshirtFacts')or{}
    sha=hashlib.sha256(json.dumps({'url':supplier.get('url'),'title':supplier.get('title'),'attributes':attrs},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    content=schema.get('schema_content')or{};content=json.loads(content)if isinstance(content,str)else content
    definition=content.get('properties',{}).get('weave_type',{}).get('items',{}).get('properties',{}).get('value')or{}
    text=' '.join([str(supplier.get('title','')),str(attrs),str(source.get('goods',{}).get('description',''))])
    path=Path(product['supplierSizeEvidence']['currentSourceRecheck']['downloadProof']).resolve().parent/'current-full-source-detail.json'
    if not path.is_relative_to((app_paths.DATA.parents[2]/'artifacts').resolve()):raise ValueError('缺当前真实货源观察')
    raw=path.read_bytes();observed=json.loads(raw)
    known=r'针织|梭织|编织|经编|纬编|斜纹|缎纹|提花|平纹|\b(?:woven|knit|ribbed|jacquard|twill|satin)\b'
    if(product['id']!=source.get('productId')or product.get('cat')!='服装'or product.get('targetAudience')!='Women'or product.get('sourceUrl')!=source.get('goods',{}).get('sourceUrl')
        or supplier.get('url')!=product['sourceUrl']or observed.get('url','').split('?',1)[0]!=product['sourceUrl']
        or bound.get('source')!='bound_supplier_source'or bound.get('sourceFactsSha256')!=sha or bound.get('sourceUrl')!=product['sourceUrl']
        or us.get('source')!='bound_supplier_womens_half_zip_sweatshirt'or us.get('sourceFactsSha256')!=sha
        or us.get('productId')!=product['id']or us.get('sourceUrl')!=product['sourceUrl']or us.get('supplierModel')!=facts.get('supplierModelNumber')
        or facts.get('weaveTypeEvidence')or product.get('publicationAttributeDefaults',{}).get('ukSweatshirtWeave')
        or any(attrs.get(k)for k in ('织法','织造方式','织造工艺','编织方式','面料组织','组织结构'))
        or re.search(known,text,re.I)or re.search(known,observed.get('text',''),re.I)
        or schema.get('country_code')!='GB'or schema.get('locale')!='en_GB'or schema.get('product_type_name')!='SWEATSHIRT'or not schema.get('hash')
        or definition.get('type')!='string'or any(k in definition for k in ('enum','const','pattern','format'))
        or not any(x.get('type')=='string'and not any(k in x for k in ('enum','pattern','format','const'))for x in definition.get('anyOf',[]))
        or not definition.get('minLength',0)<=len('Not specified')<=definition.get('maxLength',10000)):
        raise ValueError('货源已有织法、原商品/观察不符或实际英国字段非自由文本，不能写未说明')
    return {'source':'supplier_not_specified','value':'Not specified','productId':product['id'],'sourceUrl':product['sourceUrl'],
        'schemaHash':schema['hash'],'sourceFactsSha256':sha,'sourceObservationFile':str(path),'sourceObservationSHA256':hashlib.sha256(raw).hexdigest(),
        'supplierVerified':False,'actualWeaveKnown':False,'declarationOnly':True,'scope':'missing_catalogue_attribute_only','humanReviewed':False}


def append(user,job,folder,packet,evidence,write_json):
    import sqlite3
    source=packet['input'];receipt=json.loads((folder/'receipt.json').read_text('utf8'));prepared=receipt.get('ukPrepare')or{};schema=prepared.get('schemaObservation')or{}
    if(any(x.get('accountId')!=user or x.get('productId')!=job['productId']for x in (source,receipt,job))
        or receipt.get('jobId')!=job['id']or source.get('jobId')!=job['id']or receipt.get('snapshotSha256')!=source.get('sha256')
        or receipt.get('phase')!='uk_preparation'or receipt.get('ukPublish')or not receipt.get('usPublish',{}).get('publishId')
        or receipt.get('ukCopy',{}).get('phase')!='copy_verified'or 'weave_type'not in str(receipt.get('error',''))
        or any(prepared.get(k)for k in ('saveIntendedAt','requestSent','submitted'))):raise ValueError('仅接续原已复制英国草稿保存前的织法缺项')
    with sqlite3.connect(app_paths.DATA/'studio.sqlite3')as db:state=json.loads(db.execute('select body from workspace where id=1').fetchone()[0])
    product=next(p for p in state['products']if p['id']==job['productId']);actual=derive(product,source,schema)
    if actual!=evidence:raise ValueError('未说明声明须匹配当前原货源观察和实际schema')
    updated=copy.deepcopy(packet);slot=updated['input'].setdefault('ukPreparation',{})
    if slot.get('sweatshirtWeave'):
        if slot['sweatshirtWeave']!=actual:raise ValueError('原织法依据已存在且冲突')
        return
    slot['sweatshirtWeave']=actual;identity=uuid.uuid4().hex
    write_json(folder/'amendments'/(identity+'.json'),{'at':time.time(),'kind':'uk_supplier_weave_explicit_unspecified','evidence':actual,'previousInput':packet,'previousUkPreparation':prepared})
    write_json(folder/'input.json',updated);job.setdefault('amendments',[]).append({'id':identity,'kind':'uk_supplier_weave_explicit_unspecified','evidence':actual})
