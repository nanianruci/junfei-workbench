import {compileUkOpenFrontCoatAttributes} from './ego-uk-openfront-coat-attributes.mjs';
import {supplementUkLongHoodedCoat} from './ego-uk-long-hooded-coat-attributes.mjs';

export function isBoundUkReversibleJacket(input,meta,target,categoryChoice){
 const facts=input.usPreparation?.sweatshirtFacts;
 const description=String(input.goods?.description||'').replace(/<br\s*\/?\s*>/gi,'\n');
 return meta.product_type_name==='COAT'&&meta.country_code==='GB'&&meta.locale==='en_GB'&&Boolean(meta.hash)&&
  target?.countryCode==='GB'&&target.languageTag==='en_GB'&&
  categoryChoice?.text==='Fashion Women Clothing Coats Jackets & Gilets Jackets'&&
  target.categoryHints?.path===categoryChoice.text&&facts?.source==='bound_supplier_reversible_hooded_zip'&&
  facts.productId===input.productId&&facts.sourceUrl===input.goods?.sourceUrl&&Boolean(facts.archiveTextSha256)&&
  input.publicationFacts?.supplierModelNumber===facts.supplierModel&&facts.neck?.value==='Hooded Neck'&&
  facts.style?.closure==='拉链'&&/^Style: Reversible, hooded, mid-length jacket\r?$/m.test(description)&&
  /^Closure: Front zipper\r?$/m.test(description)&&/^Material: Polyester\r?$/m.test(description);
}

export function mapUkReversibleJacketNeck(attributes,input,meta,prepared,categoryChoice){
 const neck=attributes.neck,target=prepared.destination;
 if(!neck||!isBoundUkReversibleJacket(input,meta,target,categoryChoice))return attributes;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 const value=schema.properties?.collar_style?.items?.properties?.value;
 if(schema.properties.neck||attributes.collar_style||schema.$defs?.marketplace_id?.default!==target.marketplaceId||
    !value?.anyOf?.some(option=>option.type==='string'&&!option.enum)||
    neck.length!==1||neck[0].marketplace_id!==input.destination.marketplaceId||
    neck[0].neck_style?.length!==1||neck[0].neck_style[0].value!=='Hooded Neck'||
    neck[0].neck_style[0].language_tag!==input.destination.languageTag)return attributes;
 const {neck:sourceNeck,...mapped}=attributes;
 mapped.collar_style=[{value:'Hooded',language_tag:sourceNeck[0].neck_style[0].language_tag,marketplace_id:sourceNeck[0].marketplace_id}];
 return mapped;
}

