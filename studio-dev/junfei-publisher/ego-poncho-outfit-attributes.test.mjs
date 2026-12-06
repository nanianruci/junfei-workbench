import test from 'node:test';import assert from 'node:assert/strict';
import {ponchoOutfitAttributes as compile} from './ego-poncho-outfit-attributes.mjs';
function fixture(){
 const url='https://detail.1688.com/offer/123.html',sha='a'.repeat(64),dest={countryCode:'US',languageTag:'en_US',marketplaceId:'USmarket'};
 const input={productId:'p',goods:{sourceUrl:url,title:"Women's Poncho and Pants",description:"Women's Poncho Top and Pants\nMaterial: 95% polyester, 5% elastane",manufacturer:'Generic'},destination:dest,
  publicationFacts:{boundSupplierSource:{sourceUrl:url,sourceFactsSha256:sha},supplierModelNumber:'J148'},usPreparation:{ponchoOutfitFacts:{source:'bound_supplier_poncho_trouser_outfit',version:'bound-poncho-trouser-outfit-v1',productId:'p',sourceUrl:url,sourceFactsSha256:sha,supplierModel:'J148',quantity:2,components:['Poncho Top','Pants'],supplierSleeve:'无袖',sleeveLength:'sleeveless',supplierStyle:'休闲',style:'Casual',closure:'Not specified',closureBasis:'Not observed',ordinaryUnpoweredTextile:{inferred:true,supplierVerified:false},usSchemaHash:'schema'}}};
 const item=value=>({items:{properties:{value,language_tag:{type:'string'},marketplace_id:{type:'string'}}}}),properties=Object.fromEntries(['style','included_components','supplier_declared_dg_hz_regulation','item_type_name','manufacturer'].map(k=>[k,item({type:'string'})]));
 properties.batteries_required=item({type:'boolean',enum:[false,true]});properties.closure={items:{properties:{type:item({type:'string'})}}};properties.sleeve={items:{properties:{type:item({type:'string'}),length_description:item({type:'string',enum:['sleeveless']})}}};properties.outer={items:{properties:{material:item({type:'string',enum:['Synthetic']}),marketplace_id:{type:'string'}}}};
 const meta={product_type_name:'COORDINATED_OUTFIT',country_code:'US',locale:'en_US',hash:'schema',schema_content:{$defs:{marketplace_id:{default:'USmarket'}},properties}};
 return {input,meta};
}
test('unknown closure is explicit; real sleeveless set and non-powered classification preserve provenance',()=>{
 const {input,meta}=fixture(),r=compile(input,meta);assert.equal(r.attributes.closure[0].type[0].value,'Not specified');assert.equal(r.attributes.sleeve[0].length_description[0].value,'sleeveless');assert.equal(r.attributes.batteries_required[0].value,false);assert.equal(r.evidence.closure.supplierVerified,false);
});
test('wrong source or electrical claim cannot inherit textile facts',()=>{
 const {input,meta}=fixture();input.goods.title='Heated battery outfit';assert.throws(()=>compile(input,meta));input.goods.title='Poncho';input.publicationFacts.boundSupplierSource.sourceFactsSha256='b'.repeat(64);assert.throws(()=>compile(input,meta));
});
test('schema without a truthful unknown-closure representation blocks instead of guessing Pull On',()=>{
 const {input,meta}=fixture();meta.schema_content.properties.closure.items.properties.type.items.properties.value={type:'string',enum:['Pull On','Zipper']};assert.throws(()=>compile(input,meta),/未知闭合/);
});
test('UK actual matching path uses its own marketplace and synthetic classification without new fibre percentage',()=>{
 const {input,meta}=fixture();Object.assign(meta,{country_code:'GB',locale:'en_GB',hash:'GBschema'});meta.schema_content.$defs.marketplace_id.default='UKmarket';
 const target={countryCode:'GB',languageTag:'en_GB',marketplaceId:'UKmarket'},r=compile(input,meta,target,{uk:true,categoryChoice:{text:'Fashion Women Clothing Clothing Sets Trouser & Top Sets'}});
 assert.equal(r.attributes.outer[0].material[0].value,'Synthetic');assert.equal(r.attributes.batteries_required[0].marketplace_id,'UKmarket');
 assert.throws(()=>compile(input,meta,target,{uk:true,categoryChoice:{text:'Fashion Baby Sets'}}));
});
