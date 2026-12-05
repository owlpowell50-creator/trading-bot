---
categories:
  - "[[Research]]"
  - "[[Decisions]]"
tags:
  - financial-brain-63
  - historical-case
case: FB63-CASE-1
company: NUSCALE POWER Corp
ticker: SMR
decision_date: 2025-09-30
decision: NO TRADE
decision_sha256: d45e1d9209aafd831d0910b60f31205cf5bd884849c96a09303752fb03bc5a79
updated: 2026-12-05
---
# Financial Brain 63.0 Historical Investment Proof

> [!important] One real decision, made with only what was knowable on 30 September 2025, frozen before the outcome was downloaded
> Hypothetical $100,000 research account; no order was sent anywhere; the paper bots and the owner's 30-day experiment were not touched. Every number below comes from the case records in the repo (`data/fb63/`, branch `claude-3/fb63`).

## Executive summary

|  |  |
|---|---|
| Selected company | NUSCALE POWER Corp (SMR), SEC CIK 1822966, SIC 3443 (Fabricated Plate Work (Boiler Shops)) |
| Historical decision date | Tuesday 30 September 2025, 16:30 New York (after the close) |
| Evaluation horizon | to the close of 30 September 2026 (12 months), or the stop |
| Original decision | **NO TRADE**: no active strategy with validated evidence trades this instrument (quant); agreement among the other analysts is not proof of an edge |
| Simulated allocation | none (the candidate order, 92 shares = $3,312, was recorded and replayed only to measure the decision) |
| Starting capital | $100,000.00 |
| Ending capital | $100,000.00 (cash; +0.0%) |
| Benchmark result | SPY, same $3,312 at the same open: +15.9% ($527.76); the candidate SMR order: -17.8% ($-592.08), stopped on 2025-11-07; held to the end without the stop: -78.1% |
| Independent audit status | 15 PASS, 1 pass with limitations, **1 FAIL** (one reporting entity in the financial history), 1 not applicable |

> [!warning] Not a complete success
> The lifecycle ran end to end on real records and the decision was frozen before the outcome, but one essential input failed the audit: the first-filed history mixed the pre-merger SPAC shell's numbers into NuScale's FY2020-21. The decision did not depend on those years (the stance is NEGATIVE without them) and the CIO engine has been repaired, but the stage is recorded as FAIL. Valuation was blocked and no historical news archive exists.

## Historical information set

Frozen by a separate GitHub job (commit `7593f59`) before the decision ran; manifest SHA-256 `83da770bfeac35b5…`. The decision ran as its own process with a file guard: it could open only the snapshot, the pre-registration and program code (blocked reads: 1, FB41's request for the cost setting, whose fallback equals the note's 10 bp).

