---
categories:
  - "[[Research]]"
tags:
  - domain/methods
  - type/research
created: 2026-12-06
source: tools/fb68/verdicts.py
version: fb68-verdicts-1
---

# Research verdicts for the FB64 decisions

> [!summary]
> FB64's CIO said "no buy" 79 times. Read from the sealed records, those were five different things: **6 data integrity failures, 0 cases of insufficient evidence, 32 unattractive opportunities, 14 potentially attractive opportunities, and 27 cases where the research was neutral or mixed and the decision rested on the strategy not being validated.** 78 of the 79 cases carry the "strategy not validated" label as well, which is why no category on its own explains zero buys.

This note adds labels to the record; it changes nothing. Each original historical decision is copied unchanged from `data/fb64/cases/<case>/decision/decision.json`. The rules are fixed in `tools/fb68/verdicts.py` (version fb68-verdicts-1) and never read an outcome. See [[Why FB64 approved no investments]] for the gate-by-gate cascade and [[Financial data defect registry]] for the defects.

## The five verdicts

| Verdict | Primary | Cohort A | Cohort B | Cases carrying the label |
|---|---|---|---|---|
| DATA INTEGRITY FAILURE | 6 | 2 | 4 | 6 |
| INSUFFICIENT EVIDENCE | 0 | 0 | 0 | 0 |
| UNATTRACTIVE OPPORTUNITY | 32 | 9 | 23 | 35 |
| POTENTIALLY ATTRACTIVE OPPORTUNITY | 14 | 3 | 11 | 14 |
| STRATEGY NOT VALIDATED | 27 | 2 | 25 | 78 |

Precedence for the primary verdict: DATA INTEGRITY FAILURE > INSUFFICIENT EVIDENCE > UNATTRACTIVE OPPORTUNITY > POTENTIALLY ATTRACTIVE OPPORTUNITY > STRATEGY NOT VALIDATED. A case whose data could not be trusted is a data failure first, even when the research also leaned one way.

Research view (what the non-quant analysts said, before any gate): FAVOURABLE 19, MIXED 6, NEUTRAL 17, UNFAVOURABLE 35, UNKNOWN 2.

## What the labels show the CIO

- **Strategy validation is the binding constraint.** 78 of 79 cases had no validated edge on their date. 14 cases were potentially attractive on the research; the strategy gate stopped them first. Only 4 of those (FB64-A-2017-03-31-XLY CAKE, FB64-B-2019-06-28-XLI CMI, FB64-B-2020-12-31-XLV ABBV, FB64-B-2021-06-30-XLK EPAM) had the two supportive lines that gate G6 also asks for; the rest had one, because the news and exposure lines are never supportive by construction (see [[Why FB64 approved no investments]]). A rule that makes those buys is a strategy change, which needs its own validation and the owner (FB65 challenger CH-1 was inconclusive on cohort B).
- **Data failures are few but real.** 6 cases: an engine crash on a pre-revenue company, a zero-revenue tag, a revenue concept missing from the map, stale price bars, and price moves the risk officer could not confirm. FB68's research layer repairs the revenue cases (below); the price checks belong to BOT 1 and BOT 3.
- **A sector method mismatch touched 7 cases** (Utilities 7): an industrial net debt / EBITDA threshold raised a HIGH challenge against regulated utilities. See [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]].
- **The quarterly freshness flag is a false alarm in 11 of 12 cases where it fired:** it counts 10-Q quarters only, so a company whose 10-K covers a later period than its last 10-Q is flagged as stale. It is MEDIUM severity and decided nothing; reported to BOT 3.
- **Point-in-time check:** 0 sourced values in the 79 records were filed after their decision time.
- **Engine defect:** 5 cases carry the stop-rounding veto (a few cents over the $500 risk limit); in none was it the decisive gate.

## Corrected research replays

Only where FB68's research layer repairs the defect that touched a case. The decision column says what the gate order gives; BOT 3's engine was not re-run, and no FB64 record changed. Decisions changed by a replay: **0**.

### FB64-A-2017-03-31-XLV (HCA)

