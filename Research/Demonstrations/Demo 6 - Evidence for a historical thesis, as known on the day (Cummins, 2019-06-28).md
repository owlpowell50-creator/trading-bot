---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb68/demos.py
tags:
  - type/case-study
---

# Demo 6 - Evidence for a historical thesis, as known on the day (Cummins, 2019-06-28)

**Question.** Retrieve the evidence for and against an investment in Cummins as of 28 June 2019

**Method chosen by the router:** INDUSTRIAL

**Notes the retriever returned:** [[Cummins Inc (CMI)]] · [[A zero in a revenue tag can hide the real revenue under another concept]] · [[Demonstrations]] · [[Lesson - information leakage - every source must be dated before the decision, to the minute]] · [[Why FB64 approved no investments]]

## Result

| Line | Stance | Evidence as sealed |
|---|---|---|
| fundamental | SUPPORTIVE | revenue growth -0.6%, -8.4%, +16.7%, +16.4% (fiscal years to 2018-12-31, filed 2019-02-11); net margin 9.03%, 7.69%, 8.32%, 4.87%, 9.20%; operating cash flow / net income |
| technical | SUPPORTIVE | weekly trend bullish, daily trend bullish (weekly bullish / daily bullish); weekly trend: bullish - SMA30 (weekly): close 171.34 vs 154.1117, slope 1.785%; higher highs a |
| news | NEUTRAL | 0 stories in the 180 days before the cutoff (0 in the last 30); headlines carry no direction here (no 2025 news classifier exists); 8-K filings in the last 90 days: 3: 20 |
| track record | NEGATIVE | NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04): mean excess over SPY -3.5 |
| research challenges | Quantitative support for the approach |  |

| Metric (as of 2019-06-28) | Value | Source |
|---|---|---|
| revenue | $23.77bn | `Revenues` 0000026172-19-000009 |
| revenue growth | 0.164 | `Revenues` 0000026172-19-000009; `Revenues` 0000026172-19-000009 |
| operating margin | 0.117 | `OperatingIncomeLoss` 0000026172-19-000009; `Revenues` 0000026172-19-000009 |
| free cash flow | $1.67bn | `NetCashProvidedByUsedInOperatingActivities` 0000026172-19-000009; `PaymentsToAcquirePropertyPlantAndEquipment` 0000026172-19-000009 |
| debt to ebitda | 0.483 | `DebtAndCapitalLeaseObligations` 0000026172-19-000009; `OperatingIncomeLoss` 0000026172-19-000009; `DepreciationDepletionAndAmortization` 0000026172-19-000009 |

## Independent check

every metric uses facts filed on or before 2019-06-28 (Statements as_of filter; contradiction check K5 found no later filing cited)

## Before and after

before: the decision record held the evidence but no note could retrieve it by question; after: the retriever returns the case's company note, the sector note and the rejection analysis; support (fundamental and technical) and the decisive objection (a negative track record) side by side

## Evidence still missing

third-party news (the newswire archive starts May 2026); analyst expectations

## Related

[[00 - Financial Brain 68.0 Vault Intelligence Command Center]] · [[Why FB64 approved no investments]]
