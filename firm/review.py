"""Post-trade review: every paper fill scored against the playbook; breaks and losses become mistake records.

Inputs (read only): state/broker_fills.json (long-term account fills), state/equity.csv, state/strategy_config.json,
data/history.csv (prices of each instrument's index proxy: VOO->SPY, IEFA->EFA, GLDM->GLD, PDBC->DBC, SGOV->BIL).
Output: state/firm/mistakes.jsonl, append-only, one line per (fill, rule) break, never rewritten.

A loss with no rule broken is recorded as "rules followed": the cost of doing business, not a mistake. A rule
broken is a mistake whether the trade won or lost (a winning mistake is still a mistake).
"""
from __future__ import annotations

import csv
import json
import math
from datetime import datetime
from typing import Dict, List, Optional

from . import playbook
from .paths import FIRM_STATE, STATE

try:
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")
except Exception:  # noqa: BLE001
    NY = None

PROXY = {"US": "SPY", "INTL": "EFA", "BONDS": "IEF", "LONGBONDS": "TLT", "REIT": "VNQ", "GOLD": "GLD",
         "COMMOD": "DBC", "CASH": "BIL"}
MISTAKES = FIRM_STATE / "mistakes.jsonl"


def load_equity(path=STATE / "equity.csv") -> List[tuple]:
    if not path.exists():
        return []
    with open(path) as f:
        return [(r["date"], float(r["equity"])) for r in csv.DictReader(f)]


def _series(hist, sym):
    h = hist.get(sym, {})
    days = sorted(h)
    return days, [h[d][2] for d in days]


def _ctx_price(hist, sym, date):
    days, px = _series(hist, sym)
    idx = [i for i, d in enumerate(days) if d < date]
    if not idx:
        return None, None
    i = idx[-1]
    sma = sum(px[i - 199:i + 1]) / 200 if i >= 199 else None
    atr = sum(abs(px[j] - px[j - 1]) for j in range(i - 19, i + 1)) / 20 if i >= 20 else None
    return sma, (atr / px[i] if atr else None)   # ATR as a fraction of price (proxy and instrument differ in level)


def _open(at: Optional[str]) -> Optional[bool]:
    if not at or NY is None:
        return None
    t = datetime.fromisoformat(at).astimezone(NY)
    if t.weekday() >= 5:
        return False
    m = t.hour * 60 + t.minute
    return 570 <= m < 960


