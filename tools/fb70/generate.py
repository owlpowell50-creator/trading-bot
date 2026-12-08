"""generate.py - anomalies -> structured research candidates (Phase 5). The explanation, mechanism and reasons for a
mispricing are HYPOTHESES (evidence class CAUSAL HYPOTHESIS); the observation and its inputs are verified facts. A
candidate never carries a buy or sell recommendation."""
from __future__ import annotations

from tools.fb70 import causal as CA
from tools.fb70 import evidence as EV
from tools.fb70 import prioritize as PZ
from tools.fb70 import protocol as PR

T = {
    "A01": {"explanation": "the market may be extrapolating last year's slower growth, or doubts the acceleration lasts",
            "mechanism": "accelerating sales raise expected cash flows if margins hold; prices anchored on the old growth rate adjust slowly",
            "misprice": "analysts and investors update slowly after a regime change in growth; small and unloved stocks get less coverage",
            "wrong": ["the acceleration came from an acquisition, a price increase or a one-off contract",
                      "margins fell: growth is not profitable", "the market already knows next year's growth will slow (guidance)"],
            "data": ["quarterly revenue (10-Q) to see the trend inside the year", "segment and organic growth",
                     "subsequent 3-, 6- and 12-month returns of earlier A01 cases (BOT 3)"],
            "horizon": "3-12 months", "chains": ["C1", "C7"]},
    "A02": {"explanation": "cash conversion improved (working capital released, lower capex) beyond what earnings show",
            "mechanism": "valuation on earnings misses cash returned or available; free cash flow funds buybacks or debt reduction",
            "misprice": "screens and headlines use earnings; cash-flow improvement surfaces later",
            "wrong": ["a one-off working-capital release that reverses", "capex cut that harms future growth",
                      "timing of tax or customer payments"],
            "data": ["working-capital lines (not in the extract)", "capex plans in the 10-K", "next year's cash flow"],
            "horizon": "6-12 months", "chains": []},
    "A03": {"explanation": "earnings are running ahead of cash: possibly aggressive revenue recognition or capitalisation",
            "mechanism": "high accruals tend to reverse; earnings not backed by cash are less persistent (Sloan, 1996)",
            "misprice": "investors fixate on reported earnings and underweight their cash backing",
            "wrong": ["growth that genuinely ties up working capital", "a timing difference around the fiscal year end",
                      "acquisitions changing the balance sheet"],
            "data": ["receivables and inventory (not in the extract)", "auditor and restatement history", "next year's cash flow"],
            "horizon": "6-18 months", "chains": []},
    "A04": {"explanation": "the company is investing heavily: a growth bet, a capacity build-out or an industry investment cycle",
            "mechanism": "capex raises capacity before revenue; suppliers' orders rise first; returns depend on demand when capacity arrives",
            "misprice": "markets may extrapolate the build-out (suppliers) or punish the spending (the spender) without regard to returns",
            "wrong": ["maintenance catch-up, not growth", "a single large project", "capex funded by a customer"],
            "data": ["capex guidance", "the suppliers' revenue next year (C1, C7)", "industry-wide capex (A04 across peers)"],
            "horizon": "1-3 years", "chains": ["C1", "C7"]},
    "A05": {"explanation": "the balance sheet is getting safer but the market has not re-rated the equity",
            "mechanism": "lower leverage reduces default risk and the cost of capital; equity value should rise if the business is stable",
            "misprice": "deleveraging is slow news; investors may still price the old risk",
            "wrong": ["liabilities fell because the business shrank", "an asset sale that removed earnings too",
                      "total liabilities include operating items (the extract has no debt concept)"],
            "data": ["debt and maturities (not in the extract)", "credit ratings and spreads", "interest coverage"],
            "horizon": "6-18 months", "chains": ["C3"]},
    "A06": {"explanation": "the company is issuing equity: funding losses, paying for an acquisition or paying staff in stock",
            "mechanism": "dilution transfers value from existing holders unless the cash earns more than its cost",
            "misprice": "per-share effects are easy to miss when headline growth is strong",
            "wrong": ["shares issued for an acquisition that adds more earnings", "a convertible conversion that removed debt",
                      "a split the factor did not capture"],
            "data": ["the 8-K and S-3 behind the issuance", "use of proceeds", "stock-based compensation"],
            "horizon": "6-12 months", "chains": ["C2"]},
    "A07": {"explanation": "pricing power, cost shifts or mix changed the economics of the business",
            "mechanism": "a margin change that persists changes the earnings base; one that reverses does not",
            "misprice": "investors may treat a structural change as temporary (or the reverse)",
            "wrong": ["one-off charges or gains", "a change in cost classification", "commodity input swings (C4)"],
            "data": ["segment margins", "management's explanation in the 10-K", "peers' margins the same year"],
            "horizon": "3-12 months", "chains": ["C4"]},
    "A09": {"explanation": "the company's results and its share price have moved apart from its industry",
            "mechanism": "if the results persist, relative price should follow; if the price is right, the market expects the results to reverse",
            "misprice": "industry-level flows move all members; a company's own news may be drowned out",
            "wrong": ["the market prices a known future problem (litigation, a lost customer)", "a different business mix than the SIC code says",
                      "the growth was acquired"],
            "data": ["news and filings for the period (8-Ks)", "analyst revisions", "peer comparison on segments"],
            "horizon": "3-12 months", "chains": []},
    "A17": {"explanation": "a whole industry got cheaper while its growth held: a sector-wide de-rating",
            "mechanism": "rates, regulation, or fear of a cycle peak can compress multiples before earnings change",
            "misprice": "sector flows and narratives move multiples more than fundamentals in the short run",
            "wrong": ["the market correctly anticipates an earnings downturn", "the peer set changed", "rate-driven (C2), not industry-specific"],
            "data": ["forward estimates (not authorized)", "industry news", "the same test on a fixed set of companies"],
            "horizon": "6-24 months", "chains": ["C2", "C3"]},
    "A18": {"explanation": "the business model may be changing (a mix shift towards services, software, or a new product line)",
            "mechanism": "a different mix has different growth, margins and capital needs; valuation should follow the new mix",
            "misprice": "investors keep valuing the company as its old business",
            "wrong": ["an accounting reclassification", "a divestiture", "commodity prices moving gross margin"],
            "data": ["segment disclosures", "management's description of the business", "revenue concept changes (FB69.1)"],
            "horizon": "1-3 years", "chains": []},
}
T.update({
    "A08": {"explanation": "cash is being tied up in receivables or inventory faster than sales grow: customers paying slower, "
                           "stock building, or revenue pulled forward",
            "mechanism": "working capital that rises without sales growth consumes cash and often precedes write-downs or a "
                         "slowdown (channel stuffing, obsolete inventory)",
            "misprice": "earnings show the sale; only the balance sheet shows the cash not collected",
            "wrong": ["a deliberate inventory build before a launch or a supply risk", "a large customer's payment timing at the "
                      "year end", "an acquisition adding receivables"],
            "data": ["quarterly receivables and inventory (10-Q)", "allowance for doubtful accounts", "next year's cash flow"],
            "horizon": "3-12 months", "chains": []},
    "A19": {"explanation": "a large share of debt falls due soon: refinancing at today's rates, or not at all",
            "mechanism": "refinancing at higher rates cuts earnings; failing to refinance forces asset sales or dilution",
            "misprice": "maturities sit in a footnote; prices react when the refinancing is announced",
            "wrong": ["a revolving facility already committed", "cash on hand covers the maturities", "the debt was refinanced after the year end"],
            "data": ["cash and committed facilities", "8-Ks on new notes after the fiscal year", "credit spreads (C3)"],
            "horizon": "0-24 months", "chains": ["C3"]},
    "A20": {"explanation": "free cash flow is positive only because a large expense is paid in stock",
            "mechanism": "stock compensation is a real cost paid by dilution; cash-based valuations overstate owners' cash",
            "misprice": "free cash flow screens add back stock compensation",
            "wrong": ["stock compensation inflated by a one-off grant (an IPO)", "buybacks offset the dilution (see A21)"],
            "data": ["diluted share count trend", "grant schedules (proxy statement)", "free cash flow after stock compensation"],
            "horizon": "6-24 months", "chains": []},
    "A21": {"explanation": "cash spent on buybacks is not shrinking the share count: it absorbs stock compensation",
            "mechanism": "repurchases that only offset issuance return no capital to owners; per-share value does not rise",
            "misprice": "buyback headlines read as capital returns",
            "wrong": ["shares issued for an acquisition in the same year", "buybacks late in the year (the weighted average lags)",
                      "a convertible settled in shares"],
            "data": ["shares outstanding at both year ends (cover pages)", "stock compensation", "acquisition share issuance"],
            "horizon": "6-24 months", "chains": []},
})
FAMILY_TESTS = {
    "A01": "relative return over 3, 6 and 12 months after formation vs the company's industry, by formation month",
    "A02": "relative return and next-year free cash flow persistence",
    "A03": "relative return and next-year accrual reversal (the Sloan accrual anomaly on point-in-time data)",
    "A04": "relative return of the spender and next-year revenue of its documented suppliers",
    "A05": "relative return and next-year change in credit spread where available",
    "A06": "relative return after dilution (the net issuance anomaly)",
    "A07": "persistence of the margin change in the next annual report",
    "A09": "convergence of the return gap to the industry over 6-12 months",
    "A17": "industry relative return after compression with stable growth",
    "A18": "persistence of the new margin level",
}


