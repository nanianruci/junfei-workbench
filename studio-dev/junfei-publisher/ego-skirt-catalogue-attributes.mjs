// Bound supplier facts only. An unspecified closure is never guessed as Pull On.
import {createHash}from'node:crypto';
const openString=d=>d?.type==='string'&&!d.enum&&!Object.hasOwn(d,'const')&&!d.pattern&&!d.format;
const permits=(d,v)=>d?.enum?.includes(v)||(!d?.enum&&(openString(d)&&!d.anyOf||d?.anyOf?.some(b=>openString(b)||b.enum?.includes(v))));
export function compileBoundSkirtCatalogueAttributes(input,meta){
 const e=input.usPreparation?.skirtFacts;if(!['bound-skirt-catalogue-v2','bound-skirt-catalogue-v3'].includes(e?.version))return null;
 const visible=e.version==='bound-skirt-catalogue-v3';
 const f=input.publicationFacts||{},schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content,market=input.destination.marketplaceId,lang=input.destination.languageTag;
 if(meta.product_type_name!=='SKIRT'||meta.country_code!=='US'||input.marketplace!=='US'||e.source!==(visible?'bound_supplier_and_listing_catalogue_facts':'bound_supplier_catalogue_facts')||e.humanReviewed!==false||!e.retrievedAt||e.sourceUrl!==input.goods.sourceUrl||e.sourceUrl!==f.supplierModelNumberEvidence?.sourceUrl||e.supplierModelNumber!==f.supplierModelNumber||e.sourceFactsSha256!==f.boundSupplierSource?.sourceFactsSha256)throw Error('裙装属性缺少同款冻结货源绑定');
 const rise={'高腰':'High Rise','中腰':'Mid Rise','低腰':'Low Rise'};
 if(visible){
  const description=input.goods.description;
  if(e.rise?.source!=='frozen_listing_supported_by_source_photos'||e.rise.value!=='High Rise'||e.rise.supplierVerified!==false||e.rise.sourceText!==description||e.rise.originalListingSha256!==createHash('sha256').update(description).digest('hex')||!/^Style:\s*High-waist A-line midi\s*$/im.test(description)||e.pattern?.path!=='sourceImport.supplier.attributes.流行元素'||e.pattern.sourceValue!=='纯色'||e.pattern.value!=='Solid'||e.style?.sourceValue!=='优雅风'||e.style.value!=='Elegant'||e.style.path!=='sourceImport.supplier.attributes.风格'||e.length?.value!=='Midi'||e.length.sourceText!==description||!e.length.supplierTitle?.includes('长款')||!e.length.supplierTitle?.includes('A字'))throw Error('仿皮裙属性与冻结原文案及实际供货字段不符');
 }else if(e.rise?.path!=='sourceImport.supplier.title'||rise[e.rise.sourceValue]!==e.rise.value||!e.rise.sourceText?.includes(e.rise.sourceValue)||Object.keys(rise).filter(k=>e.rise.sourceText.includes(k)).length!==1||e.pattern?.path!=='sourceImport.supplier.attributes.图案'||e.pattern.sourceValue!=='格纹'||e.pattern.value!=='Plaid'||e.style?.sourceValue!=='复古风'||e.style.value!=='Vintage'||e.style.path!=='sourceImport.supplier.attributes.风格'||e.length?.value!=='Midi'||!e.length.sourceText?.includes('中长'))throw Error('裙长、风格、腰型或图案映射与原始观察不符');
 const localized=(key,value)=>{const p=schema.properties?.[key]?.items?.properties,d=p?.value;if(!d||!permits(d,value)||d.maxLength&&value.length>d.maxLength)throw Error('已观察属性不受实际裙装schema支持 '+key);return[{value,...(p.language_tag?{language_tag:lang}:{}),...(p.marketplace_id?{marketplace_id:market}:{})}];};
 const nested=(key,part,value)=>{const p=schema.properties?.[key]?.items?.properties,d=p?.[part]?.items?.properties?.value;if(!d||!permits(d,value)||d.maxLength&&value.length>d.maxLength)throw Error('裙装闭合或腰型值不受真实schema支持 '+key);return[{[part]:[{value,language_tag:lang}],marketplace_id:market}];};
 if(e.closure?.value!=='Not specified'||e.closure.source!=='not_provided_in_bound_supplier_source'||e.closure.supplierVerified!==false||e.closure.physicalMechanismClaimed!==false)throw Error('未知闭合方式不得猜为拉链、套穿或钮扣');
 const closure=schema.properties?.closure?.items?.properties?.type?.items?.properties?.value;
 if(!(openString(closure)&&!closure.anyOf||closure?.anyOf?.some(openString)))throw Error('本类目没有允许未知文字的闭合字段，需补真实资料');
 if(e.dangerousGoods?.value!=='not_applicable'||e.dangerousGoods.source!=='ordinary_textile_seller_declaration'||e.dangerousGoods.supplierVerified!==false||f.waterResistanceLevelSource?.basis?.classification!=='ordinary_apparel'||/电热|电池|化学|防护|battery|heated|chemical/i.test(e.rise.sourceText))throw Error('危险品声明不适用于当前普通纺织裙装依据');
 return{style:localized('style',e.style.value),pattern:localized('pattern',e.pattern.value),item_length_description:localized('item_length_description',e.length.value),rise:nested('rise','style',e.rise.value),closure:nested('closure','type','Not specified'),supplier_declared_dg_hz_regulation:localized('supplier_declared_dg_hz_regulation','not_applicable')};
}
