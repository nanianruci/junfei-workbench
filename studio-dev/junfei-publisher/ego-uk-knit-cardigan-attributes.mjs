import {compileUkZipKnitCardiganAttributes} from './ego-uk-zip-knit-cardigan-attributes.mjs';
// Extend the existing UK compiler with frozen construction and supplier weave.
export function compileUkKnitCardiganAttributes(input,meta,prepared){
 if(meta.product_type_name!=='SWEATER')return null;
 const zip=compileUkZipKnitCardiganAttributes(input,meta,prepared);if(zip)return zip;
 const description=String(input.goods?.description||'').replace(/<br\s*\/?\s*>/gi,'\n').replace(/\r\n/g,'\n');
 const line=label=>{const rows=description.split('\n').filter(s=>s.startsWith(label+':'));return rows.length===1?rows[0].slice(label.length+1).trim():'';};
 const facts=input.publicationFacts||{},model=facts.supplierModelNumberEvidence,weave=facts.weaveTypeEvidence;
 if(!/\bcardigan\b/i.test(input.goods?.title||'')||!/^Hooded button-front knit cardigan$/i.test(line('Style'))||!/^Acrylic knit$/i.test(line('Material'))||
    !/^https:\/\/detail\.1688\.com\/offer\/\d+\.html$/.test(input.goods?.sourceUrl||'')||model?.source!=='supplier_attribute'||model.sourceUrl!==input.goods.sourceUrl||!facts.supplierModelNumber||model.value!==facts.supplierModelNumber||
    weave?.source!=='supplier_attribute'||weave.sourceUrl!==input.goods.sourceUrl||weave.sourceValue!=='针织'||weave.value!=='Knit'||!['工艺','织法'].includes(weave.field)||
    facts.waterResistanceLevel!=='not_water_resistant'||facts.waterResistanceLevelSource?.source!=='user_configured_defaults'||facts.waterResistanceLevelSource?.basis?.classification!=='ordinary_apparel'||!input.goods.manufacturer||
    /\b(?:heated|heating|battery|batteries|electric|chemical|flammable|protective|retardant|pesticide)\b/i.test(description))return null;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content,d=prepared?.destination;
 if(meta.country_code!=='GB'||meta.locale!=='en_GB'||!meta.hash||d?.countryCode!=='GB'||d.languageTag!=='en_GB'||schema?.$defs?.marketplace_id?.default!==d.marketplaceId)throw Error('英国开衫实际schema身份不符');
 const permits=(def,value)=>!!def&&((def.type==='string'&&!def.enum)||def.enum?.includes(value)||def.anyOf?.some(branch=>permits(branch,value)));
 const attributes={},evidence={};
 for(const[key,value]of Object.entries({item_type_name:'Cardigan Sweater',manufacturer:input.goods.manufacturer,water_resistance_level:facts.waterResistanceLevel,weave_type:weave.value})){
  const p=schema.properties?.[key]?.items?.properties;if(!permits(p?.value,value)||(p.value.maxLength&&value.length>p.value.maxLength))throw Error('英国开衫目录值不在实际schema中 '+key);
  attributes[key]=[{value,...(p.language_tag?{language_tag:d.languageTag}:{}),...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})}];
  evidence[key]={source:key==='weave_type'?'supplier_attribute':key==='water_resistance_level'?'user_configured_defaults':key==='manufacturer'?'frozen_goods':'verified_category_mapping',value:structuredClone(attributes[key]),humanReviewed:false,
    sourceUrl:input.goods.sourceUrl,...(key==='weave_type'?{basis:structuredClone(weave)}:{}),...(key==='water_resistance_level'?{basis:structuredClone(facts.waterResistanceLevelSource)}:{})};
 }
 const p=schema.properties?.outer?.items?.properties,material=p?.material?.items?.properties;
 if(!permits(material?.value,line('Material')))throw Error('英国开衫外层材质不在实际schema中');
 attributes.outer=[{material:[{value:line('Material'),...(material.language_tag?{language_tag:d.languageTag}:{})}],...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})}];
 evidence.outer={source:'frozen_listing.Material',value:structuredClone(attributes.outer),materialPercentagesAsserted:false,humanReviewed:false};
 return{attributes,evidence};
}
