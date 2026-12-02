{
const ATTRS = (document.getElementById("attrs") || document.body).dataset;  // the overview is wrapped, so its attributes sit on #attrs
const PAGE = ATTRS.page;          // overview | piece | tables | handson
const PIECE = +(ATTRS.n || 0);
const esc = t => String(t ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const $ = s => document.querySelector(s);
const store = {get(k, d){try{return JSON.parse(localStorage.getItem(k)) ?? d}catch{return d}}, set(k, v){try{localStorage.setItem(k, JSON.stringify(v))}catch{}}};
let KEY = "review-homework", state = {done: [], seen: []};
const save = () => store.set(KEY, state);
const dark = () => { const t = document.documentElement.dataset.theme; return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; };
const pips = effort => `<span class="pips" aria-label="effort ${effort} of 4">${"●".repeat(effort)}<s>${"●".repeat(4 - effort)}</s></span>`;
const slug = name => name.replace(/_/g, "-");
const unslug = s => s.replace(/-/g, "_");
let D;

let renders = 0;
async function draw(el, src) {
  if (!window.mermaid) { el.innerHTML = `<pre class="out">${esc(src)}</pre>`; return; }
  try { const { svg } = await mermaid.render("m" + (++renders), src); el.innerHTML = svg; fit(el); }
  catch { el.innerHTML = `<pre class="out">${esc(src)}</pre>`; }
}
// Shrink a diagram to its box only while its text stays readable (about 12px); past that, keep it readable and let
// its own box scroll sideways, with a hint, rather than shrinking text to a smudge.
const READABLE = 12;
function fit(el) {
  const svg = el.querySelector("svg"); if (!svg) return;
  const vb = svg.viewBox.baseVal; if (!vb || !vb.width) return;
  const sizes = [...svg.querySelectorAll("text, foreignObject span")].slice(0, 60).map(t => parseFloat(getComputedStyle(t).fontSize)).filter(Boolean);
  const natural = sizes.length ? Math.min(...sizes) : 16;   // the smallest text decides how far it may shrink
  const box = el.closest(".scroll") || el.parentElement;
  const floor = vb.width * Math.min(1, READABLE / natural);
  const width = Math.min(vb.width, Math.max(box.clientWidth, floor));
  svg.style.maxWidth = "none"; svg.style.width = `${width}px`; svg.removeAttribute("height"); svg.style.height = "auto";
  el.style.width = `${Math.max(width, box.clientWidth)}px`;
  const wider = width > box.clientWidth + 1;
  box.classList.toggle("wider", wider);
  if (wider && !box.nextElementSibling?.classList.contains("hint")) box.insertAdjacentHTML("afterend", `<p class="hint">Scroll sideways to see the whole diagram.</p>`);
}
addEventListener("resize", () => document.querySelectorAll(".mm").forEach(fit));
async function drawAll(root = document) {
  for (const el of root.querySelectorAll(".mm[data-svg]")) { el.innerHTML = SVGS[+el.dataset.svg]; fit(el); }   // our own generated SVG
  for (const el of root.querySelectorAll(".mm[data-i]")) await draw(el, DIAGRAMS[+el.dataset.i]);
}
const DIAGRAMS = [];
// A figure holds Mermaid source (rendered here) or a ready SVG from the visuals scripts (domain_map.py, c4_map.py).
const SVGS = [];
const figure = (d, fixed = false) => d ? `<figure><div class="scroll"><div class="mm${fixed ? " fixed" : ""}" ${d.svg ? `data-svg="${SVGS.push(d.svg) - 1}"` : `data-i="${DIAGRAMS.push(d.mermaid) - 1}"`}></div></div>${d.caption ? `<figcaption>${esc(d.caption)}</figcaption>` : ""}</figure>` : "";
// Glossary links. Every glossary term, and the names in its entry's optional fourth item, links to its entry on the
// home page the first time it appears in a paragraph (longest name first, plurals included). Links are added to the
// rendered text, so static page prose is covered too; headings, links, code and diagrams are left alone.
const TERM_SKIP = "a, h1, h2, h3, h4, code, pre, .mono, .where, svg, .mm, button, label, textarea, select, dt, .kicker, nav";
let TERMS = null;
function glossaryTerms() {
  if (TERMS) return TERMS;
  const byName = new Map();
  for (const [id, term, , names] of D.glossary || []) for (const name of names || [term.replace(/\s*\(.*\)\s*$/, "")]) {
    const n = name.toLowerCase().replace(/\s+/g, " ");
    byName.set(n, id);
    if (/[^aeiou]y$/.test(n)) byName.set(n.slice(0, -1) + "ies", id);   // policy -> policies
  }
  const alternatives = [...byName.keys()].sort((a, b) => b.length - a.length)
    .map(n => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/ /g, "\\s+"));
  TERMS = {pattern: new RegExp(`\\b(${alternatives.join("|")})(?:e?s)?\\b`, "gi"), byName};
  return TERMS;
}
const glossaryHref = id => `${PAGE === "overview" ? "" : "index.html"}#g-${id}`;
function linkTermsIn(root) {
  if (!root || !D.glossary?.length) return;
  const {pattern, byName} = glossaryTerms();
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT,
    {acceptNode: n => n.parentElement.closest(TERM_SKIP) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT});
  const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
  const linked = new Map();   // block -> glossary ids already linked in it
  for (const node of nodes) {
    const block = node.parentElement.closest("p, li, dd, figcaption, td") || root;
    if (!linked.has(block)) linked.set(block, new Set([block.dataset.term]));   // a definition never links to itself
    const seen = linked.get(block), text = node.nodeValue;
    let out = null, last = 0;
    for (const m of text.matchAll(pattern)) {
      const id = byName.get(m[1].toLowerCase().replace(/\s+/g, " "));
      if (!id || seen.has(id)) continue;
      seen.add(id);
      out ??= document.createDocumentFragment();
      const a = Object.assign(document.createElement("a"), {className: "term", href: glossaryHref(id), textContent: m[0]});
      out.append(text.slice(last, m.index), a);
      last = m.index + m[0].length;
    }
    if (out) { out.append(text.slice(last)); node.replaceWith(out); }
  }
}
// Scroll to a glossary entry ourselves: the glossary is rendered after load, so the browser's own jump to #g-<id>
// finds nothing, and the sticky nav would cover it anyway (scroll-margin-top in guide.css).
function showGlossaryEntry(hash, smooth = false) {
  const el = hash?.startsWith("#g-") && document.getElementById(decodeURIComponent(hash.slice(1)));
  if (!el) return false;
  el.scrollIntoView({behavior: smooth ? "smooth" : "auto", block: "start"});
  el.classList.remove("hit"); void el.offsetWidth; el.classList.add("hit");
  return true;
}
document.addEventListener("click", e => {
  const a = e.target.closest('a[href^="#g-"]');
  if (a && showGlossaryEntry(a.getAttribute("href"), true)) { e.preventDefault(); history.replaceState(null, "", a.getAttribute("href")); }
});
// A caveat: headed paragraphs under a step or a point, for the reasoning a short text cannot hold.
const caveat = sections => sections ? `<div class="caveat mute small"><p><b>Caveat</b></p>${sections.map(([h, t]) => `<p><b>${esc(h)}.</b> ${esc(t)}</p>`).join("")}</div>` : "";
const lineUrl = anchor => `${D.diffUrl}#${anchor}`;   // GitLab .../diffs, GitHub .../files
const commitUrl = sha => D.commitUrl.replace("{sha}", sha);   // the commit inside the change, so comments land on it
const blobUrl = (path, anchor) => `${D.blob}/${path}${anchor ? "#" + anchor : ""}`;

