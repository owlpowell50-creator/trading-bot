"""Head of Strategy Validation: the twelve-gate registry and an independent historical validation.

The registry links each strategy version to the evidence that already exists (FB40 pre-registered competition,
the hypothesis ledger, the learning journal) and marks gates where the producer judged its own work.
The example validation is registered (hash-chained) BEFORE its results are computed.
"""
from __future__ import annotations

import csv
import json
import math
import random
import statistics as st
from datetime import date
from typing import Dict, List

from .common import OUT, ROOT, STATE, chain_append, chain_read, now

GATES = ["specification", "data quality review", "hypothesis registration", "historical testing", "transaction costs",
         "risk analysis", "out-of-sample test", "walk-forward", "overfitting assessment", "benchmark comparison",
         "independent risk review", "prospective paper evaluation"]
MAP = {"orb-pair@v1": ("state/fb40_daytrade.json", ["B2 live ORB pair rule (exact replay, in-sample)", "ORB_PAIR (walk-forward)"], "H-006"),
       "skill-pack@v1": ("state/fb40_daytrade.json", ["B3 live skill pack core (exact replay)", "SKILL_CORE (walk-forward)"], "H-007"),
       "core@v1": ("state/fb40_longterm.json", ["livecore (family walk-forward)"], "H-0"),
       "orb@v0": ("state/fb40_daytrade.json", ["ORB (walk-forward)"], "H-001")}


def _j(p):
    try:
        return json.loads((ROOT / p).read_text())
    except Exception:  # noqa: BLE001
        return {}


def registry() -> List[dict]:
    cfg = _j("state/strategy_config.json")
    ledger = {e["id"]: e for e in _j("state/hypotheses.json").get("entries", [])}
    roles = {}
    for b, v in cfg.get("bots", {}).items():
        for s in v.get("active", []):
            roles[s] = (b, "CHAMPION (active)")
        for s in v.get("shadow", []):
            roles[s] = (b, "shadow trial (no orders)")
    out = []
    for ver, (f, names, hid) in MAP.items():
        d = _j(f)
        rows = [r for r in d.get("rows", []) if r.get("name") in names]
        led = ledger.get(hid) if hid in ledger else None
        g = {k: ("—", "") for k in GATES}
        g["specification"] = ("PASS", "version registered in state/learn/strategies.jsonl")
        g["data quality review"] = ("PASS", "SIP 5-minute / daily bars; FB46 data-quality report")
        g["hypothesis registration"] = ("PASS" if led else "MISSING", f"{hid}: {led['status']}" if led else "no ledger entry found")
        if rows:
            r = rows[-1]
            g["historical testing"] = ("PASS", f"{r['name']}: Sharpe {r.get('sharpe')}, period {r.get('period') or r.get('months')}")
            g["transaction costs"] = ("PASS" if r.get("sharpe_double_costs", 0) or "E1_out_of_sample" in r else "UNKNOWN",
                                      f"Sharpe at double costs {r.get('sharpe_double_costs', 'n/a')}")
            g["risk analysis"] = ("PASS", f"worst fall {r.get('maxdd')}")
            wf = [x for x in rows if "walk-forward" in x["name"]]
            g["out-of-sample test"] = ("PASS" if wf else "FAIL", "walk-forward track present" if wf else "only an in-sample replay")
            g["walk-forward"] = g["out-of-sample test"]
            ds = r.get("deflated_sharpe")
            g["overfitting assessment"] = ("FAIL" if (ds is not None and ds < 0.95) or (wf and wf[-1].get("sharpe", 0) < 0.5) else "PASS",
                                           f"deflated Sharpe {ds}" if ds is not None else f"walk-forward Sharpe {wf[-1].get('sharpe') if wf else 'n/a'} vs bar 0.95")
            g["benchmark comparison"] = ("PASS", f"benchmark {d.get('benchmark', 'cash / no trade (B0)')}")
        rb = d.get("risk_review_best") or {}
        g["independent risk review"] = ("SELF-CERTIFIED RISK", "FB40 review run by the same chat that built the strategy (claude-1); "
                                        "claude-2 independently re-ran H-039 and the factor verdict, not this version")
        g["prospective paper evaluation"] = ("IN PROGRESS" if ver in roles else "—", "shadow trial journaled each session (T-008)" if ver in roles else "retired")
        passed = sum(1 for v in g.values() if v[0] == "PASS")
        verdict = "NOT VALIDATED: overfitting / out-of-sample gate failed" if g["overfitting assessment"][0] == "FAIL" or g["out-of-sample test"][0] == "FAIL" \
            else "VALIDATION INCOMPLETE"
        out.append({"version": ver, "bot": roles.get(ver, ("?", "retired"))[0], "role": roles.get(ver, ("?", "retired"))[1],
                    "gates": g, "passed": passed, "verdict": verdict, "eligible_fb40": d.get("eligible", [])})
    return out


# ---------------------------------------------------------------- independent historical validation

