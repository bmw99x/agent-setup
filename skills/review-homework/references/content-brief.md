# Content brief for walkthrough agents

Hand this file, plus the area's scope, to each content agent. One agent drafts one or two sittings.

The change: `<forge> <project>!<number>`, base `<base_sha>`, head `<head_sha>`. Its diff is `git diff <base> <head>`.
Repo checkout: `<path>`. Read the docs the change touches first (READMEs, decision records, API contracts).

The readers are senior engineers who will skim. They review one area per sitting. Your job is a walkthrough that makes
the area understandable fast, in reading order, pointing at the exact code. Stay read-only: never edit the repo, and
never run commands that change state.

## Output: one JSON file per sitting at the path you are given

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
     "path": "...", "symbol": "...", "commit": "short sha, only if one commit clearly made it"}
  ],
  "tables": ["storage tables this area reads or writes"],
  "supplementary": [{"title": "...", "path": "repo-relative .md", "anchor": "heading slug", "why": "at most 15 words"}],
  "skip": ["at most 15 words each: what is safe to skip"]
}
```

- **steps:** 4 to 7, in the order to read the code. A step diagram is optional and belongs only where a picture beats
  words, two or three per sitting.
- **checks:** 3 to 6 things worth a close look: risks, invariants, subtle behaviour.
- **supplementary:** 0 to 4 docs or decision records.
- **diagrams:** if the area spans containers (a client, an API, a worker, a database, a queue), add
  `"c4": {"caption", "mermaid"}` with a Mermaid `C4Container`. Leave it out when the area is internal to one container.

## Rules

- **Paths and symbols:** every path must be in the diff, and every symbol must appear verbatim in that file at head.
  Check with grep. Prefer `def`/`class` lines or a constant's assignment line as symbols.
- **Mermaid:** valid Mermaid 11 (flowchart, sequenceDiagram, stateDiagram-v2, erDiagram, C4Container), at most 12
  nodes.
  - Every node is a real module, function, route, table or actor; label nodes in plain words.
  - No styling directives.
  - Quote labels that contain punctuation, and keep parentheses out of unquoted labels.
  - Keep C4 descriptions under 30 characters so they fit their boxes.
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
