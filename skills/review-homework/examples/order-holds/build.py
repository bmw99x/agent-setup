"""Builds the example guide end to end with the skill's own scripts, from the fictional Acme Orders repository.

    python3 skills/review-homework/examples/order-holds/build.py <work dir>

Steps match the skill: make the repo, fill anchors, assemble data.json, copy the template, build the pages. Then run
the checks the skill runs (check_diagrams, check_links --offline, dogfood) on <work dir>/site.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent.parent                                   # skills/review-homework
DOMAIN_MAP = SKILL.parent / "visuals-for-understanding/scripts/domain_map.py"
C4_MAP = SKILL.parent / "visuals-for-understanding/scripts/c4_map.py"
work = Path(sys.argv[1]).resolve()
repo, site, content = work / "acme-orders", work / "site", work / "content"
for path in (site, content):
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)

out = subprocess.run([str(HERE / "make_repo.sh"), str(repo)], capture_output=True, text=True, check=True).stdout.split()
base, head = out[1], out[3]
PR = "https://github.com/acme/orders/pull/412"

sittings = []
for n in (1, 2, 3):
    target = content / f"s{n}.json"
    shutil.copy(HERE / "content" / f"s{n}.json", target)
    subprocess.run([sys.executable, str(SKILL / "scripts/anchors.py"), str(repo), base, head, str(target), "--forge", "github"], check=True)
    s = json.loads(target.read_text())
    s.setdefault("evidence", [])
    s.setdefault("c4", None)
    if s.get("c4spec"):  # C4 views come from c4_map.py, never Mermaid's C4 layout
        spec = s.pop("c4spec")
        (content / f"c4-s{n}.json").write_text(json.dumps(spec))
        subprocess.run([sys.executable, "-I", str(C4_MAP), str(content / f"c4-s{n}.json"), str(content / f"c4-s{n}.svg")], check=True)
        s["c4"] = {"caption": spec["caption"], "svg": (content / f"c4-s{n}.svg").read_text()}
    s["effort"] = {1: 3, 2: 2, 3: 2}[n]
    sittings.append(s)
sittings.append({"n": 4, "title": "Try it on the preview", "summary": "Hold and release a real order on the preview, and watch it leave and rejoin the pick list.",
                 "effort": 1, "handson": True, "checks": [], "steps": [], "tables": [], "supplementary": [], "skip": [], "evidence": [], "c4": None})

data = {
    "title": "Order holds review", "storageKey": "acme-orders-412",
    "mr": PR, "mrLabel": "PR #412", "diffUrl": f"{PR}/files", "commitUrl": f"{PR}/commits/{{sha}}",
    "blob": f"https://github.com/acme/orders/blob/{head}", "project": "acme/orders", "number": 412, "forge": "github",
    "base": base, "head": head, "knownShas": [],
    "home": {
        "kicker": f"Review guide · acme/orders #412 · holds @ {head[:8]}",
        "heading": "Order holds, in four sittings",
        "intent": "Let support put a suspicious or unpaid order on hold so it does not ship, and release it by hand or "
                  "automatically after 48 hours. Rolling back is dropping the routes; the table is additive.",
        "before": [{"name": "Support", "text": "emails the warehouse to stop an order"}, {"name": "Warehouse", "via": "email", "text": "removes it by hand, if it sees the email in time"}],
        "after": [{"name": "Support tool", "text": "holds the order with a reason"}, {"name": "Orders API", "via": "POST holds", "new": True, "lines": ["order_holds"]},
                  {"name": "Pick list", "via": "skips held", "text": "never offers a held order"}, {"name": "Expiry sweep", "via": "after 48 h", "new": True, "text": "releases forgotten holds"}],
        "domain": ["<b>Orders</b> are placed by customers and paid by the payments service. The <b>warehouse</b> picks paid orders from a pick list. "
                   "<b>Support</b> sometimes needs to stop an order before it is picked: a fraud check, a failed payment retry, a doubtful address.",
                   "This change adds the hold: a record that pauses one order. The risky seams are the rule that an order has one open hold at a time, "
                   "and the pick list, which must never offer a held order."],
        "domainCaption": "The domain in its own words. Hover a term to see its relationships; select it for its definition.",
        "how": [["One area per sitting", "Each page walks one area in reading order, with its own diagrams."],
                ["Short on time? Start with the points", "Each page ends with a few points worth a close look, each linked to its line."],
                ["Comments go to GitHub", "Links open the pull request's diff at the line, so comments land on the PR as usual."]],
    },
    "glossary": [["order", "Order", "A customer's purchase. Once paid, it appears on the pick list."],
                 ["hold", "Hold", "A record that stops one order from shipping until it is released. An order has at most one open hold."],
                 ["hold-reason", "Hold reason", "Why the order is held: fraud review, payment retry or address check."],
                 ["release", "Release", "Ending a hold, by hand or by the expiry sweep. Releasing twice changes nothing."],
                 ["expiry-sweep", "Expiry sweep", "A scheduled job that releases holds past their expiry, in batches."],
                 ["pick-list", "Pick list", "The warehouse's list of paid orders with no open hold, oldest first."],
                 ["customer", "Customer", "Who placed the order."]],
    "sittings": sittings, "checkCount": sum(len(s["checks"]) for s in sittings),
    "handson": {"title": "Try it on the preview", "effort": 1, "intro": "The preview runs this pull request with a copy of last week's orders.",
                "tries": [{"title": "Hold an order", "text": "Use the explorer below to hold order A-1001 for address_check, then hold it again: the second answers 409."},
                          {"title": "Watch the pick list", "text": "A-1001 is gone from the warehouse view. Release the hold and it is back on the next refresh.",
                           "url": "https://warehouse-pr-412.preview.example.com", "urlText": "warehouse-pr-412.preview.example.com"}],
                "links": [["Preview API docs", "https://orders-pr-412.preview.example.com/docs"]],
                "explorerIntro": "Built from the service's OpenAPI spec. Calls go to the preview with your staff token."},
    "openapi": {"openapi": "3.1.0", "info": {"title": "Acme Orders: holds", "version": head[:8]},
                "servers": [{"url": "https://orders-pr-412.preview.example.com"}],
                "paths": {"/orders/{order_id}": {"get": {"summary": "Get order", "description": "One order with its status.", "parameters": [{"name": "order_id", "in": "path", "required": True, "schema": {"type": "string"}}]}},
                          "/orders/{order_id}/holds": {"post": {"summary": "Put on hold", "description": "Hold an order: 409 if it already has an open hold, 422 for an unknown reason.",
                                                                "parameters": [{"name": "order_id", "in": "path", "required": True, "schema": {"type": "string"}}],
                                                                "requestBody": {"content": {"application/json": {"schema": {"type": "object", "required": ["reason"], "properties": {"reason": {"type": "string", "enum": ["fraud_review", "payment_retry", "address_check"]}}}}}}}},
                          "/orders/{order_id}/holds/{hold_id}": {"delete": {"summary": "Release", "description": "Release a hold; releasing a released hold is still 204.",
                                                                            "parameters": [{"name": "order_id", "in": "path", "required": True, "schema": {"type": "string"}}, {"name": "hold_id", "in": "path", "required": True, "schema": {"type": "string"}}]}}},
                "components": {"schemas": {}}},
    "api": {"start": "/orders/{order_id}/holds", "examples": {"order_id": "A-1001", "hold_id": "h-7f3c"},
            "groups": [{"title": "Orders API on the preview", "match": ".*", "base": "https://orders-pr-412.preview.example.com", "writes": True,
                        "headers": ["Authorization: Bearer $STAFF_TOKEN"], "runTitle": "Run in your terminal, with your staff token in $STAFF_TOKEN"}]},
    "preview": {"sha": head[:8]},
    "tables": {"order_holds": {"what": "One row per hold: which order, why, when it expires and when it was released.", "writes": "POST and DELETE holds, the expiry sweep",
                               "reads": "The pick list, the sweep", "sitting": 1, "partition": None, "anchor": "",
                               "cols": [["id", "uuid", True, None, False], ["order_id", "uuid", False, "public.orders.id", False], ["reason", "text", False, None, False],
                                        ["placed_at", "timestamp with time zone", False, None, False], ["expires_at", "timestamp with time zone", False, None, False],
                                        ["released_at", "timestamp with time zone", False, None, True]],
                               "indexes": [["uq_order_holds_open", ["order_id"], True, "released_at IS NULL"], ["ix_order_holds_expiry", ["expires_at"], False, "released_at IS NULL"]]},
               "orders": {"what": "Customers' orders and their status. Unchanged by this pull request.", "writes": "Checkout, payments", "reads": "Everything", "sitting": 3,
                          "partition": None, "anchor": "", "cols": [["id", "uuid", True, None, False], ["customer_id", "uuid", False, None, False], ["status", "text", False, None, False], ["total_cents", "bigint", False, None, False]],
                          "indexes": []}},
    "groups": {"Ordering": ["orders", "order_holds"]},
    "edges": [["order_holds", "orders", "order_id", "fk"]],
}
# the table's create statement, anchored like any other line
probe = {"t": {"path": "migrations/0007_order_holds.sql", "symbol": "CREATE TABLE order_holds"}}
(content / "tables.json").write_text(json.dumps(probe))
subprocess.run([sys.executable, str(SKILL / "scripts/anchors.py"), str(repo), base, head, str(content / "tables.json"), "--forge", "github"], check=True)
data["tables"]["order_holds"]["anchor"] = json.loads((content / "tables.json").read_text())["t"]["anchor"]
data["tables"]["orders"]["anchor"] = data["tables"]["order_holds"]["anchor"]

# the domain map, drawn by visuals-for-understanding: terms in the business's words, linked to their glossary entries
spec = {"title": "A hold pauses one order between payment and the pick list",
        "contexts": {"ordering": {"label": "Ordering", "colour": "caller"}, "holds": {"label": "Holds", "colour": "accent"},
                     "fulfilment": {"label": "Fulfilment", "colour": "callee"}},
        "core": "hold",
        "boxes": [{"id": "customer", "col": 0, "row": 0, "context": "ordering", "name": "Customer", "lines": ["Places and pays for orders"]},
                  {"id": "order", "col": 0, "row": 1, "context": "ordering", "name": "Order", "lines": ["Status · total", "Paid orders ship"]},
                  {"id": "hold-reason", "col": 1, "row": 0, "context": "holds", "name": "Hold reason", "lines": ["Fraud review · payment retry", "Address check"]},
                  {"id": "hold", "col": 1, "row": 1, "context": "holds", "name": "Hold", "lines": ["One open hold per order", "Expires after 48 hours"]},
                  {"id": "release", "col": 1, "row": 2, "context": "holds", "name": "Release", "lines": ["By hand or by the sweep", "Safe to repeat"]},
                  {"id": "pick-list", "col": 2, "row": 1, "context": "fulfilment", "name": "Pick list", "lines": ["Paid, not held", "Oldest first"]},
                  {"id": "expiry-sweep", "col": 2, "row": 2, "context": "fulfilment", "name": "Expiry sweep", "lines": ["Scheduled · batches of 500"]}],
        "edges": [{"from": "customer", "to": "order", "label": "places"}, {"from": "hold", "to": "order", "label": "pauses"},
                  {"from": "hold", "to": "hold-reason", "label": "gives"}, {"from": "release", "to": "hold", "label": "ends"},
                  {"from": "pick-list", "to": "hold", "label": "skips"}, {"from": "expiry-sweep", "to": "release", "label": "makes"}]}
for box in spec["boxes"]:
    box["link"] = f"#g-{box['id']}"
(content / "domain.json").write_text(json.dumps(spec))
subprocess.run([sys.executable, "-I", str(DOMAIN_MAP), str(content / "domain.json"), str(content / "domain.svg")], check=True)
data["domainSvg"] = (content / "domain.svg").read_text()
(site / "data.json").write_text(json.dumps(data))
(site / "openapi.json").write_text(json.dumps(data["openapi"], indent=1))
for name in ("guide.css", "guide.js"):
    shutil.copy(SKILL / "assets/site" / name, site / name)
subprocess.run([sys.executable, str(SKILL / "scripts/build_pages.py"), str(site)], check=True)
print(f"built {site} from {repo} ({base[:8]}..{head[:8]})")
