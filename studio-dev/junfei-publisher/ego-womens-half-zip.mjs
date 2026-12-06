// Only the frozen same-supplier women's half-zip neckline/fit classification.
export function womensHalfZipAttributes(input,meta){
 const e=input.usPreparation?.sweatshirtFacts;if(e?.source!=='bound_supplier_womens_half_zip_sweatshirt')return null;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content,d=input.destination,b=input.publicationFacts?.boundSupplierSource;
 const lines=String(input.goods.description).replace(/<br\s*\/?\s*>/gi,'\n').split(/\r?\n/);
 const line=name=>{const rows=lines.filter(v=>v.startsWith(name+':'));return rows.length===1?rows[0].slice(name.length+1).trim():'';};
 const permits=(p,v)=>(p?.enum??p?.anyOf?.flatMap(x=>x.enum??[])??[]).includes(v);
 const neck=schema.properties?.neck?.items?.properties?.neck_style?.items?.properties?.value;
 const fit=schema.properties?.fit_type?.items?.properties?.value;
 const dg=schema.properties?.supplier_declared_dg_hz_regulation?.items?.properties?.value;
 if(meta.product_type_name!=='SWEATSHIRT'||meta.country_code!=='US'||meta.locale!=='en_US'||meta.hash!==e.schemaHash||
    e.productId!==input.productId||e.sourceUrl!==input.goods.sourceUrl||e.supplierModel!==input.publicationFacts?.supplierModelNumber||
    b?.source!=='bound_supplier_source'||b.sourceUrl!==e.sourceUrl||b.sourceFactsSha256!==e.sourceFactsSha256||
    !/^[a-f0-9]{64}$/.test(e.sourceFactsSha256||'')||!e.observedAt||e.humanReviewed!==false||e.targetAudience!=='Women'||
    !/\bwomen(?:['’]s|s)?\b/i.test(input.goods.title)||e.frozenStyle!=='Stand-collar half-zip long-sleeve pullover'||
    line('Style')!==e.frozenStyle||line('Material')!==e.frozenMaterial||!/^100% polyester$/i.test(e.frozenMaterial)||
    e.neck?.raw!=='立领'||e.neck.value!=='Collared Neck'||e.fit?.raw!=='宽松型'||e.fit.value!=='Loose'||
    e.dangerousGoods?.value!=='not_applicable'||e.dangerousGoods.supplierVerified!==false||
    e.dangerousGoods.source!=='ordinary_unpowered_textile_catalogue_classification'||
    !permits(neck,'Collared Neck')||!permits(fit,'Loose')||!permits(dg,'not_applicable'))
  throw Error('女士半拉链属性与原同款供货、冻结文案及实际美国schema不符');
 const local=(field,value)=>{const p=schema.properties[field].items.properties;return{value,...(p.language_tag?{language_tag:d.languageTag}:{}),...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})};};
 return {neck:[{neck_style:[{value:'Collared Neck',language_tag:d.languageTag}],marketplace_id:d.marketplaceId}],
  fit_type:[local('fit_type','Loose')],supplier_declared_dg_hz_regulation:[local('supplier_declared_dg_hz_regulation','not_applicable')]};
}
