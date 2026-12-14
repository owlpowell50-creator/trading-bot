"""Demonstrations of the event lab on real data, written to state/eventlab/demo.json. Research only: describes past
prices, chooses no rule, places no order.

1. Earnings event study: every earnings release PROJECT REALITY recorded for NVDA, COST and V (state/reality/
   earnings_*.json: the EDGAR acceptance time of each press release, Jan 2025 - Dec 2026), against SPY with the market
   model. The acceptance time decides day 0: after 16:00 New York time the first day anyone could trade is the next
   session. Prices: data/eventlab/prices.csv (GitHub job "Event lab data"). Releases from Dec 2025 on fall in the
   owner's replay-and-learn year (9 Dec 2026): described here, never used to choose a rule.
2. Execution check of research-loop strategies: the loop's same-close back-test next to the engine's next-open and
   next-close fills (adapter.compare), on the loop's own window (2007-07-02 to 2025-11-28).

    python -m tools.eventlab demo
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import adapter, study
from .data import ROOT, load_ohlcv

PRICES = ROOT / "data" / "eventlab" / "prices.csv"
OUT = ROOT / "state" / "eventlab" / "demo.json"
NY = ZoneInfo("America/New_York")
LOOP_CHECKS = ("volmanaged", "tsmom", "industry_lead")


def earnings_events() -> list:
    out = []
    for s in ("NVDA", "COST", "V"):
        p = ROOT / "state" / "reality" / f"earnings_{s}.json"
        if not p.exists():
            continue
        for r in json.loads(p.read_text())["releases"]:
            t = datetime.strptime(r["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(NY)
            hm = t.strftime("%H:%M")
            timing = "amc" if hm >= "16:00" else ("bmo" if hm < "09:30" else "during")
            out.append({"id": f"{s}-{t.date()}", "symbol": s, "date": t.date().isoformat(), "timing": timing,
                        "group": s, "accepted_ny": t.strftime("%Y-%m-%d %H:%M")})
    return out


def earnings_study() -> dict:
    if not PRICES.exists():
        return {"available": False, "why": "data/eventlab/prices.csv missing: run Actions -> Event lab data"}
    bars = load_ohlcv(PRICES)
    px = {s: {d: b["close"] for d, b in ser.items()} for s, ser in bars.items()}
    ev = earnings_events()
    res = study.run(ev, px, market="SPY", estimation=(-250, -11), window=(-5, 10), cars=[(0, 0), (0, 1), (2, 10), (-5, -1)],
                    model="market", min_estimation=120)
    out = study.public(res)
    out["by_symbol"] = {g: {"tests": v["tests"]} for g, v in study.by_group(res).items()}
    out["abs_car_0_1"] = sum(abs(e["car"]["0,1"]) for e in res["events"] if e["car"]["0,1"] is not None) / max(1, len(res["events"]))
    out["timing_counts"] = {k: sum(1 for e in ev if e["timing"] == k) for k in ("bmo", "during", "amc")}
    out["available"] = True
    return out


def loop_checks() -> dict:
    out = {}
    for sid in LOOP_CHECKS:
        try:
            out[sid] = adapter.compare(sid)
        except Exception as e:  # noqa: BLE001
            out[sid] = {"error": f"{type(e).__name__}: {e}"}
    return out


def main() -> dict:
    res = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "earnings": earnings_study(), "loop_execution": loop_checks()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    return res
