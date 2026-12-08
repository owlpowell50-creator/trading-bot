"""scan.py - the discovery run (GitHub: needs FB40's licensed bars and FB69.1's per-filer data from the Actions caches).

  1. FB69.1's v2.1 universe for every month (one point-in-time build)
  2. the anomaly scan of the latest month and of the 8 history months, each also recomputed from the data AS KNOWN at
     its cutoff (FB69.1's truncated derivations + bars cut at the month): both must give the same anomalies
  3. the cross-market tests (FRED, sector ETFs, Treasury auctions, SEC aggregates, the leverage spread)
  4. A14 supply-chain and A15 earnings-reaction events
  5. candidates -> prioritised -> budget -> the registry (market memory: no duplicates, no rediscovery)
"""
from __future__ import annotations

import gzip
import json
import statistics
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from tools import factor_data as FD
from tools.fb691 import build as B
from tools.fb691 import secdata as SD
from tools.fb70 import artifacts as AR
from tools.fb70 import causal as CA
from tools.fb70 import crossmarket as XM
from tools.fb70 import data as DA
from tools.fb70 import detectors as DT
from tools.fb70 import events as EVN
from tools.fb70 import generate as GN
from tools.fb70 import panel as PN
from tools.fb70 import protocol as PR
from tools.fb70 import registry as R

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb70"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write(name: str, obj) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / name).write_text(json.dumps(obj, indent=1, default=str) + "\n")


COVERAGE = ROOT / "data" / "fb692" / "coverage.json.gz"


def load_inputs():
    P = np.load(FD.PRICES, allow_pickle=False)
    with gzip.open(SD.OUT, "rt") as fh:
        D = json.load(fh)
    if COVERAGE.exists():                     # amendment 3: FB69.2's coverage extract (A08, A19, A20, A21, acquired growth)
        with gzip.open(COVERAGE, "rt") as fh:
            D["coverage"] = json.load(fh)
    return P, D


def data_version() -> dict:
    """Amendment 3: the exact input files this run read (sha256), so every consumer can name the data version."""
    import hashlib
    out = {}
    for p in (Path(FD.PRICES), Path(SD.OUT), COVERAGE):
        if p.exists():
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for b in iter(lambda: fh.read(1 << 20), b""):
                    h.update(b)
            out[str(p.relative_to(ROOT))] = h.hexdigest()
    return out


def selection(P, D) -> dict:
    filers = D["filers"]
    data = {"facts": {c: filers[c].get("v21") or filers[c]["v2"] for c in filers},
            "facts_v1": {c: filers[c]["v1"] for c in filers}, "info": {c: filers[c]["info"] for c in filers}}
    sel = B.build(P, data, "v2.1", log=lambda *a, **k: None)["selection"]
    last = str(P["months"][-1])
    if last not in sel:      # the build forms portfolios only where a next month's return exists: the latest month's
        sel[last] = B.build(extend(P), data, "v2.1", log=lambda *a, **k: None, only={last})["selection"][last]   # universe
    return sel                                                                         # needs one empty month after it


def extend(P) -> dict:
    """The bars with one empty month appended (no data: nothing after the latest month can be read)."""
    M = [str(m) for m in P["months"]]
    y, mo = int(M[-1][:4]), int(M[-1][5:]) + 1
    nxt = f"{y + (mo > 12):04d}-{(mo - 1) % 12 + 1:02d}"
    out = {"symbols": P["symbols"], "months": np.array(M + [nxt]), "meta": P["meta"]}
    for a in ("raw", "split", "all", "vol", "vwap"):
        x = np.array(P[a], np.float64)
        out[a] = np.concatenate([x, np.full((x.shape[0], 1), np.nan)], axis=1)
    return out


def month_minus(m: str, k: int) -> str:
    y, mo = int(m[:4]), int(m[5:]) - k
    while mo <= 0:
        y, mo = y - 1, mo + 12
    return f"{y:04d}-{mo:02d}"


def scan_month(px, D, sel: dict, month: str, overrides: dict = None, U: list = None, prevU: list = None) -> dict:
    U = U if U is not None else [str(c) for c in sel[month]["U"]]
    panel = PN.build_panel(px, D, month, U, overrides)
    pm = month_minus(month, 12)
    prev = None
    if prevU is not None or pm in sel:
        prev = PN.build_panel(px, D, pm, prevU if prevU is not None else [str(c) for c in sel[pm]["U"]], overrides)
    res = DT.run(panel, prev)
    return {"panel": panel, "result": res}


