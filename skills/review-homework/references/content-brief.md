# Content brief for walkthrough agents

Hand this file, plus the area's scope, to each content agent. One agent drafts one or two pieces.

The change: `<forge> <project>!<number>`, base `<base_sha>`, head `<head_sha>`. Its diff is `git diff <base> <head>`.
Repo checkout: `<path>`. Read the docs the change touches first (READMEs, decision records, API contracts).

The readers are senior engineers who will skim. They review one area per piece. Your job is a walkthrough that makes
the area understandable fast, in reading order, pointing at the exact code. Stay read-only: never edit the repo, and
never run commands that change state.

## Output: one JSON file per piece at the path you are given

```json
{
  "n": 1,
  "title": "4-7 words",
  "summary": "At most 2 sentences: what this area does and why it exists. Intent, not code.",
  "picture": {"caption": "one line", "mermaid": "the area's main diagram"},
  "steps": [
    {"title": "4-8 words", "text": "At most 60 words. What happens and why, in plain English.",
     "path": "repo-relative file in the diff", "symbol": "exact text on the line to link, e.g. 'def put_order'",
     "diagram": {"caption": "...", "mermaid": "..."}}
  ],
  "checks": [
    {"title": "4-8 words", "check": "At most 25 words: what to verify and why it matters.",
     "path": "...", "symbol": "...", "commit": "short sha, only if one commit clearly made it",
     "caveat": [["Short heading", "Two or three sentences."]]}   // optional, rare: headed paragraphs under the point
  ],
  "tables": ["storage tables this area reads or writes"],
  "supplementary": [{"title": "...", "path": "repo-relative .md", "anchor": "heading slug", "why": "at most 15 words"}],
  "skip": ["at most 15 words each: what is safe to skip"]
}
```

- **steps:** 4 to 7, in the order to read the code. A step diagram is optional and belongs only where a picture beats
  words, two or three per piece.
- **checks:** 3 to 6 caveats and edge cases a reviewer must understand to own this code: what breaks, when, and why
  it was built this way. Each one teaches something. A statement an agent or a test could verify ("X is deleted in the
  same transaction", "the index exists") is not a check: fold it into a step, or drop it.
  - ❌ "Batches commit in one transaction: confirm `import_orders` wraps the loop."
  - ✅ "A retried import must not double rows: why deleting the failed attempt's rows first makes a crash at batch 3 safe."
- **supplementary:** 0 to 4 docs or decision records.
- **diagrams:** if the area spans containers (a client, an API, a worker, a database, a queue), add `"c4spec"`: a
  spec for `visuals-for-understanding`'s `scripts/c4_map.py` (its docstring shows the format) plus a `"caption"`. Never
  use Mermaid's C4, whose layout overlaps labels. Leave it out when the area is internal to one container.

## Rules

- **Paths and symbols:** every path must be in the diff, and every symbol must appear verbatim in that file at head.
  Check with grep. Prefer `def`/`class` lines or a constant's assignment line as symbols.
- **Mermaid:** valid Mermaid 11 (flowchart, sequenceDiagram, stateDiagram-v2, erDiagram), at most 12
  nodes.
  - Every node is a real module, function, route, table or actor; label nodes in plain words.
  - No styling directives.
  - Quote labels that contain punctuation, and keep parentheses out of unquoted labels.
  - C4 specs: put callers on row 0, containers on row 1, stores on row 2, so arrows run straight. Keep a label between
    two columns to about 11 characters; `c4_map.py` warns when one is too long.
- **Wording:** plain, specific English. No "this function...", no restating code, no filler, no marketing.
  - Say what could go wrong where it matters.
  - Never invent behaviour: if unsure, read more or leave it out.
  - Never mention durations or time estimates.
  - Write as a colleague pointing things out, never as a test: no questions for the reader to answer.
- **Benchmarks:** if a decision in this area cites measurements, report the doc, the heading and the numbers exactly
  as written in a final note. Never estimate or round them into new figures.
- **Validate:** write the JSON with the Write tool, then check it parses (`python3 -m json.tool <file>`).
- **Final message:** one line per file written, anything you could not verify, and any bug or stale doc you found while
  reading (these go to the person who asked for the guide).