- **Original historical decision:** NO TRADE — no active strategy with validated evidence trades this instrument (quant); agreement among the other analysts is not proof of an edge
- **Defect repaired in the research layer:** the patient-service and lease-income revenue concepts are on the FB68 concept list
- **Replay (profile HEALTH_CARE, latest fiscal year 2016-12-31):** revenue 2012 $33.01 bn (SalesRevenueServicesNet), 2013 $34.18 bn (SalesRevenueServicesNet), 2014 $36.92 bn (SalesRevenueServicesNet), 2015 $39.68 bn (HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts), 2016 $41.49 bn (HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts). 
- **FB68 metrics for 2016:** revenue $41.49 bn; operating cash flow $5.65 bn; free cash flow $2.89 bn; net margin +7.0%; revenue growth +4.6%
- **Values filed after the cutoff:** 0
- **Decision under replay:** NO TRADE (unchanged): whatever stance the corrected evidence gives, gate G3 (no validated edge on 2017-03-31) stops the decision before any later gate

### FB64-A-2017-09-29-XLV (INSM)

- **Original historical decision:** ERROR — ZeroDivisionError: float division by zero
- **Defect repaired in the research layer:** a company without meaningful revenue is routed to cash runway, burn and dilution
- **Replay (profile PRE_REVENUE_BIOTECH, latest fiscal year 2016-12-31):** revenue 2012 $0 (Revenues), 2013 $11.5 m (Revenues). Revenue is not meaningful: no revenue reported for the year ending 2016-12-31
- **FB68 metrics for 2016:** operating cash flow -$146.7 m; free cash flow -$150.9 m; rnd expense $122.7 m; cash and short investments $162.6 m; operating cash burn $146.7 m; runway 1.11 years; share count growth +23.6%
- **Values filed after the cutoff:** 0
- **Decision under replay:** NO TRADE (unchanged): whatever stance the corrected evidence gives, gate G3 (no validated edge on 2017-09-29) stops the decision before any later gate

### FB64-B-2020-06-30-XLI (FLS)

- **Original historical decision:** INSUFFICIENT EVIDENCE — missing evidence: fundamental
- **Defect repaired in the research layer:** a zero in a revenue tag is skipped when another revenue concept holds the real figure
- **Replay (profile INDUSTRIAL, latest fiscal year 2019-12-31):** revenue 2015 $4.56 bn (SalesRevenueNet), 2016 $3.99 bn (RevenueFromContractWithCustomerExcludingAssessedTax), 2017 $3.66 bn (RevenueFromContractWithCustomerExcludingAssessedTax), 2018 $3.83 bn (RevenueFromContractWithCustomerExcludingAssessedTax), 2019 $3.94 bn (RevenueFromContractWithCustomerExcludingAssessedTax). 
- **FB68 metrics for 2019:** revenue $3.94 bn; operating cash flow $312.7 m; free cash flow $246.6 m; net margin +6.4%; gross margin +32.8%; operating margin +10.3%; revenue growth +2.9%
- **Values filed after the cutoff:** 0
- **Decision under replay:** NO TRADE (unchanged): whatever stance the corrected evidence gives, gate G3 (no validated edge on 2020-06-30) stops the decision before any later gate


