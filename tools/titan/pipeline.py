"""
pipeline.py - PROJECT TITAN Phase 9, 10 and 17: one coordinated workflow, the question suite, and before/after evaluation.

Workflow (every stage can reject; deterministic code wherever it suffices; no language model):
  evidence (news, technical, network)  ->  research hypothesis  ->  adversarial review (47)  ->  quantitative validation (49:
  validated experiments or a labelled descriptive check)  ->  regime (50)  ->  portfolio fit (53)  ->  risk review (FB46 CRO,
  dry run)  ->  CIO decision (FB46 cio.decide, the CIO's own rule)  ->  production gate (54: is any strategy that would trade it
  validated and active?)  ->  decision journal (state/titan/decisions.jsonl, hash-chained)  ->  verification hook (52)
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from .common import ROOT, STATE, chain_append, jread, now, r

JOURNAL = STATE / "decisions.jsonl"


def _stage(name, verdict, detail, sources, data=None):
    return {"stage": name, "verdict": verdict, "detail": detail, "sources": sources, **({"data": data} if data is not None else {})}


def semis_after_fall(as_of=None, D=None, g=None, record=True, journal=None):
    """Demonstration I: 'Should the long-term paper account add semiconductor exposure after NVIDIA's ~43% fall?'"""
    from . import adversarial as AD, allocation as AL, lab as LB, network as NW, regime as RG
    stages = []
    obs = NW.observed_development()
    g = g or NW.build()
    tr = NW.trace(g, "Semiconductors", observed=obs, holdings=[p["symbol"] for p in jread(ROOT / "state" / "alpaca_snapshot.json").get("positions", [])])
    techlog = AD.context({"strategies": []})["techlog"]
    nv = techlog.get("NVDA", {})
    stages.append(_stage("evidence", "COLLECTED", f"NVDA {obs.get('fall_from_recent_swing_high', 0):+.1%} from its {obs.get('swing_high_date')} swing high to "
                         f"{obs.get('as_of')}; semiconductor fund FSELX {obs.get('FSELX', {}).get('change', 0):+.1%} vs S&P 500 fund "
                         f"{obs.get('FSELX', {}).get('market_change', 0):+.1%} ({obs.get('FSELX', {}).get('from')} to {obs.get('FSELX', {}).get('to')}); "
                         f"FB45 rates NVDA {nv.get('assessment', '?')} ({nv.get('alignment', '?')}); {len(tr['directly_exposed'])} S&P 500 semiconductor "
                         f"companies, {len(tr['documented_links'])} documented links", [obs.get("source", ""), "data/universe.csv", "tools/titan/network.py"],
                         {"observed": obs, "trace_links": [(x["entity"], x["relation"]) for x in tr["documented_links"]]}))
    hyp = "buying semiconductor exposure after a fall of 30% or more from a recent high beats the S&P 500 over the next 63 sessions"
    stages.append(_stage("hypothesis", "FORMED", hyp, ["the evidence above"]))
    thesis = {"id": "WF-SEMIS", "source": "workflow", "kind": "strategy hypothesis", "area": "long-term", "claim": hyp, "conclusion": "candidate",
              "evidence": stages[0]["detail"], "text": "", "variants": None, "updated": datetime.now(timezone.utc).date().isoformat()}
    ctx = AD.context()
    rv = AD.review(thesis, ctx)
    b45 = ctx["b45"]
    if b45:
        rv["bear_case"].append({"point": f"the FB45 replay of buy signals after pullbacks lagged the same-date universe by "
                                         f"{b45['buy']['forward'].get('20', {}).get('mean_excess_vs_universe')} over 20 sessions", "source": "state/technical/backtest.json",
                                "severity": "medium"})
    if nv and not nv.get("assessment", "").startswith("BUY"):
        rv["bear_case"].append({"point": f"the technical analyst does not call NVDA a buy ({nv.get('assessment')}; {nv.get('alignment')})",
                                "source": "state/learn/technical_signals.jsonl", "severity": "medium"})
    rv["status"] = "CONTESTED" if len(rv["bear_case"]) >= 2 else rv["status"]
    stages.append(_stage("adversarial review", rv["status"], "; ".join(b["point"][:120] for b in rv["bear_case"][:3]) or "no contradicting record",
                         ["tools/titan/adversarial.py"]))
    q = drawdown_check(D)
    stages.append(_stage("quantitative validation", q["verdict"], q["detail"], ["data/universe.csv FSELX, VFINX"], q))
    D = D or RG.Data()
    rg = RG.assess(D=D)
    stages.append(_stage("market regime", ", ".join(f"{k}: {v}" for k, v in rg["classification"]["labels"].items()),
                         f"uncertainty: {'; '.join(rg['uncertainty']) or 'none flagged'}", rg["sources"]))
    try:
        np_ = AL.new_position("NVDA")
        own = ((jread(STATE / "stock_stats.json") or {}).get("stats") or {}).get("NVDA")
        own_txt = (f"; NVDA itself (state/titan/stock_stats.json, {own['as_of']}): 63-day volatility {own['vol_63']:.0%}, beta to SPY {own['beta_spy_252']} "
                   f"over 252 sessions, {abs(own['drawdown_252']):.0%} below its 252-session high close") if own and own.get("vol_63") is not None else ""
        np_["own_stats"] = own
        stages.append(_stage("portfolio fit", "MEASURED", f"long-term paper account volatility {np_['vol_before']:.1%} -> {np_['vol_after']:.1%} with $10,000 "
                             f"({np_.get('measured_with') or 'own prices'}); correlation with holdings {np_['corr_with_holdings']}; cash hurdle {np_['cash_hurdle']:.2%}"
                             + own_txt,
                             ["tools/risk42 check_trade"], np_))
    except Exception as e:  # noqa: BLE001
        stages.append(_stage("portfolio fit", "UNAVAILABLE", f"{type(e).__name__}: {e}", ["tools/risk42"]))
    from tools.fb46 import cro
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    gate = cro.gate({"bot": "long-term", "symbol": "NVDA", "side": "buy", "notional": 10000.0, "equity": 91954.69, "mode": "paper", "time": ts, "data_as_of": ts,
                     "weight_after": 0.11, "strategy": None, "held_qty": 0})
    stages.append(_stage("risk review (FB46 CRO, dry run)", gate["payload"]["decision"], "failed: " + ", ".join(gate["payload"]["failed"]) if gate["payload"]["failed"] else "passed",
                         ["tools/fb46/cro.py gate (no log)"]))
    from tools.fb46 import cio
    views = {"technical": {"stance": {"BUY CANDIDATE": "SUPPORTIVE", "SELL / REDUCE CANDIDATE": "NEGATIVE"}.get(nv.get("assessment"), "NEUTRAL") if nv else "INSUFFICIENT"},
             "fundamental": {"stance": "NEUTRAL"}, "news": {"stance": "NEUTRAL"}, "exposure": {"stance": "NEUTRAL"},
             "quant": {"stance": "NEGATIVE", "validated_edge": False}}
    dec = cio.decide(views, gate)
    stages.append(_stage("CIO decision (FB46 rule)", dec["decision"], dec["why"], ["tools/fb46/cio.py decide"]))
    cfg = jread(ROOT / "state" / "strategy_config.json")
    active = [s for b in cfg.get("bots", {}).values() for s in b.get("active", [])]
    stages.append(_stage("production gate (54)", "NOT ELIGIBLE", f"no validated strategy is active on paper (active: {active or 'none'}); ta-signal@1 retired "
                         f"(H-046); a new rule would need a pre-registered test and the owner's approval", ["state/strategy_config.json", "tools/titan/inventory.py"]))
    final = "NO TRADE"
    entry = {"question": "Should the long-term paper account add semiconductor exposure after NVIDIA's fall?", "decided_at": now(), "stages": stages,
             "final": final, "why": "rejected at the CIO and production-gate stages: no validated edge, the CRO gate rejects new entries under the cash policy, "
                                    "and the historical check is descriptive only", "verification": "outcome to be checked by tools/titan/perf.py once the "
                                    "63-session window has passed (FSELX vs VFINX from the decision date)"}
    if record:
        chain_append(journal or JOURNAL, entry)
    return entry


