"""risk_guard.py - the locked risk layer's pre-order guard (owner request 14 Dec 2026): strategies can change, risk
rules cannot.

Both bots call it immediately before every paper order, through bot/cro_gate.check (before the FB46 risk officer; it
only ADDS refusals). An order that only reduces risk (closing a position, moving to the cash fund) always goes. Any
other order is refused unless ALL of these hold:

  1. The locked limits are intact (bot/risk_lock.verify: every source file equals the sealed lock
     state/risklock/limits_lock.jsonl and the approved record; nothing changed at run time; paper mode).
  2. The account is not paused (bot/pause.py). Deleting state/halt.json or flipping state/runs.json does not resume;
     only the owner's Owner decision run does.
  3. Max drawdown: the loss measured here from the account's own history is inside its limit (day trader: 8% below its
     peak and 2% in a day; long-term: 25% below its peak). A breach pauses the account at once.
  4. Max exposure, fixed: day trader risk per order <= min($500, 1% of equity), and today's open risk plus this order
     <= $5,000; long-term at most 80% of the account in one fund after the order, at most 100% invested (no leverage).
     A missing field is a refusal, never a guess.
  5. Test before deploy and human approval: state/strategy_config.json matches its latest activation record (a hand
     edit is caught), the strategy is active for that bot, and the owner approved it on the approval list after it
     passed the evidence pipeline (bot/approval_list.py) - or it is the grandfathered core@v1 on the long-term account,
     or one of the owner's paper exceptions (approval_list.OWNER_EXCEPTIONS).

Every refusal is appended to the hash-chained state/risklock/triggers.jsonl with the limit it hit; the dashboard shows
the last time each limit triggered. The guard fails closed: if it cannot run, an order that adds risk is not sent.

  python -m bot.risk_guard status | check | notes | sync | seal | verify-runs
  python -m bot.risk_guard propose BOT NAME@vN --evidence ID [ID ...] --summary "..." --by "..."
  python -m bot.risk_guard owner ACTION --target X [--value V] --reason "..."     (Owner decision workflow only)
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Tuple

from .data import ROOT

DIR_NAME = Path("state") / "risklock"
NOTES_DIR = "Risk Lock"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def paths(root: Path = ROOT, state: Optional[Path] = None, overrides: Optional[dict] = None) -> dict:
    """The lock and the approval list are the repository's records (root/state/risklock); the pause and trigger logs and
    the account files live in the state folder the calling bot uses (the same folder, except in tests)."""
    d = root / DIR_NAME
    st = Path(state) if state is not None else root / "state"
    P = {"lock": d / "limits_lock.jsonl", "approvals": d / "approvals.jsonl",
         "pauses": st / "risklock" / "pauses.jsonl", "triggers": st / "risklock" / "triggers.jsonl",
         "config": st / "strategy_config.json", "halt": st / "halt.json", "runs": st / "runs.json",
         "equity": st / "equity.csv", "daytrade": st / "daytrade_live.json"}
    P.update({k: Path(v) for k, v in (overrides or {}).items() if k in P and v})
    return P


def _limits():
    from . import risk_lock as RL
    return RL


def _read(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ account history and the drawdown limit

def history(account: str, P: dict) -> List[Tuple[str, float]]:
    """(date, equity) for the account, oldest first; the starting equity is dated '' so it sorts first."""
    out = []
    if account == "day-trader":
        st = _read(P["daytrade"]) or {}
        if st.get("start_equity"):
            out.append(("", float(st["start_equity"])))
        out += [(d["date"], float(d["equity"])) for d in st.get("days") or [] if d.get("equity")]
    else:
        try:
            for line in P["equity"].read_text().splitlines()[1:]:
                parts = line.split(",")
                if len(parts) >= 2 and parts[1].strip():
                    out.append((parts[0], float(parts[1])))
        except OSError:
            pass
    return out


def loss_check(account: str, equity: float, today: str, P: dict, baseline_date: Optional[str]) -> Optional[dict]:
    """The limit breached now, or None. Peak is measured from the owner's last resume (baseline) on."""
    RL = _limits()
    h = [(d, e) for d, e in history(account, P) if not baseline_date or (d and d >= baseline_date)]
    peak = max([e for _, e in h] + [equity])
    dd = equity / peak - 1 if peak else 0.0
    lim = RL.LIMITS["MAX_DRAWDOWN"] if account == "day-trader" else RL.LIMITS["MAX_DRAWDOWN_HALT_LONG_TERM"]
    key = "MAX_DRAWDOWN" if account == "day-trader" else "MAX_DRAWDOWN_HALT_LONG_TERM"
    if dd <= -float(lim) + 1e-12:
        return {"limit": key, "value": lim, "measured": round(dd, 6), "equity": equity, "peak": peak,
                "reason": f"{account} is {dd:.2%} below its peak ${peak:,.0f} (limit -{float(lim):.0%})"}
    if account == "day-trader":
        prev = [e for d, e in h if d and d < today]
        if prev:
            day = equity / prev[-1] - 1
            if day <= -RL.LIMITS["MAX_DAILY_LOSS"] + 1e-12:
                return {"limit": "MAX_DAILY_LOSS", "value": RL.LIMITS["MAX_DAILY_LOSS"], "measured": round(day, 6),
                        "equity": equity, "start_of_day": prev[-1],
                        "reason": f"day trader {day:.2%} today (limit -{RL.LIMITS['MAX_DAILY_LOSS']:.0%})"}
    return None