def _key(a: dict) -> tuple:
    return (a["detector"], str(a.get("cik") or a.get("industry_sic2")), round(a["magnitude"], 3))


def truncation(P, D, sel: dict, px_full, full: dict, log=print) -> dict:
    """Each history month recomputed from the data as known at its cutoff must give the same anomalies."""
    out = {"rule": "anomalies at month m from FB69.1's derivation AS KNOWN at m's cutoff (filed before; identity evidence "
                   "accepted before) and bars cut at m must equal those of the full run at m", "months": {}}
    for m in PR.HISTORY_MONTHS:
        if m not in (D.get("trunc") or {}):
            out["months"][m] = {"identical": None, "why": "no truncated derivation for this month"}
            continue
        T = D["trunc"][m]
        _, cut_ = PN.cutoff_of(m)
        filers = D["filers"]
        ov = {}
        for c in filers:
            rec = T.get(c) or {}
            if "v21" in rec:                 # FB69.1 stores a truncated v2.1 only where it differs from the full one cut
                ov[c] = rec["v21"]
        ov["__info__"] = {c: (T.get(c) or {}).get("info") for c in T if (T.get(c) or {}).get("info")}
        Ut = PN.universe(P, D, m, trunc=T)
        pm = month_minus(m, 12)
        Up = PN.universe(P, D, pm, trunc=T) if pm in sel else None
        pxt = PN.Prices(P, upto=m)
        tr = scan_month(pxt, D, sel, m, ov, U=Ut, prevU=Up)["result"]
        a, b = {_key(x) for x in full[m]["anomalies"]}, {_key(x) for x in tr["anomalies"]}
        out["months"][m] = {"identical": a == b, "full": len(a), "truncated": len(b), "full_only": sorted(a - b)[:10],
                            "truncated_only": sorted(b - a)[:10], "universe_identical": set(Ut) == {str(c) for c in sel[m]["U"]}}
        log(f"truncation {m}: {'identical' if a == b else 'DIFFERENT'} ({len(a)} anomalies)", flush=True)
    out["all_identical"] = all(v.get("identical") for v in out["months"].values() if v.get("identical") is not None)
    return out


# --------------------------------------------------------------------------------------------- cross-market inputs
def _diff(a: dict, b: dict) -> dict:
    return {k: a[k] - b[k] for k in a if k in b}


def leverage_spread(px, D, sel: dict) -> dict:
    """X7's target: equal-weight next-month return of the most levered fifth minus the least levered fifth of FB40's
    v2.1 universe (non-financial; leverage = total liabilities / assets known at the cutoff)."""
    out = {}
    M = px.M
    filers = D["filers"]
    for t, m in enumerate(M[:-1]):
        if m not in sel or m < "2015-12":
            continue
        me, cut_ = PN.cutoff_of(m)
        lev = []
        for c in sel[m]["U"]:
            c = str(c)
            rec = filers.get(c) or {}
            if str((rec.get("ident") or {}).get("sic") or "")[:2] in AR.FINANCIAL_SIC2:
                continue
            f = PN.lists_at(rec, cut_)
            x = FD.fundamentals(f, cut_, me)
            if not x or x.get("leverage") is None:
                continue
            j = px.symbol_of(c, t)
            if j is None:
                continue
            r = px.ret(j, t + 1, 1)
            if r is not None:
                lev.append((x["leverage"], r))
        if len(lev) < 100:
            continue
        lev.sort()
        q = len(lev) // 5
        out[M[t + 1]] = statistics.mean(r for _, r in lev[-q:]) - statistics.mean(r for _, r in lev[:q])
    return out


def annual_aggregate(D: dict, sics: list = None, ciks: list = None, label: str = "capex") -> dict:
    """{year: growth} of the sum of `label` over filers present in both years (first-filed annual values)."""
    by = {}
    for c, rec in D["filers"].items():
        sic = str((rec.get("ident") or {}).get("sic") or "")
        if (sics and sic not in sics) or (ciks and c not in ciks):
            continue
        f = rec.get("v21") if rec.get("v21") is not None else rec.get("v2")
        if isinstance(f, list):
            f = f[-1][1] if f else {}
        for end, val, filed in (f or {}).get(label) or []:
            if val is not None and val >= 0:
                by.setdefault(c, {})[end[:4]] = val
    out = {}
    for y in range(2011, 2027):
        a, b = str(y), str(y - 1)
        both = [v for v in by.values() if a in v and b in v]
        s0, s1 = sum(v[b] for v in both), sum(v[a] for v in both)
        if len(both) >= 3 and s0 > 0:
            out[a] = s1 / s0 - 1
    return out


