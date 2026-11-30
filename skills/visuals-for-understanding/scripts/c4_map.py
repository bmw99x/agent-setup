"""Draw a C4 container view as SVG: who calls in, the system's containers inside its boundary, and the stores below.

Usage:
    python3 -I c4_map.py spec.json c4.svg

Spec (a library's loans service as the example):
{
  "title": "A loan is written by the desk and read by the catalogue",   # the finding, not the topic
  "boundary": "Lending service",                                       # the system the containers belong to
  "nodes": [                                    # kind: person | external | container | store; col 0-3, row 0-2
    {"id": "librarian", "kind": "person", "col": 0, "row": 0, "name": "Librarian", "text": "Lends and takes back"},
    {"id": "desk", "kind": "external", "col": 1, "row": 0, "name": "Desk app", "tech": "Browser"},
    {"id": "api", "kind": "container", "col": 1, "row": 1, "name": "Loans API", "tech": "FastAPI", "text": "Loans, returns"},
    {"id": "db", "kind": "store", "col": 1, "row": 2, "name": "Postgres", "tech": "loans, copies", "span": 2}
  ],
  "edges": [{"from": "librarian", "to": "desk", "label": "uses"},
            {"from": "desk", "to": "api", "label": "lends a copy", "tech": "HTTPS"},
            {"from": "api", "to": "db", "label": "writes loans"}]
}

Layout rules (references/drawing.md, C4): callers and external systems on row 0, the system's containers on row 1
inside a dashed boundary (a store with "inside": true sits in the boundary too), stores on row 2. "span" widens a box
over the next columns, so arrows from several containers above can drop straight into it. Boxes that overlap
horizontally or vertically are joined by a straight line; any other pair by an elbow through the gap between rows, so
no line crosses a box. Labels sit beside their line in full ink. Colours are page tokens: outside the system "caller",
containers "accent", stores "callee", each with its -soft fill, so both themes work.
"""

import json
import sys
from html import escape
from pathlib import Path

PITCH, BOX_W, BOX_H = 280, 210, 104   # a 70-unit gap between columns holds a short label
LEFT, TOP, ROW_STEP = 20, 86, 172
COLOUR = {"person": "caller", "external": "caller", "container": "accent", "store": "callee"}
KIND = {"person": "person", "external": "external system", "container": "container", "store": "store"}


def frame(node: dict) -> tuple[float, float, float, float]:
    """x, y, width, height of a node's box."""
    span = node.get("span", 1)
    return LEFT + node["col"] * PITCH, TOP + node["row"] * ROW_STEP, BOX_W + (span - 1) * PITCH, BOX_H


def text_lines(text: str, width: float, size: float = 11.5) -> list[str]:
    """Wrap text to the box at roughly this font's average glyph width; two lines at most."""
    per_line = max(8, int(width / (size * 0.52)))
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > per_line:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        lines.append(line)
    if len(lines) > 2:
        lines = lines[:2]
        lines[1] = lines[1].rstrip(",;:") + "…"  # never cut a description silently
    return lines


def box(node: dict) -> str:
    x, y, w, h = frame(node)
    colour = COLOUR[node["kind"]]
    stroke, fill = f"var(--{colour})", f"var(--{colour}-soft)"
    if node["kind"] == "store":
        shape = (f'<path d="M{x} {y + 10}a{w / 2} 10 0 0 1 {w} 0v{h - 20}a{w / 2} 10 0 0 1 {-w} 0z" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="1.25"></path><path d="M{x} {y + 10}a{w / 2} 10 0 0 0 {w} 0" '
                 f'fill="none" stroke="{stroke}" stroke-width="1.25"></path>')
    else:
        radius = 22 if node["kind"] == "person" else 4
        dash = ' stroke-dasharray="4 3"' if node["kind"] == "external" else ""
        shape = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" '
                 f'stroke-width="1.25"{dash}></rect>')
    centre = x + w / 2
    y += 8 if node["kind"] == "store" else 0  # clear the cylinder's top curve
    out = [shape, f'<text x="{centre}" y="{y + 22}" text-anchor="middle" font-size="10.5" fill="var(--muted)">'
                  f'{KIND[node["kind"]]}</text>',
           f'<text x="{centre}" y="{y + 41}" text-anchor="middle" font-size="13.5" font-weight="600" fill="{stroke}">'
           f'{escape(node["name"])}</text>']
    line_y = y + 58
    if node.get("tech"):
        out.append(f'<text x="{centre}" y="{line_y}" text-anchor="middle" font-size="11" font-style="italic" '
                   f'fill="var(--muted)">[{escape(node["tech"])}]</text>')
        line_y += 15
    for line in text_lines(node.get("text", ""), w - 16):  # two lines always fit under the name and tech
        out.append(f'<text x="{centre}" y="{line_y}" text-anchor="middle" fill="var(--ink)">{escape(line)}</text>')
        line_y += 15
    return f'<g class="c4-node" data-id="{escape(node["id"])}">{"".join(out)}</g>'