def sync_legacy(P: dict) -> List[dict]:
    """Mirror the bots' own halts into the pause log, so deleting them later resumes nothing."""
    from . import pause as PA
    out = []
    h = _read(P["halt"])
    if h and h.get("halted") and not PA.status("day-trader", P["pauses"])["paused"]:
        r = PA.pause("day-trader", f"mirrored from state/halt.json: {h.get('reason')}", "risk guard (mirror)", P["pauses"],
                     limit=_halt_limit(h.get("reason") or ""), halt_at=h.get("at"))
        out += [r] if r else []
    st = _read(P["runs"])
    if st and st.get("halted") and not PA.status("long-term", P["pauses"])["paused"]:
        r = PA.pause("long-term", "mirrored from state/runs.json: the 25% drawdown halt", "risk guard (mirror)", P["pauses"],
                     limit="MAX_DRAWDOWN_HALT_LONG_TERM")
        out += [r] if r else []
    return out


def _halt_limit(reason: str) -> str:
    return "MAX_DAILY_LOSS" if "daily loss" in reason else "MAX_DRAWDOWN"


# ------------------------------------------------------------------ strategy configuration and approval

def config_problem(bot: str, P: dict) -> Optional[str]:
    """None when state/strategy_config.json for `bot` is what its latest activation record set (mode and active)."""
    from .learn.core import strategies_log
    cfg = _read(P["config"])
    acts = [r for r in strategies_log().load() if r["kind"] == "activation" and r["data"]["bot"] == bot]
    if cfg is None:
        return None if not acts and not P["config"].exists() else "state/strategy_config.json is missing or unreadable"
    b = (cfg.get("bots") or {}).get(bot)
    if not b:
        return f"state/strategy_config.json has no entry for {bot}"
    if not acts:
        return f"{bot}: no activation record for the configuration in state/strategy_config.json (hand edit?)"
    want = acts[-1]["data"]["config"]
    if b.get("mode") != want.get("mode") or sorted(b.get("active") or []) != sorted(want.get("active") or []):
        return (f"{bot}: state/strategy_config.json ({b.get('mode')}, {b.get('active')}) differs from its latest activation "
                f"record {acts[-1]['id']} ({want.get('mode')}, {want.get('active')}): changed outside bot.strategy_config")
    return None


# ------------------------------------------------------------------ the guard

