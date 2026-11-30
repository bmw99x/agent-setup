# Example: order holds

A complete review guide for a fictional change: "Acme Orders" lets support put an order on hold. Everything here is
invented. `make_repo.sh` creates the repository; `build.py` builds the guide with the skill's own scripts, its domain
map drawn by `visuals-for-understanding`.

```bash
python3 skills/review-homework/examples/order-holds/build.py /tmp/holds-guide
cd /tmp/holds-guide/site && python3 -m http.server 8765 --bind 127.0.0.1
```

Then run the skill's checks on `/tmp/holds-guide/site`: `check_diagrams.mjs`, `check_links.py --offline`, `dogfood.mjs`.

| Home | Domain map, a term hovered |
|---|---|
| ![](screenshots/home.png) | ![](screenshots/domain-map-dark.png) |

| Evidence chart | C4 container view | A sitting on a phone |
|---|---|---|
| ![](screenshots/evidence-dark.png) | ![](screenshots/c4.png) | ![](screenshots/sitting-phone.png) |
