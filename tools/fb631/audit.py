"""
audit.py - independent audit of every Financial Brain 63.1 case, the multi-case scorecard and the synthetic execution
fixture. Written separately from the code it checks: the trade and benchmark are recomputed here with their own loops.

Per case:
  A1 snapshot intact          every file matches its manifest SHA-256; the manifest records no cutoff violation
  A2 no future data           price rows, filings, SEC values and news entries re-checked against the cutoff here
  A3 protocol                 the decision names the frozen protocol's config hash; the decision code hashes match it
  A4 seal order               git: snapshot committed no later than the decision, the decision before any outcome file
  A5 guard                    the decision process had its guard on (refused reads are listed, not hidden)
  A6 reproducible             the decision re-run from the snapshot in a fresh guarded process gives the same results
  A7 rules applied            the protocol decision follows from the recorded stances, risk review and challenges
  A8 simulation               the trade (or counterfactual) and SPY recomputed independently within $0.01
  A9 decision quality         process (A1-A8) x outcome (the protocol's rule)
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.fb631 import cohort as CO, collect as CL  # noqa: E402

COST = 0.0010


# ------------------------------------------------------------------------------------------------ independent trade
def indep_trade(rows: list, qty0: int, stop: float, horizon_end: str, divs: dict):
    """Re-implementation of 63.0's execution rule, written without looking at strategy.trade's loop."""
    entry_i = None
    for i in range(min(5, len(rows))):
        if rows[i].get("open"):
            entry_i = i
            break
    if entry_i is None or qty0 <= 0:
        return None
    e = rows[entry_i]
    cap = int(math.floor(0.01 * e["volume"])) if e.get("volume") else qty0
    qty = min(qty0, cap)
    if qty <= 0:
        return None
    paid = qty * e["open"] * (1 + COST)
    cash_div = 0.0
    held = [r for r in rows[entry_i:] if r["date"] <= horizon_end]
    for r in held:
        if r["date"] != e["date"] and r["date"] in divs:
            cash_div += qty * divs[r["date"]]
        if r["low"] <= stop:
            px = (r["open"] if r["open"] < stop else stop) * (1 - COST)
            return {"entry": e["date"], "exit": r["date"], "reason": "stop", "qty": qty, "pnl": qty * px + cash_div - paid,
                    "return": (qty * px + cash_div) / paid - 1}
    last = held[-1]
    px = last["close"] * (1 - COST)
    return {"entry": e["date"], "exit": last["date"], "reason": "end", "qty": qty, "pnl": qty * px + cash_div - paid,
            "return": (qty * px + cash_div) / paid - 1}


def indep_spy(spy: list, entry: str, exit_: str, divs: dict):
    a = [r for r in spy if r["date"] >= entry]
    b = [r for r in spy if r["date"] <= exit_]
    if not a or not b:
        return None
    buy, sell = a[0]["open"] * (1 + COST), b[-1]["close"] * (1 - COST)
    return (sell + sum(v for k, v in divs.items() if a[0]["date"] < k <= b[-1]["date"])) / buy - 1


# ------------------------------------------------------------------------------------------------ the fixture
def execution_fixture() -> dict:
    """SYNTHETIC EXECUTION FIXTURE: not an investment result. Exercises entry at the open, the 1% volume cap, a split
    (rows given on the decision day's basis), a dividend, a gap through the stop and the horizon exit, and checks
    strategy.trade against indep_trade."""
    from tools.fb631 import strategy as ST
    from datetime import timedelta
    d0 = date(2030, 1, 1)
    days = [(d0 + timedelta(days=i)).isoformat() for i in range(60)]
    def bars(path, vol=1e6):
        return [{"date": d, "open": p * 1.001, "high": p * 1.02, "low": p * 0.98, "close": p, "volume": vol} for d, p in zip(days, path)]
    cases = []
    up = [100 + i * 0.5 for i in range(60)]
    gap = [100.0] * 20 + [70.0] + [72.0] * 39
    # a 2-for-1 split on day 30: the provider's history is scaled to today (every price halved); converting back to the
    # decision day's basis (x2, cohort.outcome_rows' rule) must give the same trade as the unsplit series
    yahoo_scaled = [dict(r, open=r["open"] / 2, high=r["high"] / 2, low=r["low"] / 2, close=r["close"] / 2, volume=r["volume"] * 2) for r in bars(up)]
    on_basis = [dict(r, open=r["open"] * 2, high=r["high"] * 2, low=r["low"] * 2, close=r["close"] * 2, volume=r["volume"] / 2) for r in yahoo_scaled]
    for name, rows, qty, divs in (("horizon exit with a dividend", bars(up), 33, {days[10]: 0.5}),
                                  ("gap through the stop", bars(gap), 33, {}),
                                  ("1% volume cap (partial fill)", bars(up, vol=1500), 33, {}),
                                  ("2-for-1 split converted to the decision-day basis", on_basis, 33, {})):
        order = {"qty": qty, "stop": 85.0}
        hz = days[45]
        a = ST.trade(rows, order, hz, divs)
        b = indep_trade(rows, qty, 85.0, hz, divs)
        same = bool(a and b and abs(a["return"] - b["return"]) < 1e-12 and a["exit"] == b["exit"] and a["qty"] == b["qty"])
        cases.append({"name": name, "strategy_trade": a, "independent": b, "agree": same})
    plain = ST.trade(bars(up), {"qty": 33, "stop": 85.0}, days[45], {})
    cases[-1]["agree"] = cases[-1]["agree"] and abs(cases[-1]["strategy_trade"]["return"] - plain["return"]) < 1e-9
    cases[-1]["same_as_unsplit"] = abs(cases[-1]["strategy_trade"]["return"] - plain["return"]) < 1e-9
    return {"label": "SYNTHETIC EXECUTION FIXTURE - invented prices; demonstrates the execution machinery only, NOT investment skill",
            "cases": cases, "all_agree": all(c["agree"] for c in cases)}


# ------------------------------------------------------------------------------------------------ git
def first_commit_time(path: Path):
    try:
        r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%cI", "--", str(path.relative_to(ROOT))], cwd=ROOT,
                           capture_output=True, text=True, check=True)
        ts = [x for x in r.stdout.split() if x]
        return min(ts) if ts else None
    except Exception:  # noqa: BLE001
        return None


def _utc(s: str):
    from datetime import datetime, timezone
    return datetime.fromisoformat(s).astimezone(timezone.utc)


# ------------------------------------------------------------------------------------------------ one case
def audit_case(cid: str, reproduce: bool = True) -> dict:
    from tools.fb631 import strategy as ST
    case = CO.CASES / cid
    snap, decd = case / "snapshot", case / "decision"
    checks = []

    def add(n, name, ok, detail):
        checks.append({"n": n, "check": name, "result": "PASS" if ok is True else ("NOT CHECKABLE" if ok is None else "FAIL"), "detail": detail})

    man = CO.read_json(snap / "MANIFEST.json")
    bad = [f for f, x in man["files"].items() if CO.sha_file(snap / f) != x["sha256"]]
    add("A1", "snapshot intact", not bad and not man["no_future_data"], f"{len(man['files'])} files; changed {bad}; manifest violations {man['no_future_data']}")
    d, cut = man["decision_day"], man["cutoff"]
    C = CO.load_case(snap)
    viol = []
    for p in snap.glob("prices_*.csv"):
        rows = CO.read_csv(p)
        if rows and rows[-1]["date"] > d:
            viol.append(p.name)
    if any(f["acceptanceDateTime"].replace("Z", "+00:00") >= cut for f in C["filings"]):
        viol.append("filings")
    if any(v.get("filed", "") > d for t in C["cf"]["facts"].values() for c in t.values() for u in c["units"].values() for v in u):
        viol.append("SEC values")
    na = CO.read_json(snap / "news_archive.json")
    if any(e["published_at"].replace("Z", "+00:00") >= cut for e in na["sec_8k"]):
        viol.append("news")
    add("A2", "no future data", not viol, f"re-checked against {cut}: violations {viol or 'none'}")
    dec = CO.read_json(decd / "decision.json")
    P = CO.read_json(CO.PROTO)
    code_ok = all(P["code_sha256"].get(f) == h for f, h in dec["integrity"]["decision_code_sha256"].items())
    add("A3", "protocol", dec["integrity"]["protocol_config_sha256"] == P["config_sha256"] and code_ok,
        f"config {dec['integrity']['protocol_config_sha256'][:12]} vs {P['config_sha256'][:12]}; decision code as frozen: {code_ok}")
    ts = {k: first_commit_time(p) for k, p in (("snapshot", snap / "MANIFEST.json"), ("decision", decd / "decision.json"),
                                              ("outcome", case / "outcome" / "OUTCOME.json"))}
    if not all(ts.values()):
        add("A4", "seal order", None, f"commit times not all available here (shallow clone or not committed yet): {ts}")
    else:
        ok = _utc(ts["snapshot"]) <= _utc(ts["decision"]) < _utc(ts["outcome"])
        add("A4", "seal order", ok, f"snapshot {ts['snapshot']}, decision {ts['decision']}, outcome {ts['outcome']}")
    g = dec["integrity"]["guard"]
    add("A5", "guard", g["on"], f"guard on: {g['on']}; refused reads: {len(g['blocked_attempts'])} {g['blocked_attempts'][:3]}")
    if reproduce:
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run([sys.executable, "-m", "tools.fb631", "decide-one", cid, td], cwd=ROOT, capture_output=True, text=True)
            p = Path(td) / "decision.json"
            if r.returncode != 0 or not p.exists():
                add("A6", "reproducible", False, f"re-run failed: {r.stderr[-300:]}")
            else:
                re_ = CO.read_json(p)
                keys = lambda x: {"spec": x.get("spec_decision"), "final": x.get("final_engine_decision"), "stances": x.get("stances"),  # noqa: E731
                                  "risk": (x.get("risk_review") or {}).get("decision"), "failed": (x.get("risk_review") or {}).get("failed"),
                                  "challenges": [(c["check"], c["result"]) for c in x.get("challenges") or []],
                                  "order": {k: (x.get("order") or {}).get(k) for k in ("qty", "price", "stop")}}
                same = all(keys(dec[k]) == keys(re_[k]) for k in ("decision", "comparison_cio_630"))
                add("A6", "reproducible", same, "fresh guarded process: identical decision, stances, risk review, challenges and order for both versions"
                    if same else f"differs: {keys(dec['decision'])} vs {keys(re_['decision'])}")
    else:
        add("A6", "reproducible", None, "not re-run in this pass")
    x = dec["decision"]
    if x.get("final_engine_decision") == "ERROR":
        add("A7", "rules applied", False, x.get("why"))
    else:
        st = x["stances"]
        sup = [k for k, v in st.items() if v == "SUPPORTIVE" and k != "quant"]
        neg = [k for k, v in st.items() if v == "NEGATIVE" and k != "quant"]
        high = [c for c in x["challenges"] if c["result"] == "FLAG" and c["severity"] == "HIGH"]
        miss = [k for k in ("fundamental", "technical") if st.get(k) == "INSUFFICIENT"]
        if miss:
            exp = "INSUFFICIENT EVIDENCE"
        elif len(neg) >= 2:
            exp = "REJECTED"
        elif not x["views"]["quant"].get("validated_edge"):
            exp = "NO TRADE"
        elif x["contradictions"]:
            exp = "ADDITIONAL EVIDENCE REQUIRED"
        elif x["risk_review"]["decision"].startswith("REJECT"):
            exp = "NO TRADE"
        elif len(sup) >= 2:
            exp = "RESEARCH CANDIDATE APPROVED"
        else:
            exp = "ADDITIONAL EVIDENCE REQUIRED"
        if exp == "RESEARCH CANDIDATE APPROVED" and high:
            exp = "ADDITIONAL EVIDENCE REQUIRED"
        add("A7", "rules applied", exp == x["final_engine_decision"], f"recomputed from the recorded lines: {exp}; recorded {x['final_engine_decision']}")
    simp = case / "results" / "simulation.json"
    if simp.exists():
        sim = CO.read_json(simp)
        rows, divs, _ = CL.outcome_rows(case, C["symbol"])
        spy, sdivs, _ = CL.outcome_rows(case, "SPY")
        o = x.get("order") or {}
        it = indep_trade(rows, o.get("qty", 0), o.get("stop", 0), ST.horizon_end(date.fromisoformat(d)), divs) if rows and o else None
        key = "trade" if "trade" in sim and sim.get("trade") is not None else "counterfactual_candidate_order"
        s = sim.get(key)
        if s is None and it is None:
            add("A8", "simulation", True, "no fill in either implementation")
        elif s is None or it is None:
            add("A8", "simulation", False, f"one implementation filled, the other did not: {s} / {it}")
        else:
            pnl_s = s["qty"] * s["fill"] * s["return"]
            sp_i = indep_spy(spy, it["entry"], it["exit"], sdivs)
            ok = abs(pnl_s - it["pnl"]) < 0.01 and s["exit"] == it["exit"] and (sp_i is None or abs((s.get("spy_same_dates") or 0) - sp_i) < 1e-9)
            add("A8", "simulation", ok, f"{key}: P&L {pnl_s:,.2f} vs independent {it['pnl']:,.2f}; exit {s['exit']} vs {it['exit']}; SPY "
                f"{s.get('spy_same_dates')} vs {sp_i}")
    else:
        add("A8", "simulation", None, "no simulation yet")
    defects = [c for c in checks if c["result"] == "FAIL"]
    sim = CO.read_json(simp) if simp.exists() else {}
    process = "BAD" if defects else ("GOOD" if all(c["result"] == "PASS" for c in checks) else "GOOD (with checks not run here)")
    out = {"case": cid, "symbol": C["symbol"], "checks": checks, "process": process, "defects": [c["check"] for c in defects],
           "outcome": sim.get("outcome_class"), "decision": dec["protocol_decision"], "comparison_630": dec["comparison_cio_630"].get("spec_decision"),
           "quality": f"{'good' if process.startswith('GOOD') else 'bad'} process, {sim.get('outcome_class') or 'unknown'} outcome"}
    CO.write_json(case / "results" / "audit.json", out)
    return out


# ------------------------------------------------------------------------------------------------ scorecard
def scorecard(audits: list) -> dict:
    sims = {a["case"]: CO.read_json(CO.CASES / a["case"] / "results" / "simulation.json")
            for a in audits if (CO.CASES / a["case"] / "results" / "simulation.json").exists()}
    by = lambda f: {k: sum(1 for a in audits if f(a) == k) for k in sorted({f(a) for a in audits}, key=str)}  # noqa: E731
    q = {}
    for a in audits:
        q[a["quality"]] = q.get(a["quality"], 0) + 1
    cf = [s.get("counterfactual_candidate_order") or {} for s in sims.values()]
    ex = [c.get("excess") for c in cf if c.get("excess") is not None]
    trades = [s["trade"] for s in sims.values() if s.get("trade")]
    return {"cases": len(audits), "decisions_cio_631": by(lambda a: a["decision"]), "decisions_cio_630": by(lambda a: a["comparison_630"]),
            "versions_agree": sum(1 for a in audits if (a["decision"] or "") == (a["comparison_630"] or "")),
            "versions_differ": [{"case": a["case"], "cio_631": a["decision"], "cio_630": a["comparison_630"]} for a in audits if a["decision"] != a["comparison_630"]],
            "process": by(lambda a: a["process"]), "decision_quality": q,
            "approved_buys": len(trades), "buy_results": [{"case": c, "return": s["trade"]["return"], "excess": s["trade"].get("excess")}
                                                          for c, s in sims.items() if s.get("trade")],
            "counterfactual_of_non_buys": {"n": len(ex), "mean_excess_vs_spy": sum(ex) / len(ex) if ex else None,
                                           "beat_spy_by_more_than_10_points": sum(1 for x in ex if x > 0.10),
                                           "trailed_spy": sum(1 for x in ex if x < 0)},
            "checkpoint_63_sessions": by(lambda a: (sims.get(a["case"]) or {}).get("checkpoint_63_sessions", {}).get("cio_rule_verdict")),
            "failed_checks": [{"case": a["case"], "defects": a["defects"]} for a in audits if a["defects"]]}


def run_all(reproduce: bool = True) -> int:
    audits = []
    for cid in CO.case_ids():
        if not (CO.CASES / cid / "decision" / "decision.json").exists():
            continue
        a = audit_case(cid, reproduce)
        audits.append(a)
        print(f"{cid} {a['symbol']}: {a['decision']} / 630 {a['comparison_630']} | {a['quality']} | defects {a['defects']}", flush=True)
    CO.write_json(CO.DATA / "results" / "scorecard.json", {"made": CO.now(), "scorecard": scorecard(audits), "audits": audits})
    return 0 if all(not a["defects"] for a in audits) else 1


if __name__ == "__main__":
    raise SystemExit(run_all("--no-reproduce" not in sys.argv))
