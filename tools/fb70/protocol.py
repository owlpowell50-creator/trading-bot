"""protocol.py - everything that decides a result, fixed and registered (registry.register_protocol) before the first
real scan or test is run. Changing any of it later is an amendment with its reason (registry.amend)."""
from __future__ import annotations

PROTOCOL_ID = "FB70-PROTOCOL-1"

# --------------------------------------------------------------------------------------------- anomaly detectors
# All values annual (10-K, first filed), as FB69.1 v2.1 knows them before the cutoff; prices are FB40's monthly bars.
DETECTORS = {
    "A01": {"name": "revenue acceleration with weak stock performance",
            "rule": "revenue growth >= 15% and at least 10 points faster than the year before, while the 12-month total "
                    "return is in the weakest fifth of the universe",
            "growth_min": 0.15, "accel_min": 0.10, "ret_pct_max": 0.20, "family": "fundamental momentum"},
    "A02": {"name": "free cash flow improving faster than earnings",
            "rule": "free cash flow (operating cash flow - capex) rose by at least 5% of assets more than net income did, "
                    "and free cash flow is positive",
            "gap_min": 0.05, "family": "cash-flow improvement"},
    "A03": {"name": "deteriorating earnings quality",
            "rule": "accruals ((net income - operating cash flow) / assets) rose by at least 5 points to at least +5% of "
                    "assets, with net income up and operating cash flow down",
            "rise_min": 0.05, "level_min": 0.05, "family": "earnings quality"},
    "A04": {"name": "unusual increase in capital expenditure",
            "rule": "capex / revenue at least twice its average of the two years before and at least 5% of revenue",
            "ratio_min": 2.0, "level_min": 0.05, "family": "industry investment cycle"},
    "A05": {"name": "balance-sheet deleveraging without valuation improvement",
            "rule": "total liabilities / assets down at least 10 points while the 12-month total return is below the "
                    "universe median (the extract has total liabilities, not debt)",
            "drop_min": 0.10, "family": "capital allocation"},
    "A06": {"name": "significant dilution",
            "rule": "diluted weighted-average shares up at least 10% in a year, after the split factor between the two "
                    "dates (FB40's bars)", "growth_min": 0.10, "family": "capital allocation"},
    "A07": {"name": "unexpected change in margins",
            "rule": "gross margin moved at least 5 points, or net margin at least 10 points, in a year",
            "gross_min": 0.05, "net_min": 0.10, "family": "earnings quality"},
    "A09": {"name": "divergence between a company and its industry",
            "rule": "revenue growth at least 15 points above the industry median (2-digit SIC, >= 8 peers in the "
                    "universe) while the 12-month return is at least 30 points below the industry median, or the "
                    "reverse (growth 15 points below, return 30 points above)",
            "growth_gap": 0.15, "ret_gap": 0.30, "min_peers": 8, "family": "relative valuation"},
    "A17": {"name": "industry-wide valuation compression",
            "rule": "the industry's median earnings yield rose at least 2 points over 12 months while its median revenue "
                    "growth did not fall (>= 8 profitable peers both times)",
            "ey_rise_min": 0.02, "min_peers": 8, "family": "valuation dislocation"},
    "A18": {"name": "business model transition",
            "rule": "gross margin moved at least 10 points over two years while revenue grew, or the company's revenue "
                    "moved to a concept outside FB40's map (FB69.1 verified equivalent)",
            "gross_min": 0.10, "family": "corporate restructuring"},
    "A11": {"name": "change in credit conditions",
            "rule": "the month's change in the Baa - 10-year Treasury spread is beyond 2 standard deviations of the "
                    "previous 60 months' changes", "z_min": 2.0, "family": "economic regime transition"},
    "A12": {"name": "unusual bond-market movement",
            "rule": "the month's change in the 10-year real yield (TIPS) is beyond 2 standard deviations of the previous "
                    "60 months' changes", "z_min": 2.0, "family": "economic regime transition"},
    "A14": {"name": "potential supply-chain demand shift",
            "rule": "a company with a documented customer link (Titan network, primary source) whose customer shows A04 "
                    "(capex jump) or A01 (revenue acceleration)", "family": "supply-chain relationship"},
    "A15": {"name": "unexpected reaction to an earnings announcement",
            "rule": "revenue at or above the company's own prior guidance midpoint (published before the release) and a "
                    "next-session return at least 3 points below SPY's, or revenue below the guidance low and a return "
                    "at least 3 points above", "gap_min": 0.03, "family": "event-driven market behaviour"},
    # amendment 3 (8 Dec 2026): detectors on FB69.2's coverage extract (first-filed annual values of concepts FB40 lacks)
    "A08": {"name": "working capital absorbing cash",
            "rule": "cash conversion days (receivable days + inventory days - payable days) up at least 20 days in a year "
                    "while revenue grew less than 10%, or receivable days up at least 15 while revenue grew less than 5%",
            "ccc_rise": 20, "dso_rise": 15, "growth_max_ccc": 0.10, "growth_max_dso": 0.05, "family": "earnings quality"},
    "A19": {"name": "debt maturity wall",
            "rule": "principal due within 24 months at least 40% of long-term debt, with long-term debt at least 20% of assets",
            "due_share_min": 0.40, "debt_assets_min": 0.20, "family": "financial distress"},
    "A20": {"name": "free cash flow that stock compensation more than explains",
            "rule": "free cash flow positive but below stock-based compensation, with stock compensation at least 10% of revenue",
            "sbc_rev_min": 0.10, "family": "earnings quality"},
    "A21": {"name": "buybacks that do not reduce the share count",
            "rule": "share repurchases at least 3% of revenue in the year while diluted shares still rose at least 2% (split-adjusted)",
            "buyback_rev_min": 0.03, "shares_growth_min": 0.02, "family": "capital allocation"},
}
ACQUIRED_GROWTH_MIN = 0.10   # amendment 3: cash paid for acquisitions >= 10% of prior-year revenue -> an acquired-growth alternative
NEW_DETECTOR_CAP = {"detectors": ["A08", "A19", "A20", "A21"], "cap": 15,
                    "rule": "amendment 3: candidates of detectors added by an amendment have their own cap of 15 in the "
                            "formation month the amendment applies to (they could not be found before); the month's cap of 30 "
                            "still binds every other detector"}
