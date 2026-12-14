"""clock.py - the quarter clock (owner's rule, 14 Dec 2026).

The quarter clock for a paper track (one bot running one strategy version) starts on the first paper trade of a
strategy that is (1) active on paper in state/strategy_config.json and (2) approved on the owner's approval list.
It never runs while an account sits in cash or no-trade, nor for a strategy that is paper-traded without approval.
A new version, or a re-activation, starts a new clock: the trade must come on or after the current configuration's
`since` date and the approval date. The quarter is GL-T-1 trading days long (63 proposed).

This replaces the fixed quarter of 2 Dec 2026 (1 Dec 2026 to 26 Feb 2027, review 1 Mar 2027) in tools/scoreboard.py.
"""
from __future__ import annotations

from datetime import date

from . import approvals as A
from . import core as C


def dt_decisions(st: dict) -> list:
    return [r for r in st.get("journal", []) if r.get("kind") == "decision" and (r.get("data") or {}).get("bot") == "day-trader"]


def dt_trades(st: dict) -> list:
    """The day trader's paper trades, each with the version of the journaled decision behind it (None if none)."""
    decs = {}
    for r in dt_decisions(st):
        if (r["data"].get("action") or "") == "enter":
            decs[r["id"]] = r
    out = []
    for i, t in enumerate((st.get("dt") or {}).get("trades", [])):
        hhmm = (t.get("entry_time") or "").replace(":", "")[:4]
        tail = f"-{t.get('symbol')}-{hhmm}"
        d = next((r for rid, r in decs.items() if rid.startswith(f"DT-{t.get('date')}-") and rid.endswith(tail)), None)
        out.append({**t, "index": i, "decision": d, "version": (d or {}).get("data", {}).get("version")})
    return out


def lt_decisions(st: dict, version: str | None = None) -> list:
    return [r for r in st.get("journal", []) if r.get("kind") == "decision" and (r.get("data") or {}).get("bot") == "long-term"
            and (version is None or r["data"].get("version") == version)]


def lt_fills(st: dict) -> list:
    return [r["data"] for r in st.get("lt_ledger", []) if r.get("kind") == "FILL"]


def equity(st: dict, bot: str) -> list:
    """[(date, equity)] of the paper account, oldest first."""
    if bot == "day-trader":
        rows = [(d["date"], float(d["equity"])) for d in (st.get("dt") or {}).get("days", []) if d.get("equity")]
    else:
        rows = [(r["date"], float(r["equity"])) for r in (st.get("runs") or {}).get("runs", []) if r.get("equity")]
    return sorted(rows)


def record_days(st: dict, bot: str) -> set:
    if bot == "day-trader":
        return {d["date"] for d in (st.get("dt") or {}).get("days", [])}
    return {r["date"] for r in (st.get("runs") or {}).get("runs", [])}


def first_trade(st: dict, bot: str, version: str, since: str) -> str | None:
    if bot == "day-trader":
        ds = [t["date"] for t in dt_trades(st) if t["version"] == version and t["date"] >= since]
    else:
        ds = [f["at"][:10] for f in lt_fills(st) if (f.get("meta") or {}).get("strategy") == version and f["at"][:10] >= since]
    return min(ds) if ds else None


def tracks(st: dict, today: str | None = None, approved=None) -> list:
    """One entry per paper track that could be on the clock, and one per bot that is not."""
    today = today or date.today().isoformat()
    approved = approved or A.strategy_approved
    n = C.TH["quarter_days"]["value"]["trading_days"]
    out = []
    for bot in C.BOTS:
        cfg = ((st.get("config") or {}).get("bots") or {}).get(bot) or {}
        mode, active = cfg.get("mode") or "cash", cfg.get("active") or []
        base = {"bot": bot, "mode": mode, "since": (cfg.get("since") or "")[:10] or None, "days_needed": n}
        if mode != "paper" or not active:
            out.append({**base, "version": None, "started": False, "days_done": 0,
                        "why": f"the {bot} account sits in {mode} (no strategy trading on paper): the clock does not run"})
            continue
        for v in active:
            a = approved(bot, v)
            if not a["approved"]:
                out.append({**base, "version": v, "started": False, "days_done": 0, "approval": a["why"],
                            "why": f"{v} trades on paper since {base['since']}, but it is not an approved strategy ({a['why']}): "
                                   "the clock does not run"})
                continue
            since = max(base["since"] or "", a.get("at") or "")
            first = first_trade(st, bot, v, since)
            if not first:
                out.append({**base, "version": v, "started": False, "days_done": 0, "approval": a["why"],
                            "why": f"{v} is approved and active; the clock starts at its first paper trade (none yet)"})
                continue
            rec = [d for d in record_days(st, bot) if d >= first]
            as_of = min(today, max(rec)) if rec else first
            days = C.trading_days(first, as_of)
            end = C.add_trading_days(first, n)
            out.append({**base, "version": v, "started": True, "start": first, "as_of": as_of, "days_done": len(days),
                        "quarter_end": end, "review_on": C.next_trading_day(end), "complete": len(days) >= n,
                        "approval": a["why"], "why": f"{v}: day {min(len(days), n)} of {n} since its first approved paper trade on {first}"})
    return out


def earliest_review(today: str | None = None) -> dict:
    """If an approved strategy made its first paper trade on the next trading day, when could the owner first decide?"""
    today = today or date.today().isoformat()
    n = C.TH["quarter_days"]["value"]["trading_days"]
    start = C.next_trading_day(today)
    end = C.add_trading_days(start, n)
    return {"if_first_trade_on": start, "quarter_end": end, "review_on": C.next_trading_day(end)}
