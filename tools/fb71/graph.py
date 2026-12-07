"""
The cross-domain reasoning graph (Phase 10): every edge carries its evidence and an evidence level.

  MEASURED      computed from filings or market data, with the test, sample and period named
  DOCUMENTED    stated in a method or sector note that explains the mechanism (no number of FB71's own)
  ANECDOTE      a handful of cases: illustrates, proves nothing
  HYPOTHESISED  an FB71 hypothesis not yet tested; the edge names the hypothesis and its status
  REJECTED      a link the data did not support (kept, so the Brain does not assume it again)

An edge with no evidence is not written. Edges come from the registry's test results, PROJECT TITAN's observed
sensitivities, FB68 sector and method notes, BOT 1's consensus interface and FB71 investigations.

    python -m tools.fb71 graph
"""
from __future__ import annotations

import json
from pathlib import Path

from . import evidence as E
from . import qa
from .registry import Registry

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb71" / "graph.json"

NODES = {
    "interest rates": "macro", "10-year Treasury yield": "macro", "yield-curve regime": "macro", "credit spreads": "credit",
    "utilities": "sector", "real estate (REITs)": "sector", "banks": "sector", "insurers": "sector", "semiconductors": "sector", "energy producers": "sector",
    "duration of regulated cash flows": "valuation", "debt financing cost": "credit", "regulated returns (allowed return on rate base)": "industry structure",
    "utility capital spending": "capital allocation", "rate recovery (rate cases)": "industry structure", "utility leverage": "credit",
    "bank net interest income": "banking", "insurer investment income": "insurance",
    "cloud spenders' capital spending": "supply chains", "capex slowdown": "supply chains", "data-centre power demand": "industry structure",
    "accruals (earnings above cash)": "accounting", "next-year earnings change": "accounting", "restructuring charges": "restructuring",
    "margin recovery": "restructuring", "mean reversion": "statistical inference", "acquisition spending": "capital allocation",
    "return on assets": "business economics", "short-term debt share": "credit", "interest expense growth": "credit",
    "reported beat": "behavioural finance", "price reaction": "market psychology", "strong reported growth": "expectations", "multiple compression": "valuation",
    "oil price falls": "economic history", "energy capex": "capital allocation", "funding stress": "crises", "ticker and CIK identity": "data",
    "financing costs": "credit", "corporate investment": "capital allocation", "supplier revenue": "supply chains", "employment": "macro",
    "consumer spending": "macro", "technological innovation": "industry structure", "lower production costs": "industry structure",
    "wider access and demand": "business economics", "industry expansion": "industry structure", "profitability (same period)": "business economics",
    "profitability (the next period)": "business economics", "one-off items": "accounting",
}


def _res(reg, tid):
    r = [e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == tid]
    return r[-1] if r else None


def _edge(src, dst, relation, level, evidence, refs, sign=None, notes=""):
    return {"source": src, "target": dst, "relation": relation, "sign": sign, "level": level, "evidence": evidence, "refs": refs, "notes": notes}


