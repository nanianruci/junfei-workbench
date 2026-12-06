// Original-record MAIN correction. No new draft, SKU, ASIN or publication.
import {patchMainImageSavePayload} from './ego-publication-main-image.mjs';
const clone=x=>structuredClone(x);

export function assertMainCompliancePlan(plan){
 const s=plan.source,rows=s?.items||[],expected=plan.originalSkus||[],targets=plan.targetSkus||[];
 if(!s||String(s.id)!==String(plan.recordId)||String(s.uid)!==String(plan.erpUserId)||String(s.market_id)!==String(plan.marketId)||
  s.country_code!==plan.countryCode||s.sku!==plan.parentSku||rows.length!==expected.length||new Set(expected).size!==expected.length||
  JSON.stringify(rows.map(r=>r.sku).sort())!==JSON.stringify([...expected].sort())||!targets.length||new Set(targets).size!==targets.length||
  targets.some(sku=>!expected.includes(sku))||!/^https:\/\/junfeikuajing\.oss-[a-z0-9-]+\.aliyuncs\.com\/u\/[0-9]+\//.test(plan.newMainUrl||'')||
  plan.review?.blocking!==false||plan.review?.mainPureWhiteBackground!==true||plan.review?.mainNoTextOrWatermark!==true||
  !/^[a-f0-9]{64}$/.test(plan.newAssetSha256||''))throw Error('原MAIN修复缺少实际账号、原SKU、已核实新图或原记录身份');
 if(!new URL(plan.newMainUrl).pathname.startsWith('/u/'+plan.erpUserId+'/'))throw Error('新主图对象不属于原ERP账号');
 return plan;
}

export function patchOnlineMainCompliance(body,plan){
 const cp=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x));
 const canonical=x=>Array.isArray(x)?x.map(canonical):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x;
 const same=(a,b)=>JSON.stringify(canonical(a))===JSON.stringify(canonical(b));
 const text=x=>typeof x==='string'?x.replace(/<br\s*\/?\s*>/gi,'\n').replace(/\r\n/g,'\n'):x;
 const parentKeys=['cost_price','list_price','price','title','quantity','id','keywords','product_description','bullet_point','market_id','main_image','images','items','publish'];
 const childKeys=['id','keywords','title','product_description','bullet_point','sku','main_image','images','list_price','cost_price','price','quantity','variation'];
 const exact=(v,keys)=>same(Object.keys(v||{}).sort(),[...keys].sort());
 const s=plan.source;if(!exact(body,parentKeys)||String(body.id)!==String(s.id)||body.publish!==true||body.items.length!==s.items.length)throw Error('原线上请求结构或记录已变化');
 const fields=['keywords','product_description','bullet_point','images'];
 const original=(row,k)=>k==='variation'?row.variation??Object.fromEntries(Object.values(plan.variationFields||{}).map(path=>[path,path.split('.').reduce((v,key)=>v?.[key],row.extra?.attributes)])):fields.includes(k)?row.extra?.[k]:row[k];
 const preserved=(actual,proposed,key)=>{if(!same(text(actual),text(proposed))&&!(actual==null&&(proposed==null||proposed==='')))throw Error('线上保存出现原业务变化 '+key);return cp(actual??null);};
 const out=cp(body);
 for(const k of parentKeys){if(['items','images','publish'].includes(k))continue;out[k]=preserved(original(s,k),body[k],k);}
 // Native editor displays a union of all images. Keep the original stored
 // parent cover; every child already has explicit MAIN plus six secondaries.
 const allowed=new Set([s.main_image,...(s.extra?.images||[]),...s.items.flatMap(r=>[r.main_image,...(r.extra?.images||[])])]);
 if(!Array.isArray(body.images)||body.images.some(u=>!allowed.has(u)))throw Error('线上预览出现非原图库');
 out.images=cp(s.extra?.images||[]);
 const used=new Set();out.items=body.items.map(row=>{
  if(!exact(row,childKeys))throw Error('线上原子体字段范围变化');
  const old=s.items.find(r=>String(r.id)===String(row.id)&&r.sku===row.sku);
  if(!old||used.has(old.sku))throw Error('线上原SKU身份变化');used.add(old.sku);
  const next=cp(row);for(const k of childKeys)next[k]=preserved(original(old,k),row[k],row.sku+' '+k);
  if(plan.targetSkus.includes(old.sku))next.main_image=plan.newMainUrl;
  return next;
 });return out;
}

export function patchPublishMainCompliance(body,plan){
 const out=patchMainImageSavePayload(body,{...plan,failedChildId:'none',failedSku:'none',mainImageUrl:'none',
  preserveEmptyParentPartNumber:true,preserveDerivedModelSku:true});
 for(const row of out.items)if(plan.targetSkus.includes(row.sku)){
  const old=plan.source.items.find(r=>r.sku===row.sku);
  if(row.images?.length!==7||row.images[0]!==old.main_image)throw Error('原七图MAIN顺序不符');
  row.main_image=plan.newMainUrl;row.images[0]=plan.newMainUrl;
  row.attributes.main_product_image_locator=[{media_location:plan.newMainUrl,marketplace_id:plan.marketplaceId}];
 }return out;
}

