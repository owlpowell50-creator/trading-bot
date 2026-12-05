"""
quant.py - Financial Brain 63.0 quantitative validation, on data BEFORE the decision date only. Runs in GitHub Actions
with the FB40 caches (tools/factor_data.py: SEC first-filed annual values for every filer, Alpaca monthly bars for active
and delisted stocks). Saves derived statistics only, never prices.

The question (pre-registered): does the CIO's own two-line rule have historical support? Each month from Dec 2016 to
Aug 2025, in the FB40 universe (the 1,000 most traded US stocks, delisted ones included), hold equal weights in every
stock whose
  fundamental stance = SUPPORTIVE  (tools/fb46/cio.py fundamental_view on first-filed annual values, filed before the
                                    month's last day minus one), and
  trend stance       = SUPPORTIVE  (monthly version of tools/fb46/cio.py technical_view: close above its 10-month
                                    average, 3-month average above the 10-month, 12-1 month momentum > 0),
rebalanced monthly with 20 bp per unit of turnover, and compare it with the equal-weight universe. The last return month
is September 2025, which ended at the decision date's close.

PASS (pre-registered): mean monthly excess over the equal-weight universe > 0 with t >= 2.0 over the whole window AND
a positive mean excess in both halves (2017-2020 and 2021-2025). Anything else: no validated edge.
"""
from __future__ import annotations

import gzip
import json
import math
import sys
from datetime import date, timedelta

from .common import ROOT, now

FIRST_FORMATION, LAST_FORMATION = "2016-12", "2025-08"
HALVES = (("2017-01", "2020-12"), ("2021-01", "2025-09"))
T_BAR = 2.0


def load():
    import numpy as np
    sys.path.insert(0, str(ROOT))
    from tools import factor_data as FD
    P = np.load(FD.PRICES, allow_pickle=False)
    with gzip.open(FD.SEC_FILE, "rt") as fh:
        sec = json.load(fh)
    syms, M = [str(s) for s in P["symbols"]], [str(m) for m in P["months"]]
    meta = json.loads(str(P["meta"]))
    raw, spl, tot, vol = (np.array(P[k], np.float64, copy=True) for k in ("raw", "split", "all", "vol"))
    facts = sec["facts"]
    sec.pop("names", None)
    cik_of = {j: meta[s]["cik"] for j, s in enumerate(syms) if s in meta}
    inactive = {j for j, s in enumerate(syms) if s in meta and meta[s]["status"] != "active"}
    for j in inactive:                    # same masking as tools/factor_data.build: a reused ticker's other company
        fl = [r[2] for k, v in (facts.get(str(cik_of[j])) or facts.get(cik_of[j]) or {}).items() for r in v]
        if not fl:
            continue
        lo = (date.fromisoformat(min(fl)[:7] + "-01") - timedelta(days=730)).isoformat()[:7]
        hi = (date.fromisoformat(max(fl)[:7] + "-01") + timedelta(days=456)).isoformat()[:7]
        out_ = np.array([not (lo <= m <= hi) for m in M])
        for a_ in (raw, spl, tot, vol):
            a_[j, out_] = np.nan
    return {"syms": syms, "M": M, "meta": meta, "raw": raw, "tot": tot, "vol": vol, "facts": facts, "cik_of": cik_of,
            "inactive": inactive, "sec_generated": sec.get("generated"), "tickers": sec.get("tickers")}


def universe_at(L, t):
    """tools/factor_data.build's universe for formation month index t: one symbol per filer, price >= $5,
    3 months of dollar volume, the 1,000 most traded."""
    import numpy as np
    from tools import factor_data as FD
    raw, tot, vol = L["raw"], L["tot"], L["vol"]
    dv = raw * vol
    cand = {}
    for j, c in L["cik_of"].items():
        if t < 2 or not np.isfinite(raw[j, t]) or raw[j, t] < FD.MIN_PRICE:
            continue
        d3 = dv[j, t - 2:t + 1]
        if not np.isfinite(d3).all() or not np.isfinite(tot[j, t]):
            continue
        a = float(d3.mean())
        if c not in cand or a > cand[c][1]:
            cand[c] = (j, a)
    return sorted(cand.values(), key=lambda x: -x[1])[:FD.UNIVERSE_N]


def fd_from_facts(f: dict, cutoff_exclusive: str) -> dict:
    """The same table tools/fb46/cio.fundamentals builds, from already-extracted first-filed facts."""
    pit = {k: [v for v in vals if v[2] < cutoff_exclusive] for k, vals in f.items()}
    years = sorted({v[0] for v in pit.get("revenue", [])})[-5:]
    row = lambda k, end: next((v for v in pit.get(k, []) if v[0] == end), None)  # noqa: E731
    table = []
    for end in years:
        r, ni, ocf, gp, cx = (row(k, end) for k in ("revenue", "net_income", "ocf", "gross_profit", "capex"))
        table.append({"fiscal_year_end": end, "filed": r[2] if r else None, "revenue": r[1] if r else None,
                      "net_income": ni[1] if ni else None, "ocf": ocf[1] if ocf else None, "gross_profit": gp[1] if gp else None,
                      "capex": cx[1] if cx else None})
    return {"available": bool(table), "as_of": cutoff_exclusive, "years": table}


def trend_monthly(c) -> str:
    """Monthly version of tools/fb46/cio.py technical_view; c = the last 13 month-end total-return closes."""
    import numpy as np
    if len(c) < 13 or not np.isfinite(c).all():
        return "INSUFFICIENT"
    sma10, sma3 = float(np.mean(c[-10:])), float(np.mean(c[-3:]))
    mom = c[-2] / c[-13] - 1
    up = c[-1] > sma10 and sma3 > sma10
    down = c[-1] < sma10 and sma3 < sma10
    return "SUPPORTIVE" if up and mom > 0 else "NEGATIVE" if down and mom < 0 else "NEUTRAL"


