# data.json: what the template renders

`assets/site/guide.js` and `scripts/build_pages.py` read one `data.json`. Every value comes from the forge, the repo
or a content agent's piece file. Nothing about the change is typed into the HTML by hand.

```jsonc
{
  "title": "Orders review",            // nav label, 2-3 words
  "storageKey": "orders-review-412",   // localStorage key for ticks (unique per change)
  "mr": "https://forge/group/project/-/merge_requests/412",   // or .../pull/412
  "mrLabel": "MR !412",                // or "PR #412"
  "diffUrl": "https://forge/.../merge_requests/412/diffs",    // GitHub: .../pull/412/files
  "commitUrl": "https://forge/.../merge_requests/412/diffs?commit_id={sha}",  // GitHub: .../pull/412/commits/{sha}
  "blob": "https://forge/group/project/-/blob/<head sha>",    // GitHub: .../blob/<head sha>
  "project": "group/project", "number": 412, "forge": "gitlab",
  "base": "<diff_refs.base_sha>", "head": "<diff_refs.head_sha>",   // from the forge, never a local merge base
  "knownShas": ["<preview's deployed sha>"],                        // other shas the pages may show
  "home": {
    "kicker": "Review guide · project !412 · branch @ <short head>",
    "heading": "The change, in N pieces",
    "intent": "Three sentences at most: what changes and why, and how it rolls back.",
    "before": [{"name": "Service", "text": "what it does", "lines": ["table_a"], "many": true}],
    "after": [{"name": "...", "via": "label on the arrow before this node", "new": true}],
    "domain": ["Paragraph of prose (may hold <b>)", "..."],
    "domainCaption": "Hover a term to see its relationships; select it for its definition below.",
    "how": [["One area per piece", "..."], ["Short on time? Start with the points", "..."], ["Comments go to the forge", "..."]]
  },
  "domainSvg": "<svg ...> from visuals-for-understanding/scripts/domain_map.py, boxes linked to #g-<id>",
  "glossary": [["order", "Order", "Plain definition, one or two sentences."],   // id matches a domain map box where there is one
               ["hold", "Order hold", "...", ["order hold", "hold"]]],          // optional 4th: the names that link here
  // Every id is unique (it is the entry's anchor, #g-<id>). guide.js links each entry's names wherever prose mentions
  // them, the first time per paragraph, longest name first, plurals included (policy -> policies). Without a 4th item
  // the term itself is the name, minus a trailing "(...)". List names for a term readers write several ways, and leave
  // out a bare word that is also an everyday verb when that would mislink (prefer "revision plan" to "plan").
  "pieces": [ /* piece files from content agents, plus line, anchor (anchors.py), effort 1-4, c4, evidence */ ],
  "checkCount": 0,
  "handson": {"title": "...", "intro": "...", "effort": 3, "tries": [{"title", "text", "url", "urlText"}],
              "links": [["Label", "https://..."]], "explorerIntro": "..."},
  "openapi": { /* the subset of the spec the change touches, servers set to the preview */ },
  "api": {
    "start": "/orders/{order_id}",
    "examples": {"order_id": "<a real id on the preview>"},
    "choices": {"region": [["eu", "Europe"], ["us", "United States"]]},
    "groups": [{"title": "Reads, through the gateway", "match": "^/orders", "base": "https://preview/api",
                "headers": ["Authorization: Bearer $TOKEN"], "runTitle": "Run in your terminal, token in $TOKEN"},
               {"title": "Admin API, inside the container", "match": ".*", "base": "http://localhost:8080",
                "writes": true, "shell": "<command that opens a shell there>", "shellTitle": "Open a shell in the container"}]
  },
  "preview": {"sha": "<short sha the preview runs>"},
  "tables": {"orders": {"what", "writes", "reads", "piece", "cols": [[name, type, pk, fk, nullable]],
                        "partition", "indexes": [[name, [cols], unique, where]], "anchor"}},
  "groups": {"Ordering": ["orders", "order_lines"]},
  "edges": [["order_lines", "orders", "order_id", "fk"], ["orders", "customers", "customer_id", "logical"]]
}
```

## Evidence charts (`piece.evidence[]`)

```jsonc
{"finding": "The heading: what the numbers show",
 "note": "Conditions: data size, hardware, what before means. Says when a value is a failure point, not a time.",
 "unit": "s", "kind": "dumbbell" /* log scale, before → after */ | "bars" /* paired */ | "ratio",
 "series": ["Before", "After"],
 "rows": [["Label", before, after, "optional marker such as 500"]],
 "source": {"path": "docs/decisions/x.md", "anchor": "heading-slug"}}
```

Numbers come only from a doc or benchmark output in the repo, copied exactly as written. A range becomes its worst
value, and the note says so. If a "before" has no number (for example "500" with no time), leave the row out rather
than invent one.
