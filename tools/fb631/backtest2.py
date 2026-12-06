"""
backtest2.py - the follow-up backtest of 6 Dec 2026 (owner's request): tools/fb631/backtest.py plus engine errors recorded as
ERROR rows, a version list (with cio-631.1, tools/fb631/v2.py) and Yahoo history before 2016. Kept in its own file so
backtest.py stays exactly as FB64-PROTOCOL-1 (claude-2) pinned it. Produced data/fb631/strategy_v2.

Original description (backtest.py) - the exact CIO strategy over history (Financial Brain 63.1). Runs in GitHub Actions; saves derived
statistics and per-trade returns only (never prices: Alpaca bars are exchange data and live only in the Actions cache).

Question: if the CIO's approach (tools/fb631/strategy.py, both versions) had been run at the end of every month from
December 2016 to August 2025 on the Financial Brain 40.0 point-in-time universe (the 1,000 most traded US stocks that
month, delisted ones included), which stocks would it have approved if the approach had a validated edge, and what
would those trades have returned under 63.0's execution rule?

  formation     the last NYSE session of each month, decision at 16:30 New York, information before that time only
  candidate     strategy.decide(version, case, quant=ASSUMED_EDGE) == RESEARCH CANDIDATE APPROVED, i.e. every line,
                the risk gate and the challenges pass; the quant line is the question the backtest answers
  trade         strategy.trade: next open + 10 bp, 1% volume cap, stop 15% under the decision close (gaps through it),
                otherwise the close of the last session on or before the same day a year later - 10 bp; dividends
  benchmark     SPY with the same dates, notional, costs and dividends; excess = trade return - SPY return
  account       a $100,000 cash account per version: each formation buys the approved candidates in SHA-256 order of
                'FB631|version|month|symbol' while cash lasts ($3,333.33 each, whole shares), daily marks
  periods       in-sample (development) = formations 2016-12..2021-12; out-of-sample = 2022-01..2025-08
  regimes       SPY above / below its 10-month average at formation; calendar years

Data: FB40 caches (universe, symbols, SEC CIKs), SEC bulk companyfacts.zip and submissions.zip (public), Alpaca SIP
daily bars (split-adjusted, raw and fully adjusted; active symbols with today's mapping, delisted ones with asof '-'),
Yahoo as the second source for one-day moves of 25% or more (63.1's data report). Point in time: a decision on day d
uses bars to d rescaled to d's share basis (raw close / split-adjusted close on d), SEC values by filing date (63.0)
or acceptance time (63.1), filings accepted before 16:30 New York on d.

Also computed here (same data, same pass): the report-window evaluation (tools/fb631/events.py, development data
only) and the list of FB40 fundamentals that came from SPAC shell filings (Bot 1's handoff).
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import math
import os
import statistics as stx
import sys
import time
import urllib.parse
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "fb631" / "strategy"
CACHE = ROOT / "data" / "fb631" / "cache"
FIRST, LAST, DEV_LAST = "2016-12", "2025-08", "2021-12"
SUB_ZIP = "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"
NBARS = 600


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------------------------------------ SEC
def needed_concepts() -> set:
    from tools import factor_data as FD
    from tools.fb63 import research as R
    from tools.fb631 import pitfund as PF
    s = {c for cs in FD.FLOW.values() for c in cs} | {c for cs in FD.INSTANT.values() for c in cs} | {c for _, _, c in FD.SHARES}
    s |= {c for _, cs, _ in R.C.values() for c in cs} | {c for cs in PF.LABELS.values() for c in cs}
    return s


def trim_cf(cf: dict, keep: set) -> dict:
    return {"cik": cf.get("cik"), "entityName": cf.get("entityName"),
            "facts": {tax: {c: v for c, v in body.items() if c in keep} for tax, body in (cf.get("facts") or {}).items()}}


def merge_sub(main: dict, pages: list) -> dict:
    r = (main.get("filings") or {}).get("recent") or {}
    for p in pages:
        for k, v in p.items():
            if isinstance(v, list) and k in r:
                r[k] = r[k] + v
    main.setdefault("filings", {})["recent"] = r
    return main


DROP_FORMS = {"3", "4", "5", "3/A", "4/A", "5/A", "144", "144/A", "SC 13G", "SC 13G/A", "13F-HR", "13F-HR/A", "13F-NT", "424B2", "FWP"}
SUB_KEYS = ("accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items", "primaryDocument")


def slim_sub(main: dict) -> dict:
    """Submissions without ownership forms, 13F, structured-note prospectuses (424B2) and free-writing prospectuses: they
    carry no financial statements and only bloat the bank filers (the cases of 63.1 keep the full list)."""
    r = (main.get("filings") or {}).get("recent") or {}
    n = len(r.get("accessionNumber") or [])
    keep = [i for i in range(n) if (r.get("form") or [""] * n)[i] not in DROP_FORMS]
    rec = {k: [(r.get(k) or [None] * n)[i] for i in keep] for k in SUB_KEYS}
    return {**{k: main.get(k) for k in ("cik", "name", "sic", "sicDescription", "tickers", "exchanges", "formerNames")},
            "filings": {"recent": rec}, "dropped_forms": sorted(DROP_FORMS)}


class SecStore:
    """The universe's SEC documents, one gzip file per filer under the cache (loaded on demand)."""

    def __init__(self, d: Path):
        self.d = d

    def get(self, cik: int):
        p = self.d / f"{cik}.json.gz"
        if not p.exists():
            return None
        with gzip.open(p, "rt") as fh:
            return json.load(fh)

    def has(self, cik: int) -> bool:
        return (self.d / f"{cik}.json.gz").exists()


