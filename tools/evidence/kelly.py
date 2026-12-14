"""Kelly criterion research for a daily return track: how much of the account the track's own history says to put
behind it, how uncertain that is, and what using it would have risked. RECOMMENDATION ONLY.

  * It never sizes an order. Nothing in the bots imports this module.
  * The recommended exposure is always cut to the locked limits (bot.risk_lock.LIMITS: MAX_GROSS_EXPOSURE 100%, long
    only); the Kelly number can only be equal to or below what the limits allow, never above.
  * Any sizing change still goes through the version gate and the owner's approval list (PLAYBOOK, risk lock).

Maths (book chapter 14, continuous version for returns; Thorp 2006, "The Kelly criterion in blackjack, sports betting
and the stock market"):
  growth at exposure f      g(f) = rf + f (mu - rf) - f^2 sigma^2 / 2          (annual, log terms)
  Kelly exposure            f* = (mu - rf) / sigma^2                           (maximises g; g(f*) = rf + SR^2 / 2)
  fraction c of Kelly       keeps c (2 - c) of the extra growth: half Kelly 75%, quarter Kelly 44%
  chance of ever falling to x of the starting value at c x Kelly:   x^(2/c - 1)
     e.g. ever losing half the account: 50% at full Kelly, 12.5% at half, 0.8% at quarter
mu and sigma are the track's annual arithmetic mean and volatility; rf is the cash ETF (BIL) over the same days.
Because f* divides by sigma^2 it is very sensitive to the estimated mean: the block-bootstrap interval of f* is
reported beside it, and is usually wide enough to include zero.

The one-year simulation draws 20-day blocks of the track's own days (seeded), runs them at each exposure and reports the
median growth, the 5th percentile and the share of years with a fall of 8% or more from a peak (the day trader's
drawdown stop, used here as a common yardstick).
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Sequence

from . import bar
from . import foundations as F

PERIODS = 252
FRACTIONS = {"full": 1.0, "half": 0.5, "quarter": 0.25}
SIM_YEARS = 2000
SIM_SEED = 11
DD_YARDSTICK = 0.08


def _limits() -> dict:
    try:
        from bot import risk_lock as RL
        lim = dict(RL.LIMITS)
        return {"max_gross_exposure": float(lim["MAX_GROSS_EXPOSURE"]), "long_only": bool(lim["LONG_ONLY"]),
                "source": "bot.risk_lock.LIMITS"}
    except Exception:  # noqa: BLE001 - fail closed: no leverage, long only
        return {"max_gross_exposure": 1.0, "long_only": True, "source": "fallback (bot.risk_lock unreadable): 100%, long only"}


def kelly_exposure(mu: float, sd: float, rf: float = 0.0) -> Optional[float]:
    """f* = (mu - rf) / sigma^2."""
    return None if sd <= 0 else (mu - rf) / (sd * sd)


def growth(f: float, mu: float, sd: float, rf: float = 0.0) -> float:
    """g(f) = rf + f (mu - rf) - f^2 sigma^2 / 2."""
    return rf + f * (mu - rf) - f * f * sd * sd / 2


def ruin_probability(x: float, c: float) -> Optional[float]:
    """Chance of EVER falling to x (0 < x < 1) of the starting value when betting c x Kelly, c in (0, 2).
    At c >= 2 the growth is not positive and it is certain (1.0)."""
    if not 0 < x < 1 or c <= 0:
        return None
    return 1.0 if c >= 2 else x ** (2 / c - 1)


def _moments(x: List[float], c: List[float]) -> tuple:
    mu = F.mean(x) * PERIODS
    rf = F.mean(c) * PERIODS
    sd = F.stdev(x) * math.sqrt(PERIODS)
    return mu, sd, rf


def _blocks(rng, n: int, length: int, block: int) -> List[int]:
    idx = []
    while len(idx) < length:
        st = rng.randrange(0, n - block + 1)
        idx.extend(range(st, st + min(block, length - len(idx))))
    return idx


def kelly_ci(x: List[float], c: List[float], draws: Optional[int] = None, block: Optional[int] = None,
             seed: Optional[int] = None, level: float = 0.95) -> Optional[dict]:
    draws = bar.BOOTSTRAP["n"] if draws is None else draws
    block = bar.BOOTSTRAP["block"] if block is None else block
    seed = bar.BOOTSTRAP["seed"] if seed is None else seed
    n = len(x)
    if n < 3 * block:
        return None
    rng = random.Random(seed)
    vals = []
    for _ in range(draws):
        idx = _blocks(rng, n, n, block)
        mu, sd, rf = _moments([x[i] for i in idx], [c[i] for i in idx])
        vals.append(kelly_exposure(mu, sd, rf) or 0.0)
    vals.sort()
    return {"lo": F.percentile(vals, (1 - level) / 2), "hi": F.percentile(vals, (1 + level) / 2), "level": level,
            "share_at_or_below_zero": sum(1 for v in vals if v <= 0) / draws, "draws": draws, "block": block, "seed": seed}


def simulate_year(x: List[float], c: List[float], f: float, years: int = SIM_YEARS, seed: int = SIM_SEED,
                  block: int = 20) -> Optional[dict]:
    """One-year outcomes at exposure f: each day earns f * r + (1 - f) * cash (f > 1 borrows at the cash rate)."""
    n = len(x)
    if n < 3 * block:
        return None
    rng = random.Random(seed)
    out, dds = [], 0
    for _ in range(years):
        e = peak = 1.0
        worst = 0.0
        for i in _blocks(rng, n, PERIODS, block):
            e *= 1 + f * x[i] + (1 - f) * c[i]
            if e <= 0:
                e, worst = 0.0, -1.0
                break
            peak = max(peak, e)
            worst = min(worst, e / peak - 1)
        out.append(e - 1)
        dds += worst <= -DD_YARDSTICK
    return {"median": F.percentile(out, 0.5), "p05": F.percentile(out, 0.05), "p95": F.percentile(out, 0.95),
            "share_years_with_8pct_fall": dds / years, "years": years, "seed": seed}


def analyse(r: Sequence[float], rf=None, name: str = "", *, draws: Optional[int] = None, sim_years: int = SIM_YEARS) -> dict:
    """The Kelly study for one track. `recommended` is the quarter-Kelly exposure, floored at 0 and capped at the
    locked limit; it is a research recommendation, not a size."""
    pairs = [(float(a), float(b if b is not None else 0.0)) for a, b in zip(r, rf if rf is not None else [0.0] * len(r))
             if a is not None]
    x, c = [p[0] for p in pairs], [p[1] for p in pairs]
    lim = _limits()
    base = {"name": name, "days": len(x), "limits": lim,
            "rule": "recommendation only: never above the locked limits; any sizing change goes through the version "
                    "gate and the owner's approval list"}
    if len(x) < 252:
        return dict(base, kelly=None, why="fewer than 252 days")
    mu, sd, rf_a = _moments(x, c)
    fstar = kelly_exposure(mu, sd, rf_a)
    sr = (mu - rf_a) / sd if sd > 0 else None
    rows = {}
    for k, frac in FRACTIONS.items():
        f = None if fstar is None else frac * fstar
        capped = None if f is None else max(0.0 if lim["long_only"] else -lim["max_gross_exposure"], min(f, lim["max_gross_exposure"]))
        rows[k] = {"fraction_of_kelly": frac, "exposure": f, "exposure_within_limits": capped,
                   "cut_by_limits": f is not None and capped is not None and abs(capped - f) > 1e-12,
                   "growth_annual": None if f is None else growth(f, mu, sd, rf_a),
                   "growth_at_capped": None if capped is None else growth(capped, mu, sd, rf_a),
                   "vol_annual": None if f is None else abs(f) * sd,
                   "chance_ever_down_50pct": None if f is None or fstar <= 0 else ruin_probability(0.5, frac),
                   "chance_ever_down_8pct": None if f is None or fstar <= 0 else ruin_probability(1 - DD_YARDSTICK, frac),
                   "one_year": None if f is None or f <= 0 else simulate_year(x, c, f, years=sim_years)}
    rows["as_run"] = {"fraction_of_kelly": None if not fstar else 1 / fstar, "exposure": 1.0,
                      "growth_annual": growth(1.0, mu, sd, rf_a), "vol_annual": sd,
                      "one_year": simulate_year(x, c, 1.0, years=sim_years)}
    rec = rows["quarter"]["exposure_within_limits"]
    return dict(base, mu_annual=mu, vol_annual=sd, rf_annual=rf_a, sharpe=sr, kelly=fstar,
                kelly_ci=kelly_ci(x, c, draws=draws), rows=rows,
                recommended=None if rec is None else max(0.0, rec),
                why=("no positive edge over cash: Kelly says hold none of it" if fstar is not None and fstar <= 0 else
                     "quarter Kelly, capped at the locked limits (the estimate of the mean is too uncertain for more)"))
