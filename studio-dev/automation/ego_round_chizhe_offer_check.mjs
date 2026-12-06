const task=await taskSpace(1);const page=task.page("p17");
await page.goto("https://detail.1688.com/offer/931133337429.html?kj_agent_plugin=niubox");await page.waitForLoadState();
const data=await page.evaluate(()=>({url:location.href,title:document.title,text:document.body.innerText.replace(/\s+/g,' ').slice(0,19000),inputs:[...document.querySelectorAll('input')].map(x=>({placeholder:x.placeholder,value:x.value,step:x.step})).slice(0,40)}));
console.log(JSON.stringify(data,null,2));
