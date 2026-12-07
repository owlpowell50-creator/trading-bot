"""demos.py - the five demonstrations of Phase 12, from the run's own records, each re-checked by tools/fb70/independent.py
(separate code; data.sec.gov companyfacts and Alpaca daily bars instead of the bulk archive and FB40's monthly arrays).
None of them claims a profit: each ends with what would disprove it and where it was handed off."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from tools.fb70 import independent as IN

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb70"


def _j(name):
    p = STATE / name
    return json.loads(p.read_text()) if p.exists() else {}


def _pick(cands, dets, pred=lambda c: True):
    xs = [c for c in cands if c["detector"] in dets and pred(c)]
    return sorted(xs, key=lambda c: (-c["priority"]["score"], c["idea_id"]))[0] if xs else None


def _close(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(b))


def check_company(c: dict, labels: list, closes: dict = None) -> dict:
    """Every SEC input of a candidate re-read from data.sec.gov; the 12-month return from Alpaca daily bars."""
    cik = (c.get("company_or_market") or "").split("CIK ")[-1].rstrip(")")
    cf = IN.companyfacts(cik)
    rows = []
    for x in c["available_source_evidence"]:
        if x["class"] != "VERIFIED FINANCIAL FACT" or not x.get("end"):
            continue
        lab = x["claim"].split(" for the fiscal year")[0]
        if lab not in IN.CONCEPTS or lab not in labels:
            continue
        got = IN.first_filed(cf, lab, x["end"], c["cutoff"])
        rows.append({"input": x["claim"], "ours": x.get("value"), "independent": got.get("value"), "independent_accession": got.get("accession"),
                     "independent_concept": got.get("concept"), "pass": _close(got.get("value"), x.get("value"), 1e-6)})
    out = {"sec_checks": rows}
    r12 = (c.get("metrics") or {}).get("ret12")
    if closes is not None and c.get("symbol") in closes and r12 is not None:
        m = c["formation_month"]
        y, mo = int(m[:4]), int(m[5:])
        start = IN.month_end(f"{y - 1:04d}-{mo:02d}")
        ind = IN.period_return(closes[c["symbol"]], start, IN.month_end(m))
        out["price_check"] = {"ours_ret12": r12, "independent_ret12": None if ind is None else round(ind, 4),
                              "tolerance": "0.03 (FB40's monthly total-return index vs Alpaca daily adjusted closes)",
                              "pass": _close(ind, r12, 0.03) if ind is not None else None}
    out["pass"] = all(r["pass"] for r in rows) and bool(rows) and (out.get("price_check") or {}).get("pass") is not False
    return out


def run(log=print) -> dict:
    from tools.fb70 import protocol as PRm
    from tools.fb70 import registry as Rm
    # every active idea of the scan month (registry, latest status), not only this run's: a later run of the same month
    # registers nothing once the month's budget is used
    C = [v for v in Rm.ideas().values() if v.get("formation_month") == PRm.SCAN_MONTH and v.get("subject_type") == "company"
         and v.get("status") not in ("REJECTED", "SUPERSEDED") and v.get("priority")]
    S, X = _j("scan.json"), _j("crossmarket.json")
    from tools.fb70 import data as DA
    series = DA.load()
    syms = sorted({c["symbol"] for c in C if c.get("symbol")} | {"SPY", "NVDA", "COST", "V"})
    try:
        closes = IN.daily_closes(syms, "2015-06-01")
    except Exception as e:  # noqa: BLE001
        closes, err = None, str(e)
    else:
        err = None
    demos = []
    # 1. a company's fundamentals diverging from its stock price
    c = _pick(C, ["A01"]) or _pick(C, ["A09"], lambda c: (c.get("metrics") or {}).get("ret12") is not None)
    d = {"n": 1, "title": "A company's financial performance diverging from its stock price"}
    if c:
        d.update(_cand(c, "disproved if the next 10-K shows the acceleration was acquired or reverses (growth back below the prior "
                          "year's), or if, under BOT 3's registered test of A01 / A09 occurrences, the industry-relative return gap does "
                          "not close over 6-12 months more often than chance"))
        d["independent"] = check_company(c, ["revenue"], closes)
    else:
        d["status"] = "no A01 / A09 candidate registered in this run"
    demos.append(d)
    # 2. an industry change with possible second-order beneficiaries (C1, data centers)
    watch = S.get("second_order_watch") or []
    hyp = [w for w in watch if w["group"] == "hyperscaler"]
    pe = sorted([w for w in watch if w["group"] == "power equipment" and w.get("status") == "OK" and (w.get("rev_growth") or [None])[0] is not None],
                key=lambda w: -(w["rev_growth"][0]))
    x8 = [r for r in X.get("rows") or [] if r["test"] in ("X8", "X6")]
    agg = (X.get("annual_inputs") or {}).get("HYPERSCALER_CAPEX") or {}
    d = {"n": 2, "title": "An industry change with possible second-order beneficiaries (data-center investment, chain C1)",
         "original_data": {"hyperscaler_capex_growth_by_fiscal_year": agg, "hyperscalers_in_universe": hyp,
                           "power_equipment_companies_by_latest_revenue_growth": pe[:12]},
         "hypothesis": "hyperscaler capex growth is followed by revenue growth at power and electrical equipment makers (first order) and "
                       "at their suppliers and utilities (second order)", "tests": x8,
         "alternatives": ["grid replacement and electrification demand independent of data centers", "price inflation in equipment",
                          "a common economic cycle"],
         "disproved_if": "X8's lag-1 association is absent after the Holm adjustment AND the power-equipment revenue acceleration "
                         "appears equally in companies with no data-center exposure (segment disclosures, BOT 2)",
         "handoff": "causal record C1 (state/fb70/causal.json) and the A01 / A04 candidates of SIC 36xx to BOT 2"}
    chk = []
    for cik, name in __import__("tools.fb70.protocol", fromlist=["x"]).HYPERSCALER_CIKS.items():
        try:
            cf = IN.companyfacts(cik)
        except RuntimeError as e:
            chk.append({"company": name, "error": str(e)})
            continue
        vals = {}
        for y in range(2018, 2026):
            # fiscal years end on different dates: find the annual capex whose end falls in year y
            for node in IN.CONCEPTS["capex"]:
                obs = ((cf.get("facts") or {}).get("us-gaap", {}).get(node) or {}).get("units", {}).get("USD") or []
                ends = sorted({o["end"] for o in obs if str(o.get("form", "")).startswith("10-K") and o["end"][:4] == str(y)
                               and o.get("start") and 330 <= (IN.date.fromisoformat(o["end"]) - IN.date.fromisoformat(o["start"])).days <= 400})
                if ends:
                    v = IN.first_filed(cf, "capex", ends[-1], "9999-12-31")
                    if v:
                        vals[str(y)] = v["value"]
                    break
        chk.append({"company": name, "cik": cik, "capex_by_fiscal_year": vals})
    # the aggregate growth recomputed over the companies present both years
    ind = {}
    for y in range(2019, 2026):
        both = [c_["capex_by_fiscal_year"] for c_ in chk if str(y) in c_.get("capex_by_fiscal_year", {}) and str(y - 1) in c_.get("capex_by_fiscal_year", {})]
        if len(both) >= 3:
            ind[str(y)] = round(sum(v[str(y)] for v in both) / sum(v[str(y - 1)] for v in both) - 1, 4)
    d["independent"] = {"companies": chk, "aggregate_growth": ind,
                        "comparison": {y: {"ours": round(agg[y], 4) if y in agg else None, "independent": ind[y],
                                           "pass": _close(ind[y], agg.get(y), 0.02)} for y in ind},
                        "tolerance": "2% of the growth figure (the scan sums every hyperscaler present both years by FB40's fiscal-year key)"}
    d["independent"]["pass"] = all(v["pass"] for v in d["independent"]["comparison"].values()) and bool(ind)
    demos.append(d)
    # 3. a corporate financial deterioration warning
    c = _pick(C, ["A03"]) or _pick(C, ["A06", "A07"])
    d = {"n": 3, "title": "A corporate financial deterioration warning"}
    if c:
        d.update(_cand(c, "disproved if next year's operating cash flow catches up with earnings (accruals fall back) without a "
                          "restatement, impairment or guidance cut"))
        d["independent"] = check_company(c, ["net_income", "ocf", "assets", "shares_wad", "revenue"], closes)
    else:
        d["status"] = "no A03 / A06 / A07 candidate registered in this run"
    demos.append(d)
    # 4. an interest-rate-related market relationship
    rows = [r for r in X.get("rows") or [] if r["test"] in ("X1", "X2", "X7")]
    d = {"n": 4, "title": "An interest-rate-related market relationship (X1 real yields, X2 financing costs, X7 credit spreads)",
         "original_data": rows, "hypothesis": "rising real yields lower long-duration equities' relative return; rising Baa yields and "
         "wider spreads hurt capital-intensive and levered companies",
         "alternatives": ["risk appetite moving yields and equities together", "earnings revisions in the same months",
                          "sector composition changes in the ETFs"],
         "disproved_if": "the association is absent (CI includes zero after Holm), reverses across regimes, or disappears when the "
                         "months of the 2022 rate shock are removed (BOT 3 robustness)",
         "handoff": "causal records C2, C3 to BOT 2; the regime splits to BOT 3"}
    ind = []
    fred = series.get("fred") or {}
    mon = series.get("monthly") or {}
    for r in [r for r in rows if r["test"] == "X1" and r.get("slope") is not None]:
        dr = fred.get("DFII10") or {}
        ks = sorted(dr)
        x_ = {ks[i]: (dr[ks[i]] - dr[ks[i - 1]]) * 100 for i in range(1, len(ks))}
        a, b = r["target"].split("-")
        tg = {m: mon[a][m] - mon[b][m] for m in mon.get(a, {}) if m in mon.get(b, {})}
        tk = sorted(tg)
        xs, ys = [], []
        for m in sorted(x_):
            if m in tg:
                i = tk.index(m) + r["lag"]
                if i < len(tk):
                    xs.append(x_[m])
                    ys.append(tg[tk[i]])
        s_ = IN.slope(xs, ys) if len(xs) > 2 else None
        ind.append({"target": r["target"], "lag": r["lag"], "ours": r["slope"], "independent": None if s_ is None else round(s_, 6),
                    "n_ours": r["n"], "n_independent": len(xs), "pass": _close(s_, r["slope"], 1e-4) and len(xs) == r["n"]})
    d["independent"] = {"slopes": ind, "pass": bool(ind) and all(z["pass"] for z in ind)}
    demos.append(d)
    # 5. an earnings-event anomaly
    er = (S.get("earnings_reactions") or {}).get("events") or []
    d = {"n": 5, "title": "An earnings-event anomaly (revenue vs the company's own prior guidance, next-session reaction)",
         "original_data": er, "coverage": (S.get("earnings_reactions") or {}).get("coverage"),
         "hypothesis": "a release that meets the company's own guidance but is sold off is either about the NEXT quarter's guidance or "
                       "a mispricing that reverts",
         "alternatives": ["the new guidance disappointed", "market-wide moves the same session", "options positioning"],
         "disproved_if": "the next guidance explains the move (guide below the prior trend) or the relative return does not revert",
         "handoff": "A15 candidates (if any fired) to BOT 2; the event list to BOT 3"}
    ind = []
    for e in er:
        if closes is None or e.get("relative") is None or e["symbol"] not in closes:
            continue
        cs, sp = closes[e["symbol"]], closes.get("SPY") or {}
        ds = sorted(cs)
        k = ds.index(e["reaction_session"]) if e["reaction_session"] in cs else None
        if k is None or k == 0 or e["reaction_session"] not in sp:
            continue
        p0 = ds[k - 1]
        rel = (cs[ds[k]] / cs[p0] - 1) - (sp[ds[k]] / sp[p0] - 1)
        g = json.loads((ROOT / "state" / "reality" / f"earnings_{e['symbol']}.json").read_text())
        rels = {r_["accession"]: r_ for r_ in g["releases"]}
        beat = rels[e["accession"]]["revenue"] / rels[e["guidance_from"]]["guidance"]["mid"] - 1
        ind.append({"symbol": e["symbol"], "session": e["reaction_session"], "ours_relative": e["relative"], "independent_relative": round(rel, 4),
                    "ours_beat": e["beat_vs_mid"], "independent_beat": round(beat, 4),
                    "pass": _close(rel, e["relative"], 1e-3) and _close(beat, e["beat_vs_mid"], 1e-3)})
    d["independent"] = {"events": ind, "pass": bool(ind) and all(z["pass"] for z in ind)}
    demos.append(d)
    out = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "price_source_error": err, "demos": demos,
           "summary": {f"demo {x['n']}": (x.get("independent") or {}).get("pass") for x in demos}}
    (STATE / "demos.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    from tools.fb70 import registry as R
    R.record("result", {"what": "demonstrations re-checked by independent code", "summary": out["summary"]})
    log(json.dumps(out["summary"]), flush=True)
    return out


def _cand(c: dict, disproved: str) -> dict:
    return {"idea_id": c["idea_id"], "company": c["company_or_market"], "detector": f"{c['detector']} {c['detector_name']}",
            "original_data": {"observation": c["observation"], "metrics": c.get("metrics"), "fiscal_years": (c.get("source_freshness") or {}).get("fiscal_years")},
            "source_evidence": [x for x in c["available_source_evidence"] if x["class"] in ("VERIFIED FINANCIAL FACT", "VERIFIED MARKET OBSERVATION")],
            "hypothesis": c["hypothesized_explanation"], "mechanism": c["economic_mechanism"], "alternatives": c["reasons_the_hypothesis_could_be_wrong"],
            "disproved_if": disproved, "handoff": f"{c['idea_id']} ({c['status']}) in state/fb70/registry.jsonl and state/fb70/handoff.json",
            "priority": c["priority"]}
