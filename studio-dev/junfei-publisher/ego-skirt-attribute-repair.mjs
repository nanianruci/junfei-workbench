import {buildSkirtFabricPlan,fingerprint,verifiedFabric} from './ego-skirt-fabric-plan.mjs';
import {assertPublicationInput,publicationFingerprint,publicationFailureObservation} from './ego-publish-native.mjs';
import {readMainImageRepairSource,mainImageBusinessProjection} from './ego-publication-main-image.mjs';
import {submitNativeRequiredAttributesSave} from './ego-publication-required-attributes.mjs';
import {submitNativeMediaRecovery} from './ego-publication-recovery.mjs';
import {validateSchemaAttributes} from './ego-schema-validator.mjs';
import {verifyRemoteAsset} from './ego-draft-images.mjs';
const same=(a,b)=>fingerprint(a)===fingerprint(b);

function authorize(input,record,a){
 const expected=assertPublicationInput(input),d=input.destination;
 if(!a?.id||a.scope!=='repair_original_us_skirt_fabric_battery'||a.retryOriginalTaskAfterVerifiedSave!==true||
    !Number.isFinite(a.authorizedAt)||record.fingerprint!==publicationFingerprint(expected)||
    String(record.identity?.publishId)!==String(record.publishId)||String(record.sourceLink?.publishId)!==String(record.publishId)||
    String(record.sourceLink?.draftId)!==String(d.draftId))throw Error('缺少原美国裙装受理和修复身份');
 for(const[k,v]of Object.entries({accountId:input.accountId,productId:input.productId,jobId:input.jobId,
  snapshotSha256:input.sha256,publishId:String(record.publishId),draftId:String(d.draftId),marketplace:'US',countryCode:'US',
  erpAccountId:String(d.erpAccountId),marketId:String(d.marketId),destinationId:d.destinationId,store:input.store,
  parentSku:input.goods.parentSku,schemaHash:d.schemaHash}))if(String(a[k])!==String(v))throw Error('原裙装身份不符：'+k);
 if(verifiedFabric(a.composition,input.goods.sourceUrl,input)!==a.fabricType||a.batteriesRequired!==false)throw Error('已确认成分改变');
 if(record.skirtAttributeRepair&&record.skirtAttributeRepair.amendmentId!==a.id)throw Error('已有其他裙装修复journal');
}
export function verifySkirtReadback(actual,planned){
 if(!same(mainImageBusinessProjection(actual),mainImageBusinessProjection(planned)))throw Error('原任务属性或非属性业务回读不一致');
 return true;
}
function schemaIdentity(meta,frozen,a){
 if(meta.country_code!=='US'||meta.locale!=='en_US'||meta.product_type_name!=='SKIRT'||meta.hash!==a.schemaHash||
    !same(typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content,
          typeof frozen.schema_content==='string'?JSON.parse(frozen.schema_content):frozen.schema_content))throw Error('原美国裙装schema变化');
}
export async function repairNativeSkirtAttributes(page,input,record,persist,{amendment:a,schemaObservation,adapters={}}){
 authorize(input,record,a);
 const api={read:readMainImageRepairSource,save:submitNativeRequiredAttributesSave,retry:submitNativeMediaRecovery,
  validate:validateSchemaAttributes,remote:verifyRemoteAsset,...adapters};
 const runtimeInput={...input,runtime:a.runtime};
 let observed=await api.read(page,runtimeInput,a.publishId);schemaIdentity(observed.meta,schemaObservation,a);
 let j=record.skirtAttributeRepair;
 if(!j){
  if(fingerprint(observed.response.data)!==a.sourceFingerprint)throw Error('原记录已变化，未保存');
  const plan=buildSkirtFabricPlan(observed.response.data,input,observed.meta,a);
  j=record.skirtAttributeRepair={amendmentId:a.id,publishId:a.publishId,phase:'preflight',createdAt:new Date().toISOString(),
   originalAcceptedIdentity:structuredClone(record.identity),originalFailureObservation:structuredClone(record.latestObservation),
   beforeSource:structuredClone(observed.response.data),plannedSource:plan.source,confirmation:structuredClone(a.composition),retry:{}};
  await persist();
 }
 const rows=s=>[s,...s.items].map(r=>({id:r.sku,attributes:r.extra.attributes}));
 const validate=async(s)=>{const proof=await api.validate(observed.meta,rows(s),runtimeInput);if(!proof.passed||proof.checkedCount!==input.goodsItems.length+1||proof.schemaHash!==a.schemaHash)throw Error('原父子完整schema未通过');return proof;};
 if(!j.saveIntent){
  if(fingerprint(observed.response.data)!==a.sourceFingerprint)throw Error('保存前原记录变化');
  j.schemaValidationBeforeSave=await validate(j.plannedSource);await persist();
  j.remoteChecks=[];for(const asset of new Map(input.assets.map(a=>[a.sha256,a])).values()){
   const url=input.urls[asset.sha256],proof=await api.remote(url,asset);if(proof.sha256!==asset.sha256||!(proof.bytes>0))throw Error('原图片哈希不符');
   j.remoteChecks.push({url,sha256:asset.sha256,proof});await persist();
  }
  const fresh=await api.read(page,runtimeInput,a.publishId);schemaIdentity(fresh.meta,schemaObservation,a);
  if(fingerprint(fresh.response.data)!==a.sourceFingerprint)throw Error('点击前原记录变化');
  const armSaveIntent=async()=>{if(j.saveIntent)throw Error('原保存意图已存在');j.saveIntent={publishId:a.publishId,armedAt:new Date().toISOString(),scope:'one_original_task_native_save'};j.phase='save_unknown';await persist();};
  try{await api.save(page,runtimeInput,{requiredAttributeRepair:j},persist,{source:j.beforeSource,planned:j.plannedSource,amendment:a,armSaveIntent});}
  catch(error){j.lastSaveError=String(error.message);await persist();throw error;}
  observed=await api.read(page,runtimeInput,a.publishId);schemaIdentity(observed.meta,schemaObservation,a);
 }
 verifySkirtReadback(observed.response.data,j.plannedSource);
 j.schemaValidationAfterSave=await validate(observed.response.data);j.saveVerified=true;j.phase='save_verified';await persist();
 if(j.retry.intent)return record;
 let failure;try{failure=publicationFailureObservation(observed.response,input,a.publishId);}catch(error){if(error.code!=='ERP_PUBLICATION_PENDING')throw error;}
 if(!failure){j.retry.consumedWithoutWrite=true;j.retry.phase='source_no_longer_failed';await persist();return record;}
 if(failure.acceptedCount!==0||failure.childCount!==input.goodsItems.length||failure.messageCount!==input.goodsItems.length+2||
    failure.children.some(x=>x.status!=='failed'||x.messages.some(m=>String(m.code)!=='90004200')))throw Error('重试前失败范围变化');
 const armIntent=async()=>{if(j.retry.intent)throw Error('原刊登重试意图已存在');j.retry.intent={publishId:a.publishId,armedAt:new Date().toISOString(),scope:'original_family_all_children'};j.retry.phase='retry_unknown';await persist();};
 try{await api.retry(page,runtimeInput,{publishId:a.publishId,mediaRecovery:j.retry},persist,{armIntent});}
 catch(error){j.retry.lastError=String(error.message);await persist();throw error;}
 const sent=j.retry.nativeRequests?.[0];if(j.retry.nativeRequests?.length!==1||sent.response?.httpStatus!==200||sent.response.body?.code!==0)throw Error('原任务重试结果未知，只回读原ID');
 j.retry.requestAccepted=true;j.retry.phase='retry_acknowledged';j.phase='retry_acknowledged';await persist();return record;
}

