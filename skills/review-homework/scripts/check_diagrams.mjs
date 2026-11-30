// Parses every Mermaid source in data.json with Mermaid itself (the version the pages load), so a broken diagram
// fails here instead of showing its source to a reader.
//   npm i --prefix <scratch> mermaid@11.4.1 jsdom@24.1.3   (once), then
//   NODE_PATH=<scratch>/node_modules node check_diagrams.mjs <site/data.json>
import { createRequire } from "module";
import fs from "fs";
const require = createRequire(`${process.env.NODE_PATH}/`);
const { JSDOM } = require("jsdom");
const dom = new JSDOM("<!doctype html><body></body>");
globalThis.window = dom.window; globalThis.document = dom.window.document;
Object.defineProperty(globalThis, "navigator", { value: dom.window.navigator, configurable: true });
const mermaid = (await import(require.resolve("mermaid"))).default;
mermaid.initialize({ startOnLoad: false });
const found = [];
const walk = (o, where) => {
  if (Array.isArray(o)) o.forEach((v, i) => walk(v, `${where}[${i}]`));
  else if (o && typeof o === "object") for (const [k, v] of Object.entries(o)) {
    if (k === "mermaid" && typeof v === "string") found.push([where, v]);
    else walk(v, `${where}.${k}`);
  }
};
const data = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
walk(data, "data");
for (const [k, v] of Object.entries(data.diagrams || {})) found.push([`diagrams.${k}`, v]);
let bad = 0;
for (const [where, src] of found) {
  try { await mermaid.parse(src); } catch (e) { bad++; console.log("FAIL", where, String(e.message).split("\n").slice(0, 2).join(" | ")); }
}
console.log(`${found.length - bad}/${found.length} diagrams parse`);
process.exitCode = bad ? 1 : 0;
