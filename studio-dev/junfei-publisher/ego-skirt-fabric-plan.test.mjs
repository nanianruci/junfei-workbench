import test from 'node:test';
import assert from 'node:assert/strict';
import {verifiedFabric,buildSkirtFabricPlan,fingerprint} from './ego-skirt-fabric-plan.mjs';
import {applyConfirmedSkirtTargetAttributes} from './ego-skirt-attribute-repair.mjs';
const url='https://detail.1688.com/offer/123.html';
const input={marketplace:'US',destination:{countryCode:'US',languageTag:'en_US',marketplaceId:'ATVPDKIKX0DER',marketId:'206280',erpAccountId:'66643',schemaHash:'actual'},
 goods:{sourceUrl:url,parentSku:'P',description:'Material: 100% polyester; PU/faux-leather appearance'},goodsItems:[{sku:'P-S'}],
 publicationFacts:{supplierModelNumber:'A0185',boundSupplierSource:{sourceUrl:url,sourceFactsSha256:'a'.repeat(64),retrievedAt:'2026-12-04T07:49:07Z'}}};
const evidence={kind:'bound_supplier_declared_composition',supplierVerified:false,manufacturerVerified:false,sourceUrl:url,sourceFactsSha256:'a'.repeat(64),supplierModelNumber:'A0185',observedAt:'2026-12-04T07:49:07Z',sourceField:'材质成分',sourceValue:'涤纶（聚酯纤维）:100%',coatingAndBaseSeparatelySpecified:false,components:[{percent:100,material:'Polyester'}],artifacts:[{role:'bound_supplier_facts',path:'source.json',sha256:'b'.repeat(64)},{role:'supplier_size_chart',path:'size.jpg',sha256:'c'.repeat(64)}]};
const attrs=()=>({fabric_type:[{value:'100% polyester; PU/faux-leather appearance',language_tag:'en_US',marketplace_id:'ATVPDKIKX0DER'}],other:[{value:'preserved'}]});
const source=()=>({id:150,uid:66643,market_id:206280,country_code:'US',product_type_name:'SKIRT',status:'failed',sku:'P',price:27.25,extra:{attributes:attrs()},items:[{id:151,sku:'P-S',status:'failed',quantity:88,extra:{attributes:attrs()}}],errors:[{code:'90004200',attributeName:'fabric_type',sku:'P'},{code:'90004200',attributeName:'fabric_type',sku:'P-S'},{code:'90220',attributeName:'batteries_required',sku:'P'}]});
const meta={country_code:'US',locale:'en_US',product_type_name:'SKIRT',hash:'actual',schema_content:{
 $defs:{marketplace_id:{default:'ATVPDKIKX0DER'}},
 properties:{
  fabric_type:{items:{properties:{value:{type:'string'}}}},
  batteries_required:{items:{properties:{value:{type:'boolean',enum:[false,true]}}}}
 }
}};
const scope=s=>({publishId:'150',sourceFingerprint:fingerprint(s),schemaHash:'actual',composition:structuredClone(evidence),batteriesRequired:false,batteryEvidence:{kind:'ordinary_non_electronic_garment',sourceUrl:url,basis:'ordinary skirt'}});
test('supplier-declared composition bound to immutable source',()=>assert.equal(verifiedFabric(evidence,url,input),'100% Polyester'));
test('rejects foreign evidence, fabricated confirmation and unobserved ratios',()=>{
 for(const [key,value]of Object.entries({sourceFactsSha256:'d'.repeat(64),supplierModelNumber:'other',manufacturerVerified:true,sourceValue:'100% PU',userMessage:'invented',components:[{percent:100,material:'PU'}]}))assert.throws(()=>verifiedFabric({...evidence,[key]:value},url,input));
 assert.throws(()=>verifiedFabric(evidence,url));
});
test('changes only two attributes without losing PU appearance or original business fields',()=>{
 const s=source(),plan=buildSkirtFabricPlan(s,input,meta,scope(s));
 assert.equal(plan.source.price,27.25);assert.equal(plan.source.items[0].quantity,88);
 assert.equal(plan.source.extra.attributes.fabric_type[0].value,'100% Polyester');
 assert.equal(plan.source.extra.attributes.batteries_required[0].value,false);
 assert.equal(plan.source.extra.attributes.other[0].value,'preserved');
 assert.equal(s.extra.attributes.fabric_type[0].value,'100% polyester; PU/faux-leather appearance');
 assert.match(input.goods.description,/PU\/faux-leather/);
});
test('rejects changed old field even when fresh fingerprint matches',()=>{
 const s=source();s.items[0].extra.attributes.fabric_type[0].value='100% PU';
 assert.throws(()=>buildSkirtFabricPlan(s,input,meta,scope(s)),/旧面料/);
});
test('historic explicitly confirmed Polyester blend path retained',()=>{
 const s=source();for(const r of [s,...s.items])r.extra.attributes.fabric_type[0].value='Polyester blend';
 const a=scope(s);a.composition={kind:'user_confirmed_source_composition',supplierVerified:false,sourceUrl:url,userMessage:'confirmed',confirmedAt:'2026-12-04',components:[{percent:95,material:'Polyester'},{percent:5,material:'Elastane'}],artifacts:[{path:'old.json',sha256:'e'.repeat(64)}]};
 assert.equal(buildSkirtFabricPlan(s,input,meta,a).fabricType,'95% Polyester, 5% Elastane');
});
test('UK propagation preserves synthetic class and explicit unknown lining without inventing layer percentages',()=>{
 const i={...structuredClone(input),accountId:1,productId:'product',jobId:'job',sha256:'f'.repeat(64)};
 i.goods.manufacturer='Generic';
 i.publicationSkirtAttributeRepair={scope:'repair_original_us_skirt_fabric_battery',accountId:1,productId:'product',jobId:'job',snapshotSha256:i.sha256,parentSku:'P',composition:evidence,fabricType:'100% Polyester'};
 const text={type:'string'},local={items:{properties:{value:text}}},nested={items:{properties:{material:{items:{properties:{value:text}}}}}};
 const m={country_code:'GB',product_type_name:'SKIRT',schema_content:{properties:{fabric_type:local,batteries_required:{items:{properties:{value:{type:'boolean'}}}},manufacturer:local,item_type_name:local,weave_type:local,outer:nested,inner:nested}}};
 const d={countryCode:'GB',languageTag:'en_GB',marketplaceId:'A1F83G8C2ARO7P'};
 const attrs={outer:[{material:[{value:'Synthetic',language_tag:'en_GB'}],marketplace_id:d.marketplaceId}],inner:[{material:[{value:'Not specified',language_tag:'en_GB'}],marketplace_id:d.marketplaceId}],weave_type:[{value:'Not specified',language_tag:'en_GB',marketplace_id:d.marketplaceId}]};
 const a=applyConfirmedSkirtTargetAttributes(attrs,i,m,d);
 assert.equal(a.fabric_type[0].value,'100% Polyester');assert.equal(a.batteries_required[0].value,false);
 assert.deepEqual(a.outer,attrs.outer);assert.deepEqual(a.inner,attrs.inner);assert.deepEqual(a.weave_type,attrs.weave_type);
 assert.throws(()=>applyConfirmedSkirtTargetAttributes({...attrs,outer:[{material:[{value:'Genuine leather'}]}]},i,m,d),/外层材质/);
});