| Source | Cutoff rule | In the snapshot |
|---|---|---|
| Daily prices (Yahoo; Alpaca as a second source) | bars dated on or before 2025-09-30; later splits undone; total return rebuilt from dividends to the cutoff | SMR 900 days from its May 2022 listing, SPY and XLI 2,702 days; Alpaca's as-traded closes agree to 6e-8 on all 900 SMR days |
| SEC financial statements | first filed before 2025-09-30 | 3,670 values, latest filed 2025-08-07 (Q2 2025 10-Q) |
| SEC filings list | accepted before 16:30 New York | 400 most recent filings, latest accepted 2025-09-26 |
| News (Alpaca / Benzinga) | created before 16:30 New York | **0 stories**: the API returns nothing for any 2025 window (also for SPY and AAPL); its earliest SMR story is from 2026-05-01. Blocked. |
| Macro (FRED) | daily series to 2025-09-29; weekly claims to 2025-09-18; monthly to July 2025 (today's vintage) | 10-year 4.15%, 3-month bill 3.86%, fed funds 4.09%, Baa spread 1.64, VIX 16.12, unemployment 4.3% (July), Sahm indicator 0.1 |
| Strategy research | nothing of this Brain dated after the decision | the ledger and FB40 records (Nov-Dec 2026) were not used; the quant test was re-run on data to Sep 2025 |

Selection: the FB40 universe of 1000 stocks at the end of September 2025 was sorted by SHA-256 of 'FB63-CASE-1|' + ticker; the first in that order, SMR (key `0011bfcb4b34…`), passed every check: 5 annual revenue values first filed before the cutoff, SIC 3443 (not financial), 900 daily bars, close $36.00. Prices were not looked at to choose it. Not in the owner's warehouse as a security (the warehouse has its SEC facts but no prices), so it served as a cross-check of identity and revenue only.

## Company research

| Fiscal year | Revenue | Growth | Operating income | Net income (Class A) | Operating cash flow | Free cash flow | Filed |
|---|---|---|---|---|---|---|---|
| 2020 | $600,000.00 | n/a | $-158,843,000.00 | $-112,171.00 | $-47,235,000.00 | $-50,761,000.00 | 2023-03-16 |
| 2021 | $2,862,000.00 | +377.0% | $-1,327,217.00 | $3,202,748.00 | $-896,234.00 | $-2,848,234.00 | 2023-03-16 |
| 2022 | $11,804,000.00 | +312.4% | $-229,995,000.00 | $-25,914,000.00 | $-148,609,000.00 | $-150,941,000.00 | 2023-03-16 |
| 2023 | $22,810,000.00 | +93.2% | $-275,565,000.00 | $-58,362,000.00 | $-183,254,000.00 | $-184,979,000.00 | 2024-03-15 |
| 2024 | $37,045,000.00 | +62.4% | $-138,725,000.00 | $-136,623,000.00 | $-108,666,000.00 | $-108,710,000.00 | 2025-03-03 |

**Latest quarter** (to 2025-06-30, filed 2025-08-07): revenue $8,054,000.00 (+732.9% on a year earlier), operating income $-43,082,000.00, net income $-17,641,000.00. **Balance sheet** (FY2024): cash $401,556,000.00, no reported debt, current ratio 5.25, equity $618,695,000.00. Diluted shares +27.1% in a year.

**Fundamental stance: NEGATIVE** (tools/fb46/cio.py fundamental_view): revenue growth slowing (+93% to +62%) while the net margin worsened (-256% to -369%).

> [!bug] Wrong reporting entity in two years
> FY2020 and FY2021 net income (-$0.1 million and +$3.2 million) and FY2021 operating cash flow are the first filings of Spring Valley Acquisition Corp, the SPAC that became NuScale in May 2022. NuScale's own 10-K (filed 2024-03-15) shows FY2021 net income of -$102.5 million. The stance is NEGATIVE without those years too. Also: net income here is the Class A share only (FY2024 consolidated loss -$348.4 million, of which -$211.8 million belongs to non-controlling interests).

## Technical analysis

| Indicator (2025-09-30) | Value |
|---|---|
| Close; 20 / 50 / 200-day average | $36.00; $37.98 / $39.77 / $28.02 |
| Weekly 10 / 40-week average (last complete week $38.00) | $39.62 / $28.36 |
| RSI 14 | 45.3 |
| MACD / signal / histogram | +0.173 / +0.296 / -0.123 (falling) |
| ATR 14 | $3.29 (9.1% of price) |
| Volatility 20 / 60 / 252 days (annualised) | 114% / 94% / 118% |
| 52-week range; distance from the high | $10.71-$53.50; -32.7% |
| 60-day support / resistance | $30.62 / $53.50 |
| Return 1 / 3 / 12 months; 12-1 momentum | +3.9% / -0.3% / +202.8%; +191.4% |
| Volume 20-day vs 60-day | +29.9% (19.6 million shares a day) |
| Beta / correlation to SPY (1 year) | 2.51 / 0.41 |

**FB45 stance: NEUTRAL** (NO TRADE / INSUFFICIENT EVIDENCE): weekly trend bullish, daily trend neutral (mixed or inconclusive (weekly bullish, daily neutral)); weekly trend: bullish - SMA30 (weekly): close 38.0 vs 30.5003, slope 8.347%; higher highs, lower lows (expanding); daily trend: neutral - SMA50 (daily): close 36.0 vs 39.7746, slope -1.023%; higher highs and higher lows. The CIO's older minimal view would have said SUPPORTIVE (price above its 200-day average with +191% momentum). Only bars on or before 2025-09-30 were used; the incomplete week was excluded by FB45.

## News and macro

No dated news headline exists for 2025 in the Brain's news source, so the news line rests on SEC 8-K filings: 8-K filings in the last 90 days: 7: 2025-08-01 1.01 material agreement, 9.01 exhibits; 2025-08-07 2.02 results, 9.01 exhibits; 2025-08-11 1.01 material agreement, 1.02 agreement terminated, 9.01 exhibits; 2025-08-13 1.01 material agreement, 9.01 exhibits; 2025-09-02 1.01 material agreement, 9.01 exhibits; 2025-09-24 1.01 material agreement, 9.01 exhibits. No negative item (bankruptcy, impairment, delisting notice, non-reliance) in 90 days: **NEUTRAL**.

Macro backdrop (context, no CIO vote): 10-year Treasury 4.15% and 2-year 3.63% on 2025-09-29, fed funds 4.09%, CPI inflation 2.7% a year to July, unemployment 4.3%, jobless claims 233,000 (week to 2025-09-13), VIX 16.12, Baa credit spread 1.64 points. Industrials ETF XLI and SPY prices were frozen for context.

## Investment thesis

|  |  |
|---|---|
| Bull case | no DCF: free cash flow not positive or too little history |
| Base case | no DCF |
| Bear case | no DCF |
| Supporting evidence | none |
| Contradictory evidence | fundamentals NEGATIVE: revenue growth +377.0%, +312.4%, +93.2%, +62.4% (fiscal years to 2024-12-31, filed 2025-03-03); net margin -18.70%, 111.91%, -219.54%, -255.86%, -368.80%; chart NEUTRAL: weekly trend bullish, daily trend neutral (mixed or inconclusive (weekly bullish, daily neutral)); Dilution: diluted shares +27.1% in the last fiscal year; Quantitative support for the approach: NO VALIDATED EDGE under the pre-registered bar; Volatility vs the stop: 60-day volatility 94% a year: a 3-day 1-sigma move is 10.2% vs the 15% stop |
| Key assumptions | the last fiscal year's margins and cash conversion are representative; no discount rate; no information after 2025-09-30 16:30 New York |
| Main risks | single-stock risk: 60-day volatility 94% a year, beta 2.51; a 15% stop: worst single day in 5 years -34.9%, worst fall in 5 years -87%; rates: 10-year 4.15% |
| Horizon | 12 months (to the last session on or before 2026-09-30) |
| Invalidation | the stop: a session low at or below 85% of the 2025-09-30 close (the only automatic exit); for reassessment only (no trade): the next quarterly report shows revenue falling year on year or the fundamental stance turns NEGATIVE; for reassessment only: weekly close below the 40-week average |

Facts are the filed numbers and prices; nothing here is a forecast. No price target was produced: without a share count and with negative free cash flow, any target would have been invented.

## Adversarial review

No separate reviewer agent exists in the code (the research desk's skeptic angle is a scheduled prompt), so the thesis was challenged by deterministic checks. No message from an imaginary reviewer was written.

| Check | Result | Detail | Resolution |
|---|---|---|---|
| Earnings quality: operating cash flow vs net income | PASS | not computable | nothing to resolve |
| Earnings quality: accruals | PASS | (net income - operating cash flow) / average assets -7.3% | nothing to resolve |
| Dilution | FLAG (MEDIUM) | diluted shares +27.1% in the last fiscal year | noted: per-share value grows slower than the business |
| Leverage | PASS | net debt -441556000.0, EBITDA -137060000.0 | nothing to resolve |
| Interest coverage | PASS | no interest expense reported | nothing to resolve |
| Liquidity | PASS | current ratio 5.25 | nothing to resolve |
| Statement staleness | PASS | latest annual report covers the year to 2024-12-31 (273 days before the decision) | nothing to resolve |
| Quarterly freshness | PASS | latest quarter ends 2025-06-30 (92 days before) | nothing to resolve |
| Valuation: growth the price implies | PASS | no DCF possible | nothing to resolve |
| Identity of the security | PASS | SMR traded on 2025-09-30 (True); SEC CIK 1822966 'NUSCALE POWER Corp'; 0 of 0 tagged stories name the company or ticker in the headline | nothing to resolve |
| Quantitative support for the approach | FLAG (MEDIUM) | NO VALIDATED EDGE under the pre-registered bar | without a validated edge the CIO rules already answer NO TRADE |
| Event risk: next quarterly report within the first 30 days | PASS | next report expected around 2025-11-06 (37 days after the decision) | nothing to resolve |
| Negative 8-K items (1.03, 2.04, 2.06, 3.01, 4.02) | PASS | none in 90 days | nothing to resolve |
| Volatility vs the stop | FLAG (MEDIUM) | 60-day volatility 94% a year: a 3-day 1-sigma move is 10.2% vs the 15% stop | noted: stop likely to be hit by noise |

## Quantitative validation

The CIO approves only with a validated edge. Its own rule (fundamental SUPPORTIVE and trend SUPPORTIVE, equal weight, monthly, 20 bp per turnover) was tested on the FB40 universe for 2017-01 to 2025-09 (105 months, all before the decision): excess over the equal-weight universe -0.3% a year, t = -0.12; 2017-2020 -2.6%, 2021-2025 +1.7%. **NO VALIDATED EDGE under the pre-registered bar** (bar: t of at least 2 and positive in both halves). Holdings per month: median 153. Limits: a monthly trend proxy, not FB45's daily analysis; no news in the rule.

## Risk management

| Check | Result | Detail |
|---|---|---|
| 1. Instrument eligible | PASS | SMR: US-listed stock or ETF |
| 2. Market data valid | FAIL | price as of 2025-09-30 (1 days before the order, limit 4); data-quality FAIL on this symbol |
| 3. Approved strategy active | PASS | research-account: mode paper, active ['cio-research-candidate']; order from cio-research-candidate |
| 4. Order permitted | PASS | side buy, qty 92, paper only |
| 5. Position size within limits | PASS | risk 496.80 USD vs limit 500.00 (min of $500 and 1% of equity) |
| 6. Portfolio exposure acceptable | PASS | combined risk with correlated same-direction positions 496.80 USD vs 750 (1.5R) |
| 7. Estimated execution cost reasonable | PASS | round-trip cost about 6.62 USD at 10 bp a side vs planned risk 496.80 |
| 8. Market open | PASS | 09:30 New York, session open (no NYSE holiday calendar for 2025: weekday hours only) |
| 9. No unresolved data issues | FAIL | one-day move above 25%: 2024-10-16 +40.0%; one-day move above 25%: 2025-01-27 -27.5% |
| 10. No risk rule violated (kill switches clear) | PASS | all clear |

**Risk officer: REJECT.** The two failures are the data report's flags on real moves of +40.0% (2024-10-16) and -27.5% (2025-01-27), which Alpaca's prices confirm: the veto was right to be cautious, for the wrong stated reason (weakness 3).

Position risk of the candidate: 92 shares, $3,312.00 (3.3% of the account), $496.80 at the stop; one-year one-sigma move $3,898.37; about 1,651 USD (1.65% of the account): the 15% stop plus a gap as large as the worst day of the last 5 years; a halt or delisting could lose the whole 3,312 USD. Liquidity was no constraint (the order was 5.4 millionths of 60-day dollar volume).

## CIO decision

**NO TRADE** (engine: NO TRADE). no active strategy with validated evidence trades this instrument (quant); agreement among the other analysts is not proof of an edge. Stances: fundamental NEGATIVE, technical NEUTRAL, news NEUTRAL, quant NEGATIVE, exposure NEUTRAL. Dissent: none. Decision record `data/fb63/decision/decision.json`, SHA-256 `d45e1d9209aafd831d0910b60f31205cf5bd884849c96a09303752fb03bc5a79`, committed in `7e457bd` at 16:23:26 UTC on 5 December 2026; the outcome job started 11 seconds later (16:23:37 UTC) and its data commit is 16:23:51 UTC. Engine source hashes are inside the record.

## Execution

No order: the decision was NO TRADE. The candidate order was replayed under the pre-registered rules to measure the decision (counterfactual, clearly not a trade):

| Step | Date | Detail |
|---|---|---|
| Market buy at the open + 10 bp | 2025-10-01 | 92 shares at $36.06 (open $36.02); 0.0007% of the session's volume, no partial fill |
| Stop (85% of $36.00 = $30.60) | 2025-11-07 | Q3 results after the close on 2025-11-06; the next open $29.65 was already below the stop: filled at the open - 10 bp = $29.62 |
| Costs |  | $6.04 (10 bp each way, no commission) |

## Accounting

| Ledger | Events | Final cash | Reconciled |
|---|---|---|---|
| Research account (actual) | 1 | $100,000.00 | yes (cash only) |
| SMR counterfactual | 3 | $99,407.92 | yes |
| SPY benchmark | 10 | $100,518.33 + $9.44 dividend receivable | NO |

Every change of cash or shares is one event with its source (`data/fb63/results/ledger_*.csv`). SMR paid no dividend and had no split in the horizon (Yahoo and Alpaca agree); SPY paid four dividends while held, booked on their ex dates and settled on their pay dates (the last is paid 2026-10-30, after the horizon, and is carried as a receivable).

## Performance

|  | Total return | P&L | Max drawdown | Volatility |
|---|---|---|---|---|
| Decision: cash | +0.0% | $0.00 | 0% | 0% |
| Counterfactual SMR order (with the stop) | -17.8% | $-592.08 | -44.6% | 44% |
| SMR held to the horizon without the stop (same fill and costs) | -78.1% | $-2,591.08 | -85.8% | 100% |
| SPY, same notional and costs | +15.9% | $527.76 | -8.8% | 13% |

CIO's own 63-session checkpoint (2025-12-30): SMR -60.2% vs SPY +3.4%: the NO TRADE was **not costly**. Opportunity cost against SPY: $527.76 on the candidate notional; cash earned 0 by the pre-registered rule (3-month bills paid 3.86% at the decision). Path: SMR rose 48% to a $53.43 close on 2025-10-15, then fell to $7.90 on 2026-09-30.

## Post-mortem

| Question | Answer |
|---|---|
| Was the original investment thesis supported by the evidence available? | Yes for the decision taken. There was no buy thesis: the record shows widening losses (net margin -369% in FY2024, free cash flow -$109 million), 27% more diluted shares in a year, a mixed chart (weekly bullish, daily neutral) and, decisively, no validated edge for the CIO's approach (t = -0.12 over 105 months before the decision). NO TRADE follows from the CIO's rules in their stated order. The fundamental line, however, printed wrong numbers for FY2020-21 (the pre-merger SPAC shell's first filings); without those years the stance is still NEGATIVE, so the decision did not depend on them. |
| Were the calculations correct? | The arithmetic was: the audit reproduced 8 indicators with pandas, 3 SEC series with a separate parser, the order risk, the fills, the ledger and the P&L (87 independent numerical checks). The input rule was not: first-filed values mixed two reporting entities in 2 of 5 years (audit stage 'Financial data integrity': FAIL). |
| Was the valuation reasonable under its assumptions? | There was no valuation. NuScale files its share count by class (Class A and B), which SEC's companyfacts omits, so market value could not be computed, and free cash flow was negative in every year, so a DCF would have been invented. The system refused rather than inventing a target; it also could not give even a simple multiple, which is a gap. |
| Were important risks overlooked? | One was under-weighted. The event-risk check estimated the next quarterly report for 2025-11-06 from the company's own filing rhythm, which was exactly right, but only flags reports within 30 days, and this one was 37 days out. The report came after the close on 2025-11-06 (8-K 2.02 at 21:35 UTC); the stock opened 8.7% lower the next day, under the 15% stop, and a share-offering prospectus (424B5) was filed before that open. The volatility check (94% a year vs a 15% stop) and the dilution check (+27%) both flagged correctly. |
| Was the position size appropriate? | The candidate size followed the CIO engine's rule: $3,312 (3.3% of the account) with $497 at risk to the stop. In the counterfactual the gap through the stop lost $592, $95 more than planned (0.1% of the account). The rule held the damage to about 0.6% of the account against a stock that fell 78%. For a stock with 118% annual volatility the 15% stop is inside two weeks of normal movement; the sizing was safe, the stop was not informative. |
| Did the execution simulator model the order consistently? | Yes. The independent replay matched the fill (2025-10-01 open $36.02 + 10 bp = $36.056, 92 shares, under 1% of the session's 13.2 million shares) and the exit (2025-11-07: low $26.76 at or below the $30.60 stop; the open $29.65 was already below it, so the fill is the open minus 10 bp = $29.62). |
| Did the accounting reconcile? | Yes. Cash: 100,000 + every event = 99,407.92 (counterfactual) and the running balances agree; the SPY benchmark's four dividends ($37.89 for 4.997 shares, one still receivable at the horizon end) match the corporate-action file, and Alpaca and Yahoo agree on all four amounts. |
| Did the original thesis play out? | The negative evidence did: after the decision the stock first rose 48% to a $53.43 close on 2025-10-15, then fell after the Q3 report (net loss and an equity offering) to $7.90 on 2026-09-30, -78% close to close. The decision rule itself (no edge, no trade) is not tested by one outcome. |
| Was the outcome driven by expected or unexpected factors? | Both. Expected from the record: losses, dilution, extreme volatility, a scheduled report inside the horizon. Unexpected: the October 2025 rally and the size and speed of the fall. Nothing in the snapshot predicted either. |
| Did the decision follow its own strategy rules? | Yes. The CIO's decision order, the risk gate and the pre-registered cutoffs were applied without change; the file guard blocked one read (FB41's defaults asked for 02 - Risk Limits.md; its 10 bp fallback equals the note's value). Process deviations, all disclosed: amendment 2 of the pre-registration was committed 54 seconds after the selection ran in GitHub (its log was not readable until the run was cancelled 16 minutes later); the decision modules were committed with the run-2 fix, after the pick, though written before it was visible; the SPY benchmark first used whole shares (80% of the notional) and was corrected to the pre-registered same notional after the outcome was known (percent returns unchanged at +15.9%). |
| Was the result better or worse than its benchmark? | Against the stock: the decision (cash) avoided a -17.8% loss with the stop and -78% without it. Against SPY: the same $3,312 in SPY would have earned +15.9% ($528); cash earned 0 by the pre-registered rule (3-month bills paid 3.86% at the decision). The CIO's own 63-session checkpoint: SMR -60.3% vs SPY +3.4%, so the NO TRADE was 'not costly'. |
| What genuine process errors occurred? | 1) SPAC shell years in the fundamental history (repaired in tools/fb46/cio.py after the case, with tests). 2) The FB63 data report treated two real one-day moves (+40.0% on 2024-10-16, -27.5% on 2025-01-27; Alpaca's prices agree to 6e-8) as data faults, so the risk gate's REJECT rests partly on false positives. 3) No share count for a multi-class filer, so no valuation. 4) The 30-day event window missed a report 37 days out. 5) The quant validation tested a monthly trend proxy, while the CIO used FB45's daily/weekly stance. 6) Net income attributable to Class A only (an Up-C structure) understates the loss against consolidated revenue. |
| What was merely market uncertainty? | The direction and timing of the stock after the decision: a +48% rally inside two weeks, then a slide to -78%. One case cannot separate a good rule from a lucky one: the NO TRADE was well supported, and its good outcome is not evidence that the rule works. |
| What should the Brain learn? | The three lessons below; none is promoted to a rule. The finding most worth acting on is the first one, because the same first-filed rule feeds Financial Brain 40.0's stock-factor tests. |

