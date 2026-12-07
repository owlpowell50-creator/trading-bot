"""causal.py - reusable causal relationship records (Phase 3).

A record states a hypothesized mechanism; it is never a finding. Its status can only move with a registered test:
  HYPOTHESIS                    nothing measured yet
  OBSERVED ASSOCIATION          a pre-registered test found an association in the expected direction (a correlation,
                                not a cause: the test has no identification strategy)
  REGIME-DEPENDENT ASSOCIATION  found in some periods or regimes and absent or reversed in others
  NOT DETECTED                  the test found nothing it could distinguish from noise
  CONTRADICTED                  the test found the opposite direction
"DEMONSTRATED CAUSAL" requires an identification design (a natural experiment, an instrument, a discontinuity) and an
independent replication; no record here has one, and validate() refuses the label without them.
"""
from __future__ import annotations

STATUSES = ["HYPOTHESIS", "OBSERVED ASSOCIATION", "REGIME-DEPENDENT ASSOCIATION", "NOT DETECTED", "CONTRADICTED",
            "DEMONSTRATED CAUSAL"]
CAUSAL_DESIGNS = {"natural experiment", "instrumental variable", "regression discontinuity", "randomized"}
FIELDS = ["id", "cause", "mechanism", "affected", "expected_direction", "lag", "evidence", "alternatives", "data_needed",
          "limitations", "tests", "status"]

