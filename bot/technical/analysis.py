"""
analysis.py - the calculations of the Technical Market Analyst (Financial Brain 45.0). Pure Python; every function
works on bars up to an index i only (point in time), so the same code serves live analysis and the history replay.

Indicator maths is reused from bot/opportunity/indicators.py (Financial Brain 41.0; checked against the vendored
trader-scanner RSI and, in the tests, against pandas where it is installed). What is new here:

  zones        support/resistance ZONES from confirmed swing pivots (k bars each side; a pivot at j is known only at j+k),
               clustered when closer than 0.5 ATR; each zone has a price range, timeframe, method, number of tests
               (pivot reactions inside it), last test, role (support / resistance / inside) and whether it flipped role.
               Volume concentrations: 0.5-ATR bins of (daily close x volume) over 120 sessions - an APPROXIMATION of
               volume at price (daily bars have no intraday distribution).
  structure    the last two confirmed swing highs and lows: higher highs / higher lows / lower highs / lower lows
  regression   least-squares slope of ln(close) over n bars with its t-statistic and R^2
  trendlines   a rising support line through the last two confirmed, rising swing lows; a falling resistance line through
               the last two confirmed, falling swing highs; value projected to bar i; broken when a completed close is
               beyond it by more than 0.25 ATR
  trend view   bullish: close above the reference average (daily 50-day, weekly 30-week: Weinstein's stage convention),
               the average rising, structure not lower-highs/lower-lows and regression slope positive; bearish mirrored;
               otherwise neutral (sideways / mixed)
  evidence     grouped into FAMILIES so related indicators vote once (RSI, MACD and ROC are one momentum family: five
               indicators from one price series are not five independent pieces of evidence)
"""
from __future__ import annotations

import math

from ..opportunity import indicators as I

DAILY, WEEKLY = "daily", "weekly"
CFG = {DAILY: {"k": 5, "lookback": 252, "ref_ma": 50, "slope_bars": 10, "reg": 50, "mas_sma": [10, 20, 50, 100, 200], "mas_ema": [20, 50, 200],
               "roc": [21, 63], "unit": "session"},
       WEEKLY: {"k": 3, "lookback": 104, "ref_ma": 30, "slope_bars": 4, "reg": 26, "mas_sma": [10, 30, 40], "mas_ema": [20],
                "roc": [13, 26], "unit": "week"}}


def pack(bars, tf):
    c = CFG[tf]
    o, h, l, cl = [b["o"] for b in bars], [b["h"] for b in bars], [b["l"] for b in bars], [b["c"] for b in bars]
    v = [float(b["v"]) for b in bars]
    m_line, m_sig, m_hist = I.macd(cl)
    p = {"tf": tf, "dates": [b["d"] for b in bars], "o": o, "h": h, "l": l, "c": cl, "v": v, "rsi14": I.rsi(cl, 14), "macd": m_line,
         "macd_signal": m_sig, "macd_hist": m_hist, "atr14": I.atr(h, l, cl, 14), "adx14": I.adx(h, l, cl, 14), "avgv20": I.sma(v, 20),
         "avgv50": I.sma(v, 50), "rvol20": I.relative_volume(v, 20), "z20": I.zscore(cl, 20)}
    for n in sorted(set(c["mas_sma"] + [c["ref_ma"], 50, 200] if tf == DAILY else c["mas_sma"] + [c["ref_ma"]])):
        p[f"sma{n}"] = I.sma(cl, n)
    for n in c["mas_ema"]:
        p[f"ema{n}"] = I.ema(cl, n)
    for n in c["roc"]:
        p[f"roc{n}"] = I.roc(cl, n)
    return p


def _r(x, d=4):
    return round(x, d) if x is not None and isinstance(x, (int, float)) and math.isfinite(x) else None


