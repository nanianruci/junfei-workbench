import test from 'node:test';
import assert from 'node:assert/strict';
import {collapsedNativeDraftMatches} from './ego-collection-lookup.mjs';

test('a native single-SKU transfer is matched only against its full original receipt', () => {
 const images=Array.from({length:7},(_,index)=>`https://example.test/${index}`);
 const input={goods:{title:'Plaid hooded pullover',parentSku:'PARENT'},goodsItems:[{sku:'CHILD',color:'Green',size:'XXL'}]};
 const collection={row:{id:'10',uid:22,join_platform:['amazon'],images},payload:{parent_sku:'PARENT',
  items:[{sku:'CHILD',variation:{Color:'Green',Size:'XXL'},images}]}};
 const transfer={sent:1,collectionId:'10',response:{http:200,body:{code:0}}};
 const data={title:input.goods.title,sku:'CHILD',items:[],country_code:null,uid:22,main_image:images[0],extra:{images:[...images,...images]}};
 assert.equal(collapsedNativeDraftMatches(data,input,collection,transfer),true);
 for(const mismatch of [{sku:'PARENT'},{from_goods_id:'11'},{country_code:'GB'},{uid:23},{extra:{images:[...images].reverse()}}]){
  assert.equal(collapsedNativeDraftMatches({...data,...mismatch},input,collection,transfer),false);
 }
 assert.equal(collapsedNativeDraftMatches(data,input,collection,{...transfer,sent:2}),false);
});
