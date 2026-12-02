"""
costs.py - what trading really costs, measured from the day trader's own fills.

Every day trade stores its planned risk, quantity and stop, so the price the rule planned to trade at is known:
planned entry = stop - risk/qty for a long, stop + risk/qty for a short. Slippage is how much worse the fill was:
  entry slippage   fill vs planned entry
  stop slippage    exit vs the stop price, for trades that were stopped out
Reported in basis points of price and in R (fractions of the trade's planned risk), and compared with what the
research assumed: 2 bp per round trip (17 - Day Trader Research). The breaker tests showed the live rule still
earns at double costs (4 bp); above that the edge is at risk.

Writes state/costs.json. Run: python tools/costs.py
"""
from __future__ import annotations

import json
import statistics as stt
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DT = ROOT / "state" / "daytrade_live.json"
OUT = ROOT / "state" / "costs.json"
ASSUMED_BP = 2.0          # round trip, research assumption
RULES_SINCE = "2026-11-30"


def trade_costs(t: dict):
    """(entry_bp, exit_bp, cost_r) for one trade, positive = cost; None if the trade lacks the fields."""
    try:
        q, risk, stop, fill = float(t["qty"]), float(t["risk"]), float(t["stop"]), float(t["entry"])
    except (KeyError, TypeError, ValueError):
        return None
    if q <= 0 or risk <= 0:
        return None
    side = 1 if t.get("side") == "LONG" else -1
    planned = stop + side * risk / q                       # long: stop below; short: stop above
    entry_cost = (fill - planned) * side                   # paid more on a long / sold lower on a short
    exit_cost = 0.0
    if t.get("how") == "stopped out" and t.get("exit") is not None:
        exit_cost = (stop - float(t["exit"])) * side       # filled beyond the stop
    return entry_cost / planned * 1e4, exit_cost / planned * 1e4, (entry_cost + exit_cost) * q / risk


def measure(trades: list) -> dict:
    rows = []
    for t in trades:
        c = trade_costs(t)
        if c:
            rows.append(dict(date=t["date"], symbol=t["symbol"], side=t.get("side"), how=t.get("how") or "", entry_bp=round(c[0], 2),
                             exit_bp=round(c[1], 2), cost_r=round(c[2], 3), new_rules=t["date"] >= RULES_SINCE))
    def summ(rs):
        if not rs:
            return {"n": 0}
        rt = [r["entry_bp"] + r["exit_bp"] for r in rs]
        return {"n": len(rs), "avg_entry_bp": round(stt.mean(r["entry_bp"] for r in rs), 2),
                "avg_stop_exit_bp": round(stt.mean([r["exit_bp"] for r in rs if r["how"] == "stopped out"] or [0]), 2),
                "avg_round_trip_bp": round(stt.mean(rt), 2), "avg_cost_r": round(stt.mean(r["cost_r"] for r in rs), 3)}
    all_, new = summ(rows), summ([r for r in rows if r["new_rules"]])
    rt = all_.get("avg_round_trip_bp")
    verdict = ("no trades yet" if not rows else
               f"costs {rt:.2f} bp a round trip, within the research's assumption ({ASSUMED_BP:.0f} bp)" if rt <= ASSUMED_BP else
               f"costs {rt:.2f} bp a round trip: above the {ASSUMED_BP:.0f} bp assumed but within the double-cost test" if rt <= 2 * ASSUMED_BP else
               f"costs {rt:.2f} bp a round trip: above the double-cost test ({2 * ASSUMED_BP:.0f} bp) - the edge is at risk")
    return {"generated": date.today().isoformat(), "assumed_round_trip_bp": ASSUMED_BP, "all": all_, "new_rules": new,
            "verdict": verdict, "trades": rows,
            "note": "Market orders on paper: Alpaca's paper fills are simulated, so real-money slippage is usually worse."}


def main():
    st = json.loads(DT.read_text())
    res = measure(st.get("trades", []))
    OUT.write_text(json.dumps(res, indent=1))
    print(res["verdict"], "|", json.dumps(res["all"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
