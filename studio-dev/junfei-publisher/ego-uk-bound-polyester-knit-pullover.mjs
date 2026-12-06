// Required GB catalogue fields from the frozen own knit-pullover facts.
// Synthetic/Knit are catalogue classifications, never a factory certificate.
export function ukBoundPolyesterKnitPullover(input,meta,target,category){
 const text=String(input.goods?.description??'').replace(/<br\s*\/?\s*>/gi,'\n'),lines=text.split(/\r?\n/),title=String(input.goods?.title??'');
 const line=name=>{const rows=lines.filter(x=>x.startsWith(name+':'));return rows.length===1?rows[0].slice(name.length+1).trim():'';};
 const pkg=lines.filter(x=>/^\d+ Pcs x /i.test(x));
 if(meta.product_type_name!=='SWEATER'||!/\bwomen(?:['’]s|s)?\b/i.test(title)||!/\bwomen(?:['’]s|s)?\b/i.test(lines[0]??'')||
    !/^100% polyester$/i.test(line('Material'))||!/\bpullover\b/i.test(line('Style'))||pkg.length!==1||!/\bknit(?:ted)? pullover\b/i.test(pkg[0]))return null;
 const f=input.publicationFacts??{},b=f.boundSupplierSource,m=f.supplierModelNumberEvidence,s=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 if(meta.country_code!=='GB'||meta.locale!=='en_GB'||!meta.hash||target?.countryCode!=='GB'||target.languageTag!=='en_GB'||
    s?.$defs?.marketplace_id?.default!==target.marketplaceId||b?.source!=='bound_supplier_source'||b.sourceUrl!==input.goods.sourceUrl||
    !/^[a-f0-9]{64}$/.test(b.sourceFactsSha256??'')||!b.retrievedAt||!/^https:\/\/detail\.1688\.com\/offer\/\d+\.html$/.test(b.sourceUrl??'')||
    m?.source!=='supplier_attribute'||m.sourceUrl!==b.sourceUrl||m.value!==f.supplierModelNumber||!m.value||
    !input.goods.manufacturer||f.waterResistanceLevel!=='not_water_resistant'||f.waterResistanceLevelSource?.source!=='user_configured_defaults'||
    f.waterResistanceLevelSource?.basis?.classification!=='ordinary_apparel'||
    !/^Fashion Women Clothing /.test(category?.text??'')||!/ Jumpers$/.test(category.text)||/\bMaternity\b/.test(category.text)||
    /\b(?:girl|girls|kid|kids|child|children|infant|toddler|youth|electric|electrical|battery|batteries|heated)\b|电池|电加热|电热/i.test(title+' '+text))
  throw Error('英国普通女装聚酯针织套头衫的原冻结事实、实际类目/GB schema或经营默认不符');
 const props=s.properties,def=field=>props?.[field]?.items?.properties?.value;
 const includes=(d,v)=>(d?.enum??d?.anyOf?.flatMap(x=>x.enum??[])??[]).includes(v);
 const weave=def('weave_type'),outer=props?.outer?.items?.properties?.material?.items?.properties?.value,manufacturer=def('manufacturer');
 const freeString=d=>d?.type==='string'&&!['enum','const','pattern','format'].some(k=>Object.hasOwn(d,k))&&
  (!d.anyOf||d.anyOf.some(x=>x.type==='string'&&!['enum','const','pattern','format'].some(k=>Object.hasOwn(x,k))));
 if(!includes(def('item_type_name'),'Pullover Sweater')||!includes(outer,'Synthetic')||!includes(def('water_resistance_level'),f.waterResistanceLevel)||
    !(includes(weave,'Knit')||freeString(weave))||!freeString(manufacturer)||input.goods.manufacturer.length>(manufacturer.maxLength??10000))
  throw Error('实际英国SWEATER schema不支持原冻结目录字段，不能猜值或跳过检查');
 const loc=value=>({value,language_tag:target.languageTag,marketplace_id:target.marketplaceId});
 const attributes={item_type_name:[loc('Pullover Sweater')],manufacturer:[loc(input.goods.manufacturer)],
  outer:[{material:[{value:'Synthetic',language_tag:target.languageTag}],marketplace_id:target.marketplaceId}],
  water_resistance_level:[{value:f.waterResistanceLevel,marketplace_id:target.marketplaceId}],weave_type:[loc('Knit')]};
 const evidence=Object.fromEntries(Object.entries(attributes).map(([key,value])=>[key,{source:'bound_frozen_own_polyester_knit_pullover',value:structuredClone(value),
  sourceURL:b.sourceUrl,sourceFactsSHA256:b.sourceFactsSha256,supplierModel:f.supplierModelNumber,schemaHash:meta.hash,
  basis:{material:line('Material'),style:line('Style'),packageLine:pkg[0],configuredManufacturer:input.goods.manufacturer,actualCategory:category.text},
  supplierVerified:false,humanReviewed:false,...(key==='water_resistance_level'?{basisSource:structuredClone(f.waterResistanceLevelSource)}:{}),
  note:key==='weave_type'?'Knit catalogue classification from explicit frozen own knit-pullover package line; not supplier manufacturing certification.':key==='outer'?'Synthetic catalogue class from frozen100%Polyester; original percentages unchanged.':'Existing frozen own-product fact or user-configured catalogue value.'}]));
 return{attributes,evidence};
}
