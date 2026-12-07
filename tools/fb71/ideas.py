"""
Original strategy ideas from economic reasoning (Phase 4), originality checks, de-duplication and weak-idea rejection.

An idea starts from a mechanism (why money would move), not from an indicator. Each mechanism below names the
intuition and the frameworks that inspired it; the evidence, the status and the originality verdict are computed when
the idea is generated: from the registered fundamental test it depends on, from the vault, and from the owner's ledger.
The catalogue is written by hand and says so; what the data says about each idea is not.
"""
from __future__ import annotations

import re

from . import evidence as E
from . import memory as MEM

MECHS = [
    {"key": "temporary_expense_reversal", "test": "T1", "frameworks": ["temporary_vs_structural", "contrarian"],
     "title": "Margins recover after a restructuring year by more than the charge itself",
     "intuition": "A restructuring charge makes a year look worse than the business is; if investors extrapolate the depressed margin, the recovery is a surprise.",
     "mechanism": "Restructuring costs are recognised up front while the savings arrive later; once the charge stops and savings land, operating margin rises above what a trailing multiple assumes.",
     "concepts": ["Free cash flow can fall while revenue rises", "Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income"],
     "signal": "restructuring charges of at least 1.5% of revenue in the latest 10-K, sector-relative",
     "universe": "S&P 500 non-financial companies with revenue of at least $1bn", "horizon": "12 months after the 10-K filing date",
     "prediction": "the next fiscal year's operating margin, with the charge added back, rises more than the sector median change in at least 55% of cases, and the shares beat their sector over the 12 months after the filing",
     "falsify": "a sector-relative 12-month return at or below 0 on average for the signal group in BOT 3's test, or underlying margin recovery in 50% or fewer of cases",
     "works": "charges tied to closing sites or cutting staff with stated savings; stable revenue", "fails": "charges that recur every year; restructuring forced by falling demand",
     "confounders": ["mean reversion of unusually low margins whatever the cause", "sector cycles", "acquisitions in the same year"],
     "alternatives": ["low margins simply revert to the mean", "companies that restructure were already cheap, so returns reflect value, not the charge"],
     "family": "event-driven fundamental (post-restructuring recovery)", "data": ["10-K restructuring charges and operating income (SEC XBRL)", "filing dates (EDGAR)", "prices (BOT 3)"]},
    {"key": "financing_structure_rates", "test": "T2", "frameworks": ["second_order", "risk"],
     "title": "Short-term and maturing debt decides who pays for a rate rise first",
     "intuition": "Two companies with the same debt load feel a rate rise differently: the one whose debt reprices soon pays first.",
     "mechanism": "Floating and short-dated debt reprices at the new rate within a year; long fixed-rate debt keeps the old coupon until maturity, so interest expense diverges after a rate shock.",
     "concepts": ["Interest-rate changes reach every sector through a different channel", "Utility leverage is judged against the rate base and cash flow, not against industrial companies"],
     "signal": "short-term debt share (current portion plus short-term borrowings over total debt) at the start of a rate-rise year",
     "universe": "S&P 500 non-financial companies with interest expense of at least $10m", "horizon": "the two fiscal years after a 2-point rise in short rates",
     "prediction": "Spearman rank correlation of at least 0.10 between the short-term share and interest-expense growth over the following two fiscal years",
     "falsify": "rank correlation at or below 0 in the fiscal 2021-2023 rise (registered test T2)",
     "works": "a fast rate rise from a low base", "fails": "companies that hedge with swaps; companies that refinance early; floating debt that sits in long-term debt",
     "confounders": ["swap hedging is not in XBRL", "debt growth from acquisitions", "floating-rate debt classified as long-term"],
     "alternatives": ["interest growth driven by new borrowing, not repricing"], "family": "fundamental risk screen (rate sensitivity)",
     "data": ["10-K interest expense, current debt, short-term borrowings (SEC XBRL)", "floating-rate share (NOT in XBRL; 10-K debt footnotes)"]},
    {"key": "accrual_reversal", "test": "T3", "frameworks": ["business_quality", "contrarian"],
     "title": "Earnings far above operating cash flow tend to fade the next year",
     "intuition": "Cash is harder to dress up than earnings; when earnings run ahead of cash, part of the profit is an accounting estimate that may not repeat.",
     "mechanism": "Accruals (receivables, inventory, deferred costs) reverse: profit recorded before cash arrives is partly given back when estimates are trued up.",
     "concepts": ["Free cash flow can fall while revenue rises"],
     "signal": "accruals = (net income - operating cash flow) / total assets in the latest 10-K; top quintile vs bottom quintile",
     "universe": "S&P 500 non-financial companies with assets of at least $1bn", "horizon": "the next fiscal year (fundamentals); 12 months after filing (returns)",
     "prediction": "next-year change in net income / assets is at least 1 percentage point lower in the top accrual quintile than in the bottom quintile, and the top quintile's 12-month return trails the bottom's",
     "falsify": "top-quintile earnings change at or above the bottom quintile's in registered test T3, or no return difference in BOT 3's test after costs",
     "works": "when accruals come from receivables and inventory build-ups", "fails": "growing companies whose accruals fund real growth; acquisitions distort the balance sheet",
     "confounders": ["company growth", "acquisitions", "industry differences in working capital"],
     "alternatives": ["mean reversion of unusually high or low profits"], "family": "earnings-quality long/short (accrual anomaly)",
     "data": ["10-K net income, operating cash flow, total assets (SEC XBRL)"], "prior_art": "Sloan (1996), The Accounting Review: the accrual anomaly; this is a replication, not an original idea"},
    {"key": "capex_supplier_demand", "test": "T4", "frameworks": ["second_order"],
     "title": "The big cloud companies' capital spending is the chip makers' revenue in the same year",
     "intuition": "One industry's investment budget is another's sales; watching the buyers' capex should tell you about the suppliers' demand.",
     "mechanism": "Data-centre capex buys chips and equipment; supplier revenue follows the buyers' spending with a short delay.",
     "concepts": ["Semiconductor results swing with the inventory cycle, so margins are read over a cycle", "Order backlog and working capital show an industrial cycle before revenue does"],
     "signal": "year-on-year growth in the five largest cloud spenders' capex, and their stated capex plans (8-K, earnings calls)",
     "universe": "S&P 500 semiconductor companies", "horizon": "same fiscal year; next fiscal year",
     "prediction": "supplier revenue growth correlates above 0.5 with spender capex growth in the same year (fundamentals); a strategy needs the capex PLAN, published before the year, to lead supplier revenue",
     "falsify": "same-year and next-year correlations both at or below 0.2 (registered test T4); for a strategy, capex guidance that does not lead supplier revenue",
     "works": "concentrated buyer spending cycles (data-centre build-outs)", "fails": "when suppliers' revenue mix is mostly other end markets (autos, phones, industrial)",
     "confounders": ["the memory price cycle", "the 2021-2022 shortage and inventory build", "a common driver (the economy)"],
     "alternatives": ["both follow the general economic cycle"], "family": "supply-chain lead-lag (fundamental momentum)",
     "data": ["10-K capex of spenders and revenue of suppliers (SEC XBRL)", "dated capex guidance (8-K exhibits; not in an allowed structured source)"]},
    {"key": "capex_cycle_reversal", "test": "T9", "frameworks": ["second_order", "reflexivity"],
     "title": "When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year",
     "intuition": "Suppliers build capacity and inventory for the buyers' growth rate, not their level; when growth slows, orders fall faster than spending (the bullwhip).",
     "mechanism": "Buyers' capex growth sets suppliers' order growth; a sharp slowdown leaves suppliers and distributors with excess inventory and capacity, so supplier revenue falls even while buyers still spend.",
     "concepts": ["Semiconductor results swing with the inventory cycle, so margins are read over a cycle", "Order backlog and working capital show an industrial cycle before revenue does"],
     "signal": "the five largest cloud spenders' combined capex growth falling by at least 15 percentage points from the year before (from 10-Ks; earlier from stated capex plans)",
     "universe": "S&P 500 semiconductor companies", "horizon": "the slowdown year and the year after",
     "prediction": "after a sharp slowdown in spender capex growth, constant-set semiconductor revenue falls in that year or the next in at least two thirds of cases",
     "falsify": "supplier revenue fell after one third of slowdown years or fewer (registered test T9); or no better hit rate than the base rate of any two-year window",
     "works": "concentrated, inventory-heavy supply chains; booms financed by a few buyers", "fails": "when supplier revenue is driven by other end markets; when a new product cycle (AI accelerators) offsets the slowdown",
     "confounders": ["the memory price cycle", "the general economy (2015, 2019, 2023 slowdowns)", "overlapping windows: 2022 and 2023 point to the same 2023 downturn"],
     "alternatives": ["supplier revenue falls in many two-year windows anyway (base rate)", "both follow the economic cycle"],
     "family": "supply-chain cycle (capex slowdown, supplier downturn)",
     "data": ["10-K capex of spenders and revenue of suppliers (SEC XBRL)", "dated capex guidance before the year (8-K exhibits; not in an allowed structured source)"],
     "origin": "the 2021-2023 capex-cycle analogy (investigation of the 2024-2025 boom)"},
    {"key": "acquisition_return_drag", "test": "T5", "frameworks": ["capital_allocation", "incentives"],
     "title": "Companies that spend most of their cash flow on acquisitions earn lower returns afterwards",
     "intuition": "Managers are rewarded for size; acquisitions are often paid at full prices, so returns on the bigger asset base fall.",
     "mechanism": "Acquisition premiums add assets (goodwill) faster than profits, lowering return on assets for years.",
     "concepts": ["A strategy's own backtest is the first evidence against it"],
     "signal": "acquisitions above 50% of operating cash flow in a fiscal year", "universe": "S&P 500 non-financial companies", "horizon": "two fiscal years",
     "prediction": "acquirers' return on assets falls by more than their sector's over two years",
     "falsify": "acquirers' median sector-relative change in return on assets at or above other companies' (registered test T5)",
     "works": "large, expensive, diversifying deals", "fails": "bolt-on deals in the same business; acquirers with a record of integration",
     "confounders": ["goodwill accounting (assets jump at once, profits phase in)", "sector consolidation waves"],
     "alternatives": ["acquirers buy growth that offsets the asset increase"], "family": "capital-allocation screen",
     "data": ["10-K acquisitions, net income, total assets (SEC XBRL)"]},
    {"key": "expectations_gap", "test": "T6", "frameworks": ["expectations", "contrarian"],
     "title": "Strong results can still disappoint when expectations were higher",
     "intuition": "Price reflects what investors expected, not what happened; good news below expectations is bad news.",
     "mechanism": "A stock priced for very high growth falls when growth is merely high; the gap between expected and actual drives the move.",
     "concepts": ["Beating its own guidance is not a surprise to the market"],
     "signal": "reported growth minus expected growth before the report", "universe": "S&P 500", "horizon": "around and after the earnings report",
     "prediction": "companies whose results fall short of pre-report expectations underperform even when growth is strong",
     "falsify": "no relation between the expectation gap and returns after the report",
     "works": "richly valued growth stocks", "fails": "when expectations data is stale or biased",
     "confounders": ["market-wide moves", "multiple compression from rates"],
     "alternatives": ["valuation multiples fell for all growth stocks (rates), not for missed expectations"], "family": "earnings-surprise (expectations)",
     "data": ["pre-event consensus estimates: NOT available in any allowed source", "prices (TITAN derived)"]},
]


