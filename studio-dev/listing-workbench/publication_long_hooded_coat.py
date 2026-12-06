"""Derive catalogue values from an already frozen, source-bound men's long coat."""
import hashlib,json,re
from datetime import datetime

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def derive(product,source):
    supplier=product.get('sourceImport',{}).get('supplier',{})
    attrs=supplier.get('attributes',{})
    url=source.get('goods',{}).get('sourceUrl')
    facts=source.get('publicationFacts',{})
    bound=facts.get('boundSupplierSource',{})
    text=source.get('goods',{}).get('description','').replace('<br>','\n')
    lines=text.splitlines()
    def line(label):
        rows=[s[len(label)+1:].strip() for s in lines if s.startswith(label+':')]
        return rows[0] if len(rows)==1 else ''
    title=supplier.get('title','')
    raw={'url':supplier.get('url'),'title':title,'attributes':attrs}
    try:valid_time=datetime.fromisoformat(supplier['retrievedAt'].replace('Z','+00:00')).tzinfo is not None
    except (KeyError,ValueError,TypeError):valid_time=False
    sizes=product.get('supplierSizeEvidence',{})
    rows=sizes.get('rows',[])
    selected={v.get('size') for v in source.get('goodsItems',[])}
    style=line('Style')
    if (product.get('id')!=source.get('productId') or product.get('cat')!='服装'
        or not re.fullmatch(r'https://detail\.1688\.com/offer/[1-9]\d*\.html',str(url))
        or product.get('sourceUrl')!=url or supplier.get('url')!=url
        or bound.get('source')!='bound_supplier_source' or bound.get('sourceUrl')!=url
        or bound.get('sourceFactsSha256')!=digest(raw) or not valid_time
        or bound.get('retrievedAt')!=supplier.get('retrievedAt')
        or not re.search(r'男.*连帽.*风衣',title)
        or product.get('targetAudience')!='Adult men'
        or not source.get('goods',{}).get('title','').startswith("Men's Long Hooded Faux Suede Coat")
        or attrs.get('门襟')!='拉链' or attrs.get('是否连帽')!='连帽'
        or attrs.get('衣长')!='长款(80cm＜衣长≤100cm)' or attrs.get('版型')!='宽松型'
        or attrs.get('材质成分')!='聚酯纤维（涤纶）:100%'
        or attrs.get('里料成分')!='聚酯纤维（涤纶）' or attrs.get('里料成分含量')!='100（%）'
        or line('Material')!='100% Polyester; lining 100% Polyester'
        or style!='Long hooded coat with drawstrings, a full-length front zipper, side-seam inset pockets, gray pile lining, narrow plain sleeve ends and no belt. Relaxed fit for adult men.'
        or facts.get('waterResistanceLevelSource',{}).get('basis',{}).get('classification')!='ordinary_apparel'
        or sizes.get('sourceUrl')!=url or sizes.get('sourceKind')!='supplier' or sizes.get('units')!='CM'
        or not re.fullmatch('[a-f0-9]{64}',str(sizes.get('sha256','')))
        or sizes.get('columns')!=['Size','Length','Bust','Shoulder','Sleeve']
        or rows!=[['S','82','108','48','63'],['M','84','114','49','64'],['L','86','120','50','65'],['XL','88','126','51','66'],['XXL','90','132','52','67']]
        or selected!={'S','M','L','XL','XXL'}
        or any(' / '.join(row) not in line('Garment measurements') for row in rows)):
        raise ValueError('长款男士连帽外套须与原货源、冻结文案、全尺码实测和原事实哈希一致')
    return {'source':'bound_supplier_long_hooded_coat','productId':product['id'],'sourceUrl':url,
        'humanReviewed':False,'sourceFactsSha256':bound['sourceFactsSha256'],'observedAt':supplier['retrievedAt'],
        'supplierAttributes':{k:attrs[k] for k in ['门襟','是否连帽','衣长','版型','材质成分','里料成分','里料成分含量']},
        'frozenStyle':style,'style':'Long hooded faux suede coat','styleSource':'frozen_listing',
        'wearer':{'department':'Mens','gender':'male','ageRange':'Adult','basis':'same_supplier_mens_title_and_frozen_adult_men'},
        'sleeve':{'type':'Long Sleeve','length':'long_sleeve','source':'inferred_workbench_classification','supplierVerified':False,
            'basis':'same_source_adult_mens_coat_sleeve_measurements_63_to_67_cm_and_frozen_plain_sleeve_ends',
            'sizeChartSha256':sizes['sha256'],'rows':rows},
        'dangerousGoods':{'value':'not_applicable','source':'inferred_workbench_classification','supplierVerified':False,
            'basis':'ordinary_apparel_100_percent_polyester'}}