function nav() {
  const s = D.pieces.map(x => `<a href="s${x.n}.html" title="${esc(x.title)}" class="${state.done.includes(x.n) ? "done" : ""}" ${PAGE === "piece" && PIECE === x.n || PAGE === "handson" && x.n === D.pieces.length ? 'aria-current="page"' : ""}>${x.n}</a>`).join("");
  $("#nav").innerHTML = `<div class="in gut"><a class="home" href="index.html">${esc(D.title)}</a><div class="sits" aria-label="Pieces">${s}</div>
    <div class="ref">${D.tables ? `<a href="tables.html" ${PAGE === "tables" ? 'aria-current="page"' : ""}>Tables</a>` : ""}<a href="${esc(D.mr)}" target="_blank" rel="noopener">${esc(D.mrLabel)}</a></div></div>`;
}

function overview() {
  const total = D.pieces.reduce((a, s) => a + s.effort, 0);
  const doneEffort = D.pieces.filter(s => state.done.includes(s.n)).reduce((a, s) => a + s.effort, 0);
  $("#meter").style.width = `${Math.round(doneEffort / total * 100)}%`;
  $("#progress").textContent = `${state.done.length} of ${D.pieces.length} pieces read · ${state.seen.length} of ${D.checkCount} points looked at`;
  $("#map").innerHTML = D.pieces.map(s => `<a class="card ${state.done.includes(s.n) ? "done" : ""}" href="s${s.n}.html">
      <span class="n">${s.n}</span><h3>${esc(s.title)}</h3><p>${esc(s.summary)}</p>
      <span class="foot">${pips(s.effort)}<span>${state.done.includes(s.n) ? "✓ read" : s.checks.length ? s.checks.length + " points" : "hands-on"}</span></span></a>`).join("");
}

