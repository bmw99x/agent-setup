"""Writes the guide's HTML pages from data.json, next to the template's guide.css and guide.js.

    python3 build_pages.py <site dir>

index.html is the published page (the host wraps it, so it starts without a doctype); every other page is a full
document. Pages: index (home), s1..sN (one per sitting; the last may be hands-on), tables.html (if data has tables).
"""

import html
import json
import sys
from pathlib import Path

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?'
         'family=Atkinson+Hyperlegible:ital,wght@0,400;0,700;1,400&family=JetBrains+Mono:wght@400;500&display=swap" '
         'rel="stylesheet"><link rel="stylesheet" href="guide.css">')
SCRIPTS = ('<script src="https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"></script>'
           '<script src="guide.js"></script>')
e = html.escape


def full(title: str, attrs: str, body: str) -> str:
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="claude:viewport-fit-sides" '
            f'content="cover"><title>{e(title)}</title>{FONTS}</head><body {attrs}><header class="nav" id="nav"></header>'
            f'{body}{SCRIPTS}</body></html>')


def chain(nodes: list[dict]) -> str:
    out = []
    for i, node in enumerate(nodes):
        if i:
            out.append(f'<div class="arrow">{e(node.get("via", ""))}<i></i></div>')
        lines = "".join(f'<span class="mono">{e(x)}</span>' for x in node.get("lines", []))
        cls = "node" + (" hot" if node.get("new") else "") + (" stack" if node.get("many") else "")
        out.append(f'<div class="{cls}"><b>{e(node["name"])}</b>{e(node.get("text", ""))}{lines}</div>')
    return "".join(out)


def related(h: dict) -> str:
    """Sibling guides of the same feature (other repos' changes), as one quiet line under the intent."""
    links = " &middot; ".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>' for t, u in h.get("related", []))
    return f'<p class="mute small">Related guides: {links}</p>' if links else ""


def home(d: dict) -> str:
    h = d["home"]
    before_after = ""
    if h.get("before") and h.get("after"):
        before_after = f'''<section class="gut"><div class="wide"><h2>Before and after</h2><div class="flow panel">
          <div class="row"><h3>Before</h3><div class="chain">{chain(h["before"])}</div></div>
          <div class="row"><h3>After</h3><div class="chain">{chain(h["after"])}</div></div></div></div></section>'''
    domain = "".join(f"<p>{p}</p>" for p in h.get("domain", []))  # trusted prose written by the author, may hold <b>
    how = "".join(f"<div><b>{e(t)}</b>{e(x)}</div>" for t, x in h["how"])
    # the domain map SVG comes from visuals-for-understanding's domain_map.py; guide.js inserts it and the glossary
    c4 = (f'<div class="wide" id="domainmap-top"><figure class="panel domainmap"><div class="scroll"><div class="mm" id="domainmap"></div></div>'
          f'<figcaption>{e(h.get("domainCaption", "Hover a term to see its relationships; select it for its definition below."))}</figcaption></figure></div>') if d.get("domainSvg") else ""
    return f'''<meta charset="utf-8"><title>{e(d["title"])}</title><meta name="claude:viewport-fit-sides" content="cover">{FONTS}
<div hidden id="attrs" data-page="overview"></div><header class="nav" id="nav"></header>
<main><header class="hero gut"><div class="col"><div class="kicker"><span>{e(h["kicker"])}</span></div>
  <h1>{e(h["heading"])}</h1><p class="lede">{e(h["intent"])}</p>{related(h)}</div></header>
{before_after}
<section class="gut"><div class="col"><h2>The domain in brief</h2>{domain}</div>{c4}
<div class="col"><h2>Glossary</h2><p class="mute small">The words the code and these pages use, in the order you will meet them.</p>
<dl class="glossary" id="glossary"></dl></div></section>
<section class="gut"><div class="wide"><h2>How to review</h2><div class="how">{how}</div>
  <h2>Sittings</h2><div class="map" id="map"></div><div class="meter" aria-hidden="true"><i id="meter"></i></div>
  <p class="mute small" style="margin-top:6px"><span id="progress"></span> &middot; more dots, a longer sitting &middot; your ticks stay in this browser only</p>
  {'<p style="margin:28px 0 48px">Reference: <a href="tables.html">every table, column and index</a>.</p>' if d.get("tables") else '<p style="margin-bottom:48px"></p>'}
</div></section></main>{SCRIPTS}'''


def handson(d: dict, n: int) -> str:
    h = d["handson"]
    tries = "".join(f'<li><h3>{e(t["title"])}</h3><p>{e(t["text"])}</p>'
                    + (f'<a class="where" href="{e(t["url"])}" target="_blank" rel="noopener">{e(t.get("urlText", t["url"]))}</a>' if t.get("url") else "")
                    + "</li>" for t in h["tries"])
    links = " &middot; ".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>' for t, u in h.get("links", []))
    explorer = ('<section class="gut"><div class="wide"><h2>API explorer</h2><p class="mute">' + e(h.get("explorerIntro", "")) +
                '</p><div class="api panel"><div class="eps" id="eps"></div><div id="op"></div></div>'
                '<p class="small mute" style="margin-top:10px">The spec on its own, for Postman or Insomnia: '
                '<a href="openapi.json" target="_blank" rel="noopener">openapi.json</a>. ' + links + '</p></div></section>') if d.get("openapi") else ""
    dots = "●" * h["effort"] + f'<s>{"●" * (4 - h["effort"])}</s>'
    return full(h["title"], f'data-page="handson" data-n="{n}"', f'''<main><header class="hero gut"><div class="col">
  <div class="kicker"><span>Sitting {n} of {n}</span><span class="pips" aria-label="effort {h["effort"]} of 4">{dots}</span></div>
  <h1>{e(h["title"])}</h1><p class="lede">{e(h["intro"])}</p></div></header>
<section class="gut"><div class="col"><h2>Things to try</h2><ol class="steps">{tries}</ol><div class="warn" id="previewnote"></div></div></section>
{explorer}<section class="gut"><div class="col"><nav class="pager"><a href="s{n - 1}.html"><span>Previous</span>Sitting {n - 1}</a>
<a href="index.html" style="text-align:right"><span>Finished</span>Overview</a></nav></div></section></main>''')


def main() -> None:
    site = Path(sys.argv[1])
    d = json.loads((site / "data.json").read_text())
    (site / "index.html").write_text(home(d))
    count = len(d["sittings"])
    for s in d["sittings"]:
        if s.get("handson"):
            (site / f's{s["n"]}.html').write_text(handson(d, s["n"]))
        else:
            (site / f's{s["n"]}.html').write_text(full(f'{s["n"]}. {s["title"]}', f'data-page="sitting" data-n="{s["n"]}"', '<main id="main"></main>'))
    if d.get("tables"):
        (site / "tables.html").write_text(full("Tables", 'data-page="tables"',
            '<main class="gut"><div class="wide tlayout"><aside class="tlist" id="tlist"></aside><article id="tview"></article></div></main>'))
    print(f"wrote index, {count} sittings{', tables' if d.get('tables') else ''}")


if __name__ == "__main__":
    main()
