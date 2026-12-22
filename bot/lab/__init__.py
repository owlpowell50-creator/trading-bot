"""bot/lab - the learning lab: many small paper trades, each with its reason, its expectation and its result, so the
bots learn from trading (owner request, 22 Dec 2026: "the whole point is to have them trading ... the biggest thing is
having them learn").

Two books, both PAPER, both kept apart from the strategies they sit next to:

  day    in the day trader's account: 30 big US stocks, several ideas a session, flat by 15:55 New York (bot/lab/day.py)
  swing  in the theme baskets' account: names the baskets already hold, $1,000 each, for three sessions (bot/lab/swing.py)

How it learns (bot/lab/learn.py): every idea uses the same stop, target and size, and one of the "ideas" is a coin flip.
An idea is only called better or worse against that coin flip. After the close the results become lessons, a lesson
changes the size or the number of the next trades, and it is dropped again when later trades stop supporting it. No idea
is ever switched off completely, because an idea that stops trading stops teaching.

What a lesson may change: the lab's own trades, inside the fixed numbers below. It never touches the long-term bot, the
SPY/QQQ rule, the baskets, a limit or a stop, and it is never evidence for real money: an idea that keeps winning is
filed for the evidence pipeline like any other (PLAYBOOK sections 2 and 29).

None of these ideas has passed the evidence tests. They trade only while the owner's exceptions for them stand in
bot/approval_list.py, with his own words in them.

    state/lab/day_trades.jsonl, swing_trades.jsonl   entries and outcomes (hash-chained; one writer each)
    state/lab/lessons.jsonl                          lessons learned and dropped (hash-chained; the close job writes)
"""
from __future__ import annotations

from ..data import ROOT

DIR = ROOT / "state" / "lab"
DAY_STRATEGY = "learning-lab@v1"
SWING_STRATEGY = "learning-swing@v1"

# ---- the day book. Every limit of the day trader (bot/killswitch.py, bot/risk_guard.py) applies on top of these.
RISK_USD = 50.0            # planned loss of a normal trade: a tenth of what the SPY/QQQ rule may risk
MAX_NOTIONAL = 12_000.0    # one position
MAX_ENTRIES = 12           # a day, counted at the broker: more than this is a fault, not a busy day
DAY_USED_MAX = 1_200.0     # no new lab trade once the account's loss today plus every open stop reaches this. With the
                           # SPY/QQQ rule's $750 on top it stays inside the 2% day limit that would pause the account.
# How a trade ends: (stop as a share of the stock's usual daily range, target as a multiple of the stop). All ideas always
# share one of these. Every finished trade is also worked out with the other four, on the prices that really followed, and
# a clear winner among them becomes the way all later trades end (learn.py). That learns much faster than comparing ideas,
# because it sets the same trade against itself.
EXITS = {"normal": (0.4, 1.5), "nearer target": (0.4, 0.75), "farther target": (0.4, 3.0), "tighter stop": (0.25, 1.5), "wider stop": (0.6, 1.5)}
MORNING, AFTERNOON = ("10:00", "10:45"), ("14:20", "15:00")

# ---- the swing book
SWING_USD = 1_000.0
SWING_MAX_OPEN = 9
SWING_DAYS = 3
SWING_STOP_ATR = 2.0


def allowed(book: str) -> bool:
    """Does the owner's exception for this book stand? No exception with his words = no trades."""
    from .. import approval_list as AL
    bot, strat = ("day-trader", DAY_STRATEGY) if book == "day" else ("themes", SWING_STRATEGY)
    return bool(AL.approved(bot, strat))
