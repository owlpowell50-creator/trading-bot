# Byte-for-byte copy of tools/statarb/costs.py at commit 39a1558 (statistical-arbitrage thread, branch
# claude/project-thread-h650nt), the ONE cost model for single-stock long/short research. Not edited here: that
# thread owns it. tools/pairs/costs.py uses tools.statarb.costs when it is present and this copy only until then;
# tests/test_pairs.py fails if the two ever differ. Delete this file once tools/statarb is on main.
"""Trading costs of a long/short stock book, stated and simple. Standard library; research only.

Shared with the pairs thread (tools/pairs): one cost model for single-stock long/short research.

Per trade, in basis points of the traded dollars:
    half_spread_bps(adv)                 quoted half-spread by liquidity tier (median daily dollar volume, last month)
    impact_bps(trade, adv, sigma_daily)  square-root market impact: Y * sigma * sqrt(trade / adv), Y = 1.0
    SELL_FEE_BPS                         SEC section 31 fee + FINRA TAF on sales, rounded up (0.3 bp)
    trade_cost_bps(trade, adv, sigma, sell=False)   the sum (commission 0: the paper broker charges none)

Per short position, per year, in basis points of the short's value:
    borrow_bps_year(adv)                 general-collateral borrow fee: 30 bp/yr for liquid names, 100 bp/yr otherwise.
                                         Hard-to-borrow names (fees of 5-50%/yr) cannot be seen in free data: that is
                                         a stated blind spot, covered by the 2x and 3x cost stresses.

Sources for the levels (our reading, rounded conservatively): quoted spreads of S&P 500 stocks are mostly 1-5 bp
(Hasbrouck 2009 and later TAQ studies); the square-root impact law (Almgren, Thum, Hauptmann and Li 2005; Toth et al.
2011) with Y near 1; the SEC fee rate $27.80 per million for fiscal 2025. The FB72 cost model was found to add
about 34 bp of noise from a bad spread estimate; this model uses no estimated spread from prices at all.

All inputs are known at the decision: adv is the PREVIOUS month's median dollar volume, sigma the trailing 60-day
volatility of daily returns.
"""
from __future__ import annotations

import math
from typing import Optional

TIERS = ((100e6, 2.0), (20e6, 4.0), (5e6, 8.0), (0.0, 15.0))   # (minimum adv in $, half-spread bp)
UNKNOWN_ADV_BPS = 25.0                                         # no volume known: assume an illiquid name
IMPACT_Y = 1.0
SELL_FEE_BPS = 0.3
BORROW_LIQUID_BPS = 30.0
BORROW_OTHER_BPS = 100.0
BORROW_LIQUID_ADV = 20e6


def half_spread_bps(adv: Optional[float]) -> float:
    if adv is None or adv <= 0 or adv != adv:
        return UNKNOWN_ADV_BPS
    for floor, bps in TIERS:
        if adv >= floor:
            return bps
    return TIERS[-1][1]


def impact_bps(trade_dollars: float, adv: Optional[float], sigma_daily: Optional[float]) -> float:
    if trade_dollars <= 0:
        return 0.0
    if adv is None or adv <= 0 or adv != adv:
        return UNKNOWN_ADV_BPS
    s = sigma_daily if sigma_daily and sigma_daily == sigma_daily else 0.02
    return IMPACT_Y * s * math.sqrt(trade_dollars / adv) * 1e4


def trade_cost_bps(trade_dollars: float, adv: Optional[float], sigma_daily: Optional[float], sell: bool = False) -> float:
    return half_spread_bps(adv) + impact_bps(trade_dollars, adv, sigma_daily) + (SELL_FEE_BPS if sell else 0.0)


def borrow_bps_year(adv: Optional[float]) -> float:
    return BORROW_LIQUID_BPS if (adv is not None and adv >= BORROW_LIQUID_ADV) else BORROW_OTHER_BPS


def describe() -> str:
    t = ", ".join(f"adv >= ${f / 1e6:g}M: {b:g} bp" for f, b in TIERS)
    return (f"half-spread by previous month's median dollar volume ({t}; unknown {UNKNOWN_ADV_BPS:g} bp) + square-root "
            f"impact {IMPACT_Y:g} x sigma x sqrt(trade/adv) + {SELL_FEE_BPS:g} bp fees on sales; short borrow "
            f"{BORROW_LIQUID_BPS:g} bp/yr (adv >= ${BORROW_LIQUID_ADV / 1e6:g}M) or {BORROW_OTHER_BPS:g} bp/yr")
