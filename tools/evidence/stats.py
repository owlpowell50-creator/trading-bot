"""Statistics for the evidence engine. Standard library only.

Reused by import (the canonical implementation of each; see tools/evidence/__init__.py for why):
  sharpe, max_drawdown, total_return, cagr, moments   bot.learn.evaluate
  deflated_sharpe, expected_max_sharpe                bot.learn.evaluate
  mean_diff_p (block bootstrap p of the mean)         bot.learn.evaluate.block_bootstrap_p
  oos_split (purged, embargoed)                       bot.learn.evaluate.splits + the dates in tools/learn_challengers.py
                                                      (the source raises IndexError for a track that stops before, or
                                                      within the embargo after, a boundary; oos_split handles that case
                                                      by calling the same function on padded dates)
  walk_forward (yearly expanding folds)               bot.learn.evaluate.walk_forward_folds
  walk_forward_select                                 bot.learn.evaluate.walk_forward_select
  holm                                                bot.technical.history.holm

Written here because nothing importable exists in the repository:
  sharpe_se, probabilistic_sharpe   the same variance formula bot.learn.evaluate.deflated_sharpe uses inside itself
  min_track_record                  Bailey and Lopez de Prado (2012), extended with the expected maximum of N trials
  sharpe_diff_bootstrap             a paired moving-block interval for the Sharpe difference (tools/fb46/lab.py has one
                                    inline for monthly data inside validate_example; it cannot be called)
  pbo_cscv                          probability of backtest overfitting, combinatorially symmetric cross-validation
                                    (Bailey, Borwein, Lopez de Prado and Zhu 2015)
"""
from __future__ import annotations

import math
import random
from itertools import combinations
from statistics import NormalDist
from typing import Dict, List, Optional

from bot.learn import evaluate as _E
from bot.technical import history as _TH

from . import bar

N01 = NormalDist()
PERIODS = 252

sharpe = _E.sharpe
max_drawdown = _E.max_drawdown
total_return = _E.total_return
cagr = _E.cagr
moments = _E.moments
deflated_sharpe = _E.deflated_sharpe
expected_max_sharpe = _E.expected_max_sharpe
mean_diff_p = _E.block_bootstrap_p
walk_forward_select = _E.walk_forward_select
pick = _E.pick


def _clean(r) -> List[float]:
    return [x for x in r if x is not None]


def volatility(r, periods: int = PERIODS) -> Optional[float]:
    """Annualised standard deviation, the same (population) one the Sharpe ratio divides by."""
    r = _clean(r)
    if len(r) < 2:
        return None
    m = math.fsum(r) / len(r)
    return math.sqrt(math.fsum((x - m) ** 2 for x in r) / len(r)) * math.sqrt(periods)


def sharpe_or_zero(r, periods: int = PERIODS) -> Optional[float]:
    """The Sharpe ratio; 0.0 for a track that never moves (cash), as the FB40 no-trade baseline is scored."""
    r = _clean(r)
    s = sharpe(r, periods)
    if s is None and len(r) >= 20 and max(r) == min(r):
        return 0.0
    return s


def _var_sr(r: List[float]) -> Optional[float]:
    """Variance of the per-period Sharpe estimate with skew and kurtosis, exactly as inside deflated_sharpe."""
    n = len(r)
    if n < 2:
        return None
    m = math.fsum(r) / n
    s = math.sqrt(math.fsum((x - m) ** 2 for x in r) / n)
    if s == 0:
        return None
    sr = m / s
    skew, kurt = moments(r)
    return max((1 - skew * sr + (kurt - 1) / 4 * sr * sr) / (n - 1), 1e-12)


def sharpe_se(r, periods: int = PERIODS) -> Optional[float]:
    """Standard error of the annualised Sharpe ratio."""
    v = _var_sr(_clean(r))
    return None if v is None else math.sqrt(v) * math.sqrt(periods)


def probabilistic_sharpe(r, benchmark_sharpe: float = 0.0, periods: int = PERIODS) -> Optional[float]:
    """Probability that the true Sharpe is above `benchmark_sharpe` (annualised). At 0 this is deflated_sharpe(r, 1)."""
    r = _clean(r)
    se, s = sharpe_se(r, periods), sharpe(r, periods)
    if se is None or s is None or len(r) < 60:
        return None
    return N01.cdf((s - benchmark_sharpe) / se)