# ------------------------------------------------------------------------------------------------ support / resistance
def zones(pk, i):
    tf = pk["tf"]
    k, lb = CFG[tf]["k"], CFG[tf]["lookback"]
    atr = pk["atr14"][i]
    if atr is None or i < 2 * k + 5:
        return {"zones": [], "volume": [], "note": "not enough bars"}
    a = max(0, i - lb)
    h, l, c = pk["h"][a:i + 1], pk["l"][a:i + 1], pk["c"]
    ph, pl = I.pivots(h, l, k)
    piv = [(a + j, p, "high") for j, p in ph] + [(a + j, p, "low") for j, p in pl]
    piv.sort(key=lambda x: x[1])
    tol = 0.5 * atr
    clusters = []
    for p in piv:
        if clusters and p[1] - clusters[-1][-1][1] <= tol:
            clusters[-1].append(p)
        else:
            clusters.append([p])
    close = c[i]
    out = []
    for cl in clusters:
        lo, hi = min(x[1] for x in cl), max(x[1] for x in cl)
        if hi - lo < 0.3 * atr:
            mid = (hi + lo) / 2
            lo, hi = mid - 0.15 * atr, mid + 0.15 * atr
        kinds = {x[2] for x in cl}
        last = max(x[0] for x in cl)
        role = "support" if hi < close else ("resistance" if lo > close else "inside")
        origin = "resistance" if kinds == {"high"} else ("support" if kinds == {"low"} else "both")
        flipped = (origin == "resistance" and role == "support") or (origin == "support" and role == "resistance")
        out.append({"low": _r(lo), "high": _r(hi), "timeframe": tf, "role": role, "tests": len(cl), "highs": sum(x[2] == "high" for x in cl),
                    "lows": sum(x[2] == "low" for x in cl), "last_test": pk["dates"][last], "recency": i - last,
                    "method": f"cluster of {len(cl)} confirmed swing pivot(s) ({k} {CFG[tf]['unit']}s each side) within 0.5 ATR",
                    "flipped": flipped, "note": ("former resistance, now below price (breakout zone)" if origin == "resistance" and role == "support" else
                                                 "former support, now above price (breakdown zone)" if origin == "support" and role == "resistance" else ""),
                    "invalidation": f"a completed {tf} close beyond the far edge by more than 0.25 ATR",
                    "limitation": "a zone is where price reacted before, not a barrier; it can fail without warning"})
    vol = []
    if tf == DAILY and i >= 120:
        a2 = i - 119
        bw = 0.5 * atr
        bins = {}
        for j in range(a2, i + 1):
            b = math.floor(pk["c"][j] / bw)
            bins[b] = bins.get(b, 0.0) + pk["c"][j] * pk["v"][j]
        avgb = sum(bins.values()) / len(bins)
        for b, val in sorted(bins.items(), key=lambda x: -x[1])[:3]:
            if val >= 1.5 * avgb:
                vol.append({"low": _r(b * bw), "high": _r((b + 1) * bw), "timeframe": tf, "share": _r(val / sum(bins.values()), 3),
                            "method": "volume concentration: 0.5-ATR bins of daily close x volume over 120 sessions (approximation)"})
    return {"zones": out, "volume": vol}


def nearest(zs, close, n=2):
    sup = sorted([z for z in zs if z["role"] == "support"], key=lambda z: -z["high"])[:n]
    res = sorted([z for z in zs if z["role"] == "resistance"], key=lambda z: z["low"])[:n]
    ins = [z for z in zs if z["role"] == "inside"]
    return sup, res, ins


# ------------------------------------------------------------------------------------------------ trend
def structure(pk, i):
    k = CFG[pk["tf"]]["k"]
    a = max(0, i - CFG[pk["tf"]]["lookback"])
    ph, pl = I.pivots(pk["h"][a:i + 1], pk["l"][a:i + 1], k)
    if len(ph) < 2 or len(pl) < 2:
        return {"label": "unknown", "detail": "fewer than two confirmed swing highs or lows"}
    (j1, h1), (j2, h2) = ph[-2], ph[-1]
    (m1, l1), (m2, l2) = pl[-2], pl[-1]
    hh, hl = h2 > h1, l2 > l1
    label = "higher highs and higher lows" if hh and hl else ("lower highs and lower lows" if not hh and not hl else
            ("higher highs, lower lows (expanding)" if hh else "lower highs, higher lows (contracting)"))
    d = pk["dates"]
    return {"label": label, "up": hh and hl, "down": (not hh) and (not hl),
            "detail": f"swing highs {h1:.2f} ({d[a + j1]}) -> {h2:.2f} ({d[a + j2]}); swing lows {l1:.2f} ({d[a + m1]}) -> {l2:.2f} ({d[a + m2]})"}


