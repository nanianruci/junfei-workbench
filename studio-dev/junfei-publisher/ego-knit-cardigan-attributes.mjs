import {compileZipKnitCardiganAttributes} from './ego-zip-knit-cardigan-attributes.mjs';
import {compileOpenFrontCoatAttributes} from './ego-openfront-coat-attributes.mjs';
// Source-bound ordinary knitwear classification. Never a supplier certificate.
export function compileKnitCardiganAttributes(input,meta){
 if(meta.product_type_name==='COAT')return compileOpenFrontCoatAttributes(input,meta);
 if(meta.product_type_name!=='SWEATER')return null;
 const zip=compileZipKnitCardiganAttributes(input,meta);if(zip)return zip;
 const description=String(input.goods?.description||'').replace(/<br\s*\/?\s*>/gi,'\n').replace(/\r\n/g,'\n');
 const line=label=>{const rows=description.split('\n').filter(s=>s.startsWith(label+':'));return rows.length===1?rows[0].slice(label.length+1).trim():'';};
 const literalStyle=line('Style'),fabric=line('Material'),facts=input.publicationFacts||{},model=facts.supplierModelNumberEvidence;
 const bound=facts.boundSupplierSource;
 const openFront=!literalStyle&&line('Front')==='Open, no buttons'&&line('Hood')==='None'&&bound?.source==='bound_supplier_source'&&bound.sourceUrl===input.goods?.sourceUrl&&!!bound.retrievedAt&&/^[a-f0-9]{64}$/.test(bound.sourceFactsSha256||'');
 const style=openFront?'Open-front knit cardigan':literalStyle;
 const supplierBound=openFront||(model?.source==='supplier_attribute'&&model.sourceUrl===input.goods?.sourceUrl&&!!facts.supplierModelNumber&&model.value===facts.supplierModelNumber);
 if(!/\bcardigan\b/i.test(input.goods?.title||'')||!(/^(Hooded button-front knit cardigan|Open-front knit cardigan)$/i.test(style))||!/^Acrylic knit$/i.test(fabric)||
    !/^https:\/\/detail\.1688\.com\/offer\/\d+\.html$/.test(input.goods?.sourceUrl||'')||!supplierBound||
    facts.waterResistanceLevelSource?.basis?.classification!=='ordinary_apparel'||
    /\b(?:heated|heating|battery|batteries|electric|chemical|flammable|protective|retardant|pesticide)\b/i.test(description))return null;
 if(meta.country_code!=='US'||input.destination?.countryCode!=='US'||!meta.hash)throw Error('开衫属性与实际美国schema身份不符');
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 const values={style,supplier_declared_dg_hz_regulation:'not_applicable'},attributes={};
 for(const [key,value]of Object.entries(values)){
  const p=schema?.properties?.[key]?.items?.properties,v=p?.value;
  if(!v||(v.enum&&!v.enum.includes(value))||(v.maxLength&&value.length>v.maxLength))throw Error('开衫目录值不在实际schema中 '+key);
  attributes[key]=[{value,...(p.language_tag?{language_tag:input.destination.languageTag}:{}),...(p.marketplace_id?{marketplace_id:input.destination.marketplaceId}:{})}];
 }
 return{attributes,evidence:{source:'source_bound_ordinary_textile_classification',sourceUrl:input.goods.sourceUrl,
  ...(facts.supplierModelNumber?{supplierModelNumber:facts.supplierModelNumber}:{}),...(openFront?{supplierSourceFactsSha256:bound.sourceFactsSha256}:{}),schemaHash:meta.hash,styleSource:openFront?'frozen_listing.Front+Hood':'frozen_listing.Style',fabricSource:'frozen_listing.Material',
  materialPercentagesAsserted:false,supplierCertification:false,dangerousGoodsClassification:'not_applicable',
  basis:openFront?'Source-bound open-front acrylic-knit cardigan; source identity does not require a manufacturer model number. Existing ordinary-apparel classification retained; no supplier certification asserted.':'Source-bound hooded button-front acrylic-knit cardigan, already classified ordinary apparel. No special hazard or powered function in the frozen facts.'}};
}