def candidate(a: dict, idea_id: str, discovered_at: str) -> dict:
    det = a["detector"]
    t = T.get(det, {})
    company = a.get("subject_type", "company" if a.get("cik") else "industry")
    hyp = [EV.item("CAUSAL HYPOTHESIS", t.get("explanation", "")), EV.item("CAUSAL HYPOTHESIS", t.get("mechanism", ""))]
    ev = list(a.get("evidence") or []) + hyp
    fy = max([x.get("end") for x in a.get("evidence") or [] if x.get("end")] or [None]) if a.get("evidence") else None
    newest_filed = max([x.get("available_at") for x in a.get("evidence") or [] if x["class"] == "VERIFIED FINANCIAL FACT" and x.get("available_at")] or [None])
    chk = EV.check(a.get("evidence") or [], a.get("discovery_check_at") or discovered_at)
    return {"idea_id": idea_id, "discovery_timestamp": discovered_at, "formation_month": a["month"], "cutoff": a["cutoff"],
            "detector": det, "detector_name": a.get("detector_name"), "subject_type": company,
            "subject_id": a.get("cik") or a.get("industry_sic2"), "company_or_market": (f"{a.get('name')} ({a.get('symbol')}, CIK {a.get('cik')})"
                                                                                      if a.get("cik") else a.get("name")),
            "symbol": a.get("symbol"), "observation": a["observation"], "magnitude": a.get("magnitude"),
            "threshold_ratio": a.get("threshold_ratio"),
            "available_source_evidence": ev, "evidence_check": chk,
            "hypothesized_explanation": t.get("explanation"), "economic_mechanism": t.get("mechanism"),
            "why_the_market_might_misprice_it": t.get("misprice"),
            "reasons_the_hypothesis_could_be_wrong": t.get("wrong", []) + [f"{x['kind']}: {x['evidence']} (test: {x['test']})"
                                                                            for x in a.get("alternatives") or []],
            "alternatives": a.get("alternatives") or [],
            "historical_data_required": t.get("data", []), "expected_time_horizon": t.get("horizon"),
            "potential_strategy_family": PR.DETECTORS[det]["family"],
            "source_freshness": {"newest_annual_report_filed": newest_filed, "fiscal_years": a.get("fiscal_years"),
                                 "prices_through": a["month"]},
            "point_in_time_eligibility": {"ok": chk["ok"], "rule": "every financial fact filed before the cutoff (month end - 1 day), "
                                          "prices through the formation month, shell values removed (FB69.1 v2.1)",
                                          "refused": chk["refused"]},
            "newest_input_fiscal_year": fy, "causal_links": t.get("chains", []), "identity": a.get("identity"),
            "metrics": a.get("metrics"), "owner": "BOT 1 (claude-1) until handed to BOT 2", "recommendation": "none: a research question, not a signal"}


