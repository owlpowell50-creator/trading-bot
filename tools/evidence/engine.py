"""evaluate(): every statistic and the verdict for one strategy track against its benchmark. run(): the same for a
registered protocol, recorded on the registry. Standard library only; nothing here reads market data or trades.

Inputs are dicts of ISO date -> daily return. `strategy_returns` is NET of the protocol's stated cost; `costs` is that
stated cost per day (what was subtracted), so the track at k times the cost is net - (k - 1) * cost, the "double costs"
formula of tools/fb40_daytrade.py.

The verdict (three words, nothing else):
  pass                   every criterion holds
  rejected               a risk limit was broken (worst fall, worst year: more data cannot undo it), or the track is
                         full length (the years the bar asks for, and at least its minimum track-record length) and
                         a criterion that could be computed fails
  insufficient evidence  anything else: a required input is missing, the track is shorter than the years the bar asks
                         for or than its minimum track-record length, or a check of the risk review has nothing to
                         work on (no days after the development period, a holdout too short, a protocol that does
                         not say how its variant was chosen). Never a pass, and never a disproof.

"rejected" feeds the list of disproven ideas, so it is kept for full-length tracks that failed. Both words mean no trade.

existing_bar repeats the verdict without the one criterion this engine adds to standard S40 (the deflated Sharpe at the
repository-wide trial count), so a reader can see when that addition alone decides. The stricter verdict stays the
result; which count the bar uses is the owner's decision.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional

from bot.learn import evaluate as _E

from . import bar, errorbars as EB, registry, regimes, stats as S

ROOT = Path(__file__).resolve().parents[2]
COST_MULTIPLES = (0, 1, 2, 3)
RISK_REVIEW_FACTS = ("symbols", "min_symbols", "allowed_universe", "overlap_note", "selection", "selection_note",
                     "selected_through", "needs", "declared_changes", "actual_changes")
NOT_ASSESSED = ["S40 E7 (live or shadow paper trades consistent with the expectation): not a property of a historical test",
                "probability of backtest overfitting: reported when variants are supplied; the repository has no threshold for it",
                "whether the track is really out of sample: the protocol must say how it was produced (known_biases, risk_review_facts)"]


# Checks of bot.learn.evaluate.risk_review that fail when their input does not exist -> what is missing. The review
# itself says "pass: False" for them; the engine reports them as unknown (see _review_unknowns).
REVIEW_INPUTS = {
    "transaction costs (double)": "risk review, transaction costs: at least 20 days after the development period",
    "model risk / overfitting": "risk review, model risk: a holdout (after {val_end}) long enough for a deflated Sharpe ratio (60 days)",
    "development vs later years": "risk review, development vs later years: at least 20 days in the development period and 20 after the development period",
    "data leakage": "risk review, data leakage: the protocol must say how the variant was chosen (risk_review_facts: selection 'predefined', or selected_through)",
}
EXISTING_BAR_LEAVES_OUT = ("dsr_global_min",)
_GLOBAL_COUNT_MISSING = "the global trial count (pass global_trials, or use global_trial_count())"


def _review_unknowns(r: List[float], dates: List[str], sp: dict, meta: dict) -> Dict[str, str]:
    """Checks the risk review cannot make on this track: {check name: what is missing}. Each test below calls the same
    function on the same days as the review does, so the two cannot disagree about what is computable."""
    out = {}
    oos = sp["validation"] + sp["test"]
    cost = meta.get("extra_cost_series")
    if cost and _E.sharpe(_E.pick([x - c for x, c in zip(r, cost)], oos)) is None:
        out["transaction costs (double)"] = REVIEW_INPUTS["transaction costs (double)"]
    if not sp["test"] or _E.deflated_sharpe(_E.pick(r, sp["test"]), meta.get("n_trials", 1)) is None:
        out["model risk / overfitting"] = REVIEW_INPUTS["model risk / overfitting"].format(val_end=bar.VAL_END)
    dev_s, oos_s = _E.sharpe(_E.pick(r, sp["dev"])), _E.sharpe(_E.pick(r, oos))
    if dev_s is None or (dev_s > 0 and oos_s is None):
        out["development vs later years"] = REVIEW_INPUTS["development vs later years"]
    if meta.get("selection") != "predefined" and meta.get("selected_through") is None:
        out["data leakage"] = REVIEW_INPUTS["data leakage"]
    return out


def _decide(rows: List[dict], missing: List[str], say) -> tuple:
    """(verdict, reasons) from the criteria rows and the missing inputs. A track that fails a "sample" row is short:
    its evidence rows cannot reject it, only a broken limit can."""
    short = any(x["kind"] == "sample" and x["holds"] is False for x in rows)
    failed = [x for x in rows if x["holds"] is False]
    hard = [x for x in failed if x["kind"] == "limit" or (x["kind"] == "evidence" and not short)]
    unknown = [x for x in rows if x["holds"] is None]
    if not failed and not unknown and not missing:
        return "pass", []
    if hard:
        return "rejected", [say(x) for x in hard]
    return "insufficient evidence", [say(x) for x in failed] + [f"{x['name']}: not computable" for x in unknown]


def global_trial_count(registry_path: Path = registry.REGISTRY, root: Optional[Path] = None) -> dict:
    """Every trial the repository has run: tools.research_index (seven registries) plus the trials declared on the
    evidence registry. {"total", "research_index", "evidence_registry", "by_unit", "complete", "problems"}; total is None when the
    index cannot be imported or a registry it reads is missing, because a lower bound would flatter the result."""
    out = {"total": None, "research_index": None, "evidence_registry": None, "by_unit": None, "complete": False, "problems": []}
    try:
        from tools import research_index as RI
    except ImportError as e:
        out["problems"].append(f"tools.research_index is not importable: {e}")
        return out
    ix = RI.build(Path(root or ROOT))
    out["research_index"] = ix["trials"]["total"]
    out["by_unit"] = ix["trials"].get("by_unit")           # variants, tracks, simulated bots...: the count mixes units
    out["complete"] = bool(ix["trials"]["complete"])
    out["problems"] += list(ix["problems"])
    counted_there = any(str(v).endswith("evidence/registry.jsonl") for v in RI.SOURCES.values())
    out["evidence_registry"] = 0 if counted_there else registry.registered_trials(registry_path)
    if out["complete"]:
        out["total"] = out["research_index"] + out["evidence_registry"]
    return out


def _track(r: List[float], sr_series: List[float]) -> dict:
    return {"total_return": S.total_return(r), "cagr": S.cagr(r), "volatility": S.volatility(r),
            "sharpe": S.sharpe_or_zero(sr_series), "sharpe_se": S.sharpe_se(sr_series), "worst_fall": S.max_drawdown(r)}


def _segment(dates, r, b, rx, bx, idx) -> dict:
    if not idx:
        return {"days": 0, "first": None, "last": None, "strategy_return": None, "benchmark_return": None,
                "strategy_sharpe": None, "benchmark_sharpe": None}
    return {"days": len(idx), "first": dates[idx[0]], "last": dates[idx[-1]],
            "strategy_return": S.total_return(S.pick(r, idx)), "benchmark_return": S.total_return(S.pick(b, idx)),
            "strategy_sharpe": S.sharpe(S.pick(rx, idx)), "benchmark_sharpe": S.sharpe_or_zero(S.pick(bx, idx))}


def _minus(a, b):
    return None if a is None or b is None else a - b


def evaluate(strategy_returns: Dict[str, float], benchmark_returns: Dict[str, float], *, bot: str, family_trials: int,
             global_trials: Optional[int] = None, criteria: Optional[dict] = None, costs: Optional[Dict[str, float]] = None,
             risk_free: Optional[Dict[str, float]] = None, variants: Optional[Dict[str, Dict[str, float]]] = None,
             vix: Optional[Dict[str, float]] = None, yield_10y: Optional[Dict[str, float]] = None,
             yield_3m: Optional[Dict[str, float]] = None,
             risk_review_facts: Optional[dict] = None, bootstrap_n: Optional[int] = None, bootstrap_seed: Optional[int] = None,
             pbo_blocks: int = 10) -> dict:
    """All statistics and the verdict. Required for a pass: costs, global_trials and risk_review_facts (each missing
    one makes the verdict "insufficient evidence"). criteria default to bar.default_criteria(bot); stricter is allowed,
    looser raises ValueError. risk_free (daily) is taken off both tracks before every Sharpe-type statistic. variants
    (name -> date -> return) adds the probability of backtest overfitting and a walk-forward selection. vix and yield_10y
    (date -> level) add regime tables. See the module docstring for the verdict and README for every output field."""
    criteria = bar.default_criteria(bot) if criteria is None else dict(criteria)
    problems = bar.check_criteria(criteria, bot)
    if problems:
        raise ValueError("; ".join(problems))
    if not isinstance(family_trials, int) or isinstance(family_trials, bool) or family_trials < 1:
        raise ValueError("family_trials must be a whole number, 1 or more")
    if global_trials is not None and (not isinstance(global_trials, int) or isinstance(global_trials, bool) or global_trials < 1):
        raise ValueError("global_trials must be a whole number, 1 or more, or None when it is not known")
    if global_trials is not None and global_trials < family_trials:
        raise ValueError(f"global_trials ({global_trials}) is below family_trials ({family_trials}): the global count includes the family")
    dates = sorted(set(strategy_returns) & set(benchmark_returns))
    if not dates:
        raise ValueError("the strategy and the benchmark share no dates")
    r = [float(strategy_returns[d]) for d in dates]
    b = [float(benchmark_returns[d]) for d in dates]
    bad = [d for d, x, y in zip(dates, r, b) if not (math.isfinite(x) and math.isfinite(y))]
    if bad:
        raise ValueError(f"{len(bad)} day(s) have a return that is not a finite number (first: {bad[0]})")
    if risk_free is not None:
        gap = [d for d in dates if d not in risk_free]
        if gap:
            raise ValueError(f"risk_free has no value for {len(gap)} of the {len(dates)} days (first: {gap[0]})")
        rx = [x - risk_free[d] for x, d in zip(r, dates)]
        bx = [x - risk_free[d] for x, d in zip(b, dates)]
    else:
        rx, bx = r, b
    n = len(dates)
    conf = criteria["min_track_record_confidence"]
    missing: List[str] = []

    boot = {k: v for k, v in (("n", bootstrap_n), ("seed", bootstrap_seed)) if v is not None}
    strategy, benchmark = _track(r, rx), _track(b, bx)
    interval = S.sharpe_diff_bootstrap(rx, bx, n=bootstrap_n, seed=bootstrap_seed, level=criteria["sharpe_diff_ci_level"])
    rf_list = [risk_free[d] for d in dates] if risk_free is not None else None
    error_bars = {"strategy": EB.summary(r, rf_list, n=bootstrap_n, seed=bootstrap_seed),        # reporting only
                  "benchmark": EB.summary(b, rf_list, n=bootstrap_n, seed=bootstrap_seed)}
    excess = {"total_return": strategy["total_return"] - benchmark["total_return"],
              "cagr": _minus(strategy["cagr"], benchmark["cagr"]), "sharpe_diff": _minus(strategy["sharpe"], benchmark["sharpe"]),
              "sharpe_diff_interval": interval, "mean_diff_p": S.mean_diff_p(r, b, **boot)}
    dsr_f = S.deflated_sharpe(rx, family_trials)
    dsr_g = None if global_trials is None else S.deflated_sharpe(rx, global_trials)
    if global_trials is None:
        missing.append(_GLOBAL_COUNT_MISSING)
    mtr = {"confidence": conf, "sample_days": n, "days_vs_zero": S.min_track_record(rx, 1, conf),
           "days_at_family_trials": S.min_track_record(rx, family_trials, conf),
           "days_at_global_trials": None if global_trials is None else S.min_track_record(rx, global_trials, conf)}

    by_year: Dict[str, List[int]] = {}
    for i, d in enumerate(dates):
        by_year.setdefault(d[:4], []).append(i)
    years = {y: {"days": len(ix), "strategy_return": S.total_return(S.pick(r, ix)), "benchmark_return": S.total_return(S.pick(b, ix)),
                 "strategy_sharpe": S.sharpe(S.pick(rx, ix))} for y, ix in sorted(by_year.items())}
    worst_y = min(years, key=lambda y: (years[y]["strategy_return"], y))
    calendar = {"years": years, "positive_years": sum(1 for v in years.values() if v["strategy_return"] > 0),
                "worst_year": {"year": worst_y, "return": years[worst_y]["strategy_return"]}}

    folds = S.walk_forward(dates)
    segments = [dict(_segment(dates, r, b, rx, bx, f["test"]), year=f["year"], train_days=len(f["train"])) for f in folds]
    sp = S.oos_split(dates)
    oos_idx = sp["validation"] + sp["test"]
    split = {"bounds": {k: list(v) for k, v in sp["bounds"].items()}, "purged_and_embargoed": sp["purged_and_embargoed"],
             "development": _segment(dates, r, b, rx, bx, sp["dev"]), "validation": _segment(dates, r, b, rx, bx, sp["validation"]),
             "holdout": _segment(dates, r, b, rx, bx, sp["test"]), "out_of_sample": _segment(dates, r, b, rx, bx, oos_idx)}
    dev_s, oos_s = split["development"]["strategy_sharpe"], split["out_of_sample"]["strategy_sharpe"]
    split["sharpe_kept_out_of_sample"] = oos_s / dev_s if dev_s and oos_s is not None and dev_s > 0 else None

    pbo, selection = None, None
    if variants:
        common = [d for d in dates if all(d in v for v in variants.values())]
        mat = {k: [float(v[d]) for d in common] for k, v in variants.items()}
        pbo = S.pbo_cscv(mat, blocks=pbo_blocks)
        vf = S.walk_forward(common) if common else []
        if vf:
            sel = S.walk_forward_select(mat, vf)
            selection = {"picks": sel["picks"], "stats": sel["stats"], "days": len(sel["chained"])}

    cost_sens = None
    if costs is None:
        missing.append("the daily cost series at the stated cost (costs)")
    else:
        c = [float(costs.get(d, 0.0)) for d in dates]
        if any(x < 0 for x in c):
            raise ValueError("costs must not be negative")
        cost_sens = {"days_with_cost": sum(1 for x in c if x > 0), "stated_cost_total": sum(c), "multiples": {}}
        for k in COST_MULTIPLES:
            rk = [x + (1 - k) * y for x, y in zip(r, c)]
            rkx = [x + (1 - k) * y for x, y in zip(rx, c)]
            cost_sens["multiples"][f"{k}x"] = {"sharpe": S.sharpe_or_zero(rkx), "total_return": S.total_return(rk), "cagr": S.cagr(rk),
                                               "worst_fall": S.max_drawdown(rk)}
        if cost_sens["days_with_cost"] == 0:
            missing.append("a cost series that is not all zero (sensitivity to costs cannot be shown without one)")

    review, review_cannot = None, {}
    if risk_review_facts is None:
        missing.append("the declared facts for the independent risk review (risk_review_facts)")
    elif not sp["dev"]:
        missing.append(f"days in the development period (to {bar.DEV_END}): the risk review compares it with the later years")
    else:
        meta = {k: v for k, v in risk_review_facts.items() if k in RISK_REVIEW_FACTS}
        meta.update(n_trials=family_trials, max_drawdown_limit=criteria["worst_fall_limit"], dsr_min=criteria["dsr_family_min"],
                    worst_year_limit=criteria["worst_year_limit"])
        if costs is not None:
            meta["extra_cost_series"] = [float(costs.get(d, 0.0)) for d in dates]
        review = _E.risk_review(r, b, dates, sp, meta, cand_excess=rx)
        review_cannot = _review_unknowns(rx, dates, sp, meta)

    src = bar.criteria_sources()
    rows: List[dict] = []

    def add(name, kind, value, threshold, holds, rule):
        rows.append({"name": name, "kind": kind, "value": value, "threshold": threshold, "holds": holds, "rule": rule,
                     "source": src[name]})

    def ge(v, t):
        return None if v is None else v >= t

    def gt(v, t):
        return None if v is None else v > t
    add("min_track_years", "sample", len(years), criteria["min_track_years"], len(years) >= criteria["min_track_years"],
        "calendar years in the track >= threshold")
    sr = strategy["sharpe"]
    if sr is None:
        add("min_track_record_confidence", "sample", n, None, None, "days >= minimum track-record length (too few days for a Sharpe ratio)")
        missing.append("enough days to compute a Sharpe ratio (20)")
    elif mtr["days_vs_zero"] is None:
        add("min_track_record_confidence", "evidence", n, None, False, "the Sharpe ratio is zero or less: no track length would establish it")
    else:
        add("min_track_record_confidence", "sample", n, mtr["days_vs_zero"], n >= mtr["days_vs_zero"],
            f"days in the track >= minimum track-record length against zero at {conf:.0%} confidence")
    add("dsr_family_min", "evidence", dsr_f, criteria["dsr_family_min"], ge(dsr_f, criteria["dsr_family_min"]),
        f"deflated Sharpe at {family_trials} family trial(s) >= threshold")
    add("dsr_global_min", "evidence", dsr_g, criteria["dsr_global_min"], ge(dsr_g, criteria["dsr_global_min"]),
        f"deflated Sharpe at {global_trials} global trial(s) >= threshold")
    add("sharpe_gain_vs_benchmark_min", "evidence", excess["sharpe_diff"], criteria["sharpe_gain_vs_benchmark_min"],
        ge(excess["sharpe_diff"], criteria["sharpe_gain_vs_benchmark_min"]), "Sharpe minus the benchmark's Sharpe >= threshold")
    add("sharpe_diff_ci_level", "evidence", None if interval is None else interval["lo"], 0.0,
        None if interval is None else interval["lo"] > 0,
        f"lower end of the {criteria['sharpe_diff_ci_level']:.0%} block-bootstrap interval of the Sharpe difference > 0")
    add("worst_fall_limit", "limit", strategy["worst_fall"], criteria["worst_fall_limit"],
        gt(strategy["worst_fall"], criteria["worst_fall_limit"]), "worst fall > limit")
    add("worst_year_limit", "limit", calendar["worst_year"]["return"], criteria["worst_year_limit"],
        gt(calendar["worst_year"]["return"], criteria["worst_year_limit"]), "worst calendar year > limit")
    s2 = None if cost_sens is None or cost_sens["days_with_cost"] == 0 else cost_sens["multiples"]["2x"]["sharpe"]
    add("sharpe_at_double_costs_above", "evidence", s2, criteria["sharpe_at_double_costs_above"],
        gt(s2, criteria["sharpe_at_double_costs_above"]), "Sharpe at twice the stated cost > threshold")
    review_holds, review_failed = None, []
    if review is not None:
        failed_checks = [c["check"] for c in review["checks"] if not c["pass"]]
        if s2 is None:                                               # no usable cost series: that check cannot be made
            review_cannot.setdefault("transaction costs (double)", "risk review, transaction costs: a cost series that is not all zero")
        review_cannot = {k: v for k, v in review_cannot.items() if k in failed_checks}
        review_failed = [c for c in failed_checks if c not in review_cannot]
        review_holds = False if review_failed else (None if review_cannot else True)
        missing += [v for v in review_cannot.values() if v not in missing]
    add("risk_review_must_pass", "evidence", None if review is None else review["pass"], True, review_holds,
        "every check of bot.learn.evaluate.risk_review passes")
    if interval is None:
        missing.append(f"enough days for the block bootstrap ({3 * bar.BOOTSTRAP['block']})")
    if dsr_f is None and sr is not None:
        missing.append("enough days for a deflated Sharpe ratio (60)")

    def say(x):
        if x["name"] == "risk_review_must_pass" and review is not None:
            return "risk_review_must_pass: failed " + "; ".join(review_failed)
        if x["name"] == "min_track_record_confidence" and x["kind"] == "sample":
            return (f"min_track_record_confidence: the track has {n} days; its Sharpe ratio needs {mtr['days_vs_zero']:.0f} "
                    f"to be told from zero at {conf:.0%} confidence")
        return f"{x['name']}: {x['rule']} (value {x['value']}, threshold {x['threshold']})"
    verdict, reasons = _decide(rows, missing, say)
    ex_verdict, ex_reasons = _decide([x for x in rows if x["name"] not in EXISTING_BAR_LEAVES_OUT],
                                     [m for m in missing if m != _GLOBAL_COUNT_MISSING], say)

    return {"sample": {"first": dates[0], "last": dates[-1], "days": n, "years": n / S.PERIODS, "calendar_years": len(years),
                       "unmatched_strategy_days": len(set(strategy_returns) - set(dates)),
                       "unmatched_benchmark_days": len(set(benchmark_returns) - set(dates))},
            "inputs": {"bot": bot, "family_trials": family_trials, "global_trials": global_trials, "costs": costs is not None,
                       "risk_free": risk_free is not None, "variants": len(variants) if variants else 0, "vix": vix is not None,
                       "yield_10y": yield_10y is not None, "risk_review_facts": risk_review_facts is not None,
                       "bootstrap": None if interval is None else {k: interval[k] for k in ("n", "block", "seed", "level")}},
            "strategy": strategy, "benchmark": benchmark, "excess": excess,
            "probabilistic_sharpe": S.probabilistic_sharpe(rx), "error_bars": error_bars,
            "deflated_sharpe": {"family": {"trials": family_trials, "value": dsr_f}, "global": {"trials": global_trials, "value": dsr_g}},
            "min_track_record": mtr, "calendar_years": calendar, "walk_forward": {"segments": segments, "selection": selection},
            "split": split, "pbo": pbo, "regimes": regimes.by_regime(dates, r, b, vix=vix, yield_10y=yield_10y, yield_3m=yield_3m),
            "cost_sensitivity": cost_sens, "risk_review": review, "criteria": rows, "missing": missing,
            "verdict": verdict, "reasons": reasons,
            "existing_bar": {"verdict": ex_verdict, "reasons": ex_reasons, "leaves_out": list(EXISTING_BAR_LEAVES_OUT)},
            "not_assessed": list(NOT_ASSESSED)}


def run(protocol_id: str, strategy_returns: Dict[str, float], benchmark_returns: Dict[str, float], *,
        registry_path: Path = registry.REGISTRY, root: Optional[Path] = None, global_trials: Optional[int] = None,
        index_root: Optional[Path] = None, code_commit: Optional[str] = None, **inputs) -> dict:
    """Evaluate a REGISTERED protocol and append its result to the registry. The bot, the criteria and the risk-review
    facts come from the protocol; the family trial count is every trial registered in its family so far; the global
    count is global_trial_count() unless given. Before anything is computed: the protocol must be on the registry
    (UnregisteredProtocol), must not have a result yet (ResultAlreadyRecorded), and its data files must still have
    their registered sha256 (DataChanged). `inputs` are evaluate()'s: costs, risk_free, variants, vix, yield_10y,
    yield_3m, bootstrap_n, bootstrap_seed, pbo_blocks. Returns the evaluation with "protocol_id"."""
    taken = {"bot", "criteria", "family_trials", "risk_review_facts"} & set(inputs)
    if taken:
        raise TypeError(f"{sorted(taken)} come from the registered protocol and cannot be passed to run()")
    registry_path = Path(registry_path)
    protocol = registry.get_protocol(protocol_id, registry_path)
    if any(x["protocol_id"] == protocol_id for x in registry.results(registry_path)):
        raise registry.ResultAlreadyRecorded(f"{protocol_id} already has a result; a rerun is a new protocol")
    changed = registry.check_data(protocol, root)
    if changed:
        raise registry.DataChanged("; ".join(changed))
    spec = protocol["spec"]
    counts = None
    if global_trials is None:
        counts = global_trial_count(registry_path, root=index_root)
        global_trials = counts["total"]
    ev = evaluate(strategy_returns, benchmark_returns, bot=spec["bot"], criteria=spec["criteria"],
                  family_trials=registry.family_trials(registry_path, spec["trial_family"]["name"]), global_trials=global_trials,
                  risk_review_facts=spec.get("risk_review_facts"), **inputs)
    ev["protocol_id"] = protocol_id
    ev["trial_counts"] = counts
    registry.record_result(protocol_id, ev, registry_path, root=root, code_commit=code_commit)
    return ev
