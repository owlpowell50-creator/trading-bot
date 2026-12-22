"""The owner's page about the learning lab, and the lines for his daily report. Reads the lab's records only."""
from __future__ import annotations

from ..data import ROOT
from . import SWING_DAYS, allowed
from . import learn as LN
from .ideas import AFTERNOON, CONTROL, MORNING, NAMES, SWING

NOTE = ROOT / "Trade Lessons" / "Learning Lab.md"
BOOKS = {"day": ("The day trader's learning trades", list(dict.fromkeys(MORNING + AFTERNOON))),
         "swing": (f"The theme account's learning trades (held {SWING_DAYS} days)", list(SWING))}


def money(v: float) -> str:
    return f"{'-' if round(v) < 0 else '+'}${abs(v):,.0f}"


def _cell(x) -> str:
    return str(x).replace("|", "/").replace("\n", " ")


def table(book: str, trades: list, lessons: dict) -> list:
    rows = ["| Idea | Trades | Won | Average result | Total | What it does now |", "|---|---|---|---|---|---|"]
    for i in BOOKS[book][1]:
        ts = [t for t in trades if t["idea"] == i]
        s = LN.stats([t["r"] for t in ts])
        own = lessons.get(i)
        own = own if own and own.get("idea") else None
        now = ("Stays the same, to compare with" if i == CONTROL else "Trades more" if own and own["way"] == "good" else "Trades at half size" if own else
               f"Still being measured ({s['n']} of {LN.MIN_IDEA})" if s["n"] < LN.MIN_IDEA else "No clear difference from luck")
        rows.append(f"| {NAMES[i]} | {s['n']} | {s['wins']} | {s['avg']:+.2f}x risk | {money(sum(t['pnl'] for t in ts))} | {now} |" if ts else f"| {NAMES[i]} | 0 | | | | {now} |")
    return rows


def write(day: str, path=None, root=None) -> None:
    logs = LN.logs(root)
    force = LN.in_force(logs["lessons"])
    L = ["---", "categories:", "  - \"[[Trades]]\"", "type: learning-lab", f"updated: {day}", "tags:", "  - trading-bot", "  - learning", "---", "# Learning Lab", "",
         "> [!info] Written by the bots after each close. Practice money only. Do not edit by hand.", "",
         "Small trades made to learn from, kept apart from the long-term bot, the SPY/QQQ rule and the theme baskets. Every idea uses the same stop, target and size, "
         "and one of them is a coin flip. An idea only counts as good if it beats the coin flip.", "",
         "**How much to believe:** under 30 trades is a hint. Even if no idea were any good, luck alone would teach about two false lessons a quarter, and a small real "
         "edge can stay hidden for much longer than that. A lesson here changes only these small trades. "
         "It is never a reason to use real money.", ""]
    for book, (title, _) in BOOKS.items():
        ts = LN.closed(logs[book])
        ls = {k: v for k, v in force.items() if v["book"] == book}
        L += [f"## {title}", "", f"{'On' if allowed(book) else 'Off'}. {len(ts)} finished trades, {money(sum(t['pnl'] for t in ts))} in all.", ""] + table(book, ts, ls) + [""]
        L += ["**Lessons in use**", ""] + ([f"- {v['text']}. This is {v['strength']}." for v in ls.values()] or ["- None yet. Nothing changes until an idea has enough trades behind it."]) + [""]
        if ts:
            L += ["**Latest trades**", "", "| Day | Trade | Why | Expected | What happened |", "|---|---|---|---|---|"]
            L += [f"| {t['date']} | {'Bought' if t['side'] == 'buy' else 'Shorted'} {t['symbol']} | {_cell(t['why'])} | {_cell(t['expect']['text'])} | {_cell(t['text'])} |"
                  for t in ts[-25:][::-1]] + [""]
    gone = [r["data"]["text"] for r in logs["lessons"].load() if r["kind"] == "dropped"][-10:]
    if gone:
        L += ["## Lessons that did not last", ""] + [f"- {x}" for x in gone[::-1]] + [""]
    L += ["Back to [[00 - Trade Lessons]]", ""]
    p = path or ((root / NOTE.relative_to(ROOT)) if root else NOTE)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(L), encoding="utf-8")


def report_lines(day: str, root=None) -> list:
    """For the daily report's "Learned" part: today's learning trades and any lesson that changed."""
    logs, out = LN.logs(root), []
    for book, who in (("day", "the day trader's account"), ("swing", "the theme account")):
        ent = [r["data"] for r in logs[book].load() if r["kind"] == "entry" and r["data"]["date"] == day]
        fin = [t for t in LN.closed(logs[book]) if (t.get("exit_at") or "")[:10] == day]
        if ent or fin:
            best = max(fin, key=lambda t: t["r"], default=None)
            out.append(f"{len(ent)} learning trade{'s' * (len(ent) != 1)} opened in {who} and {len(fin)} finished"
                       + (f": {sum(1 for t in fin if t['pnl'] > 0)} won, {money(sum(t['pnl'] for t in fin))} in all. Best idea today: "
                          f"{NAMES[best['idea']].lower()} ({best['symbol']}, {money(best['pnl'])})" if best else ""))
    for r in logs["lessons"].load():
        if r["data"].get("day") == day:
            out.append(f"{'New lesson' if r['kind'] == 'learned' else 'Lesson dropped'}: {r['data']['text']}")
    if out and not any("esson" in x for x in out):
        out.append("No new lesson from the learning trades today: no idea has enough trades yet to tell skill from luck")
    return out
