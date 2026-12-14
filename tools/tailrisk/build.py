"""One run: register the protocol, walk forward, log the holdout look, build the frontiers and the proposal, write."""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Optional

import numpy as np

from tools.loop import data as D

from . import measures as M
from . import optimize as O
from . import proposal as PR
from . import registry as G
from . import report as REP
from . import walk as W

FRONTIER_END = "2020-12-31"
FRONTIER_POINTS = 15


def _policies_for(names, cap, with_benchmarks=True):
    pols = W.policies(cap)
    if with_benchmarks:
        pols.update(W.benchmarks(names))
    return pols


def _universe(days, R, names, rf, cap, cost, segments_fn, with_benchmarks=True) -> dict:
    out = {"names": names, "policies": {}}
    pols = _policies_for(names, cap, with_benchmarks)
    for k, pol in pols.items():
        out["policies"][k] = W.run_policy(days, R, names, pol, cost)
    if with_benchmarks and "SPY" in names:
        spy = lambda R_, n: np.eye(len(n))[n.index("SPY")]  # noqa: E731
        out["policies"]["SPY"] = W.run_policy(days, R, names, spy, cost, hold=True)
    for k, p in out["policies"].items():
        p["segments"] = segments_fn(p["dates"], p["returns"], rf)
    return out


def run(variant: bool = True, end: str = "2099-12-31", log_path=None, purpose: str = "tail-risk run") -> dict:
    lim = O.limits()
    if not lim["long_only"]:
        raise RuntimeError("the locked layer no longer says long only: refusing to run")
    from bot import risk_lock as RL
    drift = RL.verify()
    if drift:
        raise RuntimeError("locked limits drifted, stopping: " + "; ".join(drift))
    reg = G.register(log_path)
    cost = W._cost_bps()
    names = list(D.MULTI_ASSET)
    days, R, bil = W.asset_returns(names, end)
    rf = dict(zip(days, bil))
    look = {"id": None}

    def segments_fn(dates, r, rf_):
        out = {}
        for name, lo, hi in W.SEGMENTS:
            if name == "holdout" and look["id"] is None:
                look.update(G.record_look(purpose, log_path))          # logged BEFORE any holdout number exists
            out[name] = W.segment(dates, r, rf_, lo, hi)
        out["pooled"] = W.segment(dates, r, rf_, "0000-00-00", D.LAST_USABLE)
        return out

    res = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "protocol": G.PROTOCOL["id"],
           "protocol_sha256": G.protocol_hash(), "limits": lim, "cost_bps": cost, "lookback": W.LOOKBACK,
           "alpha": O.ALPHA, "measures_source": M.SOURCE, "universe_main": names, "universes": {},
           "frontier_window": f"{days[0]}..{FRONTIER_END}"}
    main = _universe(days, R, names, rf, lim["cap"], cost, segments_fn)
    res["universes"]["main"] = main
    res["holdout_look"] = dict(look)
    mc, mv = main["policies"]["min-CVaR"], main["policies"]["min-variance"]
    pooled = [k for k, d in enumerate(mc["dates"]) if d <= D.LAST_USABLE]
    res["oos_first"], res["oos_last"] = mc["dates"][pooled[0]], mc["dates"][pooled[-1]]
    res["segments"] = {k: {"first": v.get("first"), "last": v.get("last")} for k, v in mc["segments"].items() if v.get("first")}
    a, b = main["policies"]["min-CVaR @ EW return"], main["policies"]["mean-variance @ EW return"]
    res["comparison"] = {
        "min_risk": W.bootstrap_cvar_gap([mc["returns"][k] for k in pooled], [mv["returns"][k] for k in pooled]),
        "matched_return": W.bootstrap_cvar_gap([a["returns"][k] for k in pooled], [b["returns"][k] for k in pooled])}

    if variant:
        track = W.core_sleeve()
        vd, vR, _ = W.add_sleeve(days, R, track)
        vnames = names + ["core@v1"]
        res["universes"]["variant"] = _universe(vd, vR, vnames, rf, lim["cap"], cost, segments_fn, with_benchmarks=False)
        res["universes"]["variant"]["policies"]["equal weight"] = W.run_policy(
            vd, vR, vnames, W.benchmarks(vnames)["equal weight"], cost)
        p = res["universes"]["variant"]["policies"]["equal weight"]
        p["segments"] = segments_fn(p["dates"], p["returns"], rf)

    fit = [i for i, d in enumerate(days) if d <= FRONTIER_END]
    Rf = R[fit]
    res["frontier"] = {"cvar": O.frontier(Rf, "cvar", FRONTIER_POINTS, O.ALPHA, lim["cap"]),
                       "mv": O.frontier(Rf, "mv", FRONTIER_POINTS, O.ALPHA, lim["cap"]), "names": names}

    weights = {k: main["policies"][k]["rebalances"][-1]["w"] for k in W.policies(lim["cap"])}
    as_of = main["policies"]["min-CVaR"]["rebalances"][-1]["date"]
    probs = sorted({p for w in weights.values() for p in PR.check_limits(w)})
    res["proposal"] = {"as_of": as_of, "weights": weights, "limit_problems": probs, "path": PR.path_status(),
                       "status": "proposal only"}
    res["flags"] = _flags(res)
    res["verdict"] = _verdict(res)
    # trim the daily tracks from the saved file (they are rebuilt by a rerun); keep rebalances for audit
    for u in res["universes"].values():
        for p in u["policies"].values():
            p["n_days"] = len(p.pop("returns"))
            p.pop("dates")
    paths = REP.write(res)
    G.record_run({"latest_sha256": hashlib.sha256(paths[0].read_bytes()).hexdigest(), "verdict": res["verdict"],
                  "min_risk_gap": res["comparison"]["min_risk"]["gap"], "as_of": as_of}, log_path)
    return res