def min_track_record_from(sr: float, skew: float, kurt: float, n_trials: int = 1, confidence: Optional[float] = None) -> Optional[float]:
    """Observations needed before a per-period Sharpe `sr` clears `confidence` against the best of n_trials noise tracks:
    1 + (1 - skew*sr + (kurt-1)/4*sr^2) * ((z + E[max of n_trials]) / sr)^2. None when sr is not positive: no length
    would do. With n_trials = 1 this is Bailey and Lopez de Prado's minimum track-record length against zero."""
    confidence = bar.DSR_MIN if confidence is None else confidence
    if sr <= 0:
        return None
    v = max(1 - skew * sr + (kurt - 1) / 4 * sr * sr, 1e-12)
    return 1 + v * ((N01.inv_cdf(confidence) + expected_max_sharpe(n_trials)) / sr) ** 2


def min_track_record(r, n_trials: int = 1, confidence: Optional[float] = None) -> Optional[float]:
    """The same, from a return series: len(r) >= this exactly when deflated_sharpe(r, n_trials) >= confidence."""
    r = _clean(r)
    if len(r) < 2:
        return None
    m = math.fsum(r) / len(r)
    s = math.sqrt(math.fsum((x - m) ** 2 for x in r) / len(r))
    if s == 0:
        return None
    skew, kurt = moments(r)
    return min_track_record_from(m / s, skew, kurt, n_trials, confidence)


def sharpe_diff_bootstrap(a, b, n: Optional[int] = None, block: Optional[int] = None, seed: Optional[int] = None,
                          level: Optional[float] = None, periods: int = PERIODS) -> Optional[dict]:
    """Percentile interval for Sharpe(a) - Sharpe(b) from a paired moving-block bootstrap (the same days are drawn
    for both, in blocks, so their correlation and the clustering of bad days are kept). Defaults: the draws, block
    length and seed of bot.learn.evaluate.block_bootstrap_p, and the level the bar implies. None if too short."""
    n = bar.BOOTSTRAP["n"] if n is None else n
    block = bar.BOOTSTRAP["block"] if block is None else block
    seed = bar.BOOTSTRAP["seed"] if seed is None else seed
    level = bar.CI_LEVEL if level is None else level
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    m = len(pairs)
    if m < 3 * block:
        return None
    xa, xb = [p[0] for p in pairs], [p[1] for p in pairs]
    sa, sb = sharpe_or_zero(xa, periods), sharpe_or_zero(xb, periods)
    if sa is None or sb is None:
        return None
    pa, qa, pb, qb = [0.0], [0.0], [0.0], [0.0]
    for x, y in pairs:
        pa.append(pa[-1] + x)
        qa.append(qa[-1] + x * x)
        pb.append(pb[-1] + y)
        qb.append(qb[-1] + y * y)
    rng = random.Random(seed)
    root = math.sqrt(periods)

    def sr(s1, s2):
        mean = s1 / m
        var = s2 / m - mean * mean
        return mean / math.sqrt(var) * root if var > 1e-18 else 0.0
    diffs = []
    for _ in range(n):
        k = 0
        a1 = a2 = b1 = b2 = 0.0
        while k < m:
            st = rng.randrange(0, m - block + 1)
            en = st + min(block, m - k)
            a1 += pa[en] - pa[st]
            a2 += qa[en] - qa[st]
            b1 += pb[en] - pb[st]
            b2 += qb[en] - qb[st]
            k += en - st
        diffs.append(sr(a1, a2) - sr(b1, b2) if xa != xb else 0.0)
    diffs.sort()
    return {"observed": sa - sb, "lo": diffs[int((1 - level) / 2 * n)], "hi": diffs[min(n - 1, int((1 + level) / 2 * n))],
            "level": level, "n": n, "block": block, "seed": seed, "days": m}


def holm(pvalues: Dict[str, Optional[float]], alpha: Optional[float] = None) -> Dict[str, dict]:
    """Holm-Bonferroni over named p values: {name: {"p", "p_holm", "reject"}}. A test without a p value never rejects."""
    tests = [{"name": k, "p": v} for k, v in pvalues.items()]
    done = _TH.holm(tests) if alpha is None else _TH.holm(tests, alpha)
    return {t["name"]: {"p": t["p"], "p_holm": t["p_holm"], "reject": t["reject"]} for t in done}


