// Confirm the observed native Copy dialog and preserve the user's identifiers.
export async function confirmNativeCopyDialog(page,publishId,record,persist){
 const selector='[role="dialog"].amazon-copy-product-dialog';
 await page.waitForFunction(()=>!![...document.querySelectorAll('[role="dialog"].amazon-copy-product-dialog')].find(e=>e.getBoundingClientRect().width)||window.__nativeCopyWrite?.requests?.length>0,undefined,{timeout:10000});
 const inspect=()=>{
  const dialogs=[...document.querySelectorAll('[role="dialog"].amazon-copy-product-dialog')].filter(e=>e.getBoundingClientRect().width);
  if(!dialogs.length)return {legacy:true};if(dialogs.length!==1)throw Error('原生复制弹窗不唯一');
  let v;for(let e=dialogs[0];e&&!v;e=e.parentElement){for(let c=e.__vue__;c;c=c.$parent)if(c.$options?.name==='AmazonCopyProductDialog'){v=c;break;}}
  if(!v)throw Error('原生复制弹窗身份未知');
  return {legacy:false,type:v.type,ids:[...v.ids].map(String),randomIdentifiers:v.random_identifiers,saving:v.saving,checked:dialogs[0].querySelector('input[type="checkbox"]')?.checked};
 };
 let state=await page.evaluate(inspect);if(state.legacy)return;
 const requireIdentity=()=>{if(state.type!=='publish'||state.ids.length!==1||state.ids[0]!==String(publishId)||state.saving)throw Error('复制确认弹窗的源记录或状态不符');};requireIdentity();
 if(state.randomIdentifiers===true){await page.click(selector+' label.el-checkbox',{label:'保留原父子SKU和标识符'});state=await page.evaluate(inspect);requireIdentity();}
 if(state.randomIdentifiers!==false||state.checked!==false)throw Error('未确认关闭随机UPC及SKU，停止复制');
 record.copyConfirmation={version:'native-copy-dialog-v1',sourcePublishId:String(publishId),randomIdentifiers:false,phase:'before_confirm',checkedAt:new Date().toISOString()};await persist();
 await page.click(selector+' button:has-text("确认复制")',{label:'确认复制原商品到草稿箱'});
 record.copyConfirmation.phase='confirmation_clicked';await persist();
}