def load_sec(ciks: set) -> SecStore:
    """{cik: {"cf": trimmed companyfacts, "sub": submissions with every page}} for the universe's filers."""
    from tools import factor_data as FD
    d = CACHE / "sec"
    d.mkdir(parents=True, exist_ok=True)
    have = {int(p.name.split(".")[0]) for p in d.glob("*.json.gz")}
    if (d / "DONE").exists() and set(json.loads((d / "DONE").read_text())) >= ciks:
        log(f"SEC from cache: {len(have)} filers")
        return SecStore(d)
    keep = needed_concepts()
    cf = {}
    zp = CACHE / "companyfacts.zip"
    if not zp.exists():
        log("downloading companyfacts.zip")
        FD._download(FD.SEC_ZIP, zp)
    with zipfile.ZipFile(zp) as z:
        names = set(z.namelist())
        for c in ciks:
            n = f"CIK{c:010d}.json"
            if n in names:
                cf[c] = trim_cf(json.loads(z.read(n)), keep)
    zp.unlink()
    log(f"companyfacts: {len(cf)} of {len(ciks)} filers")
    sp = CACHE / "submissions.zip"
    log("downloading submissions.zip")
    FD._download(SUB_ZIP, sp)
    ns = 0
    with zipfile.ZipFile(sp) as z:
        names = set(z.namelist())
        for c in ciks:
            n = f"CIK{c:010d}.json"
            if n not in names:
                continue
            main = json.loads(z.read(n))
            pages = [json.loads(z.read(f["name"])) for f in (main.get("filings") or {}).get("files") or [] if f.get("name") in names]
            sub = slim_sub(merge_sub(main, pages))
            ns += 1
            with gzip.open(d / f"{c}.json.gz", "wt") as fh:
                json.dump({"cf": cf.get(c), "sub": sub}, fh)
    sp.unlink()
    (d / "DONE").write_text(json.dumps(sorted(ciks)))
    log(f"submissions: {ns} of {len(ciks)} filers")
    return SecStore(d)


# ------------------------------------------------------------------------------------------------ daily bars
def fetch_daily(call, symbols, adjustment, start, end, asof, pos, arrs, fields):
    """Fill arrs[field][row, session] from Alpaca SIP daily bars. pos: {symbol: row}; arrs keyed by field."""
    from tools.fb631.strategy import sessions
    col = {s: i for i, s in enumerate(sessions())}
    got = set()
    for i in range(0, len(symbols), 100):
        q = {"symbols": ",".join(symbols[i:i + 100]), "timeframe": "1Day", "feed": "sip", "adjustment": adjustment,
             "limit": "10000", "start": f"{start}T00:00:00Z", "end": f"{end}T23:59:59Z", "sort": "asc"}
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
                    if attempt == 5 or ("HTTP 4" in str(e) and "429" not in str(e)):
                        raise
                    time.sleep(2 + 4 * attempt)
            for s, bars in (r.get("bars") or {}).items():
                j = pos.get(s)
                if j is None:
                    continue
                got.add(s)
                for b in bars:
                    k = col.get(b["t"][:10])
                    if k is None:
                        continue
                    for f, key in fields.items():
                        arrs[f][j, k] = b.get(key, math.nan)
            token = r.get("next_page_token")
            if not token:
                break
    return got


def load_bars(L, symbols: list, inactive: set) -> dict:
    import numpy as np
    from tools.fb631.strategy import sessions
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / "daily.npz"
    S = sessions()
    if f.exists():
        z = np.load(f, allow_pickle=False)
        if set(map(str, z["symbols"])) >= set(symbols):
            log("daily bars from cache")
            syms = [str(s) for s in z["symbols"]]
            return {"symbols": syms, "pos": {s: j for j, s in enumerate(syms)}, "dates": [str(x) for x in z["dates"]],
                    **{k: z[k] for k in ("o", "h", "l", "c", "v", "raw", "all")}}
    from bot.daytrade_live import Alpaca
    api = Alpaca()
    call = lambda m, p: api.call(m, p, data=True)  # noqa: E731
    syms = sorted(set(symbols) | {"SPY"})
    pos = {s: j for j, s in enumerate(syms)}
    n, m = len(syms), len(S)
    A = {k: np.full((n, m), np.nan, np.float32 if k == "v" else np.float64) for k in ("o", "h", "l", "c", "v", "raw", "all")}
    act = [s for s in syms if s not in inactive]
    ina = [s for s in syms if s in inactive]
    start, end = "2015-06-01", "2026-11-30"     # a closed end: the data plan refuses SIP bars from the last 15 minutes
    for group, asof in ((act, None), (ina, "-")):
        if not group:
            continue
        for adj, fields in (("split", {"o": "o", "h": "h", "l": "l", "c": "c", "v": "v"}), ("raw", {"raw": "c"}), ("all", {"all": "c"})):
            t0 = time.time()
            try:
                got = fetch_daily(call, group, adj, start, end, asof, pos, A, fields)
            except Exception as e:  # noqa: BLE001
                if not asof:
                    raise
                log(f"asof '-' refused ({str(e)[:100]}): default mapping")
                got = fetch_daily(call, group, adj, start, end, None, pos, A, fields)
            log(f"daily {adj} {'inactive' if asof else 'active'}: {len(got)} of {len(group)} symbols ({time.time() - t0:.0f}s)")
    np.savez_compressed(f, symbols=np.array(syms), dates=np.array(S), **A)
    return {"symbols": syms, "pos": pos, "dates": S, **A}


