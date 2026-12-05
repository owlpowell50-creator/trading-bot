"""
factor_data.py - point-in-time data for the stock-factor test of Financial Brain 40.0 (research only; never trades).

The comparison that was BLOCKED on 4 Dec: the owner's warehouse has stock prices only from Nov 2024 and no delisted
companies. This builds what the test needs, in GitHub Actions (SEC and Alpaca are reachable there; keys stay in secrets),
following the rules recorded before any data was seen (challengers log FB40-PROTOCOL-A1):

  sec     SEC bulk companyfacts (every XBRL filer, delisted ones included): for each annual 10-K value the FIRST filed
          figure and its filing date (restatements ignored); shares outstanding by filing date.
          -> data/factor/sec.json.gz (Actions cache)
  prices  Alpaca assets, active AND inactive (delisted), matched to SEC CIKs (current tickers from SEC's ticker file,
          delisted names by normalised name); monthly bars 2015-2026, raw / split-adjusted / split+dividend-adjusted.
          -> data/factor/prices.npz (Actions cache only: exchange data is never published)
  build   monthly universe (the 1,000 most traded common stocks by 3-month dollar volume, price >= $5), the three
          composites, top-20% equal-weight portfolios rebalanced monthly with 20 bp per unit of turnover, plus the
          equal-weight universe and SPY. -> state/fb40_factors.json: DERIVED monthly returns and counts only, no prices.
  selftest offline run on synthetic data

A value is used only from the day after it was first filed (here: filed before the month's last calendar day minus one).
Market value = split-adjusted price x shares outstanding x the split factor at the shares' as-of date.
"""
from __future__ import annotations

