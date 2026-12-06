import test from 'node:test';import assert from 'node:assert/strict';
import {queryVerifiedCategoryPath as query}from './ego-category-path-query.mjs';
const path='Clothing, Shoes & Jewelry > Women > Clothing > Coats, Jackets & Vests > Casual Jackets';
const norm=s=>String(s).toLowerCase().replace(/[^a-z0-9]/g,'');const samePath=(a,b)=>norm(a)===norm(b);
const correct=[{index:1,text:'Clothing Shoes & Jewelry Women Clothing Coats Jackets & Vests Casual Jackets'}];
const fixture=()=>({path,draftId:'172791315',record:{categoryRecommendationHistory:[{original:true}]},candidates:[{index:0,text:'Clothing Shoes & Jewelry Women Clothing Sweaters Cardigans'}],samePath,persist:async()=>{}});
test('queries real leaf once, retaining the complete exact path and original history',async()=>{
 const value=fixture();let calls=[];value.lookup=async leaf=>{calls.push(leaf);return correct;};
 assert.deepEqual(await query(value),correct);assert.deepEqual(calls,['Casual Jackets']);assert.equal(value.record.categoryPathQuery.path,path);
 assert.deepEqual(await query(value),correct);assert.equal(calls.length,1);assert.deepEqual(value.record.categoryRecommendationHistory,[{original:true}]);
});
test('unknown original request and changed facts never trigger another lookup',async()=>{
 const value=fixture();let calls=0;value.lookup=async()=>{calls++;throw Error('connection lost');};
 await assert.rejects(query(value),/connection lost/);await assert.rejects(query(value),/不能重发/);assert.equal(calls,1);
 value.path=path.replace('Women','Men');await assert.rejects(query(value),/不能重发/);assert.equal(calls,1);
});
test('existing exact category does not query; missing full source path blocks',async()=>{
 const value=fixture();value.candidates=correct;value.lookup=async()=>{throw Error('must not query')};assert.deepEqual(await query(value),correct);
 value.path='Cardigans';await assert.rejects(query(value),/完整路径/);
});
test('wrong recommendations stay wrong; no force selection or invented category',async()=>{
 const value=fixture();value.lookup=async()=>value.candidates;const rows=await query(value);assert.equal(rows.some(c=>samePath(c.text,path)),false);
});
