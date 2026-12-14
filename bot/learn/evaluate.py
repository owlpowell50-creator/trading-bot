"""
evaluate.py - walk-forward splits, the holdout register, champion vs challenger, and the independent risk review.
Standard library only (it runs where the bots run). Simulated evaluation: it never changes a live rule.

Walk-forward: chronological development / validation / test periods. Observations whose outcome window crosses into
the next period are purged from the earlier one, and the first `embargo` observations of the later one are skipped,
so no label leaks across a boundary. The test period is the holdout: every look at it is written to the holdout
register, and a second look by any challenger in the same family is reported as reuse (the holdout is then no longer
independent evidence for that family).

Champion vs challenger: the acceptance criteria are written to the log BEFORE the challenger is measured (their hash
is kept), the validation period decides whether the holdout is touched at all, and the independent risk review
recomputes everything from the raw return series (it is never given the challenger's own summary). The best possible
verdict is RECOMMEND: promotion needs the owner's approval (core.set_role).
"""
from __future__ import annotations

import math
import random
from statistics import NormalDist, fmean, pstdev

from .core import Log, canon, digest, now_utc

N01 = NormalDist()


# ------------------------------------------------------------------------------------------------ metrics
def sharpe(r: list, periods: int = 252) -> float | None:
    r = [x for x in r if x is not None]
    if len(r) < 20:
        return None
    s = pstdev(r)
    return fmean(r) / s * math.sqrt(periods) if s > 0 else None


def max_drawdown(r: list) -> float:
    eq, peak, worst = 1.0, 1.0, 0.0
    for x in r:
        if x is None:
            continue
        eq *= 1 + x
        peak = max(peak, eq)
        worst = min(worst, eq / peak - 1)
    return worst


def total_return(r: list) -> float:
    eq = 1.0
    for x in r:
        if x is not None:
            eq *= 1 + x
    return eq - 1


def cagr(r: list, periods: int = 252) -> float | None:
    n = len([x for x in r if x is not None])
    if n < periods / 4:
        return None
    return (1 + total_return(r)) ** (periods / n) - 1


def moments(r: list) -> tuple[float, float]:
    r = [x for x in r if x is not None]
    m, s = fmean(r), pstdev(r)
    if s == 0:
        return 0.0, 3.0
    skew = fmean([((x - m) / s) ** 3 for x in r])
    kurt = fmean([((x - m) / s) ** 4 for x in r])
    return skew, kurt


def expected_max_sharpe(n_trials: int) -> float:
    """Expected maximum of n_trials standard normal Sharpe estimates (Bailey & Lopez de Prado), in z units."""
    if n_trials <= 1:
        return 0.0
    g = 0.5772156649
    return (1 - g) * N01.inv_cdf(1 - 1 / n_trials) + g * N01.inv_cdf(1 - 1 / (n_trials * math.e))


def deflated_sharpe(r: list, n_trials: int, periods: int = 252) -> float | None:
    """Probability that the true Sharpe is above what the best of n_trials pure-noise strategies would show."""
    r = [x for x in r if x is not None]
    if len(r) < 60:
        return None
    s = pstdev(r)
    if s == 0:
        return None
    sr = fmean(r) / s                                   # per period
    skew, kurt = moments(r)
    var_sr = (1 - skew * sr + (kurt - 1) / 4 * sr * sr) / (len(r) - 1)
    sr0 = math.sqrt(max(var_sr, 1e-12)) * expected_max_sharpe(n_trials)
    return N01.cdf((sr - sr0) / math.sqrt(max(var_sr, 1e-12)))


def block_bootstrap_p(a: list, b: list, n: int = 2000, block: int = 20, seed: int = 7) -> float | None:
    """One-sided p-value that mean(a - b) <= 0, from a moving-block bootstrap of the daily differences."""
    d = [x - y for x, y in zip(a, b) if x is not None and y is not None]
    if len(d) < 3 * block:
        return None
    rng = random.Random(seed)
    m0 = fmean(d)
    centred = [x - m0 for x in d]
    hits = 0
    for _ in range(n):
        s, k = 0.0, 0
        while k < len(d):
            st = rng.randrange(0, len(d) - block + 1)
            take = centred[st:st + block][:len(d) - k]
            s += sum(take)
            k += len(take)
        if s / len(d) >= m0:
            hits += 1
    return (hits + 1) / (n + 1)