def _trigger(P: dict, limit: str, account: str, why: str, order: dict, log: bool) -> None:
    if not log:
        return
    try:
        from .learn.core import Log
        L = Log(P["triggers"])
        n = len(L.load()) + 1
        L.append("trigger", f"T-{n:06d}", {"limit": limit, "account": account, "why": why[:400],
                                            "order": {k: order.get(k) for k in ("symbol", "side", "qty", "notional", "strategy")}},
                 "bot/risk_guard.py")
    except Exception as e:  # noqa: BLE001 - the refusal stands even if it cannot be logged
        print(f"risk_guard: trigger not logged ({type(e).__name__}: {e})", file=sys.stderr)


def reduces_risk(order: dict) -> bool:
    from .cro_gate import _reduces_risk
    return _reduces_risk(order)


def pre_order(order: dict, open_positions: Optional[List[dict]] = None, root: Path = ROOT, log: bool = True,
              state: Optional[Path] = None, overrides: Optional[dict] = None) -> Tuple[bool, str]:
    """(may the order go?, why not). Fails closed for every order that adds risk."""
    bot = order.get("bot")
    red = reduces_risk(order)
    P = paths(root, state, overrides)
    try:
        if bot not in ("day-trader", "long-term"):
            return red, "" if red else f"unknown bot {bot!r}"
        RL = _limits()
        from . import pause as PA
        from . import approval_list as AL
        sync_legacy(P)
        if red:
            return True, ""
        probs = RL.verify(lock_path=P["lock"])
        if probs:
            why = "locked risk limits changed or unverifiable: " + "; ".join(probs[:3])
            _trigger(P, "LOCK", bot, why, order, log)
            return False, why
        st = PA.status(bot, P["pauses"])
        if st["paused"]:
            why = f"{bot} is PAUSED since {st['since'] or '?'}: {st['reason']}. Only the owner resumes it (Actions -> Owner decision)."
            _trigger(P, "PAUSE", bot, why, order, log)
            return False, why
        eq = float(order.get("equity") or 0)
        if eq <= 0:
            why = "the order carries no account equity: the loss limits cannot be measured"
            _trigger(P, "MISSING", bot, why, order, log)
            return False, why
        today = (order.get("time") or _now())[:10]
        hit = loss_check(bot, eq, today, P, st.get("baseline_date"))
        if hit:
            PA.pause(bot, hit["reason"], "risk guard", P["pauses"], **{k: v for k, v in hit.items() if k != "reason"})
            why = f"{hit['reason']}: {bot} is now PAUSED until the owner resumes it"
            _trigger(P, hit["limit"], bot, why, order, log)
            return False, why
        lim = RL.LIMITS
        if bot == "day-trader":
            try:
                price, stop, qty = float(order["price"]), float(order["stop"]), float(order["qty"])
            except (KeyError, TypeError, ValueError):
                why = "the order carries no price, stop or quantity: its risk cannot be measured"
                _trigger(P, "MISSING", bot, why, order, log)
                return False, why
            risk = abs(price - stop) * qty
            cap = min(lim["TRADE_RISK_USD"], lim["MAX_TRADE_RISK"] * eq)
            if risk > cap + 1e-6:
                key = "TRADE_RISK_USD" if lim["TRADE_RISK_USD"] <= lim["MAX_TRADE_RISK"] * eq else "MAX_TRADE_RISK"
                why = f"position size: order risks ${risk:,.2f}, above the fixed limit ${cap:,.2f} (min of $500 and 1% of equity)"
                _trigger(P, key, bot, why, order, log)
                return False, why
            total = risk + sum(float(p.get("risk") or 0) for p in open_positions or [])
            if total > lim["DAY_RISK_USD"] + 1e-6:
                why = f"total risk: open risk plus this order ${total:,.2f}, above the fixed ${lim['DAY_RISK_USD']:,.0f} a day"
                _trigger(P, "DAY_RISK_USD", bot, why, order, log)
                return False, why
        else:
            w, g = order.get("weight_after"), order.get("gross_after")
            if w is None or g is None:
                why = "the order carries no post-trade weight or invested share: its exposure cannot be measured"
                _trigger(P, "MISSING", bot, why, order, log)
                return False, why
            if float(w) > lim["MAX_SINGLE_ASSET"] + 0.005:
                why = f"position size: {order.get('symbol')} at {float(w):.1%} of the account after the order, above {lim['MAX_SINGLE_ASSET']:.0%}"
                _trigger(P, "MAX_SINGLE_ASSET", bot, why, order, log)
                return False, why
            if float(g) > lim["MAX_GROSS_EXPOSURE"] + 0.01:
                why = f"total exposure: {float(g):.1%} invested after the orders, above {lim['MAX_GROSS_EXPOSURE']:.0%} (no leverage)"
                _trigger(P, "MAX_GROSS_EXPOSURE", bot, why, order, log)
                return False, why
        cp = config_problem(bot, P)
        if cp:
            _trigger(P, "APPROVAL", bot, cp, order, log)
            return False, cp
        cfg = (_read(P["config"]) or {}).get("bots", {}).get(bot, {})
        strat = order.get("strategy")
        if cfg.get("mode") != "paper" or strat not in (cfg.get("active") or []):
            why = f"{strat} is not an active paper strategy of {bot} (mode {cfg.get('mode')}, active {cfg.get('active')})"
            _trigger(P, "APPROVAL", bot, why, order, log)
            return False, why
        if not AL.approved(bot, strat, P["approvals"], root):
            why = (f"{strat} has no owner approval for {bot} on the approval list (state/risklock/approvals.jsonl): "
                   "it must pass the evidence pipeline and be approved by the owner first")
            _trigger(P, "APPROVAL", bot, why, order, log)
            return False, why
        return True, ""
    except Exception as e:  # noqa: BLE001 - fail closed for new risk
        if red:
            return True, ""
        return False, f"the locked risk guard could not run ({type(e).__name__}: {str(e)[:160]}), so the order was not sent"