function piece() {
  const s = D.pieces.find(x => x.n === PIECE);
  document.title = `${s.n}. ${s.title}`;
  const prev = D.pieces.find(x => x.n === s.n - 1), next = D.pieces.find(x => x.n === s.n + 1);
  const done = state.done.includes(s.n);
  $("#main").innerHTML = `
    <header class="hero gut"><div class="col">
      <div class="kicker"><span>Piece ${s.n} of ${D.pieces.length}</span>${pips(s.effort)}</div>
      <h1>${esc(s.title)}</h1><p class="lede">${esc(s.summary)}</p>
      <button class="done-toggle" id="done" aria-pressed="${done}">${done ? "✓ Read" : "Mark as read"}</button>
    </div><div class="wide">${figure(s.picture)}</div></header>
    ${s.c4 ? `<section class="gut"><div class="wide"><h2>Where it sits</h2><p class="mute small">C4 container view: the systems and containers this area touches.</p>${figure(s.c4)}</div></section>` : ""}
    <section class="gut"><div class="col">
      <h2>Walkthrough</h2>
      <ol class="steps">${s.steps.map(st => `<li><h3>${esc(st.title)}</h3><p>${esc(st.text)}</p>${caveat(st.caveat)}
        <a class="where" href="${esc(lineUrl(st.anchor))}" target="_blank" rel="noopener">${esc(st.path)}:${st.line}</a>${figure(st.diagram)}</li>`).join("")}</ol>
      ${s.evidence.length ? `<h2>Why it was built this way</h2>${s.evidence.map(evidence).join("")}` : ""}
      <h2>Worth a close look</h2>
      <p class="mute small">Each title opens that line in the MR, so a comment lands where it normally would. Tick any you have looked at, if it helps.</p>
      <div class="checks">${s.checks.map(c => { const key = `${c.path}:${c.line}`, seen = state.seen.includes(key);
        return `<div class="check ${seen ? "seen" : ""}"><input type="checkbox" aria-label="Checked" data-seen="${esc(key)}" ${seen ? "checked" : ""}>
        <div><a class="t" href="${esc(lineUrl(c.anchor))}" target="_blank" rel="noopener">${esc(c.title)}</a><p>${esc(c.check)}</p>${caveat(c.caveat)}
        <span class="meta">${esc(c.path)}:${c.line}${c.commit ? ` · <a href="${esc(commitUrl(c.commit))}" target="_blank" rel="noopener">${esc(c.commit.slice(0, 8))}</a>` : ""}</span></div></div>`; }).join("")}</div>
      ${s.tables.length ? `<h2>Tables</h2><div class="chips">${s.tables.map(t => `<a class="chip" href="tables.html#${slug(t)}">${esc(t)}</a>`).join("")}</div>` : ""}
      ${s.supplementary.length ? `<h2>Further reading</h2><ul class="reading">${s.supplementary.map(r => `<li><a href="${esc(blobUrl(r.path, r.anchor))}" target="_blank" rel="noopener">${esc(r.title)}</a> <span class="mute">${esc(r.why)}</span></li>`).join("")}</ul>` : ""}
      ${s.skip.length ? `<h2>Fine to skip</h2><ul class="skip">${s.skip.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
      <nav class="pager">${prev ? `<a href="s${prev.n}.html"><span>Previous</span>${prev.n}. ${esc(prev.title)}</a>` : `<a href="index.html"><span>Back</span>Overview</a>`}
        ${next ? `<a href="s${next.n}.html" style="text-align:right"><span>Next</span>${next.n}. ${esc(next.title)}</a>` : `<a href="index.html" style="text-align:right"><span>Finished</span>Overview</a>`}</nav>
    </div></section>`;
  $("#done").addEventListener("click", e => {
    const on = !state.done.includes(s.n);
    state.done = on ? [...state.done, s.n] : state.done.filter(x => x !== s.n); save();
    e.currentTarget.setAttribute("aria-pressed", on); e.currentTarget.textContent = on ? "✓ Read" : "Mark as read"; nav();
  });
}

function evidence(e) {
  const vals = e.rows.flatMap(r => [r[1], r[2]]);
  let body;
  if (e.kind === "dumbbell") {
    const lo = Math.log10(Math.min(...vals) * 0.7), hi = Math.log10(Math.max(...vals) * 1.3);
    const x = v => ((Math.log10(v) - lo) / (hi - lo) * 100).toFixed(1);
    const ticks = [0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100].filter(v => Math.log10(v) >= lo && Math.log10(v) <= hi);
    body = `<div class="db">${e.rows.map(r => `<div class="dbrow"><span class="lab">${esc(r[0])}</span><span class="track">
        <i class="line" style="left:${Math.min(x(r[1]), x(r[2]))}%;width:${Math.abs(x(r[1]) - x(r[2]))}%"></i>
        <i class="dot before" style="left:${x(r[1])}%" title="${esc(e.series[0])}"></i><i class="dot after" style="left:${x(r[2])}%" title="${esc(e.series[1])}"></i></span>
        <span class="val"><s>${r[3] ? esc(r[3]) + " at " : ""}${r[1]} ${esc(e.unit)}</s> → <b>${r[2]} ${esc(e.unit)}</b></span></div>`).join("")}
      <div class="dbrow axis"><span class="lab"></span><span class="track">${ticks.map(v => `<em style="left:${x(v)}%">${v} ${esc(e.unit)}</em>`).join("")}</span><span class="val"></span></div></div>`;
  } else {
    const max = Math.max(...vals.map(Math.abs)), neg = vals.some(v => v < 0);
    const w = v => (Math.abs(v) / max * (neg ? 50 : 100)).toFixed(1);
    body = `<div class="bars">${e.rows.map(r => `<div class="brow"><span class="lab">${esc(r[0])}</span><span class="btrack${neg ? " split" : ""}">
        ${[1, 2].map(k => `<i class="b s${k}" style="width:${w(r[k])}%;${neg ? (r[k] < 0 ? `right:50%` : `left:50%`) : "left:0"};top:${k === 1 ? 2 : 14}px"></i>`).join("")}</span>
        <span class="val">${r[1]}${e.kind === "ratio" ? "×" : esc(e.unit)} · <b>${r[2]}${e.kind === "ratio" ? "×" : esc(e.unit)}</b></span></div>`).join("")}</div>`;
  }
  return `<figure class="ev panel"><h3>${esc(e.finding)}</h3>
    <p class="legend small"><span class="key k1"></span>${esc(e.series[0])} <span class="key k2"></span>${esc(e.series[1])}</p>${body}
    <figcaption>${esc(e.note)} Source: <a href="${esc(blobUrl(e.source.path, e.source.anchor))}" target="_blank" rel="noopener">${esc(e.source.path.split("/").pop())}</a></figcaption></figure>`;
}


// The domain map: hover or focus a term to see its relationships; each term links to its glossary entry.
function domainMap() {
  const host = $("#domainmap"), list = $("#glossary");
  if (list && D.glossary) list.innerHTML = D.glossary.map(([id, term, text]) =>
    `<dt id="g-${esc(id)}">${esc(term)}${D.domainSvg && D.domainSvg.includes(`data-id="${id}"`) ? ` <a class="up" href="#domainmap-top">in the map</a>` : ""}</dt><dd data-term="${esc(id)}">${esc(text)}</dd>`).join("");
  if (!host || !D.domainSvg) return;
  host.innerHTML = D.domainSvg;   // generated by our own script from the spec, not user input
  fit(host);
  const svg = host.querySelector("svg");
  const focus = id => {
    svg.classList.toggle("focus", !!id);
    svg.querySelectorAll(".dm-edge").forEach(e => e.classList.toggle("on", !!id && (e.dataset.from === id || e.dataset.to === id)));
    const near = new Set([id, ...[...svg.querySelectorAll(".dm-edge.on")].flatMap(e => [e.dataset.from, e.dataset.to])]);
    svg.querySelectorAll(".dm-box").forEach(b => b.classList.toggle("on", near.has(b.dataset.id)));
  };
  svg.querySelectorAll(".dm-box").forEach(b => {
    b.addEventListener("mouseenter", () => focus(b.dataset.id)); b.addEventListener("focus", () => focus(b.dataset.id));
    b.addEventListener("mouseleave", () => focus(null)); b.addEventListener("blur", () => focus(null));
  });
}

function tables() {
  const list = Object.entries(D.groups).map(([g, ts]) => `<h3>${esc(g)}</h3>${ts.map(t => `<a href="#${slug(t)}" data-t="${esc(t)}"><b>${esc(t)}</b><span>${esc(D.tables[t].what)}</span></a>`).join("")}`).join("");
  $("#tlist").innerHTML = `<nav>${list}</nav>`;
  const show = async () => {
    const name = unslug(location.hash.slice(1)) in D.tables ? unslug(location.hash.slice(1)) : Object.values(D.groups).flat()[0];
    document.querySelectorAll("#tlist a").forEach(a => a.setAttribute("aria-current", a.dataset.t === name));
    const t = D.tables[name];
    const pk = t.cols.filter(c => c[2]).map(c => c[0]);
    const rels = D.edges.filter(e => e[0] === name || e[1] === name);
    DIAGRAMS.length = 0;
    $("#tview").innerHTML = `
      <p class="kicker"><span>${esc(Object.keys(D.groups).find(g => D.groups[g].includes(name)))}</span>${t.partition ? `<span class="tag">partitioned</span>` : ""}</p>
      <h1 class="mono" style="font-size:clamp(24px,3vw,34px)">${esc(name)}</h1>
      <p class="lede">${esc(t.what)}</p>
      <dl class="facts"><div><dt>Written by</dt><dd>${esc(t.writes)}</dd></div><div><dt>Read by</dt><dd>${esc(t.reads)}</dd></div>
        <div><dt>Key · partition</dt><dd class="mono">${esc(pk.join(", ") || "no key")}${t.partition ? `<br>${esc(t.partition)}` : ""}</dd></div></dl>
      <div class="panel">${figure({caption: "Neighbours, joined on these columns. Dashed: held in code, no foreign key.", mermaid: neighbourSource(name)}, true)}</div>
      <details class="acc" open><summary>Columns (${t.cols.length})</summary><div class="scroll"><table><thead><tr><th>Column</th><th>Type</th><th>Key</th><th>Null</th></tr></thead><tbody>
        ${t.cols.map(c => `<tr><td class="mono">${esc(c[0])}</td><td class="mono">${esc(c[1])}</td><td>${c[2] ? "PK" : ""}${c[3] ? `${c[2] ? " · " : ""}FK → ${esc(c[3].split(".").slice(1).join("."))}` : ""}</td><td>${c[4] ? "yes" : ""}</td></tr>`).join("")}
      </tbody></table></div></details>
      <details class="acc"><summary>Indexes (${t.indexes.length})</summary><div class="scroll">${t.indexes.length ? `<table><thead><tr><th>Index</th><th>Columns</th><th>Where</th></tr></thead><tbody>
        ${t.indexes.map(i => `<tr><td class="mono">${esc(i[0])}${i[2] ? '<span class="tag">unique</span>' : ""}</td><td class="mono">${esc(i[1].join(", "))}</td><td class="mono">${esc(i[3] || "")}</td></tr>`).join("")}
      </tbody></table>` : `<p class="mute">None beyond the primary key.${name === "revision_locations" ? " Each revision's partition carries its own indexes, created when it is built." : ""}</p>`}</div></details>
      <details class="acc"><summary>Relationships (${rels.length})</summary><div><ul>${rels.map(e => `<li><a href="#${slug(e[0] === name ? e[1] : e[0])}" class="mono">${esc(e[0] === name ? e[1] : e[0])}</a> on <span class="mono">${esc(e[2])}</span>${e[3] === "logical" ? ' <span class="tag">in code</span>' : ""}</li>`).join("")}</ul></div></details>
      <p style="margin-top:16px"><a href="${esc(lineUrl(t.anchor))}" target="_blank" rel="noopener">Open its create_table in the MR</a> <span class="mute small">· walkthrough: <a href="s${t.piece}.html">piece ${t.piece}</a></span></p>`;
    linkTermsIn($("#tview"));
    await drawAll($("#tview"));
    window.scrollTo({top: 0});
  };
  addEventListener("hashchange", show);
  show();
}
function neighbourSource(name) {
  const clean = s => String(s).replace(/[^A-Za-z0-9_]/g, "_");
  const rels = D.edges.filter(e => e[0] === name || e[1] === name);
  const joinCols = new Set(rels.flatMap(e => e[2].split(/[ ,/]+/)));
  const entity = (n, centre) => {
    const cols = D.tables[n].cols.filter(c => c[2] || joinCols.has(c[0]) || (centre && c[3]));
    return `  ${n} {\n${cols.map(c => `    ${clean(c[1]) || "text"} ${clean(c[0])}${c[2] ? " PK" : c[3] ? " FK" : ""}`).join("\n")}\n  }`;
  };
  const others = [...new Set(rels.flatMap(e => [e[0], e[1]]).filter(n => n !== name))];
  return `erDiagram\n${entity(name, true)}\n${others.map(n => entity(n, false)).join("\n")}\n${rels.map(e => `  ${e[1]} ||${e[3] === "fk" ? "--" : ".."}o{ ${e[0]} : "${e[2].replace(/"/g, "")}"`).join("\n")}`;
}

// hands-on: API explorer
const deref = s => { let x = s, n = 0; while (x && x.$ref && n++ < 20) x = D.openapi.components.schemas[x.$ref.split("/").pop()]; return x || {}; };
// Example values per parameter name, from data.json: real ids from the preview so the commands work as copied.
const guess = name => (D.api.examples || {})[(name || "").toLowerCase()] ?? "";
function example(schema, name, depth = 0) {
  const s = deref(schema);
  if (depth > 5) return null;
  if (s.example !== undefined) return s.example;
  if (s.default !== undefined) return s.default;
  if (s.anyOf || s.oneOf) return example((s.anyOf || s.oneOf).find(o => deref(o).type !== "null") || {}, name, depth + 1);
  if (s.allOf) return example(s.allOf[0], name, depth + 1);
  if (s.enum) return s.enum[0];
  if (s.type === "object" || s.properties) { const o = {}; for (const [k, v] of Object.entries(s.properties || {})) if ((s.required || []).includes(k) || depth < 1) o[k] = example(v, k, depth + 1); return o; }
  if (s.type === "array") return [example(s.items || {}, name, depth + 1)].filter(v => v !== null);
  if (s.type === "integer" || s.type === "number") return /version/.test(name || "") ? 1 : 0;
  if (s.type === "boolean") return false;
  return guess(name) || (s.format === "uuid" ? "00000000-0000-0000-0000-000000000000" : "");
}
let ops = [], current = null;
function handson() {
  // D.api.groups: [{title, match (regex on the path), base, headers: [..], shell (a command to run first, optional)}]
  const groupOf = path => D.api.groups.find(g => new RegExp(g.match).test(path)) || D.api.groups[D.api.groups.length - 1];
  for (const [path, byVerb] of Object.entries(D.openapi.paths)) for (const [verb, op] of Object.entries(byVerb)) ops.push({path, verb, op, group: groupOf(path)});
  $("#eps").innerHTML = D.api.groups.map(g => `<h3>${esc(g.title)}</h3>` + ops.map((o, i) => o.group === g ? `<button data-op="${i}" aria-pressed="false"><span class="verb">${o.verb.toUpperCase()}</span><span>${esc(o.path.replace(g.strip || "", ""))}</span></button>` : "").join("")).join("");
  document.addEventListener("click", async e => {
    const o = e.target.closest("[data-op]"); if (o) op(+o.dataset.op);
    const c = e.target.closest("[data-copy]");
    if (c) { try { await navigator.clipboard.writeText($("#" + c.dataset.copy).textContent); c.textContent = "Copied"; } catch { c.textContent = "Select and copy"; } setTimeout(() => c.textContent = "Copy", 1600); }
  });
  document.addEventListener("input", e => { if (e.target.closest("#op")) curl(); });
  document.addEventListener("change", e => { if (e.target.closest("#op")) curl(); });
  op(Math.max(0, ops.findIndex(o => o.path === D.api.start)));
}
function op(i) {
  current = ops[i];
  document.querySelectorAll("#eps button").forEach(b => b.setAttribute("aria-pressed", b.dataset.op == i));
  const {path, verb, op: o, group} = current;
  const content = o.requestBody?.content || {}, json = content["application/json"];
  const arrow = Object.keys(content).some(k => !k.includes("json")) || /partitions/.test(path);
  $("#op").innerHTML = `
    <h3><span class="verb">${verb.toUpperCase()}</span> <span class="mono">${esc(path)}</span></h3>
    <p class="small">${esc(o.description || o.summary || "")}</p>
    ${verb !== "get" && group.writes ? `<div class="warn">This call writes to the preview's data, which is what previews are for. Keep it away from shared environments.</div>` : ""}
    ${arrow ? `<div class="warn">This route takes an Arrow body, which curl cannot build by hand. The shape is here to read; the client that writes it, and the tests, send it.</div>` : ""}
    <div class="form">${(o.parameters || []).map(p => (D.api.choices || {})[p.name]
      ? `<label>${esc(p.name)} (${esc(p.in)})<select data-p="${esc(p.name)}" data-in="${esc(p.in)}">${D.api.choices[p.name].map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("")}</select></label>`
      : `<label>${esc(p.name)} (${esc(p.in)}${p.required ? ", required" : ""})<input data-p="${esc(p.name)}" data-in="${esc(p.in)}" value="${esc(guess(p.name))}"></label>`).join("")}</div>
    ${json ? `<label class="small mute" for="body">JSON body, from the schema; edit freely</label><textarea id="body">${esc(JSON.stringify(example(json.schema), null, 2))}</textarea>` : ""}
    ${group.shell ? `<div class="stepline"><strong>1. ${esc(group.shellTitle || "Open a shell")}</strong><button class="btn" data-copy="exec">Copy</button></div><pre class="out" id="exec">${esc(group.shell)}</pre>
      <div class="stepline"><strong>2. Run this there</strong><button class="btn" data-copy="curl">Copy</button></div>`
      : `<div class="stepline"><strong>${esc(group.runTitle || "Run in your terminal")}</strong><button class="btn" data-copy="curl">Copy</button></div>`}
    <pre class="out" id="curl"></pre>`;
  curl();
}
function curl() {
  if (!current) return;
  let path = current.path; const q = [];
  document.querySelectorAll("#op [data-p]").forEach(el => {
    if (!el.value) return;
    if (el.dataset.in === "path") path = path.replace(`{${el.dataset.p}}`, encodeURIComponent(el.value));
    else if (el.dataset.in === "query") q.push(`${el.dataset.p}=${encodeURIComponent(el.value)}`);
  });
  const base = current.group.base;
  const url = `${base}${path}${q.length ? "?" + q.join("&") : ""}`;
  const body = $("#body")?.value.trim();
  let cmd = `curl -s -X ${current.verb.toUpperCase()} '${url}'`;
  for (const h of current.group.headers || []) cmd += ` \\\n  -H "${h}"`;   // double quotes, so $TOKEN expands in the shell
  if (body) cmd += ` \\\n  -H 'Content-Type: application/json' \\\n  -d '${body.replace(/'/g, "'\\''").replace(/\s*\n\s*/g, " ")}'`;
  $("#curl").textContent = cmd + " | head -c 4000; echo";
}

