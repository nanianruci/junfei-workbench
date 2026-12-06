const task = await taskSpace(1);
const page = task.page("p17");
await page.goto("https://detail.1688.com/offer/952542058876.html?kj_agent_plugin=niubox");
await page.waitForLoadState();
const result = await page.evaluate(() => {
  const text = document.body.innerText.replace(/\s+/g, " ");
  const terms = ["商品信息", "颜色", "尺寸", "包装信息", "商品件重", "联系客服定制尺寸", "全网销量", "运费"];
  return {
    url: location.href,
    title: document.title,
    titleText: text.slice(0, 1500),
    excerpts: terms.map((term) => {
      const i = text.indexOf(term);
      return { term, excerpt: i >= 0 ? text.slice(Math.max(0, i - 80), i + 1900) : null };
    }),
  };
});
console.log(JSON.stringify(result, null, 2));
