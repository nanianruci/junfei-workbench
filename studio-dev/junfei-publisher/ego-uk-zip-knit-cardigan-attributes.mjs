import {boundZipKnitSource} from './ego-zip-knit-source.mjs';
export function compileUkZipKnitCardiganAttributes(input,meta,prepared){
 if(meta.product_type_name!=='SWEATER')return null;const source=boundZipKnitSource(input);if(!source)return null;
 const {facts,bound,material,supplierTitle}=source;
 if(facts.waterResistanceLevel!=='not_water_resistant'||facts.waterResistanceLevelSource?.source!=='user_configured_defaults'||!input.goods?.manufacturer)return null;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content,d=prepared?.destination;
 if(meta.country_code!=='GB'||meta.locale!=='en_GB'||!meta.hash||d?.countryCode!=='GB'||d.languageTag!=='en_GB'||schema?.$defs?.marketplace_id?.default!==d.marketplaceId)throw Error('英国拉链开衫实际schema身份不符');
 const permits=(def,value)=>!!def&&((def.type==='string'&&!def.enum)||def.enum?.includes(value)||def.anyOf?.some(branch=>permits(branch,value)));
 const attributes={},evidence={};
 for(const[key,value]of Object.entries({item_type_name:'Cardigan Sweater',manufacturer:input.goods.manufacturer,water_resistance_level:facts.waterResistanceLevel,weave_type:'Knit'})){
  const p=schema.properties?.[key]?.items?.properties;if(!permits(p?.value,value)||(p.value.maxLength&&value.length>p.value.maxLength))throw Error('英国拉链开衫目录值不在实际schema中 '+key);
  attributes[key]=[{value,...(p.language_tag?{language_tag:d.languageTag}:{}),...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})}];
  evidence[key]={source:key==='weave_type'?'source_bound_catalogue_classification':key==='water_resistance_level'?'user_configured_defaults':key==='manufacturer'?'frozen_goods':'verified_category_mapping',value:structuredClone(attributes[key]),sourceUrl:source.source,supplierSourceFactsSha256:bound.sourceFactsSha256,humanReviewed:false,supplierVerified:false,
   ...(key==='weave_type'?{inferred:true,basis:{supplierTitle,frozenBody:'Plain knit, solid color'},note:'Knit classification supported by bound supplier title and frozen construction; not a supplier 工艺/织法 field or certificate.'}:{}),
   ...(key==='water_resistance_level'?{basis:structuredClone(facts.waterResistanceLevelSource)}:{}),
   ...(key==='manufacturer'?{note:'Exact frozen manufacturer literal retained from original US input; not a verified supplier legal name.'}:{})};
 }
 const p=schema.properties?.outer?.items?.properties,v=p?.material?.items?.properties;if(!permits(v?.value,material))throw Error('英国拉链开衫外层材质不在实际schema中');
 attributes.outer=[{material:[{value:material,...(v.language_tag?{language_tag:d.languageTag}:{})}],...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})}];evidence.outer={source:'frozen_listing.Material',value:structuredClone(attributes.outer),materialPercentagesAsserted:false,supplierVerified:false,humanReviewed:false};
 return{attributes,evidence};
}
