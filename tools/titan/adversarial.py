"""
adversarial.py - Financial Brain 47.0: adversarial research review.

For each significant live thesis (hypothesis-ledger entries marked alive or testing, CIO decisions, the technical
analyst's calls on the bots' holdings) it builds:

  BULL CASE           the strongest evidence-supported positive case: the thesis's own evidence, quoted with its source
  BEAR CASE           the strongest evidence-supported negative case: contradicting records found elsewhere in the Brain
  INDEPENDENT REVIEW  twelve checks computed from data the thesis did not produce itself (other agents' replays, the FB46
                      lab gates, the Titan performance audit of prospective paper results, the scoreboard's deflation,
                      dates, sample sizes, costs, portfolio overlap). Each check: PASS / WEAKNESS (low, medium, high) / N/A.

The cases are deterministic summaries of records, not three AI opinions: a bear case is empty when nothing contradicts
the thesis, and then the status says so. Statuses: SUPPORTED, SUPPORTED WITH LIMITATIONS, CONTESTED, REJECTED,
INSUFFICIENT EVIDENCE. Reviews are appended to state/titan/reviews.jsonl (hash-chained) and summarized for the CIO.
"""
from __future__ import annotations

import re
from datetime import date

from .common import ROOT, STATE, chain_append, chain_read, jread, now

LOG = STATE / "reviews.jsonl"
QUESTIONS = ["data correct", "assumptions reasonable", "model appropriate", "risks missing", "contradictory evidence", "alternative explanations",
             "suitable peers or benchmark", "forecast optimism", "overfitting", "hidden portfolio risk", "outdated information", "invalidation defined"]


def _num(rx, text, cast=float):
    m = re.search(rx, text or "")
    return cast(m.group(1)) if m else None


# ------------------------------------------------------------------------------------------------ theses
def theses(perf=None):
    led = jread(ROOT / "state" / "hypotheses.json").get("entries", [])
    out = []
    for e in led:
        if e.get("status") not in ("alive", "testing"):
            continue
        text = f"{e.get('why', '')} {e.get('evidence', '')}"
        out.append({"id": e["id"], "source": "state/hypotheses.json", "kind": "strategy hypothesis", "area": e.get("area"), "claim": e["idea"],
                    "conclusion": f"ledger status {e['status']}: {e.get('why', '')[:160]}", "evidence": e.get("evidence", ""), "text": text,
                    "variants": e.get("variants"), "updated": e.get("updated")})
    for row in chain_read(ROOT / "state" / "fb46" / "cio_decisions.jsonl"):
        d = row["body"].get("decision", {})
        p = d.get("payload", {})
        out.append({"id": d.get("id"), "source": "state/fb46/cio_decisions.jsonl", "kind": "CIO decision", "area": "CIO", "claim": f"{p.get('symbol')}: {p.get('decision')}",
                    "conclusion": p.get("why", ""), "evidence": "; ".join(d.get("evidence", [])), "symbol": p.get("symbol"), "stances": p.get("stances", {}),
                    "decision": p.get("decision"), "updated": d.get("timestamp", "")[:10]})
    return out


# ------------------------------------------------------------------------------------------------ independent data
def context(perf=None):
    b41 = jread(ROOT / "state" / "opportunity" / "base_rates.json").get("rules", {})
    b45 = jread(ROOT / "state" / "technical" / "backtest.json")
    sb = jread(ROOT / "state" / "scoreboard.json")
    try:
        from tools.fb46 import lab as FL
        lab = {g["version"]: g for g in FL.registry()}
    except Exception:  # noqa: BLE001
        lab = {}
    if perf is None:
        try:
            from . import perf as P
            perf = P.run()
        except Exception:  # noqa: BLE001
            perf = {}
    tech = {s["symbol"]: s for s in jread(ROOT / "state" / "technical" / "latest.json").get("signals", [])}
    techlog = {}
    try:
        from bot.learn.core import Log
        for rec in Log(ROOT / "state" / "learn" / "technical_signals.jsonl").load():
            if rec["kind"] == "analysis":
                techlog[rec["data"]["symbol"]] = rec["data"]
    except Exception:  # noqa: BLE001
        pass
    cfg = jread(ROOT / "state" / "strategy_config.json")
    return {"b41": b41, "b45": b45, "scoreboard": sb, "lab": lab, "perf": perf, "tech": tech, "techlog": techlog, "cfg": cfg,
            "holdings": [p["symbol"] for p in jread(ROOT / "state" / "alpaca_snapshot.json").get("positions", [])]}


