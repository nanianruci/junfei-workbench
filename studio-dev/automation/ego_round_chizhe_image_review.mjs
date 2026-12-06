const task = await taskSpace(1);
const page = task.page("p17");
await page.goto("https://detail.1688.com/offer/931133337429.html?kj_agent_plugin=niubox");
await page.waitForLoadState();
const path = "C:/Users/ExampleUser00/Documents/ChatGPT/亚马逊Listing编辑作图/automation/data/pvc-supplier-931133337429-page-20261102.png";
await page.screenshot({ path, fullPage: false });
const data = await page.evaluate(() => ({
  url: location.href,
  images: [...document.images].slice(0, 30).map((img) => ({ src: img.currentSrc || img.src, alt: img.alt, width: img.naturalWidth, height: img.naturalHeight })).filter((x) => x.src),
  visibleImageText: [...document.querySelectorAll("img")].map((x) => x.alt).filter(Boolean).slice(0, 30),
}));
console.log(JSON.stringify({ screenshot: path, ...data }, null, 2));
