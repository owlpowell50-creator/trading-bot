"""Shadow mode: a version that passed the gate runs beside the live version for a set period, signals logged, never
traded. Both versions' target weights and their returns after costs are written for every new market day to the
version log (state/gate/versions.jsonl, hash chain, timestamped), so the record is a forward test: the days after the
shadow started were unseen when the version was frozen.

  start(key)      only after a passed gate; the shadow starts after the newest close already in the data
  run()           every weekday (Actions -> Version gate): one shadow_day record per new close, then the verdict for
                  every shadow that has its days
  verdict         pass = the candidate's return after costs over the shadow days is at least the live version's,
                  its worst fall stays inside the bot's limit, and the live version did not change meanwhile

Shadow periods (calendar of the cash ETF): long-term 63 market days (about three months: three monthly rebalances),
day-trader 20 sessions. A pass makes the version "ready for approval"; tools/gate/decisions.py files it on the
owner's approval list. Nothing here sends an order or changes a bot's configuration.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Optional

from . import registry as R, tracks as TR

SHADOW_DAYS = {"long-term": 63, "day-trader": 20}


def _limit(bot: str) -> float:
    from .gate import _limits
    return _limits()[bot]


def active(path: Optional[Path] = None) -> list:
    done = {r["data"]["candidate"] for r in R.records("shadow_result", path=path)}
    return [r for r in R.records("shadow_start", path=path) if r["data"]["candidate"] not in done]


def start(key: str, *, path: Optional[Path] = None, cfg_path: Optional[Path] = None, track_fn: Callable = TR.daily,
          days: Optional[int] = None) -> dict:
    st = R.stage(key, path, cfg_path)
    if st != "gate_passed":
        raise ValueError(f"{key} is {st}: only a version that passed the gate goes to shadow")
    g = [r for r in R.records("gate", path=path) if r["data"]["candidate"] == key and r["data"]["passed"]][-1]
    sp = R.spec(key, path)
    last = max(track_fn({"provider": "cash"}, None)["net"])
    data = {"candidate": key, "incumbent": g["data"]["incumbent"], "gate": g["id"], "bot": sp["bot"],
            "start_after": last, "min_days": int(days or SHADOW_DAYS[sp["bot"]]),
            "rule": "signals and returns are logged every market day; nothing is traded"}
    return R.event("shadow_start", f"SH-{key}", data, ref=key, path=path)


def _weights(t: dict, day: str) -> dict:
    w = t.get("weights") or {}
    if day in w:
        return {k: round(float(v), 6) for k, v in w[day].items()}
    prior = [d for d in w if d <= day]
    return {k: round(float(v), 6) for k, v in w[max(prior)].items()} if prior else {}


def run(*, path: Optional[Path] = None, cfg_path: Optional[Path] = None, track_fn: Callable = TR.daily,
        file_fn: Optional[Callable] = None) -> dict:
    """Log every new shadow day, then give the verdict for each shadow that has its days."""
    out = {"logged": 0, "verdicts": []}
    for s in active(path):
        d = s["data"]
        key, inc = d["candidate"], d["incumbent"]
        cs, ins = R.spec(key, path), R.spec(inc, path)
        ct, it = track_fn(cs["track"], None), track_fn(ins["track"], None)
        cm = TR.common(ct, it, d["start_after"], "2999-12-31")
        have = {r["data"]["date"] for r in R.records("shadow_day", path=path) if r["data"]["candidate"] == key}
        for day, a, b in zip(cm["days"], cm["a"], cm["b"]):
            if day <= d["start_after"] or day in have:
                continue
            R.event("shadow_day", f"SD-{key}-{day}", {
                "candidate": key, "incumbent": inc, "date": day,
                "candidate_return": a, "incumbent_return": b,
                "candidate_cost": ct["cost"].get(day, 0.0), "incumbent_cost": it["cost"].get(day, 0.0),
                "candidate_signal": _weights(ct, day), "incumbent_signal": _weights(it, day)}, ref=key, path=path)
            out["logged"] += 1
        v = verdict(key, path=path, cfg_path=cfg_path)
        if v:
            out["verdicts"].append(v["id"])
            if v["data"]["passed"] and file_fn:
                file_fn(key)
    return out


def summary(key: str, path: Optional[Path] = None) -> dict:
    rows = sorted((r["data"] for r in R.records("shadow_day", path=path) if r["data"]["candidate"] == key),
                  key=lambda x: x["date"])
    a = [x["candidate_return"] for x in rows]
    b = [x["incumbent_return"] for x in rows]

    def fall(r):
        v, pk, dd = 1.0, 1.0, 0.0
        for x in r:
            v *= 1 + x
            pk = max(pk, v)
            dd = min(dd, v / pk - 1)
        return dd
    return {"days": len(rows), "first": rows[0]["date"] if rows else None, "last": rows[-1]["date"] if rows else None,
            "candidate_return": math.prod(1 + x for x in a) - 1 if a else None,
            "incumbent_return": math.prod(1 + x for x in b) - 1 if b else None,
            "candidate_worst_fall": fall(a) if a else None, "incumbent_worst_fall": fall(b) if b else None}


def verdict(key: str, *, path: Optional[Path] = None, cfg_path: Optional[Path] = None, force: bool = False) -> Optional[dict]:
    """The shadow verdict once the set period is complete (None before). One verdict per version."""
    st = [r for r in R.records("shadow_start", path=path) if r["data"]["candidate"] == key]
    if not st or any(r["data"]["candidate"] == key for r in R.records("shadow_result", path=path)):
        return None
    d = st[-1]["data"]
    s = summary(key, path)
    if s["days"] < d["min_days"] and not force:
        return None
    now_inc = R.incumbent(d["bot"], R.split(key)[0], cfg_path)
    lim = _limit(d["bot"])
    checks = {
        "period_complete": s["days"] >= d["min_days"],
        "beats_live_after_costs": s["candidate_return"] is not None and s["candidate_return"] >= s["incumbent_return"],
        "inside_drawdown_limit": s["candidate_worst_fall"] is not None and s["candidate_worst_fall"] >= -lim,
        "same_live_version": now_inc == d["incumbent"],
    }
    passed = all(checks.values())
    why = "every shadow check holds" if passed else "failed: " + ", ".join(k for k, v in checks.items() if not v)
    if not checks["same_live_version"]:
        why += f" (live version changed from {d['incumbent']} to {now_inc}: run the gate again against it)"
    return R.event("shadow_result", f"SR-{key}", {"candidate": key, "incumbent": d["incumbent"], "passed": passed,
                                                  "checks": checks, "summary": s, "why": why, "limit": -lim},
                   ref=key, path=path)
