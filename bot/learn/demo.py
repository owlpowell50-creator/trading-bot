"""
demo.py - demonstrations A-H of the learning system (owner's request, 4 Dec 2026).

Each one is labelled HISTORICAL (the bots' real records, read without changing them) or SYNTHETIC (a fixture that
exists only in the separate demo logs under state/learn/demo/, never in the real journal). Nothing here trades,
changes a rule, or approves anything for real.

    A  a compliant loss: the 30 Nov 2026 QQQ stop-out (historical)
    B  a win that broke the rules: the 18 Nov 2026 SPY trade carried overnight (historical)
    C  an execution mistake: a fill 9 bp worse than planned (synthetic)
    D  a long-term thesis on point-in-time fundamentals: NVIDIA, as of 21 May 2026 (historical SEC facts)
    E  a challenger that fails out of sample: the best of a broad search (historical kernels)
    F  approval gates: a lesson and a champion cannot be approved without the owner (synthetic)
    G  an unstable strategy: yearly Sharpe of the searched candidate and of the live rule (historical kernels)
    H  a data error corrected without overwriting: the 3 Dec equity that omitted PDBC's payout (historical)
"""
from __future__ import annotations

import json
import shutil

from . import review as RV
from .core import (DEMO, LEARNING, add_lesson, add_version, challengers_log, journal, lessons_log, now_utc, set_role, set_status,
                   strategies_log)

# NVIDIA (CIK 1045810) facts with the date each became public (SEC EDGAR 'filed' dates), from the owner's point-in-time
# warehouse (warehouse.db pit_facts). Values in billions of dollars. Nothing is estimated.
NVDA = [
    # (fact, period end, value, public on, filing)
    ("revenue", "2025-04-27", 44.062, "2026-05-20", "10-Q Q1 FY2027 (prior-year column)"),
    ("inventory", "2025-04-27", 11.333, "2025-05-28", "10-Q Q1 FY2026"),
    ("revenue", "2025-10-26", 57.006, "2025-11-19", "10-Q Q3 FY2026"),
    ("net_income", "2025-10-26", 31.910, "2025-11-19", "10-Q Q3 FY2026"),
    ("net_income", "2026-01-25", 120.067, "2026-02-25", "10-K FY2026"),
    ("operating_cash_flow", "2026-01-25", 102.718, "2026-02-25", "10-K FY2026"),
    ("revenue", "2026-01-25", 215.938, "2026-02-25", "10-K FY2026"),
    ("inventory", "2026-01-25", 21.403, "2026-02-25", "10-K FY2026"),
    ("capex", "2026-01-25", 6.042, "2026-02-25", "10-K FY2026"),
    ("net_income", "2026-04-26", 58.321, "2026-05-20", "10-Q Q1 FY2027"),
    ("operating_cash_flow", "2026-04-26", 50.344, "2026-05-20", "10-Q Q1 FY2027"),
    ("revenue", "2026-04-26", 81.615, "2026-05-20", "10-Q Q1 FY2027"),
    ("inventory", "2026-04-26", 25.797, "2026-05-20", "10-Q Q1 FY2027"),
    ("capex", "2026-04-26", 1.757, "2026-05-20", "10-Q Q1 FY2027"),
    ("net_income", "2026-07-26", 59.688, "2026-08-26", "10-Q Q2 FY2027"),
    ("revenue", "2026-07-26", 96.221, "2026-08-26", "10-Q Q2 FY2027"),
    ("inventory", "2026-07-26", 31.575, "2026-08-26", "10-Q Q2 FY2027"),
]
NVDA_SOURCE = "owner's warehouse.db pit_facts (SEC EDGAR filings with their 'filed' dates), NVIDIA CIK 1045810"


def visible(facts, as_of: str) -> dict:
    """Point-in-time view: the latest value of each (fact, period) that was public on or before `as_of`."""
    out = {}
    for f, period, v, public, filing in facts:
        if public <= as_of:
            out[(f, period)] = {"value": v, "public": public, "filing": filing}
    return out


def _fresh_demo_logs():
    if DEMO.exists():
        shutil.rmtree(DEMO)
    DEMO.mkdir(parents=True)
    return journal(demo=True), lessons_log(demo=True), strategies_log(demo=True)


def demo_a(J):
    dec, out = _find(J, "2026-11-30", "QQQ")
    rv = RV.review(dec, out)
    return {"label": "HISTORICAL", "title": "A compliant loss", "record": dec["id"],
            "facts": {"r": rv["r"], "how": out["data"].get("how"), "risk_usd": dec["data"]["planned"].get("risk_usd")},
            "classification": rv["non_error"] or rv["mistakes"], "grid": rv["grid"],
            "verdict": f"{rv['grid']}: {(rv['non_error'] or {}).get('kind', 'mistake')} - no lesson, no rule change"}