def stats(r: list, periods: int = 252) -> dict:
    rr = [x for x in r if x is not None]
    return {"n": len(rr), "sharpe": _r(sharpe(rr, periods)), "cagr": _r(cagr(rr, periods)), "total": _r(total_return(rr)),
            "maxdd": _r(max_drawdown(rr)), "mean": _r(fmean(rr), 6) if rr else None}


def _r(x, k=4):
    return None if x is None else round(x, k)


# ------------------------------------------------------------------------------------------------ walk-forward
def splits(dates: list, dev_end: str, val_end: str, horizon: int = 1, embargo: int = 5) -> dict:
    """Index lists for development, validation and test. An observation i covers outcomes up to i + horizon - 1:
    those overlapping the next period are purged; the next period starts `embargo` observations later."""
    n = len(dates)
    b1 = next((i for i, d in enumerate(dates) if d > dev_end), n)
    b2 = next((i for i, d in enumerate(dates) if d > val_end), n)
    dev = list(range(0, max(0, b1 - (horizon - 1))))
    val = list(range(min(n, b1 + embargo), max(b1 + embargo, b2 - (horizon - 1))))
    test = list(range(min(n, b2 + embargo), n))
    return {"dev": dev, "validation": val, "test": test,
            "bounds": {"dev": (dates[0], dates[dev[-1]] if dev else None),
                       "validation": (dates[val[0]] if val else None, dates[val[-1]] if val else None),
                       "test": (dates[test[0]] if test else None, dates[-1])},
            "purged_and_embargoed": n - len(dev) - len(val) - len(test)}


def pick(r: list, idx: list) -> list:
    return [r[i] for i in idx]


def touch_holdout(H: Log, dataset: str, period: tuple, family: str, who: str, purpose: str) -> dict:
    prior = [x for x in H.load() if x["data"]["dataset"] == dataset and tuple(x["data"]["period"]) == tuple(period)
             and x["data"]["family"] == family]
    rec, _ = H.append("holdout_touch", f"HO-{dataset}-{period[0]}-{family}-{who}",
                      {"dataset": dataset, "period": list(period), "family": family, "by": who, "purpose": purpose,
                       "prior_touches_in_family": len(prior)}, "bot/learn/evaluate.py")
    return rec


def holdout_touches(H: Log, dataset: str, period: tuple, family: str | None = None) -> int:
    return len([x for x in H.load() if x["data"]["dataset"] == dataset and tuple(x["data"]["period"]) == tuple(period)
                and (family is None or x["data"]["family"] == family)])


