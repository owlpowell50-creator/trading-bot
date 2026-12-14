---
categories:
  - "[[Research]]"
tags:
  - feasibility
  - backlog
ticket: T-19
created: 2026-12-14
verdict: not feasible on our accounts; testable with paid data (research only); free index proxy already catalogued
library_id: YU2006-CAPSTRUCT
---
# Capital structure arbitrage: feasibility study

Owner's backlog ticket T-19 (14 Dec 2026), the last of the 19. A feasibility study only: no trading code, no back-test, no evaluation window used. Library entry `YU2006-CAPSTRUCT` in [[Strategy Library]] (tools/loop/catalogue.py). Companion study: [[Convertible Arbitrage]] (T-18), which is one special case of the same idea.

> [!summary] Verdict (14 Dec 2026)
> **Not feasible on our paper accounts.** Alpaca has no credit default swaps (CDS) at all, our accounts' Trading API has no bonds, and every version of the trade needs a short stock or bought credit protection. Our locked limits are long only, no leverage.
> **Testable with paid data, as research only.** The bond version needs FINRA TRACE Enhanced Historical Data, **$2,000 to set up plus $2,000 a year**. The CDS version (the one in the research) needs single-name CDS history from an institutional vendor (S&P Global Markit or ICE); the licence price is not public and was not asked for. The equity side (prices, debt from SEC filings) is free and already in the repository.
> **The free proxy is already in the library and is not arbitrage.** Index-level credit signals (HYG or LQD against IEF, applied to SPY) are catalogued as `GZ2012-CREDIT-LEAD`, coded and queued for the evidence pipeline. No new proxy was added. The prior is low (see below).
> Nothing was bought or signed up for.

## How it works

1. A company's shares, bonds and CDS are all claims on the same assets. Merton's model (1974) treats the shares as a call option on the company's assets, with the debt as the strike. From the share price, the share volatility and the debt per share, the model gives a fair credit spread. CreditGrades (2002) is the practitioners' version used in the research.
2. Compare the fair spread with the market's CDS spread (or the bond's spread over Treasuries).
3. If the market spread is much **wider** than the model says, credit looks too cheap: sell CDS protection (or buy the bond) and **short** the stock as a hedge. If the market spread is much **tighter**, buy protection and buy the stock.
4. Hold until the two agree, a time limit, or a stop. The hedge ratio comes from the same model.

The user's example, "buy undervalued debt and short the equity", is case 3. Case 4 needs bought protection, which is also a derivative we cannot hold.

## Can we get the data for free?