def demo_b(J):
    dec, out = _find(J, "2026-11-18", "SPY")
    rv = RV.review(dec, out)
    return {"label": "HISTORICAL", "title": "A win that broke the rules", "record": dec["id"],
            "facts": {"r": rv["r"], "exit_date": out["data"].get("exit_date"), "carried_overnight": out["data"].get("carried_overnight")},
            "classification": rv["mistakes"], "grid": rv["grid"],
            "verdict": f"{rv['grid']}: " + ", ".join(f"{m['category']}: {m['kind']}" for m in rv["mistakes"]) +
                       " - the profit does not excuse it; it is evidence for lesson L-001"}


def _find(J, day, sym):
    for r in J.load():
        if r["kind"] == "decision" and r["id"].startswith(f"DT-{day}-") and r["data"]["instrument"]["ticker"] == sym:
            o = J.get(f"{r['id']}~OUT")
            if o:
                return r, o
    raise KeyError(f"no closed trade {day} {sym} in the journal")


def demo_c(DJ):
    dec = {"bot": "day-trader", "strategy": "orb-pair", "version": "orb-pair@v1", "action": "enter", "side": "LONG",
           "instrument": {"ticker": "SPY", "asset_class": "ETF"}, "planned": {"entry": 600.00, "stop": 597.00, "target": 609.00,
           "risk_usd": 500.0}, "portfolio": {"same_direction_before": 0}, "decision_ts": "2026-12-01T15:05:00Z",
           "thesis": "SYNTHETIC FIXTURE", "evidence": {}, "synthetic": True}
    d, _ = DJ.append("decision", "DT-2026-12-01-orb-pair-SPY-1005-SYNTH", dec, "bot/learn/demo.py (synthetic fixture)")
    o = {"exit_ts": "2026-12-01T20:55:00Z", "exit_date": "2026-12-01", "how": "closed at the 15:55 flatten", "r": 0.10, "pnl_usd": 50.0,
         "carried_overnight": False, "costs": {"entry_bp": 9.0, "exit_bp": 1.0, "cost_r": 0.18}, "synthetic": True}
    out, _ = DJ.append("outcome", "DT-2026-12-01-orb-pair-SPY-1005-SYNTH~OUT", o, "bot/learn/demo.py (synthetic fixture)", ref=d["id"])
    rv = RV.review(d, out)
    DJ.append("review", f"{d['id']}~REV-{RV.METHOD}", rv, "bot/learn/review.py", ref=d["id"])
    return {"label": "SYNTHETIC", "title": "An execution mistake (slippage)", "record": d["id"], "facts": o["costs"],
            "classification": rv["mistakes"], "grid": rv["grid"],
            "verdict": f"{rv['grid']}: " + ", ".join(f"{m['category']}: {m['kind']} ({m['evidence']})" for m in rv["mistakes"])}


