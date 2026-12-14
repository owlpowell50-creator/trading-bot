---
categories:
  - "[[Research]]"
tags:
  - feasibility
  - backlog
ticket: T-18
created: 2026-12-14
verdict: not feasible on our accounts; testable with paid data (research only)
library_id: AFLN2011-CONVARB
---
# Convertible arbitrage: feasibility study

Owner's backlog ticket T-18 (14 Dec 2026). A feasibility study only: no trading code, no back-test, no evaluation window used. Library entry `AFLN2011-CONVARB` in [[Strategy Library]] (tools/loop/catalogue.py).

> [!summary] Verdict (14 Dec 2026)
> **Not feasible on our paper accounts.** Neither account can hold a convertible bond or a short stock leg.
> **Testable with paid data, as research only:** FINRA's TRACE Enhanced Historical Data costs **$2,000 to set up plus $2,000 a year** and gives bond trade prices. The terms (conversion ratio, calls, puts, coupons) are free in SEC filings, but we would have to parse them ourselves.
> **A free proxy is testable now, but it is not arbitrage.** The convertible ETFs CWB (from Apr 2009) and ICVT (from Jun 2015) can be hedged with SPY or QQQ. The short hedge breaks the long-only lock, so the hedged version is research only. Holding CWB alone is a long credit-and-equity holding, not arbitrage.
> Nothing was bought or signed up for.

## How it works

1. A company sells a convertible bond: a bond that the holder can swap for a fixed number of shares (the conversion ratio). Issuers are often smaller, unrated or high-yield firms that need money quickly. They have tended to price the bonds a little below fair value.
2. The arbitrageur buys the bond and shorts *delta* shares of the stock. Delta is how much the bond's price moves for a $1 move in the stock.
3. The position earns the coupon, the interest on the short sale's cash (less the borrow fee) and the bond's cheapness as it closes. It also gains from large moves in either direction, because the hedge is re-set as delta changes ("long gamma"). That makes it a bet that realised volatility will be above the volatility priced into the bond.
4. Funds run it at 3 to 5 times leverage (Lewis, Munyan & Verwijmeren 2024), because each position earns only a small spread.

What it is really paid for: funding issuers who need cash, and bearing credit, liquidity and crash risk that ordinary bond buyers do not want (Agarwal, Fung, Loon & Naik 2011).

## Can we get the data for free?

