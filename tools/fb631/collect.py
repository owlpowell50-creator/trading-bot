"""
collect.py - Financial Brain 63.1 data collection: case selection and snapshots, outcome download, simulation.
Not decision code: a fix here is a protocol amendment with its reason (data/fb631/amendments.json); the decision code
(tools/fb631/cohort.py and the engines) is pinned by the frozen protocol.
"""
from __future__ import annotations

import gzip
import json
import os
import shutil
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .cohort import (CASES, PRICE_COLS, PROTO, STRAT, STRATA, case_ids, log, now, read_csv, read_json, require_protocol, sha_file,
                     verify_decisions, write_json, DATA)
import hashlib


# ------------------------------------------------------------------------------------------------ snapshot (GitHub)
def order_key(d: str, stratum: str, sym: str) -> str:
    return hashlib.sha256(f"FB631|{d}|{stratum}|{sym}".encode()).hexdigest()


def full_submissions(cik: int) -> dict:
    from tools.fb63 import fetch as FX
    from tools.fb631.backtest import merge_sub
    sub = FX.submissions(cik)
    pages = []
    for f in (sub.get("filings") or {}).get("files") or []:
        pages.append(FX.sec_json(f"https://data.sec.gov/submissions/{f['name']}"))
    return merge_sub(sub, pages)


def http_bytes(url: str, ua: str):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, r.read()


def quant_630_at(L, d: str) -> dict:
    """63.0's quant validation, with the window ending at this decision (halves as pre-registered in 63.0)."""
    from tools.fb63 import quant as Q
    m = d[:7]
    M = L["M"]
    last = M[M.index(m) - 1]
    old = (Q.LAST_FORMATION, Q.HALVES)
    Q.LAST_FORMATION, Q.HALVES = last, (("2017-01", "2020-12"), ("2021-01", m))
    try:
        r = Q.run(L)
    finally:
        Q.LAST_FORMATION, Q.HALVES = old
    r.pop("monthly_returns", None)
    r["window"] = {"first_formation": Q.FIRST_FORMATION, "last_formation": last, "halves": [["2017-01", "2020-12"], ["2021-01", m]]}
    return r


def trades_file() -> Path:
    return STRAT / "trades.jsonl.gz"


def quant_631_at(d: str) -> dict:
    from tools.fb631.strategy import validated_edge
    trades = [json.loads(l) for l in gzip.open(trades_file(), "rt")]
    r = validated_edge(trades, "cio-631", date.fromisoformat(d))
    r["backtest_trades_sha256"] = sha_file(trades_file())
    r["backtest_summary_sha256"] = sha_file(STRAT / "backtest.json")
    return r