def _ny_minutes(at):
    if not at:
        return None
    try:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        d = datetime.fromisoformat(str(at).replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York"))
        return d.hour * 60 + d.minute
    except Exception:  # noqa: BLE001
        return None


def _days_since_prev(fills, day):
    from datetime import date as _d
    prev = sorted({f["date"] for f in fills if f.get("status") == "filled" and f["date"] < day})
    return None if not prev else (_d.fromisoformat(day) - _d.fromisoformat(prev[-1])).days


def review(hist=None, fills=None, equity=None, cfg=None) -> dict:
    if hist is None:
        from bot import data
        hist = data.load_history()
    fills = fills if fills is not None else json.loads((STATE / "broker_fills.json").read_text())
    equity = equity if equity is not None else load_equity()
    cfg = cfg if cfg is not None else json.loads((STATE / "strategy_config.json").read_text())
    lt = cfg.get("bots", {}).get("long-term", {})
    policy_since = (lt.get("since") or "9999")[:10]
    universe = tuple(PROXY)

    start = equity[0][1] if equity else 100000.0
    cash, held = start, {}          # held[asset] = [units, cost]
    peak, rows = 0.0, []
    eq_by = dict(equity)
    kill_days: List[str] = []
    prev_eq = None
    for d, e in equity:
        if prev_eq and (e / prev_eq - 1) <= -0.02:
            kill_days.append(d)
        prev_eq = e
    for f in sorted(fills, key=lambda x: (x["date"], 0 if x["side"] == "SELL" else 1)):
        if f.get("status") != "filled":
            continue
        a, side, units, px, val = f["asset"], f["side"].upper(), float(f["units"]), float(f["price"]), float(f["value"])
        prior = [(d, e) for d, e in equity if d < f["date"]]
        eq_b = prior[-1][1] if prior else start
        peak = max([start] + [e for _, e in prior])
        day_before = prior[-2][1] if len(prior) > 1 else start
        sma, atr_frac = _ctx_price(hist, PROXY.get(a, a), f["date"])
        u0, c0 = held.get(a, [0.0, 0.0])
        t = {"asset": a, "side": side, "units": units, "price": px, "value": val, "equity": eq_b,
             "cash_before": cash, "position_value_before": u0 * px,
             "position_unrealized_pl": (u0 * px - c0) if u0 else 0.0,
             "atr": (atr_frac * px) if atr_frac else None, "exit_rule": "monthly rebalance with trend and volatility caps",
             "drawdown": eq_b / peak - 1 if peak else None, "daily_pnl": eq_b / day_before - 1 if day_before else None,
             "market_open": _open(f.get("at")), "universe": universe, "date": f["date"],
             "symbol": PROXY.get(a, a), "ny_minutes": _ny_minutes(f.get("at")),
             "days_since_prev_rebalance": _days_since_prev(fills, f["date"]),
             "strategy_status": "owner-approved-trial" if f["date"] < policy_since else (
                 "owner-approved-trial" if lt.get("active") else "none")}
        if sma is not None:
            sp = hist[PROXY.get(a, a)]
            last = max(d for d in sp if d < f["date"])
            t["sma200"], t["price"] = sma, sp[last][2]     # trend test on the proxy's own prices
        ks = [d for d in kill_days if d < f["date"]]
        if ks:
            t["days_since_kill_event"] = sum(1 for d, _ in equity if ks[-1] < d < f["date"])
        if side == "BUY":
            cash -= val
            held[a] = [u0 + units, c0 + val]
        else:
            cash += val
            if u0 > 0:
                frac = min(1.0, units / u0)
                pnl = val - c0 * frac
                t["realized_pnl"] = pnl
                held[a] = [max(0.0, u0 - units), c0 * (1 - frac)]
                if held[a][0] <= 1e-6:
                    held.pop(a)
        pos_after = held.get(a, [0, 0])[0] * px
        t["position_value_after"] = pos_after
        heat = 0.0
        for asset, (hu, hc) in held.items():
            if asset in playbook.RISK_REDUCING or PROXY.get(asset) in playbook.RISK_REDUCING:
                continue
            fr = _ctx_price(hist, PROXY.get(asset, asset), f["date"])[1]
            heat = None if (fr is None or heat is None) else heat + hc * playbook.STOP_ATR * fr
        t["portfolio_heat_after"] = heat
        risks = {}
        for asset, (hu, hc) in held.items():
            if asset in playbook.RISK_REDUCING or PROXY.get(asset) in playbook.RISK_REDUCING:
                continue
            fr = _ctx_price(hist, PROXY.get(asset, asset), f["date"])[1]
            risks[asset] = None if fr is None else hc * fr
        if a in risks and risks[a] is not None and None not in risks.values() and len(risks) > 1:
            avg = sum(risks.values()) / len(risks)
            t["risk_share_ratio"] = risks[a] / avg if avg else None
        sc = playbook.score(t)
        rows.append({"date": f["date"], "asset": a, "side": side, "value": round(val, 2), "order_id": f.get("order_id"),
                     "score": sc, "breaks": [k for k, v in sc.items() if v == "BREAK"],
                     "unknown": [k for k, v in sc.items() if v == "UNKNOWN"],
                     "realized_pnl": round(t["realized_pnl"], 2) if "realized_pnl" in t else None})
    return {"fills": rows, "start_equity": start,
            "breaks": sum(len(r["breaks"]) for r in rows), "unknown": sum(len(r["unknown"]) for r in rows)}


def log_mistakes(rep: dict, path=MISTAKES) -> List[dict]:
    seen = set()
    if path.exists():
        for x in path.read_text().splitlines():
            r = json.loads(x)
            seen.add((r["order_id"], r["rule"]))
    new = []
    for r in rep["fills"]:
        loss = r["realized_pnl"] is not None and r["realized_pnl"] < 0
        for rule in r["breaks"]:
            key = (r["order_id"], rule)
            if key in seen:
                continue
            new.append({"date": r["date"], "order_id": r["order_id"], "asset": r["asset"], "side": r["side"],
                        "rule": rule, "rule_name": playbook.BY_ID[rule].name, "kind": "MISTAKE",
                        "outcome": "loss" if loss else ("win" if r["realized_pnl"] else "open"),
                        "lesson": f"{playbook.BY_ID[rule].name}: broken on {r['date']} ({r['asset']} {r['side']})."})
        if loss and not r["breaks"] and (r["order_id"], "-") not in seen:
            new.append({"date": r["date"], "order_id": r["order_id"], "asset": r["asset"], "side": r["side"],
                        "rule": "-", "rule_name": "", "kind": "RULES-FOLLOWED LOSS", "outcome": "loss",
                        "lesson": f"Loss of ${-r['realized_pnl']:,.0f} with every checkable rule followed: cost of business, not a mistake."})
    if new:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            for n in new:
                f.write(json.dumps(n, sort_keys=True) + "\n")
    return new


def account_stats(equity: List[tuple]) -> dict:
    if len(equity) < 2:
        return {}
    eqs = [e for _, e in equity]
    rets = [b / a - 1 for a, b in zip(eqs, eqs[1:])]
    peak, dd, worst = eqs[0], 0.0, min(rets)
    for e in eqs:
        peak = max(peak, e)
        dd = min(dd, e / peak - 1)
    m = sum(rets) / len(rets)
    sd = math.sqrt(sum((r - m) ** 2 for r in rets) / max(1, len(rets) - 1))
    return {"from": equity[0][0], "to": equity[-1][0], "start": eqs[0], "end": eqs[-1], "return": eqs[-1] / eqs[0] - 1,
            "max_drawdown": dd, "current_drawdown": eqs[-1] / max(eqs) - 1, "worst_day": worst,
            "vol_ann": sd * math.sqrt(252), "sharpe_ann": (m / sd * math.sqrt(252)) if sd else 0.0}