def regression(c, i, n):
    if i < n:
        return None
    y = [math.log(x) for x in c[i - n + 1:i + 1]]
    xs = list(range(n))
    mx, my = sum(xs) / n, sum(y) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (yy - my) for x, yy in zip(xs, y)) / sxx
    res = [yy - (my + b * (x - mx)) for x, yy in zip(xs, y)]
    sse = sum(r * r for r in res)
    se = math.sqrt(sse / (n - 2) / sxx) if sse > 0 else 1e-12
    sst = sum((yy - my) ** 2 for yy in y)
    return {"bars": n, "slope_pct_per_bar": _r(b * 100, 4), "t_stat": _r(b / se, 2), "r2": _r(1 - sse / sst if sst > 0 else 0, 3)}


def trendlines(pk, i):
    k = CFG[pk["tf"]]["k"]
    a = max(0, i - CFG[pk["tf"]]["lookback"])
    h, l, c = pk["h"], pk["l"], pk["c"]
    atr = pk["atr14"][i] or 0
    ph, pl = I.pivots(h[a:i + 1], l[a:i + 1], k)
    out = {}
    for name, pts, rising in (("support", pl, True), ("resistance", ph, False)):
        if len(pts) < 2:
            out[name] = None
            continue
        (j1, p1), (j2, p2) = pts[-2], pts[-1]
        if (p2 > p1) != rising:
            out[name] = {"valid": False, "why": f"the last two swing {'lows' if rising else 'highs'} are not {'rising' if rising else 'falling'}"}
            continue
        j1, j2 = a + j1, a + j2
        slope = (p2 - p1) / (j2 - j1)
        line = lambda x: p1 + slope * (x - j1)  # noqa: E731
        brk = None
        for x in range(j2 + 1, i + 1):
            if (rising and c[x] < line(x) - 0.25 * atr) or ((not rising) and c[x] > line(x) + 0.25 * atr):
                brk = pk["dates"][x]
                break
        touches = sum(1 for x in range(j1, i + 1) if abs((l[x] if rising else h[x]) - line(x)) <= 0.25 * atr)
        out[name] = {"valid": True, "anchors": [[pk["dates"][j1], _r(p1)], [pk["dates"][j2], _r(p2)]], "slope_per_bar": _r(slope),
                     "value_now": _r(line(i)), "touches": touches, "broken_on": brk,
                     "method": f"line through the last two confirmed {'rising swing lows' if rising else 'falling swing highs'}; broken when a "
                               f"completed close is beyond it by more than 0.25 ATR"}
    return out


def trend_view(pk, i):
    c = CFG[pk["tf"]]
    ma = pk[f"sma{c['ref_ma']}"][i]
    ma0 = pk[f"sma{c['ref_ma']}"][i - c["slope_bars"]] if i >= c["slope_bars"] else None
    st = structure(pk, i)
    rg = regression(pk["c"], i, c["reg"])
    if ma is None or ma0 is None or rg is None:
        return {"view": "insufficient data", "structure": st, "regression": rg}
    close = pk["c"][i]
    up = close > ma and ma > ma0 and not st.get("down") and rg["slope_pct_per_bar"] > 0
    dn = close < ma and ma < ma0 and not st.get("up") and rg["slope_pct_per_bar"] < 0
    rng = (max(pk["h"][i - 19:i + 1]) - min(pk["l"][i - 19:i + 1])) / (pk["atr14"][i] or 1) if i >= 19 else None
    return {"view": "bullish" if up else ("bearish" if dn else "neutral"), "reference_ma": f"SMA{c['ref_ma']} ({pk['tf']})", "ma": _r(ma),
            "ma_slope_pct": _r((ma / ma0 - 1) * 100, 3), "close": _r(close), "structure": st, "regression": rg,
            "consolidation": rng is not None and rng < 4.0, "range20_atr": _r(rng, 2),
            "rule": f"bullish = close above a rising SMA{c['ref_ma']}, structure not lower highs/lows, positive {c['reg']}-bar regression slope; "
                    "bearish = the mirror; otherwise neutral"}


