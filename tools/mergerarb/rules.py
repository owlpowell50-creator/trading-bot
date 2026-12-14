"""The exact merger-arbitrage rules, written before any price was looked at (14 Dec 2026), and the grid the
walk-forward may choose from. Every grid point is one counted trial. Research only.

THE ACCOUNT-FIT STRATEGY: long the target of an agreed CASH deal (no short leg: both paper accounts are long only)

Which deals qualify (all must hold, using only what was public at the close of the entry day):
  Q1 deal type       the first deal filing's terms are all cash (no stock component); a contingent value right on top
                     is allowed (it is ignored: valued at zero)
  Q2 friendly        not hostile or unsolicited, not a blank-check (SPAC) company, not the acquirer's own filing
  Q3 the symbol      the target's symbol comes from the filing text, else from Alpaca's list of active AND delisted
                     stocks by company name (never from today's ticker list, which would select on the outcome), and
                     its price just after the filing is between 60% and 115% of the cash price (a wrong symbol or a
                     broken parse fails this)
  Q4 price           target close >= $5
  Q5 size            20-day average dollar volume before the entry day >= MIN_ADV, and the equity value (record-date
                     shares x cash price) >= $100 million when the filing states the share count
  Q6 spread          gross spread (cash price / close - 1) between MIN_SPREAD and MAX_SPREAD; a negative spread (the
                     market expects a higher bid) or a very wide one (the market expects a break) is skipped
  Q7 annualised      (1 + spread) ^ (365 / days to the expected close) - 1 >= 4% a year; days = expected close in the
                     first filing (the END of the stated period) minus the entry day, at least 30; 180 if not stated
  Q8 regulatory risk if REG = "exclude_high": skip deals whose first filing names China's SAMR/MOFCOM, or three or
                     more regulator groups beyond the routine HSR filing (a second request counts one), or a financing
                     condition
When:   the first day the deal qualifies within ENTRY_WINDOW (20) trading days after its first deal filing (the
        filing day itself never counts: the trade is at the close of a later day)

Position limits per deal (inside the existing limits, which are only read, never changed):
  L1 downside        estimated loss if the deal breaks = 1.5 x max(1 - unaffected / close, 10%), where unaffected =
                     the close 5 trading days before the announcement (public at entry)
  L2 risk per deal   weight = MAX_TRADE_RISK (bot.risk_lock, 1% of equity) / downside, so a break that falls to the
                     unaffected price with the 1.5x margin costs at most 1% of equity
  L3 cap per deal    weight <= 5% of equity
  L4 no leverage     total weight <= 100% (bot.risk_lock MAX_GROSS_EXPOSURE); a deal that does not fit is skipped
Exit:  E1 completion: held to the last trading day (the cash consideration is what the last close converges to)
       E2 termination: sold at the close of the first trading day AFTER the target's termination 8-K is filed
       E3 time stop: sold when the deal has not closed EXPECTED_CLOSE + 180 days (no expected close: entry + 540 days)
       E4 the data end: marked to market
Costs: 20 bp per side (each buy and each sale before completion; the cash payout at completion has none), re-priced
       at 0x, 2x and 3x by the evidence harness. Cash not invested earns the T-bill ETF (BIL).

THE RESEARCH-ONLY VARIANT (not eligible for either account: it needs a short sale)
  Stock and mixed deals with a fixed exchange ratio (no collar, no election): long the target, short RATIO acquirer
  shares per target share, same Q2-Q8 (spread = (ratio x acquirer close + cash) / target close - 1), same limits on
  the long leg, short leg at equal-value hedge, borrow cost 0.5% a year on the short value.
"""
from __future__ import annotations

from typing import Dict, List

ENTRY_WINDOW = 20
MIN_PRICE = 5.0
MIN_EQUITY_VALUE = 100e6
MIN_ANNUALISED = 0.04
DEFAULT_DAYS = 180
TIME_STOP_DAYS = 180
TIME_STOP_NO_DATE = 540
DOWNSIDE_FLOOR = 0.10
DOWNSIDE_MARGIN = 1.5
CAP_PER_DEAL = 0.05
COST_BPS = 20.0
BORROW_BPS_YEAR = 50.0
SYMBOL_BAND = (0.60, 1.15)

# the walk-forward grid: 2 x 2 x 2 x 2 = 16 trials for the account-fit strategy
GRID: Dict[str, list] = {
    "min_spread": [0.005, 0.02],
    "max_spread": [0.10, 0.25],
    "reg": ["all", "exclude_high"],
    "min_adv": [2e6, 1e7],
}
# the source-style default (the textbook rule: every friendly cash deal with a positive spread, liquid targets)
PARAMS = {"min_spread": 0.005, "max_spread": 0.25, "reg": "all", "min_adv": 2e6}


def label(p: dict) -> str:
    return ",".join(f"{k}={p[k]}" for k in sorted(p))


def grid_points(grid: Dict[str, list] = GRID) -> List[dict]:
    pts = [{}]
    for k in sorted(grid):
        pts = [dict(q, **{k: v}) for q in pts for v in grid[k]]
    return pts


def regulatory_high(flags: dict) -> bool:
    if not flags:
        return False
    return bool(flags.get("regulatory_high") or flags.get("financing_condition"))


def annualised(spread: float, days: int) -> float:
    days = max(int(days), 30)
    if spread <= -1:
        return -1.0
    return (1 + spread) ** (365.0 / days) - 1


def downside(close: float, unaffected) -> float:
    base = DOWNSIDE_FLOOR
    if unaffected and close and unaffected > 0:
        base = max(1 - unaffected / close, DOWNSIDE_FLOOR)
    return DOWNSIDE_MARGIN * base


def weight(close: float, unaffected, max_trade_risk: float) -> float:
    return min(CAP_PER_DEAL, max_trade_risk / downside(close, unaffected))
