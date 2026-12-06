"""Source-bound collar/fit and ordinary-textile classification for a women's top."""
import hashlib,json,re


def derive(product,source,schema):
    goods=source.get('goods')or{};lines=str(goods.get('description','')).replace('<br/>','\n').replace('<br>','\n').splitlines()
    def line(label):
        rows=[r[len(label)+1:].strip()for r in lines if r.startswith(label+':')]
        return rows[0]if len(rows)==1 else''
    style=line('Style')
    if style!='Stand-collar half-zip long-sleeve pullover':return None
    supplier=product.get('sourceImport',{}).get('supplier')or{};attrs=supplier.get('attributes')or{}
    facts=source.get('publicationFacts')or{};bound=facts.get('boundSupplierSource')or{};url=goods.get('sourceUrl')
    sha=hashlib.sha256(json.dumps({'url':supplier.get('url'),'title':supplier.get('title'),'attributes':attrs},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    if(product.get('id')!=source.get('productId')or product.get('cat')!='服装'or product.get('targetAudience')!='Women'
        or not re.search(r"\bwomen(?:['’]s|s)?\b",str(goods.get('title','')),re.I)
        or not re.fullmatch(r'https://detail\.1688\.com/offer/\d+\.html',str(url))or product.get('sourceUrl')!=url or supplier.get('url')!=url
        or bound.get('source')!='bound_supplier_source'or bound.get('sourceUrl')!=url or bound.get('sourceFactsSha256')!=sha
        or not supplier.get('retrievedAt')or not attrs.get('货号')or attrs['货号']!=facts.get('supplierModelNumber')
        or attrs.get('领型')!='立领'or attrs.get('版型')!='宽松型'or attrs.get('袖长')!='长袖'
        or attrs.get('门襟')!='套头'or attrs.get('款式')!='拉链式'or attrs.get('是否带帽子')!='否'
        or attrs.get('材质成分')!='涤纶（聚酯纤维）:100%'or line('Material').lower()!='100% polyester'
        or facts.get('waterResistanceLevelSource',{}).get('basis',{}).get('classification')!='ordinary_apparel'
        or re.search(r'电池|电热|电加热|\bbattery\b|\belectric\b|\bheated\b',str(supplier.get('title',''))+' '+str(goods.get('title','')),re.I)
        or schema.get('country_code')!='US'or schema.get('locale')!='en_US'or schema.get('product_type_name')!='SWEATSHIRT'or not schema.get('hash')):
        raise ValueError('女士半拉链原货源、立领/宽松/无帽、100%涤纶或实际美国schema不符')
    return {'source':'bound_supplier_womens_half_zip_sweatshirt','productId':product['id'],'sourceUrl':url,'sourceFactsSha256':sha,
        'observedAt':supplier['retrievedAt'],'supplierModel':attrs['货号'],'schemaHash':schema['hash'],'frozenStyle':style,'frozenMaterial':line('Material'),
        'targetAudience':'Women','neck':{'raw':'立领','value':'Collared Neck'},'fit':{'raw':'宽松型','value':'Loose'},
        'dangerousGoods':{'value':'not_applicable','supplierVerified':False,'source':'ordinary_unpowered_textile_catalogue_classification'},'humanReviewed':False}