def crossmarket_inputs(series: dict, px, D, sel) -> tuple:
    fredm = series.get("fred") or {}
    mon, day = series.get("monthly") or {}, series.get("daily") or {}
    targets = {}
    for tid, T in PR.TESTS.items():
        for tg in T["targets"]:
            daily = T.get("frequency") == "auction days"
            src = day if daily else mon
            key = f"{tid}:{tg}" if daily else tg
            if "-" in tg and all(s in src for s in tg.split("-")):
                a, b = tg.split("-")
                targets[key] = _diff(src[a], src[b])
            elif tg in src:
                targets[key] = src[tg]
    extra = {}
    au = sorted(series.get("auctions") or [], key=lambda r: r["date"])
    hist, sur = {}, {}
    for r in au:
        h = hist.setdefault(r["term"], [])
        if len(h) >= 6:
            sur.setdefault(r["date"], []).append(r["btc"] - statistics.mean(h[-6:]))
        h.append(r["btc"])
    extra["AUCTION_BTC"] = {d: statistics.mean(v) for d, v in sur.items()}
    targets["HIGHLEV-LOWLEV"] = leverage_spread(px, D, sel)
    extra["SEMI_CAPEX"] = annual_aggregate(D, PR.SEMI_SIC, label="capex")
    targets["SUPPLIER_REVENUE"] = annual_aggregate(D, PR.SEMI_SUPPLIER_SIC, label="revenue")
    extra["HYPERSCALER_CAPEX"] = annual_aggregate(D, ciks=list(PR.HYPERSCALER_CIKS), label="capex")
    targets["POWER_EQUIPMENT_REVENUE"] = annual_aggregate(D, PR.POWER_EQUIPMENT_SIC, label="revenue")
    return fredm, targets, extra