CHAINS = [
    {"id": "C1", "cause": "increased data-center investment by the largest cloud operators",
     "mechanism": [
         {"order": 1, "effect": "more demand for computing infrastructure (chips, servers, networking)", "who": "SIC 3674, 3572, 3576"},
         {"order": 1, "effect": "more demand for power and electrical equipment (transformers, switchgear, generators, cooling)",
          "who": "SIC 3612, 3613, 3621, 3629, 3511, 3585"},
         {"order": 1, "effect": "higher capital spending by the infrastructure providers themselves", "who": "the hyperscalers (A04)"},
         {"order": 2, "effect": "demand for grid upgrades and new generation", "who": "electric utilities (SIC 49) - their capex (A04)"},
         {"order": 2, "effect": "orders at industrial suppliers of the equipment makers", "who": "SIC 3559, 3823, 3825, 3827"},
         {"order": 2, "effect": "financing needs: debt and leases to fund the build-out", "who": "hyperscalers, data-center REITs, utilities (leverage, A06 dilution)"},
         {"order": 3, "question": "which links capture the economic value (margins rising at suppliers, A07) and which face rising costs (power buyers)?"},
         {"order": 3, "question": "is the expected demand already in prices (A09 divergence, A17 valuation)?"},
         {"order": 3, "question": "could the cycle create overcapacity (capex / revenue at peaks, A04 across an industry)?"}],
     "affected": ["hyperscalers", "semiconductors", "power equipment", "utilities", "industrial suppliers"],
     "expected_direction": "+ revenue at first- and second-order suppliers, with a lag", "lag": "0-2 fiscal years",
     "alternatives": ["supplier revenue driven by other customers (EVs, grid replacement, reshoring)",
                      "price inflation rather than volume", "a common driver (the economic cycle) moving both"],
     "data_needed": ["hyperscaler capex (SEC, first filed)", "supplier revenue by SIC (SEC)", "segment disclosures naming data-center revenue (not parsed)",
                     "order backlogs (not in the extract)"],
     "limitations": "annual data: about 10 observations; SIC codes are coarse; customer concentration is not disclosed uniformly",
     "tests": ["X8", "X6"], "detectors": ["A04", "A01", "A07", "A09", "A17"]},
    {"id": "C2", "cause": "rising real interest rates", "mechanism": [
        {"order": 1, "effect": "a higher discount rate lowers the present value of distant cash flows", "who": "long-duration equities (software, unprofitable growth)"},
        {"order": 2, "effect": "funding becomes dearer for companies that burn cash", "who": "loss-making growth companies (A06 dilution)"},
        {"order": 3, "question": "does the effect depend on the reason rates rose (growth vs inflation)?"}],
     "affected": ["software (IGV)", "Nasdaq-100 (QQQ)"], "expected_direction": "- relative return", "lag": "same month",
     "alternatives": ["earnings revisions moving at the same time", "risk appetite driving both yields and growth stocks"],
     "data_needed": ["10-year TIPS yield (FRED DFII10)", "sector ETF returns (Alpaca)"],
     "limitations": "ETF proxies for 'duration'; one decade of data with one large rate cycle", "tests": ["X1"], "detectors": ["A12"]},
    {"id": "C3", "cause": "higher corporate financing costs / wider credit spreads", "mechanism": [
        {"order": 1, "effect": "capital-intensive and highly levered companies pay more to refinance", "who": "utilities, real estate, levered companies"},
        {"order": 2, "effect": "investment is postponed; dividends or buybacks cut", "who": "same (A04 down, A06)"},
        {"order": 3, "question": "do markets price the refinancing wall before it arrives?"}],
     "affected": ["XLU", "XLRE", "highest-leverage fifth of FB40's universe"], "expected_direction": "- relative return",
     "lag": "0-1 month", "alternatives": ["recession fears driving both spreads and equities", "sector rotation unrelated to funding"],
     "data_needed": ["Moody's Baa yield and spread (FRED)", "leverage from SEC (liabilities / assets)"],
     "limitations": "total liabilities, not debt maturities; no interest-coverage concept in the extract", "tests": ["X2", "X7"],
     "detectors": ["A11", "A05"]},
    {"id": "C4", "cause": "energy price changes", "mechanism": [
        {"order": 1, "effect": "input costs move for energy-intensive industries and airlines", "who": "XLI, JETS"},
        {"order": 1, "effect": "producers' revenue moves the other way", "who": "XLE (control)"},
        {"order": 2, "effect": "margins compress until prices pass through", "who": "industrials (A07)"}],
     "affected": ["industrials", "airlines", "energy producers"], "expected_direction": "- for users, + for producers",
     "lag": "0-1 month", "alternatives": ["oil as a proxy for global growth (helps industrials)", "hedging programs delay the effect"],
     "data_needed": ["WTI (FRED DCOILWTICO)", "sector ETF returns"], "limitations": "oil both costs and signals demand: the sign is ambiguous by construction",
     "tests": ["X3"], "detectors": ["A07"]},
    {"id": "C5", "cause": "weak demand at long Treasury auctions", "mechanism": [
        {"order": 1, "effect": "long yields rise on the auction day", "who": "TLT"},
        {"order": 2, "effect": "rate-sensitive equities fall relative to the market", "who": "XLU, XLRE"}],
     "affected": ["TLT", "XLU", "XLRE"], "expected_direction": "lower bid-to-cover -> lower returns", "lag": "same day",
     "alternatives": ["auction size and calendar effects", "macro data released the same day"],
     "data_needed": ["Treasury auction results (TreasuryDirect)", "daily ETF returns"],
     "limitations": "bid-to-cover is a crude demand measure (the tail vs when-issued is not available)", "tests": ["X4"], "detectors": []},
    {"id": "C6", "cause": "a stronger US dollar", "mechanism": [
        {"order": 1, "effect": "foreign revenue translates into fewer dollars", "who": "large multinationals (SPY vs IWM proxy)"},
        {"order": 2, "effect": "guidance cuts at multinationals", "who": "(A15 reactions)"}],
     "affected": ["S&P 500 vs Russell 2000"], "expected_direction": "- relative return of large caps", "lag": "0-1 month",
     "alternatives": ["size and style effects unrelated to currency", "dollar strength as a risk-off signal"],
     "data_needed": ["broad dollar index (FRED DTWEXBGS)", "foreign revenue shares (not in the extract)"],
     "limitations": "SPY - IWM is a weak proxy for foreign exposure", "tests": ["X5"], "detectors": []},
    {"id": "C7", "cause": "semiconductor capital spending", "mechanism": [
        {"order": 1, "effect": "orders for wafer-fab and test equipment", "who": "SIC 3559, 3823, 3825, 3827"},
        {"order": 2, "effect": "orders for the equipment makers' own industrial suppliers", "who": "(not separable by SIC)"},
        {"order": 3, "question": "does a capex peak at chipmakers precede a revenue peak at suppliers?"}],
     "affected": ["semiconductor equipment and instruments"], "expected_direction": "+ supplier revenue", "lag": "0-1 fiscal year",
     "alternatives": ["supplier revenue from non-semiconductor customers", "a common demand cycle"],
     "data_needed": ["capex of SIC 3674 filers (SEC)", "revenue of supplier SIC codes (SEC)"],
     "limitations": "annual sums over changing sets of filers; foreign chipmakers (TSMC, Samsung) are not SEC 10-K filers",
     "tests": ["X6"], "detectors": ["A04", "A01"]},
]