## Learning

| Lesson | Observation | Weakness or safeguard | Improvement | Validation | Generalizable | Memory status |
|---|---|---|---|---|---|---|
| L63-1 A SPAC successor's first-filed early years belong to the shell, not the company | First-filed FY2021 net income +$3.2 million and operating cash flow -$0.9 million are Spring Valley Acquisition Corp's; NuScale's own 10-K (filed 2024-03-15) shows -$102.5 million and -$99.2 million for the same year. | process weakness | Compare each first-filed annual value with the company's latest presentation filed before the as-of date; if they differ by more than 25%, do not use the year (done for the CIO: tools/fb46/cio.py entity_breaks, tests/test_fb63.py EntityContinuity). | Count affected filers in the FB40 universe (former names containing 'ACQUISITION') and re-run FB40's factor tracks without the flagged years; the result should not change sign if the factor tests were sound. | yes: every first-filed dataset in this repo (tools/factor_data.py, FB40) uses the same rule | PROPOSED: Wiki note and this file; not in the learning journal (claude-1's file) and not approved (owner only) |
| L63-2 A large one-day move confirmed by a second source is news, not a data error | The FB63 data report flagged +40.0% (2024-10-16) and -27.5% (2025-01-27) as unresolved data issues, and the risk gate rejected the order on them; Alpaca's as-traded closes matched Yahoo's to 6e-8 on every one of 900 days. | process weakness (a safeguard firing on the wrong cause) | Clear a jump flag when a second source confirms the close within 0.5%; keep it when the sources disagree (the PDBC case of 3 Dec 2026). | Replay the rule on the FB41 / FB45 universes for 2024-2025 and count jumps confirmed vs refuted; a confirmed jump should never block an order. | yes for single stocks; the 25% rule in 02 - Risk Limits.md was written for ETFs | PROPOSED (Wiki note); no rule changed |
| L63-3 A scheduled report inside the holding period can jump a stop | The event check estimated the next report for 2025-11-06 (exactly right) but flagged only reports within 30 days; this one was 37 days out, and the next open was 8.7% lower, under the stop; the loss was $592 against $497 planned. | process weakness | Flag every expected report inside the holding horizon and size the gap risk from the stock's own past report-day moves (available before the decision). | Measure, on past report days before each decision date, how often a 15% stop would have been gapped and by how much; compare planned and realised loss. | insufficient evidence for the size of the effect (one case); the mechanism is well known | OPEN HYPOTHESIS: recorded, not promoted |