New validation experiments started: **0** (a new experiment needs the owner's grant; see the FB67 readiness gate).

## Outcomes by verdict (description only)

Attached after every verdict was fixed. This is not a validation and changes no rule; cohort B is the frozen evaluation cohort, and cohort C is not read.

| Cohort | Primary verdict | Cases | Mean excess vs SPY | Median | Beat SPY |
|---|---|---|---|---|---|
| A | DATA INTEGRITY FAILURE | 1 | -22.0% | -22.0% | 0 |
| A | UNATTRACTIVE OPPORTUNITY | 9 | -2.2% | -0.5% | 4 |
| A | POTENTIALLY ATTRACTIVE OPPORTUNITY | 3 | -12.1% | -19.9% | 1 |
| A | STRATEGY NOT VALIDATED | 2 | +75.9% | +75.9% | 1 |
| B | DATA INTEGRITY FAILURE | 4 | +11.2% | -6.4% | 2 |
| B | UNATTRACTIVE OPPORTUNITY | 23 | +9.7% | -0.5% | 10 |
| B | POTENTIALLY ATTRACTIVE OPPORTUNITY | 11 | -9.0% | -17.9% | 3 |
| B | STRATEGY NOT VALIDATED | 25 | +1.2% | -4.0% | 10 |

## Every case

| Case | Symbol | Decisive gate | Primary verdict | Research view | First evidence |
|---|---|---|---|---|---|
| FB64-A-2017-03-31-XLB | LYB | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 0 formation months with closed trades before 2017-03-31 (minimum 24) |
| FB64-A-2017-03-31-XLE | MTDR | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 0 formation months with closed trades before 2017-03-31 (minimum 24) |
| FB64-A-2017-03-31-XLI | DAN | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 0 formation months with closed trades before 2017-03-31 (minimum 24) |
| FB64-A-2017-03-31-XLK | XYZ | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE: 0 formation months with closed trades before 2017-03-31 (minimum 24) |
| FB64-A-2017-03-31-XLP | TSN | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 0 formation months with closed trades before 2017-03-31 (minimum 24) |
| FB64-A-2017-03-31-XLU | AEP | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 0 formation months with closed trades before 2017-03-31 (minimum 24) |
| FB64-A-2017-03-31-XLV | HCA | G3 | DATA INTEGRITY FAILURE | FAVOURABLE | the statements looked stale because the revenue concept the company switched to was not on the concept map; NO VALIDATED EDGE: 0 formation months with closed trades before 2017-03-31 (minimum 24) |
| FB64-A-2017-03-31-XLY | CAKE | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental, technical; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE: 0 formation months with closed trades before 2017-03-31 (minimum 24) |
| FB64-A-2017-09-29-XLB | NUE | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 5 formation months with closed trades before 2017-09-29 (minimum 24) |
| FB64-A-2017-09-29-XLE | HAL | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 5 formation months with closed trades before 2017-09-29 (minimum 24) |
| FB64-A-2017-09-29-XLI | DCI | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE: 5 formation months with closed trades before 2017-09-29 (minimum 24) |
| FB64-A-2017-09-29-XLK | AOS | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE: 5 formation months with closed trades before 2017-09-29 (minimum 24) |
| FB64-A-2017-09-29-XLP | HAIN | G2 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 5 formation months with closed trades before 2017-09-29 (minimum 24) |
| FB64-A-2017-09-29-XLU | D | G3 | STRATEGY NOT VALIDATED | FAVOURABLE | NO VALIDATED EDGE: 5 formation months with closed trades before 2017-09-29 (minimum 24) |
| FB64-A-2017-09-29-XLV | INSM | G0 | DATA INTEGRITY FAILURE | UNKNOWN | the CIO engine stopped with an error on this company's data (ZeroDivisionError: float division by zero) |
| FB64-A-2017-09-29-XLY | WSM | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 5 formation months with closed trades before 2017-09-29 (minimum 24) |
| FB64-B-2018-12-31-XLB | EL | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| FB64-B-2018-12-31-XLC | TDS | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| FB64-B-2018-12-31-XLE | HP | G3 | STRATEGY NOT VALIDATED | MIXED | NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| FB64-B-2018-12-31-XLI | GM | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| FB64-B-2018-12-31-XLK | GDDY | G3 | STRATEGY NOT VALIDATED | MIXED | NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| FB64-B-2018-12-31-XLP | KDP | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| FB64-B-2018-12-31-XLU | OKE | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| FB64-B-2018-12-31-XLV | HAE | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| FB64-B-2018-12-31-XLY | CZR | G3 | STRATEGY NOT VALIDATED | FAVOURABLE | NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| FB64-B-2019-06-28-XLB | NEM | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04): mean excess over SPY -3.50% per trade, t = -2. |
| FB64-B-2019-06-28-XLC | NWSA | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04): mean excess over SPY -3.50% per trade, t = -2.12, halve |
| FB64-B-2019-06-28-XLE | RRC | G2 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04): mean excess over SPY -3.50% per trade, t = -2. |
| FB64-B-2019-06-28-XLI | CMI | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental, technical; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017- |
| FB64-B-2019-06-28-XLK | RNG | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04): mean excess over SPY -3.50% per trade, t = -2.12, halve |
| FB64-B-2019-06-28-XLP | SAM | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04): mean excess over SPY -3.50% per trade, t = -2.12, halve |
| FB64-B-2019-06-28-XLU | WTRG | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04): mean excess over SPY -3.50% per trade, t = -2.12, halve |
| FB64-B-2019-06-28-XLV | BMY | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04 |
| FB64-B-2019-06-28-XLY | GAP | G3 | STRATEGY NOT VALIDATED | MIXED | NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04): mean excess over SPY -3.50% per trade, t = -2.12, halve |
| FB64-B-2019-12-31-XLB | HUN | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11): mean excess over SPY -4.23% per trade, t = -2.32, halve |
| FB64-B-2019-12-31-XLC | OPTU | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11): mean excess over SPY -4.23% per trade, t = -2. |
| FB64-B-2019-12-31-XLE | SM | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11 |
| FB64-B-2019-12-31-XLI | KEX | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11): mean excess over SPY -4.23% per trade, t = -2.32, halve |
| FB64-B-2019-12-31-XLK | SABR | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11 |
| FB64-B-2019-12-31-XLP | PEP | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11): mean excess over SPY -4.23% per trade, t = -2.32, halve |
| FB64-B-2019-12-31-XLU | NEE | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11): mean excess over SPY -4.23% per trade, t = -2. |
| FB64-B-2019-12-31-XLV | TNDM | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11): mean excess over SPY -4.23% per trade, t = -2.32, halve |
| FB64-B-2019-12-31-XLY | SHW | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11): mean excess over SPY -4.23% per trade, t = -2. |
| FB64-B-2020-06-30-XLB | HWM | G3 | DATA INTEGRITY FAILURE | UNFAVOURABLE | the risk officer could not confirm 1 large one-day price move(s) (2020-03-24); the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 form |
| FB64-B-2020-06-30-XLC | CCOI | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 formation months (2017-03..2020-05 |
| FB64-B-2020-06-30-XLE | OVV | G1 | DATA INTEGRITY FAILURE | UNFAVOURABLE | the technical analyst rejected the price bars as stale data; the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 formation months (2017 |
| FB64-B-2020-06-30-XLI | FLS | G1 | DATA INTEGRITY FAILURE | UNKNOWN | the fundamental line was missing because of a revenue-concept defect (ZERO_REVENUE_PICKED); NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 formation months (2017-03..202 |
| FB64-B-2020-06-30-XLK | AYI | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 formation months (2017-03..2020-05): mean excess over SPY -0.85% per trade, t = -0. |
| FB64-B-2020-06-30-XLP | KDP | G3 | STRATEGY NOT VALIDATED | FAVOURABLE | NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 formation months (2017-03..2020-05): mean excess over SPY -0.85% per trade, t = -0.86, halve |
| FB64-B-2020-06-30-XLU | AEP | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 formation months (2017-03..2020-05): mean excess over SPY -0.85% per trade, t = -0. |
| FB64-B-2020-06-30-XLV | GILD | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 formation months (2017-03..2020-05): mean excess over SPY -0.85% per trade, t = -0.86, halve |
| FB64-B-2020-06-30-XLY | AN | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 formation months (2017-03..2020-05): mean excess over SPY -0.85% per trade, t = -0. |
| FB64-B-2020-12-31-XLB | NUE | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017-03..2020-11): mean excess over SPY -3.79% per trade, t = -2. |
| FB64-B-2020-12-31-XLC | FOXA | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017-03..2020-11): mean excess over SPY -3.79% per trade, t = -2. |
| FB64-B-2020-12-31-XLE | HP | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017-03..2020-11): mean excess over SPY -3.79% per trade, t = -2. |
| FB64-B-2020-12-31-XLI | AAL | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017-03..2020-11 |
| FB64-B-2020-12-31-XLK | FFIV | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017-03..2020-11): mean excess over SPY -3.79% per trade, t = -2.56, halve |
| FB64-B-2020-12-31-XLP | HSY | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017-03..2020-11): mean excess over SPY -3.79% per trade, t = -2.56, halve |
| FB64-B-2020-12-31-XLU | VST | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017-03..2020-11 |
| FB64-B-2020-12-31-XLV | ABBV | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental, technical; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017- |
| FB64-B-2020-12-31-XLY | HLF | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017-03..2020-11): mean excess over SPY -3.79% per trade, t = -2. |
| FB64-B-2021-06-30-XLB | LIN | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017-03..2021-05): mean excess over SPY -5.81% per trade, t = -3. |
| FB64-B-2021-06-30-XLC | CHTR | G3 | STRATEGY NOT VALIDATED | FAVOURABLE | NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017-03..2021-05): mean excess over SPY -5.81% per trade, t = -3.56, halve |
| FB64-B-2021-06-30-XLE | VLO | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017-03..2021-05): mean excess over SPY -5.81% per trade, t = -3. |
| FB64-B-2021-06-30-XLI | ALK | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017-03..2021-05): mean excess over SPY -5.81% per trade, t = -3. |
| FB64-B-2021-06-30-XLK | EPAM | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental, technical; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017- |
| FB64-B-2021-06-30-XLP | MKC | G3 | STRATEGY NOT VALIDATED | MIXED | NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017-03..2021-05): mean excess over SPY -5.81% per trade, t = -3.56, halve |
| FB64-B-2021-06-30-XLU | PNW | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017-03..2021-05): mean excess over SPY -5.81% per trade, t = -3.56, halve |
| FB64-B-2021-06-30-XLV | XRAY | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017-03..2021-05): mean excess over SPY -5.81% per trade, t = -3. |
| FB64-B-2021-06-30-XLY | GME | G1 | DATA INTEGRITY FAILURE | UNFAVOURABLE | the technical analyst rejected the price bars as stale data; the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017 |
| FB64-B-2021-12-31-XLB | MOS | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11): mean excess over SPY -4.99% per trade, t = -3. |
| FB64-B-2021-12-31-XLC | NWSA | G3 | STRATEGY NOT VALIDATED | MIXED | NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11): mean excess over SPY -4.99% per trade, t = -3.26, halve |
| FB64-B-2021-12-31-XLE | MUR | G2 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11): mean excess over SPY -4.99% per trade, t = -3. |
| FB64-B-2021-12-31-XLI | IR | G3 | STRATEGY NOT VALIDATED | NEUTRAL | NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11): mean excess over SPY -4.99% per trade, t = -3.26, halve |
| FB64-B-2021-12-31-XLK | ADSK | G3 | STRATEGY NOT VALIDATED | MIXED | NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11): mean excess over SPY -4.99% per trade, t = -3.26, halve |
| FB64-B-2021-12-31-XLP | MO | G3 | POTENTIALLY ATTRACTIVE OPPORTUNITY | FAVOURABLE | supportive line(s): fundamental; no negative line, no HIGH challenge, no contradiction; NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11 |
| FB64-B-2021-12-31-XLU | SO | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11): mean excess over SPY -4.99% per trade, t = -3. |
| FB64-B-2021-12-31-XLV | PODD | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11): mean excess over SPY -4.99% per trade, t = -3. |
| FB64-B-2021-12-31-XLY | FIVE | G3 | UNATTRACTIVE OPPORTUNITY | UNFAVOURABLE | the fundamental analysis was negative; NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11): mean excess over SPY -4.99% per trade, t = -3. |

## Related

- [[Why FB64 approved no investments]]
- [[Financial data defect registry]]
- [[Contradictions in the Brain's research]]
- [[A strategy's own backtest is the first evidence against it]]
- [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]
- [[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]]
- [[A stop-loss order fills at the next available price, not at the stop]]
