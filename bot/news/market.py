"""
bot/news/market.py - observed market reactions, event studies and price scenarios.

Observed and estimated numbers are kept apart:
  observed   the last verified close and its timestamp, the move since the last close before the event, and the
             abnormal part of that move against SPY (market model: return - (alpha + beta x SPY return), alpha and beta
             from the 250 to 30 sessions before the event)
  estimated  (a) a volatility band: price x exp(+-1 x daily volatility x sqrt(horizon)) - about two chances in three
             if returns were normal; a description of typical noise, never a forecast or a trading range
             (b) event-conditional scenarios: the 20th / 50th / 80th percentiles of the cumulative abnormal moves after
             PAST comparable events (at least 8), applied to the pre-event close: bear / base / bull. Selection, regime
             change and small samples apply; they are scenario illustrations, not calibrated forecasts
If prices or a large enough sample are missing, the answer is PRICE RANGE NOT ESTIMABLE, not a guess.
"""
from __future__ import annotations

import math
from statistics import median

import numpy as np

MIN_SAMPLE = 8
HORIZONS = {"next session": 1, "one week": 5, "one month": 20}


def series(bars: list) -> tuple[list[str], np.ndarray]:
    d = [b[0] for b in bars]
    c = np.array([b[1] for b in bars], float)
    return d, c


def rets(closes: np.ndarray) -> np.ndarray:
    r = np.full(len(closes), np.nan)
    r[1:] = closes[1:] / closes[:-1] - 1
    return r


def first_index_on_or_after(dates: list[str], day: str) -> int | None:
    for i, d in enumerate(dates):
        if d >= day:
            return i
    return None


def market_model(ri: np.ndarray, rm: np.ndarray, end: int, start: int):
    """alpha, beta, residual sd on [start, end) (index range), or None with too few points."""
    x, y = rm[start:end], ri[start:end]
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 60:
        return None
    x, y = x[ok], y[ok]
    b = float(np.cov(y, x, ddof=1)[0, 1] / np.var(x, ddof=1)) if np.var(x) > 0 else 1.0
    a = float(y.mean() - b * x.mean())
    sd = float(np.std(y - (a + b * x), ddof=2))
    return a, b, sd


def aligned(bars_i: list, bars_m: list):
    """Two price series on the dates both have."""
    mi = {b[0]: b[1] for b in bars_i}
    mm = {b[0]: b[1] for b in bars_m}
    dates = sorted(set(mi) & set(mm))
    ci = np.array([mi[d] for d in dates]); cm = np.array([mm[d] for d in dates])
    return dates, rets(ci), rets(cm), ci


def reaction(ticker: str, bars_i: list, bars_m: list, event_day: str) -> dict | None:
    """Observed move from the last close before the event day to the latest close, total and abnormal vs SPY."""
    if not bars_i or not bars_m:
        return None
    dates, ri, rm, ci = aligned(bars_i, bars_m)
    k = first_index_on_or_after(dates, event_day)
    if k is None or k < 31:
        return None
    mm = market_model(ri, rm, max(1, k - 30), max(1, k - 250))
    if mm is None:
        return None
    a, b, sd = mm
    ar = ri[k:] - (a + b * rm[k:])
    car = float(np.nansum(ar))
    n = len(ar)
    return {"ticker": ticker, "event_day": dates[k], "pre_event_close": float(ci[k - 1]), "pre_event_date": dates[k - 1],
            "last_close": float(ci[-1]), "last_date": dates[-1], "sessions_since": n,
            "total": float(ci[-1] / ci[k - 1] - 1), "abnormal": car, "beta": b,
            "z": car / (sd * math.sqrt(n)) if sd > 0 and n else None, "day0_abnormal": float(ar[0]) if n else None}


def event_study(ticker: str, bars_i: list, bars_m: list, event_days: list[str], horizons=(1, 5, 20),
                exclude: str | None = None) -> dict:
    """Cumulative abnormal returns after past events of the same kind. Events whose windows overlap the previous
    event, or that lack 250 earlier sessions, are left out (and counted)."""
    dates, ri, rm, ci = aligned(bars_i, bars_m)
    out = {"ticker": ticker, "events_offered": len(event_days), "used": [], "skipped": {}}
    cars = {h: [] for h in horizons}
    last_k = -10 ** 9
    for day in sorted(event_days):
        if exclude and day >= exclude:
            out["skipped"][day] = "the event being analysed (or later): never part of its own sample"
            continue
        k = first_index_on_or_after(dates, day)
        if k is None or k < 251:
            out["skipped"][day] = "not enough price history before it"
            continue
        if k + max(horizons) > len(dates):
            out["skipped"][day] = "window not complete yet"
            continue
        if k - last_k < max(horizons):
            out["skipped"][day] = "overlaps the previous event's window"
            continue
        mm = market_model(ri, rm, k - 30, k - 250)
        if mm is None:
            out["skipped"][day] = "estimation window too thin"
            continue
        a, b, sd = mm
        ar = ri[k:k + max(horizons)] - (a + b * rm[k:k + max(horizons)])
        for h in horizons:
            cars[h].append(float(np.nansum(ar[:h])))
        out["used"].append(dates[k])
        last_k = k
    out["n"] = len(out["used"])
    out["stats"] = {}
    for h in horizons:
        x = np.array(cars[h])
        if len(x):
            out["stats"][h] = {"mean": float(x.mean()), "median": float(np.median(x)), "p20": float(np.percentile(x, 20)),
                               "p80": float(np.percentile(x, 80)), "sd": float(x.std(ddof=1)) if len(x) > 1 else None,
                               "share_positive": float((x > 0).mean()), "abs_median": float(np.median(np.abs(x)))}
    out["cars"] = {h: [round(v, 5) for v in cars[h]] for h in horizons}
    return out


