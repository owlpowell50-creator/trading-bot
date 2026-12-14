"""Candles as numbers, and the rule-based pattern labels (frozen in PREREG.md before any forward return was computed).

Every value at index t uses candles up to and including t only (tests/test_candles.py truncates the series and checks
nothing earlier changes).

    enc = encode(series)          # {"upper", "body", "lower", "logsize", "trend1", "trend2", "trend3", "pos"(n x 12)}
    flags = detect(series, enc)   # {pattern: bool array}
    y = classes(flags)            # one class index per candle (priority order), 0 = none
    X = features(enc, "shares" | "full")
"""
from __future__ import annotations

from typing import Dict, List

import numpy as np

PATTERNS = {
    # name: (direction, candles)   direction +1 bullish, -1 bearish, 0 none
    "doji": (0, 1),
    "hammer": (1, 1),
    "hanging_man": (-1, 1),
    "inverted_hammer": (1, 1),
    "shooting_star": (-1, 1),
    "bull_marubozu": (1, 1),
    "bear_marubozu": (-1, 1),
    "bull_engulfing": (1, 2),
    "bear_engulfing": (-1, 2),
    "bull_harami": (1, 2),
    "bear_harami": (-1, 2),
    "piercing": (1, 2),
    "dark_cloud": (-1, 2),
    "morning_star": (1, 3),
    "evening_star": (-1, 3),
    "three_white_soldiers": (1, 3),
    "three_black_crows": (-1, 3),
}
# one class per candle for the classifiers: most specific first
PRIORITY = ["morning_star", "evening_star", "three_white_soldiers", "three_black_crows",
            "bull_engulfing", "bear_engulfing", "piercing", "dark_cloud", "bull_harami", "bear_harami",
            "hammer", "hanging_man", "inverted_hammer", "shooting_star", "bull_marubozu", "bear_marubozu", "doji"]
CLASSES = ["none"] + PRIORITY

DOJI = 0.1
SMALL = 0.3
LONG = 0.6
WICK = 0.6
NOWICK = 0.1
MARU = 0.9
ATR_N = 20
TREND_N = 5
WIN = 3


def _shift(x: np.ndarray, k: int) -> np.ndarray:
    """x[t-k] at t (NaN before the start)."""
    out = np.full(len(x), np.nan)
    if k < len(x):
        out[k:] = x[:len(x) - k]
    return out


def encode(s) -> Dict[str, np.ndarray]:
    with np.errstate(invalid="ignore", divide="ignore"):
        return _encode(s)


def _encode(s) -> Dict[str, np.ndarray]:
    o, h, l, c = s.o, s.h, s.l, s.c
    raw = h - l
    rng = np.where(s.ok, raw, np.nan)                                 # an unusable candle gives NaN shares
    top, bot = np.maximum(o, c), np.minimum(o, c)
    upper = (h - top) / rng
    body = (c - o) / rng
    lower = (bot - l) / rng
    n = len(c)
    atr = np.full(n, np.nan)
    if n > ATR_N:
        cs = np.concatenate([[0.0], np.cumsum(raw)])
        atr[ATR_N:] = (cs[ATR_N:n] - cs[:n - ATR_N]) / ATR_N         # mean of the 20 ranges BEFORE t
    logsize = np.log(rng / atr)
    # trend before a pattern whose first candle is t-j: C[t-j-1] / C[t-j-1-5] - 1, scaled by 20-day volatility
    r1 = np.full(n, np.nan)
    r1[1:] = c[1:] / c[:-1] - 1
    vol = np.full(n, np.nan)
    if n > ATR_N:
        rr = np.nan_to_num(r1)
        cs1, cs2 = np.concatenate([[0.0], np.cumsum(rr)]), np.concatenate([[0.0], np.cumsum(rr * rr)])
        idx = np.arange(ATR_N + 1, n + 1)
        m = (cs1[idx] - cs1[idx - ATR_N]) / ATR_N
        v = (cs2[idx] - cs2[idx - ATR_N]) / ATR_N - m * m
        vol[ATR_N:] = np.sqrt(np.maximum(v, 1e-12))                   # returns t-19..t
    trend = {}
    for j in range(WIN):
        ref = _shift(c, j + 1)
        past = _shift(c, j + 1 + TREND_N)
        trend[j] = ref / past - 1                                     # raw 5-day return before the pattern
    enc = {"upper": upper, "body": body, "lower": lower, "logsize": logsize, "atr": atr, "range": rng}
    for j in range(WIN):
        enc[f"trend{j + 1}"] = trend[j]
        enc[f"trendz{j + 1}"] = trend[j] / (_shift(vol, j + 1) * np.sqrt(TREND_N))
    # each of the last 3 candles' O, H, L, C placed in the window's own high-low range
    pos = np.full((n, 4 * WIN), np.nan)
    if n >= WIN:
        H = np.stack([_shift(h, k) for k in range(WIN - 1, -1, -1)], 1)   # columns t-2, t-1, t
        L = np.stack([_shift(l, k) for k in range(WIN - 1, -1, -1)], 1)
        O = np.stack([_shift(o, k) for k in range(WIN - 1, -1, -1)], 1)
        C = np.stack([_shift(c, k) for k in range(WIN - 1, -1, -1)], 1)
        lo, hi = L.min(1, keepdims=True), H.max(1, keepdims=True)
        span = hi - lo
        for k, X in enumerate((O, H, L, C)):
            pos[:, k * WIN:(k + 1) * WIN] = (X - lo) / span
    enc["pos"] = pos
    return enc