# ------------------------------------------------------------------------------------------------ independent risk review
def risk_review(cand: list, champ: list, dates: list, sp: dict, meta: dict, cand_excess: list | None = None) -> dict:
    """Independent of the proposal: recomputes from raw daily returns and the declared facts in `meta`
    (symbols, allowed universe, cost series, selection window, declared parameter changes, actual diff).
    `cand_excess` (optional, same days) is the candidate's return minus the risk-free rate: when given, every
    Sharpe-type check (double costs, deflated Sharpe, development vs later years) uses it, as the Sharpe ratio is
    defined over cash (book chapter 8); drawdown and calendar-year checks always use the raw returns."""
    checks = []
    sx = cand if cand_excess is None else cand_excess

    def add(name, ok, detail):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    full_dd, champ_dd = max_drawdown(cand), max_drawdown(champ)
    lim = meta.get("max_drawdown_limit", -0.20)
    add("drawdown", full_dd >= lim and full_dd >= champ_dd - meta.get("dd_tolerance", 0.05),
        f"worst fall {full_dd:.1%} (champion {champ_dd:.1%}, limit {lim:.0%})")
    syms = meta.get("symbols", [])
    add("concentration", len(syms) >= meta.get("min_symbols", 1), f"{len(syms)} symbol(s): {', '.join(syms)}")
    add("exposure overlap", True, meta.get("overlap_note", "no overlap declared with the other bot"))
    cost = meta.get("extra_cost_series")
    if cost:
        c2 = [x - c if x is not None else None for x, c in zip(sx, cost)]
        s2 = sharpe(pick(c2, sp["validation"] + sp["test"]))
        add("transaction costs (double)", s2 is not None and s2 > 0, f"Sharpe after doubling costs {s2 if s2 is None else round(s2, 2)}")
    else:
        add("transaction costs (double)", False, "no cost series given: cannot check")
    allowed = set(meta.get("allowed_universe", []))
    add("liquidity", not allowed or set(syms) <= allowed, "all symbols in the liquid universe" if not allowed or set(syms) <= allowed
        else f"outside the universe: {sorted(set(syms) - allowed)}")
    n_trials = meta.get("n_trials", 1)
    dsr = deflated_sharpe(pick(sx, sp["test"]), n_trials) if sp["test"] else None
    add("model risk / overfitting", dsr is not None and dsr >= meta.get("dsr_min", 0.95),
        f"deflated Sharpe on the holdout {dsr if dsr is None else round(dsr, 3)} with {n_trials} trials")
    is_s, oos_s = sharpe(pick(sx, sp["dev"])), sharpe(pick(sx, sp["validation"] + sp["test"]))
    if is_s is not None and is_s <= 0:
        add("development vs later years", False, f"Sharpe {is_s:.2f} in development (2016-2020), "
            f"{oos_s if oos_s is None else round(oos_s, 2)} after: the record rests on the later years only")
    else:
        decay = None if (is_s is None or oos_s is None) else oos_s / is_s
        add("development vs later years", decay is not None and decay >= 0.5,
            f"Sharpe {is_s if is_s is None else round(is_s, 2)} in development, {oos_s if oos_s is None else round(oos_s, 2)} "
            "after" + ("" if decay is None else f" (kept {decay:.0%})"))
    sel = meta.get("selected_through")
    if meta.get("selection") == "predefined":
        add("data leakage", True, "a predefined variant: no data was used to pick it" +
            (f" ({meta['selection_note']})" if meta.get("selection_note") else ""))
    else:
        add("data leakage", sel is not None and sel <= sp["bounds"]["dev"][1],
            f"chosen with data up to {sel}; development ends {sp['bounds']['dev'][1]}" +
            (f" ({meta['selection_note']})" if meta.get("selection_note") else ""))
    yrs = {}
    for d, x in zip(dates, cand):
        if x is not None:
            yrs.setdefault(d[:4], []).append(x)
    worst_year = min(((y, total_return(v)) for y, v in yrs.items()), key=lambda t: t[1]) if yrs else (None, None)
    add("worst case", worst_year[1] is None or worst_year[1] > meta.get("worst_year_limit", -0.25),
        f"worst calendar year {worst_year[0]}: {worst_year[1]:.1%}" if worst_year[0] else "no data")
    add("operational", not meta.get("needs"), "needs: " + ", ".join(meta["needs"]) if meta.get("needs") else "no new data, keys or order types")
    declared, actual = set(meta.get("declared_changes", [])), set(meta.get("actual_changes", []))
    add("unintended changes", declared == actual, f"declared {sorted(declared)}, found {sorted(actual)}")
    return {"pass": all(c["pass"] for c in checks), "checks": checks, "reviewer": "evaluate.risk_review (independent of the proposal)"}


# ------------------------------------------------------------------------------------------------ champion vs challenger
DEFAULT_CRITERIA = {"min_validation_sharpe_gain": 0.10, "min_test_sharpe_gain": 0.0, "max_bootstrap_p": 0.05,
                    "max_dd_worse_by": 0.05, "min_test_days": 250, "max_prior_test_touches": 0,
                    "risk_review": "must pass every check"}