SPEC = {"id": "LAB-46-001", "name": "S&P 500 with a moving-average trend filter (challenger) vs buy-and-hold (champion)",
        "rule": "each month end: hold SPY if its price is above its N-month average, else T-bills; N chosen each January from "
                "{6, 8, 10, 12} on data before that January only (walk-forward)",
        "data": "data/history.csv SPY adjusted close and ^IRX (Yahoo), 1993-01 to latest month end",
        "costs": "10 bp per switch (02 - Risk Limits cost_bps)", "in_sample": "1994-2009 (parameter range set here)",
        "out_of_sample": "2010 onward, untouched by the parameter range", "trials": 4,
        "promotion_rule": "promote only if out-of-sample Sharpe beats the champion by 0.10 or more AND the 95% bootstrap interval of "
                          "the difference excludes zero AND the deflated Sharpe is at least 0.95",
        "label": "HISTORICAL VALIDATION EXAMPLE (not a live strategy, not a recommendation)"}


def _monthly():
    px, irx = {}, {}
    with (ROOT / "data" / "history.csv").open() as f:
        for r in csv.DictReader(f):
            if r["symbol"] == "SPY":
                px[r["date"]] = float(r["adjclose"])
            elif r["symbol"] == "^IRX":
                irx[r["date"]] = float(r["close"])
    me: Dict[str, tuple] = {}
    for d in sorted(px):
        me[d[:7]] = (d, px[d])
    months = sorted(me)
    last_irx, rf = 4.0, {}
    for d in sorted(set(px) | set(irx)):
        last_irx = irx.get(d, last_irx)
        rf[d[:7]] = last_irx
    return months, me, rf


def _stats(r: List[float], rf: List[float]) -> dict:
    n = len(r)
    ex = [a - b for a, b in zip(r, rf)]
    lv, peak, dd = 1.0, 1.0, 0.0
    for x in r:
        lv *= 1 + x
        peak = max(peak, lv)
        dd = min(dd, lv / peak - 1)
    sd = st.pstdev(ex) or 1e-12
    down = math.sqrt(sum(min(x, 0) ** 2 for x in ex) / n) or 1e-12
    srt = sorted(r)
    k = max(1, int(0.05 * n))
    gains, losses = sum(x for x in r if x > 0), -sum(x for x in r if x < 0)
    m3 = sum((x - st.mean(ex)) ** 3 for x in ex) / n / sd ** 3
    m4 = sum((x - st.mean(ex)) ** 4 for x in ex) / n / sd ** 4
    return {"months": n, "cagr": lv ** (12 / n) - 1, "vol": st.pstdev(r) * math.sqrt(12), "sharpe": st.mean(ex) / sd * math.sqrt(12),
            "sortino": st.mean(ex) / down * math.sqrt(12), "max_drawdown": dd, "win_rate": sum(x > 0 for x in r) / n,
            "profit_factor": gains / losses if losses else None, "worst_month": srt[0], "cvar5": st.mean(srt[:k]),
            "skew": m3, "kurtosis": m4, "sr_monthly": st.mean(ex) / sd}


def _deflated(sr_m: float, n: int, skew: float, kurt: float, trial_srs: List[float]) -> float:
    nd = st.NormalDist()
    var = st.pvariance(trial_srs) if len(trial_srs) > 1 else 0.0
    N = max(2, len(trial_srs))
    g = 0.5772156649
    sr0 = math.sqrt(var) * ((1 - g) * nd.inv_cdf(1 - 1 / N) + g * nd.inv_cdf(1 - 1 / (N * math.e)))
    den = math.sqrt(max(1e-12, 1 - skew * sr_m + (kurt - 1) / 4 * sr_m ** 2))
    return nd.cdf((sr_m - sr0) * math.sqrt(n - 1) / den)


