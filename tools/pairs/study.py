"""The pairs-trading study, end to end, through the repository's evidence pipeline. Research only; places no orders.

  1. memory check (tools/loop/memory.py) against every earlier experiment; intraday pairs (H-039) is dead, this is
     the daily, cointegration-screened, multi-day version, and the reason it is different is logged before the test
  2. build screen (screen.build_screen): Engle-Granger + Johansen on START..DEV_END (2020-12-31) only
  3. scheduled re-test (screen.retest): every quarter end, Engle-Granger on the last 504 days; retire / re-admit
  4. two universe rules, each a registered protocol in the trial family "pairs:cointegration":
       "build"   = build-qualified pairs, while the re-test keeps them  (pair choice in-sample for 2007-2020 only)
       "rolling" = every candidate pair, whenever the re-test admits it (point in time in every year)
     each declares trials = candidate pairs x grid points: EVERY PAIR TRIED IS A TRIAL, qualified or not
  5. per protocol: the 12-point grid (backtest.GRID) on the whole window; parameters chosen only by a yearly
     expanding walk-forward to DEV_END (best smoothed Sharpe over BIL, tools/loop/surface.py), frozen after; the
     stitched track is evaluated ONCE by tools.evidence.run (deflated Sharpe at the family and repository-wide trial
     counts, PBO over the grid, bootstrap, regimes, cost multiples, the independent risk review)
  6. the holdout look goes to state/learn/holdout.jsonl; the result to the loop's experiment log and the ledger
     (dead or testing, never alive); Dec 2025 onward is replayed with the frozen parameters and reported only

  python -m tools.pairs run          the whole study (writes state/pairs/, the note, the registries)
  python -m tools.pairs status       the last result
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from tools import evidence as EV
from tools.evidence import bar
from tools.loop import memory as M, surface as SF

from . import backtest as BT, costs as CO, data as PD, screen as S, universe as U

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "pairs"
RESULTS = STATE / "results.json"
FAMILY = "pairs:cointegration"
FIRST_WF_YEAR = 2011                 # the first year with two full years of pair data behind the choice
SWITCH_BPS = 5.0                     # cost of moving the book between parameter sets at a year end (per unit gross)
HOLDOUT = ("2023-01-01", PD.LAST_USABLE)
IDEA = ("Daily pairs trading on economically linked same-industry pairs: Engle-Granger and Johansen screen on the build "
        "period, rolling or Kalman hedge ratio, z-score entries at +-k, exit at 0, stops, quarterly cointegration re-test")
OVERRIDE_WHY = ("not the dead intraday pairs test (H-039, 5-minute bars, flat by 15:55, distance on 20-60 bar windows): "
                "this is daily bars held for days to weeks, on pairs that must pass a cointegration screen on the build "
                "period and a quarterly re-test, with a Kalman or rolling hedge ratio; the owner asked for it on 14 Dec 2026")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tradable_pairs(D: dict) -> List[tuple]:
    return [p for p in U.PAIRS if p[0] in D["logp"] and p[1] in D["logp"]]


def shorting_block(pairs: List[tuple]) -> Dict[str, dict]:
    """Which legs the paper broker will not let us short (data/pairs/shorting.json). Applied in the back-test as
    'that side of the pair is never entered'; the flags are today's, applied to every year (stated)."""
    sh = PD.shorting()
    out = {}
    for y, x, *_ in pairs:
        out[f"{y}/{x}"] = {y: bool(sh.get(y, {}).get("shortable")), x: bool(sh.get(x, {}).get("shortable"))}
    return out