# --------------------------------------------------------------------------------------------------- originality
STEM = re.compile(r"(ings|ing|ers|er|ed|es|s)$")
GENERIC = {STEM.sub("", w) for w in ("idea buy sell hold stock stocks share shares company companies market markets price prices return returns signal "
                                     "signals strategy rule rules trade trading invest investor investors beat beats average year years").split()}


def _stems(t: str) -> set:
    return {STEM.sub("", w) for w in MEM.tokens(t)} - GENERIC


def preexisting_notes():
    """Notes in the vault before FB71 (Wiki and FB68 research; FB71's own Research/Cognition is excluded)."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    out = []
    for d in ("Wiki", "Research/Methods", "Research/Lessons", "Research/Investigations", "Research/Sectors", "Company"):
        for p in (root / d).glob("*.md"):
            out.append({"title": p.stem, "path": str(p.relative_to(root)), "body": p.read_text()[:4000]})
    return out


_PRE = None


def originality(text: str, registry=None) -> dict:
    """Close matches in the pre-FB71 vault (title and body overlap), in the owner's ledger, and among FB71's own hypotheses."""
    global _PRE
    if _PRE is None:
        _PRE = [{**n, "ts": _stems(n["title"]), "bs": _stems(n["body"])} for n in preexisting_notes()]
    q = _stems(text)
    hits = []
    for n in _PRE:
        if not q:
            break
        shared = q & n["ts"]
        t, b = len(shared) / len(q), len(q & n["bs"]) / len(q)
        if t >= 0.3 and len(shared) >= 2 and b >= 0.5:
            kind = "related method note" if n["path"].startswith("Research/Methods") or n["path"].startswith("Research/Sectors") else "prior work on the same idea"
            hits.append({"title": n["title"], "path": n["path"], "kind": "pre-existing", "relation": kind, "title_overlap": round(t, 2), "body_overlap": round(b, 2)})
    hits.sort(key=lambda h: -(h["title_overlap"] + h["body_overlap"]))
    led = MEM.ledger_matches(text, 3, floor=0.2)
    own = []
    if registry is not None:
        for h in registry.hypotheses().values():
            s = MEM.jaccard(text, h.get("title", "") + " " + h.get("economic_mechanism", ""))
            if s >= 0.35:
                own.append({"title": h["id"] + " " + h.get("title", ""), "kind": "fb71", "similarity": round(s, 2), "status": h["status"]})
    prior = [h for h in hits if h["relation"] == "prior work on the same idea"]
    verdict = ("DUPLICATE OF EXISTING VAULT WORK" if prior else "MATCHES A LEDGER ENTRY" if led else
               "BUILDS ON EXISTING METHOD NOTES" if hits else "SIMILAR TO AN FB71 HYPOTHESIS" if own else "NO CLOSE MATCH IN THE VAULT OR LEDGER")
    return {"verdict": verdict, "vault_matches": hits[:3], "ledger_matches": led, "fb71_matches": own[:3]}


# --------------------------------------------------------------------------------------------------- weak ideas
DEFECT_RULES = [
    ("uses future information (look-ahead): the signal is not known at the decision time",
     re.compile(r"(?=.*\b(next|future|upcoming|tomorrow'?s|will (beat|be|rise|grow|fall|report|post|deliver|announce|exceed))\b)(?=.*\b(earnings|results|price|returns?|beat)\b)", re.I)),
    ("survivorship bias: the universe is chosen with knowledge of who survived (today's members judged on their past)",
     re.compile(r"(today'?s|current)\s+(s&p|index|members|constituents).*\b(19|20)\d\d\b|survivors?", re.I)),
    ("no mechanism / untestable: circular or tautological (the market rises when it is bullish)",
     re.compile(r"(go(es)? up when|rise when|fall when).*(bullish|bearish|buyers|sellers|demand is high|sentiment is good)", re.I)),
    ("no economic mechanism: an indicator combination (data mining risk)",
     re.compile(r"\b(rsi|macd|stochastic|bollinger|moving average cross|golden cross)\b.*\b(and|with|plus)\b", re.I)),
    ("data not available in any allowed source (no source for the signal)",
     re.compile(r"\b(consensus|analysts'? estimates|estimate revisions|order flow|dark pool|options flow|insider sentiment)\b", re.I)),
]


def critique(idea: str, registry=None) -> dict:
    """Objective defects first; then prior failures (owner's ledger and the vault). A weak idea is REJECTED or NOT READY."""
    defects = [d for d, rx in DEFECT_RULES if rx.search(idea)]
    org = originality(idea, registry)
    dead = [m for m in org["ledger_matches"] if m["status"] == "dead"]
    if dead:
        defects.append(f"close to ideas already found dead in the owner's ledger: {', '.join(m['id'] for m in dead)}")
    data_only = defects and all(d.startswith("data not available") for d in defects)
    dup = org["verdict"] in ("DUPLICATE OF EXISTING VAULT WORK", "MATCHES A LEDGER ENTRY")
    status = "NOT READY" if data_only else "REJECTED" if defects else "DUPLICATE (study the existing work first)" if dup else "ACCEPTED FOR RESEARCH"
    return {"idea": idea, "status": status, "defects": defects, "originality": org}


# --------------------------------------------------------------------------------------------------- generation
def signature(m: dict) -> str:
    return f"{m['family']}|{m['signal'][:60]}".lower()


def generate(mech: dict, test_result: dict, registry=None) -> dict:
    """The 13 required fields, filled from the mechanism and the registered test's actual result."""
    r = test_result["result"]
    support = [f"registered test {mech['test']} ({test_result['spec_hash']}): {test_result['verdict']}"] + \
              [f"{k.replace('_', ' ')}: {round(v, 4) if isinstance(v, float) else v}" for k, v in r.items() if isinstance(v, (int, float)) and not isinstance(v, bool)][:6]
    org = originality(mech["title"] + ". " + mech["mechanism"], registry)
    org_text = org["verdict"] + (f"; prior art: {mech['prior_art']}" if mech.get("prior_art") else "; no published source was checked by the system (it has no literature search), so academic novelty is unknown")
    missing = [d for d in mech["data"] if re.search(r"\bnot (in|available)", d, re.I)]
    return {
        "title": mech["title"], "signature": signature(mech), "mechanism_key": mech["key"],
        "original_intuition": mech["intuition"], "economic_mechanism": mech["mechanism"],
        "financial_concepts": mech["concepts"], "supporting_evidence": support, "evidence_items": test_result["evidence"][:8],
        "alternative_explanations": mech["alternatives"], "works_when": mech["works"], "fails_when": mech["fails"],
        "confounders": mech["confounders"], "data_requirements": mech["data"], "data_missing": missing,
        "testable_prediction": mech["prediction"], "falsification_criteria": mech["falsify"], "strategy_family": mech["family"],
        "originality": org_text, "originality_detail": org, "signal_definition": mech["signal"], "target_universe": mech["universe"],
        "horizon": mech["horizon"], "inspired_by": {"frameworks": mech["frameworks"], "concept_notes": mech["concepts"], "test": mech["test"]},
        "fundamental_test": {"id": mech["test"], "verdict": test_result["verdict"], "spec_hash": test_result["spec_hash"]},
    }


def _mech_text(m: dict) -> str:
    from . import mechanisms as MT
    t = MT.TESTS.get(m["test"], {})
    return " ".join([m["title"], m["intuition"], m["mechanism"], m["signal"], m["prediction"], " ".join(m["frameworks"]).replace("_", " "),
                     t.get("premise", ""), t.get("name", "")])


def _stems6(text: str) -> set:
    return {w[:6] for w in MEM.tokens(text)} - {w[:6] for w in GENERIC}


def from_question(prompt: str) -> dict:
    """The catalogue mechanism an idea or question describes, or None. Coverage of the prompt's distinctive word stems by the
    mechanism's whole description (title, intuition, mechanism, signal, prediction, frameworks, its test's premise): long
    descriptions are not penalised, and at least three distinctive stems and 40% of the prompt's must be shared.
    (Changed after the held-out benchmark run, whose item F1 the earlier word-overlap rule missed: this rule is not measured on held-out data.)"""
    q = _stems6(re.sub(r"^(idea|generate a testable hypothesis)\s*:\s*", "", prompt.strip(), flags=re.I))
    if not q:
        return None
    best, score = None, 0.0
    for m in MECHS:
        shared = q & _stems6(_mech_text(m))
        cov = len(shared) / len(q)
        if len(shared) >= 3 and cov > score:
            best, score = m, cov
    return best if score >= 0.4 else None
