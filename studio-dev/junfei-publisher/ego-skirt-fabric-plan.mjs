// Pure preparation only. This module neither saves nor retries an ERP record.
// A confirmed composition is mandatory even when the schema accepts any string.
import {createHash} from 'node:crypto';
const clone=value=>structuredClone(value);
const canonical=value=>Array.isArray(value)?value.map(canonical):value&&typeof value==='object'?
 Object.fromEntries(Object.keys(value).sort().map(key=>[key,canonical(value[key])])):value;
const same=(a,b)=>JSON.stringify(canonical(a))===JSON.stringify(canonical(b));
export const fingerprint=value=>createHash('sha256').update(JSON.stringify(canonical(value))).digest('hex');
const fail=message=>{throw Error(message);};
const hash=value=>/^[a-f0-9]{64}$/.test(value||'');

export function verifiedFabric(confirmation,sourceUrl,input){
 const supplier=confirmation?.kind==='bound_supplier_declared_composition';
 if(!confirmation||!['user_confirmed_source_composition','bound_supplier_declared_composition'].includes(confirmation.kind)||confirmation.supplierVerified!==false||
    (!supplier&&(!confirmation.userMessage?.trim()||!confirmation.confirmedAt||!Number.isFinite(Date.parse(confirmation.confirmedAt))))||
    confirmation.sourceUrl!==sourceUrl||!/^https:\/\/detail\.1688\.com\/offer\/\d+\.html$/.test(sourceUrl||'')||
    !Array.isArray(confirmation.artifacts)||!confirmation.artifacts.length||confirmation.artifacts.some(a=>!a.path||!hash(a.sha256))||
    !Array.isArray(confirmation.components)||confirmation.components.length<1||confirmation.components.length>8)
  fail('缺少用户对同款真实成分的确认及原证据，不能猜测比例');
 if(supplier){
  const facts=input?.publicationFacts,bound=facts?.boundSupplierSource;
  if(!bound||!hash(confirmation.sourceFactsSha256)||confirmation.sourceFactsSha256!==bound.sourceFactsSha256||
     confirmation.sourceUrl!==bound.sourceUrl||confirmation.observedAt!==bound.retrievedAt||
     confirmation.supplierModelNumber!==facts.supplierModelNumber||confirmation.manufacturerVerified!==false||
     confirmation.coatingAndBaseSeparatelySpecified!==false||confirmation.sourceField!=='材质成分'||
     confirmation.sourceValue!=='涤纶（聚酯纤维）:100%'||
     !same(confirmation.components,[{percent:100,material:'Polyester'}])||
     Object.hasOwn(confirmation,'userMessage')||Object.hasOwn(confirmation,'confirmedAt')||
     confirmation.artifacts.length!==2||!same(confirmation.artifacts.map(a=>a.role).sort(),['bound_supplier_facts','supplier_size_chart'])||
     !/^Material:\s*100% polyester; PU\/faux-leather appearance\s*$/mi.test(input.goods?.description||''))
    fail('货源声明未绑定同款原属性和原文案，不能推断涂层比例或冒充用户确认');
 }
 let total=0;const names=new Set();
 for(const item of confirmation.components){
  if(!item||!Number.isSafeInteger(item.percent)||item.percent<=0||item.percent>100||
     !/^[A-Za-z]+(?: [A-Za-z]+)*$/.test(item.material||'')||names.has(item.material.toLowerCase()))fail('成分名或百分比不完整');
  total+=item.percent;names.add(item.material.toLowerCase());
 }
 if(total!==100)fail('全部真实成分必须合计100%，不能只填部分比例绕过错误');
 return confirmation.components.map(item=>`${item.percent}% ${item.material}`).join(', ');
}

