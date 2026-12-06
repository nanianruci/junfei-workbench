const task = await taskSpace(1);
const page = task.page("p21");
const rows = await page.evaluate(() => {
  const els = [...document.querySelectorAll('a, [href]')];
  const out = [];
  for (const a of els) {
    const href = a.href || '';
    const text = (a.textContent || '').replace(/\s+/g, ' ').trim();
    if (text && (href.includes('detail.1688.com') || href.includes('offerId='))) out.push({text:text.slice(0,180), href:href.slice(0,500)});
  }
  return out.slice(0,200);
});
console.log(JSON.stringify(rows, null, 2));
