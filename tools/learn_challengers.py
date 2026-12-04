"""
learn_challengers.py - champion vs challenger on the day-trading kernels (Financial Brain 39.0: walk-forward
validation, the holdout register, acceptance criteria written first, the independent risk review).

Research only. Reads out/daytrade_kernels.npz (derived daily returns on 1x notional, costs in, no prices) and writes
the learning registries: state/learn/strategies.jsonl (challenger versions, never overwriting), challengers.jsonl
(criteria, evaluations, risk reviews, walk-forward and stability records) and holdout.jsonl (every look at the test
period). It never changes a live rule: the best verdict is RECOMMEND, and promotion is the owner's decision.

Honest history first: the 2016-2026 bars were already used to choose the live ORB pair rule (27 Nov research,
H-006) and to rank every family (3 Dec ecosystem), and the test-period Sharpe ratios of the variants below were
printed once while this system was built (4 Dec). Those looks are registered before any evaluation, so a challenger
that passed on this test period could at best be DEFERRED: the only untouched holdout left is the sessions after
2 Dec 2026, which the kernels do not contain yet.

  python -m tools.learn_challengers [--npz out/daytrade_kernels.npz]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bot.learn import evaluate as E  # noqa: E402
from bot.learn.core import (add_evidence, add_lesson, add_version, challengers_log, diff_versions, fold_lessons,  # noqa: E402
                            holdout_log, lessons_log, set_role, set_status, strategies_log, versions)
from evolution.daytrade import NPZ, load_kernels  # noqa: E402

DATASET = "daytrade_kernels@2026-12-02"
DEV_END, VAL_END = "2020-12-31", "2022-12-31"
EMBARGO = 5
CHAMPION_G = 51                     # ORB_PAIR target 3x, trend filter on = orb-pair@v1 (the live rule's kernel)
PROSPECTIVE_FROM = "2026-12-07"     # the first session after these criteria were written (4 Dec 2026, a Friday)
FAMILY = "day-trader ORB"
ANY = "day-trader (any kernel)"
LIQUID = ["SPY", "QQQ", "IWM", "DIA", "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "TSLA", "AMD", "AVGO", "NFLX", "JPM",
          "BAC", "XOM", "COST", "WMT", "LLY", "UNH", "V", "MA", "ORCL", "CRM", "ADBE", "INTC", "MU", "QCOM", "PLTR", "UBER",
          "DIS", "BA", "CAT"]
PRIOR_LOOKS = [   # (who, families, purpose) - registered before any evaluation in this file
    ("orb-research-2026-11-27", [FAMILY], "H-006: 57 ORB variants compared on 2016-2026 (tools/orb_research.py); the live "
                                          "rule was chosen on this history, test period included"),
    ("ecosystem-2026-12-03", [FAMILY, ANY], "day-trading ecosystem: picks frozen at 2022-12-30, then 2023-2026 reported for "
                                            "every family (evolution/daytrade.py)"),
    ("exploration-2026-12-04", [FAMILY, ANY], "while building bot/learn, test-period Sharpe ratios of ORB pair variants 48-53 "
                                              "and of the 8 best development-period kernels were printed before any criteria "
                                              "were registered"),
]


def pair_series(K, g):
    R = K["R"]
    return [float(x) for x in 0.5 * (R[g, 0] + R[g, 1])]


def pair_costs(K, g):
    """Extra cost if costs doubled: one more round trip per trade, on the same 1x notional, half in each ETF."""
    N, c = K["N"], np.array([0.0002, 0.0002])
    return [float(x) for x in 0.5 * (N[g, 0] * c[0] + N[g, 1] * c[1])]


def single_series(K, g, s):
    return [float(x) for x in K["R"][g, s]]


def single_costs(K, g, s, cost):
    return [float(x) for x in K["N"][g, s] * cost]


def champion_params():
    v = versions(strategies_log()).get("orb-pair@v1")
    return dict(v["params"]) if v else {}


CHALLENGERS = [  # (version, genotype, declared change, why it is a natural challenger)
    ("v2a", 49, {"target_x_range": 1.5}, "a nearer target: more winners, smaller ones"),
    ("v2b", 50, {"trend_filter": None}, "without the 20-day trend filter: more trades"),
    ("v2c", 53, {"target_x_range": None}, "no target: hold every breakout to the 15:55 flatten"),
]


def run(npz=NPZ, log=print) -> dict:
    K = load_kernels(Path(npz))
    dates = K["dates"]
    if dates[-1] != DATASET.split("@")[1]:
        log(f"note: kernels end {dates[-1]}, not {DATASET.split('@')[1]}; dataset key updated")
    dataset = f"daytrade_kernels@{dates[-1]}"
    V, C, H = strategies_log(), challengers_log(), holdout_log()
    sp = E.splits(dates, DEV_END, VAL_END, horizon=1, embargo=EMBARGO)
    test_period = sp["bounds"]["test"]
    for who, fams, why in PRIOR_LOOKS:
        for fam in fams:
            E.touch_holdout(H, dataset, test_period, fam, who, why)
    champ = pair_series(K, CHAMPION_G)
    cp = champion_params()
    results = {"dataset": dataset, "splits": sp["bounds"], "purged_and_embargoed": sp["purged_and_embargoed"], "challengers": []}

    # ---- C1-C3: the live rule's nearest variants (predefined grid neighbours)
    for ver, g, change, why in CHALLENGERS:
        vid = f"orb-pair@{ver}"
        params = dict(cp, **change)
        if vid not in versions(V):
            add_version(V, "orb-pair", ver, family=FAMILY, bot="day-trader", role="challenger", parent="orb-pair@v1",
                        spec=f"orb-pair@v1 with {', '.join(f'{k} = {v}' for k, v in change.items())} ({why}).",
                        params=params, code_ref=f"kernel genotype {g} in tools/daytrade_kernels.py", dataset=dataset,
                        hypothesis="H-006", reason=why, limitations=["kernel replay at 1x notional per ETF, not the exact live sizing"],
                        source="tools/learn_challengers.py")
        actual = sorted(diff_versions({"params": cp}, {"params": params}))
        meta = {"symbols": ["SPY", "QQQ"], "allowed_universe": LIQUID, "extra_cost_series": pair_costs(K, g), "n_trials": 57,
                "selection": "predefined", "selection_note": "a grid neighbour of the live rule; the 2016-2026 history was "
                "seen in the 27 Nov research (holdout register)", "declared_changes": sorted(change), "actual_changes": actual,
                "overlap_note": "the same SPY/QQQ exposure as the champion it would replace"}
        out = E.evaluate(C, H, vid, FAMILY, champ, pair_series(K, g), dates, sp, meta=meta, dataset=dataset)
        _settle(V, vid, out)
        results["challengers"].append(_brief(out))
        log(f"{vid}: {out['decision']} - {out['reason']}")

    # ---- C4: the broad search (Example E) - best development-period Sharpe among every kernel x symbol
    ranked, tried = [], 0
    for g, (fam, p) in enumerate(K["G"]):
        for s, sym in enumerate(K["symbols"]):
            if not K["avail"][g, s] or (fam == "ORB_PAIR" and sym == "QQQ"):
                continue
            r = pair_series(K, g) if fam == "ORB_PAIR" else single_series(K, g, s)
            sh = E.sharpe(E.pick(r, sp["dev"]))
            tried += 1
            if sh is not None:
                ranked.append((sh, g, s, fam, p))
    ranked.sort(key=lambda t: -t[0])
    sh, g, s, fam, p = ranked[0]
    sym = "SPY+QQQ" if fam == "ORB_PAIR" else K["symbols"][s]
    vid = f"search-{fam.lower()}-{sym.lower()}@c4"
    cand = pair_series(K, g) if fam == "ORB_PAIR" else single_series(K, g, s)
    cost = 0.0002 if sym in ("SPY", "QQQ", "IWM", "DIA", "SPY+QQQ") else 0.0004
    dsr_dev = E.deflated_sharpe(E.pick(cand, sp["dev"]), tried)
    if vid not in versions(V):
        add_version(V, f"search-{fam.lower()}-{sym.lower()}", "c4", family=ANY, bot="day-trader", role="challenger",
                    spec=f"{fam} kernel {json.dumps(p)} on {sym}: the best development-period (2016-2020) Sharpe of {tried} "
                         "kernel x symbol combinations", params=dict(p, family=fam, symbol=sym), dataset=dataset,
                    code_ref=f"kernel genotype {g} in tools/daytrade_kernels.py",
                    validation={"dev_sharpe": round(sh, 3), "combinations_searched": tried,
                                "deflated_sharpe_dev": None if dsr_dev is None else round(dsr_dev, 3)},
                    reason="Example E: what a broad search finds when it is judged on its own training data",
                    limitations=["chosen as the maximum of a large search: selection bias expected"],
                    source="tools/learn_challengers.py")
    meta = {"symbols": [sym], "allowed_universe": LIQUID, "n_trials": tried, "selected_through": sp["bounds"]["dev"][1],
            "selection_note": f"best of {tried} on 2016-2020 only", "extra_cost_series": single_costs(K, g, s, cost)
            if fam != "ORB_PAIR" else pair_costs(K, g), "declared_changes": ["family", "symbols", "parameters"],
            "actual_changes": ["family", "symbols", "parameters"], "overlap_note": "different instrument from the champion"}
    out = E.evaluate(C, H, vid, ANY, champ, cand, dates, sp, meta=meta, dataset=dataset)
    _settle(V, vid, out)
    brief = _brief(out)
    brief.update(dev_sharpe=round(sh, 3), searched=tried, deflated_sharpe_dev=None if dsr_dev is None else round(dsr_dev, 3))
    results["challengers"].append(brief)
    log(f"{vid}: dev Sharpe {sh:.2f} (best of {tried}; deflated {dsr_dev:.3f}) -> {out['decision']} - {out['reason']}")
    # what happened to the whole top of the search in the validation years (regression to the mean)
    top = []
    for shd, gg, ss, ff, _ in ranked[:20]:
        rr = pair_series(K, gg) if ff == "ORB_PAIR" else single_series(K, gg, ss)
        top.append({"kernel": f"g{gg} {ff} {'SPY+QQQ' if ff == 'ORB_PAIR' else K['symbols'][ss]}", "dev_sharpe": round(shd, 3),
                    "validation_sharpe": E._r(E.sharpe(E.pick(rr, sp["validation"])), 3)})
    vs = [t["validation_sharpe"] for t in top if t["validation_sharpe"] is not None]
    reg = {"searched": tried, "top": top, "top_dev_avg": round(sum(t["dev_sharpe"] for t in top) / len(top), 3),
           "top_validation_avg": round(sum(vs) / len(vs), 3), "top_negative_in_validation": sum(1 for v in vs if v < 0),
           "note": "the 20 best development-period kernels, measured on 2021-2022 only (the holdout stays sealed)"}
    C.append("search_regression", f"SR-{dataset}", reg, "tools/learn_challengers.py")
    results["search_regression"] = {k: reg[k] for k in ("searched", "top_dev_avg", "top_validation_avg", "top_negative_in_validation")}
    log(f"search regression: top 20 development Sharpe {reg['top_dev_avg']} -> validation {reg['top_validation_avg']} "
        f"({reg['top_negative_in_validation']} of 20 negative)")

    # ---- Example G: stability inside development + validation only (the holdout stays sealed)
    upto = sp["validation"][-1] + 1
    st = E.stability(cand[:upto], dates[:upto], selected_through=DEV_END)
    stc = E.stability(champ[:upto], dates[:upto])
    C.append("stability", f"ST-{vid}@{dataset}", {
        "candidate": vid, "method": st["method"], "window": "252 sessions", "persist": st["persist"], "threshold": 0.0,
        "period": [dates[0], dates[upto - 1]], "below_from": st["below_from"], "yearly": st["yearly"], "unstable": st["unstable"],
        "why": st["why"], "first_half": st["first_half"], "second_half": st["second_half"], "selection": st["selection"],
        "yearly_spread": st["yearly_spread"], "noise_spread": st["noise_spread"],
        "rolling_sharpe_monthly": [[d, E._r(x, 3)] for d, x in st["rolling"]],
        "champion": {"below_from": stc["below_from"], "yearly": stc["yearly"], "unstable": stc["unstable"], "why": stc["why"],
                     "yearly_spread": stc["yearly_spread"], "first_half": stc["first_half"], "second_half": stc["second_half"]},
        "champion_rolling_sharpe_monthly": [[d, E._r(x, 3)] for d, x in stc["rolling"]]}, "tools/learn_challengers.py")
    results["stability"] = {"candidate": vid, "unstable": st["unstable"], "why": st["why"], "champion_unstable": stc["unstable"],
                            "champion_why": stc["why"]}
    log(f"stability {vid}: {'unstable' if st['unstable'] else 'stable'} {st['why']}; live rule: "
        f"{'unstable' if stc['unstable'] else 'stable'} {stc['why']}")

    # ---- walk-forward selection inside development + validation: does picking the best variant each year help?
    folds = E.walk_forward_folds(dates, "2016-12-31", VAL_END, horizon=1, embargo=EMBARGO)
    fam_cands = {f"g{gg} {json.dumps(K['G'][gg][1])}": pair_series(K, gg) for gg, (f, _) in enumerate(K["G"]) if f == "ORB_PAIR"}
    wf = E.walk_forward_select(fam_cands, folds)
    champ_oos = [x for f in folds for x in E.pick(champ, f["test"])]
    rec = {"family": FAMILY, "folds": [f["year"] for f in folds], "embargo": EMBARGO, "picks": wf["picks"], "selection_oos": wf["stats"],
           "champion_same_days": E.stats(champ_oos), "candidates": list(fam_cands),
           "note": "selection among the 6 ORB pair variants by trailing Sharpe, each year 2017-2022; the holdout (2023 onward) "
                   "is not used"}
    C.append("walk_forward", f"WF-{FAMILY}@{dataset}", rec, "tools/learn_challengers.py")
    results["walk_forward"] = {"selection": wf["stats"], "champion": rec["champion_same_days"], "picks": wf["picks"]}
    log(f"walk-forward selection 2017-2022: Sharpe {wf['stats']['sharpe']} vs the fixed live rule {rec['champion_same_days']['sharpe']}")

    # ---- independent risk review of the live champion (its family's holdout was already used: logged again)
    E.touch_holdout(H, dataset, test_period, FAMILY, "risk-review-orb-pair@v1", "independent risk review of the live champion")
    rr = E.risk_review(champ, champ, dates, sp, {"symbols": ["SPY", "QQQ"], "allowed_universe": LIQUID, "n_trials": 57,
                                                  "extra_cost_series": pair_costs(K, CHAMPION_G), "selected_through": "2026-11-26",
                                                  "selection_note": "chosen in the 27 Nov 2026 research on 2016-2026 data",
                                                  "declared_changes": [], "actual_changes": [],
                                                  "overlap_note": "the skill pack trades 30 large US stocks in the same account: "
                                                                  "both are long US large caps on up days"})
    C.append("risk_review", f"RR-orb-pair@v1@{dataset}", dict(rr, subject="orb-pair@v1", dataset=dataset,
             stats={k: E.stats(E.pick(champ, sp[k])) for k in ("dev", "validation", "test")}), "tools/learn_challengers.py")
    failed = [c for c in rr["checks"] if not c["pass"]]
    results["champion_risk_review"] = {"pass": rr["pass"], "failed": [c["check"] for c in failed]}
    log(f"risk review orb-pair@v1: {'pass' if rr['pass'] else 'does not pass: ' + ', '.join(c['check'] for c in failed)}")

    # ---- the only clean test left for the live rule is prospective: criteria registered now, before those sessions
    pc = {"subject": "orb-pair@v1", "from": PROSPECTIVE_FROM, "expected_avg_r": 0.027,
          "expected_note": "the deflated average from the 27 Nov research (57 variants tried); the raw backtest said +0.083R",
          "review_points": [100, 250, 500, 1000], "rule": "z-test of the mean R against the expectation at each review point; "
          "below -1.96 = inconsistent with the research (reported to the owner); 95% lower bound above zero = edge confirmed",
          "excluded": "trades before 7 Dec 2026, because they were seen when these criteria were written", "registered_before_data": True}
    C.append("prospective_criteria", f"PC-orb-pair@v1@from-{PROSPECTIVE_FROM}", pc, "tools/learn_challengers.py")
    L = lessons_log()
    if "L-009" not in fold_lessons(L):
        add_lesson(L, "L-009", title="The live ORB pair rule has no untouched history left: only new sessions can validate it",
                   kind="strategy", category="strategy", subcategory="inadequate testing", bots=["day-trader"],
                   strategies=["orb-pair"], scope="strategy", transferable=True, supporting=[f"RR-orb-pair@v1@{dataset}"],
                   evidence=f"Independent risk review ({dataset}): " + "; ".join(f"{c['check']}: {c['detail']}" for c in failed),
                   confidence="exact for the facts (the rule was chosen on 2016-2026); the size of the edge is uncertain "
                              "(deflated Sharpe below 0.95)",
                   correction="no change to the rule; prospective criteria registered for the sessions from 7 Dec 2026",
                   validation=f"PC-orb-pair@v1@from-{PROSPECTIVE_FROM}: first review at 100 trades",
                   status="UNDER INVESTIGATION", date_recorded="2026-12-04", source="tools/learn_challengers.py")
    if "L-010" not in fold_lessons(L):
        add_lesson(L, "L-010", title="The best of a large search mostly fades out of sample",
                   kind="research", category="strategy", subcategory="overfitting", bots=["day-trader", "long-term"],
                   strategies=["all"], scope="general", transferable=True, supporting=[f"SR-{dataset}", f"EV-{vid}@{dataset}"],
                   evidence=f"Of {tried} day-trading kernel x symbol combinations, the 20 best on 2016-2020 averaged Sharpe "
                            f"{reg['top_dev_avg']} there and {reg['top_validation_avg']} in 2021-2022; {reg['top_negative_in_validation']}"
                            f" of 20 were negative. The very best ({vid}, {sh:.2f}) scored {out['validation']['challenger']['sharpe']}.",
                   confidence=f"20 kernels, two validation years; deflated Sharpe of the best {dsr_dev:.2f}",
                   correction="judge any searched candidate by its deflated Sharpe and on data it was not chosen on",
                   validation="out of sample 2021-2022 (holdout sealed)", status="BACKTESTED", date_recorded="2026-12-04",
                   source="tools/learn_challengers.py")
        set_status(L, "L-010", "OUT-OF-SAMPLE TESTED", "validation years 2021-2022, chosen on 2016-2020 only")
        add_evidence(L, "L-010", "C4", supporting=[f"EV-{vid}@{dataset}"], note=f"{vid}: {out['decision']} ({out['reason']})")
    results["holdout_touches"] = E.holdout_touches(H, dataset, test_period)
    return results


def _settle(V, vid, out):
    cur = versions(V).get(vid, {})
    if out["decision"] == "REJECT" and cur.get("role") != "rejected":
        set_role(V, vid, "rejected", f"{out['decision']}: {out['reason']} ({out['criteria_record']})")
    elif out["decision"].startswith("DEFER") and cur.get("role") != "deferred":
        set_role(V, vid, "deferred", out["reason"])


def _brief(o):
    return {"challenger": o["challenger"], "decision": o["decision"], "reason": o["reason"], "validation_gain": o["validation_gain"],
            "validation": {k: o["validation"][k]["sharpe"] for k in ("champion", "challenger")}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", default=str(NPZ))
    a = ap.parse_args()
    print(json.dumps(run(a.npz), indent=1, default=str)[:3000])