def evaluate(C: Log, H: Log, name: str, family: str, champ: list, cand: list, dates: list, sp: dict,
             criteria: dict | None = None, meta: dict | None = None, dataset: str = "dataset") -> dict:
    """Register criteria first, then measure; touch the holdout only if validation passes."""
    crit = dict(DEFAULT_CRITERIA, **(criteria or {}))
    meta = meta or {}
    crec, _ = C.append("criteria", f"CR-{name}@{dataset}", {"challenger": name, "family": family, "criteria": crit,
                                                             "criteria_hash": digest({"c": crit}), "written_before_evaluation": True,
                                                             "dataset": dataset}, "bot/learn/evaluate.py")
    dev = {"champion": stats(pick(champ, sp["dev"])), "challenger": stats(pick(cand, sp["dev"]))}
    val = {"champion": stats(pick(champ, sp["validation"])), "challenger": stats(pick(cand, sp["validation"]))}
    out = {"challenger": name, "family": family, "criteria_record": crec["id"], "development": dev, "validation": val,
           "bounds": sp["bounds"], "dataset": dataset, "evaluated_at": now_utc(), "meta": {k: v for k, v in meta.items()
                                                                                            if k != "extra_cost_series"}}
    gain = (val["challenger"]["sharpe"] or -9) - (val["champion"]["sharpe"] or -9)
    out["validation_gain"] = round(gain, 3)
    if gain < crit["min_validation_sharpe_gain"]:
        out.update(decision="REJECT", reason=f"validation Sharpe gain {gain:+.2f} below {crit['min_validation_sharpe_gain']:+.2f}; "
                                              "the holdout was not touched", test=None, risk_review=None)
    else:
        period = sp["bounds"]["test"]
        prior = holdout_touches(H, dataset, period, family)
        touch_holdout(H, dataset, period, family, name, "champion/challenger test")
        test = {"champion": stats(pick(champ, sp["test"])), "challenger": stats(pick(cand, sp["test"]))}
        p = block_bootstrap_p(pick(cand, sp["test"]), pick(champ, sp["test"]))
        tg = (test["challenger"]["sharpe"] or -9) - (test["champion"]["sharpe"] or -9)
        rr = risk_review(cand, champ, dates, sp, meta)
        fails = []
        if prior > crit["max_prior_test_touches"]:
            fails.append(f"the holdout was already used {prior} time(s) in this family: not independent evidence")
        if test["challenger"]["n"] < crit["min_test_days"]:
            fails.append(f"only {test['challenger']['n']} test days")
        if tg < crit["min_test_sharpe_gain"]:
            fails.append(f"test Sharpe gain {tg:+.2f}")
        if p is None or p > crit["max_bootstrap_p"]:
            fails.append(f"bootstrap p {p if p is None else round(p, 3)} above {crit['max_bootstrap_p']}")
        if (test["challenger"]["maxdd"] or 0) < (test["champion"]["maxdd"] or 0) - crit["max_dd_worse_by"]:
            fails.append("worse drawdown")
        if not rr["pass"]:
            fails.append("risk review: " + "; ".join(c["check"] for c in rr["checks"] if not c["pass"]))
        insufficient = [f for f in fails if f.startswith("only") or "not independent" in f]
        decision = "RECOMMEND (owner approval needed)" if not fails else ("DEFER" if fails == insufficient else "REJECT")
        out.update(decision=decision, reason="all criteria met" if not fails else "; ".join(fails), test=test,
                   test_gain=round(tg, 3), bootstrap_p=None if p is None else round(p, 4), risk_review=rr,
                   prior_test_touches=prior)
    C.append("evaluation", f"EV-{name}@{dataset}", out, "bot/learn/evaluate.py", ref=crec["id"])
    return out


def walk_forward_folds(dates: list, first_train_end: str, until: str, horizon: int = 1, embargo: int = 5) -> list:
    """Expanding-window yearly folds inside the data up to `until`: train on everything before the fold's year
    (outcomes crossing the boundary purged), test on that year after an embargo."""
    years = sorted({d[:4] for d in dates if first_train_end < d <= until})
    folds = []
    for y in years:
        b = next(i for i, d in enumerate(dates) if d[:4] >= y)
        e = max(i for i, d in enumerate(dates) if d[:4] == y and d <= until)
        folds.append({"year": y, "train": list(range(0, max(0, b - (horizon - 1)))), "test": list(range(b + embargo, e + 1))})
    return folds


def walk_forward_select(cands: dict, folds: list, metric=sharpe) -> dict:
    """Test the selection process itself: at each fold pick the candidate with the best training-window metric and
    keep only its next-year (out-of-sample) returns. The chained record is what choosing that way would have earned."""
    chained, picks = [], []
    for f in folds:
        scores = {k: metric(pick(v, f["train"])) for k, v in cands.items()}
        best = max(scores, key=lambda k: -99 if scores[k] is None else scores[k])
        oos = pick(cands[best], f["test"])
        picks.append({"year": f["year"], "picked": best, "train_sharpe": _r(scores[best], 3), "oos_sharpe": _r(sharpe(oos), 3)})
        chained += oos
    return {"picks": picks, "chained": chained, "stats": stats(chained)}