def snapshot_all() -> int:
    require_protocol()
    if not trades_file().exists():
        raise SystemExit("the strategy backtest has not run: no trades file")
    from tools.fb63 import quant as Q, fetch as FX
    from tools.fb631 import continuity as CT, strategy as ST
    P = read_json(PROTO)
    t0 = time.time()
    L = Q.load()
    log(f"FB40 loaded ({time.time() - t0:.0f}s)")
    api = FX.alpaca_api()
    for d in P["decision_dates"]:
        dd = date.fromisoformat(d)
        at = ST.decision_time(dd)
        t = L["M"].index(d[:7])
        uni = Q.universe_at(L, t)
        ranked = [{"symbol": L["syms"][j], "cik": int(L["cik_of"][j]), "rank": i + 1, "dollar_volume_3m": round(a)} for i, (j, a) in enumerate(uni)]
        todo = [s for s in STRATA if not (CASES / f"FB631-{d}-{s}" / "snapshot" / "MANIFEST.json").exists()]
        if not todo:
            continue
        q630 = quant_630_at(L, d)
        q631 = quant_631_at(d)
        log(f"{d}: quant 630 {q630['verdict'][:60]}; 631 {q631['verdict'][:60]} ({time.time() - t0:.0f}s)")
        picked = {read_json(CASES / f"FB631-{d}-{s}" / "snapshot" / "identity.json")["symbol_at_decision"]
                  for s in STRATA if (CASES / f"FB631-{d}-{s}" / "snapshot" / "identity.json").exists()}
        for s in STRATA:
            cid = f"FB631-{d}-{s}"
            if (CASES / cid / "snapshot" / "MANIFEST.json").exists():
                continue
            if s == "S1":
                mem = [m for m in ranked if m["rank"] <= 333]
            elif s == "S2":
                mem = [m for m in ranked if 334 <= m["rank"] <= 666]
            elif s == "S3":
                mem = [m for m in ranked if m["rank"] >= 667]
            else:
                mem = list(ranked)
            for m in mem:
                m["order_key"] = order_key(d, s, m["symbol"])
            mem.sort(key=lambda m: m["order_key"])
            walk, pick = [], None
            for m in mem:
                step = {"symbol": m["symbol"], "cik": m["cik"], "rank": m["rank"], "order_key": m["order_key"]}
                if m["symbol"] in picked:
                    step["result"] = "skip: already picked in another stratum this day"
                    walk.append(step)
                    continue
                n = FX.revenue_years_before(L["facts"], m["cik"], d)
                step["annual_revenue_values_before_cutoff"] = n
                if n < 3:
                    step["result"] = "skip: fewer than 3 first-filed annual revenue values"
                    walk.append(step)
                    continue
                sub = full_submissions(m["cik"])
                step["sic"] = sub.get("sic")
                try:
                    sic = int(sub.get("sic") or 0)
                except ValueError:
                    sic = 0
                if 6000 <= sic <= 6799:
                    step["result"] = f"skip: financial company (SIC {sic})"
                    walk.append(step)
                    continue
                fl = FX.filings_before(sub, at)
                former = [f for f in sub.get("formerNames") or [] if (f.get("from") or "")[:10] <= d]
                cont = CT.classify(fl, former, FX.name_at(sub, dd), at)
                step["entity_type"] = cont["entity_type"]
                if s == "S4" and not (cont["entity_type"] != "OPERATING COMPANY" and cont.get("combination_at") and cont["combination_at"] < at.isoformat()):
                    step["result"] = f"skip: not SPAC-derived with a combination before the decision ({cont['entity_type']})"
                    walk.append(step)
                    continue
                try:
                    y = FX.yahoo(m["symbol"].replace(".", "-"), date(2015, 1, 1), dd)
                except RuntimeError as e:
                    if "404" in str(e) or "Not Found" in str(e):
                        step["result"] = "skip: the price source has no such symbol"
                        walk.append(step)
                        continue
                    raise
                step["daily_bars_to_decision"] = len(y["rows"])
                if len(y["rows"]) < 300 or y["rows"][-1]["date"] != d:
                    step["result"] = f"skip: {len(y['rows'])} bars, last {y['rows'][-1]['date'] if y['rows'] else None}"
                    walk.append(step)
                    continue
                araw = FX.alpaca_daily(api, m["symbol"], date(2016, 1, 1), dd, "raw")
                lsf = FX.later_split_factor(y["rows"], araw, y["splits"])
                step["later_split_check"] = lsf
                if lsf["factor"] is None:
                    step["result"] = f"skip: price sources disagree ({lsf['why']})"
                    walk.append(step)
                    continue
                close = y["rows"][-1]["close"] * lsf["factor"]
                step["close_on_decision_day"] = round(close, 4)
                if close < 5:
                    step["result"] = "skip: price below $5"
                    walk.append(step)
                    continue
                step["result"] = "PICKED: first candidate in hash order passing every check"
                walk.append(step)
                pick = {"m": m, "sub": sub, "y": y, "araw": araw, "lsf": lsf, "cont": cont, "former": former, "filings": fl}
                break
            if pick is None:
                write_json(CASES / cid / "EMPTY.json", {"case": cid, "stratum": s, "why": "no eligible candidate", "walk": walk, "made": now()})
                log(f"{cid}: EMPTY")
                continue
            snapshot_case(cid, d, s, pick, walk, len(mem), q630, q631, api)
            picked.add(pick["m"]["symbol"])
            log(f"{cid}: {pick['m']['symbol']} ({time.time() - t0:.0f}s)")
    return 0


