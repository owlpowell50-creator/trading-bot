"""
The FB64 selection walk (phase 4): one case per (decision day, sector), the first universe member in SHA-256 order that
passes every eligibility check. BOT 3's FB63.1 helpers do the checks (tools/fb63/fetch, tools/fb631/continuity) and its
snapshot_case freezes the information set, so FB64 cases are built exactly like FB63.1's; only the strata differ (sectors
instead of size ranks and SPAC history). Runs in GitHub (SEC, Yahoo, Alpaca). The funnel of every stratum is kept:
data/fb64/cases/<case>/snapshot/selection.json, or EMPTY.json when nothing qualified.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import date

from . import protocol as PR


# Amendment 1 (after the first pilot attempt, before any FB64 decision): BOT 3's frozen snapshot code fetches the sector
# fund of the pick for context and stops when it has no prices. XLC began trading on NYSE Arca on 2018-06-19 (State Street
# fund page: inception 2018-06-18), so a Communication Services stratum dated before that cannot be snapshotted by the
# frozen code. Such a stratum is INELIGIBLE for that date, recorded with this reason, never filled from another sector.
FUND_START = {"XLC": "2018-06-19"}


def ineligible_why(d: str, s: str):
    if s in PR.INELIGIBLE:
        return PR.INELIGIBLE[s]
    if s in FUND_START and d < FUND_START[s]:
        return (f"the sector fund {s} began trading {FUND_START[s]}; the frozen snapshot code (tools/fb631/collect.snapshot_case) needs "
                f"its prices for context, so this stratum cannot be built on {d} (amendment 1)")
    return None


def order_key(d: str, sector: str, sym: str) -> str:
    return hashlib.sha256(f"FB64|{d}|{sector}|{sym}".encode()).hexdigest()


_SIC = {}


def sic_of(cik: int):
    """SIC from the SEC submissions file (one request per filer, cached for the run)."""
    from tools.fb63 import fetch as FX
    if cik not in _SIC:
        try:
            s = FX.submissions(cik)
            _SIC[cik] = int(s.get("sic") or 0)
        except Exception as e:  # noqa: BLE001
            _SIC[cik] = None
            print(f"sic {cik}: {type(e).__name__}", flush=True)
    return _SIC[cik]


def walk_stratum(d: str, sector: str, ranked: list, picked: set, L, api) -> tuple:
    """Returns (walk, pick, funnel). The walk lists every member reached in order with its result; members of other sectors
    are counted, not listed, to keep the record readable."""
    from tools.fb63 import fetch as FX
    from tools.fb631 import continuity as CT, strategy as ST
    from tools.fb631.collect import full_submissions
    dd = date.fromisoformat(d)
    at = ST.decision_time(dd)
    mem = sorted(({**m, "order_key": order_key(d, sector, m["symbol"])} for m in ranked), key=lambda m: m["order_key"])
    walk, funnel = [], {"universe": len(mem), "other_sector": 0, "sic_unknown": 0, "reached_in_sector": 0}
    for m in mem:
        if m["symbol"] in picked:
            continue
        n = FX.revenue_years_before(L["facts"], m["cik"], d)
        if n < 3:
            funnel["fewer_than_3_revenue_years"] = funnel.get("fewer_than_3_revenue_years", 0) + 1
            continue
        sic = sic_of(m["cik"])
        if sic is None:
            funnel["sic_unknown"] += 1
            continue
        if FX.sector_etf(sic) != sector:
            funnel["other_sector"] += 1
            continue
        funnel["reached_in_sector"] += 1
        step = {"symbol": m["symbol"], "cik": m["cik"], "rank": m["rank"], "order_key": m["order_key"], "sic": sic,
                "annual_revenue_values_before_cutoff": n}
        if 6000 <= sic <= 6799:
            step["result"] = f"skip: financial company (SIC {sic})"
            walk.append(step)
            continue
        sub = full_submissions(m["cik"])
        fl = FX.filings_before(sub, at)
        former = [f for f in sub.get("formerNames") or [] if (f.get("from") or "")[:10] <= d]
        cont = CT.classify(fl, former, FX.name_at(sub, dd), at)
        step["entity_type"] = cont["entity_type"]
        try:
            y = FX.yahoo(m["symbol"].replace(".", "-"), date(2015, 1, 1), dd)
        except RuntimeError as e:
            if "404" in str(e) or "Not Found" in str(e):
                step["result"] = "skip: the price source has no such symbol (often a delisted ticker)"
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
        step["result"] = "PICKED: first member in hash order passing every check"
        walk.append(step)
        return walk, {"m": m, "sub": sub, "y": y, "araw": araw, "lsf": lsf, "cont": cont, "former": former, "filings": fl}, funnel
    return walk, None, funnel


def select_cohort(cohort: str) -> dict:
    """Select and snapshot every case of a cohort (A or B). Idempotent: a stratum already snapshotted or EMPTY is skipped."""
    if cohort == "C":
        raise SystemExit("cohort C is reserved: it is selected only when a challenger needs an untouched test")
    from tools.fb63 import quant as Q, fetch as FX
    from tools.fb631 import cohort as CO, collect as CL
    CO.require_protocol()
    for s in PR.SECTORS:
        CO.STRATA.setdefault(s, f"FB64 sector stratum {s} ({PR.SECTORS[s]}), SIC map tools/fb63/fetch.SECTOR_ETF")
    t0 = time.time()
    L = Q.load()
    api = FX.alpaca_api()
    out = {"cohort": cohort, "strata": []}
    for d in PR.COHORTS[cohort]["dates"]:
        t = L["M"].index(d[:7])
        ranked = [{"symbol": L["syms"][j], "cik": int(L["cik_of"][j]), "rank": i + 1, "dollar_volume_3m": round(a)}
                  for i, (j, a) in enumerate(Q.universe_at(L, t))]
        todo = [s for s in PR.SECTORS if not ineligible_why(d, s) and not (CO.CASES / PR.case_id(cohort, d, s) / "snapshot" / "MANIFEST.json").exists()
                and not (CO.CASES / PR.case_id(cohort, d, s) / "EMPTY.json").exists()]
        picked = set()
        for s in PR.SECTORS:
            p = CO.CASES / PR.case_id(cohort, d, s) / "snapshot" / "identity.json"
            if p.exists():
                picked.add(json.loads(p.read_text())["symbol_at_decision"])
        for s in PR.SECTORS:                 # amendment 3: ineligible strata are recorded even when nothing else is left to select that day
            why = ineligible_why(d, s)
            cid = PR.case_id(cohort, d, s)
            if why and not (CO.CASES / cid / "INELIGIBLE.json").exists():
                CO.write_json(CO.CASES / cid / "INELIGIBLE.json", {"case": cid, "sector": PR.SECTORS[s], "why": why, "made": CO.now()})
        if not todo:
            continue
        q630, q631 = CL.quant_630_at(L, d), CL.quant_631_at(d)
        print(f"{d}: universe {len(ranked)}; quant 631 {q631['verdict'][:80]} ({time.time() - t0:.0f}s)", flush=True)
        for s in PR.SECTORS:
            cid = PR.case_id(cohort, d, s)
            why = ineligible_why(d, s)
            if why:
                if not (CO.CASES / cid / "INELIGIBLE.json").exists():
                    CO.write_json(CO.CASES / cid / "INELIGIBLE.json", {"case": cid, "sector": PR.SECTORS[s], "why": why, "made": CO.now()})
                out["strata"].append({"case": cid, "result": "INELIGIBLE"})
                continue
            if s not in todo:
                continue
            walk, pick, funnel = walk_stratum(d, s, ranked, picked, L, api)
            if pick is None:
                CO.write_json(CO.CASES / cid / "EMPTY.json", {"case": cid, "stratum": s, "why": "no eligible member", "walk": walk, "funnel": funnel, "made": CO.now()})
                out["strata"].append({"case": cid, "result": "EMPTY", "funnel": funnel})
                print(f"{cid}: EMPTY", flush=True)
                continue
            CL.snapshot_case(cid, d, s, pick, walk, len(ranked), q630, q631, api)
            sel = CO.CASES / cid / "snapshot" / "selection.json"
            CO.write_json(CO.CASES / cid / "funnel.json", {"case": cid, "funnel": funnel, "walk_length": len(walk),
                                                           "selection_sha256": CO.sha_file(sel)})
            picked.add(pick["m"]["symbol"])
            out["strata"].append({"case": cid, "result": "PICKED", "symbol": pick["m"]["symbol"], "funnel": funnel})
            print(f"{cid}: {pick['m']['symbol']} ({time.time() - t0:.0f}s)", flush=True)
    return out