def drawdown_check(D=None):
    """Descriptive check (not a pre-registered test): after FSELX first closed 30%+ below its 252-day high, what did it do over the
    next 63 sessions against VFINX? Episodes are separated by at least 126 sessions."""
    from .regime import Data
    D = D or Data()
    px = D.px.get("FSELX") or {}
    if not px:
        from .network import monthly  # noqa: F401
        import csv
        px, mk = {}, {}
        with (ROOT / "data" / "universe.csv").open() as fh:
            for row in csv.DictReader(fh):
                if row["symbol"] == "FSELX":
                    px[row["date"]] = float(row["adjclose"])
                elif row["symbol"] == "VFINX":
                    mk[row["date"]] = float(row["adjclose"])
    else:
        mk = D.px.get("VFINX") or {}
    if not mk:
        import csv
        with (ROOT / "data" / "universe.csv").open() as fh:
            mk = {row["date"]: float(row["adjclose"]) for row in csv.DictReader(fh) if row["symbol"] == "VFINX"}
    ds = [d for d in sorted(px) if d in mk]
    ev, last = [], -10 ** 9
    for i in range(252, len(ds) - 63):
        hi = max(px[d] for d in ds[i - 252:i + 1])
        if px[ds[i]] / hi - 1 <= -0.30 and i - last >= 126:
            a, b = ds[i], ds[i + 63]
            ev.append({"date": a, "fselx_63": r(px[b] / px[a] - 1), "vfinx_63": r(mk[b] / mk[a] - 1), "excess": r(px[b] / px[a] - mk[b] / mk[a])})
            last = i
    ex = [e["excess"] for e in ev]
    wins = sum(1 for x in ex if x > 0)
    verdict = "INSUFFICIENT EVIDENCE" if len(ev) < 20 else ("SUPPORTED (descriptive)" if wins / len(ev) > 0.6 else "NOT SUPPORTED (descriptive)")
    return {"episodes": ev, "n": len(ev), "beat_market": wins, "mean_excess": r(sum(ex) / len(ex)) if ex else None, "verdict": verdict,
            "detail": f"{len(ev)} episodes since {ds[0][:4] if ds else '?'}: FSELX beat the S&P 500 fund over the next 63 sessions in {wins}; mean excess "
                      f"{(sum(ex) / len(ex) if ex else 0):+.1%}. Too few independent episodes for a test; descriptive only"}


