"""Source-bound catalogue completion for an unsaved poncho/trouser outfit."""
import copy,hashlib,json,re,time,uuid


def derive(product,source,meta):
    supplier=product.get('sourceImport',{}).get('supplier')or{};attrs=supplier.get('attributes')or{}
    facts=source.get('publicationFacts')or{};bound=facts.get('boundSupplierSource')or{}
    url=source['goods']['sourceUrl'];components=product.get('packageContentsEvidence')or{}
    actual_hash=hashlib.sha256(json.dumps({k:supplier.get(k)for k in ('url','title','attributes')},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    desc=source['goods']['description']
    if (product.get('id')!=source.get('productId')or product.get('cat')!='服装'
        or supplier.get('url')!=url or product.get('sourceUrl')!=url or bound.get('sourceFactsSha256')!=actual_hash
        or bound.get('sourceUrl')!=url or not re.fullmatch(r'https://detail\.1688\.com/offer/\d+\.html',url)
        or attrs.get('套装件数')!='2件'or attrs.get('袖型')!='无袖'or attrs.get('适用场景')!='休闲'
        or attrs.get('裤型')!='阔腿直筒裤'or attrs.get('上衣款式')!='毛针织衫'
        or components.get('quantity')!=2 or components.get('sourceUrl')!=url
        or components.get('components')!=['1件斗篷上衣','1条阔腿裤']
        or not re.search(r"Women's.*Poncho.*Pants",desc,re.I)
        or 'Material: 95% polyester, 5% elastane'not in desc
        or attrs.get('货号')!=facts.get('supplierModelNumber')
        or facts.get('supplierModelNumberEvidence',{}).get('sourceUrl')!=url):
        raise ValueError('斗篷两件套缺少原冻结同货源、真实部件、无袖和休闲风格依据')
    return {'source':'bound_supplier_poncho_trouser_outfit','version':'bound-poncho-trouser-outfit-v1',
        'productId':product['id'],'sourceUrl':url,'supplierModel':attrs['货号'],'sourceFactsSha256':actual_hash,
        'usSchemaHash':meta['hash'],'quantity':2,'components':['Poncho Top','Pants'],
        'supplierSleeve':'无袖','supplierStyle':'休闲','sleeveLength':'sleeveless','style':'Casual',
        'closure':'Not specified','closureBasis':'Fastener and covered waistband not observed; no fastening invented.',
        'componentEvidence':copy.deepcopy(components),
        'ordinaryUnpoweredTextile':{'inferred':True,'supplierVerified':False,
            'basis':'Ordinary polyester/elastane poncho and trousers; no electrical/heated/battery merchandise or chemical/protective claim.'}}


def append(user,job,folder,packet,product,write_json):
    source=packet['input'];receipt=json.loads((folder/'receipt.json').read_text('utf8'))
    prepared=receipt.get('usPrepare')or{};meta=prepared.get('schemaObservation')or{};validation=prepared.get('schemaValidation')or{}
    allowed={'supplier_declared_dg_hz_regulation','closure','included_components','sleeve','style'}
    errors=validation.get('errors')or[]
    if (any(row.get('accountId')!=user for row in (job,source,receipt))
        or any(row.get('jobId')!=job['id']or row.get('productId')!=job['productId']for row in (source,receipt))
        or receipt.get('snapshotSha256')!=source['sha256']or receipt.get('phase')!='us_preparation'
        or receipt.get('usPublish')or meta.get('country_code')!='US'or meta.get('locale')!='en_US'
        or meta.get('product_type_name')!='COORDINATED_OUTFIT'or not meta.get('hash')
        or any(prepared.get(k)for k in ('saveIntendedAt','requestSent','submitted','response'))
        or validation.get('passed')is not False or not errors
        or any(not e.get('message','').startswith('Missing required property: ')or
            not set(e['message'].split(': ',1)[1].split(', ')).issubset(allowed)for e in errors)):
        raise ValueError('仅接续同账号原套装保存前实际缺字段检查，不覆盖保存或发布意图')
    evidence=derive(product,source,meta);amended=copy.deepcopy(packet);slot=amended['input'].setdefault('usPreparation',{})
    if slot.get('ponchoOutfitFacts'):
        if slot['ponchoOutfitFacts']!=evidence:raise ValueError('原两件套依据已经冻结')
        return
    slot['ponchoOutfitFacts']=evidence;identity=uuid.uuid4().hex;kind='us_poncho_outfit_source_facts'
    write_json(folder/'amendments'/(identity+'.json'),{'at':time.time(),'kind':kind,'evidence':evidence,
        'previousInput':packet,'previousUsPreparation':prepared})
    write_json(folder/'input.json',amended);job.setdefault('amendments',[]).append({'id':identity,'kind':kind,'evidence':evidence})