def stats(x):
    n = len(x)
    if n < 3:
        return {"months": n}
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return {"months": n, "mean_monthly": m, "annualised": m * 12, "sd_monthly": sd, "t": m / (sd / math.sqrt(n)) if sd > 0 else None}


def run(L=None):
    import numpy as np
    sys.path.insert(0, str(ROOT))
    from tools.fb46.cio import fundamental_view
    from tools import factor_data as FD
    L = L or load()
    M, tot = L["M"], L["tot"]
    ret = np.full(tot.shape, np.nan)
    with np.errstate(all="ignore"):
        ret[:, 1:] = tot[:, 1:] / tot[:, :-1] - 1
    spy = L["syms"].index("SPY")
    t0, t1 = M.index(FIRST_FORMATION), M.index(LAST_FORMATION)
    tracks = {"rule": {}, "ew": {}, "spy": {}, "fund_only": {}, "trend_only": {}}
    prev = {k: {} for k in tracks}
    counts = []
    for t in range(t0, t1 + 1):
        me = FD.month_end(M[t])
        cutoff = (me - timedelta(days=1)).isoformat()
        U = [j for j, _ in universe_at(L, t)]
        sel = {"rule": [], "fund_only": [], "trend_only": []}
        for j in U:
            f = L["facts"].get(str(L["cik_of"][j])) or {}
            fv = fundamental_view(fd_from_facts(f, cutoff))["stance"] if f else "INSUFFICIENT"
            tv = trend_monthly(tot[j, t - 12:t + 1])
            if fv == "SUPPORTIVE" and tv == "SUPPORTIVE":
                sel["rule"].append(j)
            if fv == "SUPPORTIVE":
                sel["fund_only"].append(j)
            if tv == "SUPPORTIVE":
                sel["trend_only"].append(j)
        sel["ew"] = U
        counts.append({"month": M[t], "universe": len(U), "rule_holdings": len(sel["rule"]),
                       "fundamental_supportive": len(sel["fund_only"]), "trend_supportive": len(sel["trend_only"])})
        nxt = M[t + 1]
        for k in ("rule", "ew", "fund_only", "trend_only"):
            w = {j: 1.0 / len(sel[k]) for j in sel[k]} if sel[k] else {}
            pw = prev[k]
            turn = sum(abs(w.get(j, 0.0) - pw.get(j, 0.0)) for j in set(w) | set(pw))
            r = {j: (float(ret[j, t + 1]) if np.isfinite(ret[j, t + 1]) else 0.0) for j in w}
            tracks[k][nxt] = (sum(w[j] * r[j] for j in w) - FD.COST * turn) if w else 0.0
            g = {j: w[j] * (1 + r[j]) for j in w}
            s = sum(g.values())
            prev[k] = {j: v / s for j, v in g.items()} if s > 0 else {}
        tracks["spy"][nxt] = float(ret[spy, t + 1])
    months = sorted(tracks["rule"])
    ex = [tracks["rule"][m] - tracks["ew"][m] for m in months]
    full = stats(ex)
    halves = {f"{a}..{b}": stats([tracks["rule"][m] - tracks["ew"][m] for m in months if a <= m <= b]) for a, b in HALVES}
    passed = bool(full.get("t") is not None and full["mean_monthly"] > 0 and full["t"] >= T_BAR
                  and all(h.get("mean_monthly", -1) > 0 for h in halves.values()))
    grow = lambda k: float(np.prod([1 + tracks[k][m] for m in months]) ** (12 / len(months)) - 1)  # noqa: E731
    return {"case": "FB63-CASE-1", "made": now(), "rule": __doc__.strip().split("\n\n")[1], "pass_rule": __doc__.strip().split("\n\n")[2],
            "first_return_month": months[0], "last_return_month": months[-1], "months": len(months),
            "excess_vs_equal_weight_universe": {"full": full, "halves": halves},
            "excess_vs_spy": stats([tracks["rule"][m] - tracks["spy"][m] for m in months]),
            "growth_per_year": {k: grow(k) for k in tracks},
            "diagnostics_not_used_for_the_decision": {
                "fundamental_only_excess_vs_ew": stats([tracks["fund_only"][m] - tracks["ew"][m] for m in months]),
                "trend_only_excess_vs_ew": stats([tracks["trend_only"][m] - tracks["ew"][m] for m in months])},
            "holdings": {"min": min(c["rule_holdings"] for c in counts), "median": sorted(c["rule_holdings"] for c in counts)[len(counts) // 2],
                         "max": max(c["rule_holdings"] for c in counts), "last": counts[-1]},
            "validated_edge": passed,
            "verdict": "PASS: validated edge" if passed else "NO VALIDATED EDGE under the pre-registered bar",
            "limitations": ["monthly trend proxy, not FB45's daily/weekly analysis (no daily bars for 1,000 stocks in the cache)",
                            "news is not part of the tested rule (no historical news classification exists)",
                            "the universe uses today's Alpaca symbol mapping; delisted stocks with no bar in a month earn 0",
                            "one rule, one test: no search over variants, so no multiple-testing haircut is needed beyond the t >= 2 bar"],
            "sources": {"sec_extract_generated": L["sec_generated"], "cache": "tools/factor_data.py (FB40-PROTOCOL-A1)"},
            "monthly_returns": {m: {"rule": round(tracks["rule"][m], 6), "ew": round(tracks["ew"][m], 6), "spy": round(tracks["spy"][m], 6)}
                                for m in months}}
