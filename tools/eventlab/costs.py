"""Fills and costs for the event-driven backtester: auction and continuous prices, half-spread, slippage, square-root
impact, a participation cap, commission, the SEC section 31 fee and FINRA's trading activity fee by trade date, and
short borrow. Standard library only. Deterministic: no random noise (the FB72 cost model's random spread noise, about
34 bp, was the bug that made its cost tests meaningless).

Every number is an assumption unless it says where it came from; the result of a run lists them all.

Auctions: the opening and closing prints of a daily bar are the primary market's auction prices (NYSE, Nasdaq and
Cboe run single-price auctions at 09:30 and 16:00). An auction crosses at one price, so it pays no half-spread; it pays
slippage and impact only. Continuous fills (a limit or stop inside the day) pay the half-spread too.

Checked against real data in tools.eventlab.calibrate: the paper accounts' own fills (state/costs.json, measured
against the quote at the order: 2.39 bp per entry on 7 trades, Nov-Dec 2026) and spread estimates from daily highs,
lows and closes (Abdi and Ranaldo 2017; Corwin and Schultz 2012).
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Tuple

# SEC section 31 fee on covered sales, dollars per million of proceeds, by the date it starts. Sources: SEC fee rate
# advisories (sec.gov/rules-regulations/fee-rate-advisories): $27.80 from 22 May 2023; $0.00 from 14 May 2025 (mid-year
# adjustment, still $0.00 through 3 Apr 2026); $20.60 from 4 Apr 2026 (advisory 2026-2, read 13 Dec 2026).
# Before 22 May 2023 the rate moved between about $5 and $30 a million; $27.80 stands in for those years (stated).
SEC_FEE_PER_MILLION: List[Tuple[str, float]] = [("0000-01-01", 27.80), ("2025-05-14", 0.0), ("2026-04-04", 20.60)]
# FINRA trading activity fee on covered equity sales: (start, dollars per share, cap per trade). 2026-2028 from FINRA's
# fee adjustment schedule (SR-FINRA-2024-019, read 13 Dec 2026): $0.000195 a share, at most $9.79. Earlier years:
# $0.000166 and $8.30 (the 2024 rate, also in bot/reality/execution.py DEFAULT_COSTS), stated as an assumption.
TAF: List[Tuple[str, float, float]] = [("0000-01-01", 0.000166, 8.30), ("2026-01-01", 0.000195, 9.79),
                                        ("2029-01-01", 0.000232, 11.61)]


def _dated(table, day: str):
    cur = table[0]
    for row in table:
        if row[0] <= day:
            cur = row
    return cur


def sec_fee(day: str, proceeds: float) -> float:
    return abs(proceeds) * _dated(SEC_FEE_PER_MILLION, day)[1] / 1e6


def taf(day: str, shares: float) -> float:
    _, rate, cap = _dated(TAF, day)
    return min(abs(shares) * rate, cap)


@dataclass
class CostModel:
    half_spread_bps: float = 1.0       # continuous fills only; liquid ETFs (calibrate: SPY quoted spread ~0.15 bp,
                                       # the paper fills paid 2.4 bp all in)
    slippage_bps: float = 1.0          # every fill: adverse move between the decision and the print
    auction_slippage_bps: float = 0.5  # auction fills: no spread, but the print moves against a market order
    impact_coef: float = 0.1           # x daily volatility x sqrt(shares / day's volume); needs volume
    participation_cap: float = 0.10    # continuous fills: at most 10% of the day's volume
    open_auction_share: float = 0.02   # share of daily volume that trades in the opening auction (assumption)
    close_auction_share: float = 0.08  # closing auction share of daily volume (US 2020s: roughly 7-10%)
    auction_participation: float = 0.10  # at most 10% of the auction's volume
    commission_per_share: float = 0.0  # the paper accounts' broker charges no commission on US stocks and ETFs
    commission_min: float = 0.0
    borrow_bps_year: float = 50.0      # general-collateral borrow on short stock (hard-to-borrow names cost far more)
    short_rebate: bool = False         # short proceeds earn nothing (retail accounts rarely get a rebate)
    regulatory_fees: bool = True
    notes: List[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        d = asdict(self)
        d["sec_fee_per_million"] = SEC_FEE_PER_MILLION
        d["taf"] = TAF
        return d

    def scaled(self, k: float) -> "CostModel":
        """The same model with every cost multiplied by k (for the 0x / 2x / 3x cost runs)."""
        c = CostModel(**{**asdict(self)})
        for f in ("half_spread_bps", "slippage_bps", "auction_slippage_bps", "impact_coef", "commission_per_share",
                  "commission_min", "borrow_bps_year"):
            setattr(c, f, getattr(self, f) * k)
        c.regulatory_fees = self.regulatory_fees and k > 0
        return c

    def capacity(self, venue: str, volume: Optional[float]) -> Optional[float]:
        """Most shares one fill may take, or None when volume is unknown (then no cap is applied, and the result says so)."""
        if not volume:
            return None
        if venue == "open auction":
            return volume * self.open_auction_share * self.auction_participation
        if venue == "close auction":
            return volume * self.close_auction_share * self.auction_participation
        return volume * self.participation_cap

    def execute(self, day: str, qty: float, ref: float, venue: str, volume: Optional[float] = None,
                daily_vol: Optional[float] = None) -> Tuple[float, Dict[str, float]]:
        """(fill price, {cost: dollars}) for `qty` shares (signed) against the reference price `ref`."""
        side = 1.0 if qty > 0 else -1.0
        n = abs(qty)
        bps = self.auction_slippage_bps if venue != "continuous" else self.slippage_bps
        spread = self.half_spread_bps if venue == "continuous" else 0.0
        impact = 0.0
        if volume and daily_vol and self.impact_coef:
            impact = self.impact_coef * daily_vol * math.sqrt(n / volume) * 1e4    # in bps
        px = ref * (1 + side * (bps + spread + impact) / 1e4)
        costs = {"spread": n * ref * spread / 1e4, "slippage": n * ref * bps / 1e4, "impact": n * ref * impact / 1e4,
                 "commission": max(n * self.commission_per_share, self.commission_min if n else 0.0),
                 "sec_fee": 0.0, "taf": 0.0}
        if side < 0 and self.regulatory_fees:
            costs["sec_fee"] = sec_fee(day, n * px)
            costs["taf"] = taf(day, n)
        return px, costs


# --- spread estimators from daily bars (for calibration; tools.eventlab.calibrate) ---------------------------------

def abdi_ranaldo(highs: List[float], lows: List[float], closes: List[float]) -> Optional[float]:
    """Abdi and Ranaldo (2017), Review of Financial Studies 30(12): the effective spread S (as a fraction of price)
    with S^2 = 4 E[(c_t - eta_t)(c_t - eta_{t+1})], c = log close, eta = log mid-range. Negative estimates set to 0 (as
    the paper's full-sample estimator: the products are averaged first and a negative mean gives 0). Flooring each
    two-day product at 0 before averaging, as one might, turns pure noise into a spread of tens of bp on SPY."""
    vals = []
    for t in range(len(closes) - 1):
        if None in (highs[t], lows[t], closes[t], highs[t + 1], lows[t + 1]):
            continue
        c = math.log(closes[t])
        e0 = (math.log(highs[t]) + math.log(lows[t])) / 2
        e1 = (math.log(highs[t + 1]) + math.log(lows[t + 1])) / 2
        vals.append(4 * (c - e0) * (c - e1))
    if len(vals) < 20:
        return None
    m = sum(vals) / len(vals)
    return math.sqrt(m) if m > 0 else 0.0


def corwin_schultz(highs: List[float], lows: List[float]) -> Optional[float]:
    """Corwin and Schultz (2012), Journal of Finance 67(2): spread from two-day high-low ranges, negatives set to 0,
    averaged (no overnight-return adjustment)."""
    k = 3 - 2 * math.sqrt(2)
    vals = []
    for t in range(len(highs) - 1):
        h0, l0, h1, l1 = highs[t], lows[t], highs[t + 1], lows[t + 1]
        if None in (h0, l0, h1, l1) or l0 <= 0 or l1 <= 0:
            continue
        beta = math.log(h0 / l0) ** 2 + math.log(h1 / l1) ** 2
        gamma = math.log(max(h0, h1) / min(l0, l1)) ** 2
        alpha = (math.sqrt(2 * beta) - math.sqrt(beta)) / k - math.sqrt(gamma / k)
        s = 2 * (math.exp(alpha) - 1) / (1 + math.exp(alpha))
        vals.append(max(s, 0.0))
    if len(vals) < 20:
        return None
    return sum(vals) / len(vals)
