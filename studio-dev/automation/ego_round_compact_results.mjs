const task=await taskSpace(1);const page=task.page("p21");
const data=await page.evaluate(()=>{const rows=[...document.querySelectorAll('[data-complete-offer-id]')].map(el=>{const a=el.querySelector('a.offerCard,[class*=offerCard]');return{id:el.getAttribute('data-complete-offer-id'),url:a?.href||null,text:(el.innerText||'').replace(/\s+/g,' ').trim().slice(0,300)}}).filter(x=>x.id);return{query:document.querySelector('input[name=keywords]')?.value,url:location.href,count:rows.length,rows};});
console.log(JSON.stringify(data,null,2));
