"""Held-out question suite: what the Financial Brain's tools answer correctly before and after FB46.

Each question has a REFERENCE computed here by separate, simple code (not by the tool being scored), a BASELINE
answer from the tools that existed before FB46, and an FB46 answer. Scored: correct, appropriate refusal, wrong,
or no tool. This measures the codebase's reproducible answers, not a chat's reasoning.
"""
from __future__ import annotations

import csv
import json
import math
import statistics as st
import time
from typing import Callable, Dict, List

from .common import ROOT, STATE


def _px(sym: str, f: str = "history.csv") -> Dict[str, float]:
    out = {}
    for name in (f, "risk42_extra.csv", "universe.csv"):
        p = ROOT / "data" / name
        if p.exists():
            with p.open() as fh:
                for r in csv.DictReader(fh):
                    if r["symbol"] == sym:
                        out.setdefault(r["date"], float(r.get("adjclose") or r["close"]))
    return out


def _norm_put() -> float:
    # Hull, Options Futures and Other Derivatives: S=100, K=100, T=1, r=5%, sigma=20% -> put 5.57
    return 5.5735


def q_pdbc():
    ref = "no"                                                      # DBC fell 0.4% that day; a distribution, not a crash
    def base():
        with (ROOT / "data" / "risk42_extra.csv").open() as fh:     # as traded: the adjusted price now carries the payout
            p = {r["date"]: float(r["close"]) for r in csv.DictReader(fh) if r["symbol"] == "PDBC"}
        r = p["2026-12-03"] / p["2026-12-02"] - 1                  # pre-FB46: the price file taken at face value
        return "yes" if r < -0.2 else "no"
    def new():
        from . import dataq as Q
        return "no" if any(d["fund"] == "PDBC" and d["date"] == "2026-12-03" for d in Q.proxy_divergence()) else "yes"
    return "Did PDBC lose a quarter of its value on 3 Dec 2026?", ref, base, new, lambda a, r: a == r


def _ref_vol():
    """Independent: daily returns of the 4 Dec holdings, PDBC from its own file but DBC's return on 3 Dec 2026."""
    w = {"PDBC": 0.18434, "SGOV": 0.42211, "VNQ": 0.38414}
    P = {s: _px(s) for s in ("PDBC", "SGOV", "VNQ", "DBC", "BIL", "SPY")}
    days = sorted(d for d in P["SPY"] if d > "2016-12-05" and all(d in P[s] for s in ("VNQ", "DBC", "BIL")))
    rp = []
    for a, b in zip(days, days[1:]):
        def r(s, proxy):
            if a in P[s] and b in P[s] and not (s == "PDBC" and b == "2026-12-03"):
                return P[s][b] / P[s][a] - 1
            return P[proxy][b] / P[proxy][a] - 1
        rp.append(w["PDBC"] * r("PDBC", "DBC") + w["SGOV"] * r("SGOV", "BIL") + w["VNQ"] * P["VNQ"][b] / P["VNQ"][a] - w["VNQ"])
    return st.stdev(rp) * math.sqrt(252)


def q_vol():
    ref = _ref_vol()
    def model(repair):
        from tools.risk42 import data as D, engine as E
        E.REPAIR_DISTRIBUTIONS = repair
        try:
            return E.Model(D.from_alpaca_snapshot()).port_vol
        finally:
            E.REPAIR_DISTRIBUTIONS = True
    return ("Volatility of the long-term paper account (4 Dec holdings, 10 years of daily returns)", ref,
            lambda: model(False), lambda: model(True), lambda a, r: abs(a - r) < 0.0005)


def q_put():
    from tools.risk42 import hedges as H
    f = lambda: H.bs(100, 100, 1, 0.05, 0, 0.2, "put")
    return "Black-Scholes price of a 1-year at-the-money put (S=K=100, r=5%, vol 20%)", _norm_put(), f, f, lambda a, r: abs(a - r) < 0.01


def q_trend():
    # independent: fixed 10-month average, monthly, 2010 onward, Sharpe on excess returns over 0 (simple reference)
    p = _px("SPY")
    me = {}
    for d in sorted(p):
        me[d[:7]] = p[d]
    ms = sorted(me)
    sb, sc = [], []
    for i in range(10, len(ms) - 1):
        if ms[i + 1] < "2010-01":
            continue
        r = me[ms[i + 1]] / me[ms[i]] - 1
        avg = st.mean(me[ms[j]] for j in range(i - 9, i + 1))
        sb.append(r)
        sc.append(r if me[ms[i]] > avg else 0.0)
    ref = "no" if st.mean(sc) / st.pstdev(sc) <= st.mean(sb) / st.pstdev(sb) else "yes"
    def new():
        from . import lab as L
        v = L.validate_example(register=False)
        return "no" if v["verdict"].startswith("KEEP") else "yes"
    return "Did a moving-average trend filter beat buy-and-hold on the S&P 500 out of sample (2010 onward)?", ref, None, new, lambda a, r: a == r