def edge(a: dict, b: dict, label: str, tech: str | None) -> tuple[str, str]:
    """The path from a to b and its label, both as SVG."""
    ax, ay, aw, ah = frame(a)
    bx, by, bw, bh = frame(b)
    text = escape(label) + (f' <tspan font-style="italic" fill="var(--muted)">[{escape(tech)}]</tspan>' if tech else "")
    overlap_x = (max(ax, bx), min(ax + aw, bx + bw))
    if a["row"] != b["row"] and overlap_x[1] - overlap_x[0] > 20:  # vertical, straight
        x = (overlap_x[0] + overlap_x[1]) / 2 if aw == bw and ax == bx else (
            ax + aw / 2 if bx <= ax + aw / 2 <= bx + bw else bx + bw / 2)
        y1, y2 = (ay + ah, by - 2) if by > ay else (ay, by + bh + 2)
        path = f"M{x} {y1}V{y2}"
        anchor_x, anchor_y = x + 9, (y1 + y2) / 2 + 4
        return path, f'<text x="{anchor_x}" y="{anchor_y}" {LABEL}>{text}</text>'
    if a["row"] == b["row"]:  # horizontal, straight, label above in the gap
        y = ay + ah / 2
        x1, x2 = (ax + aw, bx - 2) if bx > ax else (ax, bx + bw + 2)
        return f"M{x1} {y}H{x2}", f'<text x="{(x1 + x2) / 2}" y="{y - 8}" text-anchor="middle" {LABEL}>{text}</text>'
    # elbow: down (or up) out of a, across in the gap between the rows, then into b
    x1, x2 = ax + aw / 2, bx + bw / 2
    y1, y2 = (ay + ah, by - 2) if by > ay else (ay, by + bh + 2)
    mid = (ay + ah + by) / 2 if by > ay else (by + bh + ay) / 2
    path = f"M{x1} {y1}V{mid}H{x2}V{y2}"
    return path, f'<text x="{(x1 + x2) / 2}" y="{mid - 7}" text-anchor="middle" {LABEL}>{text}</text>'


LABEL = 'fill="var(--ink)" paint-order="stroke" stroke="var(--panel)" stroke-width="5" stroke-linejoin="round"'


def draw(spec: dict) -> str:
    nodes = {n["id"]: n for n in spec["nodes"]}
    cols = max(n["col"] + n.get("span", 1) for n in spec["nodes"])
    rows = max(n["row"] for n in spec["nodes"]) + 1
    width = max(LEFT * 2 + cols * PITCH - (PITCH - BOX_W), LEFT * 2 + len(spec["title"]) * 8.6)  # the title fits
    height = TOP + rows * ROW_STEP - (ROW_STEP - BOX_H) + 30
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(spec["title"])}" font-size="11.5">',
           '<defs><marker id="c4-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--axis)"></path></marker></defs>',
           f'<text x="{LEFT}" y="28" font-size="15" font-weight="600" fill="var(--ink)">{escape(spec["title"])}</text>']
    legend_x = LEFT
    for colour, label in (("caller", "Outside the system"), ("accent", "Container"), ("callee", "Store")):
        out.append(f'<rect x="{legend_x}" y="40" width="12" height="12" rx="2" fill="var(--{colour}-soft)" '
                   f'stroke="var(--{colour})"></rect><text x="{legend_x + 18}" y="50" fill="var(--muted)">{label}</text>')
        legend_x += 160
    inside = [n for n in spec["nodes"] if n["kind"] == "container" or n.get("inside")]
    if inside and spec.get("boundary"):
        boxes = [frame(n) for n in inside]
        x1, y1 = min(b[0] for b in boxes) - 16, min(b[1] for b in boxes) - 30
        x2, y2 = max(b[0] + b[2] for b in boxes) + 16, max(b[1] + b[3] for b in boxes) + 14
        out.append(f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" rx="10" fill="none" '
                   f'stroke="var(--axis)" stroke-dasharray="7 5"></rect><text x="{x1 + 12}" y="{y1 + 19}" '
                   f'font-size="12" font-weight="600" fill="var(--muted)">{escape(spec["boundary"])} '
                   f'<tspan font-weight="400">[system]</tspan></text>')
    paths, labels = [], []
    for e in spec["edges"]:
        path, label = edge(nodes[e["from"]], nodes[e["to"]], e["label"], e.get("tech"))
        paths.append(f'<path class="c4-edge" data-from="{escape(e["from"])}" data-to="{escape(e["to"])}" d="{path}" '
                     'fill="none" stroke="var(--axis)" stroke-width="1.4" marker-end="url(#c4-arrow)"></path>')
        labels.append(label)
    out += paths + [box(n) for n in spec["nodes"]] + labels
    out.append("</svg>")
    return "".join(out)


def main() -> None:
    spec_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    spec = json.loads(spec_path.read_text())
    ids = {n["id"] for n in spec["nodes"]}
    unknown = ({e["from"] for e in spec["edges"]} | {e["to"] for e in spec["edges"]}) - ids
    if unknown:
        raise SystemExit(f"edges name unknown nodes: {sorted(unknown)}")
    taken = {}
    for n in spec["nodes"]:
        for c in range(n["col"], n["col"] + n.get("span", 1)):
            if (c, n["row"]) in taken:
                raise SystemExit(f'{n["id"]} overlaps {taken[(c, n["row"])]} at column {c}, row {n["row"]}')
            taken[(c, n["row"])] = n["id"]
    for e in spec["edges"]:
        a, b = (next(n for n in spec["nodes"] if n["id"] == k) for k in (e["from"], e["to"]))
        text = e["label"] + (f' [{e["tech"]}]' if e.get("tech") else "")
        if a["row"] == b["row"] and len(text) > 11:
            print(f'warning: "{text}" ({e["from"]} -> {e["to"]}) is too long for the gap between columns: shorten it, '
                  "or move the tech onto a vertical relationship")
    out_path.write_text(draw(spec))
    print(f"{out_path}: {len(spec['nodes'])} nodes, {len(spec['edges'])} relationships")


if __name__ == "__main__":
    main()
