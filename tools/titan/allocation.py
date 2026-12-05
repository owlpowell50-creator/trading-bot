"""
allocation.py - Financial Brain 53.0: the capital allocation analyst.

Built on Financial Brain 42.0 (tools/risk42, claude-3): its rebalance.evaluate() already compares the current portfolio with
a lower-concentration, a defensive (minimum-variance), a risk-balanced (equal risk contributions) and a growth-with-limits
portfolio: volatility, concentration, risk contributions, stress and historical scenarios, history, turnover, costs and a
bootstrap verdict. This module adds what allocation needs beyond that, without a second risk engine:

  LOWER-RISK          the current portfolio with half of every risky holding moved to the T-bill fund (same mix, less risk)
  FACTOR-AWARE        equal risk from five sleeves (equities, duration, inflation assets, real estate, cash), equal weight inside each
  EXPECTED RETURNS    never forecast: three written assumption sets (history over the model window; equity premium 3 pp lower;
                      stagflation) applied to every candidate, plus the break-even assumption against cash
  OPPORTUNITY COST    the cash hurdle is the T-bill fund's trailing yield; for each candidate: the return per unit of risk above it
                      under each assumption, the cost of trading to it, and the cost of NOT changing (the current portfolio's tail
                      loss against the best candidate's)
  NEW POSITION        "what competes for this capital?": FB42 check_trade (correlation with holdings, volatility before / after)
  RISK REVIEW         every implied order goes through the FB46 CRO gate as a dry run (no log, no order); under the owner's cash
                      policy the gate rejects new entries, and the allocation analyst reports that rather than working round it

Nothing here changes a holding or sends an order; proposals are research for the CIO and the owner.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone

from .common import ROOT, now, r

SLEEVES = {"equities": ["SPY", "EFA"], "duration": ["IEF", "TLT"], "inflation": ["DBC", "GLD"], "real estate": ["VNQ"], "cash": ["BIL"]}
ASSUMPTIONS = {
    "history": "each asset's average annual return over the model window (the past, not a forecast)",
    "lower equity premium": "history with 3 pp a year less for equities and real estate",
    "stagflation": "equities -5%, real estate -5%, Treasuries -2%, commodities and gold +5%, cash at its trailing yield",
}


def model():
    import numpy as np  # noqa: F401  (risk42 needs numpy/pandas)
    from tools.risk42 import data as RD, rebalance as RB
    port = RD.from_alpaca_snapshot()
    mm = RB.menu_model(port)
    return port, mm


def _cls(t):
    from tools.risk42 import data as RD
    base = RD.resolve(t)[0] if t != RD.CASH else "BIL"
    for s, members in SLEEVES.items():
        if base in members:
            return s
    return "equities"


def extra_candidates(mm):
    import numpy as np
    from tools.risk42 import data as RD, rebalance as RB
    names = mm.names
    w0 = mm.wvec.copy()
    risky = np.array([mm.vol[t] >= 0.02 for t in names])
    out = {}
    w = w0.copy()
    moved = (w[risky] * 0.5).sum()
    w[risky] *= 0.5
    cash_i = [i for i, t in enumerate(names) if RD.resolve(t)[0] == "BIL" or t == RD.CASH]
    if cash_i:
        w[cash_i[0]] += moved
        out["F. Lower risk (half of each risky holding to T-bills)"] = w
    sleeves = {}
    for i, t in enumerate(names):
        sleeves.setdefault(_cls(t), []).append(i)
    keys = [k for k in sleeves if k != "cash" or len(sleeves) == 1]
    S = mm.cov_shrunk.values
    B = np.zeros((len(names), len(keys)))
    for j, k in enumerate(keys):
        for i in sleeves[k]:
            B[i, j] = 1.0 / len(sleeves[k])
    Ss = B.T @ S @ B
    risky_keys = [j for j, k in enumerate(keys) if k != "cash"]
    sw = np.zeros(len(keys))
    if risky_keys:
        sub = Ss[np.ix_(risky_keys, risky_keys)]
        sw[risky_keys] = RB.erc(sub)
    w = B @ sw
    w = w / w.sum()
    out["G. Factor-aware (equal risk from equity, duration, inflation, real-estate sleeves)"] = w
    return out


def evaluate(value=None):
    import numpy as np
    from tools.risk42 import data as RD, rebalance as RB, scenarios as SC
    port, mm = model()
    value = value or port.total_value
    rows = RB.evaluate(mm, value)
    w0 = mm.wvec.copy()
    sample = mm.cov_sample.values
    hist_years = len(mm.Rfull) / 252
    for name, w in extra_candidates(mm).items():
        w = np.where(np.abs(w) < 1e-6, 0, w)
        w = w / w.sum()
        sc = {s["name"]: s for s in SC.scenario_set(mm, w, value)}
        pick = lambda pre: next((s["loss"] for k, s in sc.items() if k.startswith(pre)), None)  # noqa: E731
        rp = mm.Rfull.values @ w
        lv = np.cumprod(1 + rp)
        from tools.risk42.engine import drawdown
        import pandas as pd
        dd = drawdown(pd.Series(lv, mm.Rfull.index))
        vol = math.sqrt(w @ sample @ w)
        rcs = w * (sample @ w) / vol if vol > 0 else w * 0
        turnover = 0.5 * np.abs(w - w0).sum()
        row = {"name": name, "weights": {t: float(x) for t, x in zip(mm.names, w) if x > 1e-6}, "hhi": float((w ** 2).sum()),
               "effective_n": float(1 / (w ** 2).sum()), "largest": float(w.max()), "vol": vol, "beta": float(mm.beta.values @ w),
               "stress_loss_A": RB.stress_loss(mm, w), "risk_share_max": float((rcs / vol).max()) if vol > 0 else 0.0,
               "scenarios": {"A (stress)": pick("A. S&P 500 falls 20% (stress"), "D1 rates 2022": pick("D1."), "2008": pick("History: Oct 2007"),
                             "2020": pick("History: Feb 2020"), "2022": pick("History: Jan 2022")},
               "hist_cagr": float(lv[-1] ** (1 / hist_years) - 1), "hist_max_drawdown": dd["max_drawdown"], "hist_from": mm.full_history["from"],
               "turnover": float(turnover), "trade_cost_$": float(2 * turnover * value * RB.COST_BPS / 1e4) if value else None,
               "robustness": RB.bootstrap(mm, w0, w)}
        row["verdict"] = RB._verdict(name, row, rows[0])
        rows.append(row)
    # expected-return assumptions (annual), per holding
    ann = {t: float((1 + mm.Rfull[t]).prod() ** (1 / hist_years) - 1) for t in mm.names}
    cash_y = cash_yield()
    assum = {"history": ann}
    lower = {}
    stag = {}
    for t in mm.names:
        k = _cls(t)
        lower[t] = ann[t] - (0.03 if k in ("equities", "real estate") else 0.0)
        stag[t] = {"equities": -0.05, "real estate": -0.05, "duration": -0.02, "inflation": 0.05, "cash": cash_y}[k]
    assum["lower equity premium"], assum["stagflation"] = lower, stag
    for row in rows:
        w = row["weights"]
        exp = {a: sum(w.get(t, 0) * v.get(t, 0) for t in mm.names) for a, v in assum.items()}
        row["expected_return_under_assumptions"] = {a: r(x) for a, x in exp.items()}
        row["excess_over_cash_per_vol"] = {a: r((x - cash_y) / row["vol"], 3) if row["vol"] > 1e-9 else None for a, x in exp.items()}
        row["failure_reasons"] = failure_reasons(row)
    best_tail = max(rows, key=lambda x: x.get("stress_loss_A") or -1)
    cur = rows[0]
    no_change = {"current_stress_loss": cur.get("stress_loss_A"), "best_stress_loss": best_tail.get("stress_loss_A"), "best": best_tail["name"],
                 "extra_loss_in_stress_by_not_changing_$": r(((best_tail.get("stress_loss_A") or 0) - (cur.get("stress_loss_A") or 0)) * value, 0) if value else None,
                 "note": "the cost of making no change, measured as the additional loss in the FB42 stress scenario A; not a forecast"}
    return {"generated": now(), "portfolio": {"name": port.name, "value": value, "as_of": port.as_of, "weights": port.weights, "source": port.source},
            "cash_hurdle": r(cash_y), "assumptions": ASSUMPTIONS, "assumption_values": {a: {t: r(v) for t, v in d.items()} for a, d in assum.items()},
            "candidates": rows, "cost_of_no_change": no_change, "model": {"from": mm.full_history["from"], "lookback_years": 10},
            "limits": ["expected returns are written assumptions, not forecasts", "covariances from 10 years of daily data (FB42 shrinkage)",
                       "fund distributions repaired where the adjusted price missed one (FB46)", "no tax, no market impact beyond FB42's spread model"]}


def cash_yield():
    try:
        from tools.risk42 import data as RD
        return float(RD.trailing_dividend_yield("SGOV"))
    except Exception:  # noqa: BLE001
        return 0.04


def failure_reasons(row):
    f = []
    risky = {t: w for t, w in row.get("weights", {}).items() if _cls(t) != "cash" and t != "CASH"}
    if risky and max(risky.values()) > 0.4:
        t, w = max(risky.items(), key=lambda x: x[1])
        f.append(f"concentration: {t} is {w:.0%} (cash-like holdings are not counted)")
    if (row.get("scenarios", {}).get("D1 rates 2022") or 0) < -0.08:
        f.append(f"a 2022-style rate shock costs {row['scenarios']['D1 rates 2022']:.1%}")
    if (row.get("stress_loss_A") or 0) < -0.12:
        f.append(f"stress loss {row['stress_loss_A']:.1%} when equities fall 20% with crisis correlations")
    rb = row.get("robustness") or {}
    if rb and rb.get("share_both", 1) < 0.6:
        f.append("its risk reduction does not survive resampling")
    if (row.get("expected_return_under_assumptions", {}).get("stagflation") or 0) < 0:
        f.append("loses money under the stagflation assumption")
    return f or ["no listed failure mode triggered; the history may not repeat"]


def risk_review(res, bot="long-term"):
    """Dry-run each candidate's implied orders through the FB46 CRO gate (no log path: nothing is recorded or sent)."""
    from tools.fb46 import cro
    out = []
    cur = res["candidates"][0]["weights"]
    eq = res["portfolio"]["value"] or 100000.0
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for c in res["candidates"][1:]:
        orders = []
        for t in sorted(set(cur) | set(c["weights"])):
            dw = c["weights"].get(t, 0) - cur.get(t, 0)
            if abs(dw) < 0.01 or t == "CASH":
                continue
            o = {"bot": bot, "symbol": t, "side": "buy" if dw > 0 else "sell", "notional": round(abs(dw) * eq, 2), "equity": eq, "mode": "paper",
                 "weight_after": c["weights"].get(t, 0), "time": ts, "data_as_of": ts, "strategy": None, "held_qty": 1 if t in cur else 0}
            g = cro.gate(o)["payload"]
            orders.append({"symbol": t, "side": o["side"], "notional": o["notional"], "decision": g.get("decision"), "failed": g.get("failed", [])})
        rej = [o for o in orders if o["decision"] != "APPROVE"]
        out.append({"candidate": c["name"], "orders": orders, "approved_by_cro": not rej,
                    "summary": "all implied orders would pass the gate" if not rej else
                               f"{len(rej)} of {len(orders)} implied orders rejected: " + "; ".join(sorted({f for o in rej for f in o['failed']}))[:200]})
    return out


