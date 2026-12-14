"""The index-rebalancing study, end to end. Research only; nothing here trades.

Order (so no result can steer a rule): the four strategy rules and their grids are fixed in code before any of their
results exist; each is registered and evaluated once by the evidence pipeline (evidence_run.py); the descriptive
event studies come after. The ETF rules and studies need only the repository's ETF prices and run anywhere; the
single-stock ones need the Yahoo cache and run in GitHub Actions (stage 'check' reports data coverage and trade counts
only, no returns; stage 'final' evaluates and studies).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from statistics import mean, median
from typing import Dict, List, Optional

from tools.eventlab import study as ES
from tools.loop import data as D, pipeline as P, surface as SF

from . import calendar as CAL, evidence_run as ER, events_bt as EB
from .rules import load as load_rule

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "indexrebal"
ERAS = (("2007-2010", "2007-01-01", "2010-12-31"), ("2011-2015", "2011-01-01", "2015-12-31"),
        ("2016-2020", "2016-01-01", "2020-12-31"), ("2021-2025", "2021-01-01", D.LAST_USABLE),
        ("Dec 2025 on (replay only)", "2025-11-29", "2099-12-31"))


def era(d: str) -> str:
    for name, a, b in ERAS:
        if a <= d <= b:
            return name
    return "before 2007"


def _dump(name: str, obj) -> Path:
    STATE.mkdir(parents=True, exist_ok=True)
    p = STATE / name
    p.write_text(json.dumps(obj, indent=1, default=str, sort_keys=False) + "\n")
    return p


# --- ETF rules: Russell run-up and month-end flows --------------------------------------------------------------

ETF_SOURCES = {
    "russell_runup": "Madhavan (2003) FAJ 59(4); Chang, Hong & Liskovich (2015) RFS 28(1); dates from FTSE Russell's ground-rule history",
    "month_end_flows": "Harvey, Mazzoleni & Melone (2025), The unintended consequences of rebalancing, NBER w33554",
}
ETF_BIASES = {
    "russell_runup": ["the reconstitution dates are computed from the published rule, not read from FTSE Russell's records for each year",
                      "IWM holds the old index until the reconstitution close, so the ETF-level test mixes stocks joining and leaving"],
    "month_end_flows": ["coded from the paper's description; its exact rebalancing signal was not reproduced",
                        "the idea is related to turn of the month (H-024, testing), which was studied on the same SPY history"],
}


def etf_evaluation(sid: str, **kw) -> dict:
    m = load_rule(sid)
    T = P.build_tracks(m, [])
    n_grid = len(T["runs"])
    spec = ER.spec_for(m.NAME, f"indexrebal:{sid}", m.HYPOTHESIS, m.RULES, m.GRID, m.PARAMS, n_grid,
                       D.file_hash_inputs(), sorted(m.UNIVERSE),
                       "10 bp per unit of turnover (bot.config cost_bps), charged on the trade day; re-priced at 0x, 2x, 3x",
                       ETF_BIASES[sid] + ["ETF universe fixed in advance: survivors of today's ETF market"], ETF_SOURCES[sid])
    # the replay after LAST_USABLE needs the frozen parameters: evaluate first, then replay
    rec = ER.evaluate(sid, m.NAME, spec, T, {}, write=False, **kw)
    replay = P.replay_after(m, [], rec["params"])
    rec["results"]["replay_after_last_usable"] = replay
    return rec


def etf_evaluations(write: bool = True, **kw) -> List[dict]:
    """Register and evaluate the two ETF rules once each; log them."""
    out = []
    for sid in ("russell_runup", "month_end_flows"):
        rec = etf_evaluation(sid, **kw)
        if write:
            _log(sid, rec)
        out.append(rec)
    return out


def _log(sid: str, rec: dict):
    from tools.loop import memory as M
    STATE.mkdir(parents=True, exist_ok=True)
    M.append("experiment", {k: v for k, v in rec.items() if k != "results"} | {"results": P._slim(rec["results"])}, ER.LOG)
    ER.RESULTS.mkdir(parents=True, exist_ok=True)
    (ER.RESULTS / f"{sid}.json").write_text(json.dumps(rec, indent=1, default=str) + "\n")
    ER.propose_ledger(rec["idea"].rsplit(" v1", 1)[0], rec)


# --- ETF event studies: Russell reconstitution, S&P quarterly rebalance, month-end -------------------------------

def _etf_prices(symbols) -> Dict[str, Dict[str, float]]:
    px = D.prices(sorted(set(symbols)), "1993-01-01", "2099-12-31")
    return px


def etf_studies() -> dict:
    px = _etf_prices(["SPY", "IWM", "RSP", "MDY", "IEF"])
    cal = sorted(px["SPY"])
    out = {}
    # Russell reconstitution: IWM minus SPY (market-adjusted), anchored on the reconstitution day
    days = [d for d in cal if d >= "2001-01-01"]
    ev = [{"id": f"russell-{days[i]}", "symbol": "IWM", "date": days[i], "timing": None, "group": era(days[i])}
          for i in CAL.russell_days(days)]
    res = ES.run(ev, {"IWM": px["IWM"], "SPY": px["SPY"]}, market="SPY", estimation=(-280, -31), window=(-25, 25),
                 cars=[(-25, -1), (-15, -1), (-5, -1), (0, 0), (1, 5), (1, 20)], model="raw", min_estimation=120)
    out["russell_iwm_minus_spy"] = _slim_study(res)
    # S&P quarterly rebalance (third Friday): equal-weight (RSP) and mid caps (MDY) minus SPY
    for sym in ("RSP", "MDY"):
        dd = [d for d in cal if d >= min(px[sym])]
        ev = [{"id": f"q-{sym}-{dd[i]}", "symbol": sym, "date": dd[i], "timing": None, "group": era(dd[i])}
              for i in CAL.quarterly_days(dd)]
        res = ES.run(ev, {sym: px[sym], "SPY": px["SPY"]}, market="SPY", estimation=(-280, -31), window=(-10, 10),
                     cars=[(-5, -1), (0, 0), (1, 1), (1, 5)], model="raw", min_estimation=120)
        out[f"quarterly_{sym.lower()}_minus_spy"] = _slim_study(res)
    # month-end: SPY's own return around the last trading day of each month (constant-mean model), split by whether
    # stocks beat bonds over the month (the pension-rebalancing signal), and by era
    me = CAL.month_end_flags(cal)
    ends = [i for i, f in enumerate(me) if f and cal[i] >= "2003-01-01"]
    ev = []
    for a, b in zip(ends, ends[1:]):
        s = b - 3
        sig = None
        try:
            sig = (px["SPY"][cal[s]] / px["SPY"][cal[a]]) - (px["IEF"][cal[s]] / px["IEF"][cal[a]])
        except KeyError:
            pass
        grp = "stocks ahead >2%" if sig is not None and sig > 0.02 else "bonds ahead >2%" if sig is not None and sig < -0.02 else "within 2%"
        ev.append({"id": f"me-{cal[b]}", "symbol": "SPY", "date": cal[b], "timing": None, "group": f"{grp}|{era(cal[b])}"})
    res = ES.run(ev, {"SPY": px["SPY"]}, market="SPY", estimation=(-280, -31), window=(-10, 10),
                 cars=[(-2, 0), (-2, -1), (0, 0), (1, 3)], model="mean", min_estimation=120)
    out["month_end_spy"] = _slim_study(res, split_group=True)
    return out


def _slim_study(res: dict, split_group: bool = False) -> dict:
    """What the study note needs: the tests, the average path, and per-group tests (era, or signal|era)."""
    groups = ES.by_group(res)
    out = {"n": len(res["events"]), "excluded": len(res["excluded"]), "tests": res["tests"], "caar": res["caar"],
           "by_group": {g: {"n": max([t.get("n") or 0 for t in (v.get("tests") or {}).values()] or [0]),
                            "tests": v.get("tests")} for g, v in groups.items()},
           "clusters": res.get("clusters")}
    if split_group:
        sig: Dict[str, List[dict]] = {}
        for e in res["events"]:
            sig.setdefault(e["group"].split("|")[0], []).append(e)
        out["by_signal"] = {g: _car_summary([x["car"] for x in xs]) for g, xs in sig.items()}
    return out


def _car_summary(cars: List[dict]) -> dict:
    keys = sorted({k for c in cars for k in c})
    out = {}
    for k in keys:
        xs = [c[k] for c in cars if c.get(k) is not None]
        out[k] = _ttest(xs)
    return out


def _ttest(xs: List[float]) -> dict:
    n = len(xs)
    if n < 2:
        return {"n": n, "mean": xs[0] if xs else None}
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    t = m / (sd / math.sqrt(n)) if sd > 0 else None
    p = ES.p_normal(t) if t is not None else None
    return {"n": n, "mean": m, "median": median(xs), "t": t, "p_normal": p, "pos_share": sum(1 for x in xs if x > 0) / n}


# --- single stocks: S&P 500 additions and deletions ------------------------------------------------------------

def stock_inputs():
    from . import data as RD
    prices = RD.load_prices()
    days = RD.trading_days(prices)
    evs, refused = RD.events(days, prices)
    return prices, days, evs, refused


def stock_check() -> dict:
    """Coverage and trade counts only (no returns), so the data can be checked before the one evaluation."""
    from . import data as RD
    prices, days, evs, refused = stock_inputs()
    syms = sorted({e["symbol"] for e in evs})
    px = RD.aligned(prices, syms, days)
    out = {"days": [days[0], days[-1]], "usable": len(evs), "refused": len(refused),
           "usable_by_side": {s: sum(1 for e in evs if e["side"] == s) for s in ("added", "removed")},
           "usable_with_announcement": sum(1 for e in evs if e.get("ann_i") is not None),
           "refused_reasons": _reasons(refused), "trades": {}}
    for name, grid, fn in (("sp_add_run", EB.ADD_GRID, lambda p: EB.trades_add(evs, px, p)),
                           ("sp_del_rebound", EB.DEL_GRID, lambda p: EB.trades_del(evs, px, p, len(days)))):
        for p in SF.grid_points(grid):
            tr = fn(p)
            out["trades"][f"{name}:{SF.label(p)}"] = {"n": len(tr), "first": days[min(t["enter_i"] for t in tr)] if tr else None}
    out["refused_sample"] = [{k: r.get(k) for k in ("id", "why")} for r in refused[:40]]
    _dump("data_check.json", out)
    return out


def _reasons(refused: List[dict]) -> Dict[str, int]:
    c: Dict[str, int] = {}
    for r in refused:
        w = r["why"]
        key = ("name mismatch" if "is not" in w else "no Yahoo series" if "no Yahoo" in w else
               "outside calendar" if "outside" in w else "coverage" if ("starts" in w or "ends" in w or "no prices" in w) else w[:40])
        c[key] = c.get(key, 0) + 1
    return c


def _stock_T(evs, prices, days, name: str, grid: dict) -> dict:
    """Every grid point's track on D.START..end, the loop's T format (closes carry SPY and BIL from the loop data)."""
    from . import data as RD
    syms = sorted({e["symbol"] for e in evs})
    px = RD.aligned(prices, syms, days)
    spy = [prices["SPY"].get(d, (None, None))[1] for d in days]
    spy_open = [prices["SPY"].get(d, (None, None))[0] for d in days]
    loop = D.prices([D.CASH, D.BENCHMARK], "1993-01-01", "2099-12-31")
    bil, last = [], None
    for d in days:                       # the cash ETF's close, carried over a day it has no print
        last = loop[D.CASH].get(d, last)
        bil.append(last)
    runs = {}
    for p in SF.grid_points(grid):
        tr = EB.trades_add(evs, px, p) if name == "sp_add_run" else EB.trades_del(evs, px, p, len(days))
        runs[SF.label(p)] = EB.track(tr, px, spy, spy_open, bil, days)
    return {"days": days, "closes": {D.BENCHMARK: spy, D.CASH: bil}, "runs": runs}


def _cut(T: dict, end: str) -> dict:
    n = sum(1 for d in T["days"] if d <= end)
    runs = {k: {kk: (vv[:n - 1] if isinstance(vv, list) and kk != "trades" else vv) for kk, vv in v.items()}
            for k, v in T["runs"].items()}
    return {"days": T["days"][:n], "closes": {k: v[:n] for k, v in T["closes"].items()}, "runs": runs}


def stock_evaluations(evs, prices, days, write: bool = True, data: Optional[List[dict]] = None, **kw) -> List[dict]:
    from .fetch import PRICES, SYMBOLS_JSON
    out = []
    i0 = next(i for i, d in enumerate(days) if d >= D.START)
    days = days[i0:]
    shift = i0
    evs = [dict(e, ann_i=None if e.get("ann_i") is None else e["ann_i"] - shift, last_i=None if e.get("last_i") is None else e["last_i"] - shift,
                eff_i=None if e.get("eff_i") is None else e["eff_i"] - shift) for e in evs]
    evs = [e for e in evs if (e["last_i"] or 0) > 0]
    data = data or [{"path": "data/indexrebal/sp500_changes.csv", "what": "S&P 500 changes parsed from Wikipedia (CC BY-SA)"},
            {"path": str(SYMBOLS_JSON.relative_to(ROOT)), "what": "Yahoo symbols requested and their names"},
            {"path": str(PRICES.relative_to(ROOT)), "what": "Yahoo daily bars (GitHub Actions cache only, never committed)"}] + D.file_hash_inputs()
    for name, nm, hyp, rules, grid, params in (
            ("sp_add_run", "S&P 500 additions: announcement to effective date",
             "Index funds must buy an added stock in the closing auction before the effective date, so the stock rises "
             "from the announcement to that auction.", EB.ADD_RULES, EB.ADD_GRID, EB.ADD_PARAMS),
            ("sp_del_rebound", "S&P 500 market-cap deletions: post-deletion rebound",
             "Index funds dump a deleted stock in the closing auction before the effective date, pushing it below "
             "its value; it recovers in the following weeks.", EB.DEL_RULES, EB.DEL_GRID, EB.DEL_PARAMS)):
        T_full = _stock_T(evs, prices, days, name, grid)
        T = _cut(T_full, D.LAST_USABLE)
        spec = ER.spec_for(nm, f"indexrebal:{name}", hyp, rules, grid, params, len(T["runs"]), data,
                           ["single US stocks: S&P 500 additions" if name == "sp_add_run" else "single US stocks: S&P 500 deletions", "SPY"],
                           f"{EB.STOCK_BPS:g} bp a side on stock trades plus {EB.AUCTION_BPS:g} bp closing-auction slippage on "
                           f"the index-event auction trade; SPY legs {EB.SPY_BPS:g} bp; re-priced at 0x, 2x, 3x",
                           ["event list from Wikipedia's 'selected changes' table: complete from about 2007, citations may "
                            "miss some releases", "survivorship: only stocks Yahoo still serves under a matching name are "
                            "in the test (acquired or bankrupt companies drop out), which matters most for deletions",
                            "single stocks are outside the long-term account's ETF universe: the risk review is expected to flag it"],
                           "Shleifer (1986) JF 41(3); Patel & Welch (2017); Greenwood & Sammon (2025) JF 80(2), 'The disappearing index effect'")
        rec = ER.evaluate(name, nm, spec, T, {}, write=False, **kw)
        fr = rec["params"]
        tail = T_full["runs"][fr]
        idx = [k for k, d in enumerate(tail["dates"]) if d > D.LAST_USABLE]
        spy_r = [None] + [(T_full["closes"]["SPY"][k] / T_full["closes"]["SPY"][k - 1] - 1) if T_full["closes"]["SPY"][k] and T_full["closes"]["SPY"][k - 1] else 0.0
                          for k in range(1, len(T_full["days"]))]
        rec["results"]["replay_after_last_usable"] = ({
            "from": tail["dates"][idx[0]], "to": tail["dates"][idx[-1]], "days": len(idx),
            "strategy_return": math.prod(1 + tail["returns"][k] for k in idx) - 1,
            "benchmark_return": math.prod(1 + spy_r[k + 1] for k in idx) - 1,
            "trades": sum(1 for t in tail["trades"] if t["exit"] > D.LAST_USABLE),
            "rule": "owner, 9 Dec 2026: replay and learn, no new rules; this period decides nothing"} if idx else {"days": 0})
        rec["results"]["trades_frozen"] = len([t for t in tail["trades"] if t["exit"] <= D.LAST_USABLE])
        rec["results"]["trades_by_grid_point"] = {k: len(v["trades"]) for k, v in T["runs"].items()}
        if write:
            _log(name, rec)
        out.append(rec)
    return out


def stock_studies(evs, prices, days) -> dict:
    """Event studies of the additions and deletions with the event lab (market model, SPY, estimation -250..-11):
    anchored at the announcement (variable announcement-to-trade-day CAR built from the lab's daily ARs) and at the
    index funds' trade day (fixed windows, the lab's tests)."""
    adj = {s: {d: v[1] for d, v in p.items()} for s, p in prices.items()}
    out = {}
    for side in ("added", "removed"):
        sel = [e for e in evs if e["side"] == side and (side == "added" or e["kind"] == "market cap")]
        # anchored at the announcement: day 0 = first tradable day (release after the close)
        ann = [e for e in sel if e.get("ann_i") is not None and e["last_i"] is not None and e["last_i"] >= e["ann_i"]]
        evl = [{"id": e["id"], "symbol": e["symbol"], "date": e["announced"], "timing": "amc",
                "group": era(e["effective"])} for e in ann]
        res = ES.run(evl, adj, market="SPY", estimation=(-250, -11), window=(-10, 60),
                     cars=[(-5, -1), (0, 0), (0, 5), (-1, 1)], model="market", min_estimation=120)
        lead = {e["id"]: e["last_i"] - e["ann_i"] for e in ann}
        effo = {e["id"]: e["eff_i"] - e["ann_i"] for e in ann}
        meta = {e["id"]: e for e in ann}
        rows = []
        for r in res["events"]:
            L, F = lead[r["id"]], effo[r["id"]]
            ar = r["ar"]
            def s(a, b):
                v = [ar.get(k) if k in ar else ar.get(str(k)) for k in range(a, b + 1)]
                return None if not v or any(x is None for x in v) else sum(v)
            e = meta[r["id"]]
            rows.append({"id": r["id"], "symbol": r["symbol"], "era": r["group"], "quarterly": e["quarterly"], "kind": e["kind"],
                         "lead_days": L, "car_pre5": s(-5, -1), "car_day0": s(0, 0), "car_run": s(0, L),
                         "car_trade_day": s(L, L), "car_post5": s(F, F + 4) if F + 4 <= 60 else None,
                         "car_post20": s(F, F + 19) if F + 19 <= 60 else None,
                         "car_post40": s(F, F + 39) if F + 39 <= 60 else None})
        key = "additions" if side == "added" else "deletions_market_cap"
        out[key] = {"n": len(rows), "excluded": len(res["excluded"]), "clusters": res.get("clusters"),
                    "lab_tests_announcement": res["tests"],
                    "all": _summ(rows), "by_era": {g: _summ([r for r in rows if r["era"] == g]) for g in [x[0] for x in ERAS]},
                    "by_type": {"quarterly": _summ([r for r in rows if r["quarterly"]]),
                                "ad hoc": _summ([r for r in rows if not r["quarterly"]])}}
        _write_rows(f"event_cars_{key}.csv", rows)
        # anchored at the funds' trade day (last trading day before the effective date)
        evl = [{"id": e["id"], "symbol": e["symbol"], "date": days[e["last_i"]], "timing": None, "group": era(e["effective"])}
               for e in sel if e["last_i"] is not None]
        res = ES.run(evl, adj, market="SPY", estimation=(-260, -21), window=(-20, 40),
                     cars=[(-5, -1), (0, 0), (1, 1), (1, 5), (1, 20), (1, 40)], model="market", min_estimation=120)
        g = ES.by_group(res)
        out[key]["trade_day_anchor"] = {"n": len(res["events"]), "tests": res["tests"], "clusters": res.get("clusters"),
                                        "by_era": {k: v.get("tests") for k, v in g.items()}}
    return out


def _summ(rows: List[dict]) -> dict:
    out = {"n": len(rows)}
    for k in ("car_pre5", "car_day0", "car_run", "car_trade_day", "car_post5", "car_post20", "car_post40", "lead_days"):
        xs = [r[k] for r in rows if r.get(k) is not None]
        out[k] = _ttest(xs) if xs else {"n": 0}
    return out


def _write_rows(name: str, rows: List[dict]):
    import csv
    STATE.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with (STATE / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in r.items()})


def ci(stage: str) -> int:
    if stage == "check":
        out = stock_check()
        print(json.dumps({k: v for k, v in out.items() if k != "refused_sample"}, indent=1)[:4000])
        return 0
    if stage == "final":
        prices, days, evs, refused = stock_inputs()
        recs = stock_evaluations(evs, prices, days)
        studies = stock_studies(evs, prices, days)
        _dump("stock_event_study.json", studies)
        _dump("stock_events_used.json", {"usable": len(evs), "refused": len(refused), "refused_reasons": _reasons(refused),
                                         "refused_list": [{k: r.get(k) for k in ("id", "why")} for r in refused]})
        for r in recs:
            print(r["idea"], r["verdict"], r["reason"][:200])
        from . import note
        note.write()
        return 0
    print(f"unknown stage {stage}")
    return 2