Wiki: [[First-filed early years of a SPAC successor belong to the shell]], [[A big one-day move confirmed by a second source is news, not a data error]]. Related: [[A backtest must use the numbers as first filed]], [[A small sample cannot tell skill from luck]].

## System audit

A separate pass (`tools/fb63/audit.py`) re-derived the critical numbers with its own code: a separate SEC parser, pandas indicators, a closed-form valuation check, an independent replay of the order, ledger sums, a total-return benchmark, and Alpaca and the owner's warehouse as second sources. It does not import the research or simulation modules.

| Stage | Result | Evidence | Discrepancies |
|---|---|---|---|
| Company identity | PASS | SMR / CIK 1822966 / 'NUSCALE POWER Corp' in the selection record, snapshot and decision; universe order and walk re-checked (1 candidates walked); warehouse: ticker None, CIK 0001822966, 'NUSCALE POWER Corp' | none |
| Historical decision timestamp and outcome seal | PASS | decision as of 2025-09-30T20:30:00+00:00; commits: pre-registration 2026-12-05T16:40:07+01:00, snapshot 2026-12-05T16:20:00+00:00, decision 2026-12-05T17:23:26+01:00, outcome 2026-12-05T16:23:51+00:00; decision d45e1d9209aa intact, committed, snapshot unchanged (15 files) | none |
| Financial filing availability | PASS | 5 annual reports used, all first filed before 2025-09-30; 5 of 5 accession numbers found in the snapshot's filing list (accepted before 16:30 New York) | none |
| Data leakage prevention | PASS | every snapshot file re-scanned (prices to 2025-09-30, SEC values filed before 2025-09-30 (latest 2025-08-07), stories before 16:30, macro before the cutoffs, quant months to 2025-09); the decision record mentions no later date except its own computation time, the planned execution session (2025-10-01), the pre-registered horizon end and the estimated next report date; file guard on: True, blocked reads: 1 | none |
| Financial calculations | PASS | revenue, net income and operating cash flow for 5 fiscal years re-parsed from the raw SEC document with a separate parser; growth rates recomputed; fundamental stance re-run (NEGATIVE) | none |
| Financial data integrity (one reporting entity) | FAIL | each first-filed annual net income and operating cash flow compared with the company's latest 10-K presentation of that year available before the decision (11 comparisons); without the affected years the fundamental stance is NEGATIVE (recorded: NEGATIVE); the owner's warehouse has the same 2025-06-30 revenue (8,054,000) | FY 2020-12-31 net_income: first filed -112,171 vs -88,387,000 in the company's 10-K filed 2023-03-16; FY 2021-12-31 net_income: first filed 3,202,748 vs -102,493,000 in the company's 10-K filed 2024-03-15; FY 2021-12-31 ocf: first filed -896,234 vs -99,162,000 in the company's 10-K filed 2024-03-15 |
| Technical indicator calculations | PASS | 8 indicators recomputed with pandas from the frozen bars (SMA 50/200, RSI 14, MACD and signal, ATR 14, 60-day volatility, 12-month total return); FB45's stance is its own engine (ta-signal@1) | none |
| Valuation logic | NOT APPLICABLE | no shares outstanding or no annual report | none |
| Risk checks | PASS | order 92 shares x 36.00 = 3,312.00 USD, stop 30.6, risk 496.80 USD (limit 500); gate REJECT with 2 failed hard checks (Market data valid, No unresolved data issues); gate evaluated without today's state files (research-account set-up) | none |
| Quantitative validation | PASS WITH LIMITATIONS | t = -0.12 over 105 months and the pass rule re-applied from the saved monthly returns (no validated edge); the portfolio returns themselves were computed in GitHub from the FB40 cache and could not be re-derived here | none |
| Order simulation | PASS | counterfactual order (not placed): replay fills 92 shares on 2025-10-01 at 36.0560, exits on 2025-11-07 (stop) at 29.6203 | none |
| Fees | PASS | 10 bp on entry and exit = 6.04 USD (re-derived 6.04); no commission | none |
| Position quantities | PASS | bought 92 shares, 0 left after the exit (ledger sums) | none |
| Corporate actions | PASS | SMR: 0 dividends with ex dates while held (0.00 USD), splits after the decision: 0 (Yahoo and Alpaca both list none); SPY benchmark: 4 dividends, 37.89 USD expected for 4.996969 shares, 37.89 booked (received + receivable at the end), Alpaca and Yahoo amounts agree on 4 of 4; warehouse lists 0 of 0 of these dividends | none |
| Cash reconciliation | PASS | opening 100,000 + every cash event = 99,407.92 = the ledger's final cash 99,407.92; running balances consistent | none |
| P&L | PASS | ledger P&L -592.08 USD; independent replay (exit value - cost + dividends) -592.08 USD | none |
| Benchmark returns | PASS | SPY from the 2025-10-01 open to the 2026-09-30 close: total-return index +16.24%; ledger after 10 bp each way +15.91% (difference = costs and dividends held as cash) | none |
| Final historical outcome | PASS | outcome closes vs Alpaca's as-traded closes: 304 sessions, max difference 0.000% | none |

