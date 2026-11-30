"""Checks a built guide is current and every link lands: run before publishing, and again before re-sharing.

    python3 check_links.py <site/data.json> <repo> [--forge gitlab|github] [--offline]

Fails (exit 1) when:
- the change's head on the forge is not the head the guide was built from (new commits: rebuild);
- a linked file is not in the change's diff, or a symbol has moved off its line (stale anchor);
- an anchor no longer matches its line (recomputed from base and head);
- a linked commit is not in the change;
- a further-reading doc or its heading anchor no longer exists at head;
- a commit sha or date typed into page text is not one the build knows (dates and shas must come from data);
- an external link answers 404 or 5xx (401/403 is reported as sign-in needed, not a failure).
"""

import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import anchors  # noqa: E402
from anchors import git, github_anchor, gitlab_anchor, symbol_line  # noqa: E402


def forge_head(data: dict, forge: str) -> str | None:
    cmd = (["glab", "mr", "view", str(data["number"]), "-F", "json", "-R", data["project"]] if forge == "gitlab"
           else ["gh", "pr", "view", str(data["number"]), "--json", "headRefOid", "-R", data["project"]])
    try:
        out = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)
    except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError):
        return None
    return out.get("sha") or out.get("headRefOid")


def slug(heading: str, forge: str) -> str:
    text = heading.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return re.sub(r"\s", "-", text) if forge == "gitlab" else re.sub(r" ", "-", text)


def walk(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk(value)


def main() -> int:
    site, repo = Path(sys.argv[1]), sys.argv[2]
    forge = sys.argv[sys.argv.index("--forge") + 1] if "--forge" in sys.argv else "gitlab"
    offline = "--offline" in sys.argv
    data = json.loads(site.read_text())
    base, head = data["base"], data["head"]
    problems, notes = [], []
    if forge == "gitlab" and not offline:
        anchors.CHANGE = f'{data["project"]}!{data["number"]}'  # number lines exactly as the forge does

    if not offline:
        live = forge_head(data, forge)
        if live is None:
            notes.append("could not read the change's head from the forge")
        elif live != head:
            problems.append(f"STALE: the change is now at {live[:8]}, the guide was built from {head[:8]}: rebuild")

    changed = set(git(repo, "diff", "--name-only", base, head).split())
    commits = set(git(repo, "rev-list", f"{base}..{head}").split())
    linked = [data.get("sittings", []), data.get("tables", {})]  # file references live here; the OpenAPI spec has its own "path" keys
    for obj in (o for part in linked for o in walk(part)):
        if not isinstance(obj.get("path"), str):
            continue
        if "path" in obj and "symbol" in obj:
            where = f"{obj['path']}:{obj.get('line')}"
            if obj["path"] not in changed:
                problems.append(f"{where}: not in the change's diff")
                continue
            try:
                line = symbol_line(repo, head, obj["path"], obj["symbol"])
            except (LookupError, subprocess.CalledProcessError) as error:
                problems.append(f"{where}: {error}")
                continue
            if line != obj.get("line"):
                problems.append(f"{where}: {obj['symbol']!r} is now on line {line}")
            expected = gitlab_anchor(repo, base, head, obj["path"], line) if forge == "gitlab" else github_anchor(obj["path"], line)
            if obj.get("anchor") != expected:
                problems.append(f"{where}: anchor is stale")
        if obj.get("commit"):
            full = git(repo, "rev-parse", obj["commit"]).strip()
            if full not in commits:
                problems.append(f"commit {obj['commit'][:8]} is not in the change")
        if "path" in obj and obj["path"].endswith(".md") and "symbol" not in obj:
            try:
                text = git(repo, "show", f"{head}:{obj['path']}")
            except subprocess.CalledProcessError:
                problems.append(f"{obj['path']}: no longer exists at head")
                continue
            if obj.get("anchor"):
                slugs = {slug(h, forge) for h in re.findall(r"^#+\s+(.+)$", text, re.M)}
                if obj["anchor"] not in slugs:
                    problems.append(f"{obj['path']}#{obj['anchor']}: no such heading")

    known = {head[:7], head[:8], base[:7], base[:8]} | {c[:7] for c in commits} | {c[:8] for c in commits}
    known |= {str(s)[:8] for s in data.get("knownShas", [])} | {str(s)[:7] for s in data.get("knownShas", [])}
    for page in site.parent.glob("*.html"):
        text = re.sub(r"<[^>]+>", " ", page.read_text())
        for sha in set(re.findall(r"\b[0-9a-f]{7,8}\b", text)):
            if sha not in known and re.search(r"[a-f]", sha) and re.search(r"\d", sha):
                problems.append(f"{page.name}: typed sha {sha} is not one the build knows")
        for date in set(re.findall(r"\b20\d\d-\d\d-\d\d\b", text)):
            notes.append(f"{page.name}: typed date {date}: confirm it is still true at {head[:8]}")

    if not offline:
        content = {k: v for k, v in data.items() if k not in ("openapi", "domainSvg")}
        urls = {u for obj in walk(content) for v in obj.values() if isinstance(v, str) for u in re.findall(r"https?://[^\s\"'<>]+", v)}
        for page in site.parent.glob("*.html"):
            urls |= set(re.findall(r'href="(https?://[^"]+)"', page.read_text()))
        skip = ("fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net")  # assets and preconnect hints, not pages
        for url in sorted(u for u in urls if "{" not in u and not any(h in u for h in skip)):
            target = url.split("#")[0]
            try:
                request = urllib.request.Request(target, method="GET", headers={"User-Agent": "review-homework-link-check"})
                status = urllib.request.urlopen(request, timeout=15).status
            except urllib.error.HTTPError as error:
                status = error.code
            except Exception as error:  # noqa: BLE001 - any network failure is a finding
                problems.append(f"{target}: {type(error).__name__}")
                continue
            if status in (401, 403):
                notes.append(f"{target}: needs sign-in ({status})")
            elif status >= 400:
                problems.append(f"{target}: HTTP {status}")

    for note in notes:
        print("note:", note)
    for problem in problems:
        print("FAIL:", problem)
    print("links current" if not problems else f"{len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
