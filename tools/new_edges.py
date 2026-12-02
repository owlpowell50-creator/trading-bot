"""
new_edges.py - independent day-trading ideas, put through the same gate as everything else.

One day-trading rule on two ETFs is fragile: if that one edge fades, the day trader has nothing. These are
well-known intraday effects that do not depend on opening-range breakouts. Each was written down BEFORE testing,
with exactly one version (no tuning), and runs on the same real 5-minute SIP bars of SPY and QQQ since 2016 that
the live rule's research uses (data/orb_5min.json.gz, cached on GitHub):

  E1 Intraday momentum   the move from yesterday's close to 10:00 sets the direction of the last half hour
                         (trade 15:30 -> 16:00 that way)
  E2 Overnight drift     hold from the close (15:55 bar) to the next day's open
  E3 Gap fade            when the open gaps more than 0.5% from yesterday's close, trade against it 09:35 -> 11:00

Without a stop, 1R is defined as 1% of the entry price. Costs: 2 bp a round trip. An idea is 'dead' if it fails
the both-halves rule (2016-20 and 2021-now must both be positive) or any breaker test (last 30% alone, double costs,
2020 and 2022); otherwise 'testing'. Nothing is ever marked alive here: only the owner adopts a rule.
Also reports how each idea's daily results correlate with the live rule's, which is the point: a new edge only
helps if it is not the same bet. Writes state/new_edges.json, "20 - New Edges Research.md", and the ledger.
Run on GitHub (needs market-data keys for new days): python -m tools.new_edges
"""
from __future__ import annotations

import json
import statistics as stt
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.orb_research import COST, SPLIT, confirmed_trade, features, load_bars, stats, try_to_kill  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "state" / "new_edges.json"
NOTE = ROOT / "20 - New Edges Research.md"
ONE_R = 0.01

IDEAS = {
    "E1": ("Intraday momentum: the move to 10:00 sets the direction of the last half hour (SPY/QQQ)",
           "Late-day trading by funds rebalancing and hedging tends to follow the day's early direction."),
    "E2": ("Overnight drift: hold SPY/QQQ from the close to the next open",
           "Much of the index's long-run gain has historically come overnight."),
    "E3": ("Gap fade: trade against opening gaps over 0.5% from 09:35 to 11:00 (SPY/QQQ)",
           "Large opening gaps partly reverse as early overreaction fades."),
}


def bar_at(bs, hm):
    return next((b for b in bs if b[0] == hm), None)


def trades_for(cache):
    out = {k: [] for k in IDEAS}
    for s, days in cache.items():
        ds = sorted(days)
        for i in range(1, len(ds)):
            d, bs, prev = ds[i], days[ds[i]], days[ds[i - 1]]
            if len(bs) < 70 or bs[0][0] != "09:30" or not prev:
                continue
            pc, op = prev[-1][4], bs[0][1]
            b955, b1530, b1555 = bar_at(bs, "09:55"), bar_at(bs, "15:30"), bar_at(bs, "15:55")
            if b955 and b1530 and b1555:
                side = 1 if b955[4] > pc else -1
                e, x = b1530[1], b1555[4]
                out["E1"].append(dict(date=d, sym=s, side=side, entry=e, risk=e * ONE_R, r=(side * (x / e - 1) - COST) / ONE_R))
            out["E2"].append(dict(date=d, sym=s, side=1, entry=pc, risk=pc * ONE_R, r=((op / pc - 1) - COST) / ONE_R))
            gap = op / pc - 1
            b935, b1055 = bar_at(bs, "09:35"), bar_at(bs, "10:55")
            if abs(gap) > 0.005 and b935 and b1055:
                side = -1 if gap > 0 else 1
                e, x = b935[1], b1055[4]
                out["E3"].append(dict(date=d, sym=s, side=side, entry=e, risk=e * ONE_R, r=(side * (x / e - 1) - COST) / ONE_R))
    return out


def live_rule_daily(cache):
    """Daily R of the live rule (confirmed pair, 20-day trend, 3x target), for the correlation check."""
    ctx, daily = features(cache), {}
    spy, qqq = cache.get("SPY", {}), cache.get("QQQ", {})
    for d in set(spy) & set(qqq):
        for s, me, other in (("SPY", spy[d], qqq[d]), ("QQQ", qqq[d], spy[d])):
            t, f = confirmed_trade(me, s, other, 3.0), ctx.get((s, d)) or {}
            if t and f.get("sma20") and (t["entry"] > f["sma20"]) == (t["side"] == 1):
                daily[d] = daily.get(d, 0.0) + t["r"]
    return daily


