"""Bind observed supplier skirt facts to an original, unsaved US preparation."""
import copy
import hashlib
import json
import re
import time
import uuid


def derive(product, source):
    supplier=product.get('sourceImport',{}).get('supplier',{})
    facts=source.get('publicationFacts',{})
    url=facts.get('supplierModelNumberEvidence',{}).get('sourceUrl')
    model=facts.get('supplierModelNumber')
    if (product.get('id')!=source.get('productId') or not url
            or url!=product.get('sourceUrl') or url!=supplier.get('url')
            or url!=source.get('goods',{}).get('sourceUrl')
            or not model or supplier.get('attributes',{}).get('货号')!=model
            or not supplier.get('retrievedAt')):
        raise ValueError('短裙属性缺少当前账号同款货源及真实型号依据')
    bound=facts.get('boundSupplierSource')or{}
    if bound.get('sourceFactsSha256')and hashlib.sha256(json.dumps({'url':supplier['url'],'title':supplier['title'],'attributes':supplier['attributes']},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=bound['sourceFactsSha256']:raise ValueError('冻结货源事实已变化')
    title=supplier.get('title','')
    if supplier.get('attributes',{}).get('流行元素')=='纯色' and supplier.get('attributes',{}).get('图案')=='PU':
        return derive_faux_midi(product,source,supplier)
    if supplier.get('attributes',{}).get('图案')=='格纹':
        return derive_midi_plaid(product,source,supplier)
    choices={'高腰':'High Rise','中腰':'Mid Rise','低腰':'Low Rise'}
    rise=[(word,value) for word,value in choices.items() if word in title]
    if len(rise)!=1 or supplier.get('attributes',{}).get('图案')!='纯色':
        raise ValueError('同款货源没有唯一明确腰型或纯色属性')
    return {'source':'bound_supplier_catalogue_facts','sourceUrl':url,'supplierModelNumber':model,
            'retrievedAt':supplier['retrievedAt'],'humanReviewed':False,
            'rise':{'value':rise[0][1],'path':'sourceImport.supplier.title','sourceValue':rise[0][0],'sourceText':title},
            'pattern':{'value':'Solid','path':'sourceImport.supplier.attributes.图案','sourceValue':'纯色'}}


def append(user, job, folder, packet, product, write_json):
    source=packet['input'];receipt=json.loads((folder/'receipt.json').read_text('utf-8'))
    prepared=receipt.get('usPrepare',{});schema=prepared.get('schemaObservation',{})
    evidence=derive(product,source)
    failed_local_schema=(evidence.get('version')in('bound-skirt-catalogue-v2','bound-skirt-catalogue-v3')and prepared.get('schemaValidation',{}).get('passed')is False
        and prepared.get('schemaValidation',{}).get('schemaHash')==schema.get('hash')and prepared.get('schemaValidation',{}).get('errors'))
    if (job.get('accountId')!=user or source.get('accountId')!=user
            or source.get('jobId')!=job['id'] or receipt.get('jobId')!=job['id']
            or source.get('productId')!=job['productId'] or receipt.get('productId')!=job['productId']
            or receipt.get('accountId')!=user or receipt.get('snapshotSha256')!=source.get('sha256')
            or receipt.get('phase')!='us_preparation' or receipt.get('usPublish')
            or schema.get('country_code')!='US' or schema.get('product_type_name')!='SKIRT'
            or any(prepared.get(k)for k in('saveIntendedAt','requestSent','submitted'))
            or(prepared.get('preparedInput')and not failed_local_schema)):
        raise ValueError('仅可在原美国短裙尚未冻结保存或发布时补充同款货源属性')
    amended=copy.deepcopy(packet)
    preparation=amended['input'].setdefault('usPreparation',{})
    if preparation.get('skirtFacts'):
        if preparation['skirtFacts']!=evidence:raise ValueError('原短裙属性依据冲突')
        return
    preparation['skirtFacts']=evidence;identity=uuid.uuid4().hex
    write_json(folder/'amendments'/(identity+'.json'),{'at':time.time(),'kind':'us_skirt_supplier_facts','evidence':evidence,'previousInput':packet})
    if failed_local_schema:
        frozen=prepared.get('preparedInput')or{}
        if(frozen.get('accountId')!=user or frozen.get('productId')!=job['productId']or frozen.get('jobId')!=job['id']):raise ValueError('原校验失败快照身份不符')
        write_json(folder/'amendments'/(identity+'-failed-local-schema.json'),{'previousUsPreparation':copy.deepcopy(prepared),'reason':'Actual required-attribute schema failed before any ERP save or publish; preserve failed derived values and recompile with same-source evidence.'})
        for key in('preparedInput','productAttributes','schemaValidation'):prepared.pop(key,None)
        write_json(folder/'receipt.json',receipt)
    write_json(folder/'input.json',amended)
    job.setdefault('amendments',[]).append({'id':identity,'kind':'us_skirt_supplier_facts','evidence':evidence})

def derive_faux_midi(product,source,supplier):
    attrs=supplier['attributes'];title=supplier['title'];facts=source['publicationFacts'];description=source['goods'].get('description','')
    sha=hashlib.sha256(json.dumps({'url':supplier['url'],'title':title,'attributes':attrs},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    if (facts.get('boundSupplierSource',{}).get('sourceFactsSha256')!=sha or attrs.get('流行元素')!='纯色'
            or attrs.get('图案')!='PU'or attrs.get('风格')!='优雅风'or 'A字'not in title or '长款'not in title
            or not re.search(r'^Style:\s*High-waist A-line midi\s*$',description,re.M|re.I)
            or facts.get('waterResistanceLevelSource',{}).get('basis',{}).get('classification')!='ordinary_apparel'
            or re.search(r'电热|电池|化学|防护|battery|heated|chemical',title,re.I)):
        raise ValueError('仿皮中长裙缺少同款纯色、原高腰文案和普通服装分类依据')
    closure_fields=('闭合方式','闭合类型','门襟','Closure type','closure')
    if any(attrs.get(k)for k in closure_fields)or re.search(r'拉链|套穿|钮扣|纽扣|zipper|pull[ -]on',title,re.I):
        raise ValueError('货源已提供闭合类型，不能写未提供')
    return {'version':'bound-skirt-catalogue-v3','source':'bound_supplier_and_listing_catalogue_facts','sourceUrl':supplier['url'],
        'supplierModelNumber':facts['supplierModelNumber'],'retrievedAt':supplier['retrievedAt'],'humanReviewed':False,'sourceFactsSha256':sha,
        'rise':{'value':'High Rise','source':'frozen_listing_supported_by_source_photos','sourceText':description,'supplierVerified':False,
                'originalListingSha256':hashlib.sha256(description.encode()).hexdigest()},
        'pattern':{'value':'Solid','path':'sourceImport.supplier.attributes.流行元素','sourceValue':'纯色'},
        'style':{'value':'Elegant','path':'sourceImport.supplier.attributes.风格','sourceValue':'优雅风'},
        'length':{'value':'Midi','path':'frozen_goods.description','sourceText':description,'supplierTitle':title,'supplierVerified':False},
        'closure':{'value':'Not specified','source':'not_provided_in_bound_supplier_source','checkedFields':list(closure_fields),'supplierVerified':False,'physicalMechanismClaimed':False},
        'dangerousGoods':{'value':'not_applicable','source':'ordinary_textile_seller_declaration','supplierVerified':False,'basis':'Bound ordinary fashion skirt; no battery/heating/chemical/protective declaration. Seller catalogue declaration, not manufacturer certification.'}}


def derive_midi_plaid(product,source,supplier):
    attrs=supplier['attributes'];title=supplier['title'];facts=source['publicationFacts'];choices={'高腰':'High Rise','中腰':'Mid Rise','低腰':'Low Rise'}
    rises=[(key,value)for key,value in choices.items()if key in title]
    frozen=facts.get('boundSupplierSource')or{}
    sha=hashlib.sha256(json.dumps({'url':supplier['url'],'title':title,'attributes':attrs},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    if(len(rises)!=1 or 'A字'not in title or '中长'not in title or attrs.get('风格')!='复古风'
        or attrs.get('图案')!='格纹' or frozen.get('sourceFactsSha256')!=sha
        or facts.get('waterResistanceLevelSource',{}).get('basis',{}).get('classification')!='ordinary_apparel'
        or re.search(r'电热|电池|化学|防护|battery|heated|chemical',title,re.I)):
        raise ValueError('中长格纹裙缺少唯一同款腰型、复古风、A字中长或普通纺织品依据')
    closure_fields=('闭合方式','闭合类型','门襟','Closure type','closure')
    if any(attrs.get(k)for k in closure_fields)or re.search(r'拉链|套穿|钮扣|纽扣|zipper|pull[ -]on',title,re.I):
        raise ValueError('当前货源已声明闭合信息，应使用真实值，不能写未提供')
    return {'version':'bound-skirt-catalogue-v2','source':'bound_supplier_catalogue_facts','sourceUrl':supplier['url'],
        'supplierModelNumber':facts['supplierModelNumber'],'retrievedAt':supplier['retrievedAt'],'humanReviewed':False,'sourceFactsSha256':sha,
        'rise':{'value':rises[0][1],'path':'sourceImport.supplier.title','sourceValue':rises[0][0],'sourceText':title},
        'pattern':{'value':'Plaid','path':'sourceImport.supplier.attributes.图案','sourceValue':'格纹'},
        'style':{'value':'Vintage','path':'sourceImport.supplier.attributes.风格','sourceValue':'复古风'},
        'length':{'value':'Midi','path':'sourceImport.supplier.title','sourceText':title},
        'closure':{'value':'Not specified','source':'not_provided_in_bound_supplier_source','checkedFields':list(closure_fields),'supplierVerified':False,'physicalMechanismClaimed':False},
        'dangerousGoods':{'value':'not_applicable','source':'ordinary_textile_seller_declaration','supplierVerified':False,'basis':'Bound ordinary fashion skirt; no battery/heating/chemical/protective declaration; catalogue seller declaration, not manufacturer certification.'}}
