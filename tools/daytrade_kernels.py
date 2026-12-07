"""
daytrade_kernels.py - research data for the day-trading survival ecosystem. Runs in GitHub Actions; never trades.

1. 5-minute bars (Alpaca SIP, split-adjusted, with volume) for 4 index ETFs and the skill pack's 30 stocks since
   2016, cached in data/dt5/<SYM>.npz. That cache lives only in GitHub's Actions cache: raw exchange data is never
   committed, because the repo is public.
2. Every strategy kernel x parameter set x symbol -> net daily return on 1x notional (entry at the next bar's open
   after a signal, stops/targets at their level or the open if gapped through, flat at the 15:55 open, costs in),
   plus the number of trades. Signals use only bars up to the signal bar's close (tested: no look-ahead).
3. The two live day-trading strategies replayed as the live code runs them: the ORB pair rule (SPY+QQQ confirmed,
   20-day trend, 3x target, $500 risk, half risk on the second same-direction trade, 2x position cap) via
   tools/orb_research's own functions, and the skill pack's mechanical core (15-min ORB long-only on 30 stocks,
   entries 09:50-10:45, stop at the range middle, target 2R, max 3 a day, $500 risk, 1x position cap). The skill
   pack's live news filter and Monte Carlo check cannot be replayed on history and are left out.

Outputs (derived research data, no prices):
  out/daytrade_kernels.npz   -> pushed to the research-data branch by the workflow
  state/daytrade_kernels.json (summary, cross-checks) -> committed to main

  python -m tools.daytrade_kernels            (needs APCA_DT_KEY_ID / APCA_DT_SECRET_KEY for market data)
  python -m tools.daytrade_kernels --synthetic (offline test run on random bars)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import zlib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bot.data import ROOT  # noqa: E402

NY = ZoneInfo("America/New_York")
START = "2016-01-04"
ETFS = ["SPY", "QQQ", "IWM", "DIA"]
STOCKS = ["AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "TSLA", "AMD", "AVGO", "NFLX", "JPM", "BAC", "XOM",
          "COST", "WMT", "LLY", "UNH", "V", "MA", "ORCL", "CRM", "ADBE", "INTC", "MU", "QCOM", "PLTR", "UBER",
          "DIS", "BA", "CAT"]                                  # = bot.skill_trader.WATCH
SYMBOLS = ETFS + STOCKS
COST_RT = {s: (0.0002 if s in ETFS else 0.0004) for s in SYMBOLS}   # round trip: 2 bp ETFs (as orb_research), 4 bp stocks
NB = 78                                                  # 5-minute bars 09:30 .. 15:55
CACHE = ROOT / "data" / "dt5"
OUT_NPZ = ROOT / "out" / "daytrade_kernels.npz"
OUT_JSON = ROOT / "state" / "daytrade_kernels.json"


def bar_index(hm: str) -> int:
    h, m = int(hm[:2]), int(hm[3:])
    return (h * 60 + m - 570) // 5


# ------------------------------------------------------------------------------------------------ data
def _end_param(end: str, now=None) -> str:
    """02:00 UTC after the end day, but never later than 20 minutes ago: Alpaca's basic plan refuses
    SIP bars from the last 15 minutes (the scheduled run at 00:22 UTC asked for 02:00 and got HTTP 403)."""
    want = datetime.fromisoformat(f"{(date.fromisoformat(end) + timedelta(days=1)).isoformat()}T02:00:00+00:00")
    cap = (now or datetime.now(timezone.utc)) - timedelta(minutes=20)
    return min(want, cap).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch_symbol(call, sym: str, start: str, end: str):
    """{date: (78, 5) array o,h,l,c,v} of regular-session 5-minute bars, split-adjusted SIP."""
    q = {"symbols": sym, "timeframe": "5Min", "feed": "sip", "adjustment": "split", "limit": "10000", "sort": "asc",
         "start": f"{start}T12:00:00Z", "end": _end_param(end)}
    out, token, pages = {}, None, 0
    while True:
        if token:
            q["page_token"] = token
        for attempt in range(6):
            try:
                r = call("GET", "/v2/stocks/bars?" + urllib.parse.urlencode(q))
                break
            except Exception as e:  # noqa: BLE001 - rate limits and transient errors: back off and retry
                if attempt == 5:
                    raise
                time.sleep(2 + 4 * attempt)
                print(f"  {sym}: retry after {e}", flush=True)
        pages += 1
        for b in (r.get("bars") or {}).get(sym, []):
            t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
            k = (t.hour * 60 + t.minute - 570) // 5
            if 0 <= k < NB:
                a = out.setdefault(t.date().isoformat(), np.full((NB, 5), np.nan, np.float32))
                a[k] = (b["o"], b["h"], b["l"], b["c"], b.get("v", 0))
        token = r.get("next_page_token")
        if not token:
            return out, pages


EARLY_BAR = 42                         # the first bar after a 13:00 early close


def early_closes(V, dates=None, sym="SPY"):
    """Days the market closed at 13:00. From the exchange calendar (Alpaca's /v2/calendar, read-only) when the keys
    are present; otherwise from SPY's volume, which collapses at 13:00 on an early close (the bars after it hold only
    after-hours trades, which are not part of the session). Returns (bool array, source)."""
    if dates is not None:
        try:
            from bot.daytrade_live import Alpaca
            cal = Alpaca().call("GET", f"/v2/calendar?start={dates[0]}&end={dates[-1]}")
            short = {c["date"] for c in cal if c.get("close") and c["close"] < "16:00"}
            return np.array([d in short for d in dates]), "exchange calendar (Alpaca)"
        except Exception:  # noqa: BLE001 - no keys (offline): use the volume rule
            pass
    j = SYMBOLS.index(sym)
    with np.errstate(all="ignore"):
        before = np.nanmean(V[j, :, EARLY_BAR - 6:EARLY_BAR], axis=1)
        after = np.nan_to_num(np.nanmean(V[j, :, EARLY_BAR:EARLY_BAR + 6], axis=1))
    return (before > 0) & (after < 0.1 * before), "SPY volume collapse at 13:00"


def regular_session_only(early, *arrays):
    """On early-close days, the bars after 13:00 hold after-hours trades: drop them so that no signal, entry or exit
    uses them (the session's last close is then the 13:00 close). Takes and returns (S, D, 78) arrays."""
    out = []
    for a in arrays:
        a = a.copy()
        a[:, early, EARLY_BAR:] = np.nan
        out.append(a)
    return tuple(out)



def load_cache(call=None, end=None, symbols=SYMBOLS):
    """{sym: (days list, (D,78,5) array)} from data/dt5, topped up from Alpaca when call is given."""
    CACHE.mkdir(parents=True, exist_ok=True)
    end = end or (date.today() - timedelta(days=1)).isoformat()
    res = {}
    for s in symbols:
        f = CACHE / f"{s}.npz"
        days, X = [], np.zeros((0, NB, 5), np.float32)
        if f.exists():
            z = np.load(f)
            days, X = list(z["days"]), z["X"]
        if call is not None:
            frm = (date.fromisoformat(days[-1]) + timedelta(days=1)).isoformat() if days else START
            if frm <= end:
                t0 = time.time()
                new, pages = fetch_symbol(call, s, frm, end)
                nd = sorted(new)
                if nd:
                    days = days + nd
                    X = np.concatenate([X, np.stack([new[d] for d in nd])])
                    np.savez_compressed(f, days=np.array(days), X=X)
                print(f"bars {s}: +{len(nd)} sessions ({pages} pages, {time.time() - t0:.0f}s), {len(days)} total", flush=True)
        res[s] = (days, X)
    return res


def align(cache, symbols=SYMBOLS):
    """Common calendar = SPY's sessions. Returns dates, O,H,L,C,V each (S, D, 78) float32 (NaN = no bar)."""
    dates = list(cache["SPY"][0])
    pos = {d: i for i, d in enumerate(dates)}
    S, D = len(symbols), len(dates)
    A = np.full((5, S, D, NB), np.nan, np.float32)
    for j, s in enumerate(symbols):
        days, X = cache.get(s, ([], None))
        for i, d in enumerate(days):
            k = pos.get(d)
            if k is not None:
                A[:, j, k, :] = X[i].T
    return dates, A[0], A[1], A[2], A[3], A[4]


def synthetic(D=420, symbols=SYMBOLS, seed=0):
    """Random-walk bars for offline tests (no market data needed)."""
    rng = np.random.default_rng(seed)
    S = len(symbols)
    dates, d = [], date(2016, 1, 4)
    while len(dates) < D:
        if d.weekday() < 5:
            dates.append(d.isoformat())
        d += timedelta(days=1)
    vol = rng.uniform(0.0008, 0.0025, (S, 1, 1))
    r = rng.normal(0, 1, (S, D, NB)).astype(np.float32) * vol
    gap = rng.normal(0, 0.006, (S, D, 1)).astype(np.float32)
    r[:, :, :1] += gap
    lc = np.cumsum(r.reshape(S, -1), axis=1).reshape(S, D, NB) + np.log(rng.uniform(50, 400, (S, 1, 1)))
    C = np.exp(lc).astype(np.float32)
    # the overnight gap sits between yesterday's close and today's open; bar 0 itself only has its intrabar move
    O = np.concatenate([C[:, :, :1] / np.exp(r[:, :, :1] - gap), C[:, :, :-1]], axis=2)
    wig = np.abs(rng.normal(0, 1, (2, S, D, NB))).astype(np.float32) * vol * C
    H = np.maximum(O, C) + wig[0]
    L = np.minimum(O, C) - wig[1]
    V = rng.uniform(1e4, 1e6, (S, D, NB)).astype(np.float32)
    early = rng.random(D) < 0.01                                   # a few half days
    for m in (O, H, L, C, V):
        m[:, early, 42:] = np.nan
    return dates, O, H, L, C, V


# ------------------------------------------------------------------------------------------------ engine
def simulate(O, H, L, C, long_sig, short_sig, cost, exit_long=None, exit_short=None, stop=None, target=None,
             first=1, last=66, max_trades=1):
    """Vectorised over days. Signals at bar k's close (bool (D,78)) -> entry at bar k+1's open.
    stop/target: callables (entry (D,), side (D,), k) -> price arrays (NaN = none), evaluated at entry.
    exit_*: bool (D,78) signals at a bar's close -> exit at the next bar's open. Flat at the 15:55 bar's open,
    or at the last bar's close on a half day. Returns (net return on 1x notional (D,), trades (D,))."""
    D = O.shape[0]
    pos = np.zeros(D, np.int8); ent = np.zeros(D); st = np.full(D, np.nan); tg = np.full(D, np.nan)
    ret = np.zeros(D); ntr = np.zeros(D, np.int16)
    pend = np.zeros(D, np.int8)                      # pending entry side for the next open
    pexit = np.zeros(D, bool)
    valid = ~np.isnan(C)
    last_valid = np.where(valid.any(1), NB - 1 - np.argmax(valid[:, ::-1], axis=1), -1)

    def close_out(mask, px):
        nonlocal pos
        if not mask.any():
            return
        side = pos[mask].astype(float)
        ret[mask] += side * (px[mask] - ent[mask]) / ent[mask] - cost
        pos[mask] = 0; st[mask] = np.nan; tg[mask] = np.nan

    for k in range(NB):
        o, h, l, c = O[:, k], H[:, k], L[:, k], C[:, k]
        ok = valid[:, k]
        # 1. orders from the previous close fill at this open
        m = pexit & (pos != 0) & ok
        close_out(m, o)
        pexit[:] = False
        m = (pend != 0) & (pos == 0) & ok & (k < NB - 1)
        if m.any():
            pos[m] = pend[m]; ent[m] = o[m]; ntr[m] += 1
            if stop is not None:
                st[m] = stop(o, pos.astype(float), k)[m]
            if target is not None:
                tg[m] = target(o, pos.astype(float), k)[m]
        pend[:] = 0
        # 2. the 15:55 flatten at the open
        if k == NB - 1:
            close_out((pos != 0) & ok, o)
            break
        # 3. stops and targets inside the bar (stop first when both are touched: the conservative choice)
        lg, sh = (pos == 1) & ok, (pos == -1) & ok
        g1 = lg & (o <= st); g2 = sh & (o >= st)
        close_out(g1 | g2, o)
        s1 = (pos == 1) & ok & (l <= st); s2 = (pos == -1) & ok & (h >= st)
        close_out(s1 | s2, st.copy())
        t1 = (pos == 1) & ok & (o >= tg); t2 = (pos == -1) & ok & (o <= tg)
        close_out(t1 | t2, o)
        t1 = (pos == 1) & ok & (h >= tg); t2 = (pos == -1) & ok & (l <= tg)
        close_out(t1 | t2, tg.copy())
        # 4. half day: nothing after this bar -> close at its close
        end_now = ok & (last_valid == k) & (pos != 0)
        close_out(end_now, c)
        # 5. signals at this close
        if exit_long is not None:
            pexit |= (pos == 1) & exit_long[:, k] & ok
        if exit_short is not None:
            pexit |= (pos == -1) & exit_short[:, k] & ok
        flat_next = (pos == 0) | pexit
        can = ok & flat_next & (ntr < max_trades) & (k >= first) & (k <= last) & (last_valid > k)
        pend[can & long_sig[:, k]] = 1
        pend[can & short_sig[:, k] & ~long_sig[:, k]] = -1
    return ret, ntr


# ------------------------------------------------------------------------------------------------ indicators
def _flat(X):
    """(D,78) -> 1-D continuous series (NaN bars dropped) and the index map back."""
    m = ~np.isnan(X.ravel())
    return X.ravel()[m], m


def _unflat(v, m, shape):
    out = np.full(m.shape, np.nan, np.float64)
    out[m] = v
    return out.reshape(shape)


def ema(x, n):
    a = 2.0 / (n + 1); out = np.empty_like(x); acc = x[0]
    for i in range(len(x)):
        acc = a * x[i] + (1 - a) * acc; out[i] = acc
    return out


def rsi(C, n):
    x, m = _flat(C)
    d = np.diff(x, prepend=x[0]); up = np.maximum(d, 0); dn = np.maximum(-d, 0)
    a = 1.0 / n; ru = np.empty_like(x); rd = np.empty_like(x); u = v = 0.0
    for i in range(len(x)):
        u = (1 - a) * u + a * up[i]; v = (1 - a) * v + a * dn[i]; ru[i] = u; rd[i] = v
    r = 100 - 100 / (1 + ru / np.maximum(rd, 1e-12))
    r[:n] = 50
    return _unflat(r, m, C.shape)


def stoch(H, L, C, n):
    x, m = _flat(C); hh, _ = _flat(H); ll, _ = _flat(L)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    pad = lambda a, f: np.concatenate([np.full(n - 1, a[0]), a])  # noqa: E731
    HH = sw(pad(hh, 0), n).max(1); LL = sw(pad(ll, 0), n).min(1)
    k = 100 * (x - LL) / np.maximum(HH - LL, 1e-9)
    d = np.convolve(k, np.ones(3) / 3, mode="full")[:len(k)]
    return _unflat(k, m, C.shape), _unflat(d, m, C.shape)


def macd(C, f, s, g):
    x, m = _flat(C)
    mac = ema(x, f) - ema(x, s); sig = ema(mac, g)
    return _unflat(mac, m, C.shape), _unflat(mac - sig, m, C.shape)


def crosses_up(a, b):
    """a crosses above b at bar k (from <= at k-1 to > at k, within the session)."""
    prev = np.concatenate([np.full((a.shape[0], 1), np.nan), (a - b)[:, :-1]], axis=1)
    return (prev <= 0) & ((a - b) > 0)


def daily_context(O, H, L, C):
    """Per day, using only earlier days: previous close and the 20-day average of daily closes."""
    D = C.shape[0]
    with np.errstate(all="ignore"):
        lastc = np.array([row[~np.isnan(row)][-1] if (~np.isnan(row)).any() else np.nan for row in C])
    prev = np.concatenate([[np.nan], lastc[:-1]])
    sma = np.full(D, np.nan)
    cs = np.nancumsum(np.nan_to_num(lastc))
    for i in range(20, D):
        w = lastc[i - 20:i]
        sma[i] = np.nanmean(w) if (~np.isnan(w)).sum() >= 15 else np.nan
    return prev, sma


# ------------------------------------------------------------------------------------------------ kernels
def genotypes():
    """The parameter grid. Each entry: (family, params dict)."""
    G = []
    for rb in (1, 3, 6):
        for tx in (1.0, 2.0, 3.0, None):
            for stopm in ("other", "mid"):
                for tr in (False, True):
                    G.append(("ORB", dict(range_min=rb * 5, target_x=tx, stop=stopm, trend=tr)))
    for tx in (1.5, 3.0, None):
        for tr in (False, True):
            G.append(("ORB_PAIR", dict(target_x=tx, trend=tr)))
    for tr_ in (1.0, 2.0, 3.0):
        for last in ("10:45", "15:00"):
            G.append(("SKILL_CORE", dict(target_r=tr_, last=last)))
    for dev in (0.005, 0.01, 0.015, 0.02):
        for rep in (1, 3):
            G.append(("VWAP_REVERT", dict(dev=dev, repeats=rep)))
    for t in ("10:00", "11:00", "12:00", "13:30"):
        for mode in ("both", "long"):
            G.append(("VWAP_TREND", dict(at=t, mode=mode)))
    for n in (2, 7, 14):
        for lvl in (10, 20, 30):
            for ex in (50, 70):
                G.append(("RSI", dict(n=n, level=lvl, exit=ex, mode="revert")))
            G.append(("RSI", dict(n=n, level=lvl, exit=50, mode="momentum")))
    for n in (5, 14, 21):
        for lvl in (10, 20, 30):
            for mode in ("revert", "momentum"):
                G.append(("STOCHASTIC", dict(n=n, level=lvl, mode=mode)))
    for fsg in ((6, 13, 5), (12, 26, 9), (24, 52, 18)):
        for mode in ("cross", "zero", "cross_below_zero"):
            G.append(("MACD", dict(fast=fsg[0], slow=fsg[1], signal=fsg[2], mode=mode)))
    for gp in (0.005, 0.01, 0.02):
        for mode in ("fade", "go"):
            G.append(("GAP", dict(gap=gp, mode=mode)))
    for hold in (30, 60):
        for src in ("first30", "overnight+first30"):
            G.append(("INTRADAY_MOMENTUM", dict(hold=hold, source=src)))
    for sd in range(20):
        G.append(("RANDOM", dict(seed=sd)))
    return G


def first_break(C, hi, lo, k0):
    """Index of the first bar >= k0 whose close is outside [lo, hi] (D,), side (D,); -1/0 if none."""
    out = (C > hi[:, None]) | (C < lo[:, None])
    out[:, :k0] = False
    out &= ~np.isnan(C)
    any_ = out.any(1)
    k = np.where(any_, np.argmax(out, 1), -1)
    cl = np.take_along_axis(C, np.maximum(k, 0)[:, None], 1)[:, 0]
    side = np.where(any_, np.where(cl > hi, 1, -1), 0)
    return k, side


def one_hot(D, k, mask):
    s = np.zeros((D, NB), bool)
    idx = np.flatnonzero(mask & (k >= 0))
    s[idx, k[idx]] = True
    return s


def kernel(fam, p, O, H, L, C, V, ctx, cost, sym=None, pair=None, cache_ind=None):
    """Net daily return (D,) and trades (D,) of one genotype on one symbol."""
    D = C.shape[0]
    prev, sma = ctx
    z = np.zeros((D, NB), bool)
    ci = cache_ind if cache_ind is not None else {}
    if fam in ("ORB", "SKILL_CORE"):
        rb = p["range_min"] // 5 if fam == "ORB" else 3
        with np.errstate(all="ignore"):
            hi = np.nanmax(H[:, :rb], 1); lo = np.nanmin(L[:, :rb], 1)
        ok = ~np.isnan(hi) & ~np.isnan(lo) & (hi > lo) & ~np.isnan(C[:, 0])
        if fam == "ORB":
            k, side = first_break(C, hi, lo, rb)
            last = bar_index("15:00")
            ok &= k <= last
            if p["trend"]:
                cl = np.take_along_axis(C, np.maximum(k, 0)[:, None], 1)[:, 0]
                ok &= ~np.isnan(sma) & ((cl > sma) == (side == 1))
            ls, ss = one_hot(D, k, ok & (side == 1)), one_hot(D, k, ok & (side == -1))
            width = hi - lo; mid = (hi + lo) / 2
            stp = (lambda e, sd, kk: np.where(sd > 0, lo, hi)) if p["stop"] == "other" else (lambda e, sd, kk: mid)
            tx = p["target_x"]
            tgt = None if tx is None else (lambda e, sd, kk: e + sd * tx * width)
            return simulate(O, H, L, C, ls, ss, cost, stop=stp, target=tgt, first=rb, last=last)
        # skill pack core: first close above the range high, breakout bar starting 09:45..last-5min, long only
        above = (C > hi[:, None]); above[:, :3] = False; above &= ~np.isnan(C)
        k = np.where(above.any(1), np.argmax(above, 1), -1)
        last = bar_index(p["last"]) - 1
        ok &= (k >= 3) & (k <= last)
        mid = (hi + lo) / 2
        ls = one_hot(D, k, ok)
        tr_ = p["target_r"]
        return simulate(O, H, L, C, ls, z, cost, stop=lambda e, sd, kk: mid,
                        target=lambda e, sd, kk: e + tr_ * (e - mid), first=3, last=last)
    if fam == "ORB_PAIR":
        if pair is None:
            return np.zeros(D), np.zeros(D, np.int16)
        Oo, Ho, Lo, Co = pair
        with np.errstate(all="ignore"):
            hi = np.nanmax(H[:, :3], 1); lo = np.nanmin(L[:, :3], 1)
            hio = np.nanmax(Ho[:, :3], 1); loo = np.nanmin(Lo[:, :3], 1)
        ka, sa = first_break(C, hi, lo, 3); kb, sb = first_break(Co, hio, loo, 3)
        ok = (ka >= 0) & (kb >= 0) & (sa == sb) & (sa != 0)
        k = np.maximum(ka, kb)
        last = bar_index("15:00")
        ok &= k <= last
        if p["trend"]:
            # the live code compares the price at the confirmation bar with the 20-day average
            cl = np.take_along_axis(C, np.maximum(k, 0)[:, None], 1)[:, 0]
            ok &= ~np.isnan(sma) & ((cl > sma) == (sa == 1))
        ls, ss = one_hot(D, k, ok & (sa == 1)), one_hot(D, k, ok & (sa == -1))
        width = hi - lo
        tx = p["target_x"]
        return simulate(O, H, L, C, ls, ss, cost, stop=lambda e, sd, kk: np.where(sd > 0, lo, hi),
                        target=None if tx is None else (lambda e, sd, kk: e + sd * tx * width), first=3, last=last)
    if fam in ("VWAP_REVERT", "VWAP_TREND"):
        if "vwap" not in ci:
            typ = (H + L + C) / 3
            vv = np.nan_to_num(V); pv = np.nan_to_num(typ) * vv
            ci["vwap"] = np.cumsum(pv, 1) / np.maximum(np.cumsum(vv, 1), 1e-9)
        vw = ci["vwap"]
        if fam == "VWAP_REVERT":
            dev = p["dev"]
            dv = C / vw - 1
            ls = dv < -dev; ss = dv > dev
            ls[:, :6] = False; ss[:, :6] = False
            return simulate(O, H, L, C, ls, ss, cost, exit_long=C >= vw, exit_short=C <= vw,
                            stop=lambda e, sd, kk: e * (1 - sd * dev), first=6, last=bar_index("15:00"),
                            max_trades=p["repeats"])
        k = bar_index(p["at"]) - 1
        ls = z.copy(); ss = z.copy()
        ls[:, k] = C[:, k] > vw[:, k]
        if p["mode"] == "both":
            ss[:, k] = C[:, k] < vw[:, k]
        return simulate(O, H, L, C, ls, ss, cost, first=k, last=k)
    if fam == "RSI":
        key = ("rsi", p["n"])
        if key not in ci:
            ci[key] = rsi(C, p["n"])
        r = ci[key]
        lvl, ex = p["level"], p["exit"]
        if p["mode"] == "revert":
            ls, ss = r < lvl, r > 100 - lvl
            el, es = r > ex, r < 100 - ex
        else:
            ls, ss = r > 100 - lvl, r < lvl
            el, es = r < 50, r > 50
        return simulate(O, H, L, C, ls, ss, cost, exit_long=el, exit_short=es, first=1, last=bar_index("15:00"),
                        max_trades=3)
    if fam == "STOCHASTIC":
        key = ("stoch", p["n"])
        if key not in ci:
            ci[key] = stoch(H, L, C, p["n"])
        K, Dd = ci[key]
        lvl = p["level"]
        if p["mode"] == "revert":
            ls = crosses_up(K, Dd) & (K < lvl + 10)
            ss = crosses_up(Dd, K) & (K > 90 - lvl)
            el, es = K > 100 - lvl, K < lvl
        else:
            ls = crosses_up(K, np.full_like(K, 100 - lvl)); ss = crosses_up(np.full_like(K, lvl), K)
            el, es = K < 50, K > 50
        return simulate(O, H, L, C, ls, ss, cost, exit_long=el, exit_short=es, first=1, last=bar_index("15:00"),
                        max_trades=3)
    if fam == "MACD":
        key = ("macd", p["fast"], p["slow"], p["signal"])
        if key not in ci:
            ci[key] = macd(C, p["fast"], p["slow"], p["signal"])
        M, Hh = ci[key]
        zero = np.zeros_like(M)
        if p["mode"] == "cross":
            ls, ss = crosses_up(Hh, zero), crosses_up(zero, Hh)
        elif p["mode"] == "zero":
            ls, ss = crosses_up(M, zero), crosses_up(zero, M)
        else:
            ls, ss = crosses_up(Hh, zero) & (M < 0), crosses_up(zero, Hh) & (M > 0)
        el, es = crosses_up(zero, Hh), crosses_up(Hh, zero)
        return simulate(O, H, L, C, ls, ss, cost, exit_long=el, exit_short=es, first=1, last=bar_index("15:00"),
                        max_trades=6)
    if fam == "GAP":
        gp = O[:, 0] / prev - 1
        big = np.abs(gp) > p["gap"]
        big &= ~np.isnan(gp)
        s = np.sign(np.nan_to_num(gp))
        ls, ss = z.copy(), z.copy()
        if p["mode"] == "fade":
            ls[:, 0] = big & (s < 0); ss[:, 0] = big & (s > 0)
            return simulate(O, H, L, C, ls, ss, cost, stop=lambda e, sd, kk: e * (1 - sd * p["gap"]),
                            target=lambda e, sd, kk: prev, first=0, last=0)
        ls[:, 0] = big & (s > 0); ss[:, 0] = big & (s < 0)
        return simulate(O, H, L, C, ls, ss, cost, stop=lambda e, sd, kk: prev, first=0, last=0)
    if fam == "INTRADAY_MOMENTUM":
        k30 = bar_index("10:00") - 1
        base = C[:, k30] / O[:, 0] - 1
        if p["source"] != "first30":
            base = C[:, k30] / prev - 1
        k = bar_index("15:55") - p["hold"] // 5 - 1
        ls, ss = z.copy(), z.copy()
        ls[:, k] = np.nan_to_num(base) > 0; ss[:, k] = np.nan_to_num(base) < 0
        return simulate(O, H, L, C, ls, ss, cost, first=k, last=k)
    if fam == "RANDOM":
        rng = np.random.default_rng(1000 + p["seed"] * 7919 + (zlib.crc32(sym.encode()) % 997 if sym else 0))
        k = rng.integers(1, bar_index("15:00") + 1, D)
        side = rng.choice([-1, 1], D)
        hold = rng.integers(1, 40, D)
        ls = one_hot(D, k, side > 0); ss = one_hot(D, k, side < 0)
        ex = one_hot(D, np.minimum(k + hold, NB - 2), np.ones(D, bool))
        return simulate(O, H, L, C, ls, ss, cost, exit_long=ex, exit_short=ex, first=1, last=bar_index("15:00"))
    raise ValueError(fam)


def build_kernels(dates, O, H, L, C, V, symbols=SYMBOLS, log=print):
    G = genotypes()
    S, D = len(symbols), len(dates)
    R = np.zeros((len(G), S, D), np.float32)
    N = np.zeros((len(G), S, D), np.int8)
    avail = np.zeros((len(G), S), bool)
    t0 = time.time()
    for j, s in enumerate(symbols):
        ctx = daily_context(O[j], H[j], L[j], C[j])
        ci = {}
        pair = None
        if s in ("SPY", "QQQ"):
            o_ = symbols.index("QQQ" if s == "SPY" else "SPY")
            pair = (O[o_], H[o_], L[o_], C[o_])
        for g, (fam, p) in enumerate(G):
            if fam == "ORB_PAIR" and pair is None:
                continue
            r, n = kernel(fam, p, O[j], H[j], L[j], C[j], V[j], ctx, COST_RT[s], sym=s, pair=pair, cache_ind=ci)
            R[g, j] = np.nan_to_num(r); N[g, j] = np.minimum(n, 127); avail[g, j] = True
        log(f"kernels {s}: {time.time() - t0:.0f}s", flush=True)
    return G, R, N, avail


# ------------------------------------------------------------------------------------------------ live replays
def live_skill_core(dates, O, H, L, C, symbols=SYMBOLS, risk=0.005, max_trades=3, target_r=2.0, pos_cap=1.0):
    """The skill pack's mechanical core at account level: up to 3 trades a day across the 30 stocks (earliest
    breakouts first, ties in watchlist order), $500 risk = 0.5% of $100k, position at most 1x the account.
    Returns daily account return (D,) and the trade list."""
    D = len(dates)
    cand = []
    for j, s in enumerate(symbols):
        if s not in STOCKS:
            continue
        Oj, Hj, Lj, Cj = O[j], H[j], L[j], C[j]
        with np.errstate(all="ignore"):
            hi = np.nanmax(Hj[:, :3], 1); lo = np.nanmin(Lj[:, :3], 1)
        above = (Cj > hi[:, None]); above[:, :3] = False; above &= ~np.isnan(Cj)
        k = np.where(above.any(1), np.argmax(above, 1), -1)
        ok = (k >= 3) & (k <= bar_index("10:45") - 1) & ~np.isnan(hi) & (hi > lo)
        for d in np.flatnonzero(ok):
            cand.append((d, int(k[d]), STOCKS.index(s), j, float(hi[d]), float(lo[d])))
    cand.sort()
    out = np.zeros(D); trades = []
    taken = {}
    for d, k, _, j, hi, lo in cand:
        if taken.get(d, 0) >= max_trades or k + 1 >= NB - 1:
            continue
        e = O[j, d, k + 1]
        if np.isnan(e):
            continue
        mid = (hi + lo) / 2
        per = e - mid
        if per <= 0.01:
            continue
        tgt = e + target_r * per
        x = None
        for kk in range(k + 1, NB):
            o, h, l = O[j, d, kk], H[j, d, kk], L[j, d, kk]
            if np.isnan(o):
                break
            if kk == NB - 1:
                x = o; break
            if o <= mid: x = o; break
            if l <= mid: x = mid; break
            if o >= tgt: x = o; break
            if h >= tgt: x = tgt; break
        if x is None:
            valid = C[j, d][~np.isnan(C[j, d])]
            x = valid[-1]
        r_mult = ((x - e) - COST_RT[symbols[j]] * e) / per
        rf = min(risk, pos_cap * per / e)            # 1x position cap: a tight stop cannot risk the full $500
        out[d] += rf * r_mult
        taken[d] = taken.get(d, 0) + 1
        trades.append((dates[d], symbols[j], round(float(r_mult), 4), round(rf, 5)))
    return out, trades


def live_orb_pair(dates, http=None):
    """The live ORB pair rule exactly as tools/orb_research replays it (raw SPY/QQQ bars from its own cache), turned
    into daily account returns: $500 risk (0.5%) on the first trade, half on a same-day second trade (QQQ after SPY,
    the live loop's order), position at most 2x the account."""
    from tools import orb_research as orr
    cache = orr.load_bars(http) if http is not None else json.loads(__import__("gzip").open(orr.CACHE, "rt").read())
    ctx = orr.features(cache)
    trend = lambda t: (t["entry"] > t["f_sma20"]) == (t["side"] == 1)  # noqa: E731 - same filter as the research
    tr = []
    for s_, o_ in (("SPY", "QQQ"), ("QQQ", "SPY")):
        for d, bs in cache.get(s_, {}).items():
            ob = cache.get(o_, {}).get(d)
            if not ob or not ctx.get((s_, d)):
                continue
            t = orr.confirmed_trade(bs, s_, ob, 3.0)
            if t:
                t = dict(t, sym=s_, date=d, **{"f_" + k: v for k, v in ctx[(s_, d)].items()})
                if trend(t):
                    tr.append(t)
    pos = {d: i for i, d in enumerate(dates)}
    out = np.zeros(len(dates))
    by_day = {}
    for t in sorted(tr, key=lambda t: (t["date"], 0 if t["sym"] == "SPY" else 1)):
        i = pos.get(t["date"])
        if i is None:
            continue
        second = by_day.get(t["date"], 0) > 0
        budget = 0.0025 if second else 0.005
        rf = min(budget, 2.0 * t["risk"] / t["entry"])
        out[i] += rf * t["r"]
        by_day[t["date"]] = by_day.get(t["date"], 0) + 1
    rs = [t["r"] for t in tr]
    return out, {"trades": len(rs), "avg_r": float(np.mean(rs)) if rs else None,
                 "first_half_avg_r": float(np.mean([t["r"] for t in tr if t["date"] < "2021-01-01"] or [np.nan])),
                 "second_half_avg_r": float(np.mean([t["r"] for t in tr if t["date"] >= "2021-01-01"] or [np.nan]))}


# ------------------------------------------------------------------------------------------------ main
def stats_row(r):
    nz = r[r != 0]
    return {"days_traded": int((r != 0).sum()), "mean_bp_per_day": round(float(r.mean() * 1e4), 3),
            "mean_bp_per_trade_day": round(float(nz.mean() * 1e4), 3) if len(nz) else None,
            "sharpe": round(float(r.mean() / r.std() * np.sqrt(252)), 3) if r.std() > 0 else None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--fetch-only", action="store_true", help="only top up the bar cache (so the workflow can save it)")
    a = ap.parse_args(argv)
    if a.fetch_only:
        from bot.daytrade_live import Alpaca
        api = Alpaca()
        load_cache(lambda m, p: api.call(m, p, data=True))
        return {}
    t0 = time.time()
    http = None
    if a.synthetic:
        dates, O, H, L, C, V = synthetic()
    else:
        from bot.daytrade_live import Alpaca
        api = Alpaca()
        http = lambda m, p: api.call(m, p, data=True)  # noqa: E731
        cache = load_cache(http)
        dates, O, H, L, C, V = align(cache)
        # on 13:00 early closes the 5-minute grid holds after-hours prints after 13:00: the regular session only
        early, src = early_closes(V, dates)
        O, H, L, C, V = regular_session_only(early, O, H, L, C, V)
        print(f"{int(early.sum())} early closes from the {src}: bars after 13:00 removed on those days", flush=True)
    print(f"{len(dates)} sessions {dates[0]}..{dates[-1]}, {len(SYMBOLS)} symbols, data {time.time() - t0:.0f}s", flush=True)
    G, R, N, avail = build_kernels(dates, O, H, L, C, V)
    skill, skill_tr = live_skill_core(dates, O, H, L, C)
    try:
        orb, orb_chk = live_orb_pair(dates, http) if not a.synthetic else (np.zeros(len(dates)), {"note": "synthetic"})
    except Exception as e:  # noqa: BLE001
        orb, orb_chk = np.zeros(len(dates)), {"error": str(e)}
    daily = np.full((len(SYMBOLS), len(dates)), np.nan, np.float32)
    with np.errstate(all="ignore"):
        lastc = np.array([[row[~np.isnan(row)][-1] if (~np.isnan(row)).any() else np.nan for row in C[j]] for j in range(len(SYMBOLS))])
    daily[:, 1:] = lastc[:, 1:] / lastc[:, :-1] - 1
    OUT_NPZ.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT_NPZ, R=R, N=N, avail=avail, dates=np.array(dates), symbols=np.array(SYMBOLS),
                        genotypes=np.array(json.dumps(G)), live_orb_pair=orb.astype(np.float32),
                        live_skill_core=skill.astype(np.float32), daily_close_ret=daily,
                        cost_rt=np.array([COST_RT[s] for s in SYMBOLS]))
    research = {}
    try:
        rr = json.loads((ROOT / "state" / "orb_research.json").read_text())
        research = next((r for r in rr["rows"] if r["name"] == "Live rule now, target 3.0x range"), {})
    except Exception:  # noqa: BLE001
        pass
    fam = {}
    for g, (f, p) in enumerate(G):
        m = avail[g]
        fam.setdefault(f, []).append(float(R[g][m].mean() * 1e4) if m.any() else 0.0)
    summ = {"generated": date.today().isoformat(), "synthetic": bool(a.synthetic), "sessions": len(dates),
            "from": dates[0], "to": dates[-1], "symbols": SYMBOLS, "genotypes": len(G),
            "families": {f: {"genotypes": len(v), "best_mean_bp_per_symbol_day": round(max(v), 3),
                             "median_mean_bp_per_symbol_day": round(float(np.median(v)), 3)} for f, v in fam.items()},
            "live_orb_pair": dict(stats_row(orb), check=orb_chk,
                                  research_says={k: research.get(k) for k in ("all", "first", "second")} if research else None),
            "live_skill_core": dict(stats_row(skill), trades=len(skill_tr),
                                    avg_r=round(float(np.mean([t[2] for t in skill_tr])), 4) if skill_tr else None),
            "npz_mb": round(OUT_NPZ.stat().st_size / 1e6, 1), "seconds": round(time.time() - t0)}
    if not a.synthetic:
        OUT_JSON.write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: summ[k] for k in ("sessions", "genotypes", "npz_mb", "seconds")}), flush=True)
    print("live ORB pair:", json.dumps(summ["live_orb_pair"])[:600], flush=True)
    print("live skill core:", json.dumps(summ["live_skill_core"]), flush=True)
    return summ


if __name__ == "__main__":
    main()
