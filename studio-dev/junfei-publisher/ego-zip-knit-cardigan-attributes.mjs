import {boundZipKnitSource} from './ego-zip-knit-source.mjs';
// Infer a catalogue design/classification from frozen, bound ordinary knitwear.
// This never supplies material percentages or a supplier safety certificate.
export function compileZipKnitCardiganAttributes(input,meta){
 if(meta.product_type_name!=='SWEATER')return null;
 const binding=boundZipKnitSource(input);if(!binding)return null;const {source,bound}=binding;
 if(meta.country_code!=='US'||input.destination?.countryCode!=='US'||!meta.hash)throw Error('拉链开衫与实际美国schema身份不符');
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content,attributes={};
 for(const[key,value]of Object.entries({style:'Zip-front knit cardigan',supplier_declared_dg_hz_regulation:'not_applicable'})){
  const p=schema?.properties?.[key]?.items?.properties,v=p?.value;
  if(!v||(v.enum&&!v.enum.includes(value))||(v.maxLength&&value.length>v.maxLength))throw Error('拉链开衫目录值不在实际schema中 '+key);
  attributes[key]=[{value,...(p.language_tag?{language_tag:input.destination.languageTag}:{}),...(p.marketplace_id?{marketplace_id:input.destination.marketplaceId}:{})}];
 }
 return{attributes,evidence:{source:'source_bound_ordinary_textile_classification',version:'bound-zip-knit-cardigan-v1',sourceUrl:source,supplierSourceFactsSha256:bound.sourceFactsSha256,schemaHash:meta.hash,styleSource:'frozen_listing.heading+Closure+Body; bound_supplier_title',fabricSource:'frozen_listing.Material',materialPercentagesAsserted:false,supplierCertification:false,supplierVerified:false,inferred:true,dangerousGoodsClassification:'not_applicable',basis:'Bound ordinary acrylic-blend zip-front knit cardigan; no powered, chemical or protective function in frozen facts. Catalogue classification only, not supplier declaration, testing or certification.'}};
}