function wireChecks() {
  document.addEventListener("change", e => {
    const s = e.target.dataset.seen; if (!s) return;
    state.seen = e.target.checked ? [...new Set([...state.seen, s])] : state.seen.filter(x => x !== s); save();
    e.target.closest(".check").classList.toggle("seen", e.target.checked);
  });
}

async function start() {
  try { D = await (await fetch("data.json")).json(); KEY = D.storageKey || KEY; state = store.get(KEY, state); }
  catch { document.body.insertAdjacentHTML("beforeend", `<p class="gut">The guide's data did not load: reload the page.</p>`); return; }
  if (window.mermaid) mermaid.initialize({startOnLoad: false, theme: dark() ? "dark" : "neutral", securityLevel: "strict", fontFamily: "Schibsted Grotesk, sans-serif", fontSize: 15, er: {useMaxWidth: false}, flowchart: {useMaxWidth: true}, sequence: {useMaxWidth: true}});
  nav();
  if (PAGE === "overview") { overview(); domainMap(); }
  if (PAGE === "piece") { piece(); wireChecks(); }
  if (PAGE === "handson") {
    const p = D.preview || {};
    const note = $("#previewnote");
    if (note) note.innerHTML = p.sha && p.sha !== D.head.slice(0, p.sha.length) ? `The preview runs <span class="mono">${esc(p.sha)}</span>, behind this change's head <span class="mono">${esc(D.head.slice(0, 8))}</span>. Commits since then appear after the next redeploy.` : `The preview runs this change's head, <span class="mono">${esc(D.head.slice(0, 8))}</span>.`;
    if (D.openapi) handson();   // a change with no API of its own has a hands-on page without the explorer
  }
  if (PAGE === "tables") { tables(); return; }
  linkTermsIn($("main") || document.body);
  showGlossaryEntry(location.hash);
  document.querySelectorAll(".mm[data-src]").forEach(el => { el.dataset.i = DIAGRAMS.push(D.diagrams[el.dataset.src]) - 1; });
  await drawAll();
  await document.fonts?.ready;
  showGlossaryEntry(location.hash);   // again, once diagrams and fonts have settled the layout above it
}
start();
}
