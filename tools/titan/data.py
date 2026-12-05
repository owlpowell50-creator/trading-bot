"""
data.py - the data PROJECT TITAN was missing, fetched in GitHub (where the keys and the network are) and saved as DERIVED
figures only.

  credit_history()  Moody's Baa and Aaa corporate yields over the 10-year Treasury (FRED BAA10Y, AAA10Y; daily since 1986),
                    saved as monthly averages. The ICE high-yield spread in state/macro.json covers only the last three years
                    (FRED keeps three years of ICE BofA history), so regime.py uses these for the long history.
  stock_stats()     single-stock daily bars from Alpaca (SIP, adjusted) for the S&P 500 and the network's documented companies,
                    used INSIDE the run: only derived statistics are saved (returns over set windows, drawdown from the 252-day
                    high, 63-day volatility, beta to SPY, the window around a traced shock) plus a hash of the bars. Raw prices
                    are never committed (market-data licensing; the same rule as bot/reality/fetch.py and the FB45 workflow).
  valuation()       FB41's fundamentals (the SEC warehouse: latest annual 10-K values, fine for TODAY's snapshot, never for a
                    past date, F-004) with the latest Alpaca close: P/E, earnings yield, free-cash-flow yield, revenue growth,
                    FB41's quality checks, and each company's rank inside its GICS sector.
Every function records what failed and never fills a gap with a guess.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from .common import ROOT, STATE, jread, now, r, write_json

UA = "trading-bot research (github.com/owlpowell50-creator/trading-bot)"
DOCUMENTED_TICKERS = ["NVDA", "AMD", "INTC", "MU", "AVGO", "QCOM", "AAPL", "FN", "TSM", "ASML"]
SHOCK_WINDOW = ("2026-10-06", "2026-12-04")      # NVIDIA's swing high to the latest FB45 record (the traced development)


def fred_csv(sid, start="1986-01-01", tries=3):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}"
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/csv"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                rows = resp.read().decode().strip().splitlines()[1:]
            out = []
            for line in rows:
                d, v = line.split(",")[:2]
                if v not in (".", ""):
                    out.append((d, float(v)))
            return out
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"FRED {sid}: {last}")


def monthly_avg(rows):
    acc = {}
    for d, v in rows:
        acc.setdefault(d[:7], []).append(v)
    return {m: round(sum(v) / len(v), 4) for m, v in sorted(acc.items())}


CREDIT_RUN_ONLY = ROOT / "data" / "titan_credit_history.json"     # full series: inside the GitHub run only, never committed
CREDIT_LICENSE = ("Moody's data via FRED: Moody's forbids copying, redistributing or storing it for later use without consent, so the "
                  "monthly series stays inside the run; the repo keeps derived credit labels and the latest month only")


def credit_history(save=True):
    out = {"generated": now(), "source": "FRED, Federal Reserve Bank of St. Louis: Moody's Seasoned Baa / Aaa Corporate Bond Yield relative to the "
                                        "10-Year Treasury Constant Maturity (BAA10Y, AAA10Y); monthly averages of daily values",
           "series": {}, "errors": []}
    for sid in ("BAA10Y", "AAA10Y"):
        try:
            rows = fred_csv(sid)
            out["series"][sid] = {"monthly": monthly_avg(rows), "first": rows[0][0], "last": rows[-1][0], "days": len(rows)}
        except Exception as e:  # noqa: BLE001
            out["errors"].append(f"{type(e).__name__}: {e}")
    if save:
        write_json(CREDIT_RUN_ONLY, out)
        write_json(STATE / "credit_history.json", credit_public(out))
    return out


def credit_public(full):
    """What may be committed: per-month credit labels (derived with regime.baa_label) and the latest month as one cited figure."""
    from .regime import baa_label
    pub = {"generated": full.get("generated"), "source": full.get("source"), "license": CREDIT_LICENSE, "errors": full.get("errors", []), "series": {}}
    for sid, ser in (full.get("series") or {}).items():
        m = ser.get("monthly") or {}
        ks = sorted(m)
        done = [k for k in ks if k < (ser.get("last") or "9999-99")[:7]]      # the last month is partial until it ends
        x = {"first": ser.get("first"), "last": ser.get("last"), "days": ser.get("days"), "months": len(ks),
             "latest": {"month": done[-1], "value": m[done[-1]], "note": "the last complete month: one cited figure"} if done else None}
        if sid == "BAA10Y":
            x["labels"] = {k: baa_label(m[k], m[k] - m[ks[i - 3]] if i >= 3 else None) for i, k in enumerate(ks)}
        pub["series"][sid] = x
    return pub


# ------------------------------------------------------------------------------------------------ single stocks (derived only)
def _stats(bars, spy, window=SHOCK_WINDOW):
    c = [b["c"] for b in bars]
    d = [b["d"] for b in bars]
    if len(c) < 260:
        return {"available": False, "why": f"{len(c)} bars"}
    rets = [c[i] / c[i - 1] - 1 for i in range(1, len(c))]
    sp = {b["d"]: b["c"] for b in spy}
    pairs = [(c[i] / c[i - 1] - 1, sp[d[i]] / sp[d[i - 1]] - 1) for i in range(len(c) - 252, len(c)) if d[i] in sp and d[i - 1] in sp]
    beta = None
    if len(pairs) > 100:
        mx = sum(b for _, b in pairs) / len(pairs)
        my = sum(a for a, _ in pairs) / len(pairs)
        vx = sum((b - mx) ** 2 for _, b in pairs)
        beta = sum((a - my) * (b - mx) for a, b in pairs) / vx if vx else None
    last63 = rets[-63:]
    vol = math.sqrt(sum((x - sum(last63) / 63) ** 2 for x in last63) / 62) * math.sqrt(252)

    def ret(n):
        return c[-1] / c[-1 - n] - 1 if len(c) > n else None
    wa = [i for i, x in enumerate(d) if x >= window[0]]
    wb = [i for i, x in enumerate(d) if x <= window[1]]
    shock = c[wb[-1]] / c[wa[0]] - 1 if wa and wb and wb[-1] > wa[0] else None
    return {"available": True, "as_of": d[-1], "ret_21": r(ret(21)), "ret_63": r(ret(63)), "ret_252": r(ret(252)),
            "drawdown_252": r(c[-1] / max(c[-252:]) - 1), "vol_63": r(vol), "beta_spy_252": r(beta, 3),
            "shock_window": {"from": window[0], "to": window[1], "return": r(shock)}, "last_close": round(c[-1], 4)}


def stock_stats(provider=None, symbols=None, save=True):
    from bot.opportunity import universe as UV
    from bot.opportunity.marketdata import AlpacaData
    prov = provider or AlpacaData()
    members = {m["symbol"]: m for m in UV.resolve("index:sp500")["members"]}
    syms = sorted(set(symbols or members) | set(DOCUMENTED_TICKERS) | {"SPY"})
    end = datetime.now(timezone.utc)
    bars = prov.daily_bars(syms, (end - timedelta(days=760)).date().isoformat(), end)
    spy = bars.get("SPY") or []
    h = hashlib.sha256()
    out = {"generated": now(), "provider": getattr(prov, "name", "?"), "symbols_requested": len(syms), "stats": {}, "missing": [],
           "licensing": "raw prices are used inside the run and not saved; only these derived figures are",
           "note": "single-stock statistics for research context; not a signal"}
    for s in syms:
        b = bars.get(s) or []
        h.update(json.dumps([(x["d"], x["c"]) for x in b]).encode())
        st = _stats(b, spy) if b else {"available": False, "why": "no bars"}
        if not st.get("available"):
            out["missing"].append(s)
            continue
        st["sector"] = members.get(s, {}).get("sector")
        st["sub_industry"] = members.get(s, {}).get("sub_industry")
        out["stats"][s] = st
    out["bars_sha256"] = h.hexdigest()
    if save:
        write_json(STATE / "stock_stats.json", public_copy(out))
    return out                      # in memory only: still holds last_close, which valuation() needs in the same run


def public_copy(stats):
    """What may be committed: derived figures only. The latest close is a raw price (licensing), so it stays in memory."""
    pub = dict(stats)
    pub["stats"] = {s: {k: v for k, v in st.items() if k not in RAW_PRICE_FIELDS} for s, st in (stats.get("stats") or {}).items()}
    return pub


RAW_PRICE_FIELDS = ("last_close",)


def valuation(stats=None, sec=None, save=True):
    """Today's valuation snapshot for S&P 500 companies: FB41 metrics + quality + valuation at the latest close."""
    from bot.opportunity import fundamentals as FU
    from bot.opportunity import universe as UV
    stats = stats or jread(STATE / "stock_stats.json") or {}
    if not any("last_close" in st for st in (stats.get("stats") or {}).values()):
        res = {"generated": now(), "available": False, "why": "needs this run's closes in memory (stock_stats() then valuation(stats=...)): "
                                                             "closes are raw prices and are never saved"}
        if save:
            write_json(STATE / "valuation.json", res)
        return res
    sec = sec if sec is not None else FU.load()
    if not sec:
        res = {"generated": now(), "available": False, "why": "SEC warehouse (data/sec_fundamentals.jsonl.gz) missing: fetched from the sec-data branch in GitHub"}
        if save:
            write_json(STATE / "valuation.json", res)
        return res
    members = {m["symbol"]: m for m in UV.resolve("index:sp500")["members"]}
    today = datetime.now(timezone.utc).date().isoformat()
    rows = {}
    for s, m in members.items():
        st = (stats.get("stats") or {}).get(s)
        rec = sec.get(s) or sec.get(s.replace(".", "-"))
        if not st or not rec:
            continue
        met = FU.metrics(rec, today)
        if not met.get("available"):
            continue
        q = FU.quality(met)
        v = FU.valuation(met, st["last_close"])
        rows[s] = {"sector": m.get("sector"), "sub_industry": m.get("sub_industry"), "price_as_of": st["as_of"], "pe": v.get("pe"),
                   "earnings_yield": v.get("earnings_yield"), "fcf_yield": v.get("fcf_yield"), "revenue_growth": r(met.get("revenue_growth")),
                   "operating_margin": r(met.get("operating_margin")), "quality_score": q.get("score"), "financial": FU.is_financial(met),
                   "stale_fundamentals": met.get("stale"), "latest_period_end": met.get("latest_period_end"),
                   "filing": (met.get("last_annual_filing") or {}).get("date"), "assumption": v.get("assumption")}
    for x in rows.values():
        x["loss_making"] = x["earnings_yield"] is not None and x["earnings_yield"] <= 0
    for x, pct in sector_ey_percentiles(rows).items():
        rows[x]["earnings_yield_pct_in_sector"] = pct
    res = {"generated": now(), "available": True, "companies": len(rows), "rows": rows,
           "source": FU.SOURCE + "; prices: Alpaca SIP latest close (state/titan/stock_stats.json)",
           "limits": ["latest annual 10-K values: right for today's snapshot, never for a past date (F-004)",
                      "shares implied from net income / diluted EPS (not split-checked)", "financial companies (SIC 6000-6799) have no quality score",
                      "loss-making companies have no earnings-based valuation and are not ranked (earnings_yield_pct_in_sector is empty)",
                      "revenue growth is reported growth: acquisitions count (no organic split)"]}
    if save:
        write_json(STATE / "valuation.json", res)
    return res


