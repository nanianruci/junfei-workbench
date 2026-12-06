// Catalogue demographics from the explicit frozen own-product audience, and
// ordinary textile classification. Neither is a supplier safety certificate.
export function boundWomensPolyesterPullover(input,meta){
 const desc=String(input.goods?.description??'').replace(/<br\s*\/?\s*>/gi,'\n'),lines=desc.split(/\r?\n/);
 const line=name=>{const rows=lines.filter(x=>x.startsWith(name+':'));return rows.length===1?rows[0].slice(name.length+1).trim():'';};
 const title=String(input.goods?.title??''),women=/\bwomen(?:['’]s|s)?\b/i;
 if(meta.product_type_name!=='SWEATER'||!women.test(title)||!women.test(lines[0]??'')||!/\bpullover\b/i.test(line('Style'))||!/^100% polyester$/i.test(line('Material')))return null;
 const f=input.publicationFacts??{},b=f.boundSupplierSource,m=f.supplierModelNumberEvidence,d=input.destination;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 if(meta.country_code!=='US'||meta.locale!=='en_US'||!meta.hash||d.countryCode!=='US'||d.languageTag!=='en_US'||
    schema?.$defs?.marketplace_id?.default!==d.marketplaceId||b?.source!=='bound_supplier_source'||
    b.sourceUrl!==input.goods.sourceUrl||!/^[a-f0-9]{64}$/.test(b.sourceFactsSha256??'')||!b.retrievedAt||
    !/^https:\/\/detail\.1688\.com\/offer\/\d+\.html$/.test(input.goods.sourceUrl??'')||
    m?.source!=='supplier_attribute'||m.sourceUrl!==b.sourceUrl||m.value!==f.supplierModelNumber||!m.value||
    f.waterResistanceLevelSource?.basis?.classification!=='ordinary_apparel'||
    /\b(?:girl|girls|kid|kids|child|children|baby|infant|toddler|youth|electric|electrical|battery|batteries|heated)\b|电池|电加热|电热/i.test(title+' '+desc))
  throw Error('普通成人女装聚酯套头衫的冻结人群、材质、同货源或实际US schema不符');
 const wanted={department:'Womens',target_gender:'female',age_range_description:'Adult',supplier_declared_dg_hz_regulation:'not_applicable'},attributes={};
 for(const[field,value]of Object.entries(wanted)){
  const p=schema.properties?.[field]?.items?.properties,v=p?.value,choices=v?.enum??v?.anyOf?.flatMap(x=>x.enum??[])??[];
  if(!p||!choices.includes(value))throw Error('实际US SWEATER schema不支持已冻结目录分类：'+field);
  attributes[field]=[{value,...(p.language_tag?{language_tag:d.languageTag}:{}),...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})}];
 }
 return{attributes,evidence:{source:'bound_own_womens_polyester_pullover_catalogue',productId:input.productId,sourceURL:b.sourceUrl,
  sourceFactsSHA256:b.sourceFactsSha256,supplierModel:f.supplierModelNumber,schemaHash:meta.hash,
  audience:{source:'explicit_frozen_own_listing_title_and_heading',title,heading:lines[0],department:'Womens',targetGender:'female',ageRange:'Adult'},
  dangerousGoods:{value:'not_applicable',source:'ordinary_unpowered_polyester_apparel_catalogue_classification',supplierVerified:false},
  optionalNeckFitWeaveOrSizeValuesAdded:false,humanReviewed:false}};
}
