"""
indicators.py - technical indicators for the Trading Opportunity Analyst (Financial Brain 41.0).

Pure Python (the bots run on bare Python 3.11). Every series function takes values oldest first and returns a list of
the same length, with None where the lookback is not yet filled, so a value at index i only uses data up to i: no
look-ahead by construction (tests/test_opportunity.py checks that changing later data leaves earlier values alone).

REGISTRY documents each indicator: formula, price fields, observation frequency, lookback and known limitations.
Indicators describe what prices did. They are not evidence that a trade will work.
"""
from __future__ import annotations

import math

DAILY, INTRADAY = "daily (completed sessions)", "intraday 5-minute bars (completed bars of one session)"

REGISTRY = {
    "sma": {"formula": "SMA_n(t) = mean(close[t-n+1..t])", "fields": ["close"], "frequency": DAILY, "lookback": "n bars (20, 50, 200)",
            "limitations": "lags price by about n/2 bars; equal weights"},
    "ema": {"formula": "EMA_n(t) = a*close(t) + (1-a)*EMA_n(t-1), a = 2/(n+1), seeded with the SMA of the first n closes",
            "fields": ["close"], "frequency": DAILY, "lookback": "n bars; settles after about 3n bars", "limitations": "depends on the seed for the first ~3n bars"},
    "rsi": {"formula": "Wilder RSI_n = 100 - 100/(1 + avg gain / avg loss), averages smoothed as (prev*(n-1) + x)/n, seeded with simple means "
                       "(same math as the vendored trader-scanner rsi())", "fields": ["close"], "frequency": DAILY,
            "lookback": "n+1 closes (14; 2 for the short-term version)", "limitations": "bounded 0-100; 'oversold' can persist in a falling market"},
    "macd": {"formula": "MACD = EMA12 - EMA26; signal = EMA9 of MACD; histogram = MACD - signal", "fields": ["close"], "frequency": DAILY,
             "lookback": "34 bars before the first signal value", "limitations": "lagging; whipsaws in sideways markets"},
    "atr": {"formula": "TR = max(high-low, |high-prev close|, |low-prev close|); ATR_n = Wilder average of TR, seeded with the mean of the first n TRs",
            "fields": ["high", "low", "close"], "frequency": DAILY, "lookback": "n+1 bars (14)", "limitations": "in price units; says nothing about direction"},
    "realized_vol": {"formula": "stdev of the last n daily log returns (sample, n-1) x sqrt(252)", "fields": ["close"], "frequency": DAILY,
                     "lookback": "n+1 closes (20)", "limitations": "backward-looking; annualising assumes independent days"},
    "avg_volume": {"formula": "mean(volume[t-n+1..t])", "fields": ["volume"], "frequency": DAILY, "lookback": "n bars (20)",
                   "limitations": "consolidated volume (SIP feed); a single block trade can distort it"},
    "dollar_volume": {"formula": "mean(close x volume) over n bars", "fields": ["close", "volume"], "frequency": DAILY, "lookback": "n bars (20)",
                      "limitations": "close x volume approximates traded value"},
    "relative_volume": {"formula": "volume(t) / mean(volume[t-n..t-1]) (the n sessions BEFORE t)", "fields": ["volume"], "frequency": DAILY,
                        "lookback": "n+1 bars (20)", "limitations": "for an unfinished session use the intraday version, never a partial daily bar"},
    "pivots": {"formula": "swing high at bar j if high(j) > every high in j-k..j+k (k=5 for targets); swing low likewise; a pivot is known only at bar j+k",
               "fields": ["high", "low"], "frequency": DAILY, "lookback": "up to 252 bars", "limitations": "support/resistance are zones, not exact prices"},
    "breakout": {"formula": "close(t) > max(high[t-n..t-1])", "fields": ["high", "close"], "frequency": DAILY, "lookback": "n+1 bars (20, 55)",
                 "limitations": "most breakouts fail; volume confirmation is separate"},
    "roc": {"formula": "close(t) / close(t-n) - 1", "fields": ["close"], "frequency": DAILY, "lookback": "n+1 closes (21, 63, 126, 252)",
            "limitations": "split-adjusted closes required (the provider adjusts for splits and dividends)"},
    "zscore": {"formula": "(close(t) - SMA_n(t)) / stdev(close[t-n+1..t]) (population)", "fields": ["close"], "frequency": DAILY,
               "lookback": "n bars (20)", "limitations": "assumes the mean is stable over the window"},
    "compression": {"formula": "ATR_10 / ATR_50 (below 0.8 = the recent range is narrower than usual)", "fields": ["high", "low", "close"],
                    "frequency": DAILY, "lookback": "51 bars", "limitations": "compression precedes moves in both directions"},
    "adx": {"formula": "Wilder: +DM/-DM, TR smoothed over n; +DI/-DI = 100 x DM/TR; DX = 100 x |+DI - -DI|/(+DI + -DI); ADX = Wilder mean of DX",
            "fields": ["high", "low", "close"], "frequency": DAILY, "lookback": "2n bars (28)", "limitations": "strength only, not direction"},
    "ma_cross": {"formula": "state = SMA50 > SMA200; bars since the state last changed", "fields": ["close"], "frequency": DAILY,
                 "lookback": "200 bars", "limitations": "very slow; a late signal by design"},
    "range": {"formula": "(max high - min low) over n bars / close", "fields": ["high", "low", "close"], "frequency": DAILY,
              "lookback": "n bars (20)", "limitations": "one outlier bar sets the whole range"},
    "vwap": {"formula": "session VWAP(t) = sum(typical price x volume) / sum(volume) from the 09:30 bar to t, typical = (high+low+close)/3",
             "fields": ["high", "low", "close", "volume"], "frequency": INTRADAY, "lookback": "the current session only",
             "limitations": "refused for daily bars; IEX-feed volume is a fraction of the market's"},
    "regime": {"formula": "bot.learn.regime method R1 (S&P 500 trend vs its 200-day average, 20-day volatility percentile, 63-day strength, "
                          "rates proxy, stress) on closes before the scan day", "fields": ["close"], "frequency": DAILY,
               "lookback": "300 sessions", "limitations": "describes the past; does not forecast how long a regime lasts"},
}