def walk_forward(runs: Dict[str, dict], cash: List[float]) -> dict:
    """Yearly expanding walk-forward to DEV_END, frozen after; a switch between parameter sets is charged."""
    dates = next(iter(runs.values()))["dates"]
    picks, scores_at = {}, {}
    last_year = int(bar.DEV_END[:4])
    default = SF.label(BT.PARAMS)
    for y in range(FIRST_WF_YEAR, last_year + 1):
        n = sum(1 for d in dates if d <= f"{y - 1}-12-31")
        sc = {k: SF.sharpe_excess(v["returns"][:n], cash[:n]) for k, v in runs.items()}
        p, s = SF.pick(BT.GRID, sc, BT.PARAMS)
        picks[y] = SF.label(p)
        scores_at[y] = s
    frozen = picks[last_year]
    n_dev = sum(1 for d in dates if d <= bar.DEV_END)
    surf = {k: SF.sharpe_excess(v["returns"][:n_dev], cash[:n_dev]) for k, v in runs.items()}
    r, c, used, k_prev = [], [], [], None
    for j, d in enumerate(dates):
        y = int(d[:4])
        k = default if y < FIRST_WF_YEAR else picks.get(y, frozen)
        extra = 0.0
        if k_prev is not None and k != k_prev and j > 0:
            extra = (runs[k_prev]["gross"][j - 1] + runs[k]["gross"][j - 1]) * SWITCH_BPS / 1e4
        r.append(runs[k]["returns"][j] - extra)
        c.append(runs[k]["costs"][j] + extra)
        used.append(k)
        k_prev = k
    return {"dates": dates, "returns": r, "costs": c, "used": used, "picks": picks, "frozen": frozen,
            "surface": surf, "pick_scores": scores_at}


def per_pair(trades: List[dict], start: str, end: str) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for t in trades:
        if not (start <= t["entry"] <= end):
            continue
        o = out.setdefault(t["pair"], {"trades": 0, "wins": 0, "pnl": 0.0, "cost": 0.0, "stops": 0, "retired": 0})
        o["trades"] += 1
        o["wins"] += t["pnl"] > 0
        o["pnl"] += t["pnl"]
        o["cost"] += t["cost"]
        o["stops"] += t["reason"].startswith("stop")
        o["retired"] += t["reason"].startswith("retired")
    return out


def _seg(dates, r, a, b):
    x = [v for d, v in zip(dates, r) if a <= d <= b]
    return BT.stats(x)


def _spec(rule: str, n_pairs_tried: int, n_grid: int, pairs: List[tuple], blocked: Dict[str, dict]) -> dict:
    syms = sorted({s for p in pairs for s in p[:2]})
    unshortable = sorted({s for b in blocked.values() for s, ok in b.items() if not ok})
    return {
        "hypothesis": f"Pairs trading, universe rule '{rule}': {IDEA}. Economically linked pairs whose spreads are "
                      "cointegrated revert after a 2-sd stretch often enough to pay costs and borrow.",
        "bot": "long-term", "benchmark": "SPY buy and hold, total return (adjusted closes), same days",
        "metric": "daily net returns of the book (collateral in BIL); Sharpe over BIL; deflated Sharpe at the family and "
                  "repository-wide trial counts",
        "criteria": bar.default_criteria("long-term"),
        "data": [{"path": "data/pairs/prices.csv", "what": "daily adjusted closes and volume of the pairs' stocks and ETFs, SPY, BIL (Yahoo, GitHub job)"},
                 {"path": "data/pairs/shorting.json", "what": "Alpaca paper asset flags: shortable, easy to borrow"}],
        "cost_assumption": CO.describe() + f"; switching parameter sets at a year end {SWITCH_BPS:g} bp per unit gross; "
                           "re-priced at 0x, 2x, 3x by the harness",
        "trial_family": {"name": FAMILY, "trials": n_pairs_tried * n_grid},
        "known_biases": [
            "candidate pairs are companies that survived to Dec 2026 (survivorship); AVB/EQR has no prices and could not be tested",
            "the 2007-2025 history has been studied by earlier tests in this repository",
            "intraday pairs on 16 pairs were already tested and dead (H-039); some of these pairs overlap",
            "before this protocol was registered the researcher printed every grid point's validation and holdout Sharpe "
            "during a speed check of the back-test (14 Dec 2026); no rule, pair or parameter was changed after that look, "
            "the grid and the walk-forward were written before it, and the look is counted on the holdout register",
            "Alpaca's shorting flags are today's (Dec 2026) and are applied to every year",
        ] + (["universe 'build': the pairs were chosen with cointegration tests on 2007-2020, so 2007-2020 is in-sample "
              "for the pair choice; 2021 onward is not"] if rule == "build" else []),
        "risk_review_facts": {"symbols": syms, "min_symbols": 2,
                              "allowed_universe": [s for s in syms if PD.shorting().get(s, {}).get("tradable")],
                              "selection_note": "not shortable at the paper broker (only that side of their pair is "
                                                "traded): " + (", ".join(unshortable) or "none"),
                              "selection": "walk-forward", "selected_through": bar.DEV_END,
                              "needs": ["short selling: the locked limits (bot/risk_lock.py) are long only, so this "
                                        "cannot run on the paper accounts without the owner changing a limit"],
                              "overlap_note": "research only; no paper order; market-neutral book, so little overlap with the long-only bots"},
        "rules": BT.RULES, "params_grid": BT.GRID, "source_params": BT.PARAMS,
        "screen": {"eg_p": S.EG_P, "johansen": "trace, rank >= 1 at 95%", "half_life": [S.HL_MIN, S.HL_MAX],
                   "build_end": bar.DEV_END, "retest_window": S.RETEST_WINDOW, "admit_p": S.ADMIT_P,
                   "retire_p": S.RETIRE_P, "universe_rule": rule},
        "pairs": [U.name(p) for p in U.PAIRS],
        "windows": {"start": PD.START, "selection_to": bar.DEV_END, "validation_to": bar.VAL_END,
                    "holdout": list(HOLDOUT), "replay_only_after": PD.LAST_USABLE},
        "source": "Gatev, Goetzmann and Rouwenhorst 2006 (RFS 19(3)); Engle and Granger 1987; Johansen 1991; Chan 2013 "
                  "(Algorithmic Trading, ch. 3, Kalman hedge ratio)",
    }