def raw_event_moves(bars: list, event_days: list[str], exclude: str | None = None) -> dict:
    """For macro releases: the asset's own move on past release days, in units of its trailing 60-session
    volatility (direction is not estimable without the consensus forecast, which no authorized source here gives)."""
    d, c = series(bars)
    r = rets(c)
    zs, moves, used = [], [], []
    for day in sorted(event_days):
        if exclude and day >= exclude:
            continue
        k = first_index_on_or_after(d, day)
        if k is None or k < 61 or d[k] != day:
            continue
        sd = float(np.nanstd(r[k - 60:k], ddof=1))
        if not sd:
            continue
        moves.append(float(r[k])); zs.append(abs(float(r[k])) / sd); used.append(day)
    res = {"n": len(used), "used": used}
    if used:
        res.update({"median_abs_move": float(median(abs(m) for m in moves)), "p80_abs_move": float(np.percentile(np.abs(moves), 80)),
                    "median_abs_z": float(median(zs)), "share_up": float(np.mean([m > 0 for m in moves]))})
    return res


def volatility(bars: list, n: int = 60) -> float | None:
    d, c = series(bars)
    r = rets(c)[-n:]
    r = r[np.isfinite(r)]
    return float(np.std(r, ddof=1)) if len(r) >= 20 else None


def pre_event(bars: list, day: str) -> tuple[str, float] | None:
    """The last verified close before the first session that can react (the anchor of event scenarios)."""
    prior = [b for b in bars if b[0] < day]
    return (prior[-1][0], float(prior[-1][1])) if prior else None


def scenarios(ticker: str, bars: list, study: dict | None, react: dict | None, pre: tuple | None = None) -> dict:
    """Everything the price section of a report needs, or PRICE RANGE NOT ESTIMABLE with the reason. Event scenarios
    are anchored on the pre-event close: from the observed reaction when there is one, otherwise (the event came after
    the last close) on the last verified close before the first session that can react."""
    if not bars:
        return {"ticker": ticker, "estimable": False, "reason": "no verified price data for this instrument"}
    d, c = series(bars)
    last, last_date = float(c[-1]), d[-1]
    sd = volatility(bars)
    out = {"ticker": ticker, "estimable": True, "current": {"price": last, "as_of_close": last_date,
                                                            "source": "Alpaca daily bar, SIP, split and dividend adjusted"},
           "observed": react, "daily_vol": sd, "vol_bands": {}, "event_conditional": None}
    if sd:
        for name, h in HORIZONS.items():
            w = sd * math.sqrt(h)
            out["vol_bands"][name] = {"low": last * math.exp(-w), "high": last * math.exp(w), "sigma_pct": w}
    anchor = (react["pre_event_date"], react["pre_event_close"]) if react else pre
    if study and study.get("n", 0) >= MIN_SAMPLE and anchor:
        base = anchor[1]
        ec = {}
        for name, h in HORIZONS.items():
            st = (study.get("stats") or {}).get(h)
            if not st:
                continue
            ec[name] = {"bear": base * (1 + st["p20"]), "base": base * (1 + st["median"]), "bull": base * (1 + st["p80"]),
                        "bear_car": st["p20"], "base_car": st["median"], "bull_car": st["p80"], "n": study["n"]}
        out["event_conditional"] = ec or None
        out["event_conditional_basis"] = (f"{study['n']} past comparable events of {ticker} (abnormal moves vs SPY, "
                                          f"market model); prices are the pre-event close ({base:.2f} on {anchor[0]}) x "
                                          f"(1 + that percentile); market moves come on top"
                                          + ("" if react else "; made before the first session that can react"))
    elif study is not None:
        out["event_conditional_basis"] = (f"PRICE RANGE NOT ESTIMABLE for the event itself: {study.get('n', 0)} usable past "
                                          f"comparable events (at least {MIN_SAMPLE} needed)")
    if not sd:
        out["estimable"] = False
        out["reason"] = "fewer than 20 daily returns: no volatility estimate"
    return out


def regime(spy_bars: list, day: str) -> dict | None:
    """The market's state when the event happened, from SPY closes up to the session before `day` (no look-ahead):
    trend (close against its 200-session average) and calm or stress (20-session volatility against the past year)."""
    d, c = series([b for b in spy_bars if b[0] < day])
    if len(c) < 260:
        return None
    r = rets(c)[1:]
    vol20 = float(np.std(r[-20:], ddof=1) * math.sqrt(252))
    past = [float(np.std(r[i - 20:i], ddof=1) * math.sqrt(252)) for i in range(len(r) - 252, len(r) + 1)]
    pct = sum(v <= vol20 for v in past) / len(past)
    ma200 = float(np.mean(c[-200:]))
    return {"as_of": d[-1], "spy_close": float(c[-1]), "above_200d": bool(c[-1] > ma200), "ma200": ma200,
            "vol20_annual": vol20, "vol20_percentile_1y": pct,
            "label": f"SPY {'above' if c[-1] > ma200 else 'below'} its 200-session average; 20-session volatility "
                     f"{vol20:.0%} a year, higher than {pct:.0%} of the past year ({'stress' if pct >= 0.8 else 'calm' if pct <= 0.3 else 'normal'})"}
