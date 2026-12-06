// Amazon's actual UK15072281 and US15072059 COAT responses 90220 require this parent field although
// the ERP's f1ada230e9a3b427 JSON Schema omits it from top-level required.
// This is a pre-submit check, never an automatic assertion that an item has
// no batteries. A supplied true value must likewise come from product facts.
export function checkKnownParentRequirements(response,input){
 const data=response?.data;
 const applies=['GB','US'].includes(data?.country_code)&&data?.product_type_name==='COAT';
 if(!applies)return {checked:true,rule:'uk-coat-parent-battery-90220-v1',applicable:false};
 if(data.sku!==input?.goods?.parentSku||String(data.uid)!==String(input?.destination?.erpAccountId)||
    String(data.market_id)!==String(input?.destination?.marketId)||input?.destination?.countryCode!==data.country_code){
  throw Error('父体必填检查的原SKU、ERP账号或站点不符');
 }
 const attrs=data.extra?.attributes,values=attrs?.batteries_required;
 if(!Array.isArray(values)||values.length!==1||typeof values[0]?.value!=='boolean'||
    values[0].marketplace_id!==input.destination.marketplaceId){
  const error=Error(data.country_code+' COAT父体缺少真实 batteries_required 布尔值；Amazon曾返回90220，先保存回读再发布');
  error.code='PARENT_REQUIRED_ATTRIBUTE_MISSING';error.attributeName='batteries_required';error.sku=data.sku;
  throw error;
 }
 return {checked:true,rule:data.country_code==='GB'?'uk-coat-parent-battery-90220-v1':'us-coat-parent-battery-90220-v1',applicable:true,parentSku:data.sku,
  batteriesRequired:values[0].value,marketplaceId:values[0].marketplace_id,
  scope:'known_actual_amazon_parent_requirement',amazonRelationshipVerified:false};
}
