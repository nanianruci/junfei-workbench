import test from 'node:test';
import assert from 'node:assert/strict';
import {assertMainCompliancePlan,patchOnlineMainCompliance} from './ego-main-compliance-repair.mjs';

function fixture(){
 const secondary=Array.from({length:6},(_,n)=>'https://images.test/shared-'+n+'.jpg');
 const item=(id,sku,main)=>({id,sku,main_image:main,price:'21.98',quantity:88,cost_price:'25.00',list_price:null,title:null,
  variation:{'color.0.value':sku.includes('white')?'White':'Blue'},extra:{images:secondary,keywords:null,product_description:null,bullet_point:null}});
 const source={id:100,uid:66643,market_id:206280,country_code:'US',sku:'original-parent',main_image:'blue-main',price:'21.98',quantity:88,
  cost_price:null,list_price:null,title:'Original title',extra:{images:['original-cover'],keywords:'original terms',product_description:'Original<br/>copy',bullet_point:['Original']},
  items:[item(101,'original-white-S','old-white-main'),item(102,'original-blue-S','blue-main')]};
 const plan={site:'online',source,recordId:100,erpUserId:66643,marketId:206280,countryCode:'US',parentSku:source.sku,
  originalSkus:source.items.map(x=>x.sku),targetSkus:['original-white-S'],newMainUrl:'https://junfeikuajing.oss-cn-shenzhen.aliyuncs.com/u/66643/26/12/new.jpg',newAssetSha256:'a'.repeat(64),
  review:{blocking:false,mainPureWhiteBackground:true,mainNoTextOrWatermark:true}};
 const parentKeys=['cost_price','list_price','price','title','quantity','id','keywords','product_description','bullet_point','market_id','main_image'];
 const childKeys=['id','keywords','title','product_description','bullet_point','sku','main_image','images','list_price','cost_price','price','quantity','variation'];
 const fields=['keywords','product_description','bullet_point','images'];
 const get=(r,k)=>fields.includes(k)?r.extra[k]:r[k];
 const body={...Object.fromEntries(parentKeys.map(k=>[k,get(source,k)])),images:['original-cover','blue-main','old-white-main',...secondary],
  items:source.items.map(r=>Object.fromEntries(childKeys.map(k=>[k,get(r,k)]))),publish:true};
 return{source,plan,body,secondary};
}

test('online correction changes only target MAIN, retaining six secondary files and original fields',()=>{
 const {source,plan,body,secondary}=fixture(),before=structuredClone(source);assertMainCompliancePlan(plan);
 const out=patchOnlineMainCompliance(body,plan);
 assert.equal(out.items[0].main_image,plan.newMainUrl);assert.deepEqual(out.items[0].images,secondary);
 assert.deepEqual(out.items[1],body.items[1]);assert.equal(out.items[0].price,'21.98');assert.equal(out.items[0].quantity,88);
 assert.deepEqual(out.images,['original-cover']);assert.deepEqual(source,before);
});
test('a changed SKU, price, unrelated gallery or duplicate item blocks',()=>{
 for(const mutate of [b=>b.items[1].price='1.00',b=>b.items[1].sku='foreign',b=>b.items[1].images=['foreign'],b=>b.items[1]=structuredClone(b.items[0])]){
  const {body,plan}=fixture();mutate(body);assert.throws(()=>patchOnlineMainCompliance(body,plan));
 }
});
test('foreign ERP identity or unknown main review cannot authorize a correction',()=>{
 const {plan}=fixture();assert.throws(()=>assertMainCompliancePlan({...plan,erpUserId:1}));
 assert.throws(()=>assertMainCompliancePlan({...plan,review:{blocking:false}}));
 assert.throws(()=>assertMainCompliancePlan({...plan,newMainUrl:plan.newMainUrl.replace('/66643/','/11111/')}));
});

test('native online variation is reconstructed from original attributes without changing SKU mapping',()=>{
 const {source,plan,body}=fixture();
 for(const row of source.items){row.extra.attributes={color:[{value:row.variation['color.0.value']}],apparel_size:[{size:'s'}]};delete row.variation;}
 plan.variationFields={color:'color.0.value',size:'apparel_size.0.size'};
 for(const row of body.items)row.variation['apparel_size.0.size']='s';
 const next=patchOnlineMainCompliance(body,plan);assert.deepEqual(next.items[0].variation,body.items[0].variation);
 body.items[0].variation['apparel_size.0.size']='m';assert.throws(()=>patchOnlineMainCompliance(body,plan));
});
