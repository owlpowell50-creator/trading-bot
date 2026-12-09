"""The firm's trading playbook: decades of published trading practice written as numbered rules with checks.

This is not a claim of expertise. Each rule names the tradition it comes from so it can be read at the source,
and each has a check the code can run. A rule the code cannot check for a trade returns UNKNOWN, never PASS.

Mode: SHADOW. The playbook scores every paper fill after the fact (firm/review.py) and the firm's own shadow book
before the fact. It does not block the bots' orders: wiring it into the order path would change the bots' rules,
which only the owner can do (PLAYBOOK section 13). Switching to ENFORCE is a proposal the CIO sends the owner.

Account limits (2% daily loss, 8% drawdown, 1% risk per order) are read from bot/killswitch.py, never restated.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

from bot import killswitch

MODE = "SHADOW"
MAX_POSITION = 0.25        # largest single holding, share of equity (diversification; the bots' own cap is 0.60)
MAX_HEAT = 0.06            # total open risk across positions, share of equity (Turtle-style portfolio heat)
STOP_ATR = 2.0             # assumed stop distance in ATRs when a strategy has no explicit stop (Turtle "2N")
COOL_OFF_DAYS = 5          # trading days without new risk after a kill-switch event
RISK_REDUCING = {"CASH", "BIL", "SHV", "SGOV"}


@dataclass
class Rule:
    id: str
    name: str
    source: str
    why: str
    check: Callable[[dict], Optional[bool]]   # True pass, False break, None unknown


def _buy(t):
    return str(t.get("side", "")).upper() == "BUY" and t.get("asset") not in RISK_REDUCING


def _risk(t) -> Optional[float]:
    if t.get("stop_distance") is not None and t.get("units") is not None:
        return float(t["units"]) * float(t["stop_distance"])
    if t.get("atr") is not None and t.get("units") is not None:
        return float(t["units"]) * STOP_ATR * float(t["atr"])
    return None


def r1(t):
    if not _buy(t):
        return True
    risk, eq = _risk(t), t.get("equity")
    return None if risk is None or not eq else risk <= killswitch.MAX_TRADE_RISK * eq + 1e-9


def r2(t):
    if not _buy(t):
        return True
    return True if (t.get("stop_distance") is not None or t.get("exit_rule")) else False


def r3(t):
    if not _buy(t):
        return True
    px, sma = t.get("price"), t.get("sma200")
    return None if px is None or sma is None else px > sma


def r4(t):
    if not _buy(t):
        return True
    pl = t.get("position_unrealized_pl")
    return None if pl is None else not (t.get("position_value_before", 0) > 0 and pl < 0)


def r5(t):
    if not _buy(t):
        return True
    after, eq = t.get("position_value_after"), t.get("equity")
    return None if after is None or not eq else after <= MAX_POSITION * eq + 1e-6


def r6(t):
    if not _buy(t):
        return True
    heat, eq = t.get("portfolio_heat_after"), t.get("equity")
    return None if heat is None or not eq else heat <= MAX_HEAT * eq + 1e-6


def r7(t):
    dd, day = t.get("drawdown"), t.get("daily_pnl")
    if dd is None and day is None:
        return None
    if not _buy(t):
        return True
    return not ((dd is not None and dd <= -killswitch.MAX_DRAWDOWN) or (day is not None and day <= -killswitch.MAX_DAILY_LOSS))


def r8(t):
    if not _buy(t):
        return True
    d = t.get("days_since_kill_event")
    return True if d is None else d >= COOL_OFF_DAYS


def r9(t):
    if str(t.get("side", "")).upper() != "BUY":
        return True
    v, cash = t.get("value"), t.get("cash_before")
    return None if v is None or cash is None else v <= cash + 1e-6


def r10(t):
    if not _buy(t):
        return True
    return t.get("strategy_status") in ("passed-gate", "owner-approved-trial")


def r11(t):
    o = t.get("market_open")
    return None if o is None else bool(o)


def r12(t):
    if not _buy(t):
        return True
    return t.get("asset") in t.get("universe", ()) if t.get("universe") else None


RULES: List[Rule] = [
    Rule("P1", "Risk at most 1% of equity per trade", "Turtle Traders (Faith, 2007); Van Tharp position sizing",
         "Survival first: a string of 20 losses at 1% costs about 18%, not ruin.", r1),
    Rule("P2", "Know the exit before the entry", "Turtle rules; Seykota; every systematic trend school",
         "A trade without a stop or exit rule has unlimited intended risk.", r2),
    Rule("P3", "Buy only in an uptrend (price above its 200-day average)", "Faber (2007) timing model; Dow theory lineage",
         "Trend filters historically cut the deepest drawdowns, at the cost of whipsaws.", r3),
    Rule("P4", "Never add to a losing position", "Livermore; Turtle pyramiding only into profits",
         "Averaging down concentrates risk exactly when the market says you are wrong.", r4),
    Rule("P5", f"No single holding above {MAX_POSITION:.0%} of equity", "Diversification (Markowitz); prop-desk concentration limits",
         "One position should not be able to end the firm.", r5),
    Rule("P6", f"Total open risk (heat) at most {MAX_HEAT:.0%} of equity", "Turtle unit limits; portfolio heat (Tharp)",
         "Correlated positions fail together; cap the sum, not just each one.", r6),
    Rule("P7", "No new risk past the kill-switch limits (2% day, 8% drawdown)", "bot/killswitch.py; prop-firm loss limits",
         "The firm's hard stop. Mandatory; never loosened.", r7),
    Rule("P8", f"Cool off {COOL_OFF_DAYS} trading days after a kill-switch event", "Prop-desk practice after a max-loss day",
         "Stops revenge trading; forces a review before risk returns.", r8),
    Rule("P9", "No leverage, no shorting: buys paid from cash", "Cash-account discipline",
         "Paper results must be reachable with the money the firm actually has.", r9),
    Rule("P10", "Trade only strategies that passed the gate or the owner approved as a trial", "Pre-registration (research practice)",
         "Stops a backtest-only idea from reaching the account.", r10),
    Rule("P11", "Orders only while the market is open", "Execution practice",
         "Off-hours orders fill at stale or gapped prices.", r11),
    Rule("P12", "Only instruments on the approved list", "Liquidity and operational risk control",
         "Thin or unknown instruments break sizing and stops.", r12),
]
BY_ID: Dict[str, Rule] = {r.id: r for r in RULES}


def score(trade: dict) -> Dict[str, str]:
    out = {}
    for r in RULES:
        try:
            v = r.check(trade)
        except Exception:  # noqa: BLE001
            v = None
        out[r.id] = "PASS" if v is True else ("BREAK" if v is False else "UNKNOWN")
    return out


def breaks(trade: dict) -> List[str]:
    return [k for k, v in score(trade).items() if v == "BREAK"]


def note() -> str:
    lines = ["---", "categories:", '  - "[[Bot docs]]"', "tags: [firm, playbook]", "---",
             "# Firm Playbook", "",
             "> [!info] Rules, not expertise", "> Each rule names where it comes from and has a check the code runs on every",
             f"> paper fill. Mode: **{MODE}** (scores and logs; the bots' order path is unchanged). Account limits come from",
             f"> `bot/killswitch.py`: {killswitch.MAX_DAILY_LOSS:.0%} daily loss, {killswitch.MAX_DRAWDOWN:.0%} drawdown, "
             f"{killswitch.MAX_TRADE_RISK:.0%} risk per order.", "",
             "| # | Rule | Source | Why |", "|---|---|---|---|"]
    lines += [f"| {r.id} | {r.name} | {r.source} | {r.why} |" for r in RULES]
    lines += ["", "UNKNOWN means the data to check the rule was missing for that trade. It is counted, never treated as a pass.", ""]
    return "\n".join(lines)
