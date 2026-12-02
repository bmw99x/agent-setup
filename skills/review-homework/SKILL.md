---
name: review-homework
description: Use when asked to turn a merge request or pull request into review homework, a review guide, a reviewer walkthrough or "homework" for teammates — or via /review-homework <MR/PR>. Builds a multi-page site of pieces with walkthroughs, diagrams, evidence charts, a table reference and a hands-on API explorer, each point linked to its line in the forge diff, then link-checks it, Playwright-dogfoods it and publishes it.
---

# Review homework

Turn one large change (an MR or PR, optionally with siblings in other repos) into a guide that colleagues review in a
few pieces. The guide is a set of linked pages, not one page.

Pages:
- **Home:** the intent, before and after, a domain map, a glossary and a map of the pieces.
- **One page per area:** a walkthrough in reading order, the area's own diagrams, the evidence behind its decisions,
  and a few caveats worth a close look (edge cases to understand, not facts to verify), each opening its line in the
  diff for comment.
- **Tables:** a reference to the tables, if storage changed.
- **Hands-on:** a page for the preview environment, with an API explorer.

The reasons behind every design rule are in [references/design.md](references/design.md). Read it before changing the
look or the wording.

## Rules that never bend

- **Grounding:** every claim, path, symbol, number and sha comes from the forge, the repo or a script. Never type one
  from memory. Benchmark numbers are copied from the repo exactly, and an unknown "before" is left out, never estimated.
- **Readers are peers:** no quizzes, no questions to answer, no time estimates (use effort dots), no "homework" wording
  on the pages.
- **One main action per view.** Each point has one primary link: its line in the diff. The commit is secondary.
- **Budget:** about 8 hours in total for the whole change, and no piece above effort 4 of 4.
  Split the change by area, not by file count.
- **Not ready for human eyes** until links are checked, diagrams parse and the dogfood pass is clean and the
  screenshots look right.

## Workflow

Narrate each step in one line. Work in a scratch directory: `<scratch>/homework/{content,site,shots}`.

1. **Resolve the change.** From the forge, read the number, project, title, description, `diff_refs` (base and head
   sha), commits, changed files with line counts, and any linked changes in other repos.
   - GitLab: `glab mr view <n> -F json`, `glab api projects/:id/merge_requests/<n>`.
   - GitHub: `gh pr view <n> --json ...`.
   - Fetch the head locally. Read the repo's README, decision records and API contracts.
2. **Plan the pieces.** Group the production changes into 5 to 8 areas a reader can hold in one piece, plus a
   hands-on piece if a preview environment exists.
   - Give each area an effort of 1 to 4 from its production lines and risk, and keep the total near 8 hours.
   - Tests, generated code, docs and pure moves go under "fine to skip".
   - Find the preview: its public URLs (use the fully qualified hostnames the preview system documents), what it
     runs, and real ids to use in examples.
3. **Draft content in parallel.** Spawn one content agent per one or two areas, with
   [references/content-brief.md](references/content-brief.md) filled in.
   - Each writes `content/s<n>.json`.
   - Collect every bug or stale doc the agents report: these go to the user, not into the guide.
4. **Gather the reference data.**
   - **Tables:** if storage changed, introspect the models with the project's own metadata (types compiled for the
     real database dialect), plus partitioning, indexes, keys and relations, with logical relations marked.
     Write a one-line description per table: what it holds, who writes it, who reads it.
   - **Evidence:** find decisions in the repo's docs that cite measurements, and turn each into a chart, as described
     in the schema reference. Use existing images or charts in the repo first.
   - **API:** take the part of the OpenAPI spec the change touches, with servers set to the preview. The explorer builds
     copyable commands, because an artifact cannot call other hosts.
   - **Home:** the domain in prose, a domain map, and a glossary of 10 to 16 terms in the order a reader meets them.
     - Draw the map with `visuals-for-understanding`'s `scripts/domain_map.py`: the business's own words (ubiquitous
       language), grouped by bounded context around one core concept, joined by verb-labelled relationships.
     - Give every box `"link": "#g-<id>"`, and give the glossary an entry with the same id, so each term opens its
       definition. Every glossary id is unique: two entries never share one, even when both relate to one map box.
     - Disambiguate words with two meanings.
     - Give each entry the names prose uses for it (data-schema.md, the optional fourth item). guide.js then links every
       glossary term on every page to its entry, and scrolls to it below the sticky nav; nothing in the content files
       needs marking up.