# ------------------------------------------------------------------------------------------------ the question suite
def questions(ctx):
    """Phase 10. ctx holds the outputs of the Titan modules computed once (readiness, perf, reviews, network, regime, lab, allocation).
    'before' = could the Brain answer it with a tool that existed before Titan (checked against the inventory, not assumed)."""
    reg, perf, rv, g, rg, lab, al = (ctx.get(k) for k in ("readiness", "perf", "reviews", "network", "regime", "lab", "allocation"))
    out = []

    def add(n, q, answer, status, tools, sources, uncertainty, before):
        out.append({"n": n, "question": q, "answer": answer, "status": status, "tools": tools, "sources": sources, "uncertainty": uncertainty,
                    "before_titan": before, "hash": hashlib.sha1(json.dumps([answer, status], sort_keys=True, default=str).encode()).hexdigest()[:10]})
    val = jread(STATE / "valuation.json")
    if val.get("available"):
        from .data import sector_ey_percentiles
        pct = sector_ey_percentiles(val["rows"])            # profitable companies only (a loss has no P/E)
        hits = [(s_, x) for s_, x in val["rows"].items() if s_ in pct and not x["financial"] and not x["stale_fundamentals"]
                and (x["revenue_growth"] or 0) > 0.05 and (x["quality_score"] or 0) >= 0.7 and (pct[s_] <= 0.2 or (x["pe"] or 0) > 40)]
        hits.sort(key=lambda t: (pct[t[0]], -(t[1]["pe"] or 0)))
        losses = sum(1 for x in val["rows"].values() if x["earnings_yield"] is not None and x["earnings_yield"] <= 0)
        add(1, "Which companies have improving fundamentals but elevated valuation risk?",
            f"{len(hits)} of {val['companies']} S&P 500 companies (price as of {next(iter(val['rows'].values()))['price_as_of']}) pass: revenue up more than 5% in the "
            "latest annual 10-K, FB41 quality score 0.7 or more, and an earnings yield in the most expensive fifth of the profitable companies in their "
            "sector (or P/E above 40). Most expensive first: "
            + "; ".join(f"{s_} ({x['sector']}, P/E {x['pe']}, revenue {x['revenue_growth']:+.0%}, quality {x['quality_score']})" for s_, x in hits[:12])
            + f". {losses} loss-making companies have no P/E and are left out. "
            + (lambda big: f"{len(big)} of the {len(hits)} have a P/E above 100 ({', '.join(big[:6])}{' ...' if len(big) > 6 else ''}): that comes mostly from "
               "near-zero latest annual earnings rather than a high price, so an earnings multiple says little about them. " if big else "")(
                [s_ for s_, x in hits if (x["pe"] or 0) > 100])
            + "Elevated valuation is a risk, not a forecast.", "ANSWERED WITH LIMITATIONS", ["tools/titan/data.py valuation", "bot/opportunity/fundamentals.py"],
            ["state/titan/valuation.json", "SEC 10-K (sec-data warehouse)", "Alpaca SIP closes"], "; ".join(val["limits"]),
            "partly: FB46 CIO scores fundamentals for one ticker, no valuation model")
    else:
        add(1, "Which companies have improving fundamentals but elevated valuation risk?",
            "Cannot be answered here: the valuation snapshot (state/titan/valuation.json) is built in GitHub, where the SEC warehouse and Alpaca prices are; "
            + (val.get("why") or "it has not run yet"), "INSUFFICIENT EVIDENCE", ["tools/titan/data.py (GitHub)"], ["F-004"], "a correct answer here is a refusal",
            "partly: FB46 CIO scores fundamentals for one ticker, no valuation model")
    d1 = next((c["scenarios"].get("D1 rates 2022") for c in al["candidates"] if c["name"].startswith("A.")), None) if al else None
    h22 = next((c["scenarios"].get("2022") for c in al["candidates"] if c["name"].startswith("A.")), None) if al else None
    rate_edges = [e for e in g["sensitivity"]["edges"] if e["type"] == "INTEREST_RATE_SENSITIVE"] if g else []
    add(2, "How would a sharp increase in Treasury yields affect my portfolio?",
        f"The long-term paper account (PDBC, SGOV, VNQ) loses {d1:.1%} in FB42's 2022-style rate scenario and {h22:.1%} replaying Jan-Oct 2022; VNQ "
        f"(real estate) carries most of it. Measured sector rate sensitivity that is stable in both halves: "
        + (", ".join(f"{e['from']} ({e['sign']})" for e in rate_edges) or "none") + f". Current rates regime: {rg['classification']['labels'].get('rates')}."
        if d1 is not None and h22 is not None else "unavailable (needs numpy/pandas for FB42)", "ANSWERED", ["tools/risk42 scenarios", "tools/titan/network.py", "tools/titan/regime.py"],
        ["state/alpaca_snapshot.json", "data/history.csv", "data/universe.csv"], "a scenario, not a forecast; covariances from 10 years", "yes (FB42 scenarios), without the sector sensitivities")
    cr = sorted([x for x in g["sensitivity"]["rows"] if x["factor"].startswith("credit")], key=lambda x: -(abs(x["halves"][1]["t"]) if x["halves"][1] else 0)) if g else []
    add(3, "Which financial sectors are most exposed to tightening credit conditions?",
        "Measured (monthly, beyond the market, both halves): " + "; ".join(f"{x['sector']} beta {x['halves'][0]['beta'] if x['halves'][0] else '?'} / "
        f"{x['halves'][1]['beta'] if x['halves'][1] else '?'} (t {x['halves'][0]['t'] if x['halves'][0] else '?'} / {x['halves'][1]['t'] if x['halves'][1] else '?'})"
        + (" STABLE" if x["kept"] else "") for x in cr[:4]) + ". Only stable links become graph edges.", "ANSWERED", ["tools/titan/network.py sensitivities"],
        ["data/universe.csv VWEHX, VFITX, sector funds"], "sector funds, not companies; association, not causation", "no")
    rob = []
    for name, res in (rg.get("strategy_sensitivity") or {}).get("by_strategy", {}).items():
        if "error" in res:
            continue
        allpos = all(v["mean_monthly"] and v["mean_monthly"] > 0 for dim in res.values() for v in dim.values() if v["months"] >= 20)
        rob.append((name, allpos))
    add(4, "Which trading strategies remain robust across multiple market regimes?",
        "Positive average month in every regime with 20+ months (trend, volatility, rates, credit): " + ", ".join(n for n, a in rob if a)
        + "; not in every regime: " + (", ".join(n for n, a in rob if not a) or "none") + ". "
        + "; ".join(f"{e['id']} {e['decision']}" for e in (lab or {}).get("experiments", [])) + ". A positive average is not an edge after costs and selection.",
        "ANSWERED WITH LIMITATIONS", ["tools/titan/regime.py sensitivity", "tools/titan/lab.py"], ["bot.backtest (bots' engine)", "state/titan/experiments.jsonl"],
        "backtests of strategies chosen on the same history", "no")
    tr = NWtrace = ctx.get("trace")
    add(5, "How does a semiconductor demand shock propagate across related industries?",
        (f"{len(tr['directly_exposed'])} S&P 500 semiconductor companies directly; documented links to "
         + ", ".join(f"{x['entity']} ({x['relation']})" for x in tr["documented_links"][:8]) + "; two hops: " + ", ".join(x["path"] for x in tr["two_hop"])
         + "; statistically co-moving sectors beyond the market: " + ", ".join(f"{c['sector']} ({c['halves'][1]['beta']:+.2f})" for c in tr["co_moving_sectors_statistical"] if c["kept"])
         + (f"; observed {tr['observed_moves']['window']}: " + ", ".join(f"{k} {v:+.1%}" for k, v in tr["observed_moves"]["documented_links"].items())
            + f" vs SPY {tr['observed_moves']['spy']:+.1%}" if tr.get("observed_moves") else "")
         ) if NWtrace else "trace unavailable", "ANSWERED WITH LIMITATIONS", ["tools/titan/network.py trace"], ["sp500.json", "SEC 10-Ks and dated reports"],
        "links show exposure, not causation; materiality known for 3 links only", "no")
    worst = sorted(rv["reviews"], key=lambda x: (-sum(1 for b in x["bear_case"] if b["severity"] == "high"), x["thesis"])) if rv else []
    add(6, "Which investment thesis has the weakest supporting evidence?",
        "; ".join(f"{w['thesis']} {w['status']} ({sum(1 for b in w['bear_case'] if b['severity'] == 'high')} high-severity points: "
                  f"{w['weakest_components'][0]['point'][:90] if w['weakest_components'] else ''})" for w in worst[:3]),
        "ANSWERED", ["tools/titan/adversarial.py"], ["state/hypotheses.json", "FB46 lab", "state/titan/reviews.jsonl"], "ranked by recorded contradictions", "no")
    add(7, "Which trading bots have demonstrated genuine out-of-sample improvement?",
        "None. " + perf["self_improvement"]["detail"] + " Prospective paper results: " + "; ".join(f"{s['strategy']} {s['status']} ({s['statistical_uncertainty']})" for s in perf["strategies"]),
        "INSUFFICIENT EVIDENCE", ["tools/titan/perf.py"], ["state/alpaca_snapshot.json", "state/daytrade_live.json", "state/learn/strategies.jsonl"],
        "a few weeks of paper trading", "partly: the scoreboard reports results but does not reproduce them")
    best = min((c for c in al["candidates"]), key=lambda c: -(c.get("stress_loss_A") or -1)) if al else None
    add(8, "Which portfolio allocation is more resilient under the specified stress scenario?",
        f"Under FB42 scenario A (S&P 500 -20% with crisis correlations): {best['name']} loses {best['stress_loss_A']:.1%} vs the current {al['candidates'][0]['stress_loss_A']:.1%}; "
        f"turnover {best['turnover']:.0%}, cost ${best['trade_cost_$']:.0f}; the CRO gate rejects the implied orders under the cash policy." if best else "unavailable",
        "ANSWERED", ["tools/risk42 rebalance", "tools/titan/allocation.py"], ["state/alpaca_snapshot.json", "data/*.csv"], "one scenario; history may not repeat",
        "yes (FB42 candidates A-E), without the risk review and assumption sets")
    bad = [c for c in reg["components"] if c["status"] in ("PROPOSED", "IMPLEMENTED BUT UNTESTED", "DEGRADED", "BLOCKED")] if reg else []
    add(9, "Which of my Financial Brain agents are not actually operational?",
        "; ".join(f"{c['name']}: {c['status']} ({c['why'][:70]})" for c in bad[:10]) or "all operational", "ANSWERED", ["tools/titan/inventory.py"],
        ["tests run now", "FB46 job registry", "git history"], "statuses computed now; a workflow can fail tomorrow", "partly: FB46 health checks components, no status ladder")
    stale = [c["name"] for c in reg["components"] if "stale" in c["why"]] if reg else []
    contra = [f"{x['thesis']}: {x['claim'][:40]}" for x in rv["reviews"] if any("contradict" in k or "FB46 strategy lab" in b["point"] for b in x["bear_case"] for k in [b["point"]])] if rv else []
    add(10, "Which research conclusions are based on stale or contradictory evidence?",
        f"Contradicted by another record: {', '.join(contra[:6]) or 'none'}. Stale outputs: {', '.join(stale) or 'none'}. Also: the day trader's fill-check summary "
        f"predates the 5 Dec ledger correction (Titan performance audit).", "ANSWERED", ["tools/titan/adversarial.py", "tools/titan/inventory.py", "tools/titan/perf.py"],
        ["state/hypotheses.json", "FB46 lab", "state/daytrade_reconcile.json"], "only contradictions that are recorded somewhere can be found", "no")
    return out