def _ok(x):
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def sma(x, n):
    out, s, q = [None] * len(x), 0.0, 0
    for i, v in enumerate(x):
        s += v
        q += 1
        if i >= n:
            s -= x[i - n]
            q -= 1
        if q == n:
            out[i] = s / n
    return out


def ema(x, n):
    out = [None] * len(x)
    if len(x) < n:
        return out
    a = 2.0 / (n + 1)
    e = sum(x[:n]) / n
    out[n - 1] = e
    for i in range(n, len(x)):
        e = a * x[i] + (1 - a) * e
        out[i] = e
    return out


def rsi(closes, n=14):
    """Wilder RSI series (identical to the vendored trader-scanner rsi() at every index)."""
    out = [None] * len(closes)
    if len(closes) < n + 1:
        return out
    g = [max(0.0, closes[i] - closes[i - 1]) for i in range(1, len(closes))]
    lo = [max(0.0, closes[i - 1] - closes[i]) for i in range(1, len(closes))]
    ag, al = sum(g[:n]) / n, sum(lo[:n]) / n
    out[n] = 100 - 100 / (1 + ag / al) if al else 100.0
    for i in range(n, len(g)):
        ag = (ag * (n - 1) + g[i]) / n
        al = (al * (n - 1) + lo[i]) / n
        out[i + 1] = 100 - 100 / (1 + ag / al) if al else 100.0
    return out


