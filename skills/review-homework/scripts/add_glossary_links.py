"""Bring glossary links into a guide built from an older template, without replacing its guide.js.

    python3 add_glossary_links.py <site dir>

A guide published before glossary links (or one whose guide.js was customised) gets the template's glossary block:
term links in prose, and the scroll to an entry the browser cannot do itself (the glossary is rendered after load).
It copies the block between ``// Glossary links.`` and ``const lineUrl`` from the template's guide.js, wires it into
the guide's own ``domainMap``, ``tables`` and ``start``, and appends the template's glossary CSS. Running it twice
changes nothing. Then add each glossary entry's names (data-schema.md) and rerun check_terms.mjs.
"""

import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "site"
BLOCK_START, BLOCK_END = "// Glossary links.", "const lineUrl"
CSS_START = "/* Glossary links:"


def template_block() -> str:
    """The template's glossary block, up to (not including) ``const lineUrl``."""
    source = (TEMPLATE / "guide.js").read_text()
    return source[source.index(BLOCK_START) : source.index(BLOCK_END)]


def template_css() -> str:
    """The template's glossary CSS, from its comment to the end of the file."""
    source = (TEMPLATE / "guide.css").read_text()
    return source[source.index(CSS_START) :]


def replace_once(text: str, old: str, new: str, what: str) -> str:
    """``text`` with ``old`` replaced once; fails loudly when the guide's code does not have it."""
    if text.count(old) != 1:
        raise SystemExit(f"guide.js: expected one {what}, found {text.count(old)}; patch it by hand")
    return text.replace(old, new)


def patch_script(source: str) -> str:
    """The guide's script with the glossary block inserted and wired in."""
    if BLOCK_START in source:
        return source
    source = replace_once(source, BLOCK_END, template_block() + BLOCK_END, "const lineUrl")
    source = re.sub(r"</dt><dd>\$\{esc\(text\)\}</dd>", '</dt><dd data-term="${esc(id)}">${esc(text)}</dd>', source)
    source = replace_once(
        source, '    await drawAll($("#tview"));', '    linkTermsIn($("#tview"));\n    await drawAll($("#tview"));',
        "tables drawAll",
    )
    tail = re.search(r'(  if \(PAGE === "tables"\) \{ tables\(\); return; \}\n)(.*?)(  await drawAll\(\);\n)\}', source, re.S)
    if tail is None:
        raise SystemExit("guide.js: start() does not end as the template's does; patch it by hand")
    wired = (
        tail.group(1)
        + '  linkTermsIn($("main") || document.body);\n  showGlossaryEntry(location.hash);\n'
        + tail.group(2)
        + tail.group(3)
        + "  await document.fonts?.ready;\n  showGlossaryEntry(location.hash);\n}"
    )
    return source[: tail.start()] + wired + source[tail.end() :]


def main(site: Path) -> None:
    script, css = site / "guide.js", site / "guide.css"
    script.write_text(patch_script(script.read_text()))
    styles = css.read_text()
    if CSS_START not in styles:
        css.write_text(styles.rstrip("\n") + "\n\n" + template_css())
    print(f"{site}: glossary links in place")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