| Need | Free source | Verdict |
|---|---|---|
| Daily convertible bond prices, history | None found. TRACE history is sold by FINRA: Enhanced Historical Data $2,000 set-up + $2,000 a year; academic version $500 but only for universities ([FINRA TRACE pricing](https://www.finra.org/filing-reporting/trace/pricing), read 14 Dec 2026) | **paid** |
| Today's bond quotes | FINRA's free bond lookup (one bond at a time, personal use); CWB's daily holdings file (market value and weight per bond, today only) | free, but no history |
| Terms: conversion ratio, call and put dates, coupon | SEC EDGAR prospectuses (424B) and 8-K filings, free text that needs a parser; our news classifier already tags convertible offerings (`bot/news/classify.py`) | free, unstructured |
| Stock prices | Yahoo or Alpaca, as now | free |
| Borrow cost and availability | Alpaca shows only easy-to-borrow or not, not a fee history | partial |
| A real arbitrage return series to compare with | Calamos Market Neutral Income (CMNIX, class A from Sep 1990, about 41% convertible arbitrage on 30 Sep 2026, NAV on Yahoo) | free, as a benchmark only |

The usual professional sources (Bloomberg, Refinitiv, Mergent FISD through WRDS) need an institutional licence. They were not priced or contacted.

## Can we trade it on Alpaca paper?

**No, confirmed 14 Dec 2026.**

- Alpaca's **Trading API**, which our two paper accounts use, trades US stocks, ETFs, options and crypto. It has no bonds.
- Alpaca's **Broker API** added Treasury bills and corporate bonds in 2025-26. Its own docs list corporate bonds as "non-puttable, non-callable, non-convertible, non-Reg S, non-144A". The Feb 2026 announcement says convertibles are planned "in the coming months" ([Alpaca fixed income docs](https://docs.alpaca.markets/docs/fixed-income), [Alpaca blog, 5 Feb 2026](https://alpaca.markets/blog/alpaca-expands-fixed-income-offering-to-include-corporate-bonds/)). The Broker API is for firms building a brokerage, so using it would mean opening a new kind of account. That is the owner's call, and this study does not propose it.
- The stock leg is a short. Our locked risk limits are **long only, no leverage** (`bot/risk_lock.py`). Alpaca paper shorting also needs $2,000 equity in a margin account and works only on easy-to-borrow names. Many convertible issuers are small and hard to borrow.

## Is there a testable proxy?

| Proxy | Data | What it measures | Fits the accounts? |
|---|---|---|---|
| CWB or ICVT alone | free (Yahoo daily) | the convertible market: part stock, part high-yield credit | yes, long only. It is not arbitrage. |
| CWB minus beta × SPY/QQQ (hedged) | free (Yahoo daily) | what is left after taking out the stock risk: credit carry plus any cheapness, *not* deal-by-deal mispricing | no: needs a short (research only) |
| CMNIX NAV | free (Yahoo daily) | a real convertible-arbitrage fund's results after fees | not tradable on Alpaca; benchmark only |

CWB is not in `data/loop/prices.csv` today. Adding `"CWB", "ICVT"` to `SYMBOLS` in `tools/loop/fetch.py` and running the *Research loop prices* workflow would fetch it. That was not done here because the ticket asks for feasibility only.

If someone later tests the proxy, the test would be: register the rule first in the overfitting log. Use the hedged series CWB − β·SPY − γ·HYG, with β and γ from a rolling 252-day regression known on the day. Ask whether that residual earns more than cash after a 0.40% fee and costs, on the development window only, with 2008 shown on its own (CWB began Apr 2009, so the 2008 crash is *not* in the sample; use CMNIX for that year). One test, one variant. The holdout (Jan 2023 to Nov 2025) stays untouched until the owner approves a look.

## Risks

- **Credit.** A convertible is corporate debt, often from unrated or high-yield issuers. If the issuer defaults, the short stock gain rarely covers the bond loss.
- **Liquidity.** Convertibles trade between dealers, not on an exchange. In fall 2008 the cost of selling at once was about 10% (Lewis, Munyan & Verwijmeren 2024), and quoted discounts reached 13.7% (Mitchell & Pulvino 2012).
- **The short side.** Borrowed shares can be recalled. Borrow fees can jump. In September 2008 the SEC temporarily banned short sales of about 800 financial stocks, which stopped new hedges on those names. A short squeeze forces buying back the hedge at a loss when the borrow is pulled.
- **Crowding (2005 and 2008).** Most holders of convertibles were the same hedge funds with the same trade. In 2005, investor redemptions forced sales and cheapened convertibles for months (Mitchell, Pedersen & Pulvino 2007). In 2008, prime brokers cut lending, funds deleveraged together, and prices of identical risk diverged (Mitchell & Pulvino 2012). Credit Suisse/Tremont's convertible-arbitrage index lost "six years of performance in less than six months" in 2008; monthly returns fell as low as −12.3% and about a third of funds gated or suspended their NAV ([Global Custodian](https://www.globalcustodian.com/convertible-arbitrage-funds-of-credit-suisse-performed-badly-in-2008/)).
- **Model risk.** The "fair value" depends on a model of volatility, credit spread and call behaviour. A wrong input turns "cheap" into "fairly priced".
- **Our own limits.** Even unlevered, a 2008-type loss would cross the 8% drawdown kill switch.

## What the research says

| Study | Finding | Checked? |
|---|---|---|
| Agarwal, Fung, Loon & Naik (2011), *Journal of Empirical Finance* 18(2) 175-194 | A strategy that buys convertibles and hedges the stock risk explains much of convertible-arbitrage fund returns, with out-of-sample support. The return pays for funding issuers and for crash and supply risk. | abstract read 14 Dec 2026 |
| Mitchell & Pulvino (2012), *Journal of Financial Economics* 104(3) 469-490 | In 2008 prime brokers pulled funding; leverage fell and convertibles traded well below comparable assets for months. | abstract read 14 Dec 2026 |
| Lewis, Munyan & Verwijmeren (2024), *JFQA* 59(4) 1926-1962 | Selling at once in fall 2008 cost about 10%, but sellers who waited mostly avoided fire-sale prices. | paper read 14 Dec 2026 |
| Mitchell, Pedersen & Pulvino (2007), *American Economic Review* 97(2) 215-220 | 2005 redemptions from convertible funds cheapened convertibles; outside capital was slow to step in. | from memory, not checked |
| Calamos Market Neutral Income (CMNIX) | 4.62% a year since Sep 1990 (NAV, to 30 Nov 2026), about 41% in convertible arbitrage | fund page read 14 Dec 2026 |

Our reading: the return is real but it is a premium for providing liquidity and taking crash risk with leverage, not a free mispricing. It earns steady small gains and then loses years of them in a crisis. Without leverage and without a short, little of it is left for us.

## What would change the verdict

- Alpaca adds convertibles **and** the owner chooses to open a Broker API account and allow shorts. Both are owner decisions; neither is proposed here.
- The owner pays for TRACE history ($2,000 + $2,000 a year), and we build a terms parser from EDGAR. That would allow a research back-test only.

## Related

- [[Strategy Library]]
- [[00 - Research Loop]]