def extend_history(B, symbols: list) -> dict:
    """Daily bars before Alpaca's first SIP day (4 Jan 2016) from Yahoo, so the chart analyst has history at the first
    formations (FB45 needs about 300 sessions). Each symbol's Yahoo series is scaled to Alpaca's split-adjusted close
    on the first common day, and kept only if the two sources' daily returns agree over the first 20 common sessions
    (median gap under 0.5%); dividends before 2016 are applied to the total-return series. Prices stay in the cache."""
    import numpy as np
    from datetime import date as _d
    from tools.fb63 import fetch as FX
    D = B["dates"]
    col = {x: i for i, x in enumerate(D)}
    first_alpaca = min(i for i in range(len(D)) if np.isfinite(B["c"][B["pos"]["SPY"], i]))
    rep = {"asked": 0, "filled": 0, "no_yahoo": [], "disagree": [], "first_day": D[first_alpaca], "rule": extend_history.__doc__.split("\n\n")[0]}
    for s in sorted(set(symbols) | {"SPY"}):
        j = B["pos"].get(s)
        if j is None:
            continue
        c = B["c"][j]
        fin = np.where(np.isfinite(c))[0]
        if not len(fin) or fin[0] > first_alpaca + 5:
            continue                                      # listed later: nothing to fill
        rep["asked"] += 1
        try:
            y = FX.yahoo(s.replace(".", "-"), _d(2014, 6, 1), _d(2016, 2, 15))
        except Exception:  # noqa: BLE001
            rep["no_yahoo"].append(s)
            continue
        finally:
            time.sleep(0.35)
        ys = {r["date"]: r for r in y["rows"] if r.get("close")}
        common = [D[i] for i in fin[:25] if D[i] in ys]
        if len(common) < 10:
            rep["no_yahoo"].append(s)
            continue
        ra = [c[col[b]] / c[col[a]] - 1 for a, b in zip(common, common[1:])]
        rb = [ys[b]["close"] / ys[a]["close"] - 1 for a, b in zip(common, common[1:])]
        gap = sorted(abs(x - z) for x, z in zip(ra, rb))[len(ra) // 2]
        if gap > 0.005:
            rep["disagree"].append(s)
            continue
        a0 = common[0]
        k0 = col[a0]
        sc = c[k0] / ys[a0]["close"]
        tr = {}                                           # total-return factor before the first common day, from Yahoo's dividends
        f = 1.0
        prev = None
        divs = {x["date"]: x["amount"] for x in y["dividends"]}
        for dd in sorted(ys, reverse=True):
            if dd >= a0:
                prev = dd
                continue
            if prev and prev in divs and ys[dd]["close"]:
                f *= 1 - divs[prev] / ys[dd]["close"]
            tr[dd] = f
            prev = dd
        sa = B["all"][j, k0] / c[k0] if np.isfinite(B["all"][j, k0]) and c[k0] else 1.0
        n = 0
        for dd, r in ys.items():
            i = col.get(dd)
            if i is None or dd >= a0 or np.isfinite(c[i]):
                continue
            B["o"][j, i], B["h"][j, i], B["l"][j, i], c[i] = (r["open"] or r["close"]) * sc, (r["high"] or r["close"]) * sc, \
                (r["low"] or r["close"]) * sc, r["close"] * sc
            B["v"][j, i] = (r["volume"] or 0) / sc
            B["all"][j, i] = r["close"] * sc * sa * tr.get(dd, 1.0)
            n += 1
        if n:
            rep["filled"] += 1
    log(f"history backfill: {rep['filled']} of {rep['asked']} symbols; no Yahoo {len(rep['no_yahoo'])}; sources disagree {len(rep['disagree'])}")
    return rep


def extended(B, symbols: list) -> dict:
    """extend_history once, then from the Actions cache (data/fb631/cache/daily_ext.npz + .json): the backfill takes
    about 45 minutes of Yahoo requests."""
    import numpy as np
    f, fj = CACHE / "daily_ext.npz", CACHE / "daily_ext.json"
    if f.exists() and fj.exists():
        z = np.load(f, allow_pickle=False)
        if [str(x) for x in z["symbols"]] == list(B["symbols"]):
            for k in ("o", "h", "l", "c", "v", "all"):
                B[k] = z[k]
            log("history backfill from cache")
            return json.loads(fj.read_text())
    rep = extend_history(B, symbols)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, symbols=np.array(B["symbols"]), **{k: B[k] for k in ("o", "h", "l", "c", "v", "all")})
    fj.write_text(json.dumps(rep))
    return rep


def rows_asof(B, j: int, k: int, n: int = NBARS) -> list:
    """63.0-format rows for symbol row j up to session k: split-adjusted on day k's share basis; adjclose_pit = total
    return with dividends to day k only (both rescaled to day k's as-traded close)."""
    import numpy as np
    c = B["c"][j]
    F = B["raw"][j, k] / c[k] if np.isfinite(B["raw"][j, k]) and c[k] > 0 else 1.0
    G = c[k] / B["all"][j, k] if np.isfinite(B["all"][j, k]) and B["all"][j, k] > 0 else 1.0
    lo = max(0, k - 3 * n)
    idx = [i for i in range(lo, k + 1) if np.isfinite(c[i]) and np.isfinite(B["o"][j, i])][-n:]
    D = B["dates"]
    return [{"date": D[i], "open": float(B["o"][j, i] * F), "high": float(B["h"][j, i] * F), "low": float(B["l"][j, i] * F),
             "close": float(c[i] * F), "volume": float(B["v"][j, i]), "adjclose_pit": float(B["all"][j, i] * G * F)} for i in idx]