def sector_ey_percentiles(rows):
    """Earnings-yield rank within each sector among profitable companies only: 0 = most expensive, 1 = cheapest.
    A loss-making company has no P/E: ranking its negative earnings yield as 'most expensive' would mislabel it."""
    by_sector, out = {}, {}
    for s, x in rows.items():
        if x.get("earnings_yield") is not None and x["earnings_yield"] > 0:
            by_sector.setdefault(x.get("sector"), []).append(s)
    for names in by_sector.values():
        ey = sorted((rows[s]["earnings_yield"], s) for s in names)
        for rank, (_, s) in enumerate(ey):
            out[s] = round(rank / max(1, len(ey) - 1), 3)
    return out


def run_all():
    """The GitHub step: each part independently, failures recorded."""
    out = {"ran": now(), "parts": {}}
    mem = {}

    def _stock_stats():
        mem["stats"] = stock_stats()
        return mem["stats"]
    for name, fn in (("credit_history", credit_history), ("stock_stats", _stock_stats), ("valuation", lambda: valuation(stats=mem.get("stats")))):
        try:
            res = fn()
            out["parts"][name] = {"ok": not res.get("errors") and res.get("available", True), "summary": {k: res.get(k) for k in ("companies", "symbols_requested", "errors")
                                                                                                         if k in res}}
        except Exception as e:  # noqa: BLE001
            out["parts"][name] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
    write_json(STATE / "data_run.json", out)
    return out
