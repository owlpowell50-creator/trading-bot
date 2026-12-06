---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/accounting
  - method
sources:
  - data/fb68/sec
  - data/fb64/cases/*/results/shares_recheck.json
---

# Share classes change who controls a company but not how its earnings are divided
## Idea

Many companies issue more than one class of common stock. The classes usually differ in votes (Alphabet's Class B has ten
votes, Class C none; News Corp's Class A has no vote), not in their claim on earnings, so per-share earnings and market
value use **all** economic classes added together. Three counts answer three questions:

- **weighted-average basic shares**: the denominator of earnings per share for a period (shares outstanding over the year);
- **weighted-average diluted shares**: basic plus the shares options, warrants, restricted units and convertibles would add;
- **period-end shares outstanding** (the 10-K cover page, at a stated date): the count for market value on that date.

A company buying back stock has period-end shares below its weighted average; one issuing stock (a biotech raising money)
has them above. Using a weighted average for market value, or a cover-page count for EPS, is a period mismatch.

Exceptions to "classes share earnings equally" exist and must be read in the filing: Up-C structures (some classes carry
votes only, the economics sit in exchangeable partnership units), tracking stocks, and SPAC founder shares with
earn-out conditions.

## Evidence from the Brain's data

Weighted-average shares (SEC companyfacts):

| Company | FY | Basic | Diluted | Dilution |
|---|---|---|---|---|
| [[Alphabet Inc. (GOOGL)]] | 2023 | 12.630bn | 12.722bn | 0.7% |
| [[Alphabet Inc. (GOOGL)]] | 2024 | 12.319bn | 12.447bn | 1.0% |
| [[Alphabet Inc. (GOOGL)]] | 2025 | 12.116bn | 12.230bn | 0.9% |
| [[Meta Platforms, Inc. (META)]] | 2023 | 2.574bn | 2.629bn | 2.1% |
| [[Meta Platforms, Inc. (META)]] | 2024 | 2.534bn | 2.614bn | 3.2% |
| [[Meta Platforms, Inc. (META)]] | 2025 | 2.521bn | 2.574bn | 2.1% |

SEC companyfacts drops facts that carry a dimension, and a per-class cover-page count is dimensional: for Alphabet and
Meta the cover-page count is **not in companyfacts at all**; it is in each 10-K's own XBRL instance. BOT 3's shares recheck
reads those instances; the FB64 cases it could not resolve:

| Case | Status | Classes on the cover page | Why unresolved |
|---|---|---|---|
| FB64-B-2018-12-31-XLK | UNRESOLVED | CommonClassA: 167.2m; CommonClassB: 6.3m | 2 classes and no trading symbol per class on this cover page: the class of GDDY cannot be  |
| FB64-B-2019-06-28-XLC | UNRESOLVED | CommonClassA: 385.5m; CommonClassB: 199.6m | 2 classes and no trading symbol per class on this cover page: the class of NWSA cannot be  |
| FB64-B-2018-12-31-XLC | UNRESOLVED | CommonClassA: 7.3m; CommonClassB: 105.6m | 2 classes and no trading symbol per class on this cover page: the class of TDS cannot be i |
| FB64-B-2018-12-31-XLB | UNRESOLVED | CommonClassA: 219.9m; CommonClassB: 143.0m | 2 classes and no trading symbol per class on this cover page: the class of EL cannot be id |

"Unresolved" there means the cover page lists several classes without a trading symbol per class, so the Brain cannot tell
which class its ticker is and therefore which price to multiply by which count. Thirteen FB63.1 and FB64 cases have this
problem ([[Financial data defect registry]]).

## What the Brain supports today

| Denominator | Supported | Source |
|---|---|---|
| EPS (basic, diluted) | yes | `WeightedAverageNumberOf...` in companyfacts |
| Market value, one class | yes | dei cover page in companyfacts |
| Market value, several classes | only where the 10-K instance gives a symbol per class (BOT 3's shares recheck) | 10-K XBRL instance |
| Up-C, tracking stock, earn-out shares | no: read the filing | text |

## Sources

- SEC companyfacts (`data/fb68/sec/`); BOT 3 shares recheck (`data/fb64/cases/*/results/shares_recheck.json`)

## Related

[[A SPAC merger is a reverse recapitalisation: the target becomes the company and its history]] · [[Communication Services sector research]] · [[Per-class share counts are missing from SEC companyfacts]]
