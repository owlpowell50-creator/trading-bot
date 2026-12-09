"""Research campaign QF-CAMPAIGN-1 (9 Dec 2026, owner's request): the common technical ideas, written as fixed rules and
registered before any test, then judged by the same gates and the Skeptic.

Market-timing rules (A) trade SPY against cash (BIL) on the bot's own daily history, July 2007 to now (BIL starts in
2007; that span holds 2008, 2020 and 2022). The decision uses the close of day t and earns day t+1 (the bots trade
near the close). Costs: 10 bps per unit of turnover plus 5 bps slippage. Leverage is financed at the cash rate plus 1%
a year. Stock rules (B) use point-in-time S&P 500 members and free Alpaca adjusted closes from 2016 (equities.py).
All settings are the textbook defaults; none were tuned. Research only: no orders.
"""
from __future__ import annotations

import bisect
import math
from typing import Dict, List

from . import equities, research

FAMILY_ID = "QF-CAMPAIGN-1"
START = "2007-07-02"
COST, SLIP, LEV_SPREAD = 0.0010, 0.0005, 0.01
FAMILY = {
    "A1-sma200": "Hold SPY while its close is above its 200-day simple moving average, else cash (BIL).",
    "A2-macd": "Hold SPY while MACD (12-day EMA minus 26-day EMA) is above its 9-day EMA signal line (positive MACD crossover), else cash.",
    "A3-rsi2": "Buy SPY when it is above its 200-day SMA and 2-day RSI is below 10 (oversold pullback); sell when the close is above its 5-day SMA; else cash.",
    "A4-bollinger": "Buy SPY when it closes below the lower Bollinger band (20-day SMA minus 2 standard deviations) while above its 200-day SMA; sell at the middle band; else cash.",
    "A5-golden-cross": "Hold SPY while its 50-day EMA is above its 200-day EMA, else cash.",
    "A6-sma200-1.5x": "1.5x SPY (financed at the cash rate + 1%) while SPY is above its 200-day SMA, else cash.",
    "A7-sma200-2x": "2x SPY (financed at the cash rate + 1%) while SPY is above its 200-day SMA, else cash.",
    "B1-pullback": "Each week, buy the 20 S&P 500 members with the worst 5-day return among those above their 200-day SMA (pullback in an uptrend, mean reversion), equal weight, hold one week.",
    "B2-breakout": "Each month, while SPY is above its 200-day SMA, buy the 50 S&P 500 members closest to their 52-week high (breakout / resistance), equal weight; else cash.",
}


def _ema(x: List[float], n: int) -> List[float]:
    a, out = 2 / (n + 1), []
    for i, v in enumerate(x):
        out.append(v if i == 0 else a * v + (1 - a) * out[-1])
    return out


def _sma(x, i, n):
    return sum(x[i - n + 1:i + 1]) / n if i >= n - 1 else None


def _rsi(x, i, n=2):
    if i < n:
        return None
    up = sum(max(0.0, x[j] - x[j - 1]) for j in range(i - n + 1, i + 1))
    dn = sum(max(0.0, x[j - 1] - x[j]) for j in range(i - n + 1, i + 1))
    return 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)


