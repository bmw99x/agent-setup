// Loads every page at laptop and phone widths, light and dark; reports what a reader would trip on, and saves
// screenshots to look at. Serve the site first (python3 -m http.server 8765 --bind 127.0.0.1, as a background task).
//   NODE_PATH=$(npm root -g) node dogfood.mjs http://127.0.0.1:8765 <shots dir> <site dir>
// Fails a page on: a script error, a diagram that did not render, sideways page scroll, diagram text under 10px,
// an empty main area, text characters garbled by a missing charset (Â, Ã, â€).
import { createRequire } from "module";
const { chromium } = createRequire(`${process.env.NODE_PATH}/`)("playwright");  // the global install; ESM ignores NODE_PATH
import fs from "fs";
const [BASE, OUT, SITE] = process.argv.slice(2);
const D = JSON.parse(fs.readFileSync(`${SITE}/data.json`, "utf8"));
const tables = Object.keys(D.tables || {});
const pages = ["index.html", ...D.sittings.map(s => `s${s.n}.html`), ...(tables.length ? ["tables.html", ...tables.map(t => `tables.html#${t.replace(/_/g, "-")}`)] : [])];
const views = [["laptop", 1280, 860], ["phone", 390, 844]];
const browser = await chromium.launch();
const problems = [];
for (const scheme of ["light", "dark"]) for (const [vname, w, h] of views) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, colorScheme: scheme });
  for (const p of pages) {
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", e => errs.push("pageerror: " + e.message));
    page.on("console", m => { if (m.type() === "error") errs.push("console: " + m.text()); });
    await page.goto(`${BASE}/${p}`, { waitUntil: "networkidle" });
    await page.waitForTimeout(1500);
    const r = await page.evaluate(() => {
      const mm = [...document.querySelectorAll(".mm")];
      const failed = mm.filter(m => !m.querySelector("svg")).length;
      let smallest = 99, where = "";
      for (const t of document.querySelectorAll(".mm svg text, .mm svg foreignObject span")) {
        if (!t.textContent.trim()) continue;
        const svg = t.closest("svg"), vb = svg.viewBox.baseVal;
        const scale = vb && vb.width ? svg.getBoundingClientRect().width / vb.width : 1;
        const px = (parseFloat(getComputedStyle(t).fontSize) || 0) * scale;
        if (px && px < smallest) { smallest = px; where = t.textContent.trim().slice(0, 30); }
      }
      const overflow = document.scrollingElement.scrollWidth - innerWidth;
      const empty = [...document.querySelectorAll("#main, #tview, #map, #eps")].filter(e => !e.textContent.trim()).map(e => e.id);
      const garbled = /Â|Ã|â€/.test(document.body.innerText);
      return { diagrams: mm.length, failed, smallest: Math.round(smallest * 10) / 10, where, overflow, empty, garbled };
    });
    const tag = `${scheme}/${vname}/${p}`;
    if (errs.length) problems.push(`${tag}: ${errs.slice(0, 3).join(" ; ")}`);
    if (r.failed) problems.push(`${tag}: ${r.failed} of ${r.diagrams} diagrams did not render`);
    if (r.overflow > 1) problems.push(`${tag}: page scrolls sideways by ${r.overflow}px`);
    if (r.diagrams && r.smallest < 10) problems.push(`${tag}: diagram text renders at ${r.smallest}px ("${r.where}")`);
    if (r.empty.length) problems.push(`${tag}: empty ${r.empty.join(",")}`);
    if (r.garbled) problems.push(`${tag}: garbled characters (a page or stylesheet without a charset)`);
    if (scheme === "light" || p === "index.html") await page.screenshot({ path: `${OUT}/${scheme}-${vname}-${p.replace(/[#.]/g, "_")}.png`, fullPage: true });
    await page.close();
  }
  await ctx.close();
}
await browser.close();
console.log(problems.length ? problems.join("\n") : "no problems found");
process.exitCode = problems.length ? 1 : 0;
