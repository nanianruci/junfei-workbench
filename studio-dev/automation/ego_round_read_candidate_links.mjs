const task=await taskSpace(1);const page=task.page("p21");
const rows=await page.evaluate(()=>[...document.querySelectorAll('[class*="gridCell"]')].slice(0,12).map((el,i)=>({i,cls:String(el.className||'').slice(0,120),text:(el.innerText||'').replace(/\s+/g,' ').trim().slice(0,420),anchors:[...el.querySelectorAll('a')].map(a=>({text:(a.innerText||'').trim().slice(0,100),href:a.href,attrs:[...a.attributes].reduce((o,x)=>(o[x.name]=x.value.slice(0,300),o),{})})),attrs:[...el.attributes].reduce((o,x)=>(o[x.name]=x.value.slice(0,500),o),{})})));
console.log(JSON.stringify(rows,null,2));
