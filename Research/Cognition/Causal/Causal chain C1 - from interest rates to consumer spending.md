---
categories:
  - "[[Research]]"
type: causal chain
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
chain: "C1"
spec_hash: "53f53cc9281ffcd8"
tags:
  - type/research
  - domain/macro
---

# Causal chain C1 - from interest rates to consumer spending

> [!info] Registered before measuring (spec hash `53f53cc9281ffcd8`, measured 2026-12-07T23:22:43+00:00 UTC). Each link keeps its own evidence level: DOCUMENTED MECHANISM (explained, not measured here), MEASURED RELATIONSHIP (an association with its confounder controlled) or SPECULATIVE. A chain is no stronger than its weakest link.

## Links

| Link | From -> to | Verdict | Level | P(supported) stated before | Measured | Timing and reverse causality | Documented mechanism |
|---|---|---|---|---|---|---|---|
| C1-L1 | interest rates -> financing costs | SUPPORTED | MEASURED RELATIONSHIP | 0.9 | change_2021_2024_pp 0.7469 | - | the 2022-2023 tightening cycle raised market rates; companies pay the new rate only as debt matures or floats (see [[Interest-rate changes reach every sector through a different channel]]) |
| C1-L2 | financing costs -> corporate investment | WEAK | MEASURED RELATIONSHIP | 0.35 | spearman -0.0655; partial_given_revenue_growth -0.0396; n 265 | - | a higher cost of capital lowers the value of new projects (corporate finance) |
| C1-L3 | corporate investment -> supplier revenue | SUPPORTED | MEASURED RELATIONSHIP | 0.6 | same_year_corr 0.6398; partial_given_other_revenue_growth 0.2717; n_years 14 | leads: cause->effect -0.0306, effect->cause 0.1318 | one company's capex is a capital-goods maker's revenue (T4 for cloud spenders and chip makers) |
| C1-L4 | supplier revenue -> employment | SUPPORTED | MEASURED RELATIONSHIP | 0.4 | corr -0.5096; corr_without_2020 -0.5645; partial_given_other_revenue_growth -0.2407; n_years 14 | leads: cause->effect -0.0743, effect->cause 0.3782 (REVERSE CAUSALITY FLAG) | lower orders lead to lower hiring and layoffs |
| C1-L5 | employment -> consumer spending | WEAK | MEASURED RELATIONSHIP | 0.45 | corr -0.4109; corr_without_2020 -0.8168; partial_given_other_revenue_growth -0.0409; n_years 14 | leads: cause->effect 0.5301, effect->cause -0.0738 | household income from work funds most consumer spending |

## Measurements as registered

- **C1-L1** S&P 500 non-financial companies' implied borrowing rate (interest expense / average total debt, aggregated over companies reporting both years) by fiscal year 2016-2025. Supported if the fiscal-2024 implied rate exceeds fiscal 2021's by at least 0.5 percentage points and rises in more than one year after 2021 (gradual repricing); contradicted if the implied rate in fiscal 2024 is not above fiscal 2021's.
- **C1-L2** across S&P 500 non-financial companies with debt: Spearman correlation between the change in implied borrowing rate (fiscal 2021 -> 2023) and capex growth (fiscal 2021 -> 2024); partial correlation controlling for revenue growth over the same years. Supported if both the correlation and the partial correlation at or below -0.10 with at least 150 companies; contradicted if the partial correlation at or above +0.10.
- **C1-L3** yearly growth of capex by S&P 500 non-financial companies outside the supplier sub-industries vs revenue growth of the capital-goods supplier sub-industries (constant composition, 2012-2025); same year and one-year lags both ways. Supported if same-year correlation at least 0.5; contradicted if same-year correlation below 0.
- **C1-L4** supplier revenue growth (as C1-L3) vs the change in the yearly average of US initial jobless claims (FRED ICSA), 2012-2025; also without 2020. Supported if correlation at or below -0.5 both with and without 2020; contradicted if correlation above 0 without 2020.
- **C1-L5** change in the yearly average of initial claims vs revenue growth of S&P 500 Consumer Discretionary and Consumer Staples companies (constant composition), 2012-2025; also without 2020. Supported if correlation at or below -0.5 both with and without 2020; contradicted if correlation above 0 without 2020.

## Counterexamples

- C1-L4: 2015: -6.5% vs -9.8%; 2016: -7.2% vs -5.7%; 2023: +9.7% vs +4.2%
- C1-L5: 2023: +4.2% vs +7.3%

## Reading

Companies' borrowing costs rose slowly and far less than market rates: the implied rate on S&P 500 non-financial debt went from 3.72% in fiscal 2021 to 4.46% in fiscal 2024 (it was still falling in 2022), because most debt is long-term and fixed. Across 265 companies, a larger rise in borrowing cost did not go with weaker capex (Spearman -0.0655, -0.0396 after revenue growth); capex followed revenue (Spearman 0.4423). So in this cycle the chain breaks at its second link for large companies. The later links are business-cycle co-movements: they weaken sharply once the rest of the economy's revenue is controlled for, and jobless claims lead supplier revenue rather than follow it.

Investigation: [[INV71-0038 Causal chain C1 Interest rates - financing costs - corporate]]

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[Cross-domain reasoning graph]]
- [[Interest-rate changes reach every sector through a different channel]]
- [[How interest rates reach a utility]]
