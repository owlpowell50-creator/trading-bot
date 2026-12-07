"""
critique.py - adversarial review of every hypothesis card, BEFORE any of its returns is computed.

LABEL: ROLE-BASED REVIEW BY ONE MODEL (claude-3). The roles below are perspectives written by the same model; they are
not independent model executions and are never reported as such. Objections are preserved even when the idea goes on.

Roles: STRATEGY INVENTOR, QUANTITATIVE RESEARCHER, FUNDAMENTAL ANALYST, SKEPTICAL ECONOMIST, EXECUTION SPECIALIST,
INDEPENDENT RISK REVIEWER, FINAL RESEARCH COMMITTEE.

Committee verdicts before testing:
  TEST         eligible for the priority rubric
  CHILD        a revision of a parent card, preregistered now; tested only on data its parent's development did not use
  MERGE        folded into another card as a control arm (no separate test)
  REJECT       no credible mechanism, a duplicate of a known dead idea, or no statistical power
  NEEDS DATA   the mechanism may be fine, the inputs do not exist in approved sources
"""
from __future__ import annotations

from . import ideas as I

LABEL = "ROLE-BASED REVIEW BY ONE MODEL (claude-3); not independent model executions"
ROLES = ("STRATEGY INVENTOR", "QUANTITATIVE RESEARCHER", "FUNDAMENTAL ANALYST", "SKEPTICAL ECONOMIST", "EXECUTION SPECIALIST",
         "INDEPENDENT RISK REVIEWER")


def o(role, sev, text):
    return {"role": role, "severity": sev, "objection": text}


QR, FA, SE, EX, RR, SI = ROLES[1], ROLES[2], ROLES[3], ROLES[4], ROLES[5], ROLES[0]

