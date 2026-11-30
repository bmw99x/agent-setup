"""Line anchors into a merge request's diff, and the lines they point at.

GitLab anchors a diff line as sha1(path)_<old line>_<new line> (old is 0 in a new file; an added line in a modified
file carries the old side's current position). GitHub anchors a file as #diff-<sha256(path)> and a line by appending
R<new line>. Compute both against the change's own base and head (the forge's diff_refs), never a local merge base.

    python3 anchors.py <repo> <base_sha> <head_sha> <content.json> [--forge gitlab|github] [--change <project>!<n>]

Fills "line" and "anchor" on every object holding "path" and "symbol"; fails on a symbol it cannot find.
With --change the diff comes from the forge itself (GitLab MR diffs API), which is the only source that numbers lines
exactly as the forge does: its rename detection differs from git's, and a renamed file's old lines change the anchor.
Without it, git diff -M is the fallback; check_links.py then compares against the forge.
"""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout


def symbol_line(repo: str, head: str, path: str, symbol: str) -> int:
    """The first line of the file at head holding the symbol verbatim."""
    for number, text in enumerate(git(repo, "show", f"{head}:{path}").splitlines(), start=1):
        if symbol in text:
            return number
    raise LookupError(f"{symbol!r} is not in {path} at {head[:8]}")


_DIFFS: dict[tuple[str, str, str], dict[str, list[str]]] = {}


CHANGE: str | None = None  # "<project>!<number>" on GitLab: read the diff from the forge


def forge_diffs(change: str) -> dict[str, list[str]]:
    """Each file's diff lines as GitLab serves them for the change's latest version, keyed by new path."""
    project, number = change.rsplit("!", 1)
    files, page = {}, 1
    while True:
        out = subprocess.run(["glab", "api", f"projects/{project.replace('/', '%2F')}/merge_requests/{number}/diffs?per_page=100&page={page}"],
                             capture_output=True, text=True, check=True).stdout
        batch = json.loads(out or "[]")
        if not batch:
            return files
        for item in batch:
            files[item["new_path"]] = item["diff"].splitlines()
        page += 1


def file_diffs(repo: str, base: str, head: str) -> dict[str, list[str]]:
    """Each file's diff lines keyed by its new path: the forge's own when CHANGE is set, else git's with renames."""
    key = (repo, base, head)
    if key not in _DIFFS and CHANGE:
        _DIFFS[key] = forge_diffs(CHANGE)
    if key not in _DIFFS:
        files: dict[str, list[str]] = {}
        current = None
        for row in git(repo, "diff", "-M", "-U3", base, head).splitlines():
            if row.startswith("diff --git "):
                current = None
            elif row.startswith("+++ "):
                current = None if row == "+++ /dev/null" else row[6:]
                files[current] = []
            elif current is not None:
                files[current].append(row)
        _DIFFS[key] = files
    return _DIFFS[key]


def gitlab_anchor(repo: str, base: str, head: str, path: str, target: int) -> str:
    digest = hashlib.sha1(path.encode()).hexdigest()
    old = new = None
    for row in file_diffs(repo, base, head).get(path, []):
        hunk = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", row)
        if hunk:
            old, new = int(hunk[1]), int(hunk[2])
            continue
        if new is None or row.startswith("\\"):
            continue
        if row.startswith("+"):
            if new == target:
                return f"{digest}_{old}_{new}"
            new += 1
        elif row.startswith("-"):
            old += 1
        else:
            if new == target:
                return f"{digest}_{old}_{new}"
            old += 1
            new += 1
    return digest  # outside the diff's hunks: the file anchor


def github_anchor(path: str, target: int) -> str:
    return f"diff-{hashlib.sha256(path.encode()).hexdigest()}R{target}"


def fill(obj, repo: str, base: str, head: str, forge: str) -> None:
    if isinstance(obj, dict):
        if "path" in obj and "symbol" in obj:
            obj["line"] = symbol_line(repo, head, obj["path"], obj["symbol"])
            obj["anchor"] = (gitlab_anchor(repo, base, head, obj["path"], obj["line"]) if forge == "gitlab"
                             else github_anchor(obj["path"], obj["line"]))
        for value in obj.values():
            fill(value, repo, base, head, forge)
    elif isinstance(obj, list):
        for value in obj:
            fill(value, repo, base, head, forge)


if __name__ == "__main__":
    repo, base, head, content = sys.argv[1:5]
    forge = sys.argv[sys.argv.index("--forge") + 1] if "--forge" in sys.argv else "gitlab"
    CHANGE = sys.argv[sys.argv.index("--change") + 1] if "--change" in sys.argv else None
    data = json.loads(Path(content).read_text())
    fill(data, repo, base, head, forge)
    Path(content).write_text(json.dumps(data, indent=1))
    print(f"anchors filled in {content}")
