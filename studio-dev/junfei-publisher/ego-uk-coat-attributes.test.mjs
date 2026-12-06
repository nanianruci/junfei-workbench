import test from 'node:test';
import assert from 'node:assert/strict';
import {supplementUkCoat} from './ego-uk-coat-attributes.mjs';
const fixture=()=>({
 input:{productId:'p',goods:{sourceUrl:'https://detail.1688.com/offer/123.html',manufacturer:'Generic',description:'Material: 100% polyester'},
  usPreparation:{coatFacts:{source:'bound_supplier_catalogue_observation',productId:'p',sourceUrl:'https://detail.1688.com/offer/123.html',observation:{sha256:'sourcehash'}}},
  ukPreparation:{coatWeave:{source:'user_configured_defaults',productId:'p',supplierVerified:false,scope:'missing_catalogue_attribute_only',value:'Plain',schemaHash:'uk',instruction:'Handle ordinary choices',configuredAt:'2026-11-21T15:00:00Z'}}},
 meta:{country_code:'GB',locale:'en_GB',product_type_name:'COAT',hash:'uk',schema_content:{$defs:{marketplace_id:{default:'GB'}},properties:{item_type_name:{},manufacturer:{},outer:{},weave_type:{items:{properties:{value:{anyOf:[{type:'string'},{enum:['Plain']}]}}}}}}},
 prepared:{destination:{countryCode:'GB',languageTag:'en_GB',marketplaceId:'GB',categoryHints:{path:'Fashion > Women > Clothing > Coats, Jackets & Gilets > Jackets'}}},
 category:{text:'Fashion Women Clothing Coats Jackets & Gilets Jackets'}});
test('GB coat fills frozen composition and category and records seller weave separately',()=>{
 const f=fixture(),r=supplementUkCoat({},f.input,f.meta,f.prepared,f.category);
 assert.equal(r.attributes.outer[0].material[0].value,'100% polyester');
 assert.equal(r.attributes.item_type_name[0].value,'Fleece Jacket');
 assert.equal(r.attributes.weave_type[0].value,'Plain');
 assert.equal(r.evidence.weave_type.supplierVerified,false);
 assert.equal(r.attributes.inner,undefined);
 assert.deepEqual(supplementUkCoat({manufacturer:[{value:'already frozen'}]},f.input,f.meta,f.prepared,f.category).attributes.manufacturer,[{value:'already frozen'}]);
});
test('foreign weave, schema, or supplier claims do not create an implicit default',()=>{
 for(const edit of [f=>f.input.ukPreparation.coatWeave.productId='other',f=>f.input.ukPreparation.coatWeave.schemaHash='different',
                    f=>f.input.ukPreparation.coatWeave.supplierVerified=true,f=>delete f.input.ukPreparation]){
  const f=fixture();edit(f);assert.equal(supplementUkCoat({},f.input,f.meta,f.prepared,f.category).attributes.weave_type,undefined);
 }
});
test('foreign category or source composition does not create coat fields',()=>{
 for(const edit of [f=>f.category.text='Sports Women Jackets',f=>f.input.goods.description='Material: 95% polyester',
                   f=>f.input.usPreparation.coatFacts.sourceUrl='other']){
  const f=fixture();edit(f);assert.deepEqual(supplementUkCoat({},f.input,f.meta,f.prepared,f.category).attributes,{});
 }
});

test('ordinary source-bound mens coat preserves corduroy and explicit catalogue choices',()=>{
 const f=fixture();delete f.input.usPreparation;
 f.input.goods.description='Outer fabric: Polyester corduroy\nLining: Polyester';
 f.input.publicationFacts={boundSupplierSource:{source:'bound_supplier_source',sourceUrl:f.input.goods.sourceUrl,sourceFactsSha256:'a'.repeat(64)}};
 f.input.ukPreparation.waterResistanceLevel='not_water_resistant';
 f.meta.schema_content.properties.water_resistance_level={};
 f.category.text='Fashion Men Clothing Coats Jackets & Gilets Coats';
 f.prepared.destination.categoryHints.path='Fashion > Men > Clothing > Coats Jackets & Gilets > Coats';
 const r=supplementUkCoat({},f.input,f.meta,f.prepared,f.category);
 assert.equal(r.attributes.outer[0].material[0].value,'Corduroy');assert.equal(r.attributes.item_type_name[0].value,'Coat');
 assert.equal(r.attributes.outer[0].material[0].marketplace_id,undefined);
 assert.equal(r.attributes.water_resistance_level[0].value,'not_water_resistant');
 assert.equal(r.evidence.outer.sourceValue,'Polyester corduroy');assert.equal(r.evidence.weave_type.supplierVerified,false);
 delete f.input.ukPreparation;
 const without=supplementUkCoat({},f.input,f.meta,f.prepared,f.category);
 assert.equal(without.attributes.weave_type,undefined);assert.equal(without.attributes.water_resistance_level,undefined);
});
