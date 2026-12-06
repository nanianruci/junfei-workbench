const task = await taskSpace(1);
const page = task.page("p21");
const query = "透明PVC桌垫 23*64cm 1.5mm 定制";
await page.fill('input[name="keywords"]', query);
await page.press('input[name="keywords"]', "Enter");
await page.waitForLoadState();
const rows = await page.evaluate(() => {
 const links=[...document.querySelectorAll('a[href*="detail.1688.com/offer/"]')];
 const seen=new Set(),out=[];
 for(const a of links){const id=new URL(a.href).pathname.match(/offer\/(\d+)/)?.[1];if(!id||seen.has(id))continue;seen.add(id);let node=a;let card='';for(let i=0;i<5&&node;i++,node=node.parentElement){const t=(node.innerText||'').replace(/\s+/g,' ').trim();if(t.length>80&&t.length<900)card=t;}out.push({id,url:a.href,title:(a.innerText||'').trim(),card});}
 return {url:location.href,title:document.title,query:document.querySelector('input[name="keywords"]')?.value,rows:out.slice(0,30)};
});
console.log(JSON.stringify(rows,null,2));
