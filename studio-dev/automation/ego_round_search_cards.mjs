const task=await taskSpace(1);const page=task.page("p21");
const data=await page.evaluate(()=>{
 const nodes=[...document.querySelectorAll('a,div,li')];const out=[];const seen=new Set();
 for(const e of nodes){const t=(e.innerText||'').replace(/\s+/g,' ').trim();if(t.length<120||t.length>500||!(/桌垫|桌布|PVC/i.test(t))||!/¥|元/.test(t)||!/(公司|工厂|商行|日用品)/.test(t))continue;
 const key=t.slice(0,220);if(seen.has(key))continue;seen.add(key);out.push({tag:e.tagName,cls:String(e.className||'').slice(0,90),text:t.slice(0,350),href:e.href||null});if(out.length>=30)break;}
 return {query:document.querySelector('input[name=keywords]')?.value,title:document.title,items:out};
});console.log(JSON.stringify(data,null,2));