# --------------------------------------------------------------------------------------------- the run
def run(log=print) -> dict:
    t0 = time.time()
    chk = R.check()
    if not (chk["registered"] and chk["chain_ok"] and chk["code_matches_last_registration"] and chk["protocol_matches"]):
        raise SystemExit(f"registry check failed (register the protocol or an amendment first): {chk}")
    P, D = load_inputs()
    sel = selection(P, D)
    log(f"v2.1 universe for {len(sel)} months ({time.time() - t0:.0f}s)", flush=True)
    px = PN.Prices(P)
    full = {}
    for m in PR.HISTORY_MONTHS + [PR.SCAN_MONTH]:
        full[m] = scan_month(px, D, sel, m)["result"]
        log(f"scan {m}: {len(full[m]['anomalies'])} anomalies of {full[m]['usable']} usable companies {full[m]['counts']}", flush=True)
    trunc = truncation(P, D, sel, px, full, log)
    R.record("result", {"what": "truncation test of the anomaly scan", "all_identical": trunc["all_identical"],
                        "months": {m: v.get("identical") for m, v in trunc["months"].items()}})
    latest = full[PR.SCAN_MONTH]
    lp = scan_month(px, D, sel, PR.SCAN_MONTH)["panel"]
    watch = []
    for c, x in lp["companies"].items():           # the second-order screens' companies (C1, C7), all of them
        if (x.get("sic") or "") in set(PR.POWER_EQUIPMENT_SIC) | set(PR.SEMI_SUPPLIER_SIC) | set(PR.SEMI_SIC) or c in PR.HYPERSCALER_CIKS:
            m = x.get("metrics") or {}
            watch.append({"cik": c, "symbol": x.get("symbol"), "name": x.get("name"), "sic": x.get("sic"), "status": x.get("status"),
                          "fye": (x.get("fye") or [None])[0], "rev_growth": m.get("rev_growth"), "gross_margin": m.get("gross_margin"),
                          "capex_to_revenue": m.get("capex_to_revenue"), "ret12": m.get("ret12"),
                          "group": "hyperscaler" if c in PR.HYPERSCALER_CIKS else "power equipment" if x.get("sic") in PR.POWER_EQUIPMENT_SIC
                          else "semiconductors" if x.get("sic") in PR.SEMI_SIC else "semiconductor suppliers"})
    series = DA.load()
    fredm, targets, extra = crossmarket_inputs(series, px, D, sel)
    mkt = DT.market(fredm, PR.SCAN_MONTH)
    xm = XM.run_all(fredm, targets, extra)
    R.record("result", {"what": "cross-market tests", "classes": xm["classes"], "tests": xm["tests"],
                        "rows": [{k: r.get(k) for k in ("test", "target", "lag", "n", "slope", "ci", "p", "p_holm", "class")} for r in xm["rows"]]})
    log(f"cross-market: {xm['classes']}", flush=True)
    chains = CA.records(xm["by_test"], EVN.documented_links())
    sc = EVN.supply_chain(latest["anomalies"], lp)
    er = EVN.earnings_reactions(series.get("daily") or {})
    # ---- candidates
    known = R.ideas()
    overlap = _overlap_symbols()
    anoms = [dict(a, subject_type="company" if a.get("cik") else "industry",
                  discovery_check_at=(PN.cutoff_of(PR.SCAN_MONTH)[0] + timedelta(days=1)).isoformat()) for a in latest["anomalies"] + sc]
    for e in er["events"]:
        if e.get("anomaly"):
            anoms.append(_a15(e))
    for m in mkt:
        if m.get("fires"):
            anoms.append(_market(m))
    disc = now()
    nd = set(PR.NEW_DETECTOR_CAP["detectors"])
    month_ideas = [v for v in known.values() if v.get("formation_month") == PR.SCAN_MONTH and v.get("subject_type") != "family"]
    used = sum(1 for v in month_ideas if v.get("detector") not in nd)
    used_new = sum(1 for v in month_ideas if v.get("detector") in nd)
    gen = GN.candidates(anoms, disc, known, overlap, cap=PR.BUDGET["candidates_per_run"] - used,
                        new_cap=PR.NEW_DETECTOR_CAP["cap"] - used_new)
    dv = data_version()
    for c in gen["kept"]:
        c["data_version"] = dv                 # amendment 3: the exact input files behind the idea
    registered, dupes = [], []
    for c in gen["kept"]:
        c["idea_id"] = R.next_id(known)
        e, why = R.register_idea(c, known)
        (registered if e else dupes).append(c["idea_id"] if e else {"observation": c["observation"], "why": why})
    hist_counts = {d: {m: full[m]["counts"].get(d, 0) for m in full} for d in PR.DETECTORS}
    fam = GN.family_hypotheses({d: {m: n for m, n in v.items() if m != PR.SCAN_MONTH} for d, v in hist_counts.items()})
    for f in fam:
        idea = {"idea_id": None, "detector": f["detector"], "subject_type": "family", "subject_id": f"family-{f['detector']}",
                "newest_input_fiscal_year": PR.SCAN_MONTH, "observation": f"{f['occurrences']} point-in-time occurrences of "
                f"'{f['name']}' in the 8 history months", "definition": f["definition"], "proposed_test": f["proposed_test"],
                "constraints": f["constraints"], "status": f["status"], "status_why": f["why"],
                "owner": "BOT 3 (claude-3) for the test; BOT 1 supplies the occurrences", "recommendation": "none"}
        idea["idea_id"] = R.next_id(known, "F70")
        R.register_idea(idea, known)
    run_rec = R.record("run", {"what": "discovery run", "scan_month": PR.SCAN_MONTH, "registered": registered,
                               "parked": len(gen["parked"]), "refused": len(gen["refused"]), "duplicates": len(dupes)})
    write("scan.json", {"generated": disc, "protocol": PR.PROTOCOL_ID, "scan_month": PR.SCAN_MONTH, "data_version": dv,
                        "coverage_loaded": D.get("coverage") is not None,
                        "months": {m: {k: full[m][k] for k in ("counts", "companies", "usable", "status_counts", "blocked", "median_ret12")}
                                   for m in full},
                        "latest_anomalies": latest["anomalies"], "industry_stats": latest["industry_stats"],
                        "industry_valuation": latest["industry_valuation"], "market": mkt, "second_order_watch": watch, "supply_chain": sc,
                        "earnings_reactions": er, "not_measurable": PR.NOT_MEASURABLE, "truncation": trunc,
                        "seconds": round(time.time() - t0)})
    write("candidates.json", {"generated": disc, "registered": [c for c in gen["kept"] if c["idea_id"] in registered],
                              "parked": [{"observation": c["observation"], "detector": c["detector"], "score": c["priority"]["score"], "why": w}
                                         for c, w in gen["parked"]],
                              "refused": gen["refused"], "duplicates": dupes, "budget": PR.BUDGET, "run_entry": run_rec["seq"]})
    write("crossmarket.json", dict(xm, generated=disc, data_errors=series.get("errors"), data_generated=series.get("generated"),
                                   annual_inputs={k: extra.get(k) or targets.get(k) for k in ("SEMI_CAPEX", "SUPPLIER_REVENUE",
                                                                                               "HYPERSCALER_CAPEX", "POWER_EQUIPMENT_REVENUE")}))
    write("causal.json", {"generated": disc, "records": chains, "statuses": CA.STATUSES})
    write("families.json", {"generated": disc, "families": fam})
    log(f"registered {len(registered)} candidates, {len(gen['parked'])} parked by the budget, {len(gen['refused'])} refused, "
        f"{len(dupes)} duplicates ({time.time() - t0:.0f}s)", flush=True)
    return {"registered": registered, "truncation": trunc["all_identical"], "crossmarket": xm["classes"]}