def rows_after(B, j: int, k: int, end: str) -> tuple:
    """Bars after session k to `end` on day k's share basis, and the cash dividends per share (inferred from the
    change in Alpaca's dividend adjustment between consecutive sessions), keyed by ex date."""
    import numpy as np
    c = B["c"][j]
    F = B["raw"][j, k] / c[k] if np.isfinite(B["raw"][j, k]) and c[k] > 0 else 1.0
    D = B["dates"]
    out, divs, prev = [], {}, k
    for i in range(k + 1, len(D)):
        if D[i] > end:
            break
        if not np.isfinite(c[i]) or not np.isfinite(B["o"][j, i]):
            continue
        out.append({"date": D[i], "open": float(B["o"][j, i] * F), "high": float(B["h"][j, i] * F), "low": float(B["l"][j, i] * F),
                    "close": float(c[i] * F), "volume": float(B["v"][j, i])})
        r0 = B["all"][j, prev] / c[prev] if c[prev] > 0 else math.nan
        r1 = B["all"][j, i] / c[i] if c[i] > 0 else math.nan
        if np.isfinite(r0) and np.isfinite(r1) and r1 > r0 * (1 + 1e-6):
            divs[D[i]] = float(c[prev] * F * (1 - r0 / r1))
        prev = i
    return out, divs


# ------------------------------------------------------------------------------------------------ second source
_Y = {}


def yahoo_index(sym: str) -> dict:
    """{date: close} from Yahoo (split-adjusted), fetched once per symbol; {} when Yahoo has nothing."""
    if sym not in _Y:
        from tools.fb63 import fetch as FX
        try:
            y = FX.yahoo(sym.replace(".", "-"), date(2015, 6, 1), date(2025, 9, 30))
            _Y[sym] = {r["date"]: r["close"] for r in y["rows"]}
        except Exception as e:  # noqa: BLE001
            _Y[sym] = {}
            log(f"yahoo {sym}: {type(e).__name__}")
        time.sleep(0.4)
    return _Y[sym]


def big_moves(rows: list, thr: float = 0.25) -> bool:
    return any(abs(b["close"] / a["close"] - 1) >= thr for a, b in zip(rows[-261:], rows[-260:]) if a["close"] > 0)


