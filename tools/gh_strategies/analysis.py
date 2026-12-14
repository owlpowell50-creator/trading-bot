"""Run the six pre-registered GitHub rules and judge them by PREREG.md's five pass lines. Research only."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import engine as E
from . import rules as R

OUT = E.ROOT / "state" / "gh_strategies" / "results.json"

RULES = {
    "G1": "Parabolic SAR (je-suis-tm): long SPY while the SAR is below the close",
    "G2": "Heikin-Ashi (je-suis-tm): contrarian HA pattern, up to 3 units of SPY",
    "G3": "Option expiration week (QuantConnect): long SPY Monday open to expiry-day open",
    "G4": "January Barometer (QuantConnect): hold SPY in January, then all year only if January rose",
    "G5": "VIX spike (QuantConnect): long SPY when VIX tops its 2-year 90th percentile, out below the 10th",
    "G6": "Lunar cycle (QuantConnect): long EEM from last-quarter to first-quarter moon",
}


def build(px: dict[str, pd.DataFrame]) -> dict:
    spy, eem, vix = px["SPY"], px["EEM"], px["^VIX"]
    out = {}
    # G1, G2: signal at bar t's close -> held from t+1's open. Sensitivity: held from t's close (source timing).
    pos1 = pd.Series(R.sar_positions(spy["h"], spy["l"], spy["c"]), index=spy.index)
    pos2 = pd.Series(R.ha_positions(spy["o"], spy["h"], spy["l"], spy["c"]), index=spy.index)
    out["G1"] = {"asset": "SPY", "w_open": R.next_open(pos1), "w_close": pos1}
    out["G2"] = {"asset": "SPY", "w_open": R.next_open(pos2), "w_close": pos2}
    out["G3"] = {"asset": "SPY", "w_open": R.opex_week_weights(spy.index), "w_close": None}
    out["G4"] = {"asset": "SPY", "w_open": R.january_barometer_weights(spy.index, spy["c"]), "w_close": None}
    v = vix["raw_c"].reindex(spy.index).ffill()
    pos5 = R.vix_positions(v.dropna()).reindex(spy.index).fillna(0.0)
    out["G5"] = {"asset": "SPY", "w_open": R.next_open(pos5), "w_close": pos5}
    out["G6"] = {"asset": "EEM", "w_open": R.lunar_weights(eem.index), "w_close": None}
    return out


def evaluate(px: dict[str, pd.DataFrame] | None = None, draws: int = 5000) -> dict:
    px = px or E.load()
    built = build(px)
    ret_open = {s: E.open_returns(px[s]) for s in ("SPY", "EEM", "VTI", "OEF") if s in px}
    ret_close = {s: E.close_returns(px[s]) for s in ("SPY", "EEM") if s in px}
    spy_idx = ret_open["SPY"].index
    cash = E.cash_daily(px["^IRX"], spy_idx.union(ret_open["EEM"].index))
    ones = pd.Series(1.0, index=spy_idx)
    bench = E.run(ones, ret_open["SPY"], cash, 0.0)
    res = {"prereg": "tools/gh_strategies/PREREG.md", "windows": {"pre": E.PRE, "post": E.POST, "halves": E.HALVES},
           "costs_bp_per_side": [E.COST * 1e4, E.COST2 * 1e4], "n_tests": E.N_TESTS, "rules": {}, "benchmarks": {}}
    for name, (a, b) in (("pre", E.PRE), ("post", E.POST)):
        res["benchmarks"][f"SPY_{name}"] = E.stats(E.window(bench, a, b), cash, bench)
        if "VTI" in ret_open:
            vti = E.run(pd.Series(1.0, index=ret_open["VTI"].index), ret_open["VTI"], cash, 0.0)
            res["benchmarks"][f"VTI_{name}"] = E.stats(E.window(vti, a, b), cash, bench)
        eem = E.run(pd.Series(1.0, index=ret_open["EEM"].index), ret_open["EEM"], cash, 0.0)
        res["benchmarks"][f"EEM_{name}"] = E.stats(E.window(eem, a, b), cash, bench)
    pvals = {}
    for g, spec in built.items():
        asset = spec["asset"]
        r1 = E.run(spec["w_open"], ret_open[asset], cash, E.COST)
        r2 = E.run(spec["w_open"], ret_open[asset], cash, E.COST2)
        post = E.window(r1, *E.POST)
        b_post = bench.reindex(post.index).fillna(0.0)
        d = {"rule": RULES[g], "asset": asset,
             "post": E.stats(post, cash, bench, spec["w_open"]),
             "post_double_cost": E.stats(E.window(r2, *E.POST), cash, bench),
             "pre": E.stats(E.window(r1, *E.PRE), cash, bench, spec["w_open"]),
             "halves": [E.stats(E.window(r1, a, b), cash, bench) for a, b in E.HALVES],
             "spy_halves": [E.stats(E.window(bench, a, b), cash) for a, b in E.HALVES]}
        d["sharpe_diff"], pvals[g] = E.sharpe_diff_pvalue(post, b_post, cash, draws=draws)
        d["p_value"] = pvals[g]
        if spec["w_close"] is not None:
            rc = E.run(spec["w_close"], ret_close[asset], cash, E.COST)
            d["post_at_close_sensitivity"] = E.stats(E.window(rc, *E.POST), cash, bench)
        if g == "G3" and "OEF" in ret_open:
            ro = E.run(spec["w_open"], ret_open["OEF"].reindex(spy_idx).dropna(), cash, E.COST)
            d["post_on_OEF"] = E.stats(E.window(ro, *E.POST), cash, bench)
        res["rules"][g] = d
    survive = E.holm(pvals)
    spy_post = res["benchmarks"]["SPY_post"]
    for g, d in res["rules"].items():
        p, dc = d["post"], d["post_double_cost"]
        lines = {
            "1_cagr_beats_spy": p["cagr"] > spy_post["cagr"],
            "2_sharpe_beats_spy_holm": p["sharpe"] > spy_post["sharpe"] and survive[g],
            "3_worst_fall_within_25pct": p["max_dd"] >= -0.25,
            "4_beats_spy_at_double_costs": dc["cagr"] > spy_post["cagr"],
            "5_beats_spy_in_both_halves": all(h["cagr"] > s["cagr"] for h, s in zip(d["halves"], d["spy_halves"])),
        }
        d["pass_lines"] = lines
        d["passes"] = all(lines.values())
        d["verdict"] = "testing" if d["passes"] else "dead"
    return res


def main(draws: int = 5000) -> dict:
    res = evaluate(draws=draws)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    return res


def summary(res: dict) -> str:
    sp = res["benchmarks"]["SPY_post"]
    rows = [f"SPY buy-and-hold {sp['start']}..{sp['end']}: CAGR {sp['cagr']:.1%}, Sharpe {sp['sharpe']:.2f}, "
            f"worst fall {sp['max_dd']:.1%}"]
    for g, d in res["rules"].items():
        p, q = d["post"], d["pre"]
        failed = [k for k, v in d["pass_lines"].items() if not v]
        rows.append(f"{g} {d['verdict']:8s} post CAGR {p['cagr']:6.1%} Sharpe {p['sharpe']:5.2f} DD {p['max_dd']:6.1%} "
                    f"exp {p.get('exposure', 0):4.0%} p={d['p_value']:.3f} | pre CAGR {q['cagr']:6.1%} "
                    f"Sharpe {q['sharpe']:5.2f} | failed {failed}")
    return "\n".join(rows)


if __name__ == "__main__":  # pragma: no cover
    print(summary(main()))