def demo_d(DJ):
    as_of, horizon = "2026-05-21", "2026-08-26"
    seen = visible(NVDA, as_of)
    hidden = [f"{f} {p} (public {pub})" for f, p, _, pub, _ in NVDA if pub > as_of]
    v = lambda f, p: seen[(f, p)]["value"]  # noqa: E731
    rev_yoy = v("revenue", "2026-04-26") / v("revenue", "2025-04-27") - 1
    inv_yoy = v("inventory", "2026-04-26") / v("inventory", "2025-04-27") - 1
    inv_q = v("inventory", "2026-04-26") / v("inventory", "2026-01-25") - 1
    conv = v("operating_cash_flow", "2026-04-26") / v("net_income", "2026-04-26")
    thesis = {
        "bot": "long-term (demonstration only: the long-term bot does not trade single stocks)", "instrument": {"ticker": "NVDA"},
        "as_of": as_of, "facts_used": {f"{k[0]} {k[1]}": x for k, x in seen.items()},
        "facts_not_yet_public": hidden,
        "thesis": "The inventory build is demand-led: next quarter revenue grows faster than inventory (quarter on quarter), "
                  "and operating cash flow stays at least 80% of net income.",
        "why": f"Q1 FY2027 revenue +{rev_yoy:.0%} a year, inventory +{inv_yoy:.0%} a year and +{inv_q:.0%} in one quarter; "
               f"cash conversion {conv:.2f}.",
        "invalidation": ["inventory grows faster than revenue in Q2 FY2027", "operating cash flow below 80% of net income"],
        "horizon": f"the Q2 FY2027 10-Q (published {horizon})", "source": NVDA_SOURCE}
    d, _ = DJ.append("thesis", "LT-THESIS-NVDA-2026-05-21", thesis, NVDA_SOURCE)   # a replay: as_of says when
    later = visible(NVDA, horizon)
    w = lambda f, p: later[(f, p)]["value"]  # noqa: E731
    rev_q = w("revenue", "2026-07-26") / w("revenue", "2026-04-26") - 1
    inv_q2 = w("inventory", "2026-07-26") / w("inventory", "2026-04-26") - 1
    has_ocf = ("operating_cash_flow", "2026-07-26") in later
    part1 = rev_q > inv_q2
    ev = {"horizon_reached": horizon, "revenue_qoq": round(rev_q, 4), "inventory_qoq": round(inv_q2, 4),
          "part_1": "held" if part1 else "failed", "part_2": "unknown: Q2 operating cash flow is not in the point-in-time data "
          "(not estimated)" if not has_ocf else "measured",
          "result": "invalidated" if not part1 else "held so far",
          "classification": {"category": "research", "kind": "unsupported assumption",
                             "explanation": "inventory kept outgrowing revenue: the 'demand-led' assumption was not supported"}
          if not part1 else {"category": "non-error", "kind": "ordinary randomness"}}
    DJ.append("evaluation", "LT-THESIS-NVDA-2026-05-21~EVAL", ev, NVDA_SOURCE, ref=d["id"])
    return {"label": "HISTORICAL (SEC facts with their public dates)", "title": "A long-term thesis on point-in-time fundamentals",
            "record": d["id"], "facts": {"as_of": as_of, "visible_facts": len(seen), "hidden_until_later": hidden,
                                         "revenue_qoq": f"{rev_q:+.1%}", "inventory_qoq": f"{inv_q2:+.1%}"},
            "classification": ev["classification"], "grid": f"thesis {ev['result']} at the horizon",
            "verdict": f"thesis {ev['result']}: revenue {rev_q:+.1%} vs inventory {inv_q2:+.1%} quarter on quarter; cash part "
                       "unknown (no Q2 cash-flow fact). Judged on fundamentals at the stated horizon, not on price moves."}


def demo_e():
    C = challengers_log()
    ev = [r["data"] for r in C.load() if r["kind"] == "evaluation" and r["data"]["challenger"].startswith("search-")]
    sr = [r["data"] for r in C.load() if r["kind"] == "search_regression"]
    if not ev:
        return {"label": "HISTORICAL", "title": "A challenger that fails out of sample", "verdict": "not run yet: "
                "python -m tools.learn_challengers"}
    e = ev[-1]
    return {"label": "HISTORICAL (day-trading kernels 2016-2026)", "title": "A challenger that fails out of sample",
            "record": e["criteria_record"], "facts": {"development_sharpe": e["development"]["challenger"]["sharpe"],
                                                      "validation_sharpe": e["validation"]["challenger"]["sharpe"],
                                                      "champion_validation_sharpe": e["validation"]["champion"]["sharpe"],
                                                      "search": sr[-1] if sr else None},
            "classification": {"category": "strategy", "kind": "overfitting"}, "grid": e["decision"],
            "verdict": f"{e['challenger']}: {e['decision']} - {e['reason']}"}


def demo_f(DL, DV):
    out = {}
    add_lesson(DL, "L-DEMO-1", title="SYNTHETIC lesson for the approval demonstration", kind="process", category="process",
               subcategory="operations", bots=["day-trader"], status="PAPER VALIDATED", evidence="synthetic", date_recorded="2026-12-04")
    try:
        set_status(DL, "L-DEMO-1", "APPROVED", "trying without the owner")
        out["lesson_without_owner"] = "ALLOWED (this would be a defect)"
    except PermissionError as e:
        out["lesson_without_owner"] = f"refused: {e}"
    stub = {"by": "owner", "ref": "DEMO ONLY: a synthetic approval stub, not the owner's decision"}
    set_status(DL, "L-DEMO-1", "APPROVED", "synthetic approval in the demo log", approval=stub)
    out["lesson_with_owner_stub"] = "approved in the DEMO log only"
    add_version(DV, "demo-rule", "v1", family="demo", role="challenger", params={"x": 1}, spec="SYNTHETIC")
    try:
        set_role(DV, "demo-rule@v1", "champion", "trying without the owner")
        out["champion_without_owner"] = "ALLOWED (this would be a defect)"
    except PermissionError as e:
        out["champion_without_owner"] = f"refused: {e}"
    try:
        add_version(DV, "demo-rule", "v1", family="demo", role="challenger", params={"x": 2}, spec="SYNTHETIC overwrite attempt")
        out["overwrite_version"] = "ALLOWED (this would be a defect)"
    except ValueError as e:
        out["overwrite_version"] = f"refused: {e}"
    ok = all(v.startswith(("refused", "approved in the DEMO")) for v in out.values())
    return {"label": "SYNTHETIC", "title": "Approval gates", "record": "L-DEMO-1, demo-rule@v1 (demo logs only)", "facts": out,
            "classification": None, "grid": "gates hold" if ok else "GATE DEFECT",
            "verdict": "approval without the owner is refused; versions cannot be overwritten" if ok else "a gate failed"}