# ------------------------------------------------------------------------------------------------ fast fundamentals
class Fund:
    """One filer's state for the whole pass (the pass runs filer by filer, so only one is in memory at a time).
    fd() equals strategy.fd_630 / fd_631 (tests/test_fb631.py checks both on real and synthetic filings): the 63.1
    table only reads annual 10-K values, and continuity only reads 8-K item 5.06 and merger-process filings, so those
    are the only rows kept for them."""

    def __init__(self, cf: dict, sub: dict):
        import bisect  # noqa: F401
        from tools import factor_data as FD
        from bot.reality import pit as P
        from tools.fb631 import continuity as CT, pitfund as PF
        from tools.fb63 import fetch as FX
        self.ex = FD.extract(cf)
        acc = P.accession_times(sub)
        rows = [{"accessionNumber": a, "acceptanceDateTime": v["accepted_raw"], "form": v["form"], "items": v.get("items")} for a, v in acc.items()]
        self.rows = [r for r in rows if (str(r.get("form") or "").startswith("8-K") and "5.06" in str(r.get("items") or ""))
                     or r.get("form") in CT.PROCESS_FORMS]
        recs = PF.records(cf, acc, "backtest")
        self.recs = [r for r in recs if r.get("form") in PF.ANNUAL and r.get("period_start") and r.get("period_end")
                     and 330 <= (date.fromisoformat(r["period_end"]) - date.fromisoformat(r["period_start"])).days <= 400]
        self.former = sub.get("formerNames") or []
        self.name = sub.get("name") or ""
        self.sic = sub.get("sic")
        self.filings = FX.filings_before(sub, datetime(2100, 1, 1, tzinfo=timezone.utc))
        self.keys = [f["acceptanceDateTime"][:19] for f in self.filings]
        ev = [f for f in self.filings if str(f.get("form", "")).startswith("8-K") or f.get("form") in ("10-Q", "10-K", "10-KT", "10-Q/A", "10-K/A")]
        self.ev, self.ev_keys = ev, [f["acceptanceDateTime"][:19] for f in ev]

    @staticmethod
    def _cut(lst, keys, at: datetime) -> list:
        import bisect
        return lst[:bisect.bisect_left(keys, at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"))]

    def filings_before(self, at: datetime) -> list:
        return self._cut(self.filings, self.keys, at)

    def event_filings_before(self, at: datetime) -> list:
        return self._cut(self.ev, self.ev_keys, at)

    def fd(self, version: str, d: date, at: datetime) -> dict:
        if version == "cio-630":
            from tools.fb63.quant import fd_from_facts
            return fd_from_facts(self.ex, d.isoformat())
        from tools.fb631 import continuity as CT, pitfund as PF
        cont = CT.classify(self.rows, self.former, self.name, at)
        t = PF.table(self.recs, at, cont)
        years = [{k: y.get(k) for k in ("fiscal_year_end", "filed", "revenue", "net_income", "ocf", "gross_profit", "capex")} for y in t["years"]]
        return {"available": bool(years), "years": years, "excluded_shell_values": t["excluded_shell_values"],
                "unresolved_periods": t["unresolved_periods"]}


# ------------------------------------------------------------------------------------------------ main pass
def formations(L) -> list:
    from tools.fb631.strategy import sessions
    S = sessions()
    out = []
    for t, m in enumerate(L["M"]):
        if FIRST <= m <= LAST:
            d = max(x for x in S if x[:7] == m)
            out.append((t, m, d))
    return out


def name_at(fu: "Fund", d: date) -> str:
    for f in fu.former:
        if (f.get("from") or "")[:10] <= d.isoformat() <= (f.get("to") or "9999")[:10]:
            return f["name"]
    return fu.name


def case_for(sym, cik, fu, sec, rows, spy_rows, d, at, filings) -> dict:
    from tools.fb631 import strategy as ST
    ds = d.isoformat()
    return {"symbol": sym, "cik": cik, "name": name_at(fu, d), "sic": fu.sic, "date": ds, "rows": rows, "spy_rows": spy_rows,
            "cf": ST.facts_filed_before(sec["cf"], (d + timedelta(days=1)).isoformat()), "filings": filings,
            "former_names": [f for f in fu.former if (f.get("from") or "")[:10] <= ds], "news": {"items": []}}


def run(L=None, SEC=None, B=None, out: Path = None, universe=None, versions=None, extend: bool = False) -> int:
    """The whole pass, filer by filer. L, SEC, B, out and universe (a function (L, t) -> [(row, dollar volume)]) can be
    injected (the synthetic end-to-end test does); in GitHub they come from the caches and downloads."""
    import numpy as np
    from tools.fb63 import quant as Q
    from tools.fb631 import strategy as ST, events as EV, v2 as V2
    t_start = time.time()
    L = L or Q.load()
    universe = universe or Q.universe_at
    OUT = out or globals()["OUT"]
    VERS = tuple(versions or ST.VERSIONS)
    F = formations(L)
    U = {m: [j for j, _ in universe(L, t)] for t, m, _ in F}
    js = sorted({j for v in U.values() for j in v})
    syms = {j: L["syms"][j] for j in js}
    ciks = {int(L["cik_of"][j]) for j in js}
    log(f"{len(F)} formations, {len(js)} symbols, {len(ciks)} filers in the universe over time")
    SEC = SEC or load_sec(ciks)
    B = B or load_bars(L, [syms[j] for j in js], {L["syms"][j] for j in L["inactive"]})
    backfill = extended(B, [syms[j] for j in js if any(j in U[m] for m in U if m <= "2018-06")]) if extend else None
    spy = B["pos"]["SPY"]
    D = B["dates"]
    kpos = {d: i for i, d in enumerate(D)}
    month_last = {}
    for x in D:
        month_last[x[:7]] = x
    spy_close = B["c"][spy]
    FM = {}
    for t, m, ds in F:                                      # per formation: everything that does not depend on the stock
        d = date.fromisoformat(ds)
        k = kpos[ds]
        hz = ST.horizon_end(d)
        ma = [spy_close[kpos[month_last[mm]]] for mm in L["M"][max(0, t - 9):t + 1] if mm in month_last]
        after, divs = rows_after(B, spy, k, hz)
        FM[m] = {"t": t, "d": d, "ds": ds, "at": ST.decision_time(d), "k": k, "hz": hz, "spy_rows": rows_asof(B, spy, k), "spy_after": after,
                 "spy_divs": divs, "regime": "SPY above its 10-month average" if spy_close[k] >= sum(ma) / len(ma) else "SPY below its 10-month average"}
    counts = {m: {"month": m, "date": FM[m]["ds"], "universe": len(U[m]), "no_bar": 0, "no_sec": 0, "fund_S": {v: 0 for v in VERS},
                  "tech_S": 0, "decided": {v: 0 for v in VERS}, "approved": {v: 0 for v in VERS}, "errors": {v: 0 for v in VERS},
                  "regime": FM[m]["regime"]} for _, m, _ in F}
    members = {}
    for _, m, _ in F:
        for j in U[m]:
            members.setdefault(int(L["cik_of"][j]), []).append((m, j))
    trades, decisions, ev_rows, aff, spac = [], [], [], [], []
    in_univ, no_bar = {}, {}
    with_sec = 0
    for n_done, (cik, lst) in enumerate(sorted(members.items())):
        sec = SEC.get(cik)
        fu = None
        if sec and sec.get("cf") and sec.get("sub"):
            try:
                fu = Fund(sec["cf"], sec["sub"])
                with_sec += 1
            except Exception as e:  # noqa: BLE001
                log(f"fund cache {cik}: {type(e).__name__} {str(e)[:80]}")
        for m, j in lst:
            fm, c = FM[m], counts[m]
            d, ds, at, k, hz = fm["d"], fm["ds"], fm["at"], fm["k"], fm["hz"]
            sym = syms[j]
            in_univ[sym] = in_univ.get(sym, 0) + 1
            bj = B["pos"].get(sym)
            if bj is None or not np.isfinite(B["c"][bj, k]) or not np.isfinite(B["raw"][bj, k]):
                c["no_bar"] += 1
                no_bar[sym] = no_bar.get(sym, 0) + 1
                continue
            if fu is None:
                c["no_sec"] += 1
                continue
            if m <= DEV_LAST and m[5:] in ("03", "06", "09", "12"):
                try:
                    est = EV.next_report(fu.event_filings_before(at), d)
                    act = EV.actual_after(fu.event_filings_before(at + timedelta(days=200)), at)
                    ev_rows.append(event_row(B, bj, k, est, act, d))
                except Exception as e:  # noqa: BLE001
                    log(f"events {sym} {ds}: {type(e).__name__} {str(e)[:80]}")
            rows, tech = None, None
            for v in VERS:
                try:
                    fv = ST.cio(V2.base(v)).fundamental_view(fu.fd(V2.base(v), d, at))["stance"]
                except Exception as e:  # noqa: BLE001
                    log(f"{v} fund {sym} {ds}: {type(e).__name__} {str(e)[:80]}")
                    continue
                if fv != "SUPPORTIVE":
                    continue
                c["fund_S"][v] += 1
                rows = rows if rows is not None else rows_asof(B, bj, k)
                if len(rows) < 300 or rows[-1]["date"] != ds:
                    continue
                if tech is None:
                    tech = ST.technical(sym, rows, at)["stance"]
                    c["tech_S"] += tech == "SUPPORTIVE"
                if tech != "SUPPORTIVE":
                    continue
                C = case_for(sym, cik, fu, sec, rows, fm["spy_rows"], d, at, fu.filings_before(at))
                if v != "cio-630" and big_moves(rows):
                    y = yahoo_index(sym)
                    if y:
                        C["second"], C["second_label"] = y, "Yahoo (split-adjusted close)"
                try:
                    r = V2.engine_decide(v, C, quant=None)
                except Exception as e:  # noqa: BLE001
                    log(f"{v} decide {sym} {ds}: {type(e).__name__} {str(e)[:120]}")
                    c["errors"][v] += 1                        # recorded, never dropped silently (protocol: an engine error is ERROR)
                    decisions.append({"version": v, "month": m, "symbol": sym, "final": "ERROR", "why": f"{type(e).__name__}: {str(e)[:160]}",
                                      "risk": None, "risk_failed": [], "high_challenges": []})
                    continue
                c["decided"][v] += 1
                decisions.append({"version": v, "month": m, "symbol": sym, "final": r["final"], "why": r["why"][:200],
                                  "risk": r["risk"]["decision"], "risk_failed": r["risk"]["failed"],
                                  "high_challenges": [x["check"] for x in r["challenges"] if x["result"] == "FLAG" and x["severity"] == "HIGH"]})
                if r["final"] != ST.APPROVED:
                    continue
                c["approved"][v] += 1
                after, divs = rows_after(B, bj, k, hz)
                tr = ST.trade(after, r["order"], hz, divs)
                if not tr:
                    trades.append({"version": v, "formed": m, "date": ds, "symbol": sym, "cik": cik, "filled": False, "regime": fm["regime"]})
                    continue
                sp = ST.benchmark(fm["spy_after"], tr["entry"], tr["exit"], fm["spy_divs"])
                trades.append({"version": v, "formed": m, "date": ds, "symbol": sym, "cik": cik, "filled": True, "regime": fm["regime"],
                               "entry": tr["entry"], "exit": tr["exit"], "reason": tr["reason"], "qty": tr["qty"], "notional": tr["qty"] * tr["fill"],
                               "return": tr["return"], "spy": sp, "excess": (tr["return"] - sp) if sp is not None else None})
        if fu is not None:
            try:
                a, sp_ = affected_rows(cik, fu, sorted({m for m, _ in lst}), sorted({syms[j] for _, j in lst}))
                aff += a
                if sp_:
                    spac.append(sp_)
            except Exception as e:  # noqa: BLE001
                log(f"affected {cik}: {type(e).__name__} {str(e)[:80]}")
        if n_done % 100 == 0:
            log(f"{n_done} of {len(members)} filers, {len(trades)} trades, {len(decisions)} full decisions ({time.time() - t_start:.0f}s)")
    counts = [counts[m] for _, m, _ in F]
    OUT.mkdir(parents=True, exist_ok=True)
    res = summarise(trades, counts, B, kpos, VERS)
    res["errors"] = [x for x in decisions if x["final"] == "ERROR"]
    res["history_backfill"] = backfill
    res["missing_inputs"] = MISSING
    res["generated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    res["code"] = os.environ.get("GITHUB_SHA")
    res["engine_hashes"] = ST.engine_hashes()
    res["data"] = {"universe_symbols": len(js), "filers": len(ciks), "filers_with_sec": with_sec,
                   "symbols_never_with_a_daily_bar": sorted(s for s, n in no_bar.items() if n == in_univ.get(s)),
                   "symbol_months_without_a_daily_bar": sum(no_bar.values()), "symbol_months": sum(in_univ.values()),
                   "yahoo_second_source": {"asked": len(_Y), "found": sum(1 for v in _Y.values() if v)},
                   "sec_forms_dropped": sorted(DROP_FORMS)}
    (OUT / "backtest.json").write_text(json.dumps(res, indent=1, default=float))
    with gzip.open(OUT / "trades.jsonl.gz", "wt") as fh:
        for x in trades:
            fh.write(json.dumps(x, default=float) + "\n")
    with gzip.open(OUT / "decisions.jsonl.gz", "wt") as fh:
        for x in decisions:
            fh.write(json.dumps(x, default=float) + "\n")
    (OUT / "event_windows.json").write_text(json.dumps(event_eval(ev_rows), indent=1, default=float))
    (OUT / "bot1_affected.json").write_text(json.dumps({"generated": res["generated"], "filers_classified": with_sec, "spac_derived_filers": spac,
                                                        "shell_values_first_filed": len(aff), "rows": aff,
                                                        "rule": affected_rows.__doc__}, indent=1, default=float))
    log(f"done in {time.time() - t_start:.0f}s")
    return 0


MISSING = [
    {"input": "historical news stories (Alpaca/Benzinga before May 2026)", "effect": "none on the rule: 63.0's news line is the 8-K item rule, "
     "which is fully reproducible from EDGAR; headlines were only counted. The identity check's headline test is vacuous without stories."},
    {"input": "the owner's live strategy research (hypothesis ledger, FB40 records)", "effect": "dated Nov-Dec 2026: never used before then; "
     "the quant line is the question the backtest answers"},
    {"input": "Yahoo prices for every stock (63.0's case used Yahoo)", "effect": "the backtest uses Alpaca SIP daily bars rescaled to each "
     "decision day's share basis; Yahoo is the second source for large moves (63.1) where it still lists the symbol"},
    {"input": "macro vintages (FRED DGS10 for the valuation's discount rate)", "effect": "only the MEDIUM valuation challenge uses it (4.0% "
     "default here); it never changes a decision"},
    {"input": "announced (confirmed) report dates", "effect": "no free historical source; the 30-day challenge is MEDIUM and never changes a decision"},
]


# ------------------------------------------------------------------------------------------------ summaries
def _stats(xs: list) -> dict:
    xs = [x for x in xs if x is not None and math.isfinite(x)]
    if len(xs) < 2:
        return {"n": len(xs)}
    m = sum(xs) / len(xs)
    sd = stx.stdev(xs)
    return {"n": len(xs), "mean": m, "median": stx.median(xs), "sd": sd, "t": m / (sd / math.sqrt(len(xs))) if sd > 0 else None,
            "share_positive": sum(x > 0 for x in xs) / len(xs), "worst": min(xs), "best": max(xs)}


def _monthly(ts: list, key="excess") -> dict:
    by = {}
    for t in ts:
        if t.get(key) is not None:
            by.setdefault(t["formed"], []).append(t[key])
    return _stats([sum(v) / len(v) for _, v in sorted(by.items())])


def account(trades: list, version: str, B, kpos: dict, cash0=100_000.0) -> dict:
    """The $100,000 cash account: each formation buys approved candidates in SHA-256 order while cash lasts."""
    import numpy as np
    D = B["dates"]
    ts = sorted((t for t in trades if t["version"] == version and t.get("filled")),
                key=lambda t: (t["formed"], hashlib.sha256(f"FB631|{version}|{t['formed']}|{t['symbol']}".encode()).hexdigest()))
    if not ts:
        return {"trades": 0}
    start = kpos[ts[0]["entry"]]
    end = max(kpos[t["exit"]] for t in ts)
    cash = cash0
    open_, taken, skipped = [], [], 0
    by_entry = {}
    for t in ts:
        by_entry.setdefault(t["entry"], []).append(t)
    curve = []
    spy = B["pos"]["SPY"]
    for i in range(start, end + 1):
        d = D[i]
        for t in by_entry.get(d, []):
            cost = t["notional"]
            if cost <= cash:
                cash -= cost
                open_.append(t)
                taken.append(t)
            else:
                skipped += 1
        still = []
        for t in open_:
            if t["exit"] == d:
                cash += t["notional"] * (1 + t["return"])
            else:
                still.append(t)
        open_ = still
        mark = 0.0
        for t in open_:
            j = B["pos"][t["symbol"]]
            k0 = kpos[t["entry"]]
            c0 = B["all"][j, k0] if np.isfinite(B["all"][j, k0]) else math.nan
            c1 = B["all"][j, i] if np.isfinite(B["all"][j, i]) else c0
            mark += t["notional"] * (c1 / c0 if c0 and np.isfinite(c0) else 1.0)
        curve.append((d, cash + mark, float(B["all"][spy, i])))
    eq = [x[1] for x in curve]
    peak, mdd = eq[0], 0.0
    for x in eq:
        peak = max(peak, x)
        mdd = min(mdd, x / peak - 1)
    yrs = (date.fromisoformat(curve[-1][0]) - date.fromisoformat(curve[0][0])).days / 365.25
    spy_tr = curve[-1][2] / curve[0][2] - 1
    sp, smdd = curve[0][2], 0.0
    for x in curve:
        sp = max(sp, x[2])
        smdd = min(smdd, x[2] / sp - 1)
    rets = [b / a - 1 for a, b in zip(eq, eq[1:])]
    vol = stx.stdev(rets) * math.sqrt(252) if len(rets) > 2 else None
    yearly = {}
    for d, e, s in curve:
        yearly.setdefault(d[:4], [e, s, e, s])
        yearly[d[:4]][2:] = [e, s]
    return {"trades_taken": len(taken), "skipped_no_cash": skipped, "from": curve[0][0], "to": curve[-1][0],
            "final_equity": eq[-1], "total_return": eq[-1] / cash0 - 1, "cagr": (eq[-1] / cash0) ** (1 / yrs) - 1 if yrs > 0 else None,
            "max_drawdown": mdd, "annual_volatility": vol, "spy_total_return_same_dates": spy_tr, "spy_max_drawdown": smdd,
            "average_invested_share": None,
            "by_year": {y: {"account": v[2] / v[0] - 1, "spy": v[3] / v[1] - 1} for y, v in yearly.items()}}


def summarise(trades: list, counts: list, B, kpos, versions=("cio-630", "cio-631")) -> dict:
    out = {"formations": len(counts), "first": counts[0]["month"] if counts else None, "last": counts[-1]["month"] if counts else None,
           "rule": __doc__.strip().split("\n\n")[1], "counts": counts, "versions": {}}
    for v in versions:
        T = [t for t in trades if t["version"] == v and t.get("filled")]
        ins = [t for t in T if t["formed"] <= DEV_LAST]
        oos = [t for t in T if t["formed"] > DEV_LAST]
        cost25 = [t["excess"] - 0.003 for t in T if t.get("excess") is not None]
        out["versions"][v] = {
            "approved": sum(1 for t in trades if t["version"] == v), "filled": len(T),
            "unfilled": sum(1 for t in trades if t["version"] == v and not t.get("filled")),
            "exits": {r: sum(1 for t in T if t["reason"] == r) for r in ("stop", "horizon", "data ended")},
            "per_trade": {"all": {"return": _stats([t["return"] for t in T]), "excess_vs_spy": _stats([t["excess"] for t in T])},
                          "in_sample_2016_12_to_2021_12": {"excess_vs_spy": _stats([t["excess"] for t in ins])},
                          "out_of_sample_2022_01_to_2025_08": {"excess_vs_spy": _stats([t["excess"] for t in oos])}},
            "by_formation_month": {"all": _monthly(T), "in_sample": _monthly(ins), "out_of_sample": _monthly(oos)},
            "regimes": {r: _stats([t["excess"] for t in T if t["regime"] == r]) for r in sorted({t["regime"] for t in T})},
            "by_year_formed": {y: _stats([t["excess"] for t in T if t["formed"][:4] == y]) for y in sorted({t["formed"][:4] for t in T})},
            "cost_sensitivity": {"10_bp_each_way_(base)": _stats([t["excess"] for t in T]), "25_bp_each_way": _stats(cost25)},
            "account_100k": account(trades, v, B, kpos),
            "edge_at_end": None}
        from tools.fb631.strategy import validated_edge
        out["versions"][v]["edge_at_end"] = validated_edge(trades, v, date(2026, 12, 1))
    return out


# ------------------------------------------------------------------------------------------------ report windows
def event_row(B, j: int, k: int, est: dict, act: dict, d: date) -> dict:
    """One development observation: the estimate as of d, the actual results date (hindsight), and whether a 15% stop
    on the next open would have been gapped through on the results reaction session within 60 sessions."""
    import numpy as np
    D = B["dates"]
    c, o, lo = B["c"][j], B["o"][j], B["l"][j]
    ref = c[k]
    stop = 0.85 * ref
    out = {"d": d.isoformat(), "est_days": est.get("days_after_decision") if est.get("available") else None, "method": est.get("method")}
    if act:
        a = act["accepted"].replace("Z", "+00:00")
        t = datetime.fromisoformat(a)
        local = t.astimezone(timezone(timedelta(hours=-5)))
        sess = local.date().isoformat() if local.hour < 9 else (local.date() + timedelta(days=1)).isoformat()
        rk = next((i for i in range(k + 1, min(len(D), k + 90)) if D[i] >= sess and np.isfinite(c[i])), None)
        out["act_days"] = (t.date() - d).days
        out["react"] = rk - k if rk else None
    hit, hit_k = False, None
    for i in range(k + 1, min(len(D), k + 61)):
        if np.isfinite(lo[i]) and lo[i] <= stop:
            hit, hit_k = True, i - k
            break
    out["stop60"] = hit
    out["stop_on_results"] = bool(hit and out.get("react") is not None and hit_k == out["react"])
    i63 = min(len(D) - 1, k + 63)
    out["r63"] = float(c[i63] / ref - 1) if np.isfinite(c[i63]) and ref > 0 else None
    return out


def event_eval(rows: list) -> dict:
    """Development data (formations 2016-12..2021-12) only."""
    have = [r for r in rows if r.get("est_days") is not None and r.get("act_days") is not None]
    errs = [r["est_days"] - r["act_days"] for r in have]
    out = {"observations": len(rows), "with_estimate_and_actual": len(have),
           "estimate_error_days": {"median_abs": stx.median([abs(e) for e in errs]) if errs else None,
                                   "within_7": sum(abs(e) <= 7 for e in errs) / len(errs) if errs else None,
                                   "within_14": sum(abs(e) <= 14 for e in errs) / len(errs) if errs else None,
                                   "bias_mean": sum(errs) / len(errs) if errs else None},
           "all_stop_on_results": sum(r["stop_on_results"] for r in rows), "windows": {}, "hindsight_oracle": {},
           "rule_kept": "30 days (63.0), MEDIUM severity, never a veto: kept unchanged in 63.1 for comparison; a different "
                        "window needs a later version and the owner's approval (pre-declared before this evaluation ran)"}
    tot_hits = sum(r["stop_on_results"] for r in have) or 1
    for W in (7, 14, 30, 45, 60):
        for key, label in (("est_days", "windows"), ("act_days", "hindsight_oracle")):
            fl = [r for r in have if 0 <= r[key] <= W]
            nf = [r for r in have if not (0 <= r[key] <= W)]
            p = lambda s: sum(r["stop_on_results"] for r in s) / len(s) if s else None  # noqa: E731
            q = lambda s: sum(r["stop60"] for r in s) / len(s) if s else None  # noqa: E731
            m = lambda s: stx.mean([r["r63"] for r in s if r["r63"] is not None]) if s else None  # noqa: E731
            out[label][str(W)] = {"share_flagged": len(fl) / len(have) if have else None,
                                  "stop_gapped_on_results_if_flagged": p(fl), "if_not_flagged": p(nf),
                                  "share_of_all_results_gaps_caught": sum(r["stop_on_results"] for r in fl) / tot_hits,
                                  "stop_within_60_sessions_if_flagged": q(fl), "if_not_flagged_": q(nf),
                                  "mean_63_session_return_flagged": m(fl), "not_flagged": m(nf)}
    return out


# ------------------------------------------------------------------------------------------------ Bot 1 handoff
def affected_rows(cik: int, fu: "Fund", months: list, symbols: list) -> tuple:
    """FB40 first-filed annual values that a SPAC shell (the legal predecessor) filed, per filer and fiscal year, with
    the formation months in which the filer was in the universe after that value was filed (FB40 keeps first-filed
    values, so the shell's figure stayed the one used)."""
    from tools.fb631 import continuity as CT, pitfund as PF
    now = datetime.now(timezone.utc)
    cont = CT.classify(fu.rows, fu.former, fu.name, now)
    if cont["entity_type"] == "OPERATING COMPANY":
        return [], None
    lab_of = {c: lab for lab, cs in PF.LABELS.items() for c in cs}
    first = {}
    for r in fu.recs:
        lab = lab_of.get(r["concept"].split(":", 1)[1])
        if not lab:
            continue
        k = (lab, r["period_end"])
        if k not in first or (r["available_at"] or "9999") < (first[k]["available_at"] or "9999"):
            first[k] = r
    out = []
    for (lab, end), r in sorted(first.items(), key=lambda x: (x[0][1], x[0][0])):
        cls = CT.value_class(r["available_at"], end, cont)
        if CT.usable(cls):
            continue
        out.append({"cik": cik, "symbols": symbols, "label": lab, "fiscal_year_end": end, "first_filed_value": r["value"],
                    "accession": r["accession"], "available_at": r["available_at"], "form": r["form"], "class": cls,
                    "combination": cont.get("combination_at"), "basis": cont.get("combination_basis"),
                    "universe_months_after_filing": [m for m in months if m >= (r["available_at"] or "9999")[:7]]})
    return out, {"cik": cik, "symbols": symbols, "entity_type": cont["entity_type"], "combination": cont.get("combination_at"),
                 "basis": cont.get("combination_basis"), "status": cont.get("status"), "shell_values": len(out)}


if __name__ == "__main__":
    raise SystemExit(run())
