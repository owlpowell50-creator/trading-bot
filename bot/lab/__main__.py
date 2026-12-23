"""python -m bot.lab swing | status | note | verify | rehearse [SESSIONS]

swing     the theme account's learning trades (GitHub, after the baskets' own run; sends paper orders only while the owner's exception stands)
status    what each idea has done and which lessons are in force
note      rebuild "Trade Lessons/Learning Lab.md"
verify    check the hash chains
rehearse  replay the day book over past sessions with real prices: no account is read and no order can be sent
"""
from __future__ import annotations

import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from . import allowed
from . import learn as LN


def main(argv) -> int:
    cmd = argv[0] if argv else "status"
    today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    if cmd == "swing":
        from . import swing
        from .. import theme_trader as TT
        from firm import equities
        on = allowed("swing")
        if not on and not swing.open_units():
            print("swing lab: off (no owner's exception in force for it in bot/approval_list.py)")
            return 0
        k = TT.keys()
        if not k:
            print("swing lab: the theme account has no keys here")
            return 0
        api, data = TT.Client(*k), TT.Client(*equities.data_keys())
        TT.check_account(api)
        if not api("GET", "/v2/clock").get("is_open"):
            print("swing lab: the market is shut")
            return 0
        busy, paused = swing.basket_day(TT.load(), today, TT.month_end_today(data, today))
        print(swing.run(today, api, data, rebalancing=busy, buy=on, paused=paused))
        return 0
    if cmd == "status":
        from .note import BOOKS, table
        logs = LN.logs()
        for b, (title, _) in BOOKS.items():
            print(f"{title}: {'on' if allowed(b) else 'off'}")
            print("\n".join(table(b, LN.closed(logs[b]), {k: v for k, v in LN.in_force(logs['lessons']).items() if v['book'] == b})))
        return 0
    if cmd == "note":
        from . import note
        note.write(today)
        return 0
    if cmd == "verify":
        bad = [f"{k}: {p}" for k, l in LN.logs().items() for p in l.verify()[1]]
        print("\n".join(bad) or "all three records verify")
        return 1 if bad else 0
    if cmd == "rehearse":
        from . import rehearse
        return rehearse.main(argv[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
