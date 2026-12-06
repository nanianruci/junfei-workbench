import test from 'node:test';
import assert from 'node:assert/strict';
import {usProductAttributes} from './ego-us-draft.mjs';

function fixture(){
 const value={items:{properties:{value:{type:'string',maxLength:120},marketplace_id:{},language_tag:{}}}};
 const evidence={source:'user_configured_defaults',scope:'all_new_publication_jobs',assignment:'seller_parent_sku',supplierVerified:false,productId:'product',value:'PARENT-123'};
 const input={productId:'product',handlingDays:3,goods:{parentSku:'PARENT-123',brand:'Generic',title:'Original',description:'Material: Acrylic knit',bullets:[]},
  destination:{languageTag:'en_US',marketplaceId:'US'},publicationFacts:{countryOfOrigin:'CN',careInstructions:'Machine Wash',modelName:'PARENT-123',modelNumber:'PARENT-123',modelNumberEvidence:evidence,itemCondition:'new_new',specialSizeType:'Standard'}};
 const meta={product_type_name:'OTHER',schema_content:{properties:{fabric_type:structuredClone(value),country_of_origin:structuredClone(value),model_name:structuredClone(value),model_number:structuredClone(value)}}};
 return{input,meta};
}
test('model name and model number use frozen actual parent SKU',()=>{
 const{input,meta}=fixture(),before=structuredClone(input),a=usProductAttributes(input,meta);
 assert.equal(a.model_name[0].value,input.goods.parentSku);assert.equal(a.model_number[0].value,input.goods.parentSku);assert.deepEqual(input,before);
});
test('cannot borrow another product or model assignment',()=>{
 for(const change of [x=>x.publicationFacts.modelNumber='OTHER',x=>x.goods.parentSku='OTHER',x=>x.publicationFacts.modelNumberEvidence.productId='OTHER',x=>x.publicationFacts.modelNumberEvidence.supplierVerified=true]){
  const{input,meta}=fixture();change(input);assert.throws(()=>usProductAttributes(input,meta),/父SKU/);
 }
});
test('old frozen input and actual schema without model_number remain compatible',()=>{
 const{input,meta}=fixture();delete input.publicationFacts.modelNumber;delete input.publicationFacts.modelNumberEvidence;
 input.publicationFacts.modelName='Old frozen supplier model';assert.equal(usProductAttributes(input,meta).model_number,undefined);
 const f=fixture();delete f.meta.schema_content.properties.model_number;assert.equal(usProductAttributes(f.input,f.meta).model_number,undefined);
});
