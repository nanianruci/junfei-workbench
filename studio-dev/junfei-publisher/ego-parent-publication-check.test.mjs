import test from 'node:test';
import assert from 'node:assert/strict';
import {checkKnownParentRequirements as check} from './ego-parent-publication-check.mjs';
const fixture=()=>({input:{goods:{parentSku:'P'},destination:{erpAccountId:'66643',marketId:'205239',countryCode:'GB',marketplaceId:'A1F83G8C2ARO7P'}},
 response:{data:{sku:'P',uid:66643,market_id:205239,country_code:'GB',product_type_name:'COAT',extra:{attributes:{batteries_required:[{value:false,marketplace_id:'A1F83G8C2ARO7P'}]}},items:[]}}});
test('missing parent battery value blocks before any submission, even if children have it',()=>{
 const {input,response}=fixture();delete response.data.extra.attributes.batteries_required;
 response.data.items=[{extra:{attributes:{batteries_required:[{value:false}]}}}];
 assert.throws(()=>check(response,input),e=>e.code==='PARENT_REQUIRED_ATTRIBUTE_MISSING'&&e.sku==='P');
});
test('false is a valid observed boolean; true is not silently replaced',()=>{
 const {input,response}=fixture();assert.equal(check(response,input).batteriesRequired,false);
 response.data.extra.attributes.batteries_required[0].value=true;assert.equal(check(response,input).batteriesRequired,true);
});
test('text false and a different marketplace cannot satisfy the requirement',()=>{
 const {input,response}=fixture();response.data.extra.attributes.batteries_required[0].value='false';assert.throws(()=>check(response,input));
 response.data.extra.attributes.batteries_required[0]={value:false,marketplace_id:'ATVPDKIKX0DER'};assert.throws(()=>check(response,input));
});
test('target identity changes are rejected and unrelated product requirements are not invented',()=>{
 const {input,response}=fixture();response.data.uid=99;assert.throws(()=>check(response,input),/账号/);
 response.data.product_type_name='SHIRT';assert.equal(check(response,input).applicable,false);
});
test('actual US90220 requires the parent field in its own US market',()=>{
 const {input,response}=fixture();Object.assign(input.destination,{countryCode:'US',marketId:'206280',marketplaceId:'ATVPDKIKX0DER'});
 Object.assign(response.data,{country_code:'US',market_id:206280});
 assert.throws(()=>check(response,input));
 response.data.extra.attributes.batteries_required=[{value:false,marketplace_id:'ATVPDKIKX0DER'}];
 assert.equal(check(response,input).rule,'us-coat-parent-battery-90220-v1');
 delete response.data.extra.attributes.batteries_required;assert.throws(()=>check(response,input),e=>e.code==='PARENT_REQUIRED_ATTRIBUTE_MISSING');
});
