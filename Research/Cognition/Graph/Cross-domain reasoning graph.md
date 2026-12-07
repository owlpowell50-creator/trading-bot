---
categories:
  - "[[Research]]"
type: graph
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
edges: 25
nodes: 34
tags:
  - type/research
  - domain/methods
---

# Cross-domain reasoning graph

34 concepts and 25 links across 19 domains. Every link carries its evidence and one evidence level; a link without evidence is not written, and links the data rejected are kept so they are not assumed again.

| Level | Links |
|---|---|
| MEASURED | 16 |
| DOCUMENTED | 3 |
| ANECDOTE | 3 |
| HYPOTHESISED | 1 |
| REJECTED | 2 |

## Links

| From | To | Relation | Level | Evidence | Sources |
|---|---|---|---|---|---|
| 10-year Treasury yield | utilities | monthly sector-fund return sensitivity | MEASURED | 2000-01..2012-12: beta -0.014 (t -1.4, 156 months); 2013-01..2026-11: beta -0.052 (t -4.4, 167 months); stable in both windows: False | state/titan/network.json (PROJECT TITAN, sector proxy FSUTX) |
| 10-year Treasury yield | real estate (REITs) | monthly sector-fund return sensitivity | MEASURED | 2000-01..2012-12: beta -0.022 (t -1.4, 156 months); 2013-01..2026-11: beta -0.079 (t -7.8, 167 months); stable in both windows: False | state/titan/network.json (PROJECT TITAN, sector proxy VGSIX) |
| 10-year Treasury yield | banks | monthly sector-fund return sensitivity | MEASURED | 2000-01..2012-12: beta +0.002 (t +0.1, 156 months); 2013-01..2026-11: beta +0.069 (t +4.4, 167 months); stable in both windows: False | state/titan/network.json (PROJECT TITAN, sector proxy FSRBX) |
| 10-year Treasury yield | duration of regulated cash flows | discounts long-dated, bond-like cash flows | DOCUMENTED | the utilities beta is negative and larger since 2013 (row above): consistent with bond-like valuation | [[A bond portfolio's loss from a rise in yields is about its duration times the change in yield]], [[Interest-rate changes reach every sector through a different channel]] |
| interest rates | debt financing cost | short-term and maturing debt reprices first (T2) | REJECTED | registered test T2: NOT SUPPORTED; Spearman +0.042 over 300 companies (fiscal 2021-2023); utilities only: Spearman +0.053, n 28, median interest growth +42% | registry T2, [[H71-0002 Short-term and maturing debt decides who pays for a rate rise first]] |
| regulated returns (allowed return on rate base) | utility leverage | stable regulated cash flows carry more debt | MEASURED | latest fiscal year, debt / EBITDA: utilities median 5.5x (27 companies), industrials median 2.3x (68); share above 4x: utilities 81%, industrials 9% | [[INV71-0003 Resolve 7 open FB68 contradiction(s) 'K6 method' industrial leverage]], [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]], [[Utilities sector research]] |
| utility capital spending | regulated returns (allowed return on rate base) | capex grows the rate base on which the allowed return is earned | MEASURED | SO capex +42% in fiscal 2025 (2.1x depreciation); DUK capex +14% in fiscal 2025 (1.8x depreciation); ETR capex +59% in fiscal 2025 (3.3x depreciation); left out: NEE, AEP, D: capex or depreciation missing, or standard-concept capex below half of depreciation (only part of construction spending is in us-gaap XBRL) | state/fb71/panel.json.gz (10-K capex and depreciation), [[Utilities sector research]] |
| utility capital spending | debt financing cost | capex funded with new debt raises interest cost regardless of repricing | MEASURED | utilities' median interest-expense growth fiscal 2021-2023: +42% (n 28) | registry T2 (utilities subset) |
| rate recovery (rate cases) | debt financing cost | regulators let higher costs into rates, with a lag | DOCUMENTED | no FB71 figure: rate-case outcomes are not in an allowed structured source | [[Utilities sector research]] |
| utility leverage | credit spreads | high leverage is priced against regulated stability | DOCUMENTED | FB68 contradiction K6: an industrial threshold flags most utilities by construction | [[INV71-0003 Resolve 7 open FB68 contradiction(s) 'K6 method' industrial leverage]], [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] |
| yield-curve regime | interest rates | sets the regime in which the other links are measured | MEASURED | 10-year minus 3-month spread from -1.82 pp (2023-05-05) to +3.80 pp (2004-05-14) in the stored series | state/macro.json (FRED T10Y3M), [[The yield curve inverted before each recession since 2000, and the date of a recession is known only months later]] |
| data-centre power demand | utility capital spending | data centres need electricity; utilities build for it | HYPOTHESISED | SO capex +42% in fiscal 2025 (2.1x depreciation); DUK capex +14% in fiscal 2025 (1.8x depreciation); the link to data centres is not measured: utilities' 10-Ks do not tag capex by customer | [[HQ3 - How could an increase in artificial intelligence infrastructure spending create both]] |
| interest rates | bank net interest income | asset-sensitive banks earn less when rates fall | MEASURED | JPM net interest income -4.7% in 2020 when rates were cut to zero, -4.1% in 2021; BAC net interest income -11.3% in 2020 when rates were cut to zero, -1.0% in 2021 | data/fb68/sec (JPM, BAC 10-Ks), [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] |
| interest rates | insurer investment income | reinvestment at lower yields | ANECDOTE | PGR net investment income -17.9% from 2019 to 2021 while reinvestment yields fell; TRV net investment income +22.9% from 2019 to 2021 while reinvestment yields fell: a counterexample (a larger portfolio or alternative-investment gains outweighed lower yields); CB net investment income +0.9% from 2019 to 2021 while reinvestment yields fell: a counterexample (a larger portfolio or alternative-investment gains outweighed lower yields) | data/fb68/sec (PGR, TRV, CB 10-Ks), [[Insurers are analysed through underwriting results and reserves, not margins on revenue]] |
| cloud spenders' capital spending | semiconductors | one industry's capex is another's revenue (T4) | MEASURED | registered test T4 (SUPPORTED): same-year correlation 0.88, one-year lag 0.13, 13 years | registry T4, [[INV71-0014 Is there evidence for the mechanism 'The big cloud companies' capital]], [[INV71-0022 Correct registered tests T4, T9 the panel lists Alphabet under GOOG,]] (correction), [[H71-0003 The big cloud companies' capital spending is the chip makers' revenue in the same year]] |
| capex slowdown | semiconductors | supplier revenue falls in that year or the next (T9) | ANECDOTE | registered test T9 (SUPPORTED): fell after 3 of 4 slowdowns; base rate 58% | registry T9, [[INV71-0018 Is the 2024-2025 data-centre capex boom like the 2021 surge that]], [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]] |
| accruals (earnings above cash) | next-year earnings change | accruals reverse (T3, T8) | MEASURED | T3: top accrual quintile -0.18% vs bottom +2.75% (median next-year change in net income / assets, 4919 company-years); T8: negative in 3 of 3 return-on-assets bands | registry T3, T8, [[H71-0005 Earnings far above operating cash flow tend to fade the next year]], [[Free cash flow can fall while revenue rises]] |
| restructuring charges | margin recovery | margins recover after the charge (T1) | MEASURED | T1: median sector-relative change in underlying margin +1.2% (223 cases) | registry T1 |
| mean reversion | margin recovery | a matched control with an equally low margin recovers as much (T7) | MEASURED | T7: treated minus matched control -1.05% over 78 pairs; treated better in 47% | registry T7, [[H71-0001 Margins recover after a restructuring year by more than the charge itself]], [[A recovery after a bad year is mostly mean reversion unless a matched control says otherwise]] |
| acquisition spending | return on assets | heavy acquirers earn lower returns later (T5) | REJECTED | T5 FALSIFIED: acquirers' median sector-relative change +0.10% vs +0.00% (542 acquirer-years) | registry T5, [[H71-0004 Companies that spend most of their cash flow on acquisitions earn lower returns afterwards]] |
| strong reported growth | multiple compression | a price can fall when the multiple falls faster than earnings rise | MEASURED | T6: 22 of 85 companies with net income and cash flow up 15%+ fell over the year; fallers' median earnings-yield rank in sector 0.683 vs risers' 0.346 | registry T6, [[H71-0007 Strong results can still disappoint when expectations were higher]] |
| reported beat | price reaction | a beat is not a rise | ANECDOTE | 3 of 5 beats followed by a loss against SPY (COST, NVDA, V; 1 point-in-time estimate) | state/reality/consensus_*.json (BOT 1, FB57), [[INV71-0021 BOT 1's consensus interface (built 2026-12-06T130123Z) does it pass]], [[An estimate quoted after the release is not what the market knew before it]] |
| oil price falls | energy capex | producers cut capex after a price fall | MEASURED | 2014->2016: capex -54%, operating cash flow -54%, capex / operating cash flow after 0.83; 2019->2021: capex -43%, operating cash flow +12%, capex / operating cash flow after 0.25 | state/fb71/panel.json.gz, [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] |
| credit spreads | funding stress | spread widening marks system-wide funding stress | MEASURED | Baa corporate spreads (FRED, PROJECT TITAN labels) were labelled stressed in 3 episodes: 2002-09 to 2002-11; 2008-09 to 2009-07; 2016-02 to 2016-02; the Chicago Fed financial conditions index peaked at +3.09 on 2008-11-28 in the stored series (positive = tighter than average) | state/titan/credit_history.json, state/macro.json (NFCI) |
| ticker and CIK identity | return on assets | a member with no filings under its CIK is silently missing from every test | MEASURED | XOM is listed under CIK 2115436, which has no 10-K in the panel; the FB68 archive holds CIK 34088 (EXXON MOBIL CORP), no longer listed: possibly a predecessor after a holding-company reorganisation; FB71 does not merge the two; HONA is listed under CIK 2089271 with no 10-K yet; CIK 773840 (HONEYWELL INTERNATIONAL INC) is still a member as HON: HONA is most likely a spin-off of it, not its successor; no history is carried over; VYLR (Vylor) is listed under CIK 2128626 with no 10-K yet: most likel | [[INV71-0024 3 S&P 500 members have no 10-K under the CIK the universe lists (XOM,]], [[A ticker is an identity only on a date]] |

Data: `state/fb71/graph.json`.

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[How interest rates reach a utility]]
