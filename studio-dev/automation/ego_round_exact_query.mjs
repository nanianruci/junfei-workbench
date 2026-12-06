const task = await taskSpace(1);
const page = task.page("p21");
await page.goto("https://s.1688.com/selloffer/offer_search.htm?keywords=%E9%80%8F%E6%98%8EPVC%E6%A1%8C%E5%9E%AB%2022.86x63.5%201.5mm");
await page.waitForLoadState();
const data = await page.evaluate(() => {
 const links=[...document.querySelectorAll('a[href*="detail.1688.com/offer/"]')];
 const seen=new Set(); const rows=[];
 for(const a of links){
  const u=new URL(a.href); const id=u.pathname.match(/offer\/(\d+)/)?.[1]; if(!id||seen.has(id))continue;seen.add(id);
  let n=a; let best=null;
  for(let i=0;i<6&&n;i++,n=n.parentElement){const t=(n.innerText||'').replace(/\s+/g,' ').trim(); if(t.length>100&&t.length<1200){best={tag:n.tagName,cls:String(n.className||'').slice(0,100),text:t};}}
  rows.push({id,url:a.href,title:(a.innerText||'').trim(),card:best?.text||''});
 }
 return {title:document.title,query:document.querySelector('input[name=keywords]')?.value,count:rows.length,rows:rows.slice(0,35)};
});
console.log(JSON.stringify(data,null,2));
