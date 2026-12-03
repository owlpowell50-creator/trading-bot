"""
Walk-forward family ranking: which strategy family would have done best if, at every census, you had picked that
family's 10 best bots using ONLY the data up to that day and held them until the next census?

Chaining those holding periods gives each family a track record in which every month is out of sample: no month is
used both to choose bots and to judge them. Families are then ranked by a rule written down before the results were
seen (see RULE). The number of families tried is counted (deflated Sharpe), and each pick is compared month by month
with the passive benchmark (Rip Van Winkle: buy and hold, same costs and expenses).

Used for the long-term ecosystem (evolution/analysis.py) and the day-trading ecosystem (evolution/daytrade.py).
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

from .metrics import bot_metrics, deflated_sharpe, score_bots

RULE = ("Rank families by the Sharpe ratio of their walk-forward (out-of-sample) monthly returns over the whole test. "
        "A family qualifies only if it beat cash and its worst fall was smaller than 50%. The top three qualifiers are "
        "the picks. Ties and near-ties are reported, not broken by looking at the sealed period.")


def family_tracks(M, fam, census_k, cash_m, k=10, min_months=24, families=None, fixed_picks=None, alive_at=None):
    """M: (T, n) monthly equity levels (NaN before birth and after death; the equity at death is the last value).
    fam: (n,) family label per bot. census_k: month indices where selection happens. alive_at: optional
    {month index: (n,) bool} of the bots alive on the census day (otherwise: a value in that month; that also
    counts a bot that died earlier in the same month).
    Returns ({family: (T,) monthly returns, NaN before the first pick}, {family: [(month, [bot ids])]})."""
    T, n = M.shape
    with np.errstate(all="ignore"):
        R = M[1:] / M[:-1] - 1
    fams = list(families) if families is not None else list(dict.fromkeys(fam.tolist()))
    out = {f: np.full(T, np.nan) for f in fams}
    picks = {f: [] for f in fams}
    census_k = sorted(int(x) for x in census_k if x < T - 1)
    if fixed_picks is not None:                 # same bots, another equity series (e.g. after tax)
        for f, lst in fixed_picks.items():
            if f not in out:
                continue
            for j, (k0, top) in enumerate(lst):
                k1 = lst[j + 1][0] if j + 1 < len(lst) else T - 1
                top = np.asarray(top, int)
                for kk in range(k0 + 1, k1 + 1):
                    r = R[kk - 1, top]
                    out[f][kk] = float(np.mean(np.where(np.isfinite(r), r, cash_m[kk])))
            picks[f] = lst
        return out, picks
    for ci, k0 in enumerate(census_k):
        k1 = census_k[ci + 1] if ci + 1 < len(census_k) else T - 1
        alive = np.isfinite(M[k0]) if alive_at is None or k0 not in alive_at else (np.isfinite(M[k0]) & alive_at[k0])
        hist = np.isfinite(M[: k0 + 1]).sum(0)
        elig = np.flatnonzero(alive & (hist >= min_months + 1))
        if len(elig) == 0:
            continue
        met = bot_metrics(M[: k0 + 1, elig], cash_m[: k0 + 1], None)
        sc = score_bots(met)
        for f in fams:
            mine = np.flatnonzero(fam[elig] == f)
            if len(mine) == 0:
                continue
            top = elig[mine[np.argsort(-sc[mine])[:k]]]
            picks[f].append((k0, top.tolist()))
            for kk in range(k0 + 1, k1 + 1):
                r = R[kk - 1, top]
                r = np.where(np.isfinite(r), r, cash_m[kk])          # after a bot dies its slot sits in cash
                out[f][kk] = float(np.mean(r))
    return out, picks


def track_stats(r, cash_m, bench=None):
    """r: monthly returns (NaN = not invested yet). Stats on the months where r exists."""
    ok = np.isfinite(r)
    if ok.sum() < 12:
        return None
    x, c = r[ok], cash_m[ok]
    eq = np.cumprod(1 + x)
    yrs = len(x) / 12
    ex = x - c
    sd = ex.std(ddof=1)
    out = {"months": int(len(x)), "cagr": float(eq[-1] ** (1 / yrs) - 1), "vol": float(x.std(ddof=1) * math.sqrt(12)),
           "sharpe": float(ex.mean() / sd * math.sqrt(12)) if sd > 0 else 0.0,
           "maxdd": float((eq / np.maximum.accumulate(eq) - 1).min()), "win_months": float((x > 0).mean()),
           "cash_cagr": float(np.prod(1 + c) ** (1 / yrs) - 1)}
    if bench is not None:
        b = bench[ok]
        good = np.isfinite(b)
        d = x[good] - b[good]
        sdd = d.std(ddof=1)
        out["excess_vs_bench_pa"] = float(d.mean() * 12)
        out["t_vs_bench"] = float(d.mean() / sdd * math.sqrt(len(d))) if sdd > 0 else 0.0
        out["p_vs_bench"] = float(1 - NormalDist().cdf(out["t_vs_bench"]))
        be = np.cumprod(1 + b[good])
        out["bench_cagr"] = float(be[-1] ** (1 / (len(d) / 12)) - 1)
    return out


def rank(tracks, cash_m, mes_dates, bench=None, split_date=None, titles=None, extra_tracks=None):
    """Stats for every family, the pick by RULE, and the same stats before/after split_date (reported only).
    extra_tracks: {name: (T,) returns} shown alongside (e.g. a live bot's backtest) but never picked; they are cut to
    the months the families cover, so every row is measured over the same window."""
    rows = []
    allt = dict(tracks)
    for name, r in allt.items():
        st = track_stats(r, cash_m, bench)
        if st is None:
            continue
        row = {"family": name, "title": (titles or {}).get(name, name), **st}
        if split_date is not None:
            pre = np.array([d < split_date for d in mes_dates])
            for tag, mask in (("before", pre), ("after", ~pre)):
                rr = np.where(mask, r, np.nan)
                s2 = track_stats(rr, cash_m, None if bench is None else np.where(mask, bench, np.nan))
                row[tag] = s2
        rows.append(row)
    N = max(len(rows), 2)
    for row in rows:
        row["deflated_sharpe"] = float(deflated_sharpe(np.array([row["sharpe"]]), np.array([row["months"]]), N)[0])
    rows.sort(key=lambda x: -x["sharpe"])
    qual = [x for x in rows if x["cagr"] > x["cash_cagr"] and x["maxdd"] > -0.5]
    picks = [x["family"] for x in qual[:3]]
    for row in rows:
        row["rank"] = rows.index(row) + 1
        row["picked"] = row["family"] in picks
    extra = []
    allr = [np.asarray(r, float) for r in tracks.values()]
    cover = np.any([np.isfinite(r) for r in allr], axis=0) if allr else None
    for name, r in (extra_tracks or {}).items():
        if cover is not None:                       # same months as the families, so the numbers compare
            r = np.where(cover, np.asarray(r, float), np.nan)
        st = track_stats(r, cash_m, bench)
        if st is None:
            continue
        row = {"family": name, "title": (titles or {}).get(name, name), **st}
        if split_date is not None:
            pre = np.array([d < split_date for d in mes_dates])
            for tag, mask in (("before", pre), ("after", ~pre)):
                row[tag] = track_stats(np.where(mask, r, np.nan), cash_m, None if bench is None else np.where(mask, bench, np.nan))
        extra.append(row)
    return {"rule": RULE, "families_tried": len(rows), "rows": rows, "picks": picks, "reference": extra}