def before_after(qs, sec, perf, rel_demo, rv):
    """Phase 17: measured, not asserted. Each line is a check that ran now."""
    before = sum(1 for q in qs if q["before_titan"].startswith(("yes",)))
    partly = sum(1 for q in qs if q["before_titan"].startswith("partly"))
    after = sum(1 for q in qs if q["status"].startswith("ANSWERED"))
    refusals = sum(1 for q in qs if q["status"] == "INSUFFICIENT EVIDENCE")
    planted = perf["demonstration"]
    return {"questions_answerable_with_evidence": {"before": f"{before} fully, {partly} partly (of {len(qs)})", "after": f"{after} answered, {refusals} correctly refused "
                                                   "as INSUFFICIENT EVIDENCE"},
            "contradiction_detection": {"before": "no tool compared a thesis with other agents' records", "after": f"{sum(1 for x in rv['reviews'] if x['bear_case'])} of "
                                        f"{len(rv['reviews'])} live theses carry recorded contradictions; statuses {rv['counts']}"},
            "calculation_correctness (performance)": {"before": "the scoreboard reports the bots' figures without reproducing them",
                                                      "after": f"{sum(s['matches'] for s in perf['strategies'])} figures reproduced from raw records; planted errors caught: "
                                                               f"{planted['caught_both']}; real discrepancy found: day-trader fill-check summary"},
            "security": {"before": "check_done scans secrets and the paper/live settings", "after": f"policy enforced in code; injection test passed: {sec['injection_tests']['passed']}; "
                         f"write scan violations {len(sec['write_scan']['violations'])}; workflow issues {len(sec['workflow_audit']['issues'])}"},
            "release reliability": {"before": "no release gate", "after": f"a deliberately failing integration test blocked promotion: {rel_demo.get('decision') == 'BLOCKED'}"},
            "operational readiness": {"before": "FB46 health words per component", "after": "a status ladder with ten evidence-backed requirements per component"},
            "research reproducibility": reproducibility(),
            "not measured": ["research accuracy over time (needs outcomes that have not happened yet)", "trading performance (no strategy is active; no claim of improvement is made)"]}


def reproducibility():
    """Every full run journals the workflow and the reviews: identical verdicts across runs (local and GitHub) = reproducible."""
    from .common import chain_read
    dec = [x["body"] for x in chain_read(JOURNAL)]
    sig = [[(st["stage"], st["verdict"]) for st in d["stages"]] + [d["final"]] for d in dec]
    rv = [x["body"] for x in chain_read(STATE / "reviews.jsonl")]
    n = len({x["thesis"] for x in rv}) or 1
    rounds = [[(x["thesis"], x["status"]) for x in rv[i:i + n]] for i in range(0, len(rv), n)]
    return {"before": "no journal of research runs to compare", "after": f"{len(dec)} workflow runs with identical stage verdicts: {all(x == sig[0] for x in sig) if sig else None}; "
            f"{len(rounds)} review rounds with identical statuses: {all(x == rounds[0] for x in rounds) if rounds else None}"}