# ------------------------------------------------------------------ status, last triggers, notes

LABELS = {
    "MAX_TRADE_RISK": ("Risk per order (both bots)", lambda v: f"{v:.0%} of equity"),
    "TRADE_RISK_USD": ("Day trader: risk per order", lambda v: f"${v:,.0f}"),
    "DAY_RISK_USD": ("Day trader: total risk a day", lambda v: f"${v:,.0f}"),
    "MAX_DAILY_LOSS": ("Day trader: loss in one day (pauses)", lambda v: f"{v:.0%}"),
    "MAX_DRAWDOWN": ("Day trader: max drawdown (pauses)", lambda v: f"{v:.0%} below peak"),
    "MAX_SINGLE_ASSET": ("Long-term: position size, one fund", lambda v: f"{v:.0%} of the account"),
    "MAX_GROSS_EXPOSURE": ("Long-term: total exposure", lambda v: f"{v:.0%} (no leverage)"),
    "MAX_DRAWDOWN_HALT_LONG_TERM": ("Long-term: max drawdown (pauses)", lambda v: f"{v:.0%} below peak"),
    "COMBINED_MAX_DRAWDOWN": ("Both accounts: combined drawdown", lambda v: f"{v:.0%} (day trader stops)"),
    "LONG_ONLY": ("Long only", lambda v: "yes" if v else "no"),
    "MODE": ("Mode", lambda v: str(v)),
    "LIVE_TRADING_CONFIRMED": ("Real money", lambda v: "off" if str(v).lower() == "false" else f"{v} (CHECK)"),
}


