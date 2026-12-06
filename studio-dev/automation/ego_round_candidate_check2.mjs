const task = await taskSpace(1);
const page = task.page("p17");
await page.goto("https://detail.1688.com/offer/1064725370449.html?kj_agent_plugin=niubox");
await page.waitForLoadState();
const text = await page.evaluate(() => document.body.innerText.replace(/\s+/g,' ').slice(0,16000));
console.log({url:await page.url(),title:await page.title(),text});
