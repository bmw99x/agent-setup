#!/usr/bin/env bash
# Creates the fictional "Acme Orders" repository the example guide is built from: a base commit, then a change
# adding order holds in three commits. Everything here is invented for the example.
set -euo pipefail
repo="${1:?usage: make_repo.sh <dir>}"
rm -rf "$repo" && mkdir -p "$repo" && cd "$repo" && git init -q -b main
git config user.email "example@example.com" && git config user.name "Example Author"
mkdir -p orders docs/decisions migrations
cat > orders/models.py <<'PY'
"""Orders and their lines."""
from dataclasses import dataclass


@dataclass
class Order:
    id: str
    customer_id: str
    status: str  # placed, paid, shipped, cancelled
    total_cents: int
PY
cat > orders/api.py <<'PY'
"""HTTP routes for orders."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/orders/{order_id}")
async def get_order(order_id: str) -> dict:
    """One order with its status."""
    return {"id": order_id}
PY
cat > README.md <<'MD'
# Acme Orders

Takes orders, charges them and hands them to the warehouse.
MD
git add -A && git commit -qm "feat: orders service"

cat > migrations/0007_order_holds.sql <<'SQL'
CREATE TABLE order_holds (
    id uuid PRIMARY KEY,
    order_id uuid NOT NULL REFERENCES orders (id),
    reason text NOT NULL CHECK (reason IN ('fraud_review', 'payment_retry', 'address_check')),
    placed_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    released_at timestamptz
);
CREATE UNIQUE INDEX uq_order_holds_open ON order_holds (order_id) WHERE released_at IS NULL;
CREATE INDEX ix_order_holds_expiry ON order_holds (expires_at) WHERE released_at IS NULL;
SQL
cat > orders/holds.py <<'PY'
"""Holds stop an order from shipping until someone, or the clock, releases them."""
from dataclasses import dataclass
from datetime import datetime, timedelta

HOLD_REASONS = ("fraud_review", "payment_retry", "address_check")
DEFAULT_HOLD = timedelta(hours=48)


class OrderAlreadyHeld(Exception):
    """An order has one open hold at a time: 409."""


@dataclass
class Hold:
    id: str
    order_id: str
    reason: str
    expires_at: datetime
    released_at: datetime | None = None


def place_hold(store, order_id: str, reason: str, now: datetime) -> Hold:
    """Open a hold; the partial unique index refuses a second open hold on the same order."""
    if reason not in HOLD_REASONS:
        raise ValueError(f"Unknown hold reason {reason}")
    return store.insert_hold(order_id, reason, expires_at=now + DEFAULT_HOLD)


def release_hold(store, hold_id: str, now: datetime) -> Hold:
    """Close a hold; releasing one twice is a no-op, so retries are safe."""
    return store.release(hold_id, released_at=now)


def release_expired(store, now: datetime, batch: int = 500) -> int:
    """Release holds past their expiry, a batch at a time, oldest first."""
    released = 0
    while ids := store.expired_hold_ids(now, limit=batch):
        released += store.release_many(ids, released_at=now)
    return released
PY
git add -A && git commit -qm "feat(holds): an order can be held, and released by hand or on expiry"

cat >> orders/api.py <<'PY'


@router.post("/orders/{order_id}/holds", status_code=201)
async def put_on_hold(order_id: str, body: dict) -> dict:
    """Hold an order: 409 if it already has an open hold, 422 for an unknown reason."""
    return {"order_id": order_id, "reason": body["reason"]}


@router.delete("/orders/{order_id}/holds/{hold_id}", status_code=204)
async def release(order_id: str, hold_id: str) -> None:
    """Release a hold; releasing a released hold is still 204."""
PY
cat > orders/shipping.py <<'PY'
"""Hands paid orders to the warehouse."""


def shippable_orders(store) -> list[str]:
    """Paid orders with no open hold, oldest first: the warehouse's pick list."""
    return store.paid_order_ids_without_open_hold()
PY
git add -A && git commit -qm "feat(holds): routes, and shipping skips held orders"

cat > docs/decisions/holds.md <<'MD'
# Order holds: decisions

## One open hold per order, enforced by the database (2026-03-02)

A partial unique index on `order_id` where `released_at IS NULL` refuses a second open hold, so two clerks holding
the same order at once cannot both succeed. The API answers the refusal with 409.

## The pick list reads open holds through a partial index (2026-03-04)

The warehouse pick list joins paid orders to open holds. On a copy of production (4.1M orders, 38k open holds):

| read | before | after |
| --- | --- | --- |
| pick list, first page | 2.4 s | 0.08 s |
| expiry sweep, one batch | 1.9 s | 0.05 s |
MD
git add -A && git commit -qm "docs(holds): decisions and the pick list measurements"
echo "base $(git rev-parse HEAD~3) head $(git rev-parse HEAD)"