def _apply_short_block(D, pairs, active, blocked):
    """A pair whose BOTH legs cannot be shorted is never active; one unshortable leg is handled in run via `oneway`."""
    out = {}
    for nm, flag in active.items():
        b = blocked.get(nm, {})
        out[nm] = flag if any(b.values()) or not b else [False] * len(flag)
    return out


def evaluate_rule(rule: str, D: dict, pairs: List[tuple], tests: dict, qual: dict, blocked: dict, *,
                  registry_path: Path = EV.REGISTRY, global_trials: Optional[int] = None, write: bool = True,
                  bootstrap_n: Optional[int] = None) -> dict:
    act = S.active_paths(D, pairs, tests, rule, qual)
    act = _apply_short_block(D, pairs, act, blocked)
    oneway = {nm: b for nm, b in blocked.items() if not all(b.values())}
    runs = {}
    for p in SF.grid_points(BT.GRID):
        runs[SF.label(p)] = BT.run(D, pairs, act, p, oneway=oneway)
    cash = [D["ret"]["BIL"][i + 1] or 0.0 for i in range(len(D["days"]) - 1)]
    spy = [D["ret"]["SPY"][i + 1] or 0.0 for i in range(len(D["days"]) - 1)]
    W = walk_forward(runs, cash)
    dates = W["dates"]
    n_tried = len(U.PAIRS)
    spec = _spec(rule, n_tried, len(runs), pairs, blocked)
    proto = EV.register(spec, registry_path)
    ev = EV.run(proto["protocol_id"], dict(zip(dates, W["returns"])), dict(zip(dates, spy)), registry_path=registry_path,
                costs=dict(zip(dates, W["costs"])), risk_free=dict(zip(dates, cash)),
                variants={k: dict(zip(dates, v["returns"])) for k, v in runs.items()},
                global_trials=global_trials, bootstrap_n=bootstrap_n)
    if write:
        try:
            from bot.learn import core as LC, evaluate as LE
            H = LC.Log(ROOT / "state" / "learn" / "holdout.jsonl")
            LE.touch_holdout(H, "data/pairs/prices.csv (daily stock closes)", HOLDOUT, FAMILY, f"{FAMILY}:{rule}",
                             f"pairs study: one evaluation of protocol {proto['protocol_id']}")
        except Exception as e:  # noqa: BLE001
            ev.setdefault("loop_problems", []).append(f"holdout register not written: {e}")
    frozen = runs[W["frozen"]]
    excess = [a - b for a, b in zip(W["returns"], cash)]
    windows = {"build 2007-2020": ("2007-07-01", bar.DEV_END), "validation 2021-2022": ("2021-01-01", bar.VAL_END),
               "holdout 2023-Nov 2025": HOLDOUT}
    seg = {}
    for nm, (a, b) in windows.items():
        seg[nm] = {"book": _seg(dates, W["returns"], a, b), "excess_over_cash": _seg(dates, excess, a, b),
                   "spy": _seg(dates, spy, a, b)}
    trades = [t for t in frozen["trades"]]
    closed = [t for t in trades if t["exit"] and t["exit"] <= PD.LAST_USABLE]
    wins = [t["pnl"] for t in closed if t["pnl"] > 0]
    losses = [t["pnl"] for t in closed if t["pnl"] <= 0]
    reasons: Dict[str, int] = {}
    for t in closed:
        reasons[t["reason"]] = reasons.get(t["reason"], 0) + 1
    daily_worst = min(W["returns"]) if W["returns"] else None
    out = {
        "rule": rule, "protocol_id": proto["protocol_id"], "verdict": ev["verdict"], "reasons": ev["reasons"][:12],
        "frozen_params": W["frozen"], "walk_forward_picks": W["picks"], "surface": W["surface"],
        "surface_shape": SF.summary(BT.GRID, W["surface"]),
        "strategy": ev["strategy"], "benchmark": ev["benchmark"], "deflated_sharpe": ev["deflated_sharpe"],
        "pbo": None if not ev.get("pbo") else {k: ev["pbo"].get(k) for k in ("pbo", "n_combinations")},
        "split": {k: ev["split"].get(k) for k in ("development", "validation", "holdout")} if ev.get("split") else None,
        "cost_sensitivity": (ev.get("cost_sensitivity") or {}).get("multiples"),
        "trial_counts": ev.get("trial_counts"), "segments": seg,
        "trades": {"closed": len(closed), "win_rate": len(wins) / len(closed) if closed else None,
                   "avg_win": sum(wins) / len(wins) if wins else None, "avg_loss": sum(losses) / len(losses) if losses else None,
                   "worst": min((t["pnl"] for t in closed), default=None), "exits": reasons,
                   "avg_days": sum(t["days"] for t in closed) / len(closed) if closed else None},
        "per_pair_build": per_pair(trades, "2007-01-01", bar.DEV_END),
        "per_pair_after_build": per_pair(trades, "2021-01-01", PD.LAST_USABLE),
        "risk": {"worst_day": daily_worst, "kill_switch_daily_2pct_breached": daily_worst is not None and daily_worst <= -0.02,
                 "worst_fall": ev["strategy"].get("worst_fall") if ev.get("strategy") else None,
                 "kill_switch_drawdown_8pct_breached": (ev["strategy"].get("worst_fall") or 0) <= -0.08,
                 "max_gross": max(frozen["gross"]) if frozen["gross"] else 0.0,
                 "avg_open_pairs": sum(frozen["open"]) / len(frozen["open"]) if frozen["open"] else 0.0},
        "missing": ev.get("missing"), "problems": ev.get("loop_problems", []),
    }
    out["_runs"] = runs
    out["_W"] = W
    return out