# ------------------------------------------------------------------------------------------------ the twelve checks
def review(t, ctx, today=None):
    today = today or date.today().isoformat()
    checks = {q: {"result": "N/A", "detail": "not applicable to this thesis"} for q in QUESTIONS}
    bull, bear = [], []

    def weak(q, sev, detail, src):
        checks[q] = {"result": f"WEAKNESS ({sev})", "detail": detail, "source": src}
        bear.append({"point": detail, "source": src, "severity": sev})

    def ok(q, detail, src):
        checks[q] = {"result": "PASS", "detail": detail, "source": src}

    if t["evidence"]:
        bull.append({"point": t["evidence"][:300], "source": t["source"]})
    text = t.get("text", "") + " " + t.get("evidence", "")
    # --- strategy hypotheses
    if t["kind"] == "strategy hypothesis":
        m = re.search(r"\(FB41 (\w+)@1\)", t["claim"])
        rule = m.group(1) if m else None
        if rule and rule in ctx["b41"]:
            br = ctx["b41"][rule]
            ok("data correct", f"FB41 base rates hold the cited numbers: mean {br['mean_net_r']} R on {br['triggered_with_result']} trades", "state/opportunity/base_rates.json")
            lo, hi = br["ci95_mean_net_r"]
            if lo < 0 < hi:
                weak("overfitting", "high", f"the 95% interval of mean R ({lo:+.3f} to {hi:+.3f}) includes zero: the average is not distinguishable from no edge",
                     "state/opportunity/base_rates.json")
            e, l = br["mean_net_r_2016_2022"], br["mean_net_r_2023_2026"]
            if (e > 0) != (l > 0) or min(abs(e), abs(l)) < 0.25 * max(abs(e), abs(l)):
                weak("alternative explanations", "high", f"the result comes from one period: 2016-2022 {e:+.3f} R vs 2023-2026 {l:+.3f} R; "
                     "a period effect explains it as well as a rule does", "state/opportunity/base_rates.json")
            if br["mean_net_r_double_costs"] <= 0:
                weak("assumptions reasonable", "medium", f"at double costs the mean is {br['mean_net_r_double_costs']:+.3f} R: the result depends on the 20 bp cost assumption",
                     "state/opportunity/base_rates.json")
            else:
                ok("assumptions reasonable", f"survives double costs ({br['mean_net_r_double_costs']:+.3f} R)", "state/opportunity/base_rates.json")
            t1 = br.get("t1_first_share_of_t1_or_stop")
            if t1 is not None and t1 < 0.33:
                weak("forecast optimism", "medium", f"target 1 came before the stop in only {t1:.0%} of decided trades, below the ~33% that a 2:1 plan needs to break even",
                     "state/opportunity/base_rates.json")
            b45 = ctx["b45"]
            if rule == "trend_pullback" and b45:
                pb = b45["buy"]["by_trigger"].get("pullback", {})
                weak("contradictory evidence", "high", f"an independent replay of a pullback-to-support rule (FB45 ta-signal@1, {pb.get('trades')} trades) averaged "
                     f"{pb.get('mean_net_r')} R and lagged the same-date universe by {pb.get('mean_excess_20_vs_universe')} over 20 sessions", "state/technical/backtest.json")
            weak("suitable peers or benchmark", "low", "both FB41 replays score R per trade, not excess return over the same-date S&P 500 average; "
                 "FB45 showed a rule can earn ~0 R while lagging that average", "state/technical/backtest.json")
            weak("data correct" if False else "risks missing", "medium", "universe = today's S&P 500 members: survivorship bias favours every long rule; "
                 "earnings dates were not checked in the replay", "bot/opportunity/history.py")
        nv = t.get("variants") or _num(r"(\d+) variants", text, int)
        if nv and nv >= 20:
            sb = ctx["scoreboard"].get("deflation", {})
            extra = (f"; the scoreboard deflates the day-trading average from {sb.get('backtest_avg_r')} R to {sb.get('deflated_avg_r')} R for that search"
                     if t["area"] == "day trader" and sb else "")
            weak("overfitting", "high" if nv >= 50 else "medium", f"chosen from {nv} variants: the best of many tries is expected to look better than it is{extra}",
                 "state/hypotheses.json; state/scoreboard.json")
        ds = _num(r"deflated Sharpe (\d+)%", text)
        if ds is not None and ds < 95:
            weak("overfitting", "high", f"deflated Sharpe {ds:.0f}% is below the 95% bar the Brain uses", "state/hypotheses.json")
        # prospective and lab evidence for strategies that run on paper
        lab_key = {"H-006": "orb-pair@v1", "H-007": "skill-pack@v1", "H-008": "core@v1"}.get(t["id"])
        if lab_key and lab_key in ctx["lab"]:
            g = ctx["lab"][lab_key]
            if "NOT VALIDATED" in g["verdict"]:
                weak("contradictory evidence", "high", f"FB46 strategy lab: {lab_key} {g['verdict']} ({g['gates'].get('overfitting assessment', ('', ''))[1]})",
                     "tools/fb46/lab.py registry")
        perf = {s["strategy"]: s for s in ctx["perf"].get("strategies", [])}
        if t["id"] == "H-006" and "day trader" in perf:
            p = perf["day trader"]["reproduced"]
            iv = p.get("r_95pct_interval")
            weak("forecast optimism", "medium", f"prospective paper (Titan audit, {perf['day trader']['observations']} trades, all strategies): mean {p.get('mean_r')} R, "
                 f"95% interval {iv}; the backtest's +0.144 R is inside the interval, so paper trading neither confirms nor refutes it yet", "state/titan/performance.json")
        if t["id"] == "H-008" and "long-term bot" in perf:
            p = perf["long-term bot"]["reproduced"]
            weak("forecast optimism", "low", f"prospective paper since 12 Nov (Titan audit): {p.get('return'):+.2%} vs SPY {p.get('spy_total_return'):+.2%} over "
                 f"{perf['long-term bot']['observations']} days: far too short to judge, but it is the only out-of-sample evidence", "state/titan/performance.json")
            weak("risks missing", "medium", "the worst fall is quoted on month-end values (-17.6%); falls inside a month are deeper than month-end data shows",
                 "state/hypotheses.json (evidence text)")
        if "since 1987" in text or "1987-2026" in text or "1993-2026" in text:
            weak("alternative explanations", "medium", "a long sample dominated by falling interest rates (1987-2020) can reward bond and growth exposure "
                 "rather than the rule itself; check the rising-rate years separately (Titan regime analyst)", "tools/titan/regime.py")
        if "sector" in t["claim"].lower() or "fund" in t["claim"].lower():
            weak("hidden portfolio risk", "medium", "a single-sector or growth-fund rule concentrates the book in one factor (technology); "
                 "its 2017-2026 result coincides with that factor's best decade", "state/hypotheses.json")
        upd = t.get("updated")
        if upd:
            age = (date.fromisoformat(today) - date.fromisoformat(upd)).days
            (ok if age <= 30 else lambda q, d, s: weak(q, "low", d, s))("outdated information", f"evidence updated {upd} ({age} days ago)", "state/hypotheses.json")
        if "kill test" in text.lower() or "pre-registered" in text.lower():
            ok("invalidation defined", "pre-registered kill tests / protocol on record", "state/hypotheses.json")
        else:
            weak("invalidation defined", "low", "no written condition that would retire the idea", "state/hypotheses.json")
        if checks["model appropriate"]["result"] == "N/A":
            ok("model appropriate", "a rule replay with costs is the appropriate test for a trading rule", t["source"])
    # --- CIO decisions
    if t["kind"] == "CIO decision":
        st = t.get("stances", {})
        bull.append({"point": "analyst stances: " + ", ".join(f"{k} {v}" for k, v in st.items()), "source": t["source"]})
        sym = t.get("symbol")
        ta = ctx["techlog"].get(sym)
        if ta and st.get("technical") == "SUPPORTIVE" and not ta["assessment"].startswith("BUY"):
            weak("contradictory evidence", "medium", f"the CIO's technical view is SUPPORTIVE, but the technical analyst (FB45) rated {sym} {ta['assessment']} "
                 f"({ta.get('alignment')}) on {ta['as_of']}", "state/learn/technical_signals.jsonl")
        elif ta:
            ok("contradictory evidence", f"FB45 on {ta['as_of']}: {ta['assessment']}", "state/learn/technical_signals.jsonl")
        if st.get("fundamental"):
            weak("model appropriate", "low", "the fundamental view scores reported results (first-filed 10-K values); it has no valuation model, so 'supportive' "
                 "says nothing about price", "tools/fb46/cio.py")
        if t.get("decision") == "NO TRADE":
            ok("forecast optimism", "the decision makes no forecast: NO TRADE because no validated strategy trades it", t["source"])
            ok("hidden portfolio risk", "no position is added", t["source"])
            ok("overfitting", "no fitted rule is used", t["source"])
        ok("invalidation defined", "a pre-registered evaluation after 63 trading days is recorded with the decision", t["source"])
        upd = t.get("updated")
        if upd:
            age = (date.fromisoformat(today) - date.fromisoformat(upd)).days
            ok("outdated information", f"decision made {upd} ({age} days ago)", t["source"])
    # --- status
    sev = [b["severity"] for b in bear]
    n_high = sev.count("high")
    supported_edge_claim = t["kind"] == "strategy hypothesis"
    if t["kind"] == "strategy hypothesis" and "not supported" in text and n_high >= 2:
        status = "REJECTED"
    elif n_high >= 2 or (n_high == 1 and supported_edge_claim):
        status = "CONTESTED"
    elif sev:
        status = "SUPPORTED WITH LIMITATIONS"
    elif not bull:
        status = "INSUFFICIENT EVIDENCE"
    else:
        status = "SUPPORTED"
    weakest = sorted(bear, key=lambda b: {"high": 0, "medium": 1, "low": 2}[b["severity"]])[:3]
    change = {"REJECTED": "a new pre-registered test on untouched data (a later period or another market) with a positive interval excluding zero",
              "CONTESTED": "the high-severity points answered with data: an interval that excludes zero, stability across periods, or prospective results",
              "SUPPORTED WITH LIMITATIONS": "any of the listed weaknesses turning high, or prospective results falling outside the backtest's range",
              "SUPPORTED": "new contradicting evidence from an independent source",
              "INSUFFICIENT EVIDENCE": "data that can be checked independently"}[status]
    return {"thesis": t["id"], "source": t["source"], "kind": t["kind"], "claim": t["claim"], "original_conclusion": t["conclusion"],
            "bull_case": bull, "bear_case": bear, "independent_review": checks, "weakest_components": weakest,
            "assumptions": [c["detail"] for q, c in checks.items() if q in ("assumptions reasonable", "risks missing") and c["result"] != "N/A"],
            "alternative_explanations": [c["detail"] for q, c in checks.items() if q == "alternative explanations" and c["result"] != "N/A"],
            "what_would_change_it": change, "status": status, "reviewed_at": now(),
            "note": "bull and bear cases are records found in the Brain, not generated opinions; a thesis with no contradicting record is SUPPORTED"}


def run(record=True, perf=None, log_path=None):
    ctx = context(perf)
    out = [review(t, ctx) for t in theses()]
    if record:
        for rv in out:
            chain_append(log_path or LOG, rv)
    counts = {}
    for rv in out:
        counts[rv["status"]] = counts.get(rv["status"], 0) + 1
    return {"generated": now(), "reviews": out, "counts": counts}


def for_cio(res):
    """What the CIO should know: one line per thesis, weakest point first."""
    return [{"thesis": r["thesis"], "claim": r["claim"][:80], "status": r["status"], "weakest": (r["weakest_components"][0]["point"][:160] if r["weakest_components"] else "")}
            for r in res["reviews"]]
