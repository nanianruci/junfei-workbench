// Saved credentials stay out of normal settings responses; reveal only on an eye click.
const beforePersistentSecretDisplay=renderSettings;
renderSettings=async function(){
 await beforePersistentSecretDisplay();
 if(view!=='settings')return;
 for(const [id,service,statusId] of [['apiKey','deepseek','keyState'],['imageKey','apimart','imageKeyStatus']]){
  const input=document.getElementById(id),status=document.getElementById(statusId);if(!input||!status||input.disabled)continue;
  const eye=input.parentElement.querySelector('button');
  const update=()=>{const saved=/已配置|已保存|已加密保存/.test(status.textContent)&&!/尚未|已清除/.test(status.textContent);input.dataset.saved=String(saved);input.placeholder=saved?'•••••••• 已保存（点击眼睛查看）':'填写密钥';if(!saved){input.value='';input.type='password'}if(service==='deepseek'&&status.textContent.includes('不回传浏览器'))status.textContent='✓ 密钥已配置（点击眼睛可查看）'};
  const observer=new MutationObserver(update);observer.observe(status,{childList:true,characterData:true,subtree:true});update();
  if(!eye)continue;
  eye.onclick=async()=>{const show=input.type==='password';eye.disabled=true;try{if(show&&!input.value&&input.dataset.saved==='true'){const r=await fetch('/api/credentials/reveal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({service})});const d=await r.json();if(!r.ok)throw Error(d.error||'查看密钥失败');if(!input.isConnected)return;input.value=d.key}input.type=show?'text':'password';eye.setAttribute('aria-pressed',String(show));eye.setAttribute('aria-label',show?'隐藏密钥':'显示密钥');eye.title=show?'隐藏密钥':'显示密钥'}catch(e){toast(e.message)}finally{eye.disabled=false}};
 }
};
