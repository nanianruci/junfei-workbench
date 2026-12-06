export function compileUkOpenFrontCoatAttributes(input,meta,prepared,categoryChoice){
 const text=String(input.goods?.description||'').replace(/<br\s*\/?\s*>/gi,'\n').replace(/\r\n/g,'\n'),facts=input.publicationFacts||{},bound=facts.boundSupplierSource,url=input.goods?.sourceUrl;
 const line=key=>{const a=text.split('\n').filter(s=>s.startsWith(key+':'));return a.length===1?a[0].slice(key.length+1).trim():'';};
 if(meta.product_type_name!=='COAT'||!/^Fashion\s+Women\s+Clothing\s+Coats\s+Jackets\s*&\s*Gilets\s+Jackets$/i.test(categoryChoice?.text||'')||!(/\bcardigan\b/i).test(input.goods?.title||'')
  ||line('Front')!=='Open, no buttons'||line('Hood')!=='None'||line('Material')!=='Acrylic knit'||line('Sleeves')!=='Long balloon sleeves'
  ||bound?.source!=='bound_supplier_source'||bound.sourceUrl!==url||!bound.retrievedAt||!(/^[a-f0-9]{64}$/).test(bound.sourceFactsSha256||'')
  ||!(/^https:\/\/detail\.1688\.com\/offer\/\d+\.html$/).test(url||'')||facts.waterResistanceLevelSource?.basis?.classification!=='ordinary_apparel'
  ||facts.specialSizeTypeEvidence?.sourceUrl!==url||!facts.specialSizeTypeEvidence.basis?.supplierTitle?.includes('针织')||!input.goods.manufacturer
  ||/\b(?:heated|heating|battery|batteries|electric|chemical|flammable|protective|retardant|pesticide)\b/i.test(text))return null;
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content,d=prepared?.destination;
 if(meta.country_code!=='GB'||meta.locale!=='en_GB'||!meta.hash||d?.countryCode!=='GB'||d.languageTag!=='en_GB'||schema?.$defs?.marketplace_id?.default!==d.marketplaceId)throw Error('英国开襟外套schema站点或语言不符');
 const permits=(def,value)=>!!def&&(!def.enum||def.enum.includes(value))&&(!def.anyOf||def.anyOf.some(b=>permits(b,value)))&&(!def.type||def.type===typeof value)&&(!def.maxLength||value.length<=def.maxLength);
 const attributes={},evidence={};
 for(const [key,value]of Object.entries({item_type_name:'Knit Cardigan',manufacturer:input.goods.manufacturer,weave_type:'Knit'})){
  const p=schema.properties?.[key]?.items?.properties;if(!permits(p?.value,value))throw Error('英国开襟外套原事实不符合schema '+key);
  attributes[key]=[{value,...(p.language_tag?{language_tag:d.languageTag}:{}),...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})}];
  evidence[key]={source:key==='manufacturer'?'frozen_goods':key==='weave_type'?'inferred_workbench_classification':'source_bound_garment_description',sourceUrl:url,supplierSourceFactsSha256:bound.sourceFactsSha256,
   basis:key==='weave_type'?'frozen_listing.Material: Acrylic knit; bound supplier title includes 针织':key==='manufacturer'?'frozen_goods.manufacturer':'frozen_listing.Front+Material+actual_GB_COAT_category',humanReviewed:false,supplierCertification:false};
 }
 const p=schema.properties?.outer?.items?.properties,m=p?.material?.items?.properties;
 if(!permits(m?.value,line('Material')))throw Error('英国开襟外套实际外层材质字段不支持原文');
 attributes.outer=[{material:[{value:line('Material'),...(m.language_tag?{language_tag:d.languageTag}:{})}],...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})}];
 evidence.outer={source:'frozen_listing.Material',sourceUrl:url,materialPercentagesAsserted:false,humanReviewed:false};return {attributes,evidence};
}
