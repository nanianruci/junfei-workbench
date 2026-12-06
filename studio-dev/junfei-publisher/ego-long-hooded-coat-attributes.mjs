// Catalogue mapping of the original source-bound long coat, before any Save.
export function longHoodedCoatAttributes(input,meta){
 const e=input.usPreparation?.coatFacts;
 if(e?.source!=='bound_supplier_long_hooded_coat')return null;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 const facts=input.publicationFacts||{},bound=facts.boundSupplierSource||{},d=input.destination;
 const text=String(input.goods.description).replace(/<br\s*\/?\s*>/gi,'\n');
 const line=label=>{const rows=text.split('\n').filter(s=>s.startsWith(label+':'));return rows.length===1?rows[0].slice(label.length+1).trim():'';};
 const expectedStyle='Long hooded coat with drawstrings, a full-length front zipper, side-seam inset pockets, gray pile lining, narrow plain sleeve ends and no belt. Relaxed fit for adult men.';
 const expectedRows=[['S','82','108','48','63'],['M','84','114','49','64'],['L','86','120','50','65'],['XL','88','126','51','66'],['XXL','90','132','52','67']];
 if(meta.product_type_name!=='COAT'||e.productId!==input.productId||e.sourceUrl!==input.goods.sourceUrl||e.humanReviewed!==false||
    bound.source!=='bound_supplier_source'||bound.sourceUrl!==e.sourceUrl||bound.sourceFactsSha256!==e.sourceFactsSha256||
    !/^[a-f0-9]{64}$/.test(e.sourceFactsSha256||'')||bound.retrievedAt!==e.observedAt||
    e.supplierAttributes?.['门襟']!=='拉链'||e.supplierAttributes?.['是否连帽']!=='连帽'||
    e.supplierAttributes?.['衣长']!=='长款(80cm＜衣长≤100cm)'||e.supplierAttributes?.['版型']!=='宽松型'||
    e.supplierAttributes?.['材质成分']!=='聚酯纤维（涤纶）:100%'||e.supplierAttributes?.['里料成分']!=='聚酯纤维（涤纶）'||e.supplierAttributes?.['里料成分含量']!=='100（%）'||
    line('Material')!=='100% Polyester; lining 100% Polyester'||line('Style')!==expectedStyle||e.frozenStyle!==expectedStyle||
    e.style!=='Long hooded faux suede coat'||e.styleSource!=='frozen_listing'||
    !input.goods.title.startsWith("Men's Long Hooded Faux Suede Coat")||
    e.wearer?.department!=='Mens'||e.wearer.gender!=='male'||e.wearer.ageRange!=='Adult'||
    e.wearer.basis!=='same_supplier_mens_title_and_frozen_adult_men'||
    e.sleeve?.type!=='Long Sleeve'||e.sleeve.length!=='long_sleeve'||e.sleeve.source!=='inferred_workbench_classification'||e.sleeve.supplierVerified!==false||
    e.sleeve.basis!=='same_source_adult_mens_coat_sleeve_measurements_63_to_67_cm_and_frozen_plain_sleeve_ends'||
    !/^[a-f0-9]{64}$/.test(e.sleeve.sizeChartSha256||'')||JSON.stringify(e.sleeve.rows)!==JSON.stringify(expectedRows)||
    expectedRows.some(row=>!line('Garment measurements').includes(row.join(' / ')))||
    JSON.stringify([...new Set(input.goodsItems.map(v=>v.size))].sort())!==JSON.stringify(['L','M','S','XL','XXL'])||
    facts.waterResistanceLevelSource?.basis?.classification!=='ordinary_apparel'||e.dangerousGoods?.value!=='not_applicable'||
    e.dangerousGoods.source!=='inferred_workbench_classification'||e.dangerousGoods.supplierVerified!==false||e.dangerousGoods.basis!=='ordinary_apparel_100_percent_polyester')
  throw Error('长款男士外套的原货源、冻结文案或实测尺码依据变化');
 const permits=(p,value)=>(p?.enum??p?.anyOf?.flatMap(b=>b.enum??[])??[]).includes(value);
 const local=(field,value)=>{const p=schema.properties?.[field]?.items?.properties;if(!p?.marketplace_id||!p.value)throw Error('真实COAT schema缺少 '+field);const v=p.value;
  if(!permits(v,value)&&!(v.type==='string'&&!v.enum&&!v.anyOf))throw Error('真实COAT schema不支持 '+field);
  if(typeof value==='string'&&(value.length<(v.minLength??0)||value.length>(v.maxLength??Infinity)))throw Error('真实COAT schema属性长度不符 '+field);
  return{value,...(p.language_tag?{language_tag:d.languageTag}:{}),marketplace_id:d.marketplaceId};};
 const closure=schema.properties?.closure?.items?.properties,sleeve=schema.properties?.sleeve?.items?.properties;
 const sleeveType=sleeve?.type?.items?.properties?.value;
 const freeSleeve=sleeveType?.type==='string'&&!sleeveType.enum&&sleeveType.anyOf?.some(b=>b.type==='string'&&!b.enum)&&
  sleeve.type.examples?.some(v=>v.includes('Long Sleeve'));
 if(!closure?.marketplace_id||!closure.type?.items?.properties?.language_tag||!permits(closure.type.items.properties.value,'Zipper')||
    !sleeve?.marketplace_id||!sleeve.type?.items?.properties?.language_tag||(!permits(sleeveType,'Long Sleeve')&&!freeSleeve)||
    !permits(sleeve.length_description?.items?.properties?.value,'long_sleeve'))throw Error('真实COAT schema缺少拉链或长袖映射');
 return{closure:[{type:[{value:'Zipper',language_tag:d.languageTag}],marketplace_id:d.marketplaceId}],
  sleeve:[{type:[{value:'Long Sleeve',language_tag:d.languageTag}],length_description:[{value:'long_sleeve'}],marketplace_id:d.marketplaceId}],
  department:[local('department','Mens')],target_gender:[local('target_gender','male')],age_range_description:[local('age_range_description','Adult')],
  style:[local('style',e.style)],item_length_description:[local('item_length_description','Long Length')],
  supplier_declared_dg_hz_regulation:[local('supplier_declared_dg_hz_regulation','not_applicable')]};
}