# categories the spec lists that this system cannot measure from authorized data: reported, never faked
NOT_MEASURABLE = {
    "A10": ("divergence between results and market expectations", "consensus estimates exist for 3 companies only "
            "(PROJECT REALITY, 4 of 5 published after the release); company guidance is used instead (A15)"),
    "A13": ("changes in institutional positioning", "no authorized source of delayed holdings (13F parsing is not built "
            "and would be a new data permission)"),
    "A16": ("market dislocations around corporate actions", "corporate actions exist for the 12 symbols the bots hold "
            "(Alpaca, PROJECT REALITY) and monthly bars for the rest: event windows cannot be measured across the "
            "universe; FB69.1's combinations are used for identity, not as events"),
}

STALE_DAYS = 487             # FB40: no annual report in ~16 months -> stale
PERIOD_DAYS = (350, 380)     # a fiscal year between two annual reports; anything else is an invalid comparison
RECENT_COMBINATION_MONTHS = 24

# --------------------------------------------------------------------------------------------- research budget
BUDGET = {"candidates_per_run": 30, "per_detector": 5, "per_company": 2,
          "rule": "candidates are registered in priority order until a cap is reached; the rest are counted, not "
                  "registered (no unlimited low-quality investigations); amendment 2: the cap of 30 is per formation "
                  "month across runs, not per run"}

# --------------------------------------------------------------------------------------------- prioritization
PRIORITY_WEIGHTS = {"evidence": 3, "economic_significance": 2, "novelty": 2, "mechanism": 2, "completeness": 2,
                    "testability": 2, "downside": -1, "overlap": -2, "cost": -1}
PRIORITY_RULE = ("each component 0-3 from recorded facts (no probability of profit); score = weighted sum; a candidate "
                 "with completeness below 2 is routed to GATHER EVIDENCE, not to testing")

# --------------------------------------------------------------------------------------------- scan months
SCAN_MONTH = "2026-11"                     # the latest formation month of FB40's bars
HISTORY_MONTHS = ["2018-06", "2020-12", "2021-06", "2021-12", "2022-06", "2022-12", "2023-06", "2024-06"]
# (the same months as FB69.1's truncation test: their data AS KNOWN then exists and the scan must reproduce from it)

# --------------------------------------------------------------------------------------------- cross-market tests
ETFS = ["SPY", "QQQ", "IWM", "IGV", "XLK", "XLU", "XLRE", "XLE", "XLI", "XLF", "XLB", "XLY", "XLP", "XLV", "SMH", "JETS",
        "KRE", "ITB", "TLT"]
FRED = {"DFII10": "10-year real yield (TIPS)", "DGS10": "10-year Treasury yield", "BAA": "Moody's Baa corporate yield",
        "BAA10Y": "Baa - 10-year Treasury spread", "DCOILWTICO": "WTI crude oil", "DTWEXBGS": "broad trade-weighted dollar",
        "CPIAUCSL": "CPI (all urban)", "UNRATE": "unemployment rate"}