def last_triggers(root: Path = ROOT) -> dict:
    """{limit: {"at", "what", "source"}}: the latest time each limit refused, clipped or paused something, from every
    record that keeps it (this guard's log, the pause log, the bots' halts, the FB46 risk officer's gate logs, the day
    trader's decision log, the long-term runs)."""
    P = paths(root)
    out = {}

    def seen(k, at, what, src):
        if at and (k not in out or str(at) > str(out[k]["at"])):
            out[k] = {"at": str(at), "what": str(what)[:200], "source": src}

    from .learn.core import Log
    for r in (Log(P["triggers"]).load() if P["triggers"].exists() else []):
        seen(r["data"]["limit"], r["recorded_at"], r["data"]["why"], "risk guard")
    for r in (Log(P["pauses"]).load() if P["pauses"].exists() else []):
        if r["kind"] == "pause" and r["data"].get("limit"):
            seen(r["data"]["limit"], r["recorded_at"], r["data"]["reason"], "pause log")
    h = _read(P["halt"]) or {}
    for x in (h, h.get("previous") or {}):
        if x.get("at") and x.get("reason"):
            seen(_halt_limit(x["reason"]), x["at"], x["reason"], "state/halt.json")
    for bot in ("day-trader", "long-term"):
        f = root / "state" / "fb46" / f"gate_{bot}.jsonl"
        try:
            rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        except OSError:
            rows = []
        for row in rows:
            for c in (row.get("body") or {}).get("checks") or []:
                if c.get("result") != "FAIL":
                    continue
                if c["check"] == "Position size within limits":
                    k = "MAX_SINGLE_ASSET" if bot == "long-term" else ("TRADE_RISK_USD" if "limit 500.00" in c["detail"] else "MAX_TRADE_RISK")
                elif c["check"] == "Portfolio exposure acceptable" and bot == "long-term":
                    k = "MAX_GROSS_EXPOSURE"
                else:
                    continue
                seen(k, row.get("recorded_at"), c["detail"], f"FB46 risk officer ({bot})")
    dt = _read(P["daytrade"]) or {}
    for e in dt.get("orb_log") or []:
        why = str(e.get("why") or "")
        if e.get("decision") != "blocked":
            continue
        at = f"{e.get('date')}T{e.get('time', '00:00:00')}"
        if "TRADING HALTED" in why:
            seen(_halt_limit(why), at, why, "day trader decision log")
        elif "of-equity limit" in why:
            seen("MAX_TRADE_RISK", at, why, "day trader decision log")
        elif "$5,000" in why:
            seen("DAY_RISK_USD", at, why, "day trader decision log")
    runs = (_read(P["runs"]) or {}).get("runs") or []
    halted = [r for r in runs if r.get("status") == "HALTED"]
    if halted:
        seen("MAX_DRAWDOWN_HALT_LONG_TERM", halted[-1]["date"], "long-term run HALTED by the drawdown rule", "state/runs.json")
    lr = _read(root / "state" / "last_run.json") or {}
    for n in lr.get("risk_notes") or []:
        if "capped at" in n:
            seen("MAX_SINGLE_ASSET", lr.get("date"), n, "state/last_run.json")
        elif "no leverage" in n:
            seen("MAX_GROSS_EXPOSURE", lr.get("date"), n, "state/last_run.json")
    return out


def limits_table(root: Path = ROOT) -> List[dict]:
    """One row per locked limit: name, value as shown, locked value, last triggered (or never)."""
    RL = _limits()
    lk = RL.locked(paths(root)["lock"])
    trig = last_triggers(root)
    rows = []
    for k, (label, fmt) in LABELS.items():
        v = RL.LIMITS.get(k)
        try:
            shown = fmt(v)
        except Exception:  # noqa: BLE001
            shown = str(v)
        t = trig.get(k)
        rows.append({"limit": k, "label": label, "value": v, "shown": shown, "source": RL.SOURCES.get(k),
                     "locked": lk["values"].get(k), "intact": lk["values"].get(k) == v,
                     "last_triggered": t["at"] if t else None, "what": t["what"] if t else None,
                     "trigger_source": t["source"] if t else None})
    return rows


def status(root: Path = ROOT) -> dict:
    from . import pause as PA
    from . import approval_list as AL
    RL = _limits()
    P = paths(root)
    lk = RL.locked(P["lock"])
    return {"generated": _now(), "lock": {"problems": RL.verify(lock_path=P["lock"]), "sealed_at": lk["sealed_at"],
                                          "changes": lk["changes"]},
            "accounts": {a: PA.status(a, P["pauses"]) for a in PA.ACCOUNTS},
            "config": {b: config_problem(b, P) for b in ("day-trader", "long-term")},
            "approvals": {"items": AL.items(P["approvals"]), "problems": AL.verify(P["approvals"], root)},
            "limits": limits_table(root)}


APPEND_ONLY = ("limits_lock.jsonl", "pauses.jsonl", "approvals.jsonl", "triggers.jsonl")