## Stage-by-stage result

| # | Stage | Result | Evidence | Audit |
|---|---|---|---|---|
| 1 | Historical company selection | PASS | SHA-256 order over the FB40 universe (1,000 stocks at Sep 2025, delisted included); first eligible: SMR | PASS |
| 2 | Point-in-time financial research | FAIL | first-filed 10-K values before 2025-09-30; FY2020-21 net income and cash flow are the SPAC shell's | PASS / FAIL |
| 3 | Historical news and economic conditions | PASS WITH LIMITATIONS | FRED to the cutoffs; SEC 8-K items; the news API holds no story before May 2026 (blocked) | PASS |
| 4 | Fundamental analysis | PASS WITH LIMITATIONS | stance NEGATIVE (unchanged without the shell years) | PASS |
| 5 | Technical analysis | PASS | FB45 NEUTRAL; RSI 45.3, MACD histogram -0.123, ATR 3.29 | PASS |
| 6 | Valuation analysis | BLOCKED | no share count for a multi-class filer; free cash flow negative every year (no DCF without inventing) | NOT APPLICABLE |
| 7 | Investment hypothesis | PASS WITH LIMITATIONS | bull / base / bear not computable (no valuation); evidence for and against recorded | - |
| 8 | Adversarial review | PASS WITH LIMITATIONS | 14 deterministic challenge checks, 3 flags, none HIGH; no separate reviewer agent exists | - |
| 9 | Quantitative validation | PASS WITH LIMITATIONS | the CIO's rule on 105 months before the decision: t = -0.12, no validated edge | PASS WITH LIMITATIONS |
| 10 | Portfolio allocation | PASS | candidate 92 shares = $3,312 (3.3%), $497 at risk; not bought | PASS |
| 11 | Independent risk review | PASS WITH LIMITATIONS | gate REJECT (Market data valid, No unresolved data issues): the two data flags were real moves | PASS |
| 12 | CIO decision | PASS | NO TRADE: no active strategy with validated evidence trades this instrument (quant); agreement among the other analysts is not proof of an edge | PASS |
| 13 | Simulated trade execution | PASS (counterfactual) | no order placed; the candidate order replayed: fill 2025-10-01 $36.06, stop 2025-11-07 $29.62 | PASS |
| 14 | Transaction accounting | PASS | event ledger, every cash change traced; SPY dividends with ex and pay dates | PASS / PASS / PASS |
| 15 | Portfolio performance | PASS | account $100,000.00; counterfactual -17.8%; SPY +15.9% | PASS |
| 16 | Historical investment outcome | PASS | prices checked against Alpaca on 304 sessions (max difference below 0.001%) | PASS / PASS |
| 17 | Decision post-mortem | PASS | 14 questions answered from the records | - |
| 18 | Lessons learned | PASS | 3 lessons: 1 repaired, 1 proposed, 1 open hypothesis | - |
| 19 | Obsidian research integration | PASS | this note, 2 Wiki lessons, checkpoint 63 | - |
| 20 | Independent verification | PASS WITH LIMITATIONS | 15 PASS, 1 with limitations, 1 FAIL, 1 not applicable; 87 numerical checks | - |

