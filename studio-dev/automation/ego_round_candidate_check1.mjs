const task = await taskSpace(1);
const page = task.page("p17");
await page.goto("https://detail.1688.com/offer/1067242187741.html?kj_agent_plugin=niubox");
await page.waitForLoadState();
console.log({url: await page.url(), title: await page.title()});
console.log(await page.snapshot({scope:"full_page"}));