REVIEWS = {
    "H72-01": ([o(SI, "LOW", "Cash conversion is the one earnings component hard to fake; pairing it with weak price targets neglect, not quality."),
                o(FA, "HIGH", "OCF can jump from working-capital timing (collecting receivables, stretching payables) without any change in the business."),
                o(SE, "MEDIUM", "The accruals anomaly is published (since the 1990s); part of the effect may be gone or priced."),
                o(QR, "MEDIUM", "Overlaps low accruals in the dead H-040 composite; must show alpha beyond quality and value proxies."),
                o(EX, "LOW", "Monthly turnover modest; liquid universe."),
                o(RR, "MEDIUM", "Weak-price filter tilts to losers and value traps; check drawdown against the universe.")],
               "TEST", "Keep; the working-capital objection is answered by the preregistered child H72-14 (tested on evaluation data only)."),
    "H72-02": ([o(SE, "HIGH", "Post-earnings drift is the best-known anomaly; without analysts the surprise proxy is noisy and Q4 is missing."),
                o(QR, "MEDIUM", "Seasonal random walk surprises in 10-Q only cover three quarters a year."),
                o(EX, "MEDIUM", "One-month holding in smaller names raises cost per unit of signal."),
                o(SI, "LOW", "Useful as a replication control for the lab: if a known effect never shows, the lab may be too blunt.")],
               "TEST", "Low novelty; eligible but expected to rank low."),
    "H72-03": ([o(SI, "LOW", "Funding source separates confident buybacks from cosmetic ones."),
                o(FA, "HIGH", "Share counts are per class and per registrant (FB63.1 lesson); a drop can be a class reporting artefact."),
                o(QR, "MEDIUM", "Net issuance is a known factor; needs alpha beyond size/value."),
                o(SE, "MEDIUM", "Buybacks cluster at cycle peaks, when cash is plentiful."),
                o(RR, "LOW", "Large mature firms; drawdowns likely near the market.")],
               "TEST", "Keep; require both the cover-page count and diluted shares to fall."),
    "H72-04": ([o(SI, "LOW", "Equity holders capture the reduction in distress cost."),
                o(FA, "MEDIUM", "Debt can fall through asset sales or reclassification to leases; check OCF stays intact."),
                o(SE, "MEDIUM", "Firms delever because lenders force them: a sign of stress, not health."),
                o(QR, "MEDIUM", "Debt concepts vary across filers (long-term vs current, leases)."),
                o(RR, "MEDIUM", "Energy and materials dominate deleveraging after 2016; sector concentration risk.")],
               "TEST", "Keep."),
    "H72-05": ([o(SI, "LOW", "Separates flow-driven crashes from broken businesses using only filed facts."),
                o(SE, "HIGH", "The market often knows bad news before filings; a 30% fall may be information, not pressure."),
                o(FA, "MEDIUM", "Annual revenue and OCF are stale by up to a year when the crash happens."),
                o(EX, "MEDIUM", "Crashed stocks have wider spreads; costs bite."),
                o(RR, "HIGH", "Tail risk: falling knives (2020, 2022) and possible clustering in one sector.")],
               "TEST", "Keep; the control arm (crashed stocks without the filter) decides whether the fundamental filter adds anything."),
    "H72-06": ([o(SI, "LOW", "Supply response is the slow variable investors ignore."),
                o(QR, "HIGH", "Industries, not stocks, are the independent bets: about a dozen industries a month, strongly correlated."),
                o(SE, "MEDIUM", "Low capex can mean secular decline (no reason to invest)."),
                o(RR, "HIGH", "Energy/materials concentration; commodity prices drive the result."),
                o(EX, "LOW", "Holds whole industries: liquid and diversified across names.")],
               "TEST", "Keep; report sector concentration and industry count beside every result."),
    "H72-07": ([o(QR, "HIGH", "No dated supplier-customer links in approved sources; BOT 2's network documents today's links for one industry.")],
               "NEEDS DATA", "Customer links from 10-K disclosures, dated, would be needed (request to BOT 1)."),
    "H72-08": ([o(SE, "HIGH", "A within-industry version of the dead H-040 (quality + value + free cash flow)."),
                o(QR, "HIGH", "The researcher has already seen FB40's yearly results for the quality/value/FCF composite (2017-2026): any test here "
                   "is contaminated by that look."),
                o(SI, "LOW", "Industry-relative value is a real practitioner method.")],
               "REJECT", "Duplicate of a dead, already-seen factor family; testing it again invites data mining."),
    "H72-09": ([o(QR, "HIGH", "Two independent rate-shock episodes (2018, 2022) inside the data: no power to separate regimes."),
                o(SE, "MEDIUM", "Interest-rate hedging and fixed-rate debt blunt the mechanism.")],
               "REJECT", "Not falsifiable with the available history; revisit with prospective data."),
    "H72-10": ([o(SI, "LOW", "Costly signal of durable cash flow."),
                o(QR, "HIGH", "Few initiations per year in a 1,000-stock universe: small sample."),
                o(FA, "MEDIUM", "PaymentsOfDividends may include preferred dividends; zero vs missing tags are ambiguous."),
                o(SE, "MEDIUM", "Initiations cluster near cycle peaks.")],
               "TEST", "Eligible only if the sample rule passes."),
    "H72-11": ([o(EX, "HIGH", "Weekly round trips at 10-30 bp each in the bottom decile of returns: costs likely exceed any reversal."),
                o(SE, "MEDIUM", "Short-term reversal is known and competed for by market makers."),
                o(QR, "MEDIUM", "Related dead ideas: H-022 gap fade, H-029 RSI reversion (index level).")],
               "TEST", "Eligible; the execution test decides it."),
    "H72-12": ([o(QR, "HIGH", "Same mechanism as H72-05 (losers with intact fundamentals): testing both doubles the trials for one idea."),
                o(SI, "LOW", "Margin turn is a different filter than H72-05's.")],
               "MERGE", "Merged into H72-05 as a recorded variant idea; not tested separately in this challenge."),
    "H72-13": ([o(SI, "LOW", "Incentive framing: adjusted EPS hides a real cost."),
                o(RR, "MEDIUM", "An avoid list in a long-only system gains little; the test is whether the decile trails."),
                o(QR, "MEDIUM", "Tech concentration; must control for growth/size."),
                o(SE, "MEDIUM", "SBC may buy real talent and growth.")],
               "TEST", "Keep as an avoid-list hypothesis."),
    "H72-14": ([o(QR, "MEDIUM", "Fewer firms qualify (two improving years and clean working capital)."),
                o(SE, "LOW", "Answers H72-01's main objection rather than fitting H72-01's results.")],
               "CHILD", "Preregistered revision of H72-01, written before H72-01 was tested; tested on the evaluation window only."),
    "H72-15": ([o(SI, "LOW", "Uses BOT 1's verified registry; a structural incentive (promote, warrants, earnouts) explains it."),
                o(QR, "HIGH", "Almost all combinations close in 2020-2021: the development window has too few cases; one boom cohort."),
                o(SE, "MEDIUM", "The 2021 bust may be the whole effect."),
                o(RR, "LOW", "An avoid list: no position risk.")],
               "TEST", "No free parameters: eligible for a single preregistered evaluation if development has too few cases."),
    "H72-16": ([o(QR, "HIGH", "Form 4 transactions are not parsed and were dropped from the cached submissions.")],
               "NEEDS DATA", "Request to BOT 1: parsed Form 4 open-market purchases with acceptance times."),
    "H72-17": ([o(QR, "HIGH", "No free dated index membership.")], "NEEDS DATA", "No approved source."),
    "H72-18": ([o(QR, "HIGH", "The mirror image of H72-01 (falling cash with rising revenue): a separate test doubles trials on one mechanism."),
                o(SI, "LOW", "BOT 2's method note is a sound accounting observation.")],
               "MERGE", "Measured as H72-01's control arm (the low-cash-conversion side), not as its own strategy."),
    "H72-19": ([o(QR, "HIGH", "Consensus estimates are paid data; the owner's rule forbids buying data.")], "NEEDS DATA", "Not available."),
}


def review(cid: str) -> dict:
    c = I.by_id()[cid]
    obj, verdict, why = REVIEWS[cid]
    ok, missing = I.testable(c)
    if not ok and verdict == "TEST":
        verdict, why = "NEEDS DATA", f"missing inputs: {missing}"
    return {"hypothesis": cid, "label": LABEL, "objections": obj, "high_objections": sum(1 for x in obj if x["severity"] == "HIGH"),
            "data_check": {"testable": ok, "missing": missing}, "committee": {"verdict": verdict, "why": why}}


def all_reviews() -> list:
    return [review(c["id"]) for c in I.CARDS]