def validate_example(register: bool = True) -> dict:
    log = OUT / "lab_registry.jsonl"
    if register and not any(e["body"].get("spec", {}).get("id") == SPEC["id"] for e in chain_read(log)):
        chain_append(log, {"event": "pre-registration", "spec": SPEC})
    months, me, rfm = _monthly()
    rets = {m: me[m][1] / me[p][1] - 1 for p, m in zip(months, months[1:])}
    rf = {m: rfm.get(p, 4.0) / 100 / 12 for p, m in zip(months, months[1:])}

    def strat(N, m_index):
        """Return for month months[i+1] given the signal at months[i] with an N-month average."""
        i = m_index
        if i < N:
            return None
        avg = st.mean(me[months[j]][1] for j in range(i - N + 1, i + 1))
        return me[months[i]][1] > avg
    Ns = [6, 8, 10, 12]
    sig_by_N = {N: {months[i + 1]: strat(N, i) for i in range(len(months) - 1)} for N in Ns}

    def run(sig, ms):
        out, prev = [], None
        for m in ms:
            s = sig.get(m)
            if s is None:
                continue
            r = rets[m] if s else rf[m]
            if prev is not None and s != prev:
                r -= 0.001
            out.append((m, r, s))
            prev = s
        return out
    oos_start = "2010-01"
    all_m = [m for m in months[1:] if m >= "1994-01"]
    trial_full = {N: run(sig_by_N[N], all_m) for N in Ns}
    # walk-forward: each January pick N with the best excess Sharpe on data before that year
    chosen, wf = {}, []
    years = sorted({m[:4] for m in all_m if m >= "1996-01"})
    prev = None
    for y in years:
        hist = {N: [r - rf[m] for m, r, s in trial_full[N] if m < f"{y}-01"] for N in Ns}
        best = max(Ns, key=lambda N: (st.mean(hist[N]) / (st.pstdev(hist[N]) or 1e-9)) if len(hist[N]) > 24 else -9)
        chosen[y] = best
        for m in [m for m in all_m if m[:4] == y]:
            s = sig_by_N[best].get(m)
            r = rets[m] if s else rf[m]
            if prev is not None and s != prev:
                r -= 0.001
            wf.append((m, r, s))
            prev = s
    champ = [(m, rets[m]) for m in all_m if m >= "1996-01"]

    def split(series, a, b):
        return [x for x in series if a <= x[0] < b]
    res = {}
    for lab, a, b in (("in-sample 1996-2009", "1996-01", "2010-01"), ("out-of-sample 2010-", "2010-01", "9999")):
        c = split(wf, a, b)
        h = split(champ, a, b)
        res[lab] = {"challenger": _stats([x[1] for x in c], [rf[x[0]] for x in c]),
                    "champion": _stats([x[1] for x in h], [rf[x[0]] for x in h]),
                    "exposure": sum(1 for x in c if x[2]) / max(1, len(c)),
                    "switches": sum(1 for p, q in zip(c, c[1:]) if p[2] != q[2])}
    o = split(wf, oos_start, "9999")
    h = split(champ, oos_start, "9999")
    ex_c = [x[1] - rf[x[0]] for x in o]
    ex_h = [x[1] - rf[x[0]] for x in h]
    rng = random.Random(46)
    diffs = []
    n = len(ex_c)
    for _ in range(1000):                                    # 12-month block bootstrap of the Sharpe difference
        idx = []
        while len(idx) < n:
            s0 = rng.randrange(0, n - 12 + 1)               # + 1: the last block may end on the last month
            idx += list(range(s0, s0 + 12))
        idx = idx[:n]
        a = [ex_c[i] for i in idx]
        b = [ex_h[i] for i in idx]
        diffs.append(st.mean(a) / (st.pstdev(a) or 1e-9) * math.sqrt(12) - st.mean(b) / (st.pstdev(b) or 1e-9) * math.sqrt(12))
    diffs.sort()
    ci = (diffs[25], diffs[974])
    oc, oh = res["out-of-sample 2010-"]["challenger"], res["out-of-sample 2010-"]["champion"]
    trial_srs = [_stats([x[1] for x in split(trial_full[N], oos_start, "9999")], [rf[x[0]] for x in split(trial_full[N], oos_start, "9999")])["sr_monthly"] for N in Ns]
    dsr = _deflated(oc["sr_monthly"], oc["months"], oc["skew"], oc["kurtosis"], trial_srs)
    decades = {}
    for dec in ("1996", "2000", "2010", "2020"):
        a, b = f"{dec}-01", f"{int(dec) + (4 if dec == '1996' else 10)}-01"
        c, hh = split(wf, a, b), split(champ, a, b)
        if c:
            decades[f"{a[:4]}-{int(b[:4]) - 1}"] = {"challenger_cagr": _stats([x[1] for x in c], [rf[x[0]] for x in c])["cagr"],
                                                     "champion_cagr": _stats([x[1] for x in hh], [rf[x[0]] for x in hh])["cagr"]}
    promote = (oc["sharpe"] - oh["sharpe"] >= 0.10) and ci[0] > 0 and dsr >= 0.95
    verdict = ("PROMOTE (paper, owner approval still required)" if promote else
               "KEEP THE CHAMPION: the challenger did not meet the pre-registered promotion rule")
    result = {"spec": SPEC, "computed": now(), "results": res, "sharpe_diff_ci95": ci, "deflated_sharpe": dsr,
              "chosen_N_by_year": chosen, "regimes": decades, "verdict": verdict,
              "reasons": [f"out-of-sample Sharpe {oc['sharpe']:.2f} vs {oh['sharpe']:.2f} (needs +0.10)",
                          f"95% interval of the difference {ci[0]:+.2f} to {ci[1]:+.2f} (must exclude 0)",
                          f"deflated Sharpe {dsr:.2f} (needs 0.95)",
                          f"worst fall {oc['max_drawdown']:.1%} vs {oh['max_drawdown']:.1%}"]}
    if register:
        chain_append(log, {"event": "result", "id": SPEC["id"], "verdict": verdict, "reasons": result["reasons"]})
    return result