def snapshot_case(cid, d, stratum, pick, walk, n_members, q630, q631, api):
    from tools.fb63 import fetch as FX
    from tools.fb631 import strategy as ST, newsarchive as NA, shares as SH
    dd = date.fromisoformat(d)
    at = ST.decision_time(dd)
    tmp = CASES / cid / "snapshot.tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    m, sub = pick["m"], pick["sub"]
    sym, cik = m["symbol"], m["cik"]
    retrieved = now()
    write_json(tmp / "selection.json", {"case": cid, "stratum": stratum, "stratum_rule": STRATA[stratum], "decision_day": d,
                                        "candidates_in_stratum": n_members, "walk": walk, "picked": {"symbol": sym, "cik": cik, "rank": m["rank"]},
                                        "protocol_config_sha256": read_json(PROTO)["config_sha256"], "made": retrieved})
    etf = FX.sector_etf(sub.get("sic"))
    ident = {"case": cid, "symbol_at_decision": sym, "cik": cik, "name_at_decision": FX.name_at(sub, dd), "sic": sub.get("sic"),
             "sic_description": sub.get("sicDescription"), "sector_etf_for_context": etf, "universe_rank": m["rank"],
             "dollar_volume_3m": m["dollar_volume_3m"], "former_names_until_decision": pick["former"], "continuity": pick["cont"],
             "ticker_evidence": f"the symbol traded on {d} (Yahoo and Alpaca bars dated that day) and is the FB40 universe member"}
    write_json(tmp / "identity.json", ident)
    cross = {}
    second = {}
    for s in [sym, "SPY"] + ([etf] if etf != "SPY" else []):
        if s == sym:
            y, araw, lsf = pick["y"], pick["araw"], pick["lsf"]
        else:
            y = FX.yahoo(s, date(2015, 1, 1), dd)
            araw = FX.alpaca_daily(api, s, date(2016, 1, 1), dd, "raw")
            lsf = FX.later_split_factor(y["rows"], araw, y["splits"])
            if lsf["factor"] is None:
                raise SystemExit(f"{s}: price sources disagree: {lsf['why']}")
        fz = FX.freeze_prices(y, lsf["factor"])
        assert fz["rows"][-1]["date"] == d and all(r["date"] <= d for r in fz["rows"])
        FX.write_csv(tmp / f"prices_{s}.csv", fz["rows"], PRICE_COLS)
        write_json(tmp / f"corporate_actions_{s}.json", {"dividends": fz["dividends"], "splits": fz["splits"], "later_split_factor_undone": lsf["factor"],
                                                         "source": f"Yahoo chart events, window ends {d}"})
        cross[s] = {"yahoo_vs_alpaca_raw": FX.compare(fz["rows"], araw, fz["splits"]), "later_split_check": lsf}
        if s == sym:
            rows = fz["rows"][-261:]
            moves = [(a, b) for a, b in zip(rows, rows[1:]) if abs(b["close"] / a["close"] - 1) >= 0.25]
            if moves:
                asp = {r["date"]: r["close"] for r in FX.alpaca_daily(api, sym, date.fromisoformat(rows[0]["date"]), dd, "split")}
                for a, b in moves:                  # chained, so back-to-back moves share one index
                    if a["date"] in asp and b["date"] in asp:
                        second.setdefault(a["date"], 1.0)
                        second[b["date"]] = second[a["date"]] * asp[b["date"]] / asp[a["date"]]
    write_json(tmp / "crosscheck.json", cross)
    write_json(tmp / "second_source.json", {"label": "Alpaca SIP (split-adjusted) one-day returns on the days of a 25% move, as a 1.0-based index "
                                                     "per move; no Alpaca price is stored", "index": second})
    cf = FX.sec_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    nxt = (dd + timedelta(days=1)).isoformat()
    fb = FX.facts_before(cf, nxt)
    fb["filter"] = f"filed <= {d} (each engine applies its own cutoff: cio-630 filed < {d}; cio-631 accepted before 16:30 New York)"
    with gzip.open(tmp / "sec_companyfacts.json.gz", "wt") as fh:
        json.dump(fb, fh)
    write_json(tmp / "sec_filings.json", {"cik": cik, "filter": f"acceptanceDateTime < {at.isoformat()}", "filings": pick["filings"],
                                          "count_before_cutoff": len(pick["filings"]), "retrieved_at": retrieved})
    # news archive
    start = at - timedelta(days=90)
    sec_e = NA.sec_entries(pick["filings"], cik, sym, retrieved, start, at)
    ua = os.environ.get("SEC_USER_AGENT") or "TradingBotResearch research@example.org"
    NA.add_press_releases(sec_e, cik, FX.sec_json, lambda u: (time.sleep(0.15), http_bytes(u, ua))[1])
    try:
        al = FX.news(api, sym, at - timedelta(days=180), at)
        al_n = len(al)
    except Exception as e:  # noqa: BLE001
        al, al_n = [], None
        log(f"alpaca news {sym}: {e}")
    try:
        st_, body = http_bytes(NA.FOMC_URL, "Mozilla/5.0 trading-bot research")
        fomc = [x for x in NA.fomc_dates(body.decode("utf-8", "replace")) if x["statement_date"] < d]
    except Exception as e:  # noqa: BLE001
        fomc = None
        log(f"fomc: {e}")
    write_json(tmp / "news_archive.json", {"version": NA.VERSION, "window": [start.isoformat(), at.isoformat()], "sec_8k": sec_e,
                                           "alpaca": {"items": al, "count": al_n, "window_days": 180},
                                           "fomc": {"source": NA.FOMC_URL, "meetings_before_decision": (fomc or [])[-8:], "available": fomc is not None},
                                           "coverage": NA.coverage(sec_e, al_n, fomc)})
    # shares by class from the latest 10-Q / 10-K instance
    per = [f for f in pick["filings"] if f.get("form") in ("10-Q", "10-K", "10-K/A", "10-Q/A")]
    shares = {"status": "UNRESOLVED", "why": "no periodic filing before the decision"}
    if per:
        f = per[-1]
        accn = f["accessionNumber"]
        base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/"
        try:
            idx = FX.sec_json(base + "index.json")
            name = SH.instance_name((idx.get("directory") or {}).get("item") or [])
            if name:
                st_, xml = http_bytes(base + name, os.environ.get("SEC_USER_AGENT") or "TradingBotResearch research@example.org")
                cls = SH.classes(SH.parse_instance(xml))
                so = [v for v in ((cf.get("facts") or {}).get("dei") or {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
                      if v.get("accn") == accn]
                close = pick["y"]["rows"][-1]["close"] * pick["lsf"]["factor"]
                shares = SH.reconcile(cls, sym, close, dd, companyfacts_value=so[0]["val"] if so else None,
                                      source=f"{f['form']} accepted {f['acceptanceDateTime']}: {base}{name}")
            else:
                shares = {"status": "UNRESOLVED", "why": f"no XBRL instance in {base}"}
        except Exception as e:  # noqa: BLE001
            shares = {"status": "UNRESOLVED", "why": f"{type(e).__name__}: {str(e)[:120]}"}
    write_json(tmp / "shares.json", shares)
    mac = {}
    try:
        mac["DGS10"] = {"observations": [r for r in FX.fred("DGS10", "2015-01-01", (dd - timedelta(days=1)).isoformat()) if r[0] < d],
                        "cutoff": f"observations dated before {d}"}
    except Exception as e:  # noqa: BLE001
        mac["DGS10"] = {"error": str(e)[:160]}
    write_json(tmp / "macro.json", mac)
    write_json(tmp / "quant.json", {"cio-630": q630, "cio-631": q631})
    finalize_snapshot(tmp, d, at)
    dest = CASES / cid / "snapshot"
    os.replace(tmp, dest)


def finalize_snapshot(tmp: Path, d: str, at: datetime):
    """Manifest with SHA-256 per file and the no-future-data assertions."""
    viol = []
    for p in tmp.glob("prices_*.csv"):
        last = p.read_text().strip().splitlines()[-1].split(",")[0]
        if last > d:
            viol.append(f"{p.name}: row dated {last}")
    fl = read_json(tmp / "sec_filings.json")["filings"]
    if any(f["acceptanceDateTime"].replace("Z", "+00:00") >= at.isoformat() for f in fl):
        viol.append("a filing accepted after the cutoff")
    with gzip.open(tmp / "sec_companyfacts.json.gz", "rt") as fh:
        cf = json.load(fh)
    if any(v.get("filed", "") > d for t in cf["facts"].values() for c in t.values() for u in c["units"].values() for v in u):
        viol.append("an SEC value filed after the decision day")
    na = read_json(tmp / "news_archive.json")
    if any(e["published_at"].replace("Z", "+00:00") >= at.isoformat() for e in na["sec_8k"]):
        viol.append("a news entry after the cutoff")
    if any(x["created_at"] >= at.isoformat().replace("+00:00", "Z") for x in na["alpaca"]["items"]):
        viol.append("an Alpaca story after the cutoff")
    files = {p.name: {"sha256": sha_file(p), "bytes": p.stat().st_size} for p in sorted(tmp.iterdir()) if p.is_file()}
    write_json(tmp / "MANIFEST.json", {"files": files, "frozen": now(), "decision_day": d, "cutoff": at.isoformat(), "no_future_data": viol,
                                       "protocol_config_sha256": read_json(PROTO)["config_sha256"]})
    if viol:
        raise SystemExit(f"snapshot breaks its cutoff: {viol}")


# ------------------------------------------------------------------------------------------------ outcome (GitHub)
def outcome_all() -> int:
    from tools.fb63 import fetch as FX
    from tools.fb631 import strategy as ST
    bad = verify_decisions()
    if bad:
        raise SystemExit(f"refusing the outcome download: {bad}")
    for cid in case_ids():
        case = CASES / cid
        if (case / "outcome" / "OUTCOME.json").exists():
            continue
        dec = read_json(case / "decision" / "decision.json")
        d = date.fromisoformat(dec["decision_timestamp"][:10])
        hz = date.fromisoformat(ST.horizon_end(d))
        sym = dec["company"]["symbol"]
        tmp = case / "outcome.tmp"
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        got = {}
        for s in (sym, "SPY"):
            try:
                # to the day before the fetch: Yahoo scales history for EVERY split up to today, so the split list must run
                # to today too (outcome_rows converts back to the decision day's share basis with all of them)
                y = FX.yahoo(s.replace(".", "-"), d + timedelta(days=1), date.today() - timedelta(days=1))
                FX.write_csv(tmp / f"prices_{s}.csv", y["rows"], ["date", "open", "high", "low", "close", "volume"])
                write_json(tmp / f"actions_{s}.json", {"dividends": y["dividends"], "splits": y["splits"], "fetched": now(),
                                                       "basis": "Yahoo split-adjusted to the fetch day; splits listed to the day before the fetch"})
                got[s] = {"rows": len(y["rows"]), "first": y["rows"][0]["date"] if y["rows"] else None, "last": y["rows"][-1]["date"] if y["rows"] else None}
            except Exception as e:  # noqa: BLE001
                got[s] = {"error": f"{type(e).__name__}: {str(e)[:160]}"}
        try:
            sub = full_submissions(dec["company"]["cik"])
            fl = [f for f in FX.filings_before(sub, datetime.combine(hz + timedelta(days=10), datetime.min.time(), timezone.utc))
                  if f["acceptanceDateTime"].replace("Z", "+00:00") >= dec["decision_timestamp"]]
            ev = [f for f in fl if f["form"] in ("25-NSE", "25", "15-12B", "15-12G", "15-15D") or
                  any(i.strip() in ("2.01", "3.01", "1.03") for i in str(f.get("items") or "").split(","))]
            write_json(tmp / "sec_after.json", {"filings_after_decision": len(fl), "corporate_events": ev, "fetched": now()})
        except Exception as e:  # noqa: BLE001
            write_json(tmp / "sec_after.json", {"error": str(e)[:160]})
        write_json(tmp / "OUTCOME.json", {"case": cid, "fetched": now(), "decision_sha256": sha_file(case / "decision" / "decision.json"),
                                          "window": [d.isoformat(), (hz + timedelta(days=10)).isoformat()], "series": got,
                                          "files": {p.name: sha_file(p) for p in sorted(tmp.iterdir()) if p.is_file()}})
        os.replace(tmp, case / "outcome")
        log(f"{cid}: outcome {got}")
    for cid in case_ids():
        p = CASES / cid / "results" / "shares_recheck.json"
        if not p.exists():
            write_json(p, shares_recheck(cid))
    return 0


def shares_recheck(cid: str) -> dict:
    """Shares by class again with tools/fb631/shares.py version 2 (subsidiary co-registrants left out, the single
    registered security matched to its class). The frozen snapshot's shares.json is not changed: this is a derived
    correction, written to results/, and shares never enter a decision."""
    from tools.fb63 import fetch as FX
    from tools.fb631 import shares as SH
    case = CASES / cid
    snap = case / "snapshot"
    idn = read_json(snap / "identity.json")
    cik, sym = idn["cik"], idn["symbol_at_decision"]
    d = read_json(snap / "MANIFEST.json")["decision_day"]
    fl = read_json(snap / "sec_filings.json")["filings"]
    per = [f for f in fl if f.get("form") in ("10-Q", "10-K", "10-K/A", "10-Q/A")]
    if not per:
        return {"status": "UNRESOLVED", "why": "no periodic filing before the decision"}
    f = per[-1]
    accn = f["accessionNumber"]
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/"
    ua = os.environ.get("SEC_USER_AGENT") or "TradingBotResearch research@example.org"
    last = None
    for attempt in range(3):
        try:
            idx = FX.sec_json(base + "index.json")
            name = SH.instance_name((idx.get("directory") or {}).get("item") or [])
            if not name:
                return {"status": "UNRESOLVED", "why": f"no XBRL instance in {base}"}
            time.sleep(0.3)
            st_, xml = http_bytes(base + name, ua)
            close = read_csv(snap / f"prices_{sym}.csv")[-1]["close"]
            with gzip.open(snap / "sec_companyfacts.json.gz", "rt") as fh:
                cf = json.load(fh)
            so = [v for v in ((cf.get("facts") or {}).get("dei") or {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
                  if v.get("accn") == accn]
            r = SH.reconcile(SH.classes(SH.parse_instance(xml)), sym, close, date.fromisoformat(d), companyfacts_value=so[0]["val"] if so else None,
                             source=f"{f['form']} accepted {f['acceptanceDateTime']}: {base}{name}")
            r["recheck"] = "shares.py version 2, fetched after the decision (a filed document does not change); the snapshot's version 1 result is kept"
            return r
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {str(e)[:120]}"
            time.sleep(5 * (attempt + 1))
    return {"status": "UNRESOLVED", "why": last}


# ------------------------------------------------------------------------------------------------ simulate
def outcome_rows(case: Path, sym: str) -> tuple:
    """Bars after the decision on the decision day's share basis, and per-share dividends (ex date) on that basis."""
    p = case / "outcome" / f"prices_{sym}.csv"
    if not p.exists():
        return [], {}, None
    rows = read_csv(p)
    act = read_json(case / "outcome" / f"actions_{sym}.json")
    F = 1.0
    for s in act["splits"]:
        F *= s["ratio"]                                      # every split in the window: Yahoo history is scaled for all of them
    out = [{"date": r["date"], "open": r["open"] * F if r["open"] else None, "high": r["high"] * F if r["high"] else None,
            "low": r["low"] * F if r["low"] else None, "close": r["close"] * F, "volume": (r["volume"] / F) if r["volume"] else None}
           for r in rows if r.get("close")]
    divs = {}
    for x in act["dividends"]:
        divs[x["date"]] = divs.get(x["date"], 0.0) + x["amount"] * F
    return out, divs, F


def simulate_case(cid: str) -> dict:
    from tools.fb631 import strategy as ST
    case = CASES / cid
    dec = read_json(case / "decision" / "decision.json")
    d = date.fromisoformat(dec["decision_timestamp"][:10])
    hz = ST.horizon_end(d)
    sym = dec["company"]["symbol"]
    rows, divs, F = outcome_rows(case, sym)
    spy, sdivs, _ = outcome_rows(case, "SPY")
    out = {"case": cid, "symbol": sym, "decision": dec["protocol_decision"], "comparison_630": dec["comparison_cio_630"].get("spec_decision"),
           "horizon_end": hz, "split_factor_after_decision": F}
    order = (dec["decision"].get("order") or {})
    buy = dec["protocol_decision"] == "BUY CANDIDATE APPROVED FOR HISTORICAL SIMULATION"
    tr = ST.trade(rows, order, hz, divs) if order and rows else None
    sp = ST.benchmark(spy, tr["entry"], tr["exit"], sdivs) if tr else None
    key = "trade" if buy else "counterfactual_candidate_order"
    out[key] = tr
    if tr:
        out[key]["spy_same_dates"] = sp
        out[key]["excess"] = tr["return"] - sp if sp is not None else None
        out[key]["pnl_usd"] = tr["qty"] * tr["fill"] * tr["return"]
    out["account"] = {"start": 100_000.0, "end": 100_000.0 + (out["trade"]["pnl_usd"] if buy and tr else 0.0),
                      "note": "cash earns 0; only an approved buy changes the account"}
    # 63.0's secondary checkpoint: 63 sessions after the decision, stock vs SPY total return from the decision close
    snap_close = read_csv(case / "snapshot" / f"prices_{sym}.csv")[-1]["close"]
    spy_close = read_csv(case / "snapshot" / "prices_SPY.csv")[-1]["close"]
    if len(rows) >= 63 and len(spy) >= 63:
        r63 = (rows[62]["close"] + sum(v for k, v in divs.items() if k <= rows[62]["date"])) / snap_close - 1
        s63 = (spy[62]["close"] + sum(v for k, v in sdivs.items() if k <= spy[62]["date"])) / spy_close - 1
        verdict = None
        if buy:
            verdict = "wrong" if r63 - s63 < -0.10 else "fine"
        else:
            verdict = "costly" if r63 - s63 > 0.10 else "fine"
        out["checkpoint_63_sessions"] = {"stock": r63, "spy": s63, "difference": r63 - s63, "cio_rule_verdict": verdict, "date": rows[62]["date"]}
    sa = read_json(case / "outcome" / "sec_after.json") if (case / "outcome" / "sec_after.json").exists() else {}
    out["corporate_events_after"] = [f"{f['acceptanceDateTime'][:10]} {f['form']} {f.get('items') or ''}" for f in sa.get("corporate_events", [])]
    if rows and rows[-1]["date"] < hz:
        out["data_ended_before_horizon"] = rows[-1]["date"]
    ex = (out.get(key) or {}).get("excess")
    out["outcome_class"] = (None if ex is None else ("positive" if ex > 0 else "negative") if buy else ("negative" if ex > 0.10 else "positive"))
    return out


def simulate_all() -> int:
    res = []
    for cid in case_ids():
        if not (CASES / cid / "outcome" / "OUTCOME.json").exists():
            res.append({"case": cid, "status": "BLOCKED: no outcome data"})
            continue
        r = simulate_case(cid)
        write_json(CASES / cid / "results" / "simulation.json", r)
        res.append(r)
    buys = [r for r in res if r.get("decision") == "BUY CANDIDATE APPROVED FOR HISTORICAL SIMULATION"]
    fx = None
    if not buys:
        from tools.fb631 import audit as AU
        fx = AU.execution_fixture()
        write_json(DATA / "results" / "synthetic_execution_fixture.json", fx)
    write_json(DATA / "results" / "simulations.json", {"made": now(), "cases": res, "approved_buys": len(buys),
                                                         "synthetic_execution_fixture": "ran (no buy approved)" if fx else "not needed"})
    return 0