def candidates(anoms: list, discovered_at: str, known: dict, overlap_symbols: set, cap: int = None, new_cap: int = None) -> dict:
    causal_ids = {c["id"] for c in CA.CHAINS}
    out, refused = [], []
    for k, a in enumerate(anoms):
        thr = _threshold_ratio(a)
        a = dict(a, threshold_ratio=thr)
        c = candidate(a, f"tmp-{k}", discovered_at)
        if not c["evidence_check"]["ok"]:
            refused.append({"anomaly": a["observation"], "why": c["evidence_check"]["refused"]})
            continue
        comp = PZ.components(c, known, overlap_symbols, causal_ids)
        st, why = PZ.route(c, comp)
        c["priority"] = {"components": comp, "score": PZ.score(comp), "rule": PR.PRIORITY_RULE, "weights": PR.PRIORITY_WEIGHTS}
        c["status"], c["status_why"] = st, why
        out.append(c)
    kept, parked = PZ.apply_budget_split(out, cap, new_cap)
    return {"kept": kept, "parked": parked, "refused": refused}


def _threshold_ratio(a: dict) -> float:
    D = PR.DETECTORS[a["detector"]]
    m = a.get("magnitude") or 0
    base = {"A01": D.get("accel_min"), "A02": D.get("gap_min"), "A03": D.get("rise_min"), "A04": D.get("ratio_min"),
            "A05": D.get("drop_min"), "A06": D.get("growth_min"), "A07": 1.0, "A09": D.get("growth_gap", 0) + D.get("ret_gap", 0),
            "A17": D.get("ey_rise_min"), "A18": 1.0}.get(a["detector"]) or 1.0
    return round(abs(m) / base, 3) if base else 1.0


def family_hypotheses(history: dict) -> list:
    """One testable hypothesis per detector for BOT 3: does the anomaly, as defined and registered, precede anything?
    BOT 1 supplies the definition and the point-in-time occurrences; BOT 3 owns the test and its returns."""
    out = []
    for det, test in FAMILY_TESTS.items():
        occ = [(m, n) for m, n in sorted((history.get(det) or {}).items())]
        total = sum(n for _, n in occ)
        out.append({"detector": det, "name": PR.DETECTORS[det]["name"], "definition": PR.DETECTORS[det]["rule"],
                    "occurrences_by_month": dict(occ), "occurrences": total, "proposed_test": test,
                    "data_in_hand": "FB69.1 v2.1 values (shell-free, first filed), FB40 monthly bars and universe; the scan "
                                    "reproduces each month from the data as known then (truncation test)",
                    "constraints": ["formation months 2017-2026 outside FB64's reserved cohort C dates (BOT 3 holds them)",
                                    "register the test before computing returns", "industry-relative returns; 20 bp costs as FB40"],
                    "status": "READY FOR BOT 3" if total >= 30 else "GATHER EVIDENCE",
                    "why": "enough point-in-time occurrences to test" if total >= 30 else f"only {total} occurrences in the scanned months"})
    return out