def _flags(res) -> list:
    out = []
    pol = res["universes"]["main"]["policies"]
    for k in ("min-CVaR", "min-variance", "min-CVaR @ EW return", "mean-variance @ EW return"):
        dd = (pol[k]["segments"].get("pooled") or {}).get("max_dd")
        if dd is not None and dd > 0.25:
            out.append(f"{k}: out-of-sample max drawdown {dd:.1%} is beyond the long-term bot's 25% halt")
        elif dd is not None and dd > 0.08:
            out.append(f"{k}: out-of-sample max drawdown {dd:.1%} is beyond the 8% kill-switch drawdown "
                       "(that limit is the day trader's; the long-term halt is 25%)")
    if res["proposal"]["limit_problems"]:
        out.append("proposed weights break a locked limit: " + "; ".join(res["proposal"]["limit_problems"]))
    if not res["holdout_look"].get("formal", True):
        out.append(f"holdout already seen {res['holdout_look']['earlier_looks']} time(s) under this protocol: "
                   "this run's holdout numbers are not a fresh test")
    return out


def _verdict(res) -> str:
    mr = res["comparison"]["min_risk"]
    lo, hi = mr["ci95"]
    pol = res["universes"]["main"]["policies"]
    s = lambda k, m: (pol[k]["segments"].get("pooled") or {}).get(m)  # noqa: E731
    ret_gap = (s("min-CVaR", "cagr") or 0) - (s("min-variance", "cagr") or 0)
    if hi < 0:
        head = "min-CVaR lost reliably less on its worst 5% of days than min-variance"
    elif lo > 0:
        head = "min-CVaR lost MORE on its worst 5% of days than min-variance out of sample"
    else:
        head = "no reliable difference in worst-5%-day loss between min-CVaR and min-variance"
    return (f"{head} (gap {mr['gap'] * 100:.3f}% a day, interval {lo * 100:.3f}% to {hi * 100:.3f}%); "
            f"return difference {ret_gap * 100:+.2f}% a year. Research result only; no strategy, no live change.")
