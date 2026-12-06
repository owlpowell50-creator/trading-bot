"""
evaluate.py - FB40's own evaluation (tools/fb40_factors.py: same statistics, same benchmark, same months, N = 40) applied
to the corrected tracks, as ONE registered look at the 2017-2026 window (pre-registered in state/fb691/registry.jsonl).

stats() is tools/fb40_factors.run() without its side effects; before anything is registered it must reproduce the
frozen evaluation (state/fb40_factors_eval.json) from the frozen tracks, number for number. The corrected variants are
reported whatever they show; nothing is chosen by its returns.

  python -m tools.fb691 evaluate     -> state/fb691/evaluation.json, one holdout touch, one challengers-log record
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb691" / "evaluation.json"
V2 = ROOT / "state" / "fb40_factors_v2.json"
KEYS = ("sharpe", "cagr", "vol", "maxdd", "deflated_sharpe", "excess_vs_bench_pa", "p_vs_bench", "worst_year", "positive_years",
        "eligible")


def stats(F: dict) -> dict:
    """tools/fb40_factors.run's table for one tracks document (months + tracks), with no file written."""
    from evolution.data import load
    from evolution.metrics import deflated_sharpe
    from evolution.ranking import track_stats
    from tools import fb40_factors as FF
    from tools.fb40_longterm import mix, monthly
    T = json.load(open(ROOT / "evolution" / "tracks.json"))
    months = T["months"]
    m = load("1990-01-01")
    R, cash = monthly(m, months)
    lab = {mm[:7]: i for i, mm in enumerate(months) if len(mm) == 10 and mm[8:] != "01"}
    win = np.zeros(len(months), bool)
    tracks = {}
    for name, vals in F["tracks"].items():
        a = np.full(len(months), np.nan)
        for mo, v in zip(F["months"], vals):
            if mo in lab and v is not None:
                a[lab[mo]] = v
                win[lab[mo]] = True
        tracks[name] = a
    cut = lambda x: np.where(win, x, np.nan)  # noqa: E731
    fams = {k: np.array([np.nan if v is None else v for v in vals], float) for k, vals in T["pre"].items()}
    syms = m.symbols
    refs = {"P1 S&P 500 fund (buy and hold)": cut(mix(R, syms, {"VFINX": 1.0}, 0.0)),
            "P2 60/40 (S&P 500 fund / 5-10y Treasuries)": cut(mix(R, syms, {"VFINX": 0.6, "VFITX": 0.4})),
            "livecore (family walk-forward): the long-term rule's family": cut(fams["livecore"]),
            "tech (family walk-forward): best long-term family on 4 Dec": cut(fams["tech"]),
            "EW universe (all 1,000)": tracks["EW universe (all 1,000)"],
            "SPY (Alpaca, dividends reinvested)": tracks["SPY"]}
    prev = json.loads((ROOT / "state" / "fb40_longterm.json").read_text())
    n_trials = int(prev["n_trials"]) + len(FF.FACTORS)
    bench = refs["P1 S&P 500 fund (buy and hold)"]
    bstats = track_stats(bench, cash, None)
    rows = []
    for name, r in list({k: tracks[k] for k in FF.FACTORS}.items()) + list(refs.items()):
        st = track_stats(r, cash, bench)
        if st is None:
            continue
        x = r[np.isfinite(r)]
        ys = {}
        for d, v in zip([months[i] for i in np.where(np.isfinite(r))[0]], x):
            ys.setdefault(d[:4], []).append(v)
        yret = {y: float(np.prod(1 + np.array(v)) - 1) for y, v in ys.items()}
        row = {"name": name, "kind": "factor" if name in FF.FACTORS else "reference",
               **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in st.items()},
               "deflated_sharpe": round(float(deflated_sharpe([st["sharpe"]], [st["months"]], n_trials)[0]), 3),
               "worst_year": round(min(yret.values()), 4), "positive_years": sum(1 for v in yret.values() if v > 0),
               "years": len(yret), "yearly_return": {y: round(v, 4) for y, v in sorted(yret.items())}}
        if row["kind"] == "factor":
            row["E1_out_of_sample"] = True
            row["E2_luck_adjusted"] = row["deflated_sharpe"] >= 0.95
            row["E3_beats_benchmark"] = row["sharpe"] >= bstats["sharpe"] - 1e-9
            row["E4_risk_limit"] = row["maxdd"] > FF.DD_LIMIT
            row["E5_bad_years"] = row["worst_year"] > -0.25
            row["eligible"] = all(row[k] for k in ("E1_out_of_sample", "E2_luck_adjusted", "E3_beats_benchmark", "E4_risk_limit", "E5_bad_years"))
        rows.append(row)
    return {"n_trials": n_trials, "benchmark": {k: round(v, 4) for k, v in bstats.items()}, "rows": rows,
            "window": [F["months"][0], F["months"][-1]]}


