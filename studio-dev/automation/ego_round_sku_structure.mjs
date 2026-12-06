const task = await taskSpace(1);
const page = task.page("p17");
const info = await page.evaluate(() => {
 const all=[...document.querySelectorAll('body *')];
 const hits=all.filter(e=>e.children.length===0 && /定制尺寸【支持一件代发】/.test(e.textContent||''));
 return hits.slice(-8).map(e=>{let a=e;const xs=[];for(let i=0;i<5&&a;i++,a=a.parentElement)xs.push({tag:a.tagName,cls:String(a.className||'').slice(0,160),text:(a.innerText||'').replace(/\s+/g,' ').slice(0,500),html:a.outerHTML.slice(0,1100)});return xs;});
});
console.log(JSON.stringify(info,null,2));
