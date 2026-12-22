"""Turn the collected history into what the chart draws. Pure: no network, no files. The rules:

  - `actual` is the account's own end-of-day value every session, never changed; `ran` says whether the bot did its job.
  - an estimate is a separate line. It starts from the last real value before the bot stopped, and it is not bent to meet
    the account again: where the bot resumes, the real line carries on from the real value and the gap stays visible.
"""
from __future__ import annotations

# Why a session was missed, checked against the GitHub runs of 1-21 Dec 2026.
LATE = "GitHub started the job hours late, after its window"
LT_WHY = {"2026-12-02": "The daily run failed", "2026-12-09": "The daily run failed: a key was blank",
          "2026-12-10": "The daily run failed its own checks before trading", "2026-12-11": "The daily run failed its own checks before trading",
          "2026-12-14": "Alpaca refused the account's keys"}
DT_WHY = {"2026-12-01": "GitHub started the morning job about two hours late", "2026-12-02": "GitHub started the morning job about an hour late",
          "2026-12-09": "The morning job had no keys"}
TH_WHY = {"2026-12-14": "The run failed"}


def missed(bot: str, sessions: list, ran: set, start: str, half: set) -> dict:
    why = {"long-term": LT_WHY, "day-trader": DT_WHY, "themes": TH_WHY}[bot]
    out = {}
    for d in sessions:
        if d >= start and d not in ran:
            if bot == "day-trader" and d in half:
                continue                          # it never trades a half day: its rule, not a gap
            out[d] = why.get(d, LATE)
    return out


def walk(start_value: float, days: list, results: dict) -> list:
    v, pts = start_value, []
    for d in days:
        v += (results.get(d) or {}).get("pnl") or 0.0
        pts.append([d, round(v, 2)])
    return pts


def last_before(rows: list, d: str) -> list:
    return [r for r in rows if r[0] < d][-1]


def runs_of(days: list, sessions: list) -> list:
    """Split days into unbroken stretches of sessions."""
    out = []
    for d in days:
        if out and sessions.index(d) == sessions.index(out[-1][-1]) + 1:
            out[-1].append(d)
        else:
            out.append([d])
    return out


def build(raw: dict, ran: dict, payouts: list = ()) -> dict:
    ses, half, real = raw["sessions"], set(raw["half_days"]), raw["real"]
    lt, dt, off = raw["long_term"], raw["day_trader"], raw["orders_off"]
    out = {}
    for key, title, start in (("long-term", "Long-term bot", "2026-11-12"), ("day-trader", "Day trader", "2026-11-16"),
                              ("themes", "Theme baskets", "2026-12-09")):
        rows = [r for r in real[key] if r[0] >= start]
        gone = missed(key, ses, ran[key], "2026-11-17" if key == "day-trader" else start, half)
        c = out[key] = {"title": title, "actual": [[d, v, d not in gone] for d, v in rows], "missed": gone, "estimates": []}
        if key == "long-term":
            est = [p[0] for p in lt["points"]]
            c["marks"] = [{"date": x["ex_date"], "text": f"${x['amount']:,.0f} fund payout, not credited by the practice broker"}
                          for x in payouts]
            c["estimates"].append({"kind": "missed", "points": [last_before(rows, est[0])] + lt["points"]})
        elif key == "day-trader":
            est = [d for d in gone if d not in off]
            for kind, stretch in [("missed", s) for s in runs_of(est, ses)] + [("orders-off", s) for s in runs_of(off, ses)]:
                a = last_before(rows, stretch[0])
                c["estimates"].append({"kind": kind, "points": [a] + walk(a[1], stretch, dt)})
        else:
            est = []
        apart = set(est) | (set(off) if key == "day-trader" else set())
        c["held"] = [d for d in gone if d not in apart]     # nothing was due: the real value is the whole story
    return out
