---
categories:
  - "[[Research]]"
type: lab
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
company: "NVDA"
tags:
  - type/case-study
  - domain/methods
---

# Research lab - NVDA - ten perspectives

> [!warning] ten deterministic perspectives by one author over the same data: different methods, not independent validation.

**Question.** Is the latest fiscal year's earnings change a guide to next year's? (fiscal year ended 2026-01-25)

**Reading.** 3 perspectives support, 4 oppose, 2 uncertain; the disagreement is kept: the forensic and base-rate views say this year's change is not a guide

| Perspective | Method | Stance | Claim | Cannot answer |
|---|---|---|---|---|
| fundamental investor | own ten-year record: margins, return on assets, cash conversion (10-K) | SUPPORTS | net income +64.7% and operating cash flow +60.3% in fiscal 2026: they move together | why customers pay (pricing, retention are not in XBRL) |
| behavioral economist | price against fundamentals (TITAN), BOT 1's consensus interface where it covers the company | OPPOSES | price -22.4% over 252 days, -41.9% from its high (to 2026-12-04) / fiscal 2026: revenue +65.5%, operating cash flow +60.3% / net income +64.7% in fiscal 2026; P/E 28.33; 252-day return -22.4% | credible pre-event estimates: BOT 1's FB57 consensus interface covers only NVDA, COST and V (one point-in-time estimate); for other companies 'expected' cannot be measured |
| macroeconomic strategist | sector sensitivities to macro factors (TITAN monthly regressions) | SUPPORTS | Information Technology: no strong macro sensitivity in TITAN's regressions | next year's rates and economy (FB71 does not forecast them) |
| forensic accountant | accruals (net income - operating cash flow), one-off items, first-filed vs latest figures | OPPOSES | accruals +8.4% of assets (top-quintile territory; T3: such earnings fade) | the note text behind each item (10-K footnotes) |
| industry specialist | sub-industry medians the same fiscal year (FB71 panel); FB68 sector notes | OPPOSES | revenue +65.5% vs sub-industry median +22.4% (14 peers, Semiconductors): an outlier, so company-specific causes dominate | segment-level comparisons (segments are mostly not in XBRL) |
| contrarian investor | base rates from out-of-time company-years (calibration.json) | OPPOSES | return on assets 58.1%: companies at this level saw it fall the next year in about 61% of cases | whether this company is the exception (that needs a specific reason) |
| technological futurist | five-year revenue share inside the sub-industry; R&D intensity (10-K) | SUPPORTS | share of S&P 500 Semiconductors revenue: 6.4% in fiscal 2021 -> 50.9% in fiscal 2026 (15 companies) / research spending 8.6% of revenue (sub-industry median 17.2%) | the products' cost curves and adoption (not in XBRL) |
| historical researcher | the company's own history (first-filed 10-Ks) and the lessons registry | UNCERTAIN | worst net income change on record: -103.8% in fiscal 2009 (16 years); lessons: before keeping an earnings-versus-cash idea, separate one-off items (operating residual, b; before keeping an earnings-versus-cash idea, sepa | how this cycle differs from the recorded ones |
| systems thinker | graph links touching the sector or sub-industry, with their evidence levels | UNCERTAIN | cloud spenders' capital spending -> semiconductors (MEASURED); capex slowdown -> semiconductors (ANECDOTE) | feedback loops the graph does not hold |

## Skeptical scientist's audit

- fundamental investor: 6 figures naming their filing; no base rate: how often does agreement between earnings and cash continue?
- behavioral economist: 3 figures naming their filing; none found
- macroeconomic strategist: 0 figures naming their filing; a stance with no figure that names its filing
- forensic accountant: 3 figures naming their filing; none found
- industry specialist: 1 figures naming their filing; a stance resting on one figure
- contrarian investor: 2 figures naming their filing; none found
- technological futurist: 2 figures naming their filing; none found
- historical researcher: 0 figures naming their filing; none found
- systems thinker: 0 figures naming their filing; none found

## Disagreements kept

- fundamental investor (net income +64.7% and operating cash flow +60.3% in fiscal 2026: they move together) vs behavioral economist (price -22.4% over 252 days, -41.9% from its high (to 2026-12-04) / fiscal 2026: revenue +6)
- fundamental investor (net income +64.7% and operating cash flow +60.3% in fiscal 2026: they move together) vs forensic accountant (accruals +8.4% of assets (top-quintile territory; T3: such earnings fade))
- fundamental investor (net income +64.7% and operating cash flow +60.3% in fiscal 2026: they move together) vs industry specialist (revenue +65.5% vs sub-industry median +22.4% (14 peers, Semiconductors): an outlier, so co)
- fundamental investor (net income +64.7% and operating cash flow +60.3% in fiscal 2026: they move together) vs contrarian investor (return on assets 58.1%: companies at this level saw it fall the next year in about 61% of )
- macroeconomic strategist (Information Technology: no strong macro sensitivity in TITAN's regressions) vs behavioral economist (price -22.4% over 252 days, -41.9% from its high (to 2026-12-04) / fiscal 2026: revenue +6)
- macroeconomic strategist (Information Technology: no strong macro sensitivity in TITAN's regressions) vs forensic accountant (accruals +8.4% of assets (top-quintile territory; T3: such earnings fade))

## Unresolved

- credible pre-event estimates: BOT 1's FB57 consensus interface covers only NVDA, COST and V (one point-in-time estimate); for other companies 'expected' cannot be measured
- feedback loops the graph does not hold
- how this cycle differs from the recorded ones
- next year's rates and economy (FB71 does not forecast them)
- segment-level comparisons (segments are mostly not in XBRL)
- the note text behind each item (10-K footnotes)
- the products' cost curves and adoption (not in XBRL)
- whether this company is the exception (that needs a specific reason)
- why customers pay (pricing, retention are not in XBRL)

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Review of BOT 1's FD-70 discovery ideas]]
