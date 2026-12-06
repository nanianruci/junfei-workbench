import test from 'node:test';
import assert from 'node:assert/strict';
import {coatProductAttributes} from './ego-coat-attributes.mjs';

function fixture(){
 const source='https://detail.1688.com/offer/123.html';
 const input={productId:'coat',goods:{sourceUrl:source,description:'Material: 100% polyester\nClosure: Front half zipper with a long red pull\nStyle: Loose long sleeves and pullover hem'},
  destination:{marketplaceId:'US',languageTag:'en_US'},publicationFacts:{waterResistanceLevelSource:{basis:{classification:'ordinary_apparel'}}},
  usPreparation:{coatFacts:{source:'bound_supplier_catalogue_observation',productId:'coat',sourceUrl:source,humanReviewed:false,
   observation:{sha256:'a'.repeat(64),observedAt:'2026-11-21T12:00:00Z'},closure:{value:'Zipper',sourceValue:'拉链',frozenLine:'Front half zipper with a long red pull'},
   sleeve:{value:'Lantern Sleeve',sourceValue:'灯笼袖',length:'long_sleeve',sourceLength:'长袖'},itemLength:{value:'Standard Length',sourceValue:'普通款(50cm<衣长≤65cm)'},
   dangerousGoods:{value:'not_applicable',source:'inferred_workbench_classification',supplierVerified:false,basis:'ordinary_apparel_100_percent_polyester'}}}};
 const nested=(values,translated=true)=>({items:{properties:{value:{type:'string',anyOf:[{type:'string'},{enum:values}]},...(translated?{language_tag:{type:'string'}}:{})}}});
 const outer=properties=>({items:{properties:{...properties,marketplace_id:{type:'string'}}}});
 const meta={product_type_name:'COAT',schema_content:{properties:{closure:outer({type:nested(['Zipper','Button'])}),
  sleeve:outer({type:nested(['Lantern Sleeve','Cuff Sleeve']),length_description:nested(['long_sleeve','short_sleeve'],false)}),
  item_length_description:outer({value:{anyOf:[{type:'string'},{enum:['Standard Length','Long Length']}]},language_tag:{type:'string'}}),
  supplier_declared_dg_hz_regulation:outer({value:{enum:['not_applicable','unknown']}})}}};
 return{input,meta};
}
test('same-source coat facts fill exact nested closure/sleeve and keep classification provenance separate',()=>{
 const{input,meta}=fixture(),before=structuredClone(input),a=coatProductAttributes(input,meta);
 assert.deepEqual(a.closure,[{type:[{value:'Zipper',language_tag:'en_US'}],marketplace_id:'US'}]);
 assert.equal(a.sleeve[0].type[0].value,'Lantern Sleeve');assert.equal(a.sleeve[0].length_description[0].value,'long_sleeve');
 assert.equal(a.item_length_description[0].value,'Standard Length');assert.equal(a.supplier_declared_dg_hz_regulation[0].value,'not_applicable');assert.deepEqual(input,before);
});
test('unbound evidence, changed physical facts and unsupported actual schema choices cannot fall back',()=>{
 for(const edit of [x=>x.usPreparation.coatFacts.sourceUrl='other',x=>x.usPreparation.coatFacts.productId='other',
  x=>x.usPreparation.coatFacts.sleeve.sourceValue='未知',x=>x.usPreparation.coatFacts.humanReviewed=true,
  x=>x.goods.description=x.goods.description.replace('100% polyester','95% polyester')]){
  const{input,meta}=fixture();edit(input);assert.throws(()=>coatProductAttributes(input,meta));
 }
 const{input,meta}=fixture();meta.schema_content.properties.sleeve.items.properties.type.items.properties.value={enum:['Cuff Sleeve']};assert.throws(()=>coatProductAttributes(input,meta),/实际COAT/);
});
test('other product types and absent explicit amendment get no implicit catalogue attributes',()=>{
 const{input,meta}=fixture();assert.deepEqual(coatProductAttributes(input,{...meta,product_type_name:'SHIRT'}),{});delete input.usPreparation;assert.deepEqual(coatProductAttributes(input,meta),{});
});

function raglanFixture(){
 const f=fixture(),e=f.input.usPreparation.coatFacts;
 f.input.goods.description='Material: 100% Polyester\nStyle: Fitted padded jacket\nFront: Full zipper; chevron quilting\nSleeves: Smooth raglan long sleeves; plain straight openings';
 Object.assign(e.closure,{frozenLine:'Full zipper; chevron quilting',frozenLineLabel:'Front'});
 Object.assign(e.sleeve,{value:'Raglan Sleeve',sourceValue:'插肩袖',frozenLine:'Smooth raglan long sleeves; plain straight openings'});
 e.style={value:'Fitted padded jacket',source:'frozen_listing',supplierVerified:false};
 f.meta.schema_content.properties.sleeve.items.properties.type.items.properties.value.anyOf[1].enum.push('Raglan Sleeve');
 f.meta.schema_content.properties.style={items:{properties:{value:{type:'string',minLength:1,maxLength:120},marketplace_id:{type:'string'},language_tag:{type:'string'}}}};
 return f;
}
test('explicit same-source raglan preserves sleeve type and maps actual frozen free-text style',()=>{
 const{input,meta}=raglanFixture(),before=structuredClone(input),a=coatProductAttributes(input,meta);
 assert.equal(a.sleeve[0].type[0].value,'Raglan Sleeve');assert.equal(a.closure[0].type[0].value,'Zipper');
 assert.deepEqual(a.style,[{value:'Fitted padded jacket',language_tag:'en_US',marketplace_id:'US'}]);assert.deepEqual(input,before);
});
test('raglan cannot borrow lantern source, contradictory frozen text or missing real enum',()=>{
 for(const edit of [x=>x.input.usPreparation.coatFacts.sleeve.sourceValue='灯笼袖',
  x=>x.input.goods.description=x.input.goods.description.replace('raglan','puff'),
  x=>x.input.usPreparation.coatFacts.style.supplierVerified=true,
  x=>x.meta.schema_content.properties.sleeve.items.properties.type.items.properties.value={anyOf:[{type:'string'},{enum:['Lantern Sleeve']}]},
  x=>x.meta.schema_content.properties.style.items.properties.value.maxLength=3]){
  const f=raglanFixture();edit(f);assert.throws(()=>coatProductAttributes(f.input,f.meta));
 }
});