## Failure tests

`tests/test_fb63.py`: 20 of 20 pass (synthetic data only).

| Scenario | What the system did |
|---|---|
| Missing historical prices | no tradable open: waits up to 5 sessions, then cancels; untradable opens are skipped and counted |
| Future financial information included | values filed on or after the cutoff are dropped; a snapshot with a later price or story is refused by the manifest |
| A later split hidden in the history | detected from the as-traded price and undone; a ratio that matches no split is refused |
| Invalid security identifier | the risk gate fails 'instrument eligible'; the identity check fails |
| Risk limit exceeded | the gate rejects an order risking $6,000; the CIO cannot approve over the veto |
| Portfolio accounting discrepancy | an untraceable $25 in the ledger fails reconciliation |
| Corporate-action error | a forgotten 2-for-1 split triggers a false stop, which the audit's replay would contradict; with the split, quantities and dividends reconcile |
| Unrealistic execution | an order above 1% of volume fills partially; never at the decision day's close; a gap fills at the open, not the stop |
| Missing benchmark | no matching fill: the benchmark is blocked, not invented |
| Decision process reading today's files | the file guard refuses the read (separate process) |
| Outcome before a frozen decision | refused |
| SPAC shell years (the repair) | excluded and said so; a clean history is unchanged |

## Weaknesses found