def macd(closes, fast=12, slow=26, signal=9):
    f, s = ema(closes, fast), ema(closes, slow)
    line = [a - b if a is not None and b is not None else None for a, b in zip(f, s)]
    first = next((i for i, v in enumerate(line) if v is not None), None)
    sig = [None] * len(closes)
    if first is not None:
        tail = ema(line[first:], signal)
        sig[first:] = tail
    hist = [a - b if a is not None and b is not None else None for a, b in zip(line, sig)]
    return line, sig, hist


def true_range(h, l, c):
    tr = [None] * len(c)
    for i in range(len(c)):
        tr[i] = h[i] - l[i] if i == 0 else max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
    return tr


def atr(h, l, c, n=14):
    """Wilder ATR; the first value (index n) is the mean of TR[1..n] (TR[0] has no previous close)."""
    tr = true_range(h, l, c)
    out = [None] * len(c)
    if len(c) < n + 1:
        return out
    a = sum(tr[1:n + 1]) / n
    out[n] = a
    for i in range(n + 1, len(c)):
        a = (a * (n - 1) + tr[i]) / n
        out[i] = a
    return out


def realized_vol(closes, n=20):
    out = [None] * len(closes)
    r = [None] + [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
    for i in range(n, len(closes)):
        w = r[i - n + 1:i + 1]
        m = sum(w) / n
        out[i] = math.sqrt(sum((x - m) ** 2 for x in w) / (n - 1)) * math.sqrt(252)
    return out


def avg(x, n):
    return sma(x, n)


def dollar_volume(c, v, n=20):
    return sma([a * b for a, b in zip(c, v)], n)


def relative_volume(v, n=20):
    out = [None] * len(v)
    for i in range(n, len(v)):
        base = sum(v[i - n:i]) / n
        out[i] = v[i] / base if base > 0 else None
    return out


def rolling_max(x, n, upto_exclusive=True):
    """max of x over the n values BEFORE i (exclusive) or ending at i (inclusive)."""
    out = [None] * len(x)
    for i in range(len(x)):
        a, b = (i - n, i) if upto_exclusive else (i - n + 1, i + 1)
        if a >= 0:
            out[i] = max(x[a:b])
    return out


def rolling_min(x, n, upto_exclusive=True):
    out = [None] * len(x)
    for i in range(len(x)):
        a, b = (i - n, i) if upto_exclusive else (i - n + 1, i + 1)
        if a >= 0:
            out[i] = min(x[a:b])
    return out


def roc(closes, n):
    return [closes[i] / closes[i - n] - 1 if i >= n and closes[i - n] else None for i in range(len(closes))]


def zscore(closes, n=20):
    out = [None] * len(closes)
    for i in range(n - 1, len(closes)):
        w = closes[i - n + 1:i + 1]
        m = sum(w) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in w) / n)
        out[i] = (closes[i] - m) / sd if sd > 0 else None
    return out


def compression(h, l, c, short=10, long=50):
    a, b = atr(h, l, c, short), atr(h, l, c, long)
    return [x / y if x is not None and y else None for x, y in zip(a, b)]


def adx(h, l, c, n=14):
    """Wilder ADX series. First value at index 2n-1."""
    L = len(c)
    out = [None] * L
    if L < 2 * n + 1:
        return out
    tr = true_range(h, l, c)
    pdm, mdm = [0.0] * L, [0.0] * L
    for i in range(1, L):
        up, dn = h[i] - h[i - 1], l[i - 1] - l[i]
        pdm[i] = up if up > dn and up > 0 else 0.0
        mdm[i] = dn if dn > up and dn > 0 else 0.0
    str_, sp, sm = sum(tr[1:n + 1]), sum(pdm[1:n + 1]), sum(mdm[1:n + 1])
    dx = [None] * L

    def _dx(s_tr, s_p, s_m):
        if s_tr <= 0:
            return 0.0
        pdi, mdi = 100 * s_p / s_tr, 100 * s_m / s_tr
        return 100 * abs(pdi - mdi) / (pdi + mdi) if pdi + mdi > 0 else 0.0

    dx[n] = _dx(str_, sp, sm)
    for i in range(n + 1, L):
        str_ = str_ - str_ / n + tr[i]
        sp = sp - sp / n + pdm[i]
        sm = sm - sm / n + mdm[i]
        dx[i] = _dx(str_, sp, sm)
    a = sum(dx[n:2 * n]) / n
    out[2 * n - 1] = a
    for i in range(2 * n, L):
        a = (a * (n - 1) + dx[i]) / n
        out[i] = a
    return out