def append_only_problems(name: str, base: str, cur: str) -> List[str]:
    """The committed copy's lines must all still be there, in order, at the start: records are only ever added."""
    b = [x for x in base.splitlines() if x.strip()]
    c = [x for x in cur.splitlines() if x.strip()]
    if c[:len(b)] != b:
        return [f"{name}: records were removed or changed compared with the committed copy ({len(b)} committed, "
                f"{len(c)} now): the log is append-only"]
    return []


def committed_problems(root: Path = ROOT, ref: str = "origin/main") -> List[str]:
    """Compare each locked-layer log with its copy on main (skipped when git or the ref is unavailable)."""
    import subprocess
    probs = []
    for n in APPEND_ONLY:
        rel = (DIR_NAME / n).as_posix()
        try:
            p = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=root, capture_output=True, text=True, timeout=30)
        except Exception:  # noqa: BLE001
            return []
        if p.returncode != 0:
            continue
        cur = (root / rel).read_text() if (root / rel).exists() else ""
        probs += append_only_problems(rel, p.stdout, cur)
    return probs


def check(root: Path = ROOT) -> List[str]:
    """Every problem with the locked layer, for tools/check_done.py: [] = all good."""
    from . import pause as PA
    from .learn.core import Log
    P = paths(root)
    s = status(root)
    probs = list(s["lock"]["problems"]) + list(s["approvals"]["problems"])
    ok, pp = Log(P["pauses"]).verify()
    probs += [f"pause log: {x}" for x in pp]
    for a in PA.ACCOUNTS:
        probs += [f"pause log: {x}" for x in s["accounts"][a]["problems"]]
    ok, tp = Log(P["triggers"]).verify()
    probs += [f"trigger log: {x}" for x in tp]
    probs += [x for x in s["config"].values() if x]
    probs += committed_problems(root)
    return probs


def _e(x) -> str:
    return html.escape(str(x))


def limits_html(root: Path = ROOT) -> str:
    """The dashboard card: every locked limit, its value and the last time it triggered; pause state per account."""
    try:
        s = status(root)
    except Exception as e:  # noqa: BLE001
        return f'<div class="empty">Locked risk limits unavailable: {_e(type(e).__name__)}</div>'
    ok = not s["lock"]["problems"]
    head = (f'<div class="sub">{"<span class=ok>● locked and intact</span>" if ok else "<span class=bad>● LOCK PROBLEM: orders that add risk are refused</span>"}'
            f' · sealed {_e((s["lock"]["sealed_at"] or "–")[:10])} · values unchanged by this lock; only the owner changes one</div>')
    acc = " · ".join(f'{_e(a)}: <span class="{"bad" if v["paused"] else "ok"}">{"PAUSED since " + _e((v["since"] or "?")[:16]) if v["paused"] else "trading allowed"}</span>'
                     for a, v in s["accounts"].items())
    rows = "".join(f'<tr><td>{_e(r["label"])}</td><td><b>{_e(r["shown"])}</b></td><td class="{"ok" if r["intact"] else "bad"}">{"locked" if r["intact"] else "DRIFT"}</td>'
                   f'<td>{_e((r["last_triggered"] or "never on record")[:16])}</td><td class="mut">{_e(r["trigger_source"] or "")}</td></tr>'
                   for r in s["limits"])
    pend = [i for i in s["approvals"]["items"] if i["status"] == "pending"]
    return (head + f'<div class="sub">{acc} · approval list: {len(pend)} pending</div><div class="table-wrap"><table>'
            f'<tr><th>limit</th><th>value</th><th>lock</th><th>last triggered (UTC)</th><th>from</th></tr>{rows}</table></div>')


def _md_cell(x) -> str:
    return str(x).replace("|", "/").replace("\n", " ")


