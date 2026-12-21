"""Fund payouts the price provider has not put into its adjusted price yet.

An adjusted price should not fall when a fund pays money out. Yahoo's PDBC series still showed -25.5% on 3 Dec 2026, the
day PDBC went ex a $4.48708 payout. `apply` corrects such a series with the payouts Alpaca, the broker, reports
(state/reality/corporate_actions.json), and only when the numbers agree: price after the payout plus the payout must be
within TOLERANCE of the price before it. A fall no recorded payout explains is left as it is, so the data check
(tools/fb46/dataq.py, unchanged) keeps refusing the fund. The as-traded `close` is never changed.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACTIONS = ROOT / "state" / "reality" / "corporate_actions.json"
TOLERANCE = 0.03


def recorded(path: Path = ACTIONS) -> dict:
    """{symbol: {ex_date: total cash per share}} from the broker's corporate-actions record."""
    out: dict = {}
    for a in (json.loads(path.read_text()).get("actions") or {}).get("cash_dividends") or []:
        d = out.setdefault(a["symbol"], {})
        d[a["ex_date"]] = d.get(a["ex_date"], 0.0) + float(a["rate"])
    return out


def apply(rows: list, payouts: dict) -> tuple:
    """rows: [(date, close, adjclose)] in date order, one fund. Returns (corrected rows, what was done, as text)."""
    rows, log = [tuple(r) for r in rows], []
    for ex in sorted(payouts):
        k = next((i for i, r in enumerate(rows) if r[0] == ex), None)
        if not k:                                   # no bar on that day, or nothing before it
            continue
        cash, (_, c0, a0), (_, c1, a1) = payouts[ex], rows[k - 1], rows[k]
        share = cash / c0
        if (a0 / c0) / (a1 / c1) <= 1 - share / 2:   # already in the adjusted price
            continue
        gap = (c1 + cash) / c0 - 1
        if abs(gap) > TOLERANCE:
            log.append(f"{ex}: payout {cash} does not explain the move ({c0:.2f} to {c1:.2f}): left as it is")
            continue
        rows = [(d, c, a * (1 - share)) if i < k else (d, c, a) for i, (d, c, a) in enumerate(rows)]
        log.append(f"{ex}: payout {cash} put into the adjusted price ({c1 / c0 - 1:+.1%} as traded, {gap:+.1%} with it)")
    return rows, log


def correct_file(path: Path, payouts: dict | None = None) -> list:
    payouts = recorded() if payouts is None else payouts
    by: dict = {}
    with path.open() as f:
        for r in csv.DictReader(f):
            by.setdefault(r["symbol"], []).append((r["date"], float(r["close"]), float(r["adjclose"])))
    log = []
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "date", "close", "adjclose"])
        for s, rows in by.items():
            rows, done = apply(rows, payouts.get(s, {}))
            log += [f"{s} {x}" for x in done]
            w.writerows((s, *r) for r in rows)
    return log