def ma_cross(closes, fast=50, slow=200):
    """(state, bars since the state began) at each index: state True when SMA50 > SMA200."""
    f, s = sma(closes, fast), sma(closes, slow)
    out, prev, since = [None] * len(closes), None, 0
    for i in range(len(closes)):
        if f[i] is None or s[i] is None:
            continue
        st = f[i] > s[i]
        since = since + 1 if st == prev else 0
        prev = st
        out[i] = (st, since)
    return out


def pivots(h, l, k=3):
    """Lists of (index, price) swing highs and lows. A pivot at j is only KNOWN from bar j+k on."""
    hi, lo = [], []
    for j in range(k, len(h) - k):
        if all(h[j] > h[x] for x in range(j - k, j + k + 1) if x != j):
            hi.append((j, h[j]))
        if all(l[j] < l[x] for x in range(j - k, j + k + 1) if x != j):
            lo.append((j, l[j]))
    return hi, lo


def levels_at(h, l, i, price, k=5, lookback=252):
    """Nearest confirmed resistance above `price` and support below it, using bars up to i only (pivots confirmed by
    bar i, so j <= i - k), plus the 252-bar high and low. Returns dict with lists sorted by distance."""
    a = max(0, i - lookback)
    hh, ll = h[a:i + 1], l[a:i + 1]
    ph, pl = pivots(hh, ll, k)
    res = sorted({round(p, 4) for j, p in ph if p > price})
    sup = sorted({round(p, 4) for j, p in pl if p < price}, reverse=True)
    return {"resistance": res, "support": sup, "high_252": max(hh), "low_252": min(ll)}


def vwap(bars):
    """Session VWAP series from INTRADAY bars of one session ({'h','l','c','v','hm'}). Refuses daily bars."""
    if not bars:
        return []
    if any("hm" not in b for b in bars):
        raise ValueError("VWAP needs intraday bars with a time of day ('hm'); daily bars cannot give a session VWAP")
    pv = vv = 0.0
    out = []
    for b in bars:
        tp = (b["h"] + b["l"] + b["c"]) / 3.0
        pv += tp * b["v"]
        vv += b["v"]
        out.append(pv / vv if vv > 0 else None)
    return out


def last(x):
    """Last non-None value of a series (None if none)."""
    for v in reversed(x):
        if v is not None:
            return v
    return None


def check_bars(bars):
    """Numerical validation of daily or intraday bars. Returns a list of problems (empty = usable)."""
    probs = []
    for i, b in enumerate(bars):
        vals = [b.get(k) for k in ("o", "h", "l", "c")]
        if not all(_ok(v) for v in vals):
            probs.append(f"bar {i}: missing or non-numeric price")
            continue
        o, h, l, c = vals
        if min(vals) <= 0:
            probs.append(f"bar {i}: non-positive price")
        if not (l <= min(o, c) + 1e-9 and h >= max(o, c) - 1e-9 and l <= h):
            probs.append(f"bar {i}: high/low do not contain open/close")
        if b.get("v") is None or b["v"] < 0:
            probs.append(f"bar {i}: missing volume")
    keys = [b.get("d") or b.get("t") for b in bars]
    if keys != sorted(keys):
        probs.append("bars are not in time order")
    if len(set(keys)) != len(keys):
        probs.append("duplicate bar timestamps")
    return probs


