"""Part B: the one registered evaluation of the volatility-premium research, plus its write-up inputs.

  run()   1. measures the implied-vs-realised gap over history (history.measure)
          2. crash tests first: every variant, three skew assumptions, and the naked-put illustrations, in 2008, 2020,
             2022 and five smaller shocks (crashtest.crash_table)
          3. registers ONE protocol (family "volpremium", 3 variants) in state/evidence/registry.jsonl and runs the
             evidence engine on the pre-chosen variant V2 against SPY, with BIL as cash, from the first BIL day to
             2025-11-28; the holdout look is written to the learning journal's holdout register
          4. writes state/volsurface/premium.json (no raw feed data: only derived numbers from the repo's own files)
A second run() refuses (the protocol has its result): a rerun is a new protocol and a new trial.

Fail closed: the overfitting audit (tools/loop/overfit.py, PR 68) is not on main yet. Until it is, nothing from this
family can be called a candidate, whatever the evidence engine says.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from . import crashtest as C
from . import history as Hh

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "volsurface" / "premium.json"
FAMILY = "volpremium"
PRIMARY = "V2 implied high vs HAR"
EVAL_START = "2007-06-01"


def spec(har: dict, cut: float) -> dict:
    from tools.evidence import bar
    return {
        "hypothesis": "Selling 1-month S&P 500 put spreads (short 95%, long 90%, max loss 1% of equity) only when the VIX "
                      "is above a HAR forecast of the next month's realised vol by more than the 1990-2020 median "
                      "earns more per unit of risk than SPY, after costs, with crashes included.",
        "bot": "long-term",
        "benchmark": "SPY buy and hold, total return (adjusted closes), same days",
        "metric": "daily net returns of cash (BIL) plus the spread overlay; Sharpe over BIL; deflated Sharpe at the "
                  "family and repository-wide trial counts",
        "criteria": bar.default_criteria("long-term"),
        "data": ["data/loop/prices.csv"],
        "cost_assumption": f"{C.COST_BPS:g} bp of the index per option leg at entry (about $0.03 on a $600 SPY option), "
                           "re-priced at 0x, 2x, 3x; settlement at intrinsic, no exit cost",
        "trial_family": {"name": FAMILY, "trials": 3},
        "known_biases": [
            "option prices are MODELLED from the VIX with an assumed skew (ATM 0.87 x VIX, slope 4.4), not market quotes; "
            "real crash-time quotes were wider and the skew steeper",
            "the VIX gap over 1990-2025 was measured (descriptive statistics, holdout years included) at 14 Dec 2026 "
            "02:35 UTC, before this protocol was registered; the rules and variants were chosen before that run and "
            "were not changed after it",
            "the 2007-2025 history has been studied by earlier tests in this repository and in the published "
            "variance-premium literature (Carr and Wu 2009; Bollerslev, Tauchen and Zhou 2009)",
            "SPX index options are European and cash-settled; the paper accounts could only trade SPY/QQQ options "
            "(American, physically settled, early assignment risk on the short leg)",
        ],
        "risk_review_facts": {"symbols": ["SPY options (modelled on ^GSPC)"], "min_symbols": 1,
                              "allowed_universe": ["none: options are outside the locked risk layer (long only, no leverage)"],
                              "selection": "fixed rules, no parameter search", "selected_through": bar.DEV_END,
                              "overlap_note": "research only; no paper order; options are not enabled for either bot"},
        "rules": {"short_strike": C.SHORT_K, "long_strike": C.LONG_K, "calendar_days": C.CAL_DAYS, "every_trading_days": C.EVERY,
                  "risk_per_trade": C.RISK, "iv_model": {"atm_ratio": C.ATM_RATIO, "skew": C.SKEW},
                  "har_beta": har["beta"], "har_fit_end": har["fit_end"], "spread_cut": cut,
                  "variants": ["V1 always", "V2 implied high vs HAR (primary)", "V3 V2 and VIX <= VIX3M"]},
        "windows": {"start": EVAL_START, "selection_to": bar.DEV_END, "validation_to": bar.VAL_END,
                    "holdout": ["2023-01-01", Hh.HOLDOUT_END], "replay_only_after": Hh.HOLDOUT_END},
        "source": "ticket 16 (owner brief, 14 Dec 2026): IV surface and volatility premium research",
    }


SOURCES_FILE = ROOT / "data" / "volsurface" / "sources.json"   # cited pages (read, never fetched by the code)
SOURCES = json.loads(SOURCES_FILE.read_text()) if SOURCES_FILE.exists() else {}


def _month_end(rows):
    out = {}
    for r in rows:
        out[r["date"][:7]] = r
    return list(out.values())


def _curve(rets):
    eq, out = 1.0, {}
    for d in sorted(rets):
        eq *= 1 + rets[d]
        out[d[:7]] = (d, round(eq, 5))
    return list(out.values())


def _clean(o):
    if isinstance(o, float):
        return round(o, 6)
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    return o


def run(registry_path=None, holdout_path=None, out: Path = OUT, write: bool = True) -> dict:
    from tools.evidence import engine as EV, registry as R
    registry_path = Path(registry_path or R.REGISTRY)
    I = C.inputs()
    P = Hh.panel(Hh.load())
    meas = Hh.measure(P, I["har"]["beta"], I["cut"])
    # QQQ against VXN when the file exists
    px = Hh.load()
    qqq = None
    if px.get("^VXN"):
        Pq = Hh.panel(px, index="QQQ", ivol="^VXN")
        hq = Hh.fit_har(Pq["dates"], Pq["feats"], Pq["rv_fwd"])
        mq = Hh.measure(Pq, hq["beta"], None)
        qqq = {"har": hq, "windows": mq["windows"], "crashes": mq["crashes"], "first": Pq["dates"][0]}
    # 1. crash tests first
    ct = C.crash_table(I, "1990-03-01", skews=(C.SKEW * 0.5, C.SKEW, C.SKEW * 1.5))
    full = {}
    for (name, sk, nk), r in ct["runs"].items():
        label = name if sk == C.SKEW else f"{name}, skew x{sk / C.SKEW:.1f}"
        full[label] = {w: C.stats(r["returns"], a, b) for w, (a, b) in Hh.WINDOWS.items()}
        full[label]["1990-2025"] = C.stats(r["returns"], "1990", Hh.HOLDOUT_END)
        full[label]["kill_switch_events"] = len(r["kills"])
        full[label]["trades"] = len(r["trades"])
        full[label]["worst_trades"] = [{"entry": t["entry_date"], "pnl_pct_equity": round(t["pnl"], 4)}
                                       for t in sorted(r["trades"], key=lambda t: t["pnl"])[:5]]
    # 2. the registered evaluation
    runs = {n: C.simulate(I["dates"], I["spx"], I["vix"], I["cash"], a, start=EVAL_START, end=Hh.HOLDOUT_END)
            for n, a in I["variants"].items()}
    spy = I["spy"]
    sd = sorted(spy)
    bench = {sd[i]: spy[sd[i]] / spy[sd[i - 1]] - 1 for i in range(1, len(sd))}
    bil = I["bil"]
    bd = sorted(bil)
    rf = {bd[i]: bil[bd[i]] / bil[bd[i - 1]] - 1 for i in range(1, len(bd))}
    prim = runs[PRIMARY]
    days = [d for d in sorted(prim["returns"]) if d in bench and d in rf]
    strat = {d: prim["returns"][d] for d in days}
    costs = {d: prim["costs"][d] for d in days}
    variants = {n: {d: r["returns"][d] for d in days} for n, r in runs.items()}
    vix = {d: v for d, v in zip(I["dates"], I["vix"]) if d in strat}
    proto = R.register(spec(I["har"], I["cut"]), registry_path)
    ev = EV.run(proto["protocol_id"], strat, {d: bench[d] for d in days}, registry_path=registry_path, costs=costs,
                risk_free={d: rf[d] for d in days}, variants=variants, vix=vix)
    problems = []
    try:
        from bot.learn import core as LC, evaluate as LE
        H = LC.Log(holdout_path or (ROOT / "state" / "learn" / "holdout.jsonl"))
        LE.touch_holdout(H, "data/loop/prices.csv (^GSPC, ^VIX, ^VIX3M, SPY, BIL)", ("2023-01-01", Hh.HOLDOUT_END),
                         FAMILY, f"{FAMILY}@v1", f"volatility premium: one evaluation of protocol {proto['protocol_id']} "
                         "(the gap statistics had been printed once before registration; see known_biases)")
    except Exception as e:  # noqa: BLE001 - reported, not hidden
        problems.append(f"holdout register not written: {e}")
    try:
        import tools.loop.overfit  # noqa: F401
        overfit = "present: run python -m tools.loop.overfit on this family before any review"
    except ImportError:
        overfit = "absent (PR 68 not merged): fail closed, nothing in this family is a candidate"
    verdict = ev["verdict"]
    status = "not a candidate" if verdict != "pass" or "absent" in overfit else "candidate for Claude 3 and Auditor review"
    res = {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "protocol_id": proto["protocol_id"], "verdict": verdict, "status": status, "reasons": ev["reasons"][:12],
        "overfit_audit": overfit, "problems": problems,
        "har": I["har"], "spread_cut": I["cut"],
        "gap": {k: meas[k] for k in ("windows", "by_vix", "by_spread", "crashes", "worst", "by_year")},
        "qqq_vxn": qqq,
        "crash_tests": ct["windows"], "full_period": full,
        "evaluation": {"strategy": ev["strategy"], "benchmark": ev["benchmark"],
                       "excess": {k: v for k, v in ev["excess"].items() if k != "sharpe_diff_interval"},
                       "deflated_sharpe": ev["deflated_sharpe"], "split": ev["split"],
                       "cost_sensitivity": ev["cost_sensitivity"], "pbo": ev["pbo"],
                       "calendar_years": ev["calendar_years"], "trial_counts": ev.get("trial_counts"),
                       "missing": ev["missing"]},
        "variants_eval": {n: C.stats(r["returns"], EVAL_START, Hh.HOLDOUT_END) for n, r in runs.items()},
        "series": _month_end(meas["series"]),
        "curves": {(name if sk == C.SKEW else None): _curve(r["returns"]) for (name, sk, nk), r in ct["runs"].items()
                   if sk == C.SKEW},
        "sources": SOURCES,
        "overlay_only": overlay_only(I),
    }
    res = _clean(res)
    if write:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=1, sort_keys=False, default=str) + "\n")
    return res


def overlay_only(I=None) -> dict:
    """The options overlay alone (cash earns nothing), 1990 to Nov 2025 and by window: what selling the premium added."""
    I = I or C.inputs()
    zero = [0.0] * len(I["dates"])
    out = {}
    for n, a in I["variants"].items():
        r = C.simulate(I["dates"], I["spx"], I["vix"], zero, a, start="1990-03-01", end=Hh.HOLDOUT_END)
        out[n] = {"1990-2025": C.stats(r["returns"])} | {w: C.stats(r["returns"], a_, b_) for w, (a_, b_) in Hh.WINDOWS.items()}
    return _clean(out)


def add_qqq(path: Path = OUT) -> dict:
    """QQQ against ^VXN, descriptive only and outside the registered protocol (the VXN file arrived after it ran):
    the same gap statistics, with QQQ's own HAR fit to 2020."""
    r = load(path)
    px = Hh.load()
    if not px.get("^VXN"):
        return r
    Pq = Hh.panel(px, index="QQQ", ivol="^VXN")
    hq = Hh.fit_har(Pq["dates"], Pq["feats"], Pq["rv_fwd"])
    mq = Hh.measure(Pq, hq["beta"], Hh.fit_spread_cut(Pq, hq["beta"]))
    r["qqq_vxn"] = _clean({"har": hq, "windows": mq["windows"], "crashes": mq["crashes"], "by_spread": mq["by_spread"],
                           "first": Pq["dates"][0], "added": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                           "note": "descriptive, not part of the registered protocol"})
    path.write_text(json.dumps(r, indent=1, default=str) + "\n")
    return r


def load(path: Path = OUT):
    return json.loads(path.read_text()) if path.exists() else None
