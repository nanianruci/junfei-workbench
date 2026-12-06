// Describes a bound ordinary open-front knit garment under the actual COAT schema.
export function compileOpenFrontCoatAttributes(input,meta){
 if(meta.product_type_name!=='COAT')return null;
 const text=String(input.goods?.description||'').replace(/<br\s*\/?\s*>/gi,'\n').replace(/\r\n/g,'\n');
 const line=key=>{const a=text.split('\n').filter(x=>x.startsWith(key+':'));return a.length===1?a[0].slice(key.length+1).trim():'';};
 const facts=input.publicationFacts||{},bound=facts.boundSupplierSource,url=input.goods?.sourceUrl;
 if(!/\bcardigan\b/i.test(input.goods?.title||'')||line('Front')!=='Open, no buttons'||line('Hood')!=='None'||line('Material')!=='Acrylic knit'||line('Sleeves')!=='Long balloon sleeves'
  ||!/^https:\/\/detail\.1688\.com\/offer\/\d+\.html$/.test(url||'')||bound?.source!=='bound_supplier_source'||bound.sourceUrl!==url||!bound.retrievedAt||!(/^[a-f0-9]{64}$/).test(bound.sourceFactsSha256||'')
  ||facts.waterResistanceLevelSource?.basis?.classification!=='ordinary_apparel'||/\b(?:heated|heating|battery|batteries|electric|chemical|flammable|protective|retardant|pesticide)\b/i.test(text))return null;
 const sizeEvidence=facts.specialSizeTypeEvidence;
 if(sizeEvidence?.sourceUrl!==url||!sizeEvidence.basis?.supplierTitle?.includes('中长款'))throw Error('开襟针织外套缺少同货源明确中长款衣长依据');
 if(meta.country_code!=='US'||input.destination?.countryCode!=='US'||!meta.hash)throw Error('开襟外套与实际美国schema身份不符');
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 const lang=input.destination.languageTag,market=input.destination.marketplaceId;
 const p=key=>{const prop=schema?.properties?.[key]?.items?.properties;if(!prop)throw Error('实际schema缺少 '+key);return prop;};
 const accepts=(s,value)=>{if(!s)return false;if(s.enum&&!s.enum.includes(value))return false;if(s.anyOf&&!s.anyOf.some(x=>accepts(x,value)))return false;return (!s.type||s.type===typeof value)&&(!s.maxLength||value.length<=s.maxLength);};
 const local=(prop,value)=>{if(!accepts(prop.value,value))throw Error('原事实值不符合实际schema '+value);return {value,...(prop.language_tag?{language_tag:lang}:{})};};
 const outer=(prop,value)=>({...value,...(prop.marketplace_id?{marketplace_id:market}:{})});
 const closure=p('closure'),sleeve=p('sleeve'),style=p('style'),length=p('item_length_description'),hazard=p('supplier_declared_dg_hz_regulation');
 if(!closure.type?.items?.properties||!sleeve.type?.items?.properties||!sleeve.length_description?.items?.properties)throw Error('开襟外套嵌套schema结构变化');
 const attributes={closure:[outer(closure,{type:[local(closure.type.items.properties,'Open Front')]})],
  sleeve:[outer(sleeve,{type:[local(sleeve.type.items.properties,'Balloon Sleeve')],length_description:[local(sleeve.length_description.items.properties,'long_sleeve')]})],
  style:[outer(style,local(style,'Open-front knit cardigan'))],item_length_description:[outer(length,local(length,'Mid Length'))],
  supplier_declared_dg_hz_regulation:[outer(hazard,local(hazard,'not_applicable'))]};
 return {attributes,evidence:{version:'bound-openfront-coat-v1',source:'source_bound_ordinary_textile_classification',sourceUrl:url,supplierSourceFactsSha256:bound.sourceFactsSha256,schemaHash:meta.hash,
  facts:{closure:'frozen_listing.Front',sleeve:'frozen_listing.Sleeves',style:'frozen_listing.Front+Material',length:'bound_supplier_title.中长款',hazard:'existing_ordinary_apparel_classification'},
  materialPercentagesAsserted:false,supplierCertification:false,physicalLengthInvented:false,dangerousGoodsClassification:'not_applicable'}};
}