def demo_g():
    C = challengers_log()
    st = [r["data"] for r in C.load() if r["kind"] == "stability"]
    if not st:
        return {"label": "HISTORICAL", "title": "An unstable strategy", "verdict": "not run yet: python -m tools.learn_challengers"}
    s = st[-1]
    ch = s.get("champion") or {}
    return {"label": "HISTORICAL (day-trading kernels 2016-2022; holdout sealed)", "title": "An unstable strategy",
            "record": f"ST-{s['candidate']}", "facts": {"candidate_yearly_sharpe": s.get("yearly"), "live_rule_yearly_sharpe": ch.get("yearly")},
            "classification": {"category": "strategy", "kind": "regime mismatch"}, "grid": "unstable" if s.get("unstable") else "stable",
            "verdict": f"{s['candidate']}: {'unstable' if s.get('unstable') else 'stable'}"
                       + (f" ({'; '.join(s['why'])})" if s.get("why") else "") + ". Live rule: "
                       + ("unstable (" + "; ".join(ch["why"]) + ")" if ch.get("unstable") else
                          f"not flagged by S1; its yearly Sharpe ranged {min(v for v in ch['yearly'].values() if v is not None):+.2f} to "
                          f"{max(v for v in ch['yearly'].values() if v is not None):+.2f}, a spread of {ch.get('yearly_spread')} against "
                          "about 1.0 from noise alone") + "."}


def demo_h(J):
    rid = "LT-2026-12-03"
    v = J.view(rid)
    if v is None:
        return {"label": "HISTORICAL", "title": "A data error corrected without overwriting", "verdict": f"{rid} not in the journal"}
    ok, _ = J.verify()
    return {"label": "HISTORICAL", "title": "A data error corrected without overwriting", "record": rid,
            "facts": {"original": {k: v["original"].get(k) for k in ("equity", "equity_with_payouts")},
                      "as_amended": {k: v["data"].get(k) for k in ("equity", "equity_with_payouts", "payout_omitted")},
                      "amendments": v["amendments"], "chain_intact_after": ok},
            "classification": {"category": "research", "kind": "incorrect financial data"},
            "grid": "amended" if v["amendments"] else "no amendment yet",
            "verdict": ("original kept, amendment on top; hash chain intact" if v["amendments"] and ok else
                        "no amendment recorded yet: run python -m bot.learn run")}


def run(log=print) -> dict:
    J = journal()
    DJ, DL, DV = _fresh_demo_logs()
    res = {}
    for key, fn in (("A", lambda: demo_a(J)), ("B", lambda: demo_b(J)), ("C", lambda: demo_c(DJ)), ("D", lambda: demo_d(DJ)),
                    ("E", demo_e), ("F", lambda: demo_f(DL, DV)), ("G", demo_g), ("H", lambda: demo_h(J))):
        try:
            res[key] = fn()
        except Exception as e:  # noqa: BLE001 - a broken demonstration is reported, not hidden
            res[key] = {"label": "ERROR", "title": key, "verdict": f"failed: {type(e).__name__}: {e}"}
    (DEMO / "demos.json").write_text(json.dumps(dict(res, built=now_utc()), indent=1, default=str))
    write_note(res)
    return res


def write_note(res: dict) -> None:
    from .report import _front
    L = _front("Demonstrations", "demonstrations")
    L += ["Eight worked examples of the learning system. **HISTORICAL** ones read the bots' real records (or the owner's "
          "point-in-time SEC facts) without changing them; **SYNTHETIC** ones are fixtures kept only in `state/learn/demo/`, "
          "never in the real journal. Rebuild with `python -m bot.learn demo`.", ""]
    for k, d in res.items():
        L += [f"## {k}. {d.get('title')}", "", f"> [!{'example' if 'HISTORICAL' in d.get('label', '') else 'note'}] {d.get('label')}",
              f"> Record: `{d.get('record', '—')}`", "", f"**Result:** {d.get('verdict')}", ""]
        if d.get("facts"):
            L += ["```json", json.dumps(d["facts"], indent=1, default=str)[:2500], "```", ""]
    L += ["Related: [[00 - Financial Brain 39.0 Trading Learning Command Center]] · [[Post-Trade Reviews]] · [[Champion vs Challenger]]", ""]
    LEARNING.mkdir(parents=True, exist_ok=True)
    (LEARNING / "Demonstrations.md").write_text("\n".join(L), encoding="utf-8")