def timing(hist: Dict[str, Dict[str, tuple]]) -> dict:
    """Daily books for the A rules. Returns {rule: [daily returns]}, plus SPY, rf and dates."""
    days = [d for d in sorted(hist["SPY"]) if d in hist.get("BIL", {})]
    allspy = sorted(hist["SPY"])
    c = [hist["SPY"][d][2] for d in allspy]
    idx = {d: i for i, d in enumerate(allspy)}
    m12, m26 = _ema(c, 12), _ema(c, 26)
    macd = [a - b for a, b in zip(m12, m26)]
    sig = _ema(macd, 9)
    e50, e200 = _ema(c, 50), _ema(c, 200)
    days = [d for d in days if d >= START]
    books = {k: [] for k in FAMILY if k.startswith("A")}
    pos = {k: 0.0 for k in books}
    spy, rf, dates = [], [], []
    for t in range(len(days) - 1):
        d, n = days[t], days[t + 1]
        i = idx[d]
        sma200, sma5, sma20 = _sma(c, i, 200), _sma(c, i, 5), _sma(c, i, 20)
        sd20 = math.sqrt(sum((v - sma20) ** 2 for v in c[i - 19:i + 1]) / 19) if sma20 else None
        up = sma200 is not None and c[i] > sma200
        r = _rsi(c, i)
        want = {
            "A1-sma200": 1.0 if up else 0.0,
            "A2-macd": 1.0 if macd[i] > sig[i] else 0.0,
            "A5-golden-cross": 1.0 if e50[i] > e200[i] else 0.0,
            "A6-sma200-1.5x": 1.5 if up else 0.0,
            "A7-sma200-2x": 2.0 if up else 0.0,
        }
        p = pos["A3-rsi2"]
        want["A3-rsi2"] = 1.0 if (p == 0 and up and r is not None and r < 10) else (0.0 if (p and sma5 and c[i] > sma5) else p)
        p = pos["A4-bollinger"]
        want["A4-bollinger"] = (1.0 if (p == 0 and up and sd20 and c[i] < sma20 - 2 * sd20)
                                else (0.0 if (p and sma20 and c[i] >= sma20) else p))
        rs = hist["SPY"][n][2] / hist["SPY"][d][2] - 1
        rb = hist["BIL"][n][2] / hist["BIL"][d][2] - 1
        for k, w in want.items():
            turn = abs(w - pos[k])
            fin = max(0.0, w - 1) * (rb + LEV_SPREAD / 252)
            books[k].append(w * rs + (1 - min(w, 1.0)) * rb - fin - (COST + SLIP) * turn)
            pos[k] = w
        spy.append(rs)
        rf.append(rb)
        dates.append(n)
    return {"books": books, "spy": spy, "rf": rf, "dates": dates, "now": dict(pos)}


def clean(px: Dict[str, Dict[str, float]]) -> Dict[str, Dict[str, float]]:
    """Data-quality guard (found by the firm's Data Quality check on 9 Dec 2026): free data reuses old tickers for new
    companies (LLL, PX, MON, POM, STI...) and has a few impossible bars. A series is cut at its first zero or negative
    price or one-day move above +100% or below -60%; real moves that size in an S&P 500 stock are almost unheard of."""
    out = {}
    for s, ser in px.items():
        keep, prev = {}, None
        for d in sorted(ser):
            v = ser[d]
            if v <= 0 or (prev and not (-0.6 < v / prev - 1 < 1.0)):
                break
            keep[d], prev = v, v
        out[s] = keep
    return out