# ------------------------------------------------------------------------------------------------ moving averages
def ma_table(pk, i):
    tf, c = pk["tf"], CFG[pk["tf"]]
    close, atr = pk["c"][i], pk["atr14"][i]
    rows = []
    keys = [f"sma{n}" for n in c["mas_sma"]] + [f"ema{n}" for n in c["mas_ema"]]
    for key in keys:
        s = pk[key]
        v, v0 = s[i], (s[i - c["slope_bars"]] if i >= c["slope_bars"] else None)
        if v is None:
            rows.append({"ma": key.upper(), "value": None, "note": "not enough bars"})
            continue
        rows.append({"ma": key.upper(), "value": _r(v), "price_vs": "above" if close > v else "below", "distance_pct": _r((close / v - 1) * 100, 2),
                     "distance_atr": _r((close - v) / atr, 2) if atr else None,
                     "slope": None if v0 is None else ("rising" if v > v0 else "falling" if v < v0 else "flat"),
                     "slope_pct": None if v0 is None else _r((v / v0 - 1) * 100, 3)})
    cross = None
    if tf == DAILY and pk["sma50"][i] is not None and pk["sma200"][i] is not None:
        st = I.ma_cross(pk["c"])[i]
        cross = {"pair": "SMA50 / SMA200", "state": "50 above 200 (golden-cross state)" if st[0] else "50 below 200 (death-cross state)", "bars_since": st[1],
                 "note": "a cross is a lagging description, not a forecast"}
    stack_keys = ["sma20", "sma50", "sma200"] if tf == DAILY else ["sma10", "sma30", "sma40"]
    vals = [pk[k_][i] for k_ in stack_keys]
    align = None
    if None not in vals:
        align = "bullish stack" if vals[0] > vals[1] > vals[2] else ("bearish stack" if vals[0] < vals[1] < vals[2] else "mixed")
    ref = pk["sma50"][i] if tf == DAILY else pk["sma10"][i]
    ext = (close - ref) / atr if ref and atr else None
    return {"rows": rows, "cross": cross, "alignment": align, "alignment_of": "/".join(k_.upper() for k_ in stack_keys),
            "extension_atr": _r(ext, 2), "overextended": ext is not None and abs(ext) > 4.0,
            "overextension_rule": f"more than 4 ATR from the {'50-day' if tf == DAILY else '10-week'} average"}


# ------------------------------------------------------------------------------------------------ momentum and volume
def _pctile(series, i, n=252):
    w = [x for x in series[max(0, i - n + 1):i + 1] if x is not None]
    if not w or series[i] is None:
        return None
    return _r(sum(1 for x in w if x <= series[i]) / len(w), 3)


def divergence(pk, i):
    """Objective: the last two confirmed swing highs (lows) against RSI 14 at those bars. Bearish: higher price high with an
    RSI at least 5 points lower; bullish: lower price low with an RSI at least 5 points higher. Only confirmed pivots."""
    k = CFG[pk["tf"]]["k"]
    a = max(0, i - CFG[pk["tf"]]["lookback"])
    ph, pl = I.pivots(pk["h"][a:i + 1], pk["l"][a:i + 1], k)
    r = pk["rsi14"]
    out = None
    if len(ph) >= 2:
        (j1, p1), (j2, p2) = ph[-2], ph[-1]
        r1, r2 = r[a + j1], r[a + j2]
        if None not in (r1, r2) and p2 > p1 and r2 <= r1 - 5 and i - (a + j2) <= 20:
            out = {"type": "bearish", "detail": f"price high {p1:.2f} -> {p2:.2f} while RSI {r1:.0f} -> {r2:.0f} ({pk['dates'][a + j2]})"}
    if len(pl) >= 2 and out is None:
        (j1, p1), (j2, p2) = pl[-2], pl[-1]
        r1, r2 = r[a + j1], r[a + j2]
        if None not in (r1, r2) and p2 < p1 and r2 >= r1 + 5 and i - (a + j2) <= 20:
            out = {"type": "bullish", "detail": f"price low {p1:.2f} -> {p2:.2f} while RSI {r1:.0f} -> {r2:.0f} ({pk['dates'][a + j2]})"}
    return out