def oos_split(dates: List[str]) -> dict:
    """The out-of-sample split the existing protocol uses: development to DEV_END, validation to VAL_END, the rest is the
    holdout; observations at each boundary are purged and embargoed (bot.learn.evaluate.splits)."""
    try:
        return _E.splits(dates, bar.DEV_END, bar.VAL_END, horizon=1, embargo=bar.EMBARGO)
    except IndexError:
        # The source indexes past the end when a track stops before, or within the embargo after, a boundary. Same
        # function on the dates followed by placeholder days after every boundary; the placeholders are then dropped.
        n = len(dates)
        sp = _E.splits(list(dates) + ["9999-12-31"] * (2 * bar.EMBARGO + 2), bar.DEV_END, bar.VAL_END, horizon=1, embargo=bar.EMBARGO)
        dev, val, test = ([i for i in sp[k] if i < n] for k in ("dev", "validation", "test"))
        return {"dev": dev, "validation": val, "test": test,
                "bounds": {"dev": (dates[0], dates[dev[-1]] if dev else None),
                           "validation": (dates[val[0]] if val else None, dates[val[-1]] if val else None),
                           "test": (dates[test[0]] if test else None, dates[-1])},
                "purged_and_embargoed": n - len(dev) - len(val) - len(test)}


def walk_forward(dates: List[str], first_train_end: Optional[str] = None, until: Optional[str] = None) -> list:
    """Yearly expanding folds (bot.learn.evaluate.walk_forward_folds): every calendar year after the first is tested once."""
    first_train_end = first_train_end or f"{dates[0][:4]}-12-31"
    return _E.walk_forward_folds(dates, first_train_end, until or dates[-1], horizon=1, embargo=bar.EMBARGO)


def pbo_cscv(variants: Dict[str, List[float]], blocks: int = 10) -> Optional[dict]:
    """Probability of backtest overfitting. The days are cut into `blocks` equal consecutive blocks; for every way of
    taking half of them as in-sample, the variant with the best in-sample Sharpe is ranked among all variants on the
    other half. PBO is the share of splits in which it lands at or below the out-of-sample median (logit <= 0).
    `blocks` is a setting of the method, not a pass criterion: state it in the protocol if it is not 10."""
    names = sorted(variants)
    if len(names) < 2:
        return None
    lens = {len(variants[k]) for k in names}
    if len(lens) != 1:
        raise ValueError("variants must cover the same days (equal length)")
    if blocks < 2 or blocks % 2:
        raise ValueError("blocks must be an even number, 2 or more")
    T = lens.pop()
    size = T // blocks
    if size < 2:
        return None
    start = T - size * blocks                                      # the earliest remainder is dropped
    part = {}
    for k in names:
        r = variants[k]
        part[k] = [(math.fsum(r[start + j * size:start + (j + 1) * size]),
                    math.fsum(x * x for x in r[start + j * size:start + (j + 1) * size])) for j in range(blocks)]

    def perf(k, idx):
        s1 = sum(part[k][j][0] for j in idx)
        s2 = sum(part[k][j][1] for j in idx)
        cnt = size * len(idx)
        mean = s1 / cnt
        var = s2 / cnt - mean * mean
        return mean / math.sqrt(var) if var > 1e-18 else 0.0
    logits, losers, allb = [], 0, set(range(blocks))
    for ins in combinations(range(blocks), blocks // 2):
        oos = sorted(allb - set(ins))
        best = max(names, key=lambda k: perf(k, ins))
        o = {k: perf(k, oos) for k in names}
        below = sum(1 for k in names if o[k] < o[best])
        ties = sum(1 for k in names if o[k] == o[best])
        rank = below + (ties + 1) / 2                              # 1 = worst, N = best; ties share their average rank
        w = rank / (len(names) + 1)
        logits.append(math.log(w / (1 - w)))
        losers += o[best] < 0
    logits.sort()
    return {"pbo": sum(1 for x in logits if x <= 0) / len(logits), "combinations": len(logits), "blocks": blocks,
            "variants": len(names), "days_used": size * blocks, "median_logit": logits[len(logits) // 2],
            "best_in_sample_lost_out_of_sample": losers / len(logits)}