function installBody(plan){
 if(window.__originalMainCompliance)throw Error('已有原主图修复护栏');
 const open=XMLHttpRequest.prototype.open,send=XMLHttpRequest.prototype.send,fetch=window.fetch,targets=new WeakMap();
 const state={open,send,fetch,requests:[],error:null,guardId:plan.guardId};window.__originalMainCompliance=state;
 XMLHttpRequest.prototype.open=function(m,u,...rest){targets.set(this,{method:String(m).toUpperCase(),url:new URL(u,location.href).href});return open.call(this,m,u,...rest);};
 XMLHttpRequest.prototype.send=function(body){const q=targets.get(this);if(!q||['GET','HEAD'].includes(q.method))return send.call(this,body);
  try{if(q.method!=='POST'||q.url!==plan.endpoint||state.requests.length)throw Error('拦截非原记录或重复主图保存');
   const payload=plan.site==='online'?patchOnlineMainCompliance(JSON.parse(body),plan):patchPublishMainCompliance(JSON.parse(body),plan);
   const request={...q,payload,sentAt:new Date().toISOString(),response:null};state.requests.push(request);
   this.addEventListener('loadend',()=>{let value;try{value=JSON.parse(this.responseText);}catch{}request.response={httpStatus:this.status,body:value};},{once:true});
   return send.call(this,JSON.stringify(payload));
  }catch(error){state.error=error.message;throw error;}};
 window.fetch=function(input,init){if(!['GET','HEAD'].includes(String(init?.method||input?.method||'GET').toUpperCase())){state.error='拦截非原XHR写入';return Promise.reject(Error(state.error));}return fetch.apply(this,arguments);};
 return{installed:true,guardId:state.guardId};
}
export const installMainComplianceGuard=new Function('plan',
 'const patchMainImageSavePayload='+patchMainImageSavePayload.toString()+';const patchOnlineMainCompliance='+patchOnlineMainCompliance.toString()+
 ';const patchPublishMainCompliance='+patchPublishMainCompliance.toString()+';return ('+installBody.toString()+')(plan);');

export async function saveOriginalMainCompliance(page,plan,journal,persist){
 assertMainCompliancePlan(plan);
 if(journal.intent)throw Error('原主图保存已有意图，只回读原记录，不重发');
 await page.waitForFunction(site=>{const label=site==='online'?'保存并同步到线上':'保存';return [...document.querySelectorAll('button')].filter(e=>{const r=e.getBoundingClientRect();return e.innerText.trim()===label&&!e.disabled&&r.width&&r.height&&r.top>=0&&r.bottom<=innerHeight;}).length===1;},plan.site,{timeout:45000});
 journal.intent={at:new Date().toISOString(),recordId:plan.recordId,site:plan.site,targetSkus:clone(plan.targetSkus),newMainUrl:plan.newMainUrl,newAssetSha256:plan.newAssetSha256};await persist();
 await page.evaluate(installMainComplianceGuard,plan);
 try{
  const selector=await page.evaluate(site=>{const label=site==='online'?'保存并同步到线上':'保存';const buttons=[...document.querySelectorAll('button')].filter(e=>{const r=e.getBoundingClientRect();return e.innerText.trim()===label&&!e.disabled&&r.width&&r.height&&r.top>=0&&r.bottom<=innerHeight;});if(buttons.length!==1)throw Error('当前视口原保存按钮不唯一');buttons[0].setAttribute('data-original-main-save','true');return '[data-original-main-save]';},plan.site);
  await page.click(selector);
  await page.waitForFunction(()=>window.__originalMainCompliance?.requests.some(r=>r.response)||window.__originalMainCompliance?.error||[...document.querySelectorAll('.el-message-box')].some(e=>e.getClientRects().length),undefined,{timeout:25000});
  const dialogs=await page.evaluate(()=>[...document.querySelectorAll('.el-message-box')].filter(e=>e.getClientRects().length).map(e=>e.innerText));
  if(dialogs.length){
   if(dialogs.length!==1||!dialogs[0].includes('不在亚马逊选项中。确定要保存吗？')||/发布|删除/.test(dialogs[0]))throw Error('原主图保存出现未知确认');
   journal.enumConfirmation=dialogs[0];await persist();
   const selector=await page.evaluate(()=>{const box=[...document.querySelectorAll('.el-message-box')].find(e=>e.getClientRects().length);const buttons=[...box.querySelectorAll('button')].filter(e=>e.innerText.trim()==='确定');if(buttons.length!==1)throw Error('确认按钮不唯一');buttons[0].setAttribute('data-original-main-compliance-confirm','true');return '[data-original-main-compliance-confirm]';});
   await page.focus(selector);await page.press(selector,'Enter');
   await page.waitForFunction(()=>window.__originalMainCompliance?.requests.some(r=>r.response)||window.__originalMainCompliance?.error,undefined,{timeout:25000});
  }
 }finally{
  const result=await page.evaluate(()=>{const s=window.__originalMainCompliance;return{requests:s.requests,error:s.error};});
  Object.assign(journal,result);await persist();
  await page.evaluate(()=>{const s=window.__originalMainCompliance;XMLHttpRequest.prototype.open=s.open;XMLHttpRequest.prototype.send=s.send;window.fetch=s.fetch;delete window.__originalMainCompliance;});
 }
 if(journal.error||journal.requests?.length!==1||journal.requests[0].response?.httpStatus!==200||journal.requests[0].response?.body?.code!==0)throw Error(journal.error||'原主图保存结果未知，只回读原记录');
 journal.responseAccepted=true;await persist();return journal;
}