def write_notes(root: Path = ROOT) -> List[Path]:
    s = status(root)
    d = root / NOTES_DIR
    d.mkdir(parents=True, exist_ok=True)
    fm = ("---\ncategories:\n  - \"[[Bot docs]]\"\ntype: bot-config\ndepartment: risk\ntags:\n  - trading-bot\n  - risk-lock\n"
          f"updated: {s['generated'][:10]}\n---\n")
    ok = not s["lock"]["problems"]
    L = [fm, "# Risk Lock\n",
         "> [!info] Generated by `python -m bot.risk_guard notes`. Do not edit by hand.\n",
         "Strategies can change; these risk rules cannot. Both bots run every paper order through the locked guard "
         "(`bot/risk_guard.py`) before the FB46 risk officer. Only Oliver changes a limit, resumes a paused account, or "
         "approves a strategy, from **GitHub → Actions → Owner decision → Run workflow**.\n",
         "> [!success] Lock intact\n> Every limit equals its sealed value.\n" if ok else
         "> [!danger] Lock problem: orders that add risk are refused\n" + "".join(f"> - {_md_cell(p)}\n" for p in s["lock"]["problems"]),
         "\n## Accounts\n", "| Account | State | Since | Why |", "|---|---|---|---|"]
    for a, v in s["accounts"].items():
        L.append(f"| {a} | {'**PAUSED**' if v['paused'] else 'trading allowed'} | {(v['since'] or '–')[:16]} | {_md_cell(v['reason'] or '–')} |")
    L += ["\nTo resume a paused account: Actions → *Owner decision* → action `resume-day-trader` or `resume-long-term`, "
          "with a reason. Deleting `state/halt.json` does not resume it.\n",
          "## Locked limits and when each last triggered\n",
          "| Limit | Value | Lock | Last triggered (UTC) | From |", "|---|---|---|---|---|"]
    for r in s["limits"]:
        L.append(f"| {r['label']} | {r['shown']} | {'locked' if r['intact'] else '**DRIFT**'} | {(r['last_triggered'] or 'never on record')[:16]} | {_md_cell(r['trigger_source'] or '–')} |")
    L += [f"\nSealed {(s['lock']['sealed_at'] or '–')[:10]} with the values already in force; owner changes since: "
          f"{len(s['lock']['changes'])}. See [[Approval List]] for strategy updates and [[02 - Risk Limits]] for the settings.\n"]
    p1 = d / "00 - Risk Lock.md"
    p1.write_text("\n".join(L) + "\n")
    A = [fm, "# Approval List\n", "> [!info] Generated by `python -m bot.risk_guard notes`. Do not edit by hand.\n",
         "Every strategy update must pass the evidence pipeline before it can be filed here, and Oliver approves or rejects "
         "it before it reaches paper trading. **To decide:** GitHub → Actions → *Owner decision* → Run workflow → action "
         "`approve` or `reject`, target = the ID below, with a reason.\n",
         "| ID | Status | Bot | Strategy / item | Evidence | Filed | Decided |", "|---|---|---|---|---|---|---|"]
    for i in reversed(s["approvals"]["items"]):
        ev = ", ".join(f"`{c['id']}` ({'pass' if c.get('passed') else c.get('why', c.get('source', ''))})" for c in i.get("evidence") or []) \
            or (f"owner grant {i.get('owner_grant')}, {i.get('activation')}" if i["status"] == "grandfathered" else
                f"NOT passed; owner's exception. Overrides {i['overrides']}" if i["status"] == "owner-exception" else "–")
        what = i.get("strategy") or i.get("title") or "?"
        st = {"pending": "**PENDING**", "approved": "approved", "rejected": "rejected", "refused": "refused (evidence failed)",
              "grandfathered": "grandfathered", "owner-exception": "**owner's exception (paper only)**"}.get(i["status"], i["status"])
        A.append(f"| {i['id']} | {st} | {i.get('bot', '–')} | {_md_cell(what)} | {_md_cell(ev)} | {i.get('at', '')[:10]} | "
                 f"{(i.get('decided_at') or '–')[:10]} |")
    if s["approvals"]["problems"]:
        A += ["\n> [!danger] Approval list problems\n" + "".join(f"> - {_md_cell(p)}\n" for p in s["approvals"]["problems"])]
    A += ["\nEvidence ids: `loop:...` = research-loop experiment ([[00 - Research Loop]]); a protocol id = evidence registry "
          "(`state/evidence/registry.jsonl`); `GV-...` = version gate. Grandfathered: put on paper by Oliver before this list "
          "existed; any change goes through the list. Owner's exception: Oliver lets it trade on paper without passing evidence, "
          "approved in his own words (`bot/approval_list.py`); all limits still apply and it never counts towards go-live. See [[00 - Risk Lock]].\n"]
    p2 = d / "Approval List.md"
    p2.write_text("\n".join(A) + "\n")
    return [p1, p2]