TESTS = {
    "X1": {"question": "Do rising real yields hurt long-duration equities?", "driver": ("DFII10", "diff_bp"),
           "targets": ["IGV-SPY", "QQQ-SPY"], "expected": -1, "lags": [0, 1]},
    "X2": {"question": "Do rising corporate financing costs hurt capital-intensive sectors?", "driver": ("BAA", "diff_bp"),
           "targets": ["XLU-SPY", "XLRE-SPY"], "expected": -1, "lags": [0, 1]},
    "X3": {"question": "Do oil price rises hurt industrial and airline profitability as markets price it?",
           "driver": ("DCOILWTICO", "pct"), "targets": ["XLI-SPY", "JETS-SPY", "XLE-SPY"], "expected": -1,
           "expected_by_target": {"XLE-SPY": 1}, "lags": [0, 1]},
    "X4": {"question": "Does weak demand at 10- and 30-year Treasury auctions move rate-sensitive sectors that day?",
           "driver": ("AUCTION_BTC", "surprise"), "targets": ["XLU-SPY", "XLRE-SPY", "TLT"], "expected": 1,
           "lags": [0], "frequency": "auction days"},
    "X5": {"question": "Does a stronger dollar hurt large multinationals relative to domestic small caps?",
           "driver": ("DTWEXBGS", "pct"), "targets": ["SPY-IWM"], "expected": -1, "lags": [0, 1]},
    "X6": {"question": "Does semiconductor capital spending lead revenue at equipment and industrial suppliers?",
           "driver": ("SEMI_CAPEX", "growth"), "targets": ["SUPPLIER_REVENUE"], "expected": 1, "lags": [0, 1],
           "frequency": "annual"},
    "X7": {"question": "Do widening credit spreads hurt highly levered companies more?", "driver": ("BAA10Y", "diff_bp"),
           "targets": ["HIGHLEV-LOWLEV"], "expected": -1, "lags": [0, 1]},
    "X8": {"question": "Does hyperscaler capital spending lead revenue at power and electrical equipment makers?",
           "driver": ("HYPERSCALER_CAPEX", "growth"), "targets": ["POWER_EQUIPMENT_REVENUE"], "expected": 1,
           "lags": [0, 1], "frequency": "annual"},
}
REGIMES = {"period": ("2016-2021", "2022-2026", "2022-01"),
           "inflation": "CPI year-on-year above 3% vs at or below 3% (known at the month: CPI of two months before)"}
BOOTSTRAP = {"block": 6, "reps": 2000, "seed": 70, "ci": 0.90}
ROLLING_MONTHS = 36
TEST_CLASSES = ["NOT DETECTED", "OBSERVED ASSOCIATION, STABLE", "OBSERVED ASSOCIATION, REGIME-DEPENDENT",
                "OBSERVED ASSOCIATION, OPPOSITE TO EXPECTED", "INSUFFICIENT DATA"]
MULTIPLE_TESTING = "Holm adjustment across every (test, target, lag) pair; a result counts only if it survives it"

# SIC groups used for the second-order screens (X6, X8) - chosen from the SIC manual, not from results
SEMI_SIC = ["3674"]
SEMI_SUPPLIER_SIC = ["3559", "3823", "3825", "3827"]
HYPERSCALER_CIKS = {"789019": "Microsoft", "1018724": "Amazon", "1652044": "Alphabet", "1326801": "Meta Platforms",
                    "1341439": "Oracle"}
POWER_EQUIPMENT_SIC = ["3612", "3613", "3621", "3629", "3640", "3690", "3511"]

FORBIDDEN_INPUTS = ["data/fb64/cohort_c", "cohort C", "cohort_b_outcomes"]   # never read (Phase 9); checked by a test


def as_dict() -> dict:
    return {"id": PROTOCOL_ID, "detectors": DETECTORS, "not_measurable": NOT_MEASURABLE, "stale_days": STALE_DAYS,
            "period_days": PERIOD_DAYS, "recent_combination_months": RECENT_COMBINATION_MONTHS, "budget": BUDGET,
            "priority_weights": PRIORITY_WEIGHTS, "priority_rule": PRIORITY_RULE, "scan_month": SCAN_MONTH,
            "history_months": HISTORY_MONTHS, "etfs": ETFS, "fred": FRED, "tests": TESTS, "regimes": REGIMES,
            "bootstrap": BOOTSTRAP, "rolling_months": ROLLING_MONTHS, "test_classes": TEST_CLASSES,
            "multiple_testing": MULTIPLE_TESTING, "acquired_growth_min": ACQUIRED_GROWTH_MIN, "new_detector_cap": NEW_DETECTOR_CAP, "semi_sic": SEMI_SIC, "semi_supplier_sic": SEMI_SUPPLIER_SIC,
            "hyperscaler_ciks": HYPERSCALER_CIKS, "power_equipment_sic": POWER_EQUIPMENT_SIC}
