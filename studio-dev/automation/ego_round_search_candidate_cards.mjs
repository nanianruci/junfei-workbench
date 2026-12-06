const task = await taskSpace(1);
const page = task.page("p21");
const rows = await page.evaluate(() =>
  [...document.querySelectorAll('a[href*="offer"]')]
    .map((a) => ({
      href: a.href,
      id: a.href.match(/offer\/(\d+)/)?.[1],
      text: a.innerText.trim().replace(/\s+/g, " ").slice(0, 260),
    }))
    .filter((x) => x.text),
);
console.log(JSON.stringify(rows.slice(0, 65), null, 2));
