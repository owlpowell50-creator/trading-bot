"""
Formal strategy-research proposals for BOT 3 (FB71.1): FB71's strongest conclusions written as tests BOT 3 can run.
A proposal is a request for a test, never an approval, a recommendation or a claim that a return exists. BOT 3 owns
validation; the owner decides anything beyond research.

Every number below is computed from FB71's registry and panel when the proposal is written.

    python -m tools.fb71 proposals
"""
from __future__ import annotations

import json
from pathlib import Path
from statistics import median

from . import challenge as CH
from .registry import Registry

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb71" / "proposals"


def _res(reg, k):
    r = [e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == k]
    return r[-1] if r else None


def quintile_turnover():
    """How many top- and bottom-quintile names stay in their quintile the next year (annual rebalancing turnover)."""
    rows = CH._accrual_rows()
    by = {}
    for r in rows:
        by.setdefault(r["year"], []).append(r)
    q = {}
    for y, rs in by.items():
        rs = sorted(rs, key=lambda r: r["acc"])
        k = len(rs) // 5
        q[y] = ({r["cik"] for r in rs[:k]}, {r["cik"] for r in rs[-k:]})
    stay_b, stay_t = [], []
    for y in sorted(q):
        if y + 1 in q:
            b0, t0 = q[y]
            b1, t1 = q[y + 1]
            if b0 and t0:
                stay_b.append(len(b0 & b1) / len(b0))
                stay_t.append(len(t0 & t1) / len(t0))
    return {"bottom_quintile_stays": round(median(stay_b), 3), "top_quintile_stays": round(median(stay_t), 3), "years": len(stay_b)}


