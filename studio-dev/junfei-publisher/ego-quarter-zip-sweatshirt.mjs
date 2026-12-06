// Maps only independently frozen same-supplier quarter-zip catalogue facts.
export function quarterZipSweatshirtAttributes(input,meta){
 const e=input.usPreparation?.sweatshirtFacts;
 if(e?.source!=='bound_supplier_quarter_zip_sweatshirt')return null;
 const bound=input.publicationFacts?.boundSupplierSource,d=input.destination;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 const rows=String(input.goods.description).replace(/<br\s*\/?\s*>/gi,'\n').split(/\r?\n/);
 const line=name=>{const found=rows.filter(x=>x.startsWith(name+':'));return found.length===1?found[0].slice(name.length+1).trim():'';};
 const fits={'修身型':'Slim','宽松型':'Loose','合体型':'Fitted','直筒型':'Straight'};
 if(meta.product_type_name!=='SWEATSHIRT'||meta.country_code!=='US'||meta.locale!=='en_US'||meta.hash!==e.schemaHash||
    e.productId!==input.productId||e.sourceUrl!==input.goods.sourceUrl||e.supplierModel!==input.publicationFacts?.supplierModelNumber||
    bound?.source!=='bound_supplier_source'||bound.sourceUrl!==e.sourceUrl||bound.sourceFactsSha256!==e.sourceFactsSha256||
    !/^[a-f0-9]{64}$/.test(e.sourceFactsSha256||'')||!e.observedAt||e.humanReviewed!==false||
    line('Style')!==e.frozenStyle||line('Material')!==e.frozenMaterial||!/\bquarter[- ]zip\b/i.test(e.frozenStyle)||
    e.neck?.raw!=='立领'||e.neck.value!=='Collared Neck'||fits[e.fit?.raw]!==e.fit?.value||
    e.wearer?.department!=='Mens'||e.wearer.gender!=='male'||e.wearer.ageRange!=='Adult'||
    e.dangerousGoods?.value!=='not_applicable'||e.dangerousGoods.supplierVerified!==false||
    e.batteriesRequired?.value!==false||e.batteriesRequired.supplierVerified!==false)
  throw Error('半拉链卫衣属性与原同款供货、冻结文案或实际美国schema不符');
 const local=(field,value)=>{const p=schema.properties?.[field]?.items?.properties;if(!p?.value)throw Error('实际卫衣schema缺少 '+field);return{value,...(p.language_tag?{language_tag:d.languageTag}:{}),...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})};};
 const battery=schema.properties?.batteries_required?.items?.properties?.value;
 if(schema.properties?.batteries_required&&battery?.type!=='boolean')throw Error('实际卫衣schema的电池属性不是已核实的布尔类型');
 return {department:[local('department','Mens')],target_gender:[local('target_gender','male')],
  age_range_description:[local('age_range_description','Adult')],fit_type:[local('fit_type',e.fit.value)],
  neck:[{neck_style:[{value:'Collared Neck',language_tag:d.languageTag}],marketplace_id:d.marketplaceId}],
  supplier_declared_dg_hz_regulation:[local('supplier_declared_dg_hz_regulation','not_applicable')],
  ...(battery?{batteries_required:[local('batteries_required',false)]}:{})};
}
