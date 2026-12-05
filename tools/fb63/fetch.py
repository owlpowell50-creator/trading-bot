"""
fetch.py - Financial Brain 63.0 data stages. Runs in GitHub Actions (SEC, Yahoo, Alpaca and FRED are reachable there;
keys stay in secrets). Never trades.

  snapshot  pick the company with the pre-registered rule and freeze everything knowable at 2025-09-30 16:30 New York
            -> data/fb63/snapshot/ (+ MANIFEST.json with SHA-256 per file). Refuses to run if a snapshot exists.
  outcome   only after the decision record is committed: prices, corporate actions, filings and headlines after the
            decision -> data/fb63/outcome/. Refuses to run without a valid decision record.

Licensing: Yahoo daily bars (the source the repo's price files and the owner's warehouse already use), SEC (public) and
FRED (public) are saved. Alpaca bars are exchange data: they are only compared in the job, and only the comparison
statistics are saved. Alpaca/Benzinga news: headline, time, symbols and link only.
"""
from __future__ import annotations

import gzip
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .common import (CASE, D, DAILY_MACRO_MAX, DEC, DIR, FACT_CUTOFF, HORIZON_END, MONTHLY_MACRO_MAX, OUTC, ROOT, SNAP,
                     TS, WEEKLY_MACRO_MAX, now, order_key, read_json, sha256_file, write_csv, write_json)

PRICE_COLS = ["date", "open", "high", "low", "close", "volume", "adjclose_pit"]
FRED = {  # id: (frequency, description)
    "DGS10": ("daily", "10-year Treasury yield, %"), "DGS2": ("daily", "2-year Treasury yield, %"),
    "DTB3": ("daily", "3-month Treasury bill, %"), "T10Y2Y": ("daily", "10y minus 2y, points"),
    "BAA10Y": ("daily", "Moody's Baa corporate minus 10y Treasury, points"), "VIXCLS": ("daily", "VIX"),
    "DFF": ("daily", "effective federal funds rate, %"), "ICSA": ("weekly", "initial jobless claims"),
    "UNRATE": ("monthly", "unemployment rate, %"), "CPIAUCSL": ("monthly", "CPI, all items, index"),
    "PAYEMS": ("monthly", "nonfarm payrolls, thousands"), "INDPRO": ("monthly", "industrial production, index"),
    "SAHMREALTIME": ("monthly", "Sahm rule recession indicator (real-time), points"),
}
SECTOR_ETF = [  # (sic_lo, sic_hi, etf) context only: the stock's industry backdrop
    (2830, 2836, "XLV"), (3841, 3851, "XLV"), (8000, 8099, "XLV"), (3570, 3579, "XLK"), (3600, 3699, "XLK"),
    (7370, 7379, "XLK"), (3670, 3679, "XLK"), (1300, 1399, "XLE"), (2900, 2999, "XLE"), (4900, 4999, "XLU"),
    (2000, 2199, "XLP"), (5400, 5499, "XLP"), (2800, 2829, "XLB"), (2840, 2899, "XLB"), (1000, 1499, "XLB"),
    (2600, 2699, "XLB"), (3300, 3399, "XLB"), (4800, 4899, "XLC"), (7800, 7899, "XLC"), (2700, 2799, "XLC"),
    (5000, 5999, "XLY"), (7000, 7099, "XLY"), (5800, 5899, "XLY"), (3700, 3799, "XLI"), (3400, 3569, "XLI"),
    (4000, 4799, "XLI"), (1500, 1799, "XLI"), (8700, 8799, "XLI"), (7300, 7369, "XLI"),
]
UA_WEB = "Mozilla/5.0"


def log(*a):
    print(*a, flush=True)


def _ua_sec():
    return os.environ.get("SEC_USER_AGENT") or "TradingBotResearch research@example.org"


def http_json(url, ua=UA_WEB, tries=4):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return json.loads(raw)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (k + 1))
    raise RuntimeError(f"GET failed after {tries} tries: {url.split('?')[0]} ({type(last).__name__}: {str(last)[:120]})")


