"""
Causal reasoning (FB71.1): a chain of links, each with its own evidence level, timing, reverse-causality check, a
confounder control, counterexamples and the mechanism's documented basis.

Evidence levels of a link (never merged into one confidence):
  DOCUMENTED MECHANISM   explained in a method or sector note or established history; no measurement of FB71's own
  MEASURED RELATIONSHIP  computed by a registered measurement below (with its sample, period and confounder)
  SPECULATIVE            a plausible causal story with no measurement and no documented basis in the vault
A measured link is an association. "Supports the mechanism" never means "proves the cause".

Each link's measurement and the probability FB71 gave beforehand that it would come out SUPPORTED are registered here and
committed to git before the code that measures them.

    python -m tools.fb71 causal
"""
from __future__ import annotations

import hashlib
import json

SUPPLIERS = ["Industrial Machinery & Supplies & Components", "Construction Machinery & Heavy Transportation Equipment", "Electrical Components & Equipment",
             "Heavy Electrical Equipment", "Semiconductor Materials & Equipment", "Agricultural & Farm Machinery", "Building Products", "Construction & Engineering"]

CHAINS = {
    "C1": {"name": "Interest rates -> financing costs -> corporate investment -> supplier revenue -> employment -> consumer spending",
           "links": [
               {"id": "C1-L1", "from": "interest rates", "to": "financing costs",
                "documented": "the 2022-2023 tightening cycle raised market rates; companies pay the new rate only as debt matures or floats (see [[Interest-rate changes reach every sector through a different channel]])",
                "measure": "S&P 500 non-financial companies' implied borrowing rate (interest expense / average total debt, aggregated over companies reporting both years) by fiscal year 2016-2025",
                "supported_if": "the fiscal-2024 implied rate exceeds fiscal 2021's by at least 0.5 percentage points and rises in more than one year after 2021 (gradual repricing)",
                "contradicted_if": "the implied rate in fiscal 2024 is not above fiscal 2021's", "p_supported": 0.90},
               {"id": "C1-L2", "from": "financing costs", "to": "corporate investment",
                "documented": "a higher cost of capital lowers the value of new projects (corporate finance)",
                "measure": "across S&P 500 non-financial companies with debt: Spearman correlation between the change in implied borrowing rate (fiscal 2021 -> 2023) and capex growth (fiscal 2021 -> 2024); partial correlation controlling for revenue growth over the same years",
                "supported_if": "both the correlation and the partial correlation at or below -0.10 with at least 150 companies",
                "contradicted_if": "the partial correlation at or above +0.10", "p_supported": 0.35},
               {"id": "C1-L3", "from": "corporate investment", "to": "supplier revenue",
                "documented": "one company's capex is a capital-goods maker's revenue (T4 for cloud spenders and chip makers)",
                "measure": "yearly growth of capex by S&P 500 non-financial companies outside the supplier sub-industries vs revenue growth of the capital-goods supplier sub-industries (constant composition, 2012-2025); same year and one-year lags both ways",
                "supported_if": "same-year correlation at least 0.5", "contradicted_if": "same-year correlation below 0", "p_supported": 0.60},
               {"id": "C1-L4", "from": "supplier revenue", "to": "employment",
                "documented": "lower orders lead to lower hiring and layoffs",
                "measure": "supplier revenue growth (as C1-L3) vs the change in the yearly average of US initial jobless claims (FRED ICSA), 2012-2025; also without 2020",
                "supported_if": "correlation at or below -0.5 both with and without 2020", "contradicted_if": "correlation above 0 without 2020", "p_supported": 0.40},
               {"id": "C1-L5", "from": "employment", "to": "consumer spending",
                "documented": "household income from work funds most consumer spending",
                "measure": "change in the yearly average of initial claims vs revenue growth of S&P 500 Consumer Discretionary and Consumer Staples companies (constant composition), 2012-2025; also without 2020",
                "supported_if": "correlation at or below -0.5 both with and without 2020", "contradicted_if": "correlation above 0 without 2020", "p_supported": 0.45},
           ]},
    "C2": {"name": "Technology -> lower production costs -> wider access -> more demand -> industry expansion -> profitability",
           "links": [
               {"id": "C2-L1", "from": "technological innovation", "to": "lower production costs", "documented": "learning curves: unit costs fall with cumulative output",
                "measure": "NOT MEASURABLE with the allowed sources (unit costs are not in 10-K XBRL)", "supported_if": "", "contradicted_if": "", "p_supported": None},
               {"id": "C2-L2", "from": "lower production costs", "to": "wider access and demand", "documented": "price elasticity of demand",
                "measure": "NOT MEASURABLE with the allowed sources (prices and volumes are not in 10-K XBRL)", "supported_if": "", "contradicted_if": "", "p_supported": None},
               {"id": "C2-L3", "from": "industry expansion", "to": "profitability (same period)",
                "documented": "operating leverage: fixed costs spread over more revenue",
                "measure": "across GICS sub-industries with at least 4 S&P 500 companies reporting both years: Spearman correlation between revenue growth fiscal 2019 -> 2024 (summed) and the change in aggregate operating margin over the same years",
                "supported_if": "correlation at least +0.20", "contradicted_if": "correlation at or below -0.10", "p_supported": 0.60},
               {"id": "C2-L4", "from": "industry expansion", "to": "profitability (the next period)",
                "documented": "entry and competition: high growth attracts capacity that later compresses margins",
                "measure": "the same sub-industries: revenue growth fiscal 2014 -> 2019 vs the change in aggregate operating margin fiscal 2019 -> 2024",
                "supported_if": "correlation at or below -0.10 (later compression)", "contradicted_if": "correlation at least +0.20 (growth begets lasting profitability)", "p_supported": 0.30},
           ]},
}


def spec_hash(cid: str) -> str:
    return hashlib.sha256(json.dumps(CHAINS[cid], sort_keys=True).encode()).hexdigest()[:16]