def p1(reg):
    h = reg.hypotheses()["H71-0005"]
    t3, t8 = _res(reg, "T3"), _res(reg, "T8")
    ch = {k: _res(reg, k) for k in ("X1", "X2", "X3", "X4", "X5", "X9")}
    to = quintile_turnover()
    cal = json.loads((ROOT / "state" / "fb71" / "calibration.json").read_text())["out_of_time"]["accruals -> next-year earnings fall"]
    turnover = 1 - (to["bottom_quintile_stays"] + to["top_quintile_stays"]) / 2
    return {
        "id": "P71-01", "hypothesis": "H71-0005", "status_in_fb71": h["status"], "fb71_evidence_support": h["confidence"],
        "title": "Accrual reversal: companies whose earnings run furthest ahead of operating cash flow, tested for later returns",
        "economic_mechanism": h["economic_mechanism"],
        "relevant_market": "US large caps: S&P 500 non-financial companies with assets of at least $1bn, on a point-in-time membership list (BOT 1's FB69.1 universe or BOT 3's), not today's members",
        "testable_prediction": "a portfolio of the lowest accrual quintile beats the highest accrual quintile, sector-neutral, over the 12 months after the 10-K is filed; "
                               "the fundamental premise (weaker next-year earnings for high accruals) is already measured, the return is not",
        "signal": "accruals = (net income - operating cash flow) / total assets, from the first-filed 10-K, dated by the filing's EDGAR acceptance time; quintiles within sector and year",
        "required_data": ["first-filed 10-K values (FB69.1 / FB71 panel)", "EDGAR acceptance times", "point-in-time index membership (BOT 1)",
                          "total-return prices for the 12 months after each filing (BOT 3's data)", "borrow availability and cost for the short side (NOT in any allowed source)"],
        "investment_horizon": "12 months from the filing; annual rebalancing",
        "fundamental_evidence": {
            "T3": f"top quintile {t3['result']['high_accrual_median_next_change']:+.2%} vs bottom {t3['result']['low_accrual_median_next_change']:+.2%} median next-year change in net income / assets ({t3['result']['n']} company-years)",
            "T8": f"negative within {t8['result']['bands_negative']} of 3 return-on-assets bands (not just profit mean reversion)",
            "X1 time": f"negative in both halves: {ch['X1']['result']['2011_2016']['difference']:+.4f} (2011-16), {ch['X1']['result']['2017_2024']['difference']:+.4f} (2017-24)",
            "X2 placebo": f"actual {ch['X2']['result']['actual_difference']:+.4f} vs shuffled 5th percentile {ch['X2']['result']['placebo_5th_percentile']:+.4f}",
            "X3 investment": f"negative in all three asset-growth terciles; correlation of accruals with asset growth {ch['X3']['result']['corr_accruals_asset_growth']:+.3f}",
            "X4 sector": f"pooled sector-neutral {ch['X4']['result']['pooled_difference']:+.4f}; negative in {ch['X4']['result']['sectors_negative']} of {ch['X4']['result']['sectors_tested']} sectors",
            "X5 definition": f"average-asset scaling {ch['X5']['result']['difference']:+.4f}",
            "X9 one-offs": f"{ch['X9']['result']['difference_without_one_offs']:+.4f} without the {ch['X9']['result']['flagged_company_years']} company-years carrying a one-off item",
            "company-level skill": f"quintile probabilities fitted on 2011-2016 predicted 2018-2023 earnings falls with Brier {cal['brier_model']} vs {cal['brier_base_rate']} for the base rate (skill {cal['skill_vs_base_rate']:+.1%}): real but small per company"},
        "alternative_explanations": h["alternative_explanations"] + ["one-off gains inflate accruals and fall away mechanically (X9 says this is not the whole effect)",
                                                                       "the price may already reflect the reversal (published in 1996)"],
        "falsification": "no sector-neutral return difference after costs on a point-in-time universe in a pre-registered look at data FB71 never used; or a difference explained by "
                         "value, investment, profitability and momentum exposures (BOT 3's FB72 found such exposures dominated its related ideas)",
        "expected_limitations": ["the price effect is untested by FB71", "the company-level signal is weak (skill a few per cent over the base rate), so it needs many names",
                                 "fundamentals come from today's S&P 500 members (survivorship) until BOT 3 re-runs them point in time",
                                 "results may differ after 2024 (the test window ends there)"],
        "transaction_costs": {"annual_turnover_estimate": f"about {turnover:.0%} of each quintile changes every year (median share staying: bottom {to['bottom_quintile_stays']:.0%}, top {to['top_quintile_stays']:.0%}, {to['years']} years)",
                              "costs_to_model": "bot/reality/execution.py's defaults for large caps (half spread 1 bp, slippage 1 bp) as a floor; short borrow costs are not in any allowed source",
                              "rough_floor": f"about {turnover * 2 * 2 * 2:.1f} bp a year for a long-short pair at the floor costs (two sides, both legs, {turnover:.0%} turnover): small in absolute terms; whether a return spread exists that clears it, borrow costs and crowding is BOT 3's test"},
        "risk_considerations": ["factor exposure: control for value, investment, profitability and momentum (FB72's lesson: an avoid list is a factor bet)",
                                "sector concentration: test sector-neutral (X4 shows the effect inside sectors)",
                                "short-side risk: squeezes and borrow recalls in high-accrual names; a long-only tilt avoids it",
                                "crowding: a published anomaly can be traded away; compare the earlier and later halves of the evaluation period"],
        "fb72_context": "BOT 3's FB72 found a neighbouring signal, cash conversion with a weak price (H72-01, H72-14), INCONCLUSIVE in development and evaluation; FB71 keeps "
                        "that verdict as it is (its review, INV71-0044, re-derived the development gate and the evaluation t)",
        "bot3_result": _bot3(reg),
        "probability_stated": "none before BOT 3's test: FB71 handed H71-0005 over with qualitative confidence only, so its most consequential outcome cannot be scored "
                              "(lesson fb71:handoff:no-return-probability). For a new version on data neither bot has used FB71 states P(long-short t >= 2) = 0.10 "
                              "(forward journal P71-H5-CONFIRM)",
        "owner": "BOT 3 (claude-3) tests; the owner decides anything beyond research",
        "not_claimed": "no return, edge or tradability claim",
    }