// Source-backed coat fields and an explicitly frozen seller catalogue setting.
export function supplementUkCoat(attributes,input,meta,prepared,categoryChoice){
 const result=structuredClone(attributes),evidence={},target=prepared?.destination;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 if(meta.product_type_name!=='COAT'||meta.country_code!=='GB'||meta.locale!=='en_GB'||!meta.hash||
    target?.countryCode!=='GB'||target.languageTag!=='en_GB'||schema?.$defs?.marketplace_id?.default!==target.marketplaceId)return{attributes:result,evidence};
 const knit=compileUkOpenFrontCoatAttributes(input,meta,prepared,categoryChoice);
 if(knit){for(const [key,value]of Object.entries(knit.attributes))if(!Object.hasOwn(result,key)){result[key]=value;evidence[key]=knit.evidence[key];}return {attributes:result,evidence};}
 const long=supplementUkLongHoodedCoat(result,input,meta,prepared,categoryChoice);if(long)return long;
 const bound=input.publicationFacts?.boundSupplierSource;
 const ordinary=bound?.source==='bound_supplier_source'&&bound.sourceUrl===input.goods?.sourceUrl&&
  /^[a-f0-9]{64}$/.test(bound.sourceFactsSha256||'')&&
  /^Fashion (?:Men|Women) Clothing Coats Jackets & Gilets (?:Coats|Jackets)$/.test(categoryChoice?.text||'');
 if(ordinary){
  const props=schema.properties,description=String(input.goods.description).replace(/<br\s*\/?\s*>/gi,'\n');
  const lines=description.split(/\r?\n/),line=label=>{const rows=lines.filter(v=>v.startsWith(label+':'));return rows.length===1?rows[0].slice(label.length+1).trim():'';};
  const outer=line('Outer fabric')||line('Material'),loc=value=>({value,language_tag:target.languageTag,marketplace_id:target.marketplaceId});
  const attrs={item_type_name:[loc(categoryChoice.text.endsWith(' Coats')?'Coat':'Jacket')]};
  if(input.goods.manufacturer)attrs.manufacturer=[loc(input.goods.manufacturer)];
  if(outer)attrs.outer=[{material:[{value:/\bcorduroy\b/i.test(outer)?'Corduroy':outer,language_tag:target.languageTag}],marketplace_id:target.marketplaceId}];
  const water=input.ukPreparation?.waterResistanceLevel||input.publicationFacts?.waterResistanceLevel;
  if(water)attrs.water_resistance_level=[{value:water,marketplace_id:target.marketplaceId}];
  const choice=input.ukPreparation?.coatWeave,definition=props.weave_type?.items?.properties?.value;
  const values=definition?.enum??definition?.anyOf?.flatMap(v=>v.enum??[])??[];
  if(choice?.source==='user_configured_defaults'&&choice.productId===input.productId&&choice.supplierVerified===false&&
     choice.scope==='missing_catalogue_attribute_only'&&choice.schemaHash===meta.hash&&choice.configuredAt&&choice.instruction&&values.includes(choice.value))attrs.weave_type=[loc(choice.value)];
  for(const [key,value]of Object.entries(attrs))if(!Object.hasOwn(result,key)&&props[key]){
   result[key]=value;evidence[key]=key==='weave_type'?structuredClone(choice):{
    source:key==='item_type_name'?'verified_category_mapping':key==='water_resistance_level'?'frozen_uk_catalogue_setting':'frozen_original_product_facts',
    value:structuredClone(value),humanReviewed:false,...(key==='outer'?{sourceField:line('Outer fabric')?'goods.description.Outer fabric':'goods.description.Material',sourceValue:outer}:{})};
  }
  return{attributes:result,evidence};
 }
 if(isBoundUkReversibleJacket(input,meta,target,categoryChoice)){
  const props=schema.properties,loc=value=>({value,language_tag:target.languageTag,marketplace_id:target.marketplaceId});
  const attrs={item_type_name:[loc('Reversible Hooded Jacket')],
   closure:[{type:[{value:'Zipper',language_tag:target.languageTag}],marketplace_id:target.marketplaceId}],
   outer:[{material:[{value:'Synthetic',language_tag:target.languageTag}],marketplace_id:target.marketplaceId}]};
  if(input.goods.manufacturer)attrs.manufacturer=[loc(input.goods.manufacturer)];
  if(input.publicationFacts.waterResistanceLevel==='not_water_resistant'&&
     input.publicationFacts.waterResistanceLevelSource?.basis?.classification==='ordinary_apparel')
   attrs.water_resistance_level=[{value:'not_water_resistant',marketplace_id:target.marketplaceId}];
  const choice=input.ukPreparation?.coatWeave;
  const values=props.weave_type?.items?.properties?.value;
  const acceptedValues=values?.enum??values?.anyOf?.flatMap(option=>option.enum??[])??[];
  if(!input.publicationFacts.weaveTypeEvidence&&choice?.source==='user_configured_defaults'&&
     choice.productId===input.productId&&choice.supplierVerified===false&&choice.scope==='missing_catalogue_attribute_only'&&
     choice.schemaHash===meta.hash&&choice.configuredAt&&choice.instruction&&acceptedValues.includes(choice.value))
   attrs.weave_type=[loc(choice.value)];
  if(result.collar_style?.[0]?.value==='Hooded')evidence.collar_style={source:'mapped_supplier_hooded_neck',value:structuredClone(result.collar_style)};
  for(const [key,value]of Object.entries(attrs))if(!Object.hasOwn(result,key)&&props[key]){
   result[key]=value;
   if(key==='weave_type'){evidence[key]=structuredClone(choice);continue;}
   const basis=key==='water_resistance_level'?input.publicationFacts.waterResistanceLevelSource:
    {source:key==='manufacturer'?'frozen_seller_catalogue':'bound_supplier_reversible_hooded_zip'};
   evidence[key]={...structuredClone(basis),value:structuredClone(value)};
  }
  return{attributes:result,evidence};
 }
 const facts=input.usPreparation?.coatFacts,choice=input.ukPreparation?.coatWeave;
 const description=String(input.goods?.description||'').replace(/<br\s*\/?\s*>/gi,'\n');
 const material=[...description.matchAll(/^Material:[ \t]*([^\r\n]+)$/gm)];
 const norm=v=>String(v||'').toLowerCase().replace(/[^a-z]/g,'');
 const path='Fashion Women Clothing Coats Jackets & Gilets Jackets';
 if(facts?.source!=='bound_supplier_catalogue_observation'||facts.productId!==input.productId||facts.sourceUrl!==input.goods?.sourceUrl||
    !facts.observation?.sha256||material.length!==1||material[0][1].trim().toLowerCase()!=='100% polyester'||
    !input.goods.manufacturer||norm(categoryChoice?.text)!==norm(path)||norm(target.categoryHints?.path)!==norm(path))return{attributes:result,evidence};
 const props=schema.properties,loc=value=>({value,language_tag:target.languageTag,marketplace_id:target.marketplaceId});
 const attrs={item_type_name:[loc('Fleece Jacket')],manufacturer:[loc(input.goods.manufacturer)],
  outer:[{material:[{value:material[0][1].trim(),language_tag:target.languageTag}],marketplace_id:target.marketplaceId}]};
 const values=props?.weave_type?.items?.properties?.value, enums=values?.enum??values?.anyOf?.flatMap(v=>v.enum??[])??[];
 if(choice?.source==='user_configured_defaults'&&choice.productId===input.productId&&choice.supplierVerified===false&&
    choice.scope==='missing_catalogue_attribute_only'&&choice.value==='Plain'&&choice.schemaHash===meta.hash&&
    typeof choice.instruction==='string'&&choice.instruction.trim()&&choice.configuredAt&&enums.includes(choice.value))attrs.weave_type=[loc(choice.value)];
 for(const [key,value]of Object.entries(attrs))if(!Object.hasOwn(result,key)&&props?.[key]){
  result[key]=value;evidence[key]=key==='weave_type'?structuredClone(choice):{
   source:key==='item_type_name'?'verified_category_mapping':'frozen_original_product_facts',value:structuredClone(value),humanReviewed:false};
 }
 return{attributes:result,evidence};
}