def stocks(px: Dict[str, Dict[str, float]], rows) -> dict:
    """Daily books for the B rules on point-in-time S&P 500 members (free Alpaca data, 2016 on)."""
    px = clean(px)
    days = sorted(px["SPY"])
    sd = {s: sorted(v) for s, v in px.items()}
    pos = {s: {d: i for i, d in enumerate(sd[s])} for s in px}

    def back(s, d, k):
        i = pos[s].get(d)
        if i is None or i < k:
            return None
        return px[s][sd[s][i - k]]

    def sma(s, d, n):
        i = pos[s].get(d)
        if i is None or i < n - 1:
            return None
        return sum(px[s][x] for x in sd[s][i - n + 1:i + 1]) / n

    books = {"B1-pullback": [], "B2-breakout": []}
    hold = {k: {} for k in books}
    rf, spyr, dates = [], [], []
    month = None
    for t in range(260, len(days) - 1):
        d, n = days[t], days[t + 1]
        rb = (px["BIL"][n] / px["BIL"][d] - 1) if d in px["BIL"] and n in px["BIL"] else 0.0
        mem = [s for s in equities.members_on(rows, d) if s in px and d in pos[s]]
        new = {}
        if t % 5 == 0:
            cand = []
            for s in mem:
                m200, b5 = sma(s, d, 200), back(s, d, 5)
                if m200 and b5 and px[s][d] > m200:
                    cand.append((px[s][d] / b5 - 1, s))
            new["B1-pullback"] = {s: 1 / 20 for _, s in sorted(cand)[:20]} or {"BIL": 1.0}
        if d[:7] != month:
            month = d[:7]
            spy200 = sma("SPY", d, 200)
            if spy200 and px["SPY"][d] > spy200:
                cand = []
                for s in mem:
                    i = pos[s][d]
                    if i >= 252:
                        hi = max(px[s][x] for x in sd[s][i - 251:i + 1])
                        cand.append((px[s][d] / hi, s))
                new["B2-breakout"] = {s: 1 / 50 for _, s in sorted(cand, reverse=True)[:50]} or {"BIL": 1.0}
            else:
                new["B2-breakout"] = {"BIL": 1.0}
        for k in books:
            w = new.get(k)
            turn = 0.0
            if w is not None:
                turn = sum(abs(w.get(s, 0) - hold[k].get(s, 0)) for s in set(w) | set(hold[k]))
                hold[k] = w
            r = 0.0
            for s, x in hold[k].items():
                if s == "BIL":
                    r += x * rb
                elif d in px[s] and n in px[s]:
                    r += x * (px[s][n] / px[s][d] - 1)
            books[k].append(r - (COST + SLIP) * turn)
            tot = 1 + r
            if tot > 0:
                hold[k] = {s: x * ((px[s][n] / px[s][d]) if (s != "BIL" and d in px[s] and n in px[s]) else (1 + rb if s == "BIL" else 1)) / tot
                           for s, x in hold[k].items()}
        rf.append(rb)
        spyr.append(px["SPY"][n] / px["SPY"][d] - 1)
        dates.append(n)
    return {"books": books, "spy": spyr, "rf": rf, "dates": dates, "now": {k: sorted(v)[:12] for k, v in hold.items()}}


def score(books: Dict[str, List[float]], spy, rf, dates, pool_srs: List[float], extra_trials: int, fam: dict = None) -> dict:
    """Daily books scored like the monthly ones: annualised with 252 days, 30% hold-out, deflated Sharpe at the
    family count and at the trial count of record (pooled Sharpe spread across all firm trials)."""
    fam = FAMILY if fam is None else fam
    rules = [k for k in books if k in fam]
    srs = [research.sharpe(books[k], rf) for k in rules]
    rec = srs + [x / math.sqrt(252 / 12) for x in (pool_srs or [])]   # pool is monthly-per-period; scale to daily
    out = {}
    for k, r in list(books.items()) + [("SPY", spy)]:
        cut = int(len(r) * 0.7)
        eq, peak, dd = 1.0, 1.0, 0.0
        for a in r:
            eq *= 1 + a
            peak = max(peak, eq)
            dd = max(dd, 1 - eq / peak)
        yrs = len(r) / 252
        res = {"from": dates[0], "to": dates[-1], "cagr": eq ** (1 / yrs) - 1,
               "sharpe_ann": research.sharpe(r, rf) * math.sqrt(252),
               "oos_sharpe_ann": research.sharpe(r[cut:], rf[cut:]) * math.sqrt(252), "max_drawdown": dd,
               "corr_spy": equities._corr(r, spy)}
        mb = sum(spy) / len(spy)
        res["beta"] = (sum((a - sum(r) / len(r)) * (b - mb) for a, b in zip(r, spy)) / sum((b - mb) ** 2 for b in spy))
        if k in fam:
            res["deflated_sharpe_family"] = research.deflated_sharpe(r, srs, rf)
            res["deflated_sharpe"] = research.deflated_sharpe(r, rec, rf, n_trials=research.REPO_WIDE_TRIALS + extra_trials)
            res["changes"] = sum(1 for i in range(1, len(r)) if (r[i] == rf[i]) != (r[i - 1] == rf[i - 1]))
            fails = [g for g, bad in (("oos_sharpe", res["oos_sharpe_ann"] < research.GATES["oos_sharpe"]),
                                      ("deflated_sharpe", res["deflated_sharpe"] < research.GATES["deflated_sharpe"]),
                                      ("max_drawdown", res["max_drawdown"] > research.GATES["max_drawdown"])) if bad]
            res["gate"] = "PASS" if not fails else "FAIL: " + ", ".join(fails)
            res["rule"] = fam[k]
        out[k] = res
    return out