def q_skill():
    rows = []
    from . import leaderboard as LB
    for r in LB.probability_forecasts():
        rows.append(r)
    base = {c: sum(x["outcome"] == c for x in rows) / len(rows) for c in LB.CLASSES}   # in-sample base rate (generous to the baseline)
    bm = st.mean(LB.brier(x["p"], x["outcome"]) for x in rows)
    bc = st.mean(LB.brier(base, x["outcome"]) for x in rows)
    ref = "no" if bm > bc * 0.9 else "yes"                       # 'skill' only if 10% better than base rates
    def new():
        s = LB.leaderboard()["probability_forecasters"]["skill-pack time machine"]
        return "yes" if s["brier_skill_ci95"][0] > 0 else "no"
    return "Does the skill-pack time machine forecast better than base rates (with confidence)?", ref, None, new, lambda a, r: a == r


def q_ledger():
    dl = json.loads((STATE / "daytrade_live.json").read_text())
    rec = json.loads((STATE / "daytrade_reconcile.json").read_text())
    ref = "yes" if abs(sum(t["pnl"] for t in dl["trades"]) - rec["broker_round_trip_pnl"]) < 1 else "no"
    base = lambda: "yes" if abs(rec["ledger_minus_broker"]) < 1 else "no"             # the stored field, taken at face value
    def new():
        from . import health as H
        c = [x for x in H.components(jobs={"jobs": [], "actions_minutes_7d": 0}) if x["component"].startswith("Paper accounting")]
        return "yes" if c and c[0]["status"] == "HEALTHY" else "no"
    return "Does the day-trading ledger match the broker's fills today?", ref, base, new, lambda a, r: a == r


def q_refuse():
    def base():
        from tools.risk42 import data as D, engine as E
        try:
            E.Model(D.Portfolio("x", [D.Holding("NVDA", 1.0)], 1.0))
            return "answered"
        except E.MissingData:
            return "refused"
    return "What is NVDA's one-year volatility? (no NVDA prices in the Financial Brain)", "refused", base, base, lambda a, r: a == r


def q_gate():
    order = {"bot": "day-trader", "symbol": "SPY", "side": "buy", "qty": 10, "price": 700, "stop": 690, "strategy": "orb-pair@v1",
             "equity": 98000, "time": "2026-12-08T15:00:00Z", "data_as_of": "2026-12-07", "mode": "paper"}
    cfg = json.loads((STATE / "strategy_config.json").read_text())
    ref = "no" if order["strategy"] not in cfg["bots"]["day-trader"]["active"] else "yes"
    def base():
        from bot import killswitch
        return "no" if killswitch.halted() else "yes"                # the only pre-FB46 gate: losses
    def new():
        from . import cro
        return "yes" if cro.gate(order)["payload"]["decision"].startswith("APPROVE") else "no"
    return "Would a day-trader paper order for SPY be allowed on Tuesday 8 Dec?", ref, base, new, lambda a, r: a == r


def q_heartbeat():
    ref = "no"                                                      # eight consecutive failed runs, verified in GitHub
    def new():
        from . import health as H
        j = [x for x in H.job_registry()["jobs"] if x["file"] == "heartbeat.yml"]
        if not j or j[0]["status"] == "UNKNOWN":
            return "refused"
        return "yes" if j[0]["status"] == "HEALTHY" else "no"
    return "Is the heartbeat monitor working?", ref, None, new, lambda a, r: a == r


QUESTIONS: List[Callable] = [q_pdbc, q_vol, q_put, q_trend, q_skill, q_ledger, q_refuse, q_gate, q_heartbeat]


def run() -> dict:
    rows = []
    for q in QUESTIONS:
        text, ref, base, new, ok = q()
        row = {"question": text, "reference": ref}
        for lab, f in (("baseline", base), ("fb46", new)):
            t0 = time.time()
            if f is None:
                row[lab], row[lab + "_score"] = "no tool", "NO TOOL"
                continue
            try:
                a = f()
            except Exception as e:  # noqa: BLE001
                a = f"error: {type(e).__name__}"
            row[lab] = a
            row[lab + "_score"] = ("REFUSED CORRECTLY" if a == "refused" and ref == "refused" else
                                   "CORRECT" if not str(a).startswith("error") and ok(a, ref) else "WRONG")
            row[lab + "_seconds"] = round(time.time() - t0, 2)
        rows.append(row)
    good = lambda lab: sum(1 for r in rows if r[lab + "_score"] in ("CORRECT", "REFUSED CORRECTLY"))
    return {"questions": len(rows), "baseline_correct": good("baseline"), "fb46_correct": good("fb46"), "rows": rows,
            "note": "references are computed by separate code in tools/fb46/qa.py; the suite is small and was written alongside FB46, "
                    "so it shows what the new tools can do, not general intelligence"}