def corr(a: dict, b: dict):
    ks = [k for k in a if k in b]
    if len(ks) < 30:
        return None
    x, y = [a[k] for k in ks], [b[k] for k in ks]
    try:
        return stt.correlation(x, y)
    except Exception:  # noqa: BLE001
        return None


def judge(tr, live_daily):
    first, second = [t["r"] for t in tr if t["date"] < SPLIT], [t["r"] for t in tr if t["date"] >= SPLIT]
    k = try_to_kill(tr)
    halves_ok = bool(first and second and stt.mean(first) > 0 and stt.mean(second) > 0)
    daily = {}
    for t in tr:
        daily[t["date"]] = daily.get(t["date"], 0.0) + t["r"]
    failed = ([] if halves_ok else ["not positive in both halves"]) + k["failed"]
    return dict(all=stats([t["r"] for t in tr]), first=stats(first), second=stats(second), kill=k,
                corr_with_live=corr(daily, live_daily), status="testing" if not failed else "dead", failed=failed)


def run(http=None):
    if http is None:
        from bot.daytrade_live import Alpaca
        api = Alpaca()
        http = lambda m, p: api.call(m, p, data=True)  # noqa: E731
    cache = load_bars(http)
    live = live_rule_daily(cache)
    res = {"generated": date.today().isoformat(), "one_r": "1% of entry price", "cost_round_trip": COST, "ideas": {}}
    from bot import ledger as L
    for k, tr in trades_for(cache).items():
        j = judge(tr, live)
        idea, why = IDEAS[k]
        res["ideas"][k] = dict(idea=idea, rationale=why, **j)
        ok, e = L.check(idea)
        if ok:
            a = j["all"]
            ev = (f"{a.get('n', 0)} trades 2016-now, {a.get('avg', 0):+.3f}R (1R = 1% of price), 2016-20 {j['first'].get('avg', 0):+.3f}R, "
                  f"2021-now {j['second'].get('avg', 0):+.3f}R; last 30% {j['kill']['sealed'].get('avg', 0):+.3f}R, at 2x costs "
                  f"{j['kill']['sealed_2x'].get('avg', 0):+.3f}R; correlation with the live rule {j['corr_with_live'] if j['corr_with_live'] is not None else 'n/a'}")
            L.record(idea, "day trader", j["status"], "failed: " + "; ".join(j["failed"]) if j["failed"] else "passed the gate - paper-test candidate for the owner",
                     ev, variants=1)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    write_note(res)
    return res


def write_note(res):
    L_ = ["---", "type: research", "categories:", '  - "[[Research]]"', f"updated: {res['generated']}", "generated: tools/new_edges.py",
          "tags:", "  - trading-bot", "  - research", "---", "", "# 20 - New Edges Research", "",
          "Independent day-trading ideas, each written down before testing with one version only, on real 5-minute SIP bars of SPY and QQQ "
          "since 2016. 1R = 1% of the entry price; costs 2 bp a round trip. Dead if it fails the both-halves rule or any breaker test.", "",
          "| Idea | Trades | Avg R | 2016-20 | 2021-now | Last 30% | At 2x costs | Corr. with live rule | Verdict |", "|---|---|---|---|---|---|---|---|---|"]
    for k, x in res["ideas"].items():
        f = lambda s: f"{s.get('avg', 0):+.3f}" if s.get("n") else "—"  # noqa: E731
        c = x["corr_with_live"]
        L_.append(f"| {x['idea']} | {x['all'].get('n', 0)} | {f(x['all'])} | {f(x['first'])} | {f(x['second'])} | {f(x['kill']['sealed'])} | "
                  f"{f(x['kill']['sealed_2x'])} | {'—' if c is None else f'{c:+.2f}'} | **{x['status']}**" + (f": {'; '.join(x['failed'])}" if x["failed"] else "") + " |")
    L_ += ["", "A 'testing' idea is a candidate for paper trading, chosen by the owner; it is never switched on automatically. "
           "Low correlation with the live rule is what makes a new edge worth having.", "",
           "Related: [[Every trading idea is logged before it is tested]] · [[A rule must survive the try-to-kill-it tests before it trades]] · [[17 - Day Trader Research]]", ""]
    NOTE.write_text("\n".join(L_))


if __name__ == "__main__":
    run()