def replay_after(rule: str, frozen: str, pairs, qual, blocked) -> dict:
    """Dec 2025 to the latest close with the frozen parameters: reported, never used to choose or judge."""
    D = PD.load(U.symbols(), PD.START, "2099-12-31")
    tests = S.retest(D, pairs)
    act = _apply_short_block(D, pairs, S.active_paths(D, pairs, tests, rule, qual), blocked)
    p = dict(x.split("=") for x in frozen.split(","))
    p = {"hedge": p["hedge"], "lookback": int(p["lookback"]), "k": float(p["k"])}
    r = BT.run(D, pairs, act, p, oneway={nm: b for nm, b in blocked.items() if not all(b.values())})
    idx = [i for i, d in enumerate(r["dates"]) if d > PD.LAST_USABLE]
    if not idx:
        return {"days": 0}
    x = [r["returns"][i] for i in idx]
    spy = [D["ret"]["SPY"][i + 1] or 0.0 for i in idx]
    return {"from": r["dates"][idx[0]], "to": r["dates"][idx[-1]], "days": len(idx),
            "book_return": math.prod(1 + v for v in x) - 1, "spy_return": math.prod(1 + v for v in spy) - 1,
            "trades_entered": sum(1 for t in r["trades"] if t["entry"] > PD.LAST_USABLE),
            "rule": "owner, 9 Dec 2026: replay and learn, no new rules; this period decides nothing"}