def new_position(symbol, notional=10000.0):
    """Opportunity cost of one candidate investment for the long-term paper account (FB42 check_trade)."""
    from tools.risk42 import data as RD
    from tools.risk42.__main__ import check_trade
    from tools.risk42.engine import MissingData
    from .network import SECTOR_FUND
    import json
    port = RD.from_alpaca_snapshot()
    proxy = None
    try:
        t = check_trade(symbol, notional, port)
    except MissingData:
        mem = {m["symbol"]: m for m in json.loads((ROOT / "state" / "opportunity" / "universes" / "sp500.json").read_text())["members"]}
        m = mem.get(symbol.upper(), {})
        proxy = SECTOR_FUND.get(m.get("sub_industry")) or SECTOR_FUND.get(m.get("sector"))
        if not proxy:
            return {"symbol": symbol, "status": "INSUFFICIENT DATA", "detail": "no price history in the repo and no sector proxy"}
        t = check_trade(proxy, notional, port)
    hurdle = cash_yield()
    return {"symbol": symbol, "measured_with": proxy and f"{proxy} (sector fund proxy: the repo has no {symbol} prices; a single stock is riskier than its sector)",
            "notional": notional, "vol_before": r(t["vol_before"]), "vol_after": r(t["vol_after"]), "corr_with_holdings": {k: r(v, 3) for k, v in t["corr_with_holdings"].items()},
            "warnings": t["warnings"], "cash_hurdle": r(hurdle),
            "questions": {"competing uses of the capital": "the T-bill fund at the hurdle above, and the allocation candidates of evaluate()",
                          "adds correlated exposure": any(abs(v) > 0.6 for v in t["corr_with_holdings"].values()),
                          "improves the portfolio after costs": "only if its expected return under the written assumptions beats the hurdle by more than "
                                                                 "the 20 bp round trip per unit of added volatility; no validated forecast exists for it",
                          "cash preferable": "yes under the owner's current cash policy unless a validated strategy proposes it"}}
