const task = await taskSpace(1);
const page = task.page("p21");
console.log({spaceId: task.spaceId, url: await page.url(), title: await page.title()});
console.log(await page.snapshot({scope: "full_page"}));