def p2(reg):
    x9 = _res(reg, "X9")
    return {
        "id": "P71-02", "hypothesis": "refinement of BOT 3's H72-01 (cash conversion with a weak price) and any earnings-versus-cash signal",
        "title": "Separate one-off items from cash conversion before measuring it",
        "economic_mechanism": "a gain on a sale, an impairment or discontinued operations moves net income away from operating cash flow for one year without any accrual that will "
                              "reverse; mixed into a cash-conversion signal it adds companies whose 'conversion' is an accounting event",
        "relevant_market": "the universe of the signal it refines (BOT 3's FB40 universe for H72-01)",
        "testable_prediction": "the cash-conversion signal computed without company-years carrying a one-off item has a higher information ratio in development than the unadjusted signal",
        "signal": "one-off item = operating income minus (gross profit - SG&A - R&D), or net income minus (pre-tax income - tax), when it is at least 2% of assets by itself and against the "
                  "company's median of the three previous years (tools/fb71/evidence.abnormal_oneoff); registered challenge X9 used the plain version",
        "required_data": ["gross profit, SG&A, R&D, operating income, pre-tax income, income tax, net income, assets (10-K XBRL; FB71 panel)"],
        "investment_horizon": "the horizon of the refined signal",
        "fundamental_evidence": {"X9": f"{x9['result']['flagged_company_years']} of {x9['result']['n_full']} company-years carry a one-off item; they are "
                                       f"{x9['result']['share_of_top_quintile_flagged']:.0%} of the top accrual quintile and {x9['result']['share_of_bottom_quintile_flagged']:.0%} of the bottom",
                                 "cases": "BOT 1's FD-70 KEEP ideas SOLV and EW were both one-off items (INV71-0041, INV71-0042); EW's and ILMN's margin changes too (INV71-0043)"},
        "alternative_explanations": ["one-off items may themselves carry information (a gain on sale funds buybacks), so removing them could remove signal"],
        "falsification": "no improvement, or a worse information ratio, in BOT 3's development sample; the evaluation sample stays untouched until the refinement is frozen",
        "expected_limitations": [f"{x9['result']['unmeasurable_company_years'] / x9['result']['n_full']:.0%} of company-years lack the lines needed to measure the residual",
                                 "XBRL line choices differ between companies"],
        "transaction_costs": {"note": "no extra trading: the refinement only removes names from the existing signal"},
        "risk_considerations": ["fewer names, so more concentration", "a development-sample improvement can be noise: the evaluation look decides"],
        "probability_stated": {"p": P2_P, "claim": "the testable prediction above holds in BOT 3's development sample", "stated": "8 Dec 2026, before any test of the refinement",
                               "basis": "H72-01's development t was 0.50 with the right sign (FB71 has read it); one-off items are 15-16% of both accrual tails (X9), so "
                                        "removing them changes the signal at the margin; a coin-flip prior shaded down for the information one-off items may carry",
                               "journal": "P71-02-DEV"},
        "owner": "BOT 3 (claude-3), only if it judges the refinement worth a development run", "not_claimed": "no return claim",
    }


P2_P = 0.45


def _bot3(reg):
    """BOT 3's formal test of H71-0005 as FB71 recorded it (HYP_UPDATE), with the hypothesis' status now."""
    h = reg.hypotheses().get("H71-0005") or {}
    ups = [u for u in h.get("updates", []) if "bot3_formal_test" in (u.get("fields") or {})]
    if not ups:
        return "not yet tested"
    t = ups[-1]["fields"]["bot3_formal_test"]
    return {"fundamental": t["fundamental"], "returns": t["returns"], "long_short_t": round(t["long_short_t"], 3), "long_only_mean_per_month": round(t["long_only_mean"], 5),
            "hypothesis_status_now": h.get("status"), "review": "INV71-0044 and INV71-0045 (state/fb71/fb72_review.json, fb72_review_followup.json)",
            "contamination": t["contamination"]}


def build() -> dict:
    reg = Registry()
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for f in (p1, p2):
        p = f(reg)
        (OUT / f"{p['id']}.json").write_text(json.dumps(p, indent=1) + "\n")
        out.append(p["id"])
    if "P71-02-DEV" not in {e["key"] for e in reg.of_type("PREDICTION")}:
        reg.append("PREDICTION", "P71-02-DEV", {"id": "P71-02-DEV", "claim": "BOT 3's cash-conversion signal without one-off company-years has a higher development "
                   "information ratio than the unadjusted signal (P71-02)", "p": P2_P, "rule": "BOT 3's development run of the refinement, if it makes one",
                   "due": "only if BOT 3 runs it", "basis": "stated before any test; FB71 has read H72-01's development result", "status": "PENDING"})
    return {"proposals": out}