5. **Fill the anchors.** Run `python3 scripts/anchors.py <repo> <base> <head> content/s<n>.json --forge gitlab|github`
   on each piece file. Anchors must come from the forge's diff_refs.
6. **Assemble the site.** Write a `config.json` (format in the docstring of `scripts/assemble.py`) from what step 1
   read, then run `python3 scripts/assemble.py config.json content site`. It:
   - fills forge-exact anchors (step 5);
   - draws each piece's `c4spec` with `visuals-for-understanding`'s `c4_map.py` and the domain map with its
     `domain_map.py`;
   - trims the OpenAPI spec to the change's paths;
   - writes `data.json` ([references/data-schema.md](references/data-schema.md));
   - copies the template and builds the pages.

   For a related change in another repo, list each sibling guide under `related`. The template already holds the
   design: adapt wording or palette only for a project with its own design system.
7. **Hidden routes.** If the project hides routes from its OpenAPI spec, generate the spec locally with every route
   made visible in memory, never by editing the repo.
8. **Check diagrams.** Install Mermaid and jsdom once into scratch, then run `node scripts/check_diagrams.mjs
   site/data.json`. Every diagram must parse; fix the source, never drop a diagram silently.
9. **Check links and freshness.** Run `python3 scripts/check_links.py site/data.json <repo> --forge ...`. It fails if:
   - the change has new commits since the build (rebuild from step 1);
   - a symbol moved, or an anchor is stale;
   - a commit is not in the change;
   - a doc or heading has gone;
   - a typed sha is unknown;
   - an external link answers 404 or 5xx.

   Confirm every typed date it lists is still true.
10. **Dogfood with Playwright.**
   - Serve the site with `python3 -m http.server 8765 --bind 127.0.0.1` as a background task.
   - Run `NODE_PATH=$(npm root -g) node scripts/dogfood.mjs http://127.0.0.1:8765 shots site`. It loads every page
     and every table at laptop (1280) and phone (390) widths, in light and dark. It fails on:
     - script errors;
     - diagrams that did not render;
     - sideways page scroll;
     - diagram text under 10px;
     - empty areas;
     - garbled characters.
   - Run `NODE_PATH=$(npm root -g) node scripts/check_terms.mjs http://127.0.0.1:8765`. On every page it counts the
     glossary links and follows the first (and a domain map box on the home page), failing on a page without one or a
     jump that leaves its entry off screen or under the nav. Read a busy paragraph in a screenshot too: a term linked
     where the word means something else needs its entry's names narrowed.
   - Then look at the screenshots yourself: the first screen of the home page, one piece's top, each chart and C4
     diagram, the tables page, and the nav with a piece marked read.
   - Fix what you see and rerun until clean. Clipped text, labels overflowing boxes, illegible charts and crowded
     diagrams count as failures even when the script passes.
11. **Publish.**
    - Publish as an artifact: `index.html` is the page, and the other pages, `guide.css`, `guide.js`, `data.json` and
      the spec go in `files`.
    - On republish to the same artifact, rerun steps 9 and 10 first.
    - Tell the user the link, that it is private until shared, what the agents found in the code, and anything you
      could not verify.

## Keeping it current

The guide pins the head it was built from. Before re-sharing, or when the user says the change moved, rerun step 9.
If the change is stale, rebuild the anchors and data (steps 5 to 10): line anchors shift with every commit.

A guide published from an older template has no glossary links, and its links to `#g-<id>` do not scroll: the
glossary is rendered after load, so the browser's jump finds nothing. To upgrade one in place:
1. Read the artifact's live page (`Artifact` read with no path), then fetch its files into a scratch site.
2. If its `guide.js` is the stock template, copy the template's `guide.js` and `guide.css`. If it was customised, run
   `python3 scripts/add_glossary_links.py <site>`, which patches the glossary block into its own script and CSS.
3. Make the glossary ids unique and add each entry's names to `data.json`.
4. Serve it, run `check_terms.mjs` and `dogfood.mjs`, then republish the page (the published copy minus the host's
   wrapper, everything between `<body>` and `</body>`) with `data.json`, `guide.js` and `guide.css` in `files`.

