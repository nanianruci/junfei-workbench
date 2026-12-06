import test from'node:test';import assert from'node:assert/strict';import{createHash}from'node:crypto';
import{compileBoundSkirtCatalogueAttributes as compile}from'./ego-skirt-catalogue-attributes.mjs';
function fixture(){
 const description='Original facts\nStyle: High-waist A-line midi\n';const source='https://detail.1688.com/offer/123.html';
 const e={version:'bound-skirt-catalogue-v3',source:'bound_supplier_and_listing_catalogue_facts',humanReviewed:false,retrievedAt:'now',sourceUrl:source,supplierModelNumber:'K1',sourceFactsSha256:'same',
  rise:{source:'frozen_listing_supported_by_source_photos',supplierVerified:false,value:'High Rise',sourceText:description,originalListingSha256:createHash('sha256').update(description).digest('hex')},
  pattern:{path:'sourceImport.supplier.attributes.流行元素',sourceValue:'纯色',value:'Solid'},style:{path:'sourceImport.supplier.attributes.风格',sourceValue:'优雅风',value:'Elegant'},
  length:{value:'Midi',sourceText:description,supplierTitle:'A字长款半身裙'},closure:{value:'Not specified',source:'not_provided_in_bound_supplier_source',supplierVerified:false,physicalMechanismClaimed:false},
  dangerousGoods:{value:'not_applicable',source:'ordinary_textile_seller_declaration',supplierVerified:false}};
 const input={marketplace:'US',goods:{sourceUrl:source,description},destination:{marketplaceId:'US',languageTag:'en_US'},usPreparation:{skirtFacts:e},publicationFacts:{supplierModelNumber:'K1',supplierModelNumberEvidence:{sourceUrl:source},boundSupplierSource:{sourceFactsSha256:'same'},waterResistanceLevelSource:{basis:{classification:'ordinary_apparel'}}}};
 const value={type:'string',anyOf:[{type:'string'},{type:'string',enum:['Pull On','Zipper']}]};const flat=()=>({items:{properties:{value:structuredClone(value),language_tag:{},marketplace_id:{}}}});
 const nested=part=>({items:{properties:{[part]:{items:{properties:{value:structuredClone(value)}}}}}});
 const schema={properties:{style:flat(),pattern:flat(),item_length_description:flat(),closure:nested('type'),rise:nested('style'),supplier_declared_dg_hz_regulation:flat()}};
 return{input,meta:{product_type_name:'SKIRT',country_code:'US',schema_content:schema}};
}
test('same-source solid skirt maps known fields and explicitly unspecified closure',()=>{const f=fixture();const attrs=compile(f.input,f.meta);assert.equal(attrs.closure[0].type[0].value,'Not specified');assert.equal(attrs.rise[0].style[0].value,'High Rise');assert.equal(attrs.pattern[0].value,'Solid');});
test('closed closure enum, changed copy and foreign facts reject rather than invent',()=>{
 for(const edit of [f=>f.meta.schema_content.properties.closure.items.properties.type.items.properties.value={type:'string',enum:['Pull On','Zipper']},f=>f.input.goods.description='Changed',f=>f.input.usPreparation.skirtFacts.sourceFactsSha256='foreign']){
  const f=fixture();edit(f);assert.throws(()=>compile(f.input,f.meta));
 }
});