def daily_pack(bars):
    """All daily indicator series for one symbol's completed daily bars (oldest first)."""
    o = [b["o"] for b in bars]
    h = [b["h"] for b in bars]
    l = [b["l"] for b in bars]
    c = [b["c"] for b in bars]
    v = [float(b["v"]) for b in bars]
    m_line, m_sig, m_hist = macd(c)
    return {
        "dates": [b["d"] for b in bars], "o": o, "h": h, "l": l, "c": c, "v": v,
        "sma20": sma(c, 20), "sma50": sma(c, 50), "sma200": sma(c, 200), "ema20": ema(c, 20),
        "rsi14": rsi(c, 14), "rsi2": rsi(c, 2), "macd": m_line, "macd_signal": m_sig, "macd_hist": m_hist,
        "atr14": atr(h, l, c, 14), "vol20": realized_vol(c, 20), "avgvol20": avg(v, 20), "dvol20": dollar_volume(c, v, 20),
        "rvol20": relative_volume(v, 20), "hh20": rolling_max(h, 20), "hh55": rolling_max(h, 55), "ll10": rolling_min(l, 10),
        "ll55": rolling_min(l, 55), "roc21": roc(c, 21), "roc63": roc(c, 63), "roc126": roc(c, 126), "roc252": roc(c, 252),
        "z20": zscore(c, 20), "comp": compression(h, l, c), "adx14": adx(h, l, c), "cross": ma_cross(c),
    }


def snapshot(pk, i):
    """Indicator values at bar i, rounded for the record, with the bar's date as the timestamp."""
    def r(x, d=4):
        return round(x, d) if _ok(x) else None
    cr = pk["cross"][i]
    lv = levels_at(pk["h"], pk["l"], i, pk["c"][i])
    rng20 = (max(pk["h"][max(0, i - 19):i + 1]) - min(pk["l"][max(0, i - 19):i + 1])) / pk["c"][i] if i >= 19 else None
    return {
        "as_of": pk["dates"][i], "close": r(pk["c"][i]), "sma20": r(pk["sma20"][i]), "sma50": r(pk["sma50"][i]), "sma200": r(pk["sma200"][i]),
        "sma50_10d_ago": r(pk["sma50"][i - 10]) if i >= 10 else None, "sma200_20d_ago": r(pk["sma200"][i - 20]) if i >= 20 else None,
        "rsi14": r(pk["rsi14"][i], 2), "rsi2": r(pk["rsi2"][i], 2), "macd": r(pk["macd"][i]), "macd_signal": r(pk["macd_signal"][i]),
        "macd_hist": r(pk["macd_hist"][i]), "atr14": r(pk["atr14"][i]), "atr_pct": r(pk["atr14"][i] / pk["c"][i] if _ok(pk["atr14"][i]) else None),
        "vol20": r(pk["vol20"][i]), "avg_volume20": r(pk["avgvol20"][i], 0), "dollar_volume20": r(pk["dvol20"][i], 0),
        "rel_volume": r(pk["rvol20"][i], 3), "high_20_prior": r(pk["hh20"][i]), "high_55_prior": r(pk["hh55"][i]), "low_10_prior": r(pk["ll10"][i]),
        "roc21": r(pk["roc21"][i]), "roc63": r(pk["roc63"][i]), "roc126": r(pk["roc126"][i]), "roc252": r(pk["roc252"][i]),
        "z20": r(pk["z20"][i], 3), "compression_atr10_atr50": r(pk["comp"][i], 3), "adx14": r(pk["adx14"][i], 2),
        "sma50_above_sma200": cr[0] if cr else None, "bars_since_cross": cr[1] if cr else None, "range20_pct": r(rng20),
        "resistance_above": [r(x) for x in lv["resistance"][:3]], "support_below": [r(x) for x in lv["support"][:3]],
        "high_252": r(lv["high_252"]), "low_252": r(lv["low_252"]),
    }