def momentum(pk, i, trend):
    tf = pk["tf"]
    back = 5 if tf == DAILY else 2
    rows = []

    def row(name, val, prev, threshold, bull, bear, ctx):
        sup = "supports" if (trend == "bullish" and bull) or (trend == "bearish" and bear) else (
              "contradicts" if (trend == "bullish" and bear) or (trend == "bearish" and bull) else "neutral")
        rows.append({"indicator": name, "timeframe": tf, "value": _r(val, 3), "change": None if prev is None or val is None else
                     ("rising" if val > prev else "falling" if val < prev else "flat"), "threshold": threshold,
                     "context": ctx, "reading": "bullish" if bull else ("bearish" if bear else "neutral"), "vs_trend": sup})
    r = pk["rsi14"]
    if r[i] is not None:
        row("RSI 14", r[i], r[i - back] if i >= back else None, "50 line; 70 overbought / 30 oversold", r[i] > 55, r[i] < 45,
            f"percentile in the last {252 if tf == DAILY else 104} {CFG[tf]['unit']}s: {_pctile(r, i, 252 if tf == DAILY else 104)}")
    if pk["macd_hist"][i] is not None:
        hst = pk["macd_hist"]
        row("MACD histogram (12, 26, 9)", hst[i], hst[i - back] if i >= back else None, "above / below 0", hst[i] > 0, hst[i] < 0,
            f"MACD {pk['macd'][i]:.3f} vs signal {pk['macd_signal'][i]:.3f}")
    rn = CFG[tf]["roc"][0]
    rc = pk[f"roc{rn}"]
    if rc[i] is not None:
        row(f"Rate of change {rn}", rc[i], rc[i - back] if i >= back else None, "above / below 0", rc[i] > 0, rc[i] < 0,
            f"percentile: {_pctile(rc, i)}")
    fam = [x["reading"] for x in rows]
    vote = "bullish" if fam.count("bullish") >= 2 else ("bearish" if fam.count("bearish") >= 2 else "neutral")
    atr, ap = pk["atr14"][i], None
    if atr:
        ap = atr / pk["c"][i]
    atrp = [x / c if x else None for x, c in zip(pk["atr14"], pk["c"])]
    vol_ctx = {"atr": _r(atr), "atr_pct": _r(ap, 4), "atr_pct_percentile": _pctile(atrp, i), "adx14": _r(pk["adx14"][i], 1),
               "adx_rule": "above 25 = a strong trend (either direction); below 20 = weak or no trend"}
    v = pk["v"]
    upv = sum(v[j] for j in range(max(1, i - 19), i + 1) if pk["c"][j] > pk["c"][j - 1])
    allv = sum(v[max(1, i - 19):i + 1]) or 1
    volume = {"avg20": _r(pk["avgv20"][i], 0), "avg50": _r(pk["avgv50"][i], 0),
              "trend": None if pk["avgv50"][i] is None else ("rising" if pk["avgv20"][i] > 1.1 * pk["avgv50"][i] else
                                                            "falling" if pk["avgv20"][i] < 0.9 * pk["avgv50"][i] else "steady"),
              "relative_volume_last": _r(pk["rvol20"][i], 2), "up_day_volume_share20": _r(upv / allv, 3),
              "reading": "bullish" if upv / allv > 0.55 else ("bearish" if upv / allv < 0.45 else "neutral"),
              "rule": "share of the last 20 bars' volume traded on up closes: above 55% bullish, below 45% bearish"}
    return {"rows": rows, "family_vote": vote, "family_rule": "RSI, MACD histogram and rate of change are ONE momentum family: it votes "
            "bullish or bearish only when two of the three agree", "divergence": divergence(pk, i), "volatility": vol_ctx, "volume": volume}


# ------------------------------------------------------------------------------------------------ one timeframe, complete
def analyze_tf(bars, tf):
    return analyze_pk(pack(bars, tf), len(bars) - 1)


def analyze_pk(pk, i):
    """The analysis at bar i of a precomputed pack. Every series is causal, so this equals analysing bars[:i+1] alone
    (tests/test_technical.py checks it); the history replay uses it to avoid recomputing the series at every date."""
    tf = pk["tf"]
    tv = trend_view(pk, i)
    z = zones(pk, i)
    sup, res, ins = nearest(z["zones"], pk["c"][i])
    return {"timeframe": tf, "as_of": pk["dates"][i], "bars": i + 1, "close": _r(pk["c"][i]), "trend": tv, "trendlines": trendlines(pk, i),
            "moving_averages": ma_table(pk, i), "momentum": momentum(pk, i, tv["view"]), "zones": z["zones"], "volume_zones": z["volume"],
            "support": sup, "resistance": res, "inside": ins, "_pk": pk, "_i": i}