def build() -> dict:
    reg = Registry()
    hs = reg.hypotheses()
    ed = []
    # --- interest rates and utilities (the worked example)
    rows = {(r["sector"], r["factor"]): r for r in (E.network().get("sensitivity") or {}).get("rows", [])}
    for sec, node, sign in (("Utilities", "utilities", "-"), ("Real Estate", "real estate (REITs)", "-"), ("Financials", "banks", "+")):
        r = rows.get((sec, "10-year yield"))
        if r:
            h = r["halves"]
            ed.append(_edge("10-year Treasury yield", node, "monthly sector-fund return sensitivity", "MEASURED",
                            [f"{x['window']}: beta {x['beta']:+.3f} (t {x['t']:+.1f}, {x['months']} months)" for x in h] + [f"stable in both windows: {r['kept']}"],
                            ["state/titan/network.json (PROJECT TITAN, sector proxy " + r["proxy"] + ")"], sign,
                            "a sensitivity of fund returns, not of company fundamentals; it changed between the two windows"))
    ed.append(_edge("10-year Treasury yield", "duration of regulated cash flows", "discounts long-dated, bond-like cash flows", "DOCUMENTED",
                    ["the utilities beta is negative and larger since 2013 (row above): consistent with bond-like valuation"],
                    ["[[A bond portfolio's loss from a rise in yields is about its duration times the change in yield]]", "[[Interest-rate changes reach every sector through a different channel]]"], "-"))
    t2 = _res(reg, "T2")
    u = (t2 or {}).get("result", {}).get("utilities", {})
    ed.append(_edge("interest rates", "debt financing cost", "short-term and maturing debt reprices first (T2)", "REJECTED",
                    [f"registered test T2: {t2['verdict']}; Spearman {t2['result']['spearman']:+.3f} over {t2['result']['n']} companies (fiscal 2021-2023)",
                     f"utilities only: Spearman {u.get('spearman', float('nan')):+.3f}, n {u.get('n')}, median interest growth {u.get('median_growth', 0):+.0%}"],
                    ["registry T2", "[[H71-0002 Short-term and maturing debt decides who pays for a rate rise first]]"], "+",
                    "the debt-maturity proxy did not rank who paid more; utility interest cost rose a median 42% anyway (new borrowing for capex)"))
    k6 = json.loads((ROOT / "state" / "fb71" / "investigations" / "INV71-0003.json").read_text())
    ed.append(_edge("regulated returns (allowed return on rate base)", "utility leverage", "stable regulated cash flows carry more debt", "MEASURED",
                    [x for x in k6["reasoning_chain"][5]["note"].split(" | ") if "debt / EBITDA" in x or "share above" in x],
                    ["INV71-0003", "[[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]", "[[Utilities sector research]]"], "+"))
    uc, uev = qa.f_utility_capex()
    ed.append(_edge("utility capital spending", "regulated returns (allowed return on rate base)", "capex grows the rate base on which the allowed return is earned", "MEASURED",
                    uc, ["state/fb71/panel.json.gz (10-K capex and depreciation)", "[[Utilities sector research]]"], "+",
                    "the capex growth is measured; the rate base and allowed ROE are in rate-case filings, NOT IN XBRL"))
    ed.append(_edge("utility capital spending", "debt financing cost", "capex funded with new debt raises interest cost regardless of repricing", "MEASURED",
                    [f"utilities' median interest-expense growth fiscal 2021-2023: {u.get('median_growth', 0):+.0%} (n {u.get('n')})"], ["registry T2 (utilities subset)"], "+"))
    ed.append(_edge("rate recovery (rate cases)", "debt financing cost", "regulators let higher costs into rates, with a lag", "DOCUMENTED",
                    ["no FB71 figure: rate-case outcomes are not in an allowed structured source"], ["[[Utilities sector research]]"], "-"))
    ed.append(_edge("utility leverage", "credit spreads", "high leverage is priced against regulated stability", "DOCUMENTED",
                    ["FB68 contradiction K6: an industrial threshold flags most utilities by construction"], ["INV71-0003", "[[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]"], "+"))
    rates = E.series("T10Y3M")
    if rates:
        lo = min((x for x in rates if x[1] is not None), key=lambda x: x[1])
        hi = max((x for x in rates if x[1] is not None), key=lambda x: x[1])
        ed.append(_edge("yield-curve regime", "interest rates", "sets the regime in which the other links are measured", "MEASURED",
                        [f"10-year minus 3-month spread from {lo[1]:+.2f} pp ({lo[0]}) to {hi[1]:+.2f} pp ({hi[0]}) in the stored series"],
                        ["state/macro.json (FRED T10Y3M)", "[[The yield curve inverted before each recession since 2000, and the date of a recession is known only months later]]"]))
    ed.append(_edge("data-centre power demand", "utility capital spending", "data centres need electricity; utilities build for it", "HYPOTHESISED",
                    uc[:2] + ["the link to data centres is not measured: utilities' 10-Ks do not tag capex by customer"], ["HQ3"], "+"))
    # --- rates and financials
    bn, _ = qa.f_bank_nii()
    ed.append(_edge("interest rates", "bank net interest income", "asset-sensitive banks earn less when rates fall", "MEASURED", bn,
                    ["data/fb68/sec (JPM, BAC 10-Ks)", "[[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]"], "+",
                    "two banks, one rate-cut episode (2020)"))
    ins, _ = qa.f_insurer_income()
    neg = sum(1 for x in ins if "-" in x.split("income ")[1][:2])
    ed.append(_edge("interest rates", "insurer investment income", "reinvestment at lower yields", "ANECDOTE", ins,
                    ["data/fb68/sec (PGR, TRV, CB 10-Ks)", "[[Insurers are analysed through underwriting results and reserves, not margins on revenue]]"], "+",
                    f"{neg} of {len(ins)} insurers fit the mechanism from 2019 to 2021: portfolio growth can outweigh lower yields"))
    # --- supply chains
    t4, t9 = _res(reg, "T4"), _res(reg, "T9")
    ed.append(_edge("cloud spenders' capital spending", "semiconductors", "one industry's capex is another's revenue (T4)", "MEASURED",
                    [f"registered test T4 ({t4['verdict']}): same-year correlation {t4['result']['same_year_corr']:.2f}, one-year lag {t4['result']['lag1_corr']:.2f}, {t4['result']['years']} years"],
                    ["registry T4", "INV71-0014", "INV71-0022 (correction)", f"[[{_hn(hs, 'H71-0003')}]]"], "+", "same-year only: no lead a strategy could use without dated capex plans"))
    ed.append(_edge("capex slowdown", "semiconductors", "supplier revenue falls in that year or the next (T9)", "ANECDOTE",
                    [f"registered test T9 ({t9['verdict']}): fell after {t9['result']['supplier_fell_after']} of {t9['result']['slowdown_years']} slowdowns; base rate {t9['result']['base_rate_any_two_year_window']:.0%}"],
                    ["registry T9", "INV71-0018", f"[[{_hn(hs, 'H71-0006')}]]"], "-", "four slowdowns: the rule is met, the sample is tiny and the base rate is high"))
    # --- accounting, restructuring, capital allocation
    t3, t8, t1, t7, t5 = (_res(reg, k) for k in ("T3", "T8", "T1", "T7", "T5"))
    ed.append(_edge("accruals (earnings above cash)", "next-year earnings change", "accruals reverse (T3, T8)", "MEASURED",
                    [f"T3: top accrual quintile {t3['result']['high_accrual_median_next_change']:+.2%} vs bottom {t3['result']['low_accrual_median_next_change']:+.2%} (median next-year change in net income / assets, {t3['result']['n']} company-years)",
                     f"T8: negative in {t8['result']['bands_negative']} of 3 return-on-assets bands"],
                    ["registry T3, T8", f"[[{_hn(hs, 'H71-0005')}]]", "[[Free cash flow can fall while revenue rises]]"], "-", "prior art: Sloan (1996)"))
    ed.append(_edge("restructuring charges", "margin recovery", "margins recover after the charge (T1)", "MEASURED",
                    [f"T1: median sector-relative change in underlying margin {t1['result']['median_excess_underlying_change']:+.1%} ({t1['result']['n']} cases)"], ["registry T1"], "+"))
    ed.append(_edge("mean reversion", "margin recovery", "a matched control with an equally low margin recovers as much (T7)", "MEASURED",
                    [f"T7: treated minus matched control {t7['result']['median_difference']:+.2%} over {t7['result']['pairs']} pairs; treated better in {t7['result']['share_treated_better']:.0%}"],
                    ["registry T7", f"[[{_hn(hs, 'H71-0001')}]]", "[[A recovery after a bad year is mostly mean reversion unless a matched control says otherwise]]"], "+",
                    "the restructuring link is no larger than mean reversion"))
    ed.append(_edge("acquisition spending", "return on assets", "heavy acquirers earn lower returns later (T5)", "REJECTED",
                    [f"T5 {t5['verdict']}: acquirers' median sector-relative change {t5['result']['acquirers_median_excess_roa_change']:+.2%} vs {t5['result']['rest_median_excess_roa_change']:+.2%} ({t5['result']['n_acquirers']} acquirer-years)"],
                    ["registry T5", f"[[{_hn(hs, 'H71-0004')}]]"], "-"))
    # --- expectations
    t6 = _res(reg, "T6")
    ed.append(_edge("strong reported growth", "multiple compression", "a price can fall when the multiple falls faster than earnings rise", "MEASURED",
                    [f"T6: {t6['result']['fell']} of {t6['result']['n']} companies with net income and cash flow up 15%+ fell over the year; fallers' median earnings-yield rank in sector {t6['result']['fallers_median_ey_pct_in_sector']} vs risers' {t6['result']['risers_median_ey_pct_in_sector']}"],
                    ["registry T6", f"[[{_hn(hs, 'H71-0007')}]]"], "+", "descriptive: no expectations data for these companies"))
    from datetime import datetime, timezone
    from . import handoff as HO
    cs = HO.intake_consensus(datetime.now(timezone.utc))["summary"]
    ed.append(_edge("reported beat", "price reaction", "a beat is not a rise", "ANECDOTE",
                    [f"{cs['beats_followed_by_loss_vs_spy']} of {cs['beats']} beats followed by a loss against SPY ({', '.join(cs['symbols'])}; {cs['point_in_time']} point-in-time estimate)"],
                    ["state/reality/consensus_*.json (BOT 1, FB57)", "INV71-0021", "[[An estimate quoted after the release is not what the market knew before it]]"], None))
    # --- history and crises
    from . import analogy as AN
    en = AN.energy_cycles()
    ed.append(_edge("oil price falls", "energy capex", "producers cut capex after a price fall", "MEASURED",
                    [f"{k}: capex {v['capex_change']:+.0%}, operating cash flow {v['ocf_change']:+.0%}, capex / operating cash flow after {v['capex_to_ocf_after']:.2f}" for k, v in en["comparison"].items()],
                    ["state/fb71/panel.json.gz", "[[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]"], "-", en["caveat"]))
    liq, _ = qa.f_liquidity()
    ed.append(_edge("credit spreads", "funding stress", "spread widening marks system-wide funding stress", "MEASURED", liq[:2],
                    ["state/titan/credit_history.json", "state/macro.json (NFCI)"], "+"))
    idn = json.loads((ROOT / "state" / "fb71" / "investigations" / "INV71-0024.json").read_text())
    ed.append(_edge("ticker and CIK identity", "return on assets", "a member with no filings under its CIK is silently missing from every test", "MEASURED",
                    idn["reasoning_chain"][5]["note"].split(" | "), ["INV71-0024", "[[A ticker is an identity only on a date]]"], None,
                    "a data link, not an economic one: it decides what every other edge can see"))
    # --- FB71.1: the registered causal chains, link by link, with their own evidence levels
    LV = {"SUPPORTED": "MEASURED", "WEAK": "MEASURED", "CONTRADICTED": "REJECTED", "NOT MEASURABLE": "DOCUMENTED"}
    from . import causal as CA
    for cid, ch in CA.CHAINS.items():
        r = _res(reg, cid)
        if not r:
            continue
        for L in ch["links"]:
            x = r["result"].get(L["id"], {})
            v = x.get("verdict", "NOT RUN")
            nums = "; ".join(f"{k} {x[k]}" for k in ("same_year_corr", "corr", "corr_without_2020", "spearman", "partial_given_revenue_growth", "partial_given_other_revenue_growth",
                                                    "change_2021_2024_pp", "B_leads_A_corr", "reverse_causality_flag") if k in x)
            ed.append(_edge(L["from"], L["to"], f"{L['id']}: {L['documented']}", LV.get(v, "DOCUMENTED"),
                            [f"registered chain {cid}, link {L['id']}: {v}" + (f" ({nums})" if nums else "") + (f"; P(supported) stated beforehand {L['p_supported']}" if L["p_supported"] is not None else "")],
                            [f"registry {cid}", "INV71-0038" if cid == "C1" else "INV71-0039"], None,
                            ("a measured association; " if v in ("SUPPORTED", "WEAK") else "") + ("WEAK: below the registered threshold" if v == "WEAK" else "")
                            + (" timing: the effect leads the cause (reverse causality or a common cause)" if x.get("reverse_causality_flag") else "")))
    x9 = _res(reg, "X9")
    if x9:
        ed.append(_edge("one-off items", "accruals (earnings above cash)", "gains and impairments move earnings away from cash without an accrual that reverses", "MEASURED",
                        [f"X9: {x9['result']['flagged_company_years']} of {x9['result']['n_full']} company-years carry one; the accrual effect without them {x9['result']['difference_without_one_offs']:+.4f} (with {x9['result']['full_difference']:+.4f})"],
                        ["registry X9", "INV71-0040", "INV71-0042"], "+"))
    nodes = sorted({e["source"] for e in ed} | {e["target"] for e in ed})
    missing = [n for n in nodes if n not in NODES]
    out = {"nodes": [{"id": n, "domain": NODES.get(n, "?")} for n in nodes], "edges": ed,
           "levels": {lv: sum(1 for e in ed if e["level"] == lv) for lv in ("MEASURED", "DOCUMENTED", "ANECDOTE", "HYPOTHESISED", "REJECTED")},
           "domains": sorted({NODES.get(n, "?") for n in nodes}), "unknown_nodes": missing,
           "rule": "no edge without evidence; every edge names its level and its sources"}
    OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    return {"nodes": len(nodes), "edges": len(ed), "levels": out["levels"], "domains": len(out["domains"]), "unknown_nodes": missing}


def _hn(hs, hid):
    from .notes import hyp_name
    return hyp_name(hs[hid])


def edges_for(node_or_ref: str, g: dict = None) -> list:
    g = g or json.loads(OUT.read_text())
    k = node_or_ref.lower()
    return [e for e in g["edges"] if k in (e["source"].lower(), e["target"].lower()) or any(k in r.lower() for r in e["refs"])]