def validate(rec: dict) -> list:
    out = [f"missing {f}" for f in FIELDS if f not in rec and f not in ("evidence", "status")]
    st = rec.get("status", "HYPOTHESIS")
    if st not in STATUSES:
        out.append(f"unknown status {st}")
    if st == "DEMONSTRATED CAUSAL":
        if (rec.get("design") or "") not in CAUSAL_DESIGNS:
            out.append("'DEMONSTRATED CAUSAL' needs an identification design; a correlation is not one")
        if not rec.get("replicated"):
            out.append("'DEMONSTRATED CAUSAL' needs an independent replication")
    if st in ("OBSERVED ASSOCIATION", "REGIME-DEPENDENT ASSOCIATION", "NOT DETECTED", "CONTRADICTED") and not rec.get("evidence"):
        out.append(f"status {st} without the test evidence behind it")
    return out


def status_from_tests(results: list) -> str:
    """A chain's status from its registered tests' classes (Holm-surviving only)."""
    if not results:
        return "HYPOTHESIS"
    cls = [r["class"] for r in results if r.get("class")]
    if any(c == "OBSERVED ASSOCIATION, OPPOSITE TO EXPECTED" for c in cls):
        return "CONTRADICTED"
    if any(c == "OBSERVED ASSOCIATION, STABLE" for c in cls):
        return "OBSERVED ASSOCIATION"
    if any(c == "OBSERVED ASSOCIATION, REGIME-DEPENDENT" for c in cls):
        return "REGIME-DEPENDENT ASSOCIATION"
    if all(c == "INSUFFICIENT DATA" for c in cls):
        return "HYPOTHESIS"
    return "NOT DETECTED"


def records(test_results: dict, documented: list = None) -> list:
    """The chains with their evidence and status from the cross-market results {test_id: [rows]}."""
    out = []
    for ch in CHAINS:
        rows = [r for t in ch["tests"] for r in (test_results.get(t) or [])]
        ev = [{"class": "VERIFIED MARKET OBSERVATION" if r["class"] not in ("INSUFFICIENT DATA",) else "MISSING EVIDENCE",
               "claim": f"{r['test']} {r['target']} lag {r['lag']}: {r['class']} (slope {r.get('slope')}, 90% CI {r.get('ci')}, "
                        f"Holm p {r.get('p_holm')}, n {r.get('n')})", "source": r.get("source"), "available_at": r.get("through")}
              for r in rows]
        for d in documented or []:
            if ch["id"] in ("C1", "C7") and d.get("type") == "SUPPLIES_TO":
                ev.append({"class": "VERIFIED FINANCIAL FACT" if d.get("primary") else "PUBLISHED FORECAST",
                           "claim": f"{d['from']} supplies {d['to']}: {d.get('evidence')}", "source": d.get("source"),
                           "available_at": d.get("source_date"), "limits": d.get("limits")})
        rec = dict(ch, evidence=ev, status=status_from_tests(rows))   # classes are already after the Holm adjustment
        rec["problems"] = validate(rec)
        out.append(rec)
    return out