# ------------------------------------------------------------------ niche ideas, each with an economic reason
NICHE_ID = "QF-NICHE-1"
NICHE = {
    "N1-turn-of-month": "Hold SPY from the last trading day of each month through the 3rd trading day of the next, else cash. "
                        "Reason: salaries, pension and fund inflows arrive around month end (Ariel 1987; McConnell & Xu 2008).",
    "N2-overnight": "Hold SPY only overnight: buy at the close, sell at the next open, every day; cash during the session. "
                    "Reason: a premium for carrying overnight risk (Cooper, Cliff & Gulen 2008). Full costs on every round trip.",
    "N3-vol-managed": "Hold SPY scaled to a 15% yearly volatility target using the last 21 days (weight 15% / realised vol, "
                      "capped at 1.5x, financed at cash + 1%). Reason: risk is predictable, returns are not (Moreira & Muir 2017).",
    "N4-firm-blend": "The firm's own design from past trials: N3's volatility-managed SPY while SPY is above its 200-day SMA "
                     "(trend cut the worst drops in every past test); below it, hold IEF (Treasuries usually rise when stocks "
                     "crash) instead of cash, plus the turn-of-month days in SPY at weight 1.",
}


def niche(hist: Dict[str, Dict[str, tuple]]) -> dict:
    allspy = sorted(hist["SPY"])
    c = [hist["SPY"][d][2] for d in allspy]
    idx = {d: i for i, d in enumerate(allspy)}
    days = [d for d in allspy if d >= START and d in hist.get("BIL", {}) and d in hist.get("IEF", {})]
    books = {k: [] for k in NICHE}
    pos = {k: 0.0 for k in NICHE}
    spy, rf, dates = [], [], []
    for t in range(len(days) - 1):
        d, n = days[t], days[t + 1]
        i = idx[d]
        nd_month_end = n[:7] != d[:7]                      # d is the last trading day of its month
        k_in = sum(1 for x in days[max(0, t - 5):t + 1] if x[:7] == d[:7])  # trading day number within month (capped)
        tom = nd_month_end or (k_in <= 2 and t >= 3 and days[t - k_in][:7] != d[:7])
        r21 = [c[j] / c[j - 1] - 1 for j in range(i - 20, i + 1)]
        m = sum(r21) / 21
        vol = math.sqrt(sum((x - m) ** 2 for x in r21) / 20) * math.sqrt(252)
        vm = min(1.5, 0.15 / vol) if vol > 0 else 1.0
        up = (_sma(c, i, 200) or 1e18) < c[i]
        rs = hist["SPY"][n][2] / hist["SPY"][d][2] - 1
        rb = hist["BIL"][n][2] / hist["BIL"][d][2] - 1
        ri = hist["IEF"][n][2] / hist["IEF"][d][2] - 1
        o, cl = hist["SPY"][n][0], hist["SPY"][d][1]           # next open vs today's raw close
        ron = (o / cl - 1) if (o and cl) else 0.0
        for k in NICHE:
            if k == "N1-turn-of-month":
                w, r = (1.0 if tom else 0.0), None
            elif k == "N2-overnight":
                # buy at today's close, sell at tomorrow's open: two trades a day, cash in between
                books[k].append(ron + 0 * rb - 2 * (COST + SLIP))
                continue
            elif k == "N3-vol-managed":
                w = vm
            else:
                w = vm if up else (1.0 if tom else 0.0)
            turn = abs(w - pos[k])
            fin = max(0.0, w - 1) * (rb + LEV_SPREAD / 252)
            if k == "N4-firm-blend" and not up and not tom:
                books[k].append(ri - (COST + SLIP) * (turn + (1.0 if pos[k] != 0 else 0.0)))
            else:
                books[k].append(w * rs + (1 - min(w, 1.0)) * rb - fin - (COST + SLIP) * turn)
            pos[k] = w
        spy.append(rs)
        rf.append(rb)
        dates.append(n)
    return {"books": books, "spy": spy, "rf": rf, "dates": dates, "now": dict(pos)}
