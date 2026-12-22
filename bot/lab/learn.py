"""From results to lessons, and from lessons to the next trades. Pure functions plus one log. Never trades.

A result is measured in R: +1.0R means the trade made what it had planned to risk. Two kinds of lesson:

  idea        an idea does better or worse than the coin flip      -> bigger and more often, or half size
  condition   an idea loses (or wins) in one condition, for example "when shorting" -> mostly skipped there, or a bit bigger

Small numbers fool people, so: averages are pulled towards zero (PRIOR trades of nothing are mixed in), nothing changes
before MIN_IDEA or MIN_COND trades, every lesson says how many trades it rests on, and a lesson is dropped once later
trades stop supporting it. Luck still teaches false lessons: on made-up quarters in which no idea is worth anything it
learned about two (22 Dec 2026, 60 quarters), so the note says so. In the same test an idea with a real edge of 0.4 times
its risk was found in three quarters of four, and one of 0.2 in three of ten: a quarter shows big edges, not small ones.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from . import DIR
from .ideas import CONTROL, NAMES

LESSONS = DIR / "lessons.jsonl"
PRIOR = 20                         # trades of 0R mixed into every average
MIN_IDEA, MIN_COND = 20, 25
LEARN, LEARN_COND, DROP = 0.95, 0.99, 0.85   # how sure before an idea's, and a condition's, lesson is learned; below what it is dropped
SKIP_SHARE = 0.75                  # of the trades a "mostly skip" lesson covers
FLOOR_SD = 0.5


def closed(log_or_recs) -> list:
    """[{entry data + outcome data}] of the trades that are finished, oldest first."""
    recs = log_or_recs if isinstance(log_or_recs, list) else log_or_recs.load()
    ent = {r["id"]: r["data"] for r in recs if r["kind"] == "entry"}
    return [{**ent[r["ref"]], "id": r["ref"], **r["data"]} for r in recs if r["kind"] == "outcome" and r["ref"] in ent and r["data"].get("r") is not None]


def _phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def stats(rs: list) -> dict:
    """Pulled-in average, its uncertainty, and the plain figures, of a list of R."""
    n = len(rs)
    m = sum(rs) / n if n else 0.0
    sd = max(FLOOR_SD, math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1))) if n > 1 else 1.0
    return {"n": n, "avg": round(m, 3), "wins": sum(1 for x in rs if x > 0), "mean": sum(rs) / (n + PRIOR), "se": sd / math.sqrt(n + PRIOR)}


def sure_better(a: dict, b: dict | None = None) -> float:
    """How likely it is that a's true average is above b's (above zero without b)."""
    return _phi((a["mean"] - (b["mean"] if b else 0.0)) / math.sqrt(a["se"] ** 2 + (b["se"] ** 2 if b else 0.0)))


def strength(n: int) -> str:
    return "an early hint" if n < 30 else "some evidence" if n < 100 else "enough to test it properly"


def expected(trades: list, idea: str) -> dict:
    """What the lab expects of the next trade of this idea, written down before the trade."""
    s = stats([t["r"] for t in trades if t["idea"] == idea])
    win = (s["wins"] + 0.45 * PRIOR) / (s["n"] + PRIOR)
    text = ("Nothing yet: this is one of its first trades, so it is treated as a coin flip" if s["n"] < 5 else
            f"To {'win' if win >= 0.5 else 'lose'} more often than not ({win:.0%} wins) and average {s['mean']:+.2f} times its risk, going by {s['n']} earlier trades")
    return {"r": round(s["mean"], 3), "win": round(win, 2), "from_trades": s["n"], "text": text}


def derive(trades: list, active: dict | None = None) -> dict:
    """{key: lesson} that the closed trades support now. `active` = the lessons in force: they stay until DROP."""
    active, out = active or {}, {}
    by = {}
    for t in trades:
        by.setdefault(t["idea"], []).append(t)
    base = stats([t["r"] for t in by.get(CONTROL, [])])

    def judge(key, p_good, p_bad, n, least, learn, make):
        for way, p in (("good", p_good), ("bad", p_bad)):
            was = (active.get(key) or {}).get("way") == way
            if n >= least and p >= (DROP if was else learn):
                out[key] = {"key": key, "way": way, "n": n, "sure": round(p, 3), "strength": strength(n), **make(way)}

    for idea, ts in sorted(by.items()):
        if idea == CONTROL:
            continue
        s, name = stats([t["r"] for t in ts]), NAMES.get(idea, idea)
        judge(idea, sure_better(s, base), 1 - sure_better(s, base), s["n"], MIN_IDEA, LEARN, lambda way, s=s, name=name, idea=idea: {
            "idea": idea, "tag": None, "avg": s["avg"], "wins": s["wins"],
            "does": {"size": 1.5, "tries": 2} if way == "good" else {"size": 0.5, "tries": 1},
            "text": f"{name}: {s['wins']} of {s['n']} won, {s['avg']:+.2f} times the risk on average, against {base['avg']:+.2f} for the coin flip. "
                    + ("It now trades one and a half times as big, up to twice a session" if way == "good" else "It now trades at half size")})
        for kind in ("side", "market", "today", "stock"):
            for val in sorted({(t.get("tags") or {}).get(kind) for t in ts} - {None}):
                c = stats([t["r"] for t in ts if (t.get("tags") or {}).get(kind) == val])
                rest = stats([t["r"] for t in ts if (t.get("tags") or {}).get(kind) != val])      # against the same idea elsewhere
                judge(f"{idea}|{val}", min(sure_better(c, rest), sure_better(c)), 1 - max(sure_better(c, rest), sure_better(c)), c["n"], MIN_COND, LEARN_COND, lambda way, c=c, rest=rest, name=name, idea=idea, kind=kind, val=val: {
                    "idea": idea, "tag": [kind, val], "avg": c["avg"], "wins": c["wins"], "does": {"size": 1.25} if way == "good" else {"skip": SKIP_SHARE, "size": 0.5},
                    "text": f"{name}, {val}: {c['wins']} of {c['n']} won, {c['avg']:+.2f} times the risk on average, against {rest['avg']:+.2f} otherwise. "
                            + ("It now trades a quarter bigger there" if way == "good" else "It now skips three of every four of those and halves the rest")})
    return out


def in_force(log) -> dict:
    """{key: lesson} learned and not dropped since, with the id of the record that learned it."""
    out = {}
    for r in log.load():
        if r["kind"] == "learned":
            out[r["data"]["key"]] = {**r["data"], "id": r["id"]}
        elif r["kind"] == "dropped":
            out.pop(r["data"]["key"], None)
    return out


def update(book: str, trades: list, day: str, log) -> list:
    """Compare what the trades say now with the lessons in force and record the difference. Returns the new records."""
    mine = {k: v for k, v in in_force(log).items() if v.get("book") == book}
    now = derive(trades, mine)
    new = []

    def add(kind, data):
        n = sum(1 for r in log.load() if r["kind"] in ("learned", "dropped")) + 1
        new.append(log.append(kind, f"LL-{n:04d}", {"book": book, "day": day, **data}, "bot/lab/learn.py")[0])

    for k, v in mine.items():
        if k not in now or now[k]["way"] != v["way"]:
            add("dropped", {"key": k, "way": v["way"], "learned_as": v["id"], "text": f"No longer holds after more trades: {v['text'].split('. It now')[0]}"})
    for k, v in now.items():
        if k not in mine or mine[k]["way"] != v["way"]:
            add("learned", v)
    return new


def decide(idea: str, tag: dict, lessons: dict, seed: str) -> dict:
    """What the lessons in force do to this trade: {size, skip, used, text}. The coin flip is never touched."""
    if idea == CONTROL:
        return {"size": 1.0, "skip": False, "used": [], "text": ""}
    size, skip, used = 1.0, False, []
    for v in lessons.values():
        if v["idea"] != idea or (v["tag"] and tag.get(v["tag"][0]) != v["tag"][1]):
            continue
        used.append(v)
        size *= v["does"]["size"]
        if v["does"].get("skip") and random.Random(f"{seed}|{v['key']}").random() < v["does"]["skip"]:
            skip = True
    return {"size": max(0.25, min(2.0, size)), "skip": skip, "used": [v.get("id") or v["key"] for v in used], "text": "; ".join(v["text"] for v in used)}


def tries(idea: str, lessons: dict) -> int:
    return int(((lessons.get(idea) or {}).get("does") or {}).get("tries", 1))


def logs(root: Path | None = None) -> dict:
    from ..learn.core import Log
    d = (Path(root) / "state" / "lab") if root else DIR
    return {"day": Log(d / "day_trades.jsonl"), "swing": Log(d / "swing_trades.jsonl"), "lessons": Log(d / "lessons.jsonl")}