| Need | Free source | Verdict |
|---|---|---|
| Single-name CDS spreads, history | None. S&P Global Markit and ICE sell it under institutional licences (price not public; WRDS carries Markit for subscribing universities). | **paid** |
| Single-name CDS trades, from now on | Since 14 Feb 2022 the SEC's security-based swap rules make DTCC and ICE Trade Vault publish each trade within about a minute (reference entity, spread, capped notional) ([Clarus](https://www.clarusft.com/?p=29732)). No ready-made history; we would have to collect it ourselves going forward, and dtcc.com is not on this container's network allow-list. Trading is thin outside the most active names. | free, forward only |
| Corporate bond prices, history | FINRA TRACE Enhanced Historical Data: $2,000 set-up + $2,000 a year ([FINRA TRACE pricing](https://www.finra.org/filing-reporting/trace/pricing), checked for T-18 on 14 Dec 2026) | **paid** |
| Aggregate credit spreads | FRED: Moody's Baa minus 10-year Treasury (BAA10Y), daily from 2 Jan 1986, free ([FRED](https://fred.stlouisfed.org/series/BAA10Y)). ICE BofA option-adjusted spreads on FRED now keep **only the last 3 years** (since Apr 2026) and may not be redistributed. Fed's excess bond premium, monthly from 1973, free CSV ([Fed note](https://www.federalreserve.gov/econres/notes/feds-notes/updating-the-recession-risk-and-the-excess-bond-premium-20161006.htm)). | free, index level only |
| Credit ETFs | HYG (from Apr 2007), LQD and IEF (from 2002) are already in `data/loop/prices.csv` | free, in hand |
| Stock prices, volatility, debt per share | Yahoo/Alpaca prices; point-in-time debt from our SEC extracts (FB69.1 / FB69.2) | free, in hand |

## Can we trade it on Alpaca paper?

**No, confirmed 14 Dec 2026.**

- Alpaca's **Trading API**, which both paper accounts use, trades US stocks, ETFs, options and crypto. It has no bonds and no swaps.
- Alpaca's **Broker API** sells Treasury bills and plain corporate bonds ([Alpaca fixed income docs](https://docs.alpaca.markets/docs/fixed-income)). It has no CDS, and it is a different kind of account for firms building a brokerage. Opening one is the owner's call and is not proposed.
- CDS are over-the-counter swaps between institutions under ISDA agreements. No retail broker offers them.
- The equity leg is a short (case 3) or the credit leg is bought protection (case 4). The locked limits (`bot/risk_lock.py`) are long only, no leverage.
- What the accounts *can* hold is a credit ETF (HYG, LQD) and stocks or SPY, long only. That is a credit or equity bet, not arbitrage.

## Is there a testable proxy?

Yes, and it is already in the library: **`GZ2012-CREDIT-LEAD` "Credit leads stocks (HYG vs IEF)"**, grade C, module `tools/loop/strategies/credit_lead.py`. Rule: weekly, hold SPY while HYG has beaten IEF over the last 3 months, otherwise step aside. It fits the long-term account (one ETF, capped at 80%).

Its state on 14 Dec 2026, from the overfitting audit (PR 68): **not yet tested by the evidence pipeline**, 0 of 683 tries, and the holdout (Jan 2023 to Nov 2025) has had **one informal look** (the 12 Dec quick check printed full-period results). So the right next step, if anyone runs it, is the normal research-loop cycle on the development window only, not a new strategy. This ticket did not run it.

Other proxies considered and not added:

| Proxy | Why not added |
|---|---|
| Firm-level Merton distance to default from free stock prices and SEC debt, used to rank stocks long only | That is the distress anomaly (distressed stocks underperform), a stock-selection idea, not arbitrage: there is no credit price to compare with. Worth its own ticket if wanted. |
| Divergence between HYG and SPY returns (credit falls while stocks rise) | A variant of `GZ2012-CREDIT-LEAD`; adding it would be another try on the same family and count against the overfitting budget. |
| Collecting free CDS trade prints from now on | Possible from a GitHub job, but years would pass before there is enough history, and trading is thin. |

Why the prior is low:
- Information flows **from stocks to CDS**, not the other way, at daily and weekly horizons (Hilscher, Pollet & Wilson 2015). Stock momentum also spills into bonds, not the reverse (Gebhardt, Hvidkjaer & Swaminathan 2005).
- Our own regime study (PR 64) used HYG minus IEF as a credit-spread stand-in and found the regimes predict **volatility, not returns**. The yield-curve study (PR 75) found no return signal either.

## Risks

- **Non-convergence.** In Yu's sample, single trades rarely converged and often had large drawdowns, because CDS spreads and share prices moved together only weakly (correlation about −5% to −20%).
- **The two markets stay apart.** Gaps between stock and credit prices are common and persist where arbitrage is costly: illiquid names, high idiosyncratic risk (Kapadia & Pu 2012).
- **Both legs can lose.** In May 2005 GM and Ford were cut to junk while Kirk Kerkorian bid for GM shares: credit fell and the stock rose, so "long credit, short stock" lost on both sides (from memory, not checked against a source today).
- **Model risk.** The fair spread depends on the debt figure, the volatility estimate and the recovery rate. A small change moves "cheap" to "fair".
- **Short side and funding.** Borrow recalls, short-sale bans (Sept 2008) and prime brokers pulling leverage hit all relative-value trades at once (see [[Convertible Arbitrage]]).
- **Our own limits.** Without leverage the spread earned is small; with leverage a crisis loss would cross the 8% drawdown kill switch.

## What the research says

| Study | Finding | Checked? |
|---|---|---|
| Yu (2006), *Financial Analysts Journal* 62(5) 47-62 | CreditGrades on 261 North American firms, 135,759 daily CDS quotes, 2001-2004. Single trades risky; an equal-weighted monthly index of all trades had a Sharpe ratio of **0.75** for speculative-grade names, uncorrelated with stock and bond factors. | abstract read 14 Dec 2026 |
| Duarte, Longstaff & Yu (2007), *Review of Financial Studies* 20(3) 769-811 | Fixed-income arbitrage strategies (capital structure arbitrage among them) that need more "intellectual capital" earn significant alphas after fees, often with positive skew. | abstract read 14 Dec 2026 |
| Kapadia & Pu (2012), *Journal of Financial Economics* 105(3) 542-564 | Short-term pricing gaps between a firm's stock and credit are common and partly anomalous; integration varies with liquidity and idiosyncratic risk. | abstract read 14 Dec 2026 |
| Hilscher, Pollet & Wilson (2015), *JFQA* 50(3) 543-567 | Stock returns lead CDS returns daily and weekly, not the reverse. | abstract read 14 Dec 2026 |
| Gebhardt, Hvidkjaer & Swaminathan (2005), *JFE* 75(3) 651-690 | Stock momentum spills over into corporate bond returns. | title and our reading; abstract not read today |

Our reading: the published result is one 2001-2004 sample with no out-of-sample test, it is long-short and levered, and later work shows the gaps often persist rather than close. The parts of it we can reach for free (index credit signals) lean the wrong way: stocks lead credit.

## What would change the verdict

- The owner pays for TRACE ($2,000 + $2,000 a year) or a CDS licence (price on request). That allows a research back-test only; trading still needs a short.
- The owner chooses to allow shorts or derivatives on a paper account. That would be a change to the locked limits, which is the owner's decision alone and is not proposed.

## Related

- [[Strategy Library]]
- [[Convertible Arbitrage]]
- [[00 - Research Loop]]