// Applied only while preparing the original, not-yet-saved UK copy. Historic
// US input and accepted evidence stay immutable; migration records this basis.
export function applyConfirmedSkirtTargetAttributes(attrs,input,meta,target){
 const a=input.publicationSkirtAttributeRepair;if(!a)return attrs;
 if(a.scope!=='repair_original_us_skirt_fabric_battery'||a.accountId!==input.accountId||a.productId!==input.productId||
    a.jobId!==input.jobId||a.snapshotSha256!==input.sha256||a.parentSku!==input.goods.parentSku||
    meta.country_code!=='GB'||meta.product_type_name!=='SKIRT'||target.countryCode!=='GB')throw Error('英国成分传播身份不符');
 const fabric=verifiedFabric(a.composition,input.goods.sourceUrl,input);if(fabric!==a.fabricType)throw Error('确认成分变化');
 const schema=typeof meta.schema_content==='string'?JSON.parse(meta.schema_content):meta.schema_content,p=schema.properties,
  market=target.marketplaceId,language=target.languageTag,result=structuredClone(attrs);
 if(!p.fabric_type?.items?.properties?.value||p.batteries_required?.items?.properties?.value?.type!=='boolean')throw Error('英国实际裙装schema没有对应字段');
 result.fabric_type=[{value:fabric,language_tag:language,marketplace_id:market}];
 result.batteries_required=[{value:false,marketplace_id:market}];
 const textAllowed=(definition,value)=>definition?.type==='string'&&(!definition.maxLength||value.length<=definition.maxLength)&&
  (!definition.enum||definition.enum.includes(value))&&(!definition.anyOf||definition.anyOf.some(d=>d.type==='string'&&!d.enum||d.enum?.includes(value)));
 const putText=(key,value)=>{
  if(!textAllowed(p[key]?.items?.properties?.value,value))throw Error('英国实际schema不接受有依据的文本字段：'+key);
  const target=[{value,language_tag:language,marketplace_id:market}];
  if(result[key]&&!same(result[key],target))throw Error('英国已有属性与冻结事实冲突：'+key);
  result[key]=target;
 };
 putText('manufacturer',input.goods.manufacturer);putText('item_type_name','Skirt');
 if(!result.weave_type)putText('weave_type','Not specified by supplier');
 const nested=(key,value)=>{
  if(!textAllowed(p[key]?.items?.properties?.material?.items?.properties?.value,value))throw Error('英国材质schema没有允许的真实说明：'+key);
  return[{material:[{value,language_tag:language}],marketplace_id:market}];
 };
 const outer=a.composition.kind==='bound_supplier_declared_composition'?'Synthetic':fabric;
 if(result.outer?.[0]?.material?.[0]){
  if(a.composition.kind==='bound_supplier_declared_composition'&&result.outer[0].material[0].value!=='Synthetic')throw Error('英国外层材质与冻结分类冲突');
  result.outer[0].material[0].value=outer;
 }else result.outer=nested('outer',outer);
 if(!result.inner)result.inner=nested('inner','Separate lining material not specified by supplier');
 return result;
}