def run(write: bool = True, registry_path: Path = EV.REGISTRY, global_trials: Optional[int] = None,
        bootstrap_n: Optional[int] = None) -> dict:
    M.build()
    chk = M.check(IDEA, family=FAMILY)
    if write:
        M.append("memory_override", {"strategy": FAMILY, "why": OVERRIDE_WHY, "memory_check": {
            "blocked": chk["blocked"], "why": chk["why"], "similar": chk["similar"][:3]}})
    D = PD.load(U.symbols())
    pairs = tradable_pairs(D)
    qual = S.build_screen(D, pairs)
    for p in U.PAIRS:
        if U.name(p) not in qual:
            qual[U.name(p)] = {"pair": U.name(p), "testable": False, "qualified": False,
                               "why": "no prices in the window (" + ", ".join(s for s in p[:2] if s in D["missing"]) + ")"}
    tests = S.retest(D, pairs)
    blocked = shorting_block(pairs)
    res = {"generated": _now(), "family": FAMILY, "pairs_tried": len(U.PAIRS), "grid_points": len(SF.grid_points(BT.GRID)),
           "trials_declared": 2 * len(U.PAIRS) * len(SF.grid_points(BT.GRID)), "memory_check": chk,
           "screen": qual, "retirements": S.retirements(tests), "shorting": blocked, "rules": {},
           "costs": CO.describe(), "windows": {"start": PD.START, "build_to": bar.DEV_END, "validation_to": bar.VAL_END,
                                               "holdout": list(HOLDOUT), "replay_after": PD.LAST_USABLE}}
    for rule in ("build", "rolling"):
        r = evaluate_rule(rule, D, pairs, tests, qual, blocked, registry_path=registry_path, global_trials=global_trials,
                          write=write, bootstrap_n=bootstrap_n)
        r.pop("_runs")
        r.pop("_W")
        r["replay_after_last_usable"] = replay_after(rule, r["frozen_params"], pairs, qual, blocked)
        res["rules"][rule] = r
    if write:
        STATE.mkdir(parents=True, exist_ok=True)
        RESULTS.write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
        for rule, r in res["rules"].items():
            M.append("experiment", {"experiment_id": f"{FAMILY}:{rule}@v1:{r['protocol_id']}", "idea": f"{IDEA} ({rule} universe)",
                                    "family": FAMILY, "version": 1, "params": r["frozen_params"],
                                    "protocol_id": r["protocol_id"], "status": M.LOOP_STATUS.get(r["verdict"], "inconclusive"),
                                    "verdict": r["verdict"], "reason": "; ".join(r["reasons"][:3]) or "every criterion holds",
                                    "trials": len(U.PAIRS) * res["grid_points"], "recorded_at": _now(),
                                    "results": {k: r[k] for k in ("strategy", "benchmark", "deflated_sharpe", "pbo", "trades", "risk")}})
        _ledger(res)
    return res


def _ledger(res: dict):
    from bot import ledger
    for rule, r in res["rules"].items():
        st = r["strategy"]
        dsr = ((r["deflated_sharpe"] or {}).get("global") or {}).get("value")
        h = r["segments"]["holdout 2023-Nov 2025"]["excess_over_cash"]
        status = "dead" if r["verdict"] == "rejected" else "testing"
        ledger.record(f"Daily cointegration pairs trading, {rule} universe (35 same-industry pairs, z-score +-k)",
                      "long-term", status, (f"{r['verdict']}: " + "; ".join(r["reasons"][:2]))[:400],
                      f"{PD.START} to {PD.LAST_USABLE}, protocol {r['protocol_id']}, frozen {r['frozen_params']}: CAGR "
                      f"{st['cagr']:.1%} (cash included), Sharpe {st['sharpe']:.2f} vs SPY {r['benchmark']['sharpe']:.2f}; "
                      f"holdout excess over cash {h['cagr']:.2%}/yr; deflated Sharpe (global) "
                      f"{'n/a' if dsr is None else round(dsr, 3)}; {res['pairs_tried']} pairs x {res['grid_points']} grid = "
                      f"{res['pairs_tried'] * res['grid_points']} trials", variants=res["pairs_tried"] * res["grid_points"])


def status() -> dict:
    if not RESULTS.exists():
        return {"run": False}
    r = json.loads(RESULTS.read_text())
    return {"run": True, "generated": r["generated"], "pairs_tried": r["pairs_tried"],
            "qualified": [k for k, v in r["screen"].items() if v.get("qualified")],
            "rules": {k: {"verdict": v["verdict"], "frozen": v["frozen_params"], "protocol": v["protocol_id"]}
                      for k, v in r["rules"].items()}}