export function assertSkirtFailure(source,input,scope){
 const d=input.destination||{};
 if(input.marketplace!=='US'||d.countryCode!=='US'||d.languageTag!=='en_US'||d.marketplaceId!=='ATVPDKIKX0DER'||
    source.country_code!=='US'||source.product_type_name!=='SKIRT'||source.status!=='failed'||
    String(source.id)!==String(scope.publishId)||String(source.market_id)!==String(d.marketId)||String(source.uid)!==String(d.erpAccountId)||
    source.sku!==input.goods?.parentSku||!source.items?.length||source.items.length!==input.goodsItems?.length||
    source.items.some(row=>row.status!=='failed')||!hash(scope.sourceFingerprint)||fingerprint(source)!==scope.sourceFingerprint)
  fail('不是同账号、同店铺、同一原美国裙装失败记录');
 const expected=new Set(input.goodsItems.map(row=>row.sku)),actual=new Set(source.items.map(row=>row.sku));
 if(actual.size!==source.items.length||actual.size!==expected.size||[...actual].some(sku=>!expected.has(sku))||
    new Set(source.items.map(row=>String(row.id))).size!==source.items.length)fail('原子体ID或SKU范围不完整');
 const errors=source.errors;
 if(!Array.isArray(errors)||errors.length!==source.items.length+2||errors.some(error=>
   !((String(error.code)==='90004200'&&error.attributeName==='fabric_type'&&
       (error.sku===source.sku||actual.has(error.sku)))||
     (String(error.code)==='90220'&&error.attributeName==='batteries_required'&&error.sku===source.sku))))
  fail('原失败包含本次两个字段以外的错误，不扩大修复范围');
 const fabric=errors.filter(error=>error.attributeName==='fabric_type'),battery=errors.filter(error=>error.attributeName==='batteries_required');
 if(fabric.length!==actual.size+1||new Set(fabric.map(row=>row.sku)).size!==actual.size+1||battery.length!==1)
  fail('完整父子面料错误和父体电池错误与冻结范围不符');
 return true;
}

export function buildSkirtFabricPlan(source,input,meta,scope){
 assertSkirtFailure(source,input,scope);
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content;
 if(meta.country_code!=='US'||meta.locale!=='en_US'||meta.product_type_name!=='SKIRT'||meta.hash!==scope.schemaHash||
    meta.hash!==input.destination.schemaHash||schema?.$defs?.marketplace_id?.default!=='ATVPDKIKX0DER'||
    schema.properties?.batteries_required?.items?.properties?.value?.type!=='boolean'||
    !same(schema.properties?.batteries_required?.items?.properties?.value?.enum,[false,true])||
    schema.properties?.fabric_type?.items?.properties?.value?.type!=='string')fail('缺少实际美国SKIRT完整schema');
 const value=verifiedFabric(scope.composition,input.goods.sourceUrl,input);
 const oldFabric=scope.composition.kind==='bound_supplier_declared_composition'
  ?input.goods.description.match(/^Material:\s*(.+)$/mi)?.[1]?.trim():'Polyester blend';
 if(scope.batteriesRequired!==false||scope.batteryEvidence?.kind!=='ordinary_non_electronic_garment'||
    scope.batteryEvidence?.sourceUrl!==input.goods.sourceUrl||!scope.batteryEvidence?.basis?.trim())fail('普通无电裙装电池声明依据不完整');
 const result=clone(source),market=input.destination.marketplaceId,language=input.destination.languageTag;
 for(const row of [result,...result.items]){
  const attrs=row.extra?.attributes;
  if(!attrs||attrs.fabric_type?.length!==1||attrs.fabric_type[0].value!==oldFabric||
     attrs.fabric_type[0].language_tag!==language||attrs.fabric_type[0].marketplace_id!==market||
     Object.hasOwn(attrs,'batteries_required'))fail('旧面料或电池属性变化，必须重新核对原记录');
  attrs.fabric_type=[{value,language_tag:language,marketplace_id:market}];
  attrs.batteries_required=[{value:false,marketplace_id:market}];
 }
 verifySkirtFabricPlan(source,result,value,market,language);
 return{source:result,fabricType:value,batteriesRequired:false,changedFields:['fabric_type','batteries_required'],
  beforeFingerprint:scope.sourceFingerprint,plannedFingerprint:fingerprint(result),
  compositionEvidence:clone(scope.composition),batteryEvidence:clone(scope.batteryEvidence),
  records:[result,...result.items].map(row=>({id:row.sku,attributes:row.extra.attributes}))};
}

export function verifySkirtFabricPlan(before,after,value,market='ATVPDKIKX0DER',language='en_US'){
 if(!before||!after||before.items?.length!==after.items?.length)fail('原刊登范围变化');
 const old=clone(before),next=clone(after),a=[old,...old.items],b=[next,...next.items];
 for(let i=0;i<a.length;i++){
  if(!same(b[i].extra?.attributes?.fabric_type,[{value,language_tag:language,marketplace_id:market}])||
     !same(b[i].extra?.attributes?.batteries_required,[{value:false,marketplace_id:market}]))fail('面料/电池回读不符');
  for(const field of ['fabric_type','batteries_required']){
   delete a[i].extra.attributes[field];delete b[i].extra.attributes[field];
  }
 }
 if(!same(old,next))fail('发现两属性之外的原记录变化，禁止保存');
 return true;
}
