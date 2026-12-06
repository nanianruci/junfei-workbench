import{createHash}from'node:crypto';
const open=d=>d?.type==='string'&&!d.enum&&!Object.hasOwn(d,'const')&&!d.pattern&&!d.format;
const free=d=>open(d)&&(!d.anyOf||d.anyOf.some(open));
const permits=(d,v)=>d?.enum?.includes(v)||free(d)||d?.anyOf?.some(b=>b.enum?.includes(v));
const norm=s=>String(s??'').toLowerCase().replace(/[^a-z0-9]/g,'');
export function compileUkFauxMidiSkirtAttributes(input,meta,prepared,categoryChoice){
 const e=input.usPreparation?.skirtFacts;if(e?.version!=='bound-skirt-catalogue-v3'||meta.product_type_name!=='SKIRT')return null;
 const s=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content,d=prepared?.destination,f=input.publicationFacts||{},description=input.goods?.description;
 const material=[...String(description).matchAll(/^Material:[ \t]*([^\r\n]+)$/gm)];
 if(meta.country_code!=='GB'||meta.locale!=='en_GB'||!meta.hash||d?.countryCode!=='GB'||d.languageTag!=='en_GB'||s.$defs?.marketplace_id?.default!==d.marketplaceId||norm(categoryChoice?.text||d.categoryHints?.path)!==norm('Fashion Women Clothing Skirts')||e.source!=='bound_supplier_and_listing_catalogue_facts'||e.sourceUrl!==input.goods.sourceUrl||e.sourceFactsSha256!==f.boundSupplierSource?.sourceFactsSha256||e.rise?.sourceText!==description||e.rise.originalListingSha256!==createHash('sha256').update(description).digest('hex')||material.length!==1||!/^100% polyester; PU\/faux-leather appearance$/i.test(material[0][1])||e.closure?.physicalMechanismClaimed!==false||!input.goods.manufacturer)throw Error('英国仿皮中长裙缺少同款实际schema、原材质文案或目录绑定');
 if(f.weaveTypeEvidence||/^Weave(?: type)?:/im.test(description)||/^Lining:/im.test(description))throw Error('原资料已有织法或里布字段，不覆盖为未提供');
 const attributes={},evidence={};const props=s.properties||{};
 const local=(key,value)=>{const p=props[key]?.items?.properties;if(!p||!permits(p.value,value)||p.value.maxLength&&value.length>p.value.maxLength)throw Error('英国裙装实际schema不接受目录值 '+key);return[{value,...(p.language_tag?{language_tag:d.languageTag}:{}),...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})}];};
 const nested=(key,value)=>{const p=props[key]?.items?.properties,m=p?.material?.items?.properties;if(!m||!permits(m.value,value)||m.value.maxLength&&value.length>m.value.maxLength)throw Error('英国裙装实际schema不接受材质说明 '+key);return[{material:[{value,...(m.language_tag?{language_tag:d.languageTag}:{})}],...(p.marketplace_id?{marketplace_id:d.marketplaceId}:{})}];};
 if(!free(props.inner?.items?.properties?.material?.items?.properties?.value)||!free(props.weave_type?.items?.properties?.value))throw Error('实际schema不允许保留未知里布或织法，需补真实资料');
 attributes.item_type_name=local('item_type_name','Skirt');attributes.manufacturer=local('manufacturer',input.goods.manufacturer);
 attributes.outer=nested('outer','Synthetic');attributes.inner=nested('inner','Not specified');attributes.weave_type=local('weave_type','Not specified');
 for(const[key,value]of Object.entries(attributes))evidence[key]={source:key==='outer'?'source_bound_synthetic_material_classification':key==='inner'||key==='weave_type'?'not_specified_in_frozen_source_listing':key==='manufacturer'?'frozen_goods.manufacturer':'verified_UK_category_mapping',value:structuredClone(value),supplierSourceFactsSha256:e.sourceFactsSha256,humanReviewed:false,supplierVerified:false,...(key==='outer'?{basis:material[0][1],separateCoatingOrBasePercentagesAsserted:false}:{}),...(key==='inner'?{liningPresenceOrMaterialClaimed:false}:{}),...(key==='weave_type'?{physicalWeaveClaimed:false}:{})};
 return{attributes,evidence};
}
