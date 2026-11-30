"""Assembles a guide's site from its config and the content agents' files, with the skill's other scripts.

    python3 assemble.py <config.json> <content dir> <site dir>

config.json (everything about the change comes from the forge; nothing here is typed from memory):
{
  "title": "Orders review", "storageKey": "orders-review-412",
  "forge": "gitlab" | "github", "project": "group/project", "number": 412, "web": "https://gitlab.com/group/project",
  "repo": "<local checkout>", "base": "<diff_refs base sha>", "head": "<diff_refs head sha>",
  "effort": {"1": 4, "2": 3, ...},                     # per sitting, 1-4
  "home": {"kicker": "...", "heading": "...", "how": [[title, text], ...]},   # intent/before/after/domain from home.json
  "handson": {"title", "effort", "links": [[label, url]], "explorerIntro"},  # tries/intro from handson.json, optional
  "openapi": "<full spec path>", "apiPaths": "<api.json: the paths this change touches>",   # optional
  "api": {"start", "examples", "choices", "groups"},  # see references/data-schema.md
  "preview": {"sha": "<short sha the preview runs>"},
  "tables": "<tables.json: {name: {what, writes, reads, sitting, cols, indexes, partition}}>", "groups": {...}, "edges": [...],
  "related": [["Billing service guide", "https://..."]]    # sibling guides for the same feature, shown on the home page
}
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
SKILL = SCRIPTS.parent
VISUALS = SKILL.parent / "visuals-for-understanding/scripts"


def run(*args: str) -> None:
    subprocess.run([sys.executable, *args], check=True)


def main() -> None:
    config_path, content, site = (Path(p).resolve() for p in sys.argv[1:4])
    c = json.loads(config_path.read_text())
    site.mkdir(parents=True, exist_ok=True)
    forge, web, n = c["forge"], c["web"].rstrip("/"), c["number"]
    change = f'{c["project"]}!{n}' if forge == "gitlab" else None
    mr = f"{web}/-/merge_requests/{n}" if forge == "gitlab" else f"{web}/pull/{n}"

    sittings = []
    for path in sorted(content.glob("s[0-9]*.json"), key=lambda p: int(p.stem[1:])):
        args = [str(SCRIPTS / "anchors.py"), c["repo"], c["base"], c["head"], str(path), "--forge", forge]
        run(*args, *(["--change", change] if change else []))
        s = json.loads(path.read_text())
        for key in ("evidence", "supplementary", "skip", "tables", "checks", "steps"):
            s.setdefault(key, [])
        s["effort"] = c["effort"][str(s["n"])]
        if s.get("c4spec"):
            raw = s.pop("c4spec")
            spec = {**raw.get("spec", raw), "caption": raw.get("caption", raw.get("spec", {}).get("caption"))}  # nested or flat
            (content / f"c4-s{s['n']}.json").write_text(json.dumps(spec))
            run("-I", str(VISUALS / "c4_map.py"), str(content / f"c4-s{s['n']}.json"), str(content / f"c4-s{s['n']}.svg"))
            s["c4"] = {"caption": spec.get("caption", "C4 container view."), "svg": (content / f"c4-s{s['n']}.svg").read_text()}
        else:
            s.setdefault("c4", None)
        for check in s["checks"]:
            if check.get("commit"):
                check["commit"] = subprocess.run(["git", "-C", c["repo"], "rev-parse", check["commit"]],
                                                 capture_output=True, text=True, check=True).stdout.strip()
        sittings.append(s)

    home = json.loads((content / "home.json").read_text())
    data = {"title": c["title"], "storageKey": c["storageKey"], "mr": mr, "mrLabel": f"MR !{n}" if forge == "gitlab" else f"PR #{n}",
            "diffUrl": f"{mr}/diffs" if forge == "gitlab" else f"{mr}/files",
            "commitUrl": f"{mr}/diffs?commit_id={{sha}}" if forge == "gitlab" else f"{mr}/commits/{{sha}}",
            "blob": f'{web}/-/blob/{c["head"]}' if forge == "gitlab" else f'{web}/blob/{c["head"]}',
            "project": c["project"], "number": n, "forge": forge, "base": c["base"], "head": c["head"],
            "knownShas": [c.get("preview", {}).get("sha", "")], "preview": c.get("preview", {}),
            "home": {**c["home"], **{k: home[k] for k in ("intent", "before", "after", "domain") if k in home},
                     "related": c.get("related", [])},
            "glossary": home.get("glossary", []), "sittings": sittings,
            "checkCount": sum(len(s["checks"]) for s in sittings)}
    if home.get("domainMap"):
        spec = home["domainMap"]
        for box in spec["boxes"]:
            box.setdefault("link", f'#g-{box["id"]}')
        (content / "domain.json").write_text(json.dumps(spec))
        run("-I", str(VISUALS / "domain_map.py"), str(content / "domain.json"), str(content / "domain.svg"))
        data["domainSvg"] = (content / "domain.svg").read_text()

    if c.get("handson"):
        extra = json.loads((content / "handson.json").read_text()) if (content / "handson.json").exists() else {}
        data["handson"] = {**c["handson"], **extra}
        hands = len(sittings) + 1
        sittings.append({"n": hands, "title": c["handson"]["title"], "summary": extra.get("intro", ""), "handson": True,
                         "effort": c["handson"]["effort"], "checks": [], "steps": [], "tables": [], "supplementary": [],
                         "skip": [], "evidence": [], "c4": None})
    if c.get("openapi"):
        full = json.loads(Path(c["openapi"]).read_text())
        wanted = set(json.loads(Path(c["apiPaths"]).read_text())) if c.get("apiPaths") else set(full["paths"])
        paths = {p: o for p, o in full["paths"].items() if p in wanted}
        schemas, todo = {}, [json.dumps(paths)]
        while todo:
            for name in {r.split('"')[0] for r in todo.pop().split('"#/components/schemas/')[1:]}:
                if name not in schemas and name in full.get("components", {}).get("schemas", {}):
                    schemas[name] = full["components"]["schemas"][name]
                    todo.append(json.dumps(schemas[name]))
        servers = [{"url": g["base"], "description": g["title"]} for g in c["api"]["groups"]]
        data["openapi"] = {"openapi": full["openapi"], "info": {"title": f'{c["title"]}: API', "version": c["head"][:8]},
                           "servers": servers, "paths": paths, "components": {"schemas": schemas}}
        data["api"] = c["api"]
        (site / "openapi.json").write_text(json.dumps(data["openapi"], indent=1))
    if c.get("tables"):
        tables_file = content / "tables.anchored.json"  # each table's path and symbol (its create statement) anchored like any line
        shutil.copy(c["tables"], tables_file)
        run(str(SCRIPTS / "anchors.py"), c["repo"], c["base"], c["head"], str(tables_file), "--forge", forge,
            *(["--change", change] if change else []))
        tables = json.loads(tables_file.read_text())
        data.update(tables=tables, groups=c["groups"], edges=c.get("edges", []))

    known = set(data.get("tables", {}))
    for s in sittings:  # a table chip links to the tables page, so only tables the guide documents keep one
        s["tables"] = [t for t in s["tables"] if t in known]
    (site / "data.json").write_text(json.dumps(data))
    for name in ("guide.css", "guide.js"):
        shutil.copy(SKILL / "assets/site" / name, site / name)
    run(str(SCRIPTS / "build_pages.py"), str(site))
    print(f"assembled {site}: {len(sittings)} sittings, {data['checkCount']} points")


if __name__ == "__main__":
    main()
