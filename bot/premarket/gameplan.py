"""Game plan: which approved strategies have a setup today and what the risk layer allows. READ ONLY.

Reads: state/strategy_config.json (what each bot runs, with the owner's approval text), the owner's approval registry
state/reality/approvals.jsonl (grants to promote a strategy to paper), the long-term bot's last run state/last_run.json,
the hard limits through bot/risk_lock.py (LIMITS, verify()) and every stop through risk_lock.stops() (kill switch, risk
officer stop, owner's off switch, mode). It never writes any of them.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "state" / "strategy_config.json"
APPROVALS = ROOT / "state" / "reality" / "approvals.jsonl"
LAST_RUN = ROOT / "state" / "last_run.json"
REGIME = ROOT / "state" / "regime" / "today.json"


def _load(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return None


def strategy_grants(path: Path = APPROVALS) -> list[dict]:
    """The owner's standing grants to run a strategy on paper (not revoked)."""
    recs = []
    try:
        recs = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    except Exception:  # noqa: BLE001
        return []
    revoked = {r["data"].get("grant_id") for r in recs if r.get("kind") == "revoke"}
    return [{"id": r["id"], "action": r["data"].get("action"), "scope": r["data"].get("scope"),
             "words": (r["data"].get("owner_words") or "")[:160], "at": r.get("recorded_at")}
            for r in recs if r.get("kind") == "grant" and r["id"] not in revoked
            and "STRATEGY" in str(r["data"].get("action", ""))]


def month_end(day: date) -> date:
    d = date(day.year + (day.month == 12), day.month % 12 + 1, 1) - timedelta(days=1)
    while d.weekday() > 4:
        d -= timedelta(days=1)
    return d


def long_term_setup(bot: dict, last: dict | None, day: date) -> dict:
    active = bot.get("active") or []
    if not active:
        return {"setup": False, "text": "No approved strategy is active: the bot holds its cash policy (T-bill fund)."}
    sig = (last or {}).get("shadow_signal") or {}
    sig_date = sig.get("date") or ((last or {}).get("signal") or {}).get("date")
    tgt = sig.get("target") or (last or {}).get("weights_target") or {}
    tgt_s = ", ".join(f"{k} {v:.0%}" for k, v in sorted(tgt.items(), key=lambda x: -x[1]) if v > 0.001) or "NO DATA"
    me = month_end(day)
    new_month = sig_date is not None and sig_date[:7] < (day.replace(day=1) - timedelta(days=1)).isoformat()[:7]
    if new_month:
        txt = (f"{', '.join(active)} is a month-end rotation. A new month-end signal is due (last signal {sig_date}): "
               f"the bot's run near today's close (about 15:45 New York) computes it and trades on paper only if the risk "
               f"layer allows.")
    else:
        txt = (f"{', '.join(active)} is a month-end rotation; its last signal ({sig_date or 'NO DATA'}) targets {tgt_s}. "
               f"No new signal today; the next is computed after the close on {me.isoformat()}. The bot's daily run "
               f"only re-checks drift and the stops.")
    return {"setup": bool(new_month), "text": txt, "signal_date": sig_date, "target": tgt}


def day_trader_setup(bot: dict) -> dict:
    active = bot.get("active") or []
    shadow = bot.get("shadow") or []
    if not active:
        return {"setup": False, "text": "No approved day-trading strategy (cash / no-trade policy). " + (
            f"Shadow trials {', '.join(shadow)} log decisions without orders; the opening-range setup forms from 09:30 "
            "to 09:45 New York, so it cannot be known before the open." if shadow else "")}
    return {"setup": None, "text": f"{', '.join(active)} active; the opening-range setup forms from 09:30 to 09:45 "
                                   "New York and is not known before the open."}


def risk_layer() -> dict:
    from bot import risk_lock as RL
    lim = dict(RL.LIMITS)
    problems = RL.verify()
    st = RL.stops()
    return {"limits": lim, "problems": problems, "stopped": bool(st.get("stopped")) or bool(problems),
            "reasons": list(st.get("reasons") or []) + problems, "checked": st.get("checked")}


def build(day: date, cfg: dict | None = None, last: dict | None = None, risk: dict | None = None) -> dict:
    cfg = cfg if cfg is not None else (_load(CFG) or {})
    last = last if last is not None else _load(LAST_RUN)
    risk = risk if risk is not None else risk_layer()
    bots = (cfg or {}).get("bots") or {}
    lt, dt = bots.get("long-term") or {}, bots.get("day-trader") or {}
    L = risk["limits"]
    lines = []
    if risk["stopped"]:
        allow = "No new orders today: " + "; ".join(risk["reasons"])
    else:
        allow = (f"Orders allowed on paper only (mode {L.get('MODE')}). Long-term: at most {L.get('MAX_SINGLE_ASSET', 0):.0%} "
                 f"in one ETF, no leverage, long only, halt at {L.get('MAX_DRAWDOWN_HALT_LONG_TERM', 0):.0%} drawdown. "
                 f"Day trader: at most {L.get('MAX_TRADE_RISK', 0):.0%} (${L.get('TRADE_RISK_USD', 0):,.0f}) risked per order, "
                 f"stop for the day at {L.get('MAX_DAILY_LOSS', 0):.0%} loss, halt at {L.get('MAX_DRAWDOWN', 0):.0%} drawdown.")
    dd = (last or {}).get("drawdown")
    lts = long_term_setup(lt, last, day)
    dts = day_trader_setup(dt)
    bots_out = []
    for name, b, s in (("long-term", lt, lts), ("day-trader", dt, dts)):
        bots_out.append({"bot": name, "mode": b.get("mode"), "active": b.get("active") or [], "shadow": b.get("shadow") or [],
                         "approval": (b.get("approval") or "")[:220], "validated": b.get("validated"),
                         "setup": s["setup"], "text": s["text"]})
    since = (lt.get("since") or "")[:10]
    if last and since and str(last.get("date") or "") < since:
        lines.append(f"The long-term bot's last recorded run ({last.get('date')}, state/last_run.json) is older than its "
                     f"current setting ({', '.join(lt.get('active') or []) or 'cash'} since {since}): check that its daily "
                     "workflow is running.")
    if dd is not None:
        lines.append(f"Long-term account drawdown at its last run ({(last or {}).get('date')}): {dd:.1%} "
                     f"(halt at {L.get('MAX_DRAWDOWN_HALT_LONG_TERM', 0):.0%}).")
    return {"bots": bots_out, "grants": strategy_grants(), "allowed": allow, "stopped": risk["stopped"],
            "reasons": risk["reasons"], "notes": lines, "limits": L}


def regime() -> dict | None:
    """Today's market regime from the regime-detection thread's file, when it exists (description, not a signal)."""
    r = _load(REGIME)
    if not isinstance(r, dict) or not r.get("label"):
        return None
    return {"date": r.get("date"), "label": r.get("label"), "model": r.get("model"),
            "note": r.get("note") or "description, not a trading signal"}