def http_text(url, ua=UA_WEB, tries=4):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/csv"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (k + 1))
    raise RuntimeError(f"GET failed: {url.split('?')[0]} ({type(last).__name__})")


def _epoch(d: date) -> int:
    return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())


# ------------------------------------------------------------------------------------------------ prices
def yahoo(sym: str, start: date, end_incl: date) -> dict:
    """Yahoo daily bars from start to end_incl (inclusive), with the dividend and split events inside that window."""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1={_epoch(start)}"
           f"&period2={_epoch(end_incl + timedelta(days=1))}&interval=1d&events=div%2Csplit&includeAdjustedClose=true")
    j = http_json(url)
    r = j["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(r.get("timestamp") or []):
        d = datetime.fromtimestamp(t, timezone.utc).date()
        if d > end_incl or q["close"][i] is None:
            continue
        rows.append({"date": d.isoformat(), "open": q["open"][i], "high": q["high"][i], "low": q["low"][i],
                     "close": q["close"][i], "volume": q["volume"][i]})
    ev = r.get("events") or {}
    divs = sorted(({"date": datetime.fromtimestamp(int(v["date"]), timezone.utc).date().isoformat(), "amount": float(v["amount"])}
                   for v in (ev.get("dividends") or {}).values()), key=lambda x: x["date"])
    splits = sorted(({"date": datetime.fromtimestamp(int(v["date"]), timezone.utc).date().isoformat(),
                      "ratio": float(v["numerator"]) / float(v["denominator"])} for v in (ev.get("splits") or {}).values()),
                    key=lambda x: x["date"])
    divs = [x for x in divs if x["date"] <= end_incl.isoformat()]
    splits = [x for x in splits if x["date"] <= end_incl.isoformat()]
    return {"rows": rows, "dividends": divs, "splits": splits, "currency": (r.get("meta") or {}).get("currency"),
            "exchange": (r.get("meta") or {}).get("exchangeName"), "instrument_type": (r.get("meta") or {}).get("instrumentType")}


def total_return(rows: list, divs: list) -> list:
    """Adjusted close rebuilt from closes and the given dividends only, scaled so the last value equals the last close."""
    dv = {}
    for x in divs:
        dv[x["date"]] = dv.get(x["date"], 0.0) + x["amount"]
    tr = [1.0]
    for a, b in zip(rows, rows[1:]):
        tr.append(tr[-1] * (b["close"] + dv.get(b["date"], 0.0)) / a["close"])
    k = rows[-1]["close"] / tr[-1]
    return [t * k for t in tr]


def freeze_prices(y: dict, later_split_factor: float = 1.0) -> dict:
    """Point-in-time daily bars: undo splits made after the window (factor > 1), rebuild total return from in-window
    dividends only."""
    f = later_split_factor
    rows = [{"date": r["date"], "open": r["open"] * f if r["open"] is not None else None, "high": r["high"] * f if r["high"] is not None else None,
             "low": r["low"] * f if r["low"] is not None else None, "close": r["close"] * f,
             "volume": (r["volume"] / f) if r["volume"] is not None else None} for r in y["rows"]]
    divs = [{"date": x["date"], "amount": x["amount"] * f} for x in y["dividends"]]
    tr = total_return(rows, divs)
    for r, t in zip(rows, tr):
        r["adjclose_pit"] = t
    return {"rows": rows, "dividends": divs, "splits": y["splits"], "later_split_factor": f}


# ------------------------------------------------------------------------------------------------ Alpaca (compare only)
def alpaca_api():
    sys.path.insert(0, str(ROOT))
    from bot.daytrade_live import Alpaca
    return Alpaca()


def alpaca_daily(api, sym: str, start: date, end_incl: date, adjustment="raw") -> list:
    q = {"symbols": sym, "timeframe": "1Day", "adjustment": adjustment, "feed": "sip", "start": f"{start.isoformat()}T00:00:00Z",
         "end": f"{end_incl.isoformat()}T23:59:59Z", "limit": 10000, "sort": "asc"}
    out, token = [], None
    while True:
        if token:
            q["page_token"] = token
        r = api.call("GET", "/v2/stocks/bars?" + urllib.parse.urlencode(q), data=True) or {}
        out += [{"date": b["t"][:10], "open": b["o"], "high": b["h"], "low": b["l"], "close": b["c"], "volume": b["v"]}
                for b in (r.get("bars") or {}).get(sym, [])]
        token = r.get("next_page_token")
        if not token:
            break
    return out


def alpaca_corporate_actions(api, sym: str, start: date, end_incl: date) -> dict:
    q = {"symbols": sym, "start": start.isoformat(), "end": end_incl.isoformat(), "limit": 1000,
         "types": "forward_split,reverse_split,unit_split,stock_dividend,cash_dividend,spin_off,cash_merger,stock_merger,"
                  "stock_and_cash_merger,redemption,name_change,worthless_removal"}
    out, token = {}, None
    while True:
        if token:
            q["page_token"] = token
        r = api.call("GET", "/v1/corporate-actions?" + urllib.parse.urlencode(q), data=True) or {}
        for k, v in (r.get("corporate_actions") or {}).items():
            out.setdefault(k, []).extend(v)
        token = r.get("next_page_token")
        if not token:
            break
    return out


def later_split_factor(yrows: list, araw: list, splits_in_window: list) -> dict:
    """Yahoo scales history for splits made after its window; Alpaca's raw bars are as traded. On the last common day
    (after every in-window split) the ratio raw / Yahoo is the product of the later splits."""
    a = {r["date"]: r["close"] for r in araw}
    common = [r for r in yrows if r["date"] in a]
    if not common:
        return {"factor": None, "why": "no common day between Yahoo and Alpaca"}
    last = common[-1]
    ratio = a[last["date"]] / last["close"]
    cands = [1.0, 2.0, 3.0, 4.0, 5.0, 10.0, 20.0, 1.5, 0.5, 1 / 3, 0.25, 0.2, 0.1, 0.05]
    best = min(cands, key=lambda c: abs(math.log(ratio / c)))
    ok = abs(ratio / best - 1) < 0.01
    return {"factor": best if ok else None, "raw_ratio": ratio, "on": last["date"],
            "why": "matched a split ratio" if ok else f"ratio {ratio:.4f} matches no split ratio: data disagree"}


def compare(frozen_rows: list, araw: list, splits_in_window: list) -> dict:
    """Second-source check of every frozen close: Alpaca's as-traded close, scaled for the in-window splits after that day."""
    sp = sorted(splits_in_window, key=lambda x: x["date"])
    a = {r["date"]: r for r in araw}
    diffs, worst = [], None
    for r in frozen_rows:
        x = a.get(r["date"])
        if not x:
            continue
        k = 1.0
        for s in sp:
            if s["date"] > r["date"]:
                k *= s["ratio"]
        exp = x["close"] / k
        d = abs(r["close"] / exp - 1)
        diffs.append(d)
        if worst is None or d > worst[1]:
            worst = (r["date"], d)
    if not diffs:
        return {"days": 0}
    diffs.sort()
    return {"days_compared": len(diffs), "median_abs_diff": diffs[len(diffs) // 2], "p99_abs_diff": diffs[int(0.99 * (len(diffs) - 1))],
            "max_abs_diff": diffs[-1], "worst_day": worst[0], "days_over_0_5pct": sum(1 for d in diffs if d > 0.005),
            "yahoo_days": len(frozen_rows), "alpaca_days": len(araw),
            "note": "Alpaca SIP as-traded closes vs the frozen Yahoo closes; Alpaca prices themselves are not saved (exchange data)"}


# ------------------------------------------------------------------------------------------------ SEC
def sec_json(url):
    time.sleep(0.15)
    return http_json(url, _ua_sec())


def submissions(cik: int) -> dict:
    return sec_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")


def filings_before(sub: dict, cutoff: datetime) -> list:
    r = (sub.get("filings") or {}).get("recent") or {}
    keys = ["accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items", "primaryDocument",
            "primaryDocDescription", "isXBRL"]
    n = len(r.get("accessionNumber") or [])
    out = []
    for i in range(n):
        row = {k: (r.get(k) or [None] * n)[i] for k in keys}
        acc = row.get("acceptanceDateTime")
        if not acc:
            continue
        t = datetime.fromisoformat(acc.replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        if t < cutoff:
            out.append(row)
    return sorted(out, key=lambda x: x["acceptanceDateTime"])


def filings_between(sub: dict, a: datetime, b: datetime) -> list:
    return [x for x in filings_before(sub, b) if datetime.fromisoformat(x["acceptanceDateTime"].replace("Z", "+00:00")) >= a]


def name_at(sub: dict, d: date) -> str:
    for f in sub.get("formerNames") or []:
        try:
            if f.get("from", "")[:10] <= d.isoformat() <= f.get("to", "")[:10]:
                return f["name"]
        except Exception:  # noqa: BLE001
            pass
    return sub.get("name")


def facts_before(cf: dict, cutoff: str) -> dict:
    """The companyfacts document with only the values first filed before `cutoff` (whole structure kept)."""
    out = {"cik": cf.get("cik"), "entityName_current": cf.get("entityName"), "filter": f"filed < {cutoff}", "facts": {}}
    n_in = n_out = 0
    for tax, concepts in (cf.get("facts") or {}).items():
        for c, body in concepts.items():
            for unit, vals in (body.get("units") or {}).items():
                keep = []
                for v in vals:
                    n_in += 1
                    if v.get("filed") and v["filed"] < cutoff:
                        keep.append(v)
                    else:
                        n_out += 1
                if keep:
                    out["facts"].setdefault(tax, {}).setdefault(c, {"label": body.get("label"), "units": {}})["units"][unit] = keep
    out["kept"], out["dropped_filed_on_or_after_cutoff"] = n_in - n_out, n_out
    return out


# ------------------------------------------------------------------------------------------------ news and macro
def news(api, sym: str, start: datetime, end: datetime, pages=40) -> list:
    q = {"symbols": sym, "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
         "limit": 50, "sort": "desc", "include_content": "false"}
    out, token = [], None
    for _ in range(pages):
        if token:
            q["page_token"] = token
        r = api.call("GET", "/v1beta1/news?" + urllib.parse.urlencode(q), data=True) or {}
        out += r.get("news") or []
        token = r.get("next_page_token")
        if not token:
            break
    rows = []
    for it in out:
        c = it.get("created_at")
        if not c or not it.get("headline"):
            continue
        rows.append({"id": str(it.get("id")), "created_at": c, "updated_at": it.get("updated_at"), "headline": it["headline"].strip(),
                     "source": it.get("source"), "symbols": list(it.get("symbols") or []), "url": it.get("url")})
    return sorted(rows, key=lambda x: x["created_at"])


FRED_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36 trading-bot macro job"


def fred(sid: str, start: str, end: str) -> list:
    """FRED's public CSV with an end date (the macro job's user agent: a bare 'Mozilla/5.0' timed out from GitHub)."""
    txt = http_text(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}&coed={end}", ua=FRED_UA, tries=2)
    rows = []
    for line in txt.strip().splitlines()[1:]:
        d, v = line.split(",")[:2]
        if v not in (".", ""):
            rows.append([d, float(v)])
    return rows


def sector_etf(sic) -> str:
    try:
        s = int(sic)
    except (TypeError, ValueError):
        return "SPY"
    for lo, hi, etf in SECTOR_ETF:
        if lo <= s <= hi:
            return etf
    return "SPY"


# ------------------------------------------------------------------------------------------------ selection
def universe(L, month="2025-09"):
    """The FB40 universe at the end of `month` (tools/factor_data.py build rules, incl. its delisted-ticker masking)."""
    from . import quant
    t = L["M"].index(month)
    uni = quant.universe_at(L, t)
    members = [{"symbol": L["syms"][j], "cik": int(L["cik_of"][j]), "dollar_volume_3m": round(a)} for j, a in uni]
    return {"month": month, "members": members, "sec_generated": L.get("sec_generated"),
            "rule": "tools/factor_data.py: top 1,000 by 3-month dollar volume, price >= $5, one symbol per filer, active and delisted assets"}


def revenue_years_before(facts: dict, cik: int, cutoff: str) -> int:
    f = facts.get(str(cik)) or facts.get(cik) or {}
    return len({r[0] for r in f.get("revenue", []) if r[2] < cutoff})


def snapshot():
    if (SNAP / "MANIFEST.json").exists():
        log("snapshot already frozen: refusing to overwrite it")
        return 0
    tmp = DIR / "snapshot.tmp"
    if tmp.exists():
        import shutil
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    api = alpaca_api()
    t0 = time.time()
    from . import quant
    L = quant.load()
    log(f"FB40 data loaded ({time.time() - t0:.0f}s)")
    U = universe(L, "2025-09")
    members = U["members"]
    for m in members:
        m["order_key"] = order_key(m["symbol"])
    members.sort(key=lambda m: m["order_key"])
    walk, pick = [], None
    start_hist = date(2015, 1, 1)
    for m in members:
        step = {"symbol": m["symbol"], "cik": m["cik"], "order_key": m["order_key"]}
        n = revenue_years_before(L["facts"], m["cik"], FACT_CUTOFF)
        step["annual_revenue_values_before_cutoff"] = n
        if n < 3:
            step["result"] = "skip: fewer than 3 first-filed annual revenue values"
            walk.append(step)
            continue
        sub = submissions(m["cik"])          # a source outage stops the walk: skipping would make the pick depend on the network
        step["sic"] = sub.get("sic")
        step["sic_description"] = sub.get("sicDescription")
        try:
            sic = int(sub.get("sic") or 0)
        except ValueError:
            sic = 0
        if 6000 <= sic <= 6799:
            step["result"] = f"skip: financial company (SIC {sic})"
            walk.append(step)
            continue
        try:
            y = yahoo(m["symbol"], start_hist, D)
        except RuntimeError as e:
            if "404" in str(e) or "Not Found" in str(e):
                step["result"] = "skip: the price source has no such symbol"
                walk.append(step)
                continue
            raise                             # an outage stops the walk
        step["daily_bars_to_decision"] = len(y["rows"])
        if len(y["rows"]) < 300 or y["rows"][-1]["date"] != D.isoformat():
            step["result"] = f"skip: {len(y['rows'])} bars, last {y['rows'][-1]['date'] if y['rows'] else None}"
            walk.append(step)
            continue
        araw = alpaca_daily(api, m["symbol"], date(2016, 1, 1), D, "raw")
        lsf = later_split_factor(y["rows"], araw, y["splits"])
        step["later_split_check"] = lsf
        if lsf["factor"] is None:
            step["result"] = f"skip: price sources disagree ({lsf['why']})"
            walk.append(step)
            continue
        close_d = y["rows"][-1]["close"] * lsf["factor"]
        step["close_on_decision_date"] = round(close_d, 4)
        if close_d < 5:
            step["result"] = "skip: price below $5"
            walk.append(step)
            continue
        step["result"] = "PICKED: first candidate in hash order passing every check"
        walk.append(step)
        pick = {"member": m, "sub": sub, "yahoo": y, "alpaca_raw": araw, "lsf": lsf}
        break
    if pick is None:
        raise SystemExit("no eligible candidate in the whole universe")
    m, sub = pick["member"], pick["sub"]
    sym, cik = m["symbol"], m["cik"]
    log(f"picked {sym} (CIK {cik}) after {len(walk)} candidates ({time.time() - t0:.0f}s)")
    write_json(tmp / "selection.json", {"case": CASE, "rule": "data/fb63/preregistration.json universe_and_selection",
                                        "universe": {k: v for k, v in U.items() if k != "members"}, "universe_size": len(members),
                                        "universe_members_in_hash_order": [{"symbol": x["symbol"], "cik": x["cik"]} for x in members],
                                        "walk": walk, "picked": {"symbol": sym, "cik": cik}, "made": now()})
    # identity at the decision date
    sic = sub.get("sic")
    etf = sector_etf(sic)
    ident = {"symbol_at_decision": sym, "cik": cik, "name_at_decision": name_at(sub, D), "sic": sic,
             "sic_description": sub.get("sicDescription"), "fiscal_year_end": sub.get("fiscalYearEnd"),
             "state_of_incorporation": sub.get("stateOfIncorporation"), "sector_etf_for_context": etf,
             "ticker_evidence": "the symbol traded on 2025-09-30 (Yahoo and Alpaca bars dated that day) and is the symbol of the FB40 universe member; "
                                "SEC's current ticker list is not used (it is today's, not 2025's)",
             "former_names_until_decision": [f for f in sub.get("formerNames") or [] if (f.get("from") or "")[:10] <= D.isoformat()]}
    write_json(tmp / "identity.json", ident)
    # prices: the stock, SPY and the sector ETF
    cross = {}
    for s in [sym, "SPY"] + ([etf] if etf != "SPY" else []):
        if s == sym:
            y, araw, lsf = pick["yahoo"], pick["alpaca_raw"], pick["lsf"]
        else:
            y = yahoo(s, start_hist, D)
            araw = alpaca_daily(api, s, date(2016, 1, 1), D, "raw")
            lsf = later_split_factor(y["rows"], araw, y["splits"])
            if lsf["factor"] is None:
                raise SystemExit(f"{s}: price sources disagree: {lsf['why']}")
        fz = freeze_prices(y, lsf["factor"])
        assert fz["rows"][-1]["date"] == D.isoformat() and all(r["date"] <= D.isoformat() for r in fz["rows"])
        write_csv(tmp / f"prices_{s}.csv", fz["rows"], PRICE_COLS)
        write_json(tmp / f"corporate_actions_{s}.json", {"dividends": fz["dividends"], "splits": fz["splits"],
                                                         "later_split_factor_undone": lsf["factor"], "source": "Yahoo chart events, window ends 2025-09-30"})
        cross[s] = {"yahoo_vs_alpaca_raw": compare(fz["rows"], araw, fz["splits"]), "later_split_check": lsf}
    try:
        aca = alpaca_corporate_actions(api, sym, date(2023, 1, 1), D)
        cross[sym]["alpaca_corporate_actions_to_decision"] = {k: len(v) for k, v in aca.items()}
        cross[sym]["alpaca_cash_dividends_to_decision"] = [{"ex_date": x.get("ex_date"), "payable_date": x.get("payable_date"), "rate": x.get("rate")}
                                                           for x in aca.get("cash_dividends", [])]
    except Exception as e:  # noqa: BLE001
        cross[sym]["alpaca_corporate_actions_error"] = str(e)[:160]
    write_json(tmp / "crosscheck.json", cross)
    log(f"prices frozen ({time.time() - t0:.0f}s)")
    # SEC facts and filings
    cf = sec_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    fb = facts_before(cf, FACT_CUTOFF)
    with gzip.open(tmp / "sec_companyfacts.json.gz", "wt") as fh:
        json.dump(fb, fh)
    fl = filings_before(sub, TS)
    write_json(tmp / "sec_filings.json", {"cik": cik, "filter": f"acceptanceDateTime < {TS.isoformat()}", "filings": fl[-400:],
                                          "count_before_cutoff": len(fl)})
    log(f"SEC frozen ({time.time() - t0:.0f}s)")
    # news up to the cutoff (request end = cutoff)
    nw = news(api, sym, TS - timedelta(days=180), TS)
    write_json(tmp / "news.json", {"symbol": sym, "window": [(TS - timedelta(days=180)).isoformat(), TS.isoformat()],
                                   "source": "Alpaca news API (Benzinga): headline, time, symbols and link only", "items": nw,
                                   "updated_after_cutoff": sum(1 for x in nw if x.get("updated_at") and x["updated_at"] > TS.isoformat())})
    mk = news(api, "SPY", TS - timedelta(days=21), TS, pages=4)
    write_json(tmp / "news_market.json", {"symbol": "SPY", "window": [(TS - timedelta(days=21)).isoformat(), TS.isoformat()], "items": mk,
                                          "source": "Alpaca news API (Benzinga), stories tagged SPY: market backdrop"})
    log(f"news frozen ({time.time() - t0:.0f}s)")
    # macro
    mac = {}
    fred_down = False
    for sid, (freq, desc) in FRED.items():
        if fred_down:
            mac[sid] = {"error": "FRED unreachable from this job (the first series failed twice): not retried"}
            continue
        cut = {"daily": DAILY_MACRO_MAX, "weekly": WEEKLY_MACRO_MAX, "monthly": MONTHLY_MACRO_MAX}[freq]
        try:
            rows = fred(sid, "2015-01-01", cut)
            rows = [r for r in rows if r[0] <= cut]
            mac[sid] = {"description": desc, "frequency": freq, "cutoff": cut, "observations": rows,
                        "vintage": "current FRED vintage (revisions after 2025 possible)" if freq in ("monthly", "weekly") and sid != "SAHMREALTIME" else "market series, not revised"}
        except Exception as e:  # noqa: BLE001
            mac[sid] = {"error": str(e)[:160]}
            fred_down = not any(v.get("observations") for v in mac.values())
        log(f"  FRED {sid}: {'ok' if mac[sid].get('observations') else mac[sid].get('error')} ({time.time() - t0:.0f}s)")
    write_json(tmp / "macro.json", mac)
    log(f"macro frozen ({time.time() - t0:.0f}s)")
    # quantitative validation of the CIO rule on data before the decision
    write_json(tmp / "quant_validation.json", quant.run(L))
    log(f"quant validation done ({time.time() - t0:.0f}s)")
    # manifest + boundary assertions
    finalize(tmp)
    os.replace(tmp, SNAP)
    log("snapshot frozen")
    return 0


def max_dates(p: Path) -> dict:
    """The latest date or timestamp inside a snapshot file (for the no-future-data assertion)."""
    name = p.name
    if name.startswith("prices_"):
        rows = p.read_text().strip().splitlines()[1:]
        return {"max_date": max(r.split(",")[0] for r in rows), "rows": len(rows)}
    if name == "sec_companyfacts.json.gz":
        with gzip.open(p, "rt") as fh:
            d = json.load(fh)
        filed = [v["filed"] for t in d["facts"].values() for c in t.values() for u in c["units"].values() for v in u]
        return {"max_filed": max(filed), "values": len(filed)}
    d = json.loads(p.read_text())
    if name == "sec_filings.json":
        return {"max_acceptance": max(x["acceptanceDateTime"] for x in d["filings"]), "rows": len(d["filings"])}
    if name.startswith("news"):
        return {"max_created": max((x["created_at"] for x in d["items"]), default=None), "rows": len(d["items"])}
    if name == "macro.json":
        return {"max_observation": max((v["observations"][-1][0] for v in d.values() if v.get("observations")), default=None)}
    if name.startswith("corporate_actions_"):
        ds = [x["date"] for x in d["dividends"] + d["splits"]]
        return {"max_event": max(ds) if ds else None}
    if name == "quant_validation.json":
        return {"last_return_month": d.get("last_return_month")}
    return {}


def assert_no_future(m: dict) -> list:
    bad = []
    for f, x in m["files"].items():
        for k, v in x.get("max", {}).items():
            if v is None or not isinstance(v, str):
                continue
            if k in ("max_created", "max_acceptance"):
                if datetime.fromisoformat(v.replace("Z", "+00:00")) >= TS:
                    bad.append(f"{f}: {k} {v} is not before the decision timestamp")
            elif k == "max_filed":
                if v >= FACT_CUTOFF:
                    bad.append(f"{f}: {k} {v} not before {FACT_CUTOFF}")
            elif k == "last_return_month":
                if v > D.isoformat()[:7]:
                    bad.append(f"{f}: {k} {v} after the decision month")
            elif v[:10] > D.isoformat():
                bad.append(f"{f}: {k} {v} after {D}")
    return bad


def finalize(tmp: Path):
    files = {}
    for p in sorted(tmp.iterdir()):
        if p.name == "MANIFEST.json":
            continue
        files[p.name] = {"sha256": sha256_file(p), "bytes": p.stat().st_size, "max": max_dates(p)}
    m = {"case": CASE, "frozen": now(), "decision_timestamp": TS.isoformat(), "files": files,
         "prereg_sha256": sha256_file(DIR / "preregistration.json")}
    m["no_future_data"] = assert_no_future(m)
    if m["no_future_data"]:
        raise SystemExit("snapshot contains data after the decision: " + "; ".join(m["no_future_data"]))
    write_json(tmp / "MANIFEST.json", m)


# ------------------------------------------------------------------------------------------------ outcome
def outcome():
    from .decide import verify_decision
    ok, why = verify_decision()
    if not ok:
        raise SystemExit(f"outcome download refused: {why}")
    if (OUTC / "MANIFEST.json").exists():
        log("outcome already downloaded")
        return 0
    tmp = DIR / "outcome.tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    api = alpaca_api()
    ident = read_json(SNAP / "identity.json")
    sym, cik, etf = ident["symbol_at_decision"], ident["cik"], ident["sector_etf_for_context"]
    end = date.today() - timedelta(days=1)
    start = D - timedelta(days=10)
    cross = {}
    for s in [sym, "SPY"] + ([etf] if etf != "SPY" else []):
        y = yahoo(s, start, end)
        araw = alpaca_daily(api, s, start, end, "raw")
        lsf = later_split_factor(y["rows"], araw, y["splits"])
        f = lsf["factor"] or 1.0
        fz = freeze_prices(y, f)
        write_csv(tmp / f"prices_{s}.csv", fz["rows"], PRICE_COLS)
        aca = {}
        try:
            aca = alpaca_corporate_actions(api, s, D - timedelta(days=60), end)
        except Exception as e:  # noqa: BLE001
            aca = {"error": str(e)[:160]}
        write_json(tmp / f"corporate_actions_{s}.json", {"yahoo_dividends": fz["dividends"], "yahoo_splits": fz["splits"],
                                                         "alpaca": aca, "later_split_factor_undone": lsf["factor"]})
        cross[s] = {"yahoo_vs_alpaca_raw": compare(fz["rows"], araw, fz["splits"]), "later_split_check": lsf,
                    "alpaca_last_bar": araw[-1]["date"] if araw else None}
    write_json(tmp / "crosscheck.json", cross)
    sub = submissions(cik)
    write_json(tmp / "sec_filings_after.json", {"filings": filings_between(sub, TS, datetime.now(timezone.utc))})
    nw = news(api, sym, TS, datetime(HORIZON_END.year, HORIZON_END.month, HORIZON_END.day, 21, tzinfo=timezone.utc), pages=40)
    write_json(tmp / "news_after.json", {"symbol": sym, "items": nw})
    files = {p.name: {"sha256": sha256_file(p), "bytes": p.stat().st_size} for p in sorted(tmp.iterdir())}
    write_json(tmp / "MANIFEST.json", {"case": CASE, "downloaded": now(), "files": files,
                                       "decision_sha256": (DEC / "DECISION.sha256").read_text().split()[0]})
    os.replace(tmp, OUTC)
    log("outcome downloaded")
    return 0


def probe_news():
    """Diagnostics only: how many stories the news API returns for windows that END at the cutoff (counts, no text)."""
    api = alpaca_api()
    for sym in ("SMR", "SPY", "AAPL"):
        for days in (7, 60, 180):
            for sort in ("desc", "asc"):
                q = {"symbols": sym, "start": (TS - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "end": TS.strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": 50, "sort": sort}
                try:
                    r = api.call("GET", "/v1beta1/news?" + urllib.parse.urlencode(q), data=True) or {}
                    items = r.get("news") or []
                    log(f"{sym} {days}d sort={sort}: {len(items)} on page 1, more={bool(r.get('next_page_token'))}, keys={sorted(r)}, "
                        f"first={items[0].get('created_at') if items else None}")
                except Exception as e:  # noqa: BLE001
                    log(f"{sym} {days}d sort={sort}: ERROR {str(e)[:200]}")
    return 0