import gzip
import io
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DIR = ROOT / "data" / "factor"
SEC_FILE = DIR / "sec.json.gz"
PRICES = DIR / "prices.npz"
OUT = ROOT / "state" / "fb40_factors.json"
SEC_ZIP = "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip"
SEC_TICKERS = "https://www.sec.gov/files/company_tickers_exchange.json"
FIRST_MONTH, LAST_MONTH = "2015-01", "2026-11"
START_RETURNS = "2017-01"              # first portfolio formed at the end of Dec 2016
UNIVERSE_N, MIN_PRICE, TOP_SHARE, COST = 1000, 5.0, 0.20, 0.0020
ANNUAL = {"10-K", "10-K/A", "10-KT", "10-KT/A"}
FLOW = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "SalesRevenueServicesNet",
                "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue", "ElectricUtilityRevenue",
                "OilAndGasRevenue"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfServices"],
    "gross_profit": ["GrossProfit"],
    "net_income": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
}
INSTANT = {
    "assets": ["Assets"],
    "liabilities": ["Liabilities"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "equity_total": ["StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest", "StockholdersEquity"],
}
SHARES = [("shares_dei", "dei", "EntityCommonStockSharesOutstanding"),
          ("shares_cs", "us-gaap", "CommonStockSharesOutstanding"),
          ("shares_wad", "us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding")]
COMPOSITES = {
    "F1 quality + value + free cash flow": [("roe", 1), ("gpa", 1), ("accruals", -1), ("ep", 1), ("bp", 1), ("fcfp", 1)],
    "F2 growth + profitability + resilience": [("rev_growth", 1), ("gpa", 1), ("roe", 1), ("leverage", -1)],
    "F3 low volatility": [("vol12", -1)],
}


# ------------------------------------------------------------------------------------------------ SEC
def _ua():
    return os.environ.get("SEC_USER_AGENT") or "TradingBotResearch admin@tradingbot-research.example"


def _download(url, path=None):
    req = urllib.request.Request(url, headers={"User-Agent": _ua(), "Accept-Encoding": "identity"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                if path is None:
                    return r.read()
                with open(path, "wb") as f:
                    while True:
                        b = r.read(1 << 22)
                        if not b:
                            return path
                        f.write(b)
        except Exception as e:  # noqa: BLE001
            if attempt == 4:
                raise
            print(f"download retry {attempt + 1}: {type(e).__name__}", flush=True)
            time.sleep(10 * (attempt + 1))


def _first_filed(recs, flow):
    """[(end, val, filed)] keeping, for each period end, the value of its FIRST filing (annual forms only)."""
    by_end = {}
    for o in recs:
        if o.get("form") not in ANNUAL:
            continue
        end, filed, val = o.get("end"), o.get("filed"), o.get("val")
        if not end or not filed or val is None:
            continue
        start = o.get("start")
        if flow:
            if not start:
                continue
            try:
                dur = (date.fromisoformat(end) - date.fromisoformat(start)).days
            except ValueError:
                continue
            if not 330 <= dur <= 400:
                continue
        elif start:
            continue
        cur = by_end.get(end)
        if cur is None or filed < cur[2]:
            by_end[end] = (end, float(val), filed)
    return by_end


def extract(cf):
    """Compact point-in-time facts of one companyfacts document."""
    facts = cf.get("facts") or {}
    g = facts.get("us-gaap") or {}
    out = {}
    for label, concepts in {**FLOW, **INSTANT}.items():
        merged = {}
        for c in concepts:
            units = ((g.get(c) or {}).get("units") or {}).get("USD") or []
            for end, v in _first_filed(units, label in FLOW).items():
                cur = merged.get(end)
                # the FIRST filing of a period's value wins, whichever concept carried it (a company that changed tags,
                # as most did with the 2018 revenue standard, restates old years under the new tag in a LATER filing);
                # on the same filing date the earlier concept in the list wins
                if cur is None or v[2] < cur[2]:
                    merged[end] = list(v)
        if merged:
            out[label] = sorted(merged.values())
    for label, tax, c in SHARES:
        units = (((facts.get(tax) or {}).get(c) or {}).get("units") or {}).get("shares") or []
        by_end = {}
        for o in units:
            end, filed, val = o.get("end"), o.get("filed"), o.get("val")
            if not end or not filed or not val or val <= 0:
                continue
            if c == "WeightedAverageNumberOfDilutedSharesOutstanding":
                st = o.get("start")
                if not st:
                    continue
                try:
                    if not 80 <= (date.fromisoformat(end) - date.fromisoformat(st)).days <= 400:
                        continue
                except ValueError:
                    continue
            cur = by_end.get(end)
            if cur is None or filed < cur[2]:
                by_end[end] = [end, float(val), filed]
        if by_end:
            out[label] = sorted(by_end.values())
    return out


def cmd_sec():
    DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tick = json.loads(_download(SEC_TICKERS))
    f = tick["fields"]
    tickers = {}
    for row in tick["data"]:
        r = dict(zip(f, row))
        if r.get("ticker"):
            tickers[str(r["ticker"]).upper()] = {"cik": int(r["cik"]), "exchange": r.get("exchange")}
    print(f"SEC tickers: {len(tickers)}", flush=True)
    zpath = DIR / "companyfacts.zip"
    _download(SEC_ZIP, zpath)
    print(f"companyfacts.zip {zpath.stat().st_size / 1e9:.2f} GB in {time.time() - t0:.0f}s", flush=True)
    facts, names, n, bad = {}, {}, 0, 0
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            if not info.filename.endswith(".json"):
                continue
            n += 1
            try:
                cf = json.loads(z.read(info))
            except Exception:  # noqa: BLE001
                bad += 1
                continue
            cik = int(cf.get("cik") or re.sub(r"\D", "", info.filename) or 0)
            x = extract(cf)
            if x:
                facts[str(cik)] = x
                names[str(cik)] = cf.get("entityName") or ""
            if n % 2000 == 0:
                print(f"  {n} filers read, {len(facts)} with data ({time.time() - t0:.0f}s)", flush=True)
    zpath.unlink()
    with gzip.open(SEC_FILE, "wt") as fh:
        json.dump({"generated": date.today().isoformat(), "facts": facts, "names": names, "tickers": tickers}, fh)
    print(f"SEC: {n} filers, {len(facts)} with annual data, {bad} unreadable; {SEC_FILE.stat().st_size / 1e6:.0f} MB "
          f"({time.time() - t0:.0f}s)", flush=True)


# ------------------------------------------------------------------------------------------------ names and matching
SUFFIX = {"INC", "INCORPORATED", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "LIMITED", "PLC", "LLC", "LP", "L P",
          "HOLDINGS", "HOLDING", "GROUP", "THE", "NV", "N V", "SA", "AG", "SE", "CL", "NEW", "DE", "MD", "NY", "NJ", "PA",
          "DEL", "TX", "VA", "OH", "MA", "CA", "NV/", "BERMUDA", "CAYMAN", "COS"}
CUT = re.compile(r"\b(COMMON STOCK|CLASS [A-Z]\b|ORDINARY SHARES?|COMMON SHARES?|SHARES OF BENEFICIAL INTEREST|"
                 r"AMERICAN DEPOSITARY|ADS\b|ADR\b|NEW COMMON|SUBORDINATE VOTING|SERIES [A-Z]\b|CAPITAL STOCK|COM\b|"
                 r"\$?\d+(\.\d+)? PAR VALUE).*$")
EXCLUDE_NAME = re.compile(r"\b(ETF|ETN|ETP|FUND|WARRANTS?|UNITS?|RIGHTS?|PREFERRED|PFD|NOTES?|DEBENTURES?|DEPOSITARY SHARES?|"
                          r"INDEX|ISHARES|PROSHARES|SPDR|INVESCO DB|TRUST CERTIFICATES?|SUBORDINATED|PERPETUAL|"
                          r"FIXED[- ]TO[- ]FLOATING|CUMULATIVE)\b")
SYMBOL_OK = re.compile(r"^[A-Z]{1,5}(\.[A-Z])?$")


def norm_name(s: str) -> str:
    s = (s or "").upper().replace("&", " AND ")
    s = re.sub(r"/[A-Z]{2,3}/?", " ", s)              # SEC state tags like /DE/
    s = CUT.sub("", s)
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    toks = [t for t in s.split() if t not in SUFFIX]
    return " ".join(toks)


def eligible_asset(a) -> bool:
    sym, name = a.get("symbol") or "", (a.get("name") or "").upper()
    if a.get("exchange") not in {"NYSE", "NASDAQ", "AMEX", "ARCA", "BATS", "NYSEARCA"}:
        return False
    if not SYMBOL_OK.match(sym) or sym.endswith((".U", ".W", ".R", ".WS")):
        return False
    return not EXCLUDE_NAME.search(name)


def operating(f) -> bool:
    return bool(f.get("revenue")) and bool(f.get("assets"))


def match(assets, sec):
    """[(asset, cik, how)] for eligible assets matched to an operating SEC filer; plus counts."""
    facts, names, tickers = sec["facts"], sec["names"], sec["tickers"]
    by_name = {}
    for cik, nm in names.items():
        if operating(facts.get(cik) or {}):
            by_name.setdefault(norm_name(nm), []).append(cik)
    active_syms = {a["symbol"] for a in assets if a.get("status") == "active"}
    inactive_count = {}
    for a in assets:
        if a.get("status") != "active":
            inactive_count[a["symbol"]] = inactive_count.get(a["symbol"], 0) + 1
    out, stats = [], {"assets": len(assets), "eligible": 0, "matched_ticker": 0, "matched_name": 0, "unmatched_active": 0,
                      "unmatched_inactive": 0, "inactive_ticker_reused": 0, "inactive_ambiguous": 0, "not_operating": 0}
    for a in assets:
        if not eligible_asset(a):
            continue
        stats["eligible"] += 1
        sym, active = a["symbol"], a.get("status") == "active"
        cik, how = None, None
        if active:
            t = tickers.get(sym.replace(".", "-")) or tickers.get(sym)
            if t:
                cik, how = str(t["cik"]), "ticker"
        else:
            if sym in active_syms:
                stats["inactive_ticker_reused"] += 1
                continue
            if inactive_count.get(sym, 0) > 1:
                stats["inactive_ambiguous"] += 1
                continue
        if cik is None:
            cands = by_name.get(norm_name(a.get("name") or ""), [])
            if len(cands) == 1:
                cik, how = cands[0], "name"
        if cik is None:
            stats["unmatched_active" if active else "unmatched_inactive"] += 1
            continue
        if not operating(facts.get(cik) or {}):
            stats["not_operating"] += 1
            continue
        stats["matched_ticker" if how == "ticker" else "matched_name"] += 1
        out.append((a, cik, how))
    return out, stats


# ------------------------------------------------------------------------------------------------ prices
def months_list(a=FIRST_MONTH, b=LAST_MONTH):
    y, m = int(a[:4]), int(a[5:])
    out = []
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def fetch_monthly(call, symbols, adjustment, asof=None):
    """{symbol: {month: (close, volume, vwap)}} for one adjustment."""
    out = {}
    end = (date.fromisoformat(LAST_MONTH + "-01") + timedelta(days=40)).replace(day=1).isoformat()
    for i in range(0, len(symbols), 100):
        q = {"symbols": ",".join(symbols[i:i + 100]), "timeframe": "1Month", "feed": "sip", "adjustment": adjustment,
             "limit": "10000", "start": f"{FIRST_MONTH}-01T00:00:00Z", "end": f"{end}T00:00:00Z", "sort": "asc"}
        if asof:
            q["asof"] = asof
        token = None
        while True:
            if token:
                q["page_token"] = token
            for attempt in range(6):
                try:
                    r = call("GET", "/v2/stocks/bars?" + urllib.parse.urlencode(q))
                    break
                except Exception as e:  # noqa: BLE001
                    if attempt == 5 or "HTTP 4" in str(e) and "429" not in str(e):
                        raise
                    time.sleep(2 + 4 * attempt)
            for s, bars in (r.get("bars") or {}).items():
                d = out.setdefault(s, {})
                for b in bars:
                    d[b["t"][:7]] = (b["c"], b.get("v", 0), b.get("vw") or b["c"])
            token = r.get("next_page_token")
            if not token:
                break
    return out


def cmd_prices():
    from bot.daytrade_live import Alpaca
    api = Alpaca()
    with gzip.open(SEC_FILE, "rt") as fh:
        sec = json.load(fh)
    assets = []
    for status in ("active", "inactive"):
        r = api.call("GET", f"/v2/assets?status={status}&asset_class=us_equity")
        assets += [{k: a.get(k) for k in ("symbol", "name", "exchange", "status")} for a in r]
        print(f"assets {status}: {len(r)}", flush=True)
    matched, stats = match(assets, sec)
    print("matching:", json.dumps(stats), flush=True)
    data = lambda m, p: api.call(m, p, data=True)  # noqa: E731
    act = sorted({a["symbol"] for a, _, _ in matched if a.get("status") == "active"})
    ina = sorted({a["symbol"] for a, _, _ in matched if a.get("status") != "active"})
    M = months_list()
    pos = {m: i for i, m in enumerate(M)}
    syms = act + ina + ["SPY"]
    arr = {k: np.full((len(syms), len(M)), np.nan, np.float64) for k in ("raw", "split", "all", "vol", "vwap")}
    jpos = {s: j for j, s in enumerate(syms)}
    asof_note = {}
    for group, asof in ((act + ["SPY"], None), (ina, "-")):
        for adj in ("raw", "split", "all"):
            t0 = time.time()
            try:
                got = fetch_monthly(data, group, adj, asof)
                asof_note[f"{'inactive' if asof else 'active'}"] = asof or "default (today)"
            except Exception as e:  # noqa: BLE001 - asof '-' refused: fall back to the default mapping and say so
                if not asof:
                    raise
                print(f"asof '-' refused ({str(e)[:120]}); using the default symbol mapping", flush=True)
                got = fetch_monthly(data, group, adj, None)
                asof_note["inactive"] = "default (today): '-' refused"
            for s, d in got.items():
                j = jpos.get(s)
                if j is None:
                    continue
                for m, (c, v, vw) in d.items():
                    if m in pos:
                        arr[adj][j, pos[m]] = c
                        if adj == "raw":
                            arr["vol"][j, pos[m]] = v
                            arr["vwap"][j, pos[m]] = vw
            print(f"bars {adj} {'inactive' if asof else 'active'}: {len(got)} of {len(group)} symbols ({time.time() - t0:.0f}s)",
                  flush=True)
    meta = {a["symbol"]: {"cik": cik, "how": how, "status": a.get("status"), "name": a.get("name")} for a, cik, how in matched}
    np.savez_compressed(PRICES, symbols=np.array(syms), months=np.array(M), meta=np.array(json.dumps(meta)),
                        stats=np.array(json.dumps({**stats, "asof": asof_note})), **arr)
    with_bars = int(np.isfinite(arr["all"][len(act):len(act) + len(ina)]).any(1).sum())
    print(f"prices saved: {len(act)} active, {len(ina)} inactive ({with_bars} with bars)", flush=True)


# ------------------------------------------------------------------------------------------------ build
def month_end(m):
    y, mo = int(m[:4]), int(m[5:])
    nxt = date(y + (mo == 12), 1 if mo == 12 else mo + 1, 1)
    return nxt - timedelta(days=1)


def _latest(recs, cutoff, end_max=None):
    """Latest (by period end) record first filed before `cutoff` (ISO date)."""
    best = None
    for end, val, filed in recs or []:
        if filed < cutoff and (end_max is None or end <= end_max) and (best is None or end > best[0]):
            best = (end, val, filed)
    return best


def _at(recs, end, cutoff, tol=20):
    """The record whose period end is within `tol` days of `end`, first filed before `cutoff`."""
    e0 = date.fromisoformat(end)
    best = None
    for e, v, f in recs or []:
        if f < cutoff and abs((date.fromisoformat(e) - e0).days) <= tol:
            if best is None or abs((date.fromisoformat(e) - e0).days) < abs((date.fromisoformat(best[0]) - e0).days):
                best = (e, v, f)
    return best


def fundamentals(f, cutoff, me):
    """Point-in-time inputs (per share-free ratios + what market value needs) from one filer's facts."""
    ni = _latest(f.get("net_income"), cutoff)
    if ni is None or (me - date.fromisoformat(ni[0])).days > 487:          # stale: no annual report in ~16 months
        return None
    fye = ni[0]
    g = lambda k: (_at(f.get(k), fye, cutoff) or (None, None))[1]  # noqa: E731
    rev, cogs, gp = g("revenue"), g("cogs"), g("gross_profit")
    if gp is None and rev is not None and cogs is not None:
        gp = rev - cogs
    assets, eq, eqt, liab = g("assets"), g("equity"), g("equity_total"), g("liabilities")
    if liab is None and assets is not None and eqt is not None:
        liab = assets - eqt
    prev_end = (date.fromisoformat(fye) - timedelta(days=365)).isoformat()
    rev_prev = (_at(f.get("revenue"), prev_end, cutoff) or (None, None))[1]
    ocf, capex = g("ocf"), g("capex")
    x = {"fye": fye, "ni": ni[1], "equity": eq}
    x["roe"] = ni[1] / eq if eq and eq > 0 else None
    x["gpa"] = gp / assets if gp is not None and assets and assets > 0 else None
    x["accruals"] = (ni[1] - ocf) / assets if ocf is not None and assets and assets > 0 else None
    x["leverage"] = liab / assets if liab is not None and assets and assets > 0 else None
    x["rev_growth"] = rev / rev_prev - 1 if rev is not None and rev_prev and rev_prev > 0 else None
    x["fcf"] = ocf - (capex or 0.0) if ocf is not None else None
    return x


def shares_at(f, cutoff, me):
    for k in ("shares_dei", "shares_cs", "shares_wad"):
        r = _latest(f.get(k), cutoff)
        if r and (me - date.fromisoformat(r[0])).days <= 456:
            return r
    return None


def pct_rank(v):
    """Cross-sectional percentile ranks in [0, 1] (ties averaged)."""
    v = np.asarray(v, float)
    n = len(v)
    order = np.argsort(v, kind="mergesort")
    sv = v[order]
    r = np.empty(n)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and sv[j + 1] == sv[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2
        i = j + 1
    return r / max(n - 1, 1)


def build(P, sec, log=print):
    syms, M = [str(s) for s in P["symbols"]], [str(m) for m in P["months"]]
    meta = json.loads(str(P["meta"]))
    raw, spl, tot, vol, vwap = (np.array(P[k], np.float64, copy=True) for k in ("raw", "split", "all", "vol", "vwap"))
    S, T = len(syms), len(M)
    facts = sec["facts"]
    spy = syms.index("SPY")
    cik_of = {j: meta[s]["cik"] for j, s in enumerate(syms) if s in meta}
    inactive = {j for j, s in enumerate(syms) if s in meta and meta[s]["status"] != "active"}
    # a delisted ticker's raw history may include another company that used the same ticker earlier or later: keep only
    # the months around the matched filer's own filings (first filing - 24 months .. last filing + 15 months)
    masked = 0
    for j in inactive:
        fl = [r[2] for k, v in (facts.get(cik_of[j]) or {}).items() for r in v]
        if not fl:
            continue
        lo, hi = min(fl)[:7], max(fl)[:7]
        lo = (date.fromisoformat(lo + "-01") - timedelta(days=730)).isoformat()[:7]
        hi = (date.fromisoformat(hi + "-01") + timedelta(days=456)).isoformat()[:7]
        out_ = np.array([not (lo <= m <= hi) for m in M])
        masked += int((out_ & np.isfinite(raw[j])).sum())
        for a_ in (raw, spl, tot, vol, vwap):
            a_[j, out_] = np.nan
    with np.errstate(all="ignore"):
        ret = np.full((S, T), np.nan)
        ret[:, 1:] = tot[:, 1:] / tot[:, :-1] - 1
        dv = raw * vol                                   # monthly dollar volume
        F = raw / spl                                    # split factor (raw / split-adjusted), constant between splits
    t0 = M.index(START_RETURNS) - 1                      # formation month of the first portfolio
    names = list(COMPOSITES) + ["EW universe (all 1,000)"]
    R = {k: np.full(T, np.nan) for k in names}
    R["SPY"] = np.where(np.arange(T) > t0, ret[spy], np.nan)
    prev_w = {k: {} for k in names}
    diag = {"masked_months_outside_filings": masked, "universe": {}, "inactive_in_universe": {}, "scored": {k: {} for k in COMPOSITES}, "holdings": {k: {} for k in COMPOSITES},
            "value_inputs_dropped_turnover_check": 0, "turnover": {k: [] for k in names}}
    for t in range(t0, T - 1):
        me = month_end(M[t])
        cutoff = (me - timedelta(days=1)).isoformat()
        # ---- universe: one symbol per filer (the most traded), price >= $5, 3 months of dollar volume
        cand = {}
        for j in cik_of:
            if t < 2 or not np.isfinite(raw[j, t]) or raw[j, t] < MIN_PRICE:
                continue
            d3 = dv[j, t - 2:t + 1]
            if not np.isfinite(d3).all() or not np.isfinite(tot[j, t]):
                continue
            a = float(d3.mean())
            c = cik_of[j]
            if c not in cand or a > cand[c][1]:
                cand[c] = (j, a)
        uni = sorted(cand.values(), key=lambda x: -x[1])[:UNIVERSE_N]
        U = [j for j, _ in uni]
        y = M[t + 1][:4]
        diag["universe"][y] = max(diag["universe"].get(y, 0), len(U))
        diag["inactive_in_universe"][y] = max(diag["inactive_in_universe"].get(y, 0), sum(1 for j in U if j in inactive))
        # ---- inputs
        X = {}
        for j in U:
            f = facts.get(cik_of[j]) or {}
            x = fundamentals(f, cutoff, me) or {}
            sh = shares_at(f, cutoff, me)
            if x and sh:
                sm = M.index(sh[0][:7]) if sh[0][:7] in M else None
                fac = None
                if sm is not None:
                    for k in range(sm, min(sm + 4, T)):
                        if np.isfinite(F[j, k]) and F[j, k] > 0:
                            fac = F[j, k]
                            break
                mcap = spl[j, t] * sh[1] * fac if fac else None
                if mcap and mcap > 0 and 0.003 <= dv[j, t] / mcap <= 3.0:
                    x["ep"] = x["ni"] / mcap
                    x["bp"] = x["equity"] / mcap if x.get("equity") is not None else None
                    x["fcfp"] = x["fcf"] / mcap if x.get("fcf") is not None else None
                elif mcap:
                    diag["value_inputs_dropped_turnover_check"] += 1
            past = ret[j, t - 11:t + 1]
            x["vol12"] = float(np.std(past, ddof=1)) if np.isfinite(past).all() else None
            X[j] = x
        # ---- portfolios
        n_hold = int(round(TOP_SHARE * len(U)))
        targets = {}
        for name, inputs in COMPOSITES.items():
            ok = [j for j in U if all(X[j].get(k) is not None and np.isfinite(X[j][k]) for k, _ in inputs)]
            diag["scored"][name][y] = max(diag["scored"][name].get(y, 0), len(ok))
            if len(ok) < 50:
                targets[name] = {}
                continue
            score = np.mean([pct_rank([sgn * X[j][k] for j in ok]) for k, sgn in inputs], axis=0)
            top = [ok[i] for i in np.argsort(-score, kind="mergesort")[:min(n_hold, len(ok))]]
            targets[name] = {j: 1.0 / len(top) for j in top}
            diag["holdings"][name][y] = len(top)
        targets["EW universe (all 1,000)"] = {j: 1.0 / len(U) for j in U} if U else {}
        # ---- next month's return, turnover cost against the drifted previous weights
        for name in names:
            w = targets[name]
            if not w:
                continue
            pw = prev_w[name]
            turn = sum(abs(w.get(j, 0.0) - pw.get(j, 0.0)) for j in set(w) | set(pw))
            r_next = {j: (ret[j, t + 1] if np.isfinite(ret[j, t + 1]) else 0.0) for j in w}   # no bar: delisted, return 0
            R[name][t + 1] = sum(w[j] * r_next[j] for j in w) - COST * turn
            grown = {j: w[j] * (1 + r_next[j]) for j in w}
            tot_ = sum(grown.values())
            prev_w[name] = {j: v / tot_ for j, v in grown.items()} if tot_ > 0 else {}
            diag["turnover"][name].append(turn)
        if t % 12 == 0:
            log(f"{M[t]}: universe {len(U)} ({sum(1 for j in U if j in inactive)} later delisted)", flush=True)
    diag["turnover"] = {k: round(float(np.mean(v)), 3) if v else None for k, v in diag["turnover"].items()}
    out_months = M[t0 + 1:]
    return {"months": out_months, "tracks": {k: [None if not np.isfinite(v) else round(float(v), 6) for v in R[k][t0 + 1:]]
                                               for k in list(R)}, "diagnostics": diag}


def cmd_build():
    P = np.load(PRICES, allow_pickle=False)
    with gzip.open(SEC_FILE, "rt") as fh:
        sec = json.load(fh)
    res = build(P, sec)
    st = json.loads(str(P["stats"]))
    res.update({"generated": date.today().isoformat(), "protocol": "FB40-PROTOCOL-A1", "matching": st,
                "sec_generated": sec.get("generated"), "rules": "tools/factor_data.py docstring",
                "note": "derived monthly portfolio returns only; no prices"})
    OUT.write_text(json.dumps(res, indent=1))
    for k, v in res["tracks"].items():
        x = np.array([q for q in v if q is not None])
        if len(x):
            print(f"{k:42s} months {len(x)} mean {x.mean() * 12:+.3f}/yr vol {x.std() * math.sqrt(12):.3f} "
                  f"growth {np.prod(1 + x) ** (12 / len(x)) - 1:+.3f}/yr", flush=True)


# ------------------------------------------------------------------------------------------------ offline test
def synthetic_inputs(n=260, seed=1):
    """Synthetic SEC facts and monthly prices with delisted names, splits and restatements (no market data)."""
    rng = np.random.default_rng(seed)
    M = months_list()
    T = len(M)
    syms, facts, names, tickers, meta = [], {}, {}, {}, {}
    raw = np.full((n + 1, T), np.nan); spl = raw.copy(); tot = raw.copy(); vol = raw.copy(); vwap = raw.copy()
    for i in range(n):
        s = f"S{i:03d}"
        cik = str(1000 + i)
        syms.append(s)
        q = rng.normal(0, 1)                                         # hidden quality: drives fundamentals and returns
        p = 20 + 80 * rng.random()
        life = T if i % 7 else int(rng.integers(30, T))                # every 7th stock delists
        split_at = int(rng.integers(20, T)) if i % 5 == 0 else None
        cum_div = 1.0
        for t in range(life):
            r = 0.006 + 0.004 * q + rng.normal(0, 0.07)
            p *= (1 + r)
            d = 0.003 if t % 3 == 0 else 0.0
            cum_div *= (1 + d)
            sf = 2.0 if split_at is not None and t < split_at else 1.0
            raw[i, t] = p * sf
            spl[i, t] = p
            tot[i, t] = p * cum_div
            vol[i, t] = rng.uniform(2e6, 2e7) / sf
            vwap[i, t] = raw[i, t]
        f = {k: [] for k in ("net_income", "revenue", "gross_profit", "assets", "equity", "ocf", "capex", "liabilities", "shares_dei")}
        for y in range(2013, 2027):
            end = f"{y}-12-31"
            filed = f"{y + 1}-02-20"
            if filed > M[life - 1] + "-28":
                break
            assets = 1e9 * (1 + 0.1 * rng.random())
            ni = assets * (0.05 + 0.03 * q)
            f["net_income"].append([end, ni, filed])
            f["revenue"].append([end, assets * (0.8 + 0.05 * (y - 2013)), filed])
            f["gross_profit"].append([end, assets * (0.3 + 0.05 * q), filed])
            f["assets"].append([end, assets, filed])
            f["equity"].append([end, assets * 0.5, filed])
            f["liabilities"].append([end, assets * 0.5, filed])
            f["ocf"].append([end, ni * 1.1, filed])
            f["capex"].append([end, ni * 0.3, filed])
            pre = split_at is not None and f"{y + 1}-02" in M and M.index(f"{y + 1}-02") < split_at
            f["shares_dei"].append([f"{y + 1}-02-01", 5e7 * (0.5 if pre else 1.0), filed])   # raw count: half before a 2:1 split
        facts[cik] = {k: v for k, v in f.items() if v}
        names[cik] = f"Synthetic Company {i} Inc."
        if life == T:
            tickers[s] = {"cik": int(cik), "exchange": "NYSE"}
        meta[s] = {"cik": cik, "how": "ticker" if life == T else "name", "status": "active" if life == T else "inactive",
                   "name": f"Synthetic Company {i} Inc. Common Stock"}
    syms.append("SPY")
    p = 200.0
    for t in range(T):
        p *= 1 + 0.008 + rng.normal(0, 0.04)
        raw[n, t] = spl[n, t] = tot[n, t] = p
        vol[n, t] = 1e9
        vwap[n, t] = p
    P = {"symbols": np.array(syms), "months": np.array(M), "meta": np.array(json.dumps(meta)), "raw": raw, "split": spl,
         "all": tot, "vol": vol, "vwap": vwap}
    return P, {"facts": facts, "names": names, "tickers": tickers}


def cmd_selftest():
    # extraction keeps the FIRST filing of each annual value and ignores quarterly or restated figures
    cf = {"cik": 1, "entityName": "Test Co", "facts": {"us-gaap": {
        "NetIncomeLoss": {"units": {"USD": [
            {"start": "2019-01-01", "end": "2019-12-31", "val": 100, "filed": "2020-02-15", "form": "10-K"},
            {"start": "2019-01-01", "end": "2019-12-31", "val": 90, "filed": "2021-02-15", "form": "10-K"},      # restated later
            {"start": "2019-10-01", "end": "2019-12-31", "val": 30, "filed": "2020-02-15", "form": "10-K"},      # a quarter
            {"start": "2020-01-01", "end": "2020-06-30", "val": 40, "filed": "2020-08-01", "form": "10-Q"}]}},
        "Assets": {"units": {"USD": [{"end": "2019-12-31", "val": 1000, "filed": "2020-02-15", "form": "10-K"},
                                     {"end": "2019-12-31", "val": 1001, "filed": "2020-02-10", "form": "10-K/A"}]}}},
        "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [
            {"end": "2020-02-01", "val": 50, "filed": "2020-02-15", "form": "10-K"}]}}}}}
    x = extract(cf)
    assert x["net_income"] == [["2019-12-31", 100.0, "2020-02-15"]], x["net_income"]
    # a tag change: FY2017 revenue first filed under the old tag in 2018, restated under the new tag in 2019
    cf2 = {"facts": {"us-gaap": {
        "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [
            {"start": "2017-01-01", "end": "2017-12-31", "val": 505, "filed": "2019-02-15", "form": "10-K"},
            {"start": "2018-01-01", "end": "2018-12-31", "val": 600, "filed": "2019-02-15", "form": "10-K"}]}},
        "SalesRevenueNet": {"units": {"USD": [
            {"start": "2017-01-01", "end": "2017-12-31", "val": 500, "filed": "2018-02-15", "form": "10-K"}]}}}}}
    assert extract(cf2)["revenue"] == [["2017-12-31", 500.0, "2018-02-15"], ["2018-12-31", 600.0, "2019-02-15"]], extract(cf2)
    assert x["assets"] == [["2019-12-31", 1001.0, "2020-02-10"]], x["assets"]
    assert x["shares_dei"] == [["2020-02-01", 50.0, "2020-02-15"]]
    # names
    assert norm_name("Twitter, Inc. Common Stock") == norm_name("TWITTER, INC.") == "TWITTER"
    assert norm_name("Alphabet Inc. Class A Common Stock") == norm_name("Alphabet Inc.")
    assert norm_name("Coca-Cola Co/The") == norm_name("The Coca-Cola Company Common Stock")
    assert not eligible_asset({"symbol": "SPY", "name": "SPDR S&P 500 ETF Trust", "exchange": "ARCA"})
    assert not eligible_asset({"symbol": "ABCW", "name": "ABC Corp Warrants", "exchange": "NASDAQ"})
    assert eligible_asset({"symbol": "BRK.B", "name": "Berkshire Hathaway Inc. Class B", "exchange": "NYSE"})
    # point in time: a value filed after the cutoff is invisible
    f = {"net_income": [["2019-12-31", 100.0, "2020-02-15"]], "equity": [["2019-12-31", 500.0, "2020-02-15"]],
         "assets": [["2019-12-31", 1000.0, "2020-02-15"]]}
    assert fundamentals(f, "2020-02-14", date(2020, 2, 29)) is None
    assert fundamentals(f, "2020-02-28", date(2020, 2, 29))["roe"] == 0.2
    assert fundamentals(f, "2021-06-29", date(2021, 6, 30)) is None            # stale after 16 months
    # the whole pipeline on synthetic data
    P, sec = synthetic_inputs()
    res = build(P, sec, log=lambda *a, **k: None)
    for k, v in res["tracks"].items():
        x = np.array([q for q in v if q is not None])
        assert len(x) >= 100, (k, len(x))
    d = res["diagnostics"]
    assert max(d["inactive_in_universe"].values()) > 0, "delisted names must enter the universe"
    f1 = np.array([q for q in res["tracks"]["F1 quality + value + free cash flow"] if q is not None])
    ew = np.array([q for q in res["tracks"]["EW universe (all 1,000)"] if q is not None])
    assert f1.mean() > ew.mean(), "on synthetic data built so that quality pays, F1 must beat the equal-weight universe"
    print("selftest OK:", {k: round(float(np.nanmean([q for q in v if q is not None])) * 12, 3) for k, v in res["tracks"].items()},
          json.dumps({k: d[k] for k in ("universe", "inactive_in_universe")})[:300])


if __name__ == "__main__":
    {"sec": cmd_sec, "prices": cmd_prices, "build": cmd_build, "selftest": cmd_selftest}[sys.argv[1]]()