def stability(r: list, dates: list, window: int = 252, threshold: float = 0.0, persist: int = 126,
              selected_through: str | None = None) -> dict:
    """Method S1 (4 Dec 2026). Unstable when any of these holds:
      (a) fewer than two thirds of the calendar years have the sign of the whole period;
      (b) the later half keeps less than half of the first half's Sharpe, or the first half lost and the later half won;
      (c) for a candidate chosen on data up to `selected_through`: after that date it keeps less than half of the
          Sharpe it showed while being chosen.
    Also reported, not judged: the first date after which the rolling one-year Sharpe stayed below `threshold` for
    `persist` sessions, and the spread of the yearly Sharpe ratios against the spread that noise alone gives a
    one-year estimate (about 1.0)."""
    roll = []
    for i in range(window, len(r) + 1):
        roll.append((dates[i - 1], sharpe(r[i - window:i])))
    broke = None
    for k, (d, x) in enumerate(roll):
        if x is not None and x < threshold and k + persist <= len(roll) and \
                all((y is None or y < threshold) for _, y in roll[k:k + persist]):
            broke = d
            break
    yrs = {}
    for d, x in zip(dates, r):
        if x is not None:
            yrs.setdefault(d[:4], []).append(x)
    yearly = {y: _r(sharpe(v), 2) for y, v in sorted(yrs.items())}
    whole = sharpe(r)
    sign = 1 if (whole or 0) >= 0 else -1
    vals = [v for v in yearly.values() if v is not None]
    same = sum(1 for v in vals if (v >= 0) == (sign > 0))
    h = len(r) // 2
    s1, s2 = sharpe(r[:h]), sharpe(r[h:])
    why = []
    if vals and same < 2 / 3 * len(vals):
        why.append(f"only {same} of {len(vals)} years had the sign of the whole period")
    if s1 is not None and s1 > 0 and (s2 is None or s2 / s1 < 0.5):
        why.append(f"the later half kept {max((s2 or 0) / s1, 0):.0%} of the first half's Sharpe ({s1:.2f} -> {s2 if s2 is None else round(s2, 2)})")
    if s1 is not None and s1 <= 0 < (s2 or 0):
        why.append(f"it lost in the first half ({s1:.2f}) and won in the later half ({s2:.2f}): the record rests on the later years")
    sel = None
    if selected_through:
        a = [x for d, x in zip(dates, r) if d <= selected_through]
        b = [x for d, x in zip(dates, r) if d > selected_through]
        sa, sb = sharpe(a), sharpe(b)
        sel = {"through": selected_through, "sharpe_while_chosen": _r(sa, 3), "sharpe_after": _r(sb, 3)}
        if sa is not None and sa > 0 and (sb is None or sb / sa < 0.5):
            why.append(f"after it was chosen (on data to {selected_through}) it kept {max((sb or 0) / sa, 0):.0%} of its Sharpe "
                       f"({sa:.2f} -> {sb if sb is None else round(sb, 2)})")
    spread = pstdev(vals) if len(vals) > 1 else None
    return {"method": "S1", "rolling": roll[::21], "below_from": broke, "persist": persist, "yearly": yearly,
            "first_half": _r(s1, 3), "second_half": _r(s2, 3), "selection": sel, "yearly_spread": _r(spread, 2),
            "noise_spread": 1.0, "unstable": bool(why), "why": why}


def prospective_check(rs: list, expected: float, reviews_at=(100, 250, 500, 1000)) -> dict:
    """Pre-registered prospective test of a live rule: at each review point, is the mean R consistent with what the
    research expected (z-test at 95%), and is the edge confirmed (95% lower bound above zero)? No verdict before
    the first review point."""
    n = len(rs)
    res = {"trades": n, "expected_avg_r": expected, "review_points": list(reviews_at)}
    if n < 2:
        return dict(res, verdict=f"collecting: {n} trades, first review at {reviews_at[0]}")
    m = fmean(rs)
    sd = (sum((x - m) ** 2 for x in rs) / (n - 1)) ** 0.5
    se = sd / math.sqrt(n) if sd > 0 else None
    res.update(avg_r=round(m, 3), ci95=None if se is None else [round(m - 1.96 * se, 3), round(m + 1.96 * se, 3)])
    due = [k for k in reviews_at if n >= k]
    if not due:
        return dict(res, verdict=f"collecting: {n} trades, first review at {reviews_at[0]} (no verdict before then)")
    z = None if se is None else (m - expected) / se
    res["z_vs_expected"] = None if z is None else round(z, 2)
    if z is not None and z < -1.96:
        v = f"INCONSISTENT with the research at {due[-1]} trades: report to the owner"
    elif se is not None and m - 1.96 * se > 0:
        v = f"edge confirmed at {due[-1]} trades (95% lower bound above zero)"
    else:
        v = f"consistent with the research at {due[-1]} trades, edge not yet confirmed"
    return dict(res, verdict=v)