| # | Weakness | Component | Severity | Evidence | Effect | Repair | Repaired now | Remaining |
|---|---|---|---|---|---|---|---|---|
| 1 | First-filed fundamentals mix reporting entities (SPAC shells, restatements) | tools/factor_data.py extract (FB40) and tools/fb46/cio.py fundamentals | HIGH | FY2021 net income +$3.2M first filed vs -$102.5M later (audit FAIL) | wrong growth, margin and cash-conversion evidence; can flip a stance and bias factor research | entity-continuity check (25% tolerance) before a year is used | partly: the CIO (tools/fb46/cio.py entity_breaks + 2 tests); FB40's factor data not changed (claude-1's area, told) | apply to tools/factor_data.py and re-run FB40 |
| 2 | No historical news archive | bot/news (Alpaca/Benzinga feed) | HIGH | 0 stories for SMR, SPY or AAPL in any 2025 window; the earliest story the API returned for SMR is 2026-05-01 | point-in-time news research and the news line cannot run for any date before about May 2026 | keep a dated archive from now on (FB43 already stores what it reads), and for older dates use SEC 8-K exhibits | no | decide on an archive source (paid sources need the owner's approval) |
| 3 | Jump checks without second-source confirmation | tools/fb63/decide.py data report; the 25% rule in 02 - Risk Limits.md | MEDIUM | two real moves flagged; gate REJECT on 'market data valid' and 'no unresolved data issues' | volatile stocks are always rejected for a data reason that is not true | clear a flag when a second source confirms | no (the frozen decision keeps it; the live bots' dataq marks such jumps WARN, not FAIL) | add confirmation to the FB63 adapter before the next case |
| 4 | No share count for multi-class filers, so no market value or valuation | tools/fb63/research.py valuation (SEC companyfacts dei) | MEDIUM | the snapshot's dei facts hold only EntityPublicFloat; EntityCommonStockSharesOutstanding is filed by class and absent from companyfacts | no P/E, EV or DCF for dual-class and Up-C companies | read the class-level cover-page values from the filing's XBRL instance | no | implement and test on a dual-class filer |
| 5 | The validated rule is not the rule that decided | tools/fb63/quant.py vs the CIO's FB45 technical line | MEDIUM | quant tested a monthly 10-month-average proxy; the CIO used FB45's daily/weekly stance (NEUTRAL here; the minimal CIO view was SUPPORTIVE) | a validated edge could approve a rule that was never tested | run the quant test with the same technical engine on daily bars (needs daily bars for the universe) | no | daily bars for the FB40 universe in the cache |
| 6 | Event-risk window shorter than the holding period | tools/fb63/research.py challenges | MEDIUM | report 37 days out not flagged; the stop was gapped | planned risk understated for holdings across a report | flag all reports inside the horizon, with a gap-risk estimate | no | lesson L63-3 validation |
| 7 | Net income attributable to one share class against consolidated revenue | tools/factor_data.py FLOW net_income order (NetIncomeLoss before ProfitLoss) | MEDIUM | FY2024: NetIncomeLoss (Class A) -$136.6M vs consolidated ProfitLoss -$348.4M (non-controlling interest -$211.8M), all in the 10-K filed 2025-03-03 | margins look better than the business's | prefer ProfitLoss when a material non-controlling interest exists | no | test on Up-C filers |
| 8 | The owner's SEC warehouse is not point-in-time and lacks prices for this case | Desktop/Trading bot/warehouse.db | MEDIUM | Q2 2024 revenue carries the filing date 2025-08-07 (the next year's comparative), facts run to 2026-11, and there are no SMR or SPY prices | it cannot serve historical decisions on its own; only as a cross-check | store the first filing date and accession per value | no | warehouse schema change (owner's tool) |
| 9 | No sector-specific engine for banks and insurers | fundamental analysis | MEDIUM | the pre-registration had to exclude SIC 6000-6799 | about a fifth of the universe cannot be analysed | bank and insurer metrics (net interest margin, efficiency, capital, combined ratio) | no | build and test |
| 10 | Operational fragility of the data job | .github/workflows/fb63_case.yml, secrets | LOW | three failed snapshot runs (memory, FRED user agent, a hidden 'git add' error); SEC_USER_AGENT secret is empty, so SEC requests use a placeholder contact | delays; SEC may block requests without a real contact | fixed in the job; the owner adds the SEC_USER_AGENT secret | partly (job fixed) | the secret |

## Measurement

| Measure | Value |
|---|---|
| Required stages | 20 |
| Executed | 19 (valuation blocked) |
| Independently verified | 16 audit stages passed of 18 |
| Failed | 1 (point-in-time financial data: one reporting entity) |
| Blocked | 1 stage (valuation) and 1 source (news archive) |
| Working agents used | 4 existing: CIO and risk officer (FB46), technical analyst (FB45), opportunity analyst's bar checks (FB41) |
| Working engines used | 6 existing (FB40 universe and SEC extract, FB46 CIO rules, FB46 risk gate, FB46 hash chain, FB45 analysis, FB41 indicators) + 6 FB63 modules |
| Source records accessed | prices_SMR.csv 900; prices_SPY.csv 2,702; prices_XLI.csv 2,702; sec_companyfacts.json.gz 3,670; sec_filings.json 400; macro observations 21,277; outcome prices_SMR.csv 304; outcome prices_SPY.csv 304; outcome prices_XLI.csv 304; outcome SEC filings 120; outcome stories 30; warehouse facts 123 |
| Data-quality problems detected | SPAC shell values (3); two real moves flagged as faults; no news before May 2026; no share count; SPY Yahoo vs Alpaca off by more than 0.5% on 5 days in 2020; warehouse dates not first-filed |
| Independent numerical checks | 87 |
| Portfolio reconciliation | PASS (all three ledgers) |
| Historical outcome | NO TRADE: $100,000.00 kept; the candidate would have lost $592.08 |
| Benchmark | SPY +15.9% on the same notional |
| Lessons recorded | 3 (1 repaired in code, 1 proposed, 1 open hypothesis) |
| Obsidian notes | this note (new), 2 Wiki notes (new, mirrored to Bot/Wiki), 3 Wiki notes updated with links, checkpoint 63, today's daily note |
| Broken links in this note | 0 (all 10 resolve in the vault) |
| Remaining critical weaknesses | the same first-filed problem in FB40's factor data; no news archive |

## Reproduce

```bash
git checkout claude-3/fb63
python -m tools.fb63 verify          # decision d45e1d92 intact, committed, snapshot unchanged
python -m tools.fb63 decide          # refuses: the decision is frozen and is never re-made
python -m tools.fb63 simulate        # execution, ledgers, benchmark -> data/fb63/results/
python -m tools.fb63 audit           # independent re-derivation -> data/fb63/results/audit.json
python -m unittest tests.test_fb63   # failure scenarios + the reproduction check against expected.json
```

From scratch on a new branch: remove `data/fb63/snapshot`, `decision`, `outcome`, `results`, then set `data/fb63/STAGE` to `snapshot` (GitHub freezes the information set), run `python -m tools.fb63 decide` and commit, then set STAGE to `outcome`. The same pick follows from the hash order; the news and macro sources may have changed since.

Expected results: `data/fb63/results/expected.json`. Pre-registration: `data/fb63/preregistration.json` (SHA-256 `2655bfa56cb52974…`, two amendments, both before the snapshot was read).

## Limitations

- One case. A good outcome for a NO TRADE says nothing about whether the rule works ([[A small sample cannot tell skill from luck]]).
- No historical news: the news source keeps stories only from May 2026.
- Valuation blocked: no share count for this multi-class filer; free cash flow negative.
- First-filed history mixed the SPAC shell's FY2020-21 numbers into the company's (audit FAIL; the CIO repaired afterwards).
- The quant test used a monthly trend proxy, not the FB45 analysis the CIO used.
- The universe uses today's Alpaca symbol mapping; SIC codes are SEC's current ones; monthly macro values are today's vintage.
- Amendment 2 of the pre-registration was committed 54 seconds after the selection ran in GitHub (before its result was visible); the decision modules were committed with the run-2 fix, after the pick but written before it was visible. Neither changed a pre-registered rule.
- After the outcome, the SPY benchmark was corrected from whole shares (80% of the notional) to the pre-registered same notional (fractional).
- The rules themselves were written in November-December 2026; they did not look at this case, but general hindsight in their design cannot be ruled out.

Related: [[00 - Financial Brain 46.0 Master Command Center]] (the CIO and risk officer), [[00 - Technical Analysis Command Center]] (FB45), [[02 - Risk Limits]], [[PLAYBOOK]].
