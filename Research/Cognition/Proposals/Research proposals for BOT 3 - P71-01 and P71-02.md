---
categories:
  - "[[Research]]"
type: proposal
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
tags:
  - type/strategy
  - domain/methods
---

# Research proposals for BOT 3 - P71-01 and P71-02

> [!warning] Requests for a test, not approvals. BOT 3 owns validation; nothing here claims a return.

## P71-01: Accrual reversal: companies whose earnings run furthest ahead of operating cash flow, tested for later returns

- **hypothesis:** H71-0005
- **status in fb71:** READY FOR FORMAL TESTING
- **fb71 evidence support:** HIGH
- **economic mechanism:** Accruals (receivables, inventory, deferred costs) reverse: profit recorded before cash arrives is partly given back when estimates are trued up.
- **relevant market:** US large caps: S&P 500 non-financial companies with assets of at least $1bn, on a point-in-time membership list (BOT 1's FB69.1 universe or BOT 3's), not today's members
- **testable prediction:** a portfolio of the lowest accrual quintile beats the highest accrual quintile, sector-neutral, over the 12 months after the 10-K is filed; the fundamental premise (weaker next-year earnings for high accruals) is already measured, the return is not
- **signal:** accruals = (net income - operating cash flow) / total assets, from the first-filed 10-K, dated by the filing's EDGAR acceptance time; quintiles within sector and year
- **required data:** ["first-filed 10-K values (FB69.1 / FB71 panel)", "EDGAR acceptance times", "point-in-time index membership (BOT 1)", "total-return prices for the 12 months after each filing (BOT 3's data)", "borrow availability and cost for the short side (NOT in any allowed source)"]
- **investment horizon:** 12 months from the filing; annual rebalancing
- **fundamental evidence:** {"T3": "top quintile -0.18% vs bottom +2.75% median next-year change in net income / assets (4919 company-years)", "T8": "negative within 3 of 3 return-on-assets bands (not just profit mean reversion)", "X1 time": "negative in both halves: -0.0191 (2011-16), -0.0409 (2017-24)", "X2 placebo": "actual -0.0293 vs shuffled 5th percentile -0.0030", "X3 investment": "negative in all three asset-growth terciles; correlation of accruals with asset growth +0.013", "X4 sector": "pooled sector-neutral -0.0217; negative in 9 of 9 sectors", "X5 definition": "average-asset scaling -0.0262", "X9 one-offs": "-0.0247 without the 620 company-years carrying a one-off item", "company-level skill": "quintile probabilities fitted on 2011-2016 predicted 2018-2023 earnings falls with Brier 0.2292 vs 0.2379 for the base rate (skill +3.6%): real but small per company"}
- **alternative explanations:** ["mean reversion of unusually high or low profits", "one-off gains inflate accruals and fall away mechanically (X9 says this is not the whole effect)", "the price may already reflect the reversal (published in 1996)"]
- **falsification:** no sector-neutral return difference after costs on a point-in-time universe in a pre-registered look at data FB71 never used; or a difference explained by value, investment, profitability and momentum exposures (BOT 3's FB72 found such exposures dominated its related ideas)
- **expected limitations:** ["the price effect is untested by FB71", "the company-level signal is weak (skill a few per cent over the base rate), so it needs many names", "fundamentals come from today's S&P 500 members (survivorship) until BOT 3 re-runs them point in time", "results may differ after 2024 (the test window ends there)"]
- **transaction costs:** {"annual_turnover_estimate": "about 56% of each quintile changes every year (median share staying: bottom 51%, top 36%, 14 years)", "costs_to_model": "bot/reality/execution.py's defaults for large caps (half spread 1 bp, slippage 1 bp) as a floor; short borrow costs are not in any allowed source", "rough_floor": "about 4.5 bp a year for a long-short pair at the floor costs (two sides, both legs, 56% turnover): small in absolute terms; whether a return spread exists that clears it, borrow costs and crowding is BOT 3's test"}
- **risk considerations:** ["factor exposure: control for value, investment, profitability and momentum (FB72's lesson: an avoid list is a factor bet)", "sector concentration: test sector-neutral (X4 shows the effect inside sectors)", "short-side risk: squeezes and borrow recalls in high-accrual names; a long-only tilt avoids it", "crowding: a published anomaly can be traded away; compare the earlier and later halves of the evaluation period"]
- **fb72 context:** BOT 3's FB72 reported (M-0102, not yet verifiable on GitHub) that a neighbouring signal, cash conversion with a weak price (H72-01, H72-14), was INCONCLUSIVE in development and evaluation; FB71 keeps that verdict as it is and proposes the plain accrual signal as a separate, pre-registered test
- **owner:** BOT 3 (claude-3) tests; the owner decides anything beyond research
- **not claimed:** no return, edge or tradability claim

## P71-02: Separate one-off items from cash conversion before measuring it

- **hypothesis:** refinement of BOT 3's H72-01 (cash conversion with a weak price) and any earnings-versus-cash signal
- **economic mechanism:** a gain on a sale, an impairment or discontinued operations moves net income away from operating cash flow for one year without any accrual that will reverse; mixed into a cash-conversion signal it adds companies whose 'conversion' is an accounting event
- **relevant market:** the universe of the signal it refines (BOT 3's FB40 universe for H72-01)
- **testable prediction:** the cash-conversion signal computed without company-years carrying a one-off item has a higher information ratio in development than the unadjusted signal
- **signal:** one-off item = operating income minus (gross profit - SG&A - R&D), or net income minus (pre-tax income - tax), when it is at least 2% of assets by itself and against the company's median of the three previous years (tools/fb71/evidence.abnormal_oneoff); registered challenge X9 used the plain version
- **required data:** ["gross profit, SG&A, R&D, operating income, pre-tax income, income tax, net income, assets (10-K XBRL; FB71 panel)"]
- **investment horizon:** the horizon of the refined signal
- **fundamental evidence:** {"X9": "620 of 4919 company-years carry a one-off item; they are 16% of the top accrual quintile and 15% of the bottom", "cases": "BOT 1's FD-70 KEEP ideas SOLV and EW were both one-off items (INV71-0041, INV71-0042); EW's and ILMN's margin changes too (INV71-0043)"}
- **alternative explanations:** ["one-off items may themselves carry information (a gain on sale funds buybacks), so removing them could remove signal"]
- **falsification:** no improvement, or a worse information ratio, in BOT 3's development sample; the evaluation sample stays untouched until the refinement is frozen
- **expected limitations:** ["3% of company-years lack the lines needed to measure the residual", "XBRL line choices differ between companies"]
- **transaction costs:** {"note": "no extra trading: the refinement only removes names from the existing signal"}
- **risk considerations:** ["fewer names, so more concentration", "a development-sample improvement can be noise: the evaluation look decides"]
- **owner:** BOT 3 (claude-3), only if it judges the refinement worth a development run
- **not claimed:** no return claim

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]
- [[Challenge cycle - FB71's strongest conclusions under attack]]