def _overlap_symbols() -> set:
    out = set()
    p = ROOT / "state" / "learn" / "opportunities.jsonl"
    if p.exists():
        for line in p.read_text().splitlines()[-400:]:
            try:
                b = json.loads(line).get("body") or json.loads(line).get("data") or {}
            except ValueError:
                continue
            s = b.get("symbol") if isinstance(b, dict) else None
            if s:
                out.add(s)
    return out


def _a15(e: dict) -> dict:
    from tools.fb70 import evidence as EV
    ev = [EV.item("VERIFIED FINANCIAL FACT", f"{e['symbol']} revenue in the release", source=f"SEC 8-K item 2.02 {e['accession']}",
                  available_at=e["release_at"], value=e["revenue"]),
          EV.item("PUBLISHED FORECAST", f"{e['symbol']} own revenue guidance midpoint", source=f"SEC 8-K item 2.02 {e['guidance_from']}",
                  available_at=e["guidance_published_at"], value=e["guidance_mid"], event_at=e["release_at"]),
          EV.item("VERIFIED MARKET OBSERVATION", f"{e['symbol']} next-session return minus SPY", source="Alpaca SIP daily bars (derived)",
                  available_at=e["reaction_session"], value=e["relative"], same_day_ok=True)]
    return {"detector": "A15", "detector_name": PR.DETECTORS["A15"]["name"], "cik": None, "symbol": e["symbol"], "name": e["symbol"],
            "subject_type": "company", "industry_sic2": None, "month": e["reaction_session"][:7], "cutoff": e["reaction_session"],
            "observation": f"{e['symbol']} revenue {e['beat_vs_mid']:+.1%} vs its own guidance midpoint; next session {e['relative']:+.1%} vs SPY",
            "magnitude": abs(e["relative"]), "metrics": e, "evidence": ev, "alternatives": [
                {"kind": "guidance for the next quarter", "evidence": "the release's new guidance moves the price more than the quarter",
                 "test": "compare the new guidance with the prior trend"}], "identity": None,
            "discovery_check_at": (datetime.fromisoformat(e["reaction_session"]) + timedelta(days=1)).date().isoformat()}


def _market(m: dict) -> dict:
    from tools.fb70 import evidence as EV
    return {"detector": m["detector"], "detector_name": m["detector_name"], "cik": None, "symbol": None, "name": m["series_name"],
            "subject_type": "market", "industry_sic2": m["series"], "month": m["month"], "cutoff": m["month"],
            "observation": f"{m['series_name']} changed {m['change_bp']:+.0f} bp in {m['month']}: {m['z']:+.1f} standard deviations of the "
                           f"previous 60 months' changes", "magnitude": abs(m["z"]), "metrics": m,
            "evidence": [EV.item("VERIFIED MARKET OBSERVATION", f"{m['series']} month-end change", source=f"FRED {m['series']}",
                                 available_at=PN.cutoff_of(m["month"])[0].isoformat(), value=m["change_bp"], same_day_ok=True)],
            "alternatives": [], "identity": None,
            "discovery_check_at": (PN.cutoff_of(m["month"])[0] + timedelta(days=1)).isoformat()}