def reproduces_frozen() -> dict:
    """stats() on the frozen tracks against the frozen evaluation file: every factor row's numbers must match."""
    frozen = json.loads((ROOT / "state" / "fb40_factors_eval.json").read_text())
    mine = stats(json.loads((ROOT / "state" / "fb40_factors.json").read_text()))
    fr = {r["name"]: r for r in frozen["rows"]}
    bad = []
    for r in mine["rows"]:
        f = fr.get(r["name"])
        for k in ("sharpe", "cagr", "maxdd", "deflated_sharpe", "worst_year"):
            if f is None or f.get(k) != r.get(k):
                bad.append((r["name"], k, f and f.get(k), r.get(k)))
    return {"ok": not bad, "mismatches": bad[:10], "rows_compared": len(mine["rows"])}


def cmd_evaluate(log=print, register: bool = True):
    from bot.learn import evaluate as E
    from bot.learn.core import challengers_log, holdout_log, now_utc
    from tools.fb691 import registry as REG
    chk = REG.check()
    if not (chk["chain_ok"] and chk["code_matches_last_registration"]):
        raise SystemExit(f"registry check failed: {chk}")
    rep = reproduces_frozen()
    log("frozen evaluation reproduced:", rep["ok"], flush=True)
    if not rep["ok"]:
        raise SystemExit(f"stats() does not reproduce the frozen evaluation: {rep['mismatches']}")
    V = json.loads(V2.read_text())
    docs = {"v2 (primary: identity repair + point-in-time operating status)": {"months": V["months"], "tracks": V["tracks"]}}
    for k, label in (("v2-spac", "v2-spac (identity repair only)"), ("v2.1", "v2.1 (v2 + stale concepts + share counts)"),
                     ("v1f", "v1f (frozen rules, same fresh SEC data)")):
        docs[label] = {"months": V["months"], "tracks": V["variants"][k]["tracks"]}
    frozen = json.loads((ROOT / "state" / "fb40_factors_eval.json").read_text())
    res = {"generated": now_utc(), "protocol": "FB40-PROTOCOL-A1 statistics; FB69.1 data repair", "frozen_reproduced": rep,
           "frozen": {r["name"]: {k: r.get(k) for k in KEYS} for r in frozen["rows"] if r["kind"] == "factor"},
           "variants": {}}
    for label, F in docs.items():
        s = stats(F)
        res["variants"][label] = {r["name"]: {k: r.get(k) for k in KEYS} for r in s["rows"]
                                  if r["kind"] == "factor" or r["name"].startswith(("EW", "SPY"))}
        res["n_trials"], res["benchmark"], res["window"] = s["n_trials"], s["benchmark"], s["window"]
    looks = None
    if register:
        H = holdout_log()
        dataset, period = f"fb40_factors@{res['window'][1]}", tuple(res["window"])
        E.touch_holdout(H, dataset, period, "long-term (stock factors)", "fb69.1-repair",
                        "Financial Brain 69.1: FB40 F1-F3 on the repaired SEC data (v2-spac, v2, v2.1 together), pre-registered")
        looks = E.holdout_touches(H, dataset, period, "long-term (stock factors)")
        prim = res["variants"]["v2 (primary: identity repair + point-in-time operating status)"]
        challengers_log().append("competition_result", f"FB40-FACTORS-FB691@{res['window'][1]}",
                                 {"bot": "long-term", "family": "single-stock factors (F1-F3), repaired data", "n_trials": res["n_trials"],
                                  "eligible": [k for k, v in prim.items() if v.get("eligible")], "holdout_looks": looks,
                                  "table": [{"name": k, **{x: v.get(x) for x in ("sharpe", "cagr", "maxdd", "deflated_sharpe", "eligible")}}
                                            for k, v in prim.items()]},
                                 "tools/fb691/evaluate.py", ref="FB40-PROTOCOL-A1")
        REG.record("evaluation_look", {"holdout_looks": looks, "variants": list(docs), "eligible_primary":
                                       [k for k, v in prim.items() if v.get("eligible")]})
    res["holdout_looks"] = looks
    res["recommendable"] = []          # three looks at one window: nothing here can be recommended on this evidence alone
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    for label, rows in res["variants"].items():
        log(label)
        for name, r in rows.items():
            log(f"   {name[:40]:40s} SR {r['sharpe']:+.3f} CAGR {r['cagr']:+.3f} DD {r['maxdd']:.3f} DSR {r['deflated_sharpe']:.3f} E {r.get('eligible')}")
    return res