def detect(s, enc: Dict[str, np.ndarray] = None) -> Dict[str, np.ndarray]:
    enc = enc or encode(s)
    o, h, l, c = s.o, s.h, s.l, s.c
    up, b, lo, atr, rng = enc["upper"], enc["body"], enc["lower"], enc["atr"], enc["range"]
    ab = np.abs(b)
    with np.errstate(invalid="ignore"):
        tr1, tr2, tr3 = enc["trend1"], enc["trend2"], enc["trend3"]   # pattern of 1, 2, 3 candles
        d1, u1 = tr1 < 0, tr1 > 0
        d2, u2 = tr2 < 0, tr2 > 0
        d3, u3 = tr3 < 0, tr3 > 0
        P = lambda x, k: _shift(x.astype(float), k)                  # noqa: E731
        o1, c1, o2, c2 = P(o, 1), P(c, 1), P(o, 2), P(c, 2)
        b1, b2 = P(b, 1), P(b, 2)
        hammer_shape = (lo >= WICK) & (ab <= SMALL) & (up <= NOWICK)
        inv_shape = (up >= WICK) & (ab <= SMALL) & (lo <= NOWICK)
        big = rng >= atr
        f = {
            "doji": ab <= DOJI,
            "hammer": hammer_shape & d1,
            "hanging_man": hammer_shape & u1,
            "inverted_hammer": inv_shape & d1,
            "shooting_star": inv_shape & u1,
            "bull_marubozu": (b >= MARU) & big,
            "bear_marubozu": (b <= -MARU) & big,
        }
        down1, upc = c1 < o1, c > o
        f["bull_engulfing"] = down1 & upc & (o <= c1) & (c >= o1) & ((c - o) > (o1 - c1)) & d2
        f["bear_engulfing"] = (c1 > o1) & (c < o) & (o >= c1) & (c <= o1) & ((o - c) > (c1 - o1)) & u2
        top, bot = np.maximum(o, c), np.minimum(o, c)
        f["bull_harami"] = (b1 <= -LONG) & (top <= o1) & (bot >= c1) & d2
        f["bear_harami"] = (b1 >= LONG) & (top <= c1) & (bot >= o1) & u2
        mid1 = (o1 + c1) / 2
        f["piercing"] = (b1 <= -LONG) & upc & (o < c1) & (c > mid1) & (c < o1) & d2
        f["dark_cloud"] = (b1 >= LONG) & (c < o) & (o > c1) & (c < mid1) & (c > o1) & u2
        mid2 = (o2 + c2) / 2
        f["morning_star"] = (b2 <= -LONG) & (np.abs(b1) <= SMALL) & upc & (c > mid2) & d3
        f["evening_star"] = (b2 >= LONG) & (np.abs(b1) <= SMALL) & (c < o) & (c < mid2) & u3
        f["three_white_soldiers"] = ((b2 >= LONG) & (b1 >= LONG) & (b >= LONG) & (c1 > c2) & (c > c1)
                                     & (o1 >= o2) & (o1 <= c2) & (o >= o1) & (o <= c1))
        f["three_black_crows"] = ((b2 <= -LONG) & (b1 <= -LONG) & (b <= -LONG) & (c1 < c2) & (c < c1)
                                  & (o1 <= o2) & (o1 >= c2) & (o <= o1) & (o >= c1))
    ok0 = np.isfinite(rng)
    ok1 = ok0 & (P(ok0, 1) == 1)
    ok2 = ok1 & (P(ok0, 2) == 1)
    need = {1: ok0, 2: ok1, 3: ok2}                      # every candle of the pattern must be a usable candle
    return {k: np.asarray(v, dtype=bool) & need[PATTERNS[k][1]] for k, v in f.items()}


def classes(flags: Dict[str, np.ndarray]) -> np.ndarray:
    n = len(next(iter(flags.values())))
    y = np.zeros(n, dtype=int)
    for k in reversed(PRIORITY):                     # the most specific pattern is written last and wins
        y[flags[k]] = CLASSES.index(k)
    return y


FEATURE_SETS = ("shares", "full")


def feature_names(kind: str) -> List[str]:
    names = [f"{v}[t-{k}]" for k in (2, 1, 0) for v in ("upper", "body", "lower", "logsize")]
    if kind == "full":
        names += [f"{v}[t-{k}]_in_window" for v in ("open", "high", "low", "close") for k in (2, 1, 0)]
        names += ["trendz_before_t", "trendz_before_t-1", "trendz_before_t-2"]
    return names


def features(enc: Dict[str, np.ndarray], kind: str = "full") -> np.ndarray:
    """One row per candle; rows with a missing value (the first ~26 candles) are NaN and dropped by the caller."""
    if kind not in FEATURE_SETS:
        raise ValueError(f"kind is one of {FEATURE_SETS}")
    cols = []
    for k in (2, 1, 0):
        for v in ("upper", "body", "lower", "logsize"):
            cols.append(_shift(enc[v], k) if k else enc[v])
    if kind == "full":
        cols += [enc["pos"][:, i] for i in range(4 * WIN)]
        cols += [enc["trendz1"], enc["trendz2"], enc["trendz3"]]
    return np.stack(cols, 1)
