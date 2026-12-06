const task = await taskSpace(1);
const page = task.page("p17");
const data = await page.evaluate(() => ({
  inputs:[...document.querySelectorAll('input')].map(x=>({type:x.type,placeholder:x.placeholder,value:x.value,aria:x.getAttribute('aria-label'),min:x.min,max:x.max,step:x.step,outer:x.outerHTML.slice(0,300)})).slice(0,80),
  buttons:[...document.querySelectorAll('button')].map(x=>(x.innerText||x.getAttribute('aria-label')||'').trim()).filter(Boolean).slice(-80),
  lines:document.body.innerText.split('\n').map(x=>x.trim()).filter(x=>/定制|尺寸|重量|件重|已售|¥|1\.5/.test(x)).slice(-140)
}));
console.log(JSON.stringify(data,null,2));
