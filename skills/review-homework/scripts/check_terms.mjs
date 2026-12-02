// Glossary links, checked in a browser: every page links glossary terms, and following one lands on its entry.
//
//   NODE_PATH=$(npm root -g) node scripts/check_terms.mjs http://127.0.0.1:8765 [pages...]
//
// For each page (default: index.html and every s<n>.html the home page links to): counts its term links, then follows
// the first one and checks the glossary entry it names ends up on screen, below the sticky nav. On the home page it
// also follows a domain map box. Fails on a page with no term link, a link to an entry that does not exist, or a jump
// that leaves its entry off screen or under the nav.
import { createRequire } from "module";
const { chromium } = createRequire(import.meta.url)("playwright");   // NODE_PATH reaches require, not import

const [base, ...given] = process.argv.slice(2);
if (!base) { console.error("usage: check_terms.mjs <base url> [pages...]"); process.exit(2); }
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
const errors = [];
page.on("pageerror", e => errors.push(String(e)));
const problems = [];

async function settle() { await page.waitForLoadState("networkidle"); await page.waitForTimeout(900); }
async function landed(label) {
  const id = decodeURIComponent(new URL(page.url()).hash.slice(1));
  const where = await page.evaluate(id => {
    const el = document.getElementById(id), nav = document.querySelector(".nav");
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return { top: Math.round(r.top), nav: Math.round(nav ? nav.getBoundingClientRect().bottom : 0), height: innerHeight };
  }, id);
  if (!where) problems.push(`${label}: #${id} does not exist`);
  else if (where.top < where.nav || where.top > where.height - 40) problems.push(`${label}: #${id} at ${where.top}px (nav ends ${where.nav}px, view ${where.height}px)`);
  else console.log(`  ok ${label} -> #${id} at ${where.top}px`);
}

await page.goto(`${base}/index.html`); await settle();
const pages = given.length ? given : ["index.html", ...await page.$$eval(".map a.card", as => as.map(a => a.getAttribute("href")))];
for (const p of pages) {
  await page.goto(`${base}/${p}`); await settle();
  const terms = await page.$$eval("a.term", as => as.map(a => a.getAttribute("href")));
  console.log(`${p}: ${terms.length} term links`);
  if (!terms.length) { problems.push(`${p}: no term links`); continue; }
  await page.locator("a.term").first().click();
  await settle();
  await landed(`${p} first term`);
  if (p === "index.html") {
    await page.goto(`${base}/index.html`); await settle();
    const box = page.locator(".domainmap a.dm-box").first();
    if (await box.count()) { await box.click(); await page.waitForTimeout(900); await landed("domain map box"); }
  }
}
await browser.close();
for (const e of errors) problems.push(`script error: ${e}`);
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log("glossary links: clean");