# ------------------------------------------------------------------ owner records and the command line

def owner_records(root: Path = ROOT) -> List[dict]:
    from .learn.core import Log
    P = paths(root)
    out = []
    for k, kinds in (("lock", ("change",)), ("pauses", ("resume",)), ("approvals", ("decision",))):
        if P[k].exists():
            out += [r for r in Log(P[k]).load() if r["kind"] in kinds]
    return out


def owner_action(action: str, target: str, value: Optional[str], reason: str, root: Path = ROOT, env=None) -> dict:
    from . import pause as PA
    from . import approval_list as AL
    from . import risk_lock as RL
    P = paths(root)
    if action in ("resume-day-trader", "resume-long-term"):
        return PA.resume(action.split("-", 1)[1], reason, P["pauses"], env=env, root=root)
    if action in ("approve", "reject"):
        return AL.decide(target, action, reason, P["approvals"], env=env)
    if action == "set-limit":
        return RL.change(target, value, reason, P["lock"], env=env)
    raise ValueError(f"unknown action {action}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m bot.risk_guard")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("status", "check", "notes", "sync", "seal", "verify-runs"):
        sub.add_parser(c)
    p = sub.add_parser("propose")
    p.add_argument("bot")
    p.add_argument("strategy")
    p.add_argument("--evidence", nargs="*", default=[])
    p.add_argument("--summary", default="")
    p.add_argument("--by", required=True)
    o = sub.add_parser("owner")
    o.add_argument("action", choices=["resume-day-trader", "resume-long-term", "approve", "reject", "set-limit"])
    o.add_argument("--target", default="")
    o.add_argument("--value")
    o.add_argument("--reason", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "status":
        print(json.dumps(status(), indent=1, default=str))
    elif a.cmd == "check":
        p = check()
        print("\n".join(p) or "locked risk layer: all checks pass")
        return 1 if p else 0
    elif a.cmd == "notes":
        for f in write_notes():
            print(f"wrote {f.relative_to(ROOT)}")
    elif a.cmd == "sync":
        print(f"{len(sync_legacy(paths()))} pause(s) mirrored")
    elif a.cmd == "seal":
        from . import risk_lock as RL
        from . import approval_list as AL
        P = paths()
        print("sealed:", RL.seal(P["lock"], by="locked risk layer, 14 Dec 2026 (values as already in force)")["id"])
        print(f"approval list seeded: {AL.seed(P['approvals'])} grandfathered")
    elif a.cmd == "verify-runs":
        import os
        from . import owner
        own = os.environ.get("GITHUB_REPOSITORY_OWNER") or ""
        recs = owner_records()
        if not recs:
            print("no owner records yet")
            return 0
        if not own:
            print("GITHUB_REPOSITORY_OWNER not set: run this in GitHub Actions")
            return 1
        v = owner.verify_runs(recs, own)
        print(f"{v['checked']} owner record(s) checked against GitHub" + ("".join(f"\n  - {x}" for x in v["problems"])))
        return 0 if v["ok"] else 1
    elif a.cmd == "propose":
        from . import approval_list as AL
        print(json.dumps(AL.propose(a.bot, a.strategy, a.evidence, a.summary, a.by, paths()["approvals"])))
    elif a.cmd == "owner":
        rec = owner_action(a.action, a.target, a.value, a.reason)
        print(f"recorded {rec['id']} ({a.action} {a.target}) by the owner's run {rec['data']['run']['run_id']}")
        write_notes()
    return 0


if __name__ == "__main__":
    sys.exit(main())
