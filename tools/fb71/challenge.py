"""
The challenge cycle (FB71.1): during an authorized research run, the Brain attacks its own strongest conclusions.

Selection: hypotheses READY FOR FORMAL TESTING (handed to BOT 3) and CHALLENGED ones whose evidence is MEASURED, plus
falsifications that other conclusions rely on. Each challenge is a registered test: its specification, including the
probability FB71 gave beforehand that the conclusion survives it, is committed to git before the code that runs it.
Those probabilities are scored against the outcomes in tools/fb71/calibration.py.

    python -m tools.fb71 challenge
"""
from __future__ import annotations

import hashlib
import json

CHALLENGES = {
    "X1": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Time stability: does the accrual spread hold in both halves of the sample?",
           "measure": "T3's sample split by fiscal year end: 2011-2016 and 2017-2024; in each half, the top-minus-bottom accrual quintile difference in median next-year change in net income / assets",
           "survives_if": "negative in both halves", "fails_if": "zero or positive in either half", "p_survive": 0.75},
    "X2": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Placebo: is the spread larger than shuffled accruals produce?",
           "measure": "accruals shuffled across companies within each fiscal year (200 shuffles, fixed seed 71); the actual top-minus-bottom difference against the shuffled distribution",
           "survives_if": "the actual difference is below the 5th percentile of the shuffled differences", "fails_if": "it is not", "p_survive": 0.90},
    "X3": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Confounder: is the accrual effect the asset-growth (investment) effect in disguise?",
           "why": "BOT 3's FB72 found the investment factor (low minus high asset growth) dominated related ideas; accruals and asset growth move together",
           "measure": "T3's sample split into asset-growth terciles (assets this year / last year); the top-minus-bottom accrual quintile difference within each tercile; also the correlation of accruals with asset growth",
           "survives_if": "negative in all three asset-growth terciles", "fails_if": "zero or positive in two or more terciles; NOT SUPPORTED if positive in exactly one", "p_survive": 0.65},
    "X4": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Sector neutrality: does the spread hold when accruals are ranked within each sector?",
           "measure": "accrual quintiles formed within GICS sector and fiscal year; pooled top-minus-bottom difference, and the same difference in each sector with at least 100 company-years",
           "survives_if": "pooled difference negative and negative in at least two thirds of those sectors", "fails_if": "pooled difference zero or positive", "p_survive": 0.70},
    "X5": {"target": "H71-0005", "conclusion": "high accruals precede weaker next-year earnings changes (T3)",
           "name": "Alternative definition: accruals and the outcome scaled by average assets",
           "measure": "accruals = (net income - operating cash flow) / average of this and last year's assets; outcome scaled the same way",
           "survives_if": "top-minus-bottom difference negative", "fails_if": "zero or positive", "p_survive": 0.92},
    "X6": {"target": "H71-0003", "conclusion": "the cloud spenders' capex growth moves with semiconductor revenue growth in the same year (T4)",
           "name": "Confounder: does the link survive the business cycle?",
           "measure": "partial correlation of spenders' capex growth and semiconductor revenue growth (T4 series), controlling for the revenue growth of all other S&P 500 non-financial companies (constant composition, each pair of years)",
           "survives_if": "partial correlation at least 0.5", "fails_if": "below 0.3; NOT SUPPORTED between 0.3 and 0.5", "p_survive": 0.55},
    "X7": {"target": "H71-0003", "conclusion": "the cloud spenders' capex growth moves with semiconductor revenue growth in the same year (T4)",
           "name": "Leave one spender out: does any single spender carry the link?",
           "measure": "T4's same-year correlation recomputed five times, each without one of MSFT, AMZN, GOOGL, META, ORCL",
           "survives_if": "at least 0.5 in all five", "fails_if": "below 0.3 in any; NOT SUPPORTED otherwise", "p_survive": 0.60},
    "X8": {"target": "H71-0001", "conclusion": "restructuring recoveries are no larger than mean reversion (T7 falsified H71-0001)",
           "name": "Re-match: does the falsification hold when controls also match size?",
           "measure": "T7 repeated with each restructuring company-year matched to a control in the same sector and year, the same margin-shortfall quintile and the same asset-size tercile",
           "survives_if": "median treated-minus-control difference at most +0.5 percentage points (the falsification holds)", "fails_if": "above +0.5 points (the restructuring effect reappears)",
           "p_survive": 0.70},
}


def spec_hash(cid: str) -> str:
    return hashlib.sha256(json.dumps(CHALLENGES[cid], sort_keys=True).encode()).hexdigest()[:16]
