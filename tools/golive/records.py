"""records.py - the two things a person or session writes for the go-live check, both append-only (hash chains):

  expectations.jsonl   the backtest expectation of a strategy version, frozen BEFORE its quarter starts. Refused once
                       the version has a paper trade under an approved configuration: the target cannot move after
                       the paper results start coming in. A later record never replaces an earlier one for a running
                       quarter (check.expectation reads the last one frozen on or before the quarter's first day).
  explanations.jsonl   a written explanation for a missed run, an error or a rule violation on a date. It makes a
                       missed run or an error "explained" (GL-T-5). A rule violation stays a violation.
"""
from __future__ import annotations

from datetime import date

from . import clock as K
from . import core as C

UNITS = ("r_per_trade", "daily_return")


def freeze_expectation(bot: str, version: str, unit: str, mean: float, sd: float, worst_dd: float, cost_bp: float,
                       source: str, by: str, st: dict | None = None, path=None, today: str | None = None) -> dict:
    if bot not in C.BOTS or unit not in UNITS:
        raise ValueError(f"bot must be one of {C.BOTS}, unit one of {UNITS}")
    if not (sd > 0 and 0 < worst_dd < 1 and cost_bp >= 0 and source and by):
        raise ValueError("sd > 0, 0 < worst_dd < 1 (a fraction, e.g. 0.176), cost_bp >= 0, a source and who froze it are required")
    st = st if st is not None else C.load_state()
    today = today or date.today().isoformat()
    first = K.first_trade(st, bot, version, "0000-00-00")
    cfg = (((st.get("config") or {}).get("bots") or {}).get(bot) or {})
    if first and version in (cfg.get("active") or []) and first >= (cfg.get("since") or "")[:10]:
        raise PermissionError(f"{version} already trades on paper since {first}: its expectation must be frozen before its quarter starts")
    L = C.log(path or C.EXPECTATIONS)
    n = sum(1 for r in L.load() if r["data"].get("bot") == bot and r["data"].get("version") == version) + 1
    rec, _ = L.append("expectation", f"EXP-{bot}-{version}-{n}", {
        "bot": bot, "version": version, "unit": unit, "mean": float(mean), "sd": float(sd), "worst_dd": float(worst_dd),
        "cost_bp": float(cost_bp), "source": source, "frozen_by": by, "frozen_on": today}, "tools/golive/records.py")
    return rec


def explain(bot: str, day: str, what: str, by: str, path=None) -> dict:
    if bot not in C.BOTS:
        raise ValueError(f"bot must be one of {C.BOTS}")
    date.fromisoformat(day)
    if len((what or "").strip()) < 15 or not by:
        raise ValueError("an explanation needs what happened and why (15+ characters) and who wrote it")
    L = C.log(path or C.EXPLANATIONS)
    n = sum(1 for r in L.load() if r["data"].get("bot") == bot and r["data"].get("date") == day) + 1
    rec, _ = L.append("explanation", f"EXPL-{bot}-{day}-{n}", {"bot": bot, "date": day, "what": what.strip(), "by": by},
                      "tools/golive/records.py")
    return rec


def verify() -> dict:
    out = {}
    for p in (C.DRILLS, C.EXPLANATIONS, C.EXPECTATIONS, C.PACKAGES):
        if p.exists():
            ok, bad = C.log(p).verify()
            out[p.name] = {"ok": ok, "problems": bad[:3], "records": len(C.log(p).load())}
    return out
