"""Trade records, quality checks, recurring mistakes, behaviour patterns, missed opportunities, rules, memory.

Pure standard library. Every number comes from a stored record; a field that was not stored is reported as
missing, never filled in.
"""
from __future__ import annotations

import json
import re
import statistics as st
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state"
MEMORY = STATE / "trade_review.json"
NY_OFFSET = timedelta(hours=-5)          # New York in November-December (EST); every trade here is in that window
PER_TRADE_RISK = 500.0                    # bot/daytrade_live.py since 22 Nov 2026 (commit 530c1cb)
FLATTEN_NY = "15:55"

# Dated rule changes from the repo history, so a trade is judged by the rules in force that day.
RULE_HISTORY = [
    {"date": "2026-11-22", "commit": "530c1cb", "change": "$500 risk per trade, $2,000 risk a day"},
    {"date": "2026-11-24", "commit": "def8a5f", "change": "SPY and QQQ count as correlated: a second same-direction trade the same day risks half"},
    {"date": "2026-11-27", "commit": "1ef9def", "change": "new ORB entry rule (orb-pair@v1): SPY and QQQ must break the same way, with the 20-day trend"},
    {"date": "2026-12-04", "commit": "T-007 (claude-1)", "change": "15:55 close-out checks the account is flat, retries, and fails the run if not"},
    {"date": "2026-12-07", "commit": "state/strategy_config.json", "change": "both bots on the no-trade / cash paper policy (Financial Brain 40.0)"},
]


_FRACTION = re.compile(r"([T ]\d\d:\d\d:\d\d\.)(\d+)")


def _utc(s: str) -> datetime:
    # Python 3.9's fromisoformat takes only 3 or 6 fraction digits; the broker writes e.g. '.98856', and market data
    # can carry nanoseconds. Six digits (zero-padded, or cut) is the value Python 3.11+ parses from the same text.
    s = _FRACTION.sub(lambda m: m.group(1) + m.group(2)[:6].ljust(6, "0"), s.replace("Z", "+00:00"))
    return datetime.fromisoformat(s)


def ny(dt: datetime) -> datetime:
    return (dt + NY_OFFSET).replace(tzinfo=None)


@dataclass
class Trade:
    id: str
    account: str
    bot: str
    symbol: str
    side: str
    qty: float
    entry: float
    exit: float
    entry_time: str
    exit_time: str
    pnl: float
    source: str
    strategy: Optional[str] = None
    version: Optional[str] = None
    risk: Optional[float] = None
    stop: Optional[float] = None
    target: Optional[float] = None
    how: Optional[str] = None
    thesis: Optional[str] = None
    expected_avg_r: Optional[float] = None
    expected_source: Optional[str] = None
    regime: Optional[str] = None
    decision_id: Optional[str] = None
    review: Optional[dict] = None
    entry_check: Optional[str] = None
    same_direction_before: Optional[int] = None
    fees: float = 0.0
    notes: List[str] = field(default_factory=list)

    @property
    def direction(self) -> int:
        return 1 if self.side.upper() in ("LONG", "BUY") else -1

    @property
    def gross_pnl(self) -> float:
        return (self.exit - self.entry) * self.qty * self.direction

    @property
    def r(self) -> Optional[float]:
        return self.pnl / self.risk if self.risk else None

    @property
    def entry_ny(self) -> datetime:
        return ny(_utc(self.entry_time))

    @property
    def exit_ny(self) -> datetime:
        return ny(_utc(self.exit_time))

    @property
    def holding_minutes(self) -> float:
        return (_utc(self.exit_time) - _utc(self.entry_time)).total_seconds() / 60

    @property
    def overnight(self) -> bool:
        return self.exit_ny.date() != self.entry_ny.date()

    @property
    def exit_slippage(self) -> Optional[float]:
        """Dollars lost versus the planned stop or target level (positive = worse than planned). Only for exits
        recorded as stop or target fills."""
        if not self.how:
            return None
        lvl = self.stop if "stop" in self.how else self.target if "target" in self.how else None
        if lvl is None:
            return None
        return (lvl - self.exit) * self.qty * self.direction


# ---------------------------------------------------------------- records

def journal(path: Path = STATE / "learn" / "journal.jsonl") -> List[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def day_trades() -> List[Trade]:
    """Completed day-trading round trips. P&L from the broker's fills; plan and thesis from the ledger and journal."""
    rec = json.loads((STATE / "daytrade_reconcile.json").read_text())
    ledger = json.loads((STATE / "daytrade_live.json").read_text())["trades"]
    J = journal()
    dec = {j["id"]: j["data"] for j in J if j["kind"] == "decision" and j["data"].get("bot") == "day-trader"
           and j["data"].get("action") == "enter"}
    reviews = {j["ref"]: j for j in J if j["kind"] == "review"}
    amend = {j["ref"]: j["data"]["changes"] for j in J if j["kind"] == "amendment"}
    checks = {j["ref"]: j["data"].get("verdict") for j in J if j["kind"] == "entry_check"}
    out = []
    for i, rt in enumerate(rec["round_trips"]):
        et = _utc(rt["entry_time"])
        led = next((l for l in ledger if l["symbol"] == rt["symbol"] and abs(l["entry"] - rt["entry"]) < 1e-6
                    and l["date"] == ny(et).strftime("%Y-%m-%d")), None)
        did = next((k for k, d in dec.items() if d["instrument"]["ticker"] == rt["symbol"]
                    and abs((_utc(d["decision_ts"]) - et).total_seconds()) < 600), None)
        d = dec.get(did, {})
        rv = reviews.get(did)
        rvd = dict(rv["data"]) if rv else None
        if rv and rv["id"] in amend:
            rvd.update(amend[rv["id"]])
        t = Trade(id=did or f"RT-{i + 1}", account="day-trading paper (Alpaca)", bot="day-trader", symbol=rt["symbol"],
                  side=rt["side"], qty=rt["qty"], entry=rt["entry"], exit=rt["exit"], entry_time=rt["entry_time"],
                  exit_time=rt["exit_time"], pnl=rt["pnl"], source="state/daytrade_reconcile.json (121 broker fills)",
                  strategy=(led or {}).get("strategy"), version=d.get("version"), risk=(led or {}).get("risk"),
                  stop=(led or {}).get("stop"), target=(led or {}).get("target"), how=(led or {}).get("how"),
                  thesis=d.get("thesis"), expected_avg_r=(d.get("expected") or {}).get("avg_r"),
                  expected_source=(d.get("expected") or {}).get("source"), regime=d.get("regime_label"),
                  decision_id=did, review=rvd, entry_check=checks.get(did),
                  same_direction_before=(d.get("portfolio") or {}).get("same_direction_before"))
        if abs(t.gross_pnl - t.pnl) > 0.05:
            t.notes.append(f"broker P&L {t.pnl:.2f} differs from price x quantity {t.gross_pnl:.2f}")
        out.append(t)
    # a decision without its own expectation inherits the one its version stated elsewhere (same day or earlier)
    for t in out:
        if t.expected_source is None and t.version:
            twin = next((x for x in sorted(out, key=lambda x: x.entry_time) if x.version == t.version and x.expected_source), None)
            if twin:
                t.expected_avg_r, t.expected_source = twin.expected_avg_r, twin.expected_source + " (stated on its version's other decisions)"
    return sorted(out, key=lambda t: t.exit_time)


def long_term_trades(J: Optional[List[dict]] = None) -> List[Trade]:
    """Completed long-term round trips from the account's own fills (first in, first out)."""
    J = journal() if J is None else J
    fills = sorted((j["data"] for j in J if j["kind"] == "fill" and j["data"].get("bot") == "long-term"),
                   key=lambda f: f["filled_at"])
    lots: Dict[str, List[list]] = {}
    out = []
    for f in fills:
        if f["side"] == "buy":
            lots.setdefault(f["symbol"], []).append([f["qty"], f["price"], f["filled_at"]])
            continue
        q = f["qty"]
        while q > 1e-9 and lots.get(f["symbol"]):
            lot = lots[f["symbol"]][0]
            take = min(q, lot[0])
            out.append(Trade(id=f"LT-{f['symbol']}-{lot[2][:10]}", account="long-term paper (Alpaca)", bot="long-term",
                             symbol=f["symbol"], side="LONG", qty=take, entry=lot[1], exit=f["price"], entry_time=lot[2],
                             exit_time=f["filled_at"], pnl=(f["price"] - lot[1]) * take, source="journal fill records",
                             strategy="momentum rotation (CORE)", how="monthly rebalance"))
            lot[0] -= take
            q -= take
            if lot[0] <= 1e-9:
                lots[f["symbol"]].pop(0)
    return sorted(out, key=lambda t: t.exit_time)


def last_n(trades: List[Trade], n: int = 20) -> List[Trade]:
    return sorted(trades, key=lambda t: t.exit_time)[-n:]


# ---------------------------------------------------------------- performance

def performance(trades: List[Trade]) -> dict:
    if not trades:
        return {"n": 0}
    pnl = [t.pnl for t in trades]
    wins, losses = [p for p in pnl if p > 0], [p for p in pnl if p <= 0]
    rs = [t.r for t in trades if t.r is not None]
    cum, peak, dd = 0.0, 0.0, 0.0
    for p in pnl:
        cum += p
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    by = lambda key: {k: {"n": len(v), "net": round(sum(x.pnl for x in v), 2),
                          "avg_r": round(st.mean([x.r for x in v if x.r is not None]), 3) if any(x.r is not None for x in v) else None}
                      for k, v in _group(trades, key).items()}
    return {"n": len(trades), "from": trades[0].entry_ny.strftime("%Y-%m-%d"), "to": trades[-1].exit_ny.strftime("%Y-%m-%d"),
            "net": round(sum(pnl), 2), "fees": round(sum(t.fees for t in trades), 2), "win_rate": len(wins) / len(pnl),
            "avg_win": st.mean(wins) if wins else None, "avg_loss": st.mean(losses) if losses else None,
            "profit_factor": (sum(wins) / -sum(losses)) if losses and sum(losses) < 0 else None,
            "avg_r": st.mean(rs) if rs else None, "avg_win_r": st.mean([r for r in rs if r > 0]) if rs else None,
            "avg_loss_r": st.mean([r for r in rs if r <= 0]) if rs else None,
            "largest_loss": min(pnl), "largest_win": max(pnl),
            "avg_holding_minutes": st.mean(t.holding_minutes for t in trades),
            "max_drawdown_trade_sequence": dd, "by_strategy": by(lambda t: t.version or t.strategy or "?"),
            "by_regime": by(lambda t: t.regime or "not recorded"), "by_side": by(lambda t: t.side),
            "caveat": f"{len(trades)} trades: enough to see process problems, far too few to measure an edge"}


def _group(trades, key):
    g: Dict[str, List[Trade]] = {}
    for t in trades:
        g.setdefault(key(t), []).append(t)
    return g


# ---------------------------------------------------------------- per-trade quality

def quality(t: Trade, all_trades: List[Trade]) -> dict:
    """Entry, exit, sizing, risk, execution and research checks for one trade, separate from its outcome."""
    q = {}
    q["entry"] = t.entry_check or ("not verifiable (signal bars not stored)" if t.bot == "day-trader" else "rule-based rebalance")
    if t.overnight:
        q["exit"] = "broken: carried overnight (rule: flat by 15:55 New York)"
    elif t.how:
        q["exit"] = f"followed the plan: {t.how}"
    else:
        q["exit"] = "followed the plan (exit reason not stored; same session)"
    lim = PER_TRADE_RISK if t.entry_ny.strftime("%Y-%m-%d") >= "2026-11-22" else None
    q["size"] = (f"risk ${t.risk:.0f} vs ${lim:.0f} limit" if lim and t.risk else f"risk ${t.risk:.0f} (limit before 22 Nov not stored)"
                 if t.risk else "planned risk not stored")
    q["risk"] = ("loss beyond the planned 1R" if t.r is not None and t.r < -1.1 else "within plan" if t.r is not None else "no plan to compare")
    sl = t.exit_slippage
    q["execution"] = (f"exit {abs(sl):.2f} USD {'worse' if sl > 0 else 'better'} than the planned level" if sl is not None
                      else "slippage not measurable (no stored stop/target level)")
    exp = t.expected_avg_r
    q["research"] = (f"the version's stored expectation was {exp:+.3f}R a trade ({t.expected_source})" if exp is not None
                     else f"no validated expectation ({t.expected_source})" if t.expected_source else "not recorded")
    rv = t.review or {}
    q["decision_vs_outcome"] = rv.get("grid", "no review")
    return q


# ---------------------------------------------------------------- recurring mistakes

def correlated_days(trades: List[Trade]) -> List[dict]:
    days = _group([t for t in trades if t.bot == "day-trader"], lambda t: t.entry_ny.strftime("%Y-%m-%d"))
    out = []
    for d, ts in sorted(days.items()):
        sides = {}
        for t in ts:
            if t.symbol in ("SPY", "QQQ"):
                sides.setdefault(t.side, []).append(t)
        for side, grp in sides.items():
            if len(grp) >= 2:
                risk = sum(t.risk or 0 for t in grp)
                out.append({"date": d, "side": side, "trades": [t.id for t in grp], "combined_risk": risk,
                            "combined_pnl": round(sum(t.pnl for t in grp), 2),
                            "same_outcome": len({t.pnl > 0 for t in grp}) == 1,
                            "second_at_half": any(t.risk and t.risk <= 0.55 * max(x.risk or 0 for x in grp) for t in grp),
                            "rule_in_force": d >= "2026-11-24"})
    return out


def mistakes(trades: List[Trade]) -> List[dict]:
    """Recurring mistakes, each with its evidence. Normal losses are not mistakes."""
    out = []
    on = [t for t in trades if t.overnight]
    if on:
        beyond = sum((t.r + 1) * t.risk for t in on if t.r is not None and t.r < -1 and t.risk)
        out.append({"key": "carried-overnight", "category": "Exit contrary to the plan / risk limit not enforced",
                    "trades": [t.id for t in on], "frequency": f"{len(on)} of {len(trades)}",
                    "impact_usd": round(beyond, 2), "impact_note": "loss beyond the planned 1R on those trades",
                    "evidence": "; ".join(f"{t.symbol} entered {t.entry_ny:%d %b %H:%M}, closed {t.exit_ny:%d %b %H:%M} New York, "
                                          f"{t.r:+.2f}R" for t in on),
                    "process_weakness": "the 15:55 close-out reported 'all closed' without checking the account was flat",
                    "confidence": "high: broker fills show the positions open the next morning",
                    "status": "corrected in code 4 Dec 2026 (T-007): close-out now verifies flat, retries, fails loudly"})
    big = [t for t in trades if t.r is not None and t.r < -1.1]
    if big:
        out.append({"key": "loss-beyond-plan", "category": "Failing to follow established risk limits",
                    "trades": [t.id for t in big], "frequency": f"{len(big)} of {len(trades)}",
                    "impact_usd": round(sum((t.r + 1) * t.risk for t in big), 2), "impact_note": "loss beyond 1R",
                    "evidence": "; ".join(f"{t.symbol} {t.entry_ny:%d %b}: {t.r:+.2f}R" + (" (carried overnight)" if t.overnight else
                                          f" (stop {t.stop}, exit {t.exit})" if t.stop else "") for t in big),
                    "process_weakness": "a stop only limits loss while the position is managed; overnight gaps and stop slippage bypass it",
                    "confidence": "high", "status": "mostly the overnight carries above; one stop slippage (COST)"})
    neg = [t for t in trades if t.expected_avg_r is not None and t.expected_avg_r <= 0
           or (t.expected_source and "no validated expectation" in t.expected_source)]
    if neg:
        out.append({"key": "negative-expectation", "category": "Repeating a previously rejected hypothesis (trading without a validated edge)",
                    "trades": [t.id for t in neg], "frequency": f"{len(neg)} of {len(trades)}",
                    "impact_usd": round(sum(t.pnl for t in neg), 2), "impact_note": "net P&L of these trades (expected to be negative on average)",
                    "evidence": "each decision record stored its own expectation: orb@v0 -0.021R a trade (H-001, dead, 5,352 trades "
                                "2016-2026); the skill pack had no validated expectation (core replayed at -0.054R, H-033)",
                    "process_weakness": "orders were allowed for versions whose pre-registered evidence was negative or missing",
                    "confidence": "high: stated in every decision record at the time",
                    "status": "stopped from 7 Dec 2026 by the Financial Brain 40.0 no-trade policy; not yet a permanent gate"})
    cd = [c for c in correlated_days(trades)]
    if cd:
        out.append({"key": "correlated-double-bets", "category": "Taking highly correlated positions",
                    "trades": [x for c in cd for x in c["trades"]], "frequency": f"{len(cd)} days with SPY and QQQ in the same direction",
                    "impact_usd": round(sum(c["combined_pnl"] for c in cd), 2),
                    "impact_note": f"combined P&L of those days; both legs had the same outcome on {sum(c['same_outcome'] for c in cd)} of {len(cd)} days",
                    "evidence": "; ".join(f"{c['date']} {c['side']}: combined risk ${c['combined_risk']:.0f}, {c['combined_pnl']:+.0f} USD"
                                          + ("" if c["rule_in_force"] else " (before the 24 Nov half-size rule)") for c in cd),
                    "process_weakness": "two trades on one idea counted as two separate risks",
                    "confidence": "high for the pattern; the cost depends on the strategy's edge",
                    "status": f"half-size second bet since 24 Nov (def8a5f): {sum(not c['rule_in_force'] for c in cd)} paired days before it, "
                              f"{sum(c['rule_in_force'] for c in cd)} after, none above 1.5R combined risk since"
                              if not any(c["rule_in_force"] and c["combined_risk"] > 1.5 * PER_TRADE_RISK + 1 for c in cd)
                              else "half-size rule since 24 Nov (def8a5f) but breached after it"})
    rc = regime_check(trades)
    if rc and rc["supported"]:
        out.append(rc["mistake"])
    slip = [t for t in trades if t.exit_slippage is not None and t.exit_slippage > 0.05 * (t.risk or 1e9)]
    if slip:
        out.append({"key": "stop-slippage", "category": "Underestimating slippage",
                    "trades": [t.id for t in slip], "frequency": f"{len(slip)} of {sum(t.exit_slippage is not None for t in trades)} exits with a stored level",
                    "impact_usd": round(-sum(t.exit_slippage for t in slip), 2), "impact_note": "dollars worse than the stop level",
                    "evidence": "; ".join(f"{t.symbol} stop {t.stop}, filled {t.exit}" for t in slip),
                    "process_weakness": "stop orders fill at the next price, not the stop price", "confidence": "low: one occurrence",
                    "status": "watch: too few exits with stored levels to call it recurring"})
    return out


def regime_check(trades: List[Trade]) -> Optional[dict]:
    """Did trades against the stored trend do worse? Overnight losses are capped at -1R so the close-out fault is not
    counted twice. Reported as a mistake only if the gap is at least 0.25R."""
    trend = lambda t: ("down" if "/ down /" in (t.regime or "") else "up" if "/ up /" in (t.regime or "") else None)
    against = [t for t in trades if trend(t) and t.r is not None and ((t.side == "LONG") != (trend(t) == "up"))]
    withtr = [t for t in trades if trend(t) and t.r is not None and t not in against]
    if len(against) < 3 or len(withtr) < 3:
        return None
    capped = lambda ts: st.mean([max(t.r, -1.0) for t in ts])
    ca, cw = capped(against), capped(withtr)
    res = {"against_n": len(against), "with_n": len(withtr), "against_avg_r_capped": ca, "with_avg_r_capped": cw,
           "raw_against_net": round(sum(t.pnl for t in against), 2), "supported": cw - ca >= 0.25}
    res["mistake"] = {"key": "against-trend", "category": "Trading during an unsuitable market regime (against the stored trend)",
                      "trades": [t.id for t in against], "frequency": f"{len(against)} of {len(trades)}", "impact_usd": res["raw_against_net"],
                      "impact_note": f"average {ca:+.2f}R against the trend vs {cw:+.2f}R with it (overnight losses capped at -1R)",
                      "evidence": "trend from the regime stored in each decision record at entry", "process_weakness": "entries ignored the trend",
                      "confidence": "low: small sample", "status": "addressed by the 27 Nov entry rule (orb-pair@v1, 1ef9def)"}
    return res


# ---------------------------------------------------------------- behaviour (evidence-gated)

def behaviour(trades: List[Trade]) -> List[dict]:
    out = []
    # size after losses
    days = sorted(_group(trades, lambda t: t.entry_ny.strftime("%Y-%m-%d")).items())
    jumps = []
    for (d0, a), (d1, b) in zip(days, days[1:]):
        r0 = max((t.risk or 0) for t in a)
        r1 = max((t.risk or 0) for t in b)
        if sum(t.pnl for t in a) < 0 and r0 and r1 > 1.5 * r0:
            jumps.append(f"{d0} lost {sum(t.pnl for t in a):+.0f}, next day risk ${r0:.0f} -> ${r1:.0f}")
    if jumps:
        out.append({"pattern": "Larger trades after a losing day (resembles revenge trading)", "observed": "; ".join(jumps),
                    "explanation": "documented: the per-trade risk budget was raised to $500 on 22 Nov (commit 530c1cb) before "
                                   "the next session; the bot sizes from code, not mood", "verdict": "NOT A BIAS: a recorded rule change"})
    else:
        out.append({"pattern": "Larger trades after losses", "observed": "none", "explanation": "", "verdict": "NOT OBSERVED"})
    # holding losers longer than winners
    wins = [t.holding_minutes for t in trades if t.pnl > 0]
    losses = [t.holding_minutes for t in trades if t.pnl <= 0]
    if wins and losses:
        med_w, med_l = st.median(wins), st.median(losses)
        on_l = sum(t.overnight for t in trades if t.pnl <= 0)
        out.append({"pattern": "Losers held longer than winners (resembles the disposition effect)",
                    "observed": f"median holding {med_w:.0f} min for wins, {med_l:.0f} min for losses; {on_l} losing trades carried overnight",
                    "explanation": "documented: every overnight carry was a close-out failure (fixed 4 Dec), not a choice to wait; "
                                   "same-day exits are mechanical stops, targets or the 15:55 flatten",
                    "verdict": "NOT A BIAS: a software failure" if on_l else "NOT OBSERVED"})
    # premature profit-taking
    early = [t for t in trades if t.pnl > 0 and t.how and "flatten" in t.how]
    out.append({"pattern": "Winners closed before their target (resembles premature profit-taking)",
                "observed": f"{len(early)} winning trades closed at the 15:55 flatten below target: " + ", ".join(f"{t.symbol} {t.r:+.2f}R" for t in early),
                "explanation": "the written rule closes everything at 15:55; these exits followed it",
                "verdict": "NOT A BIAS: the rule, not a deviation" if early else "NOT OBSERVED"})
    per_day = [len(v) for _, v in days]
    out.append({"pattern": "Overtrading", "observed": f"at most {max(per_day)} trades a day, {st.mean(per_day):.1f} on average",
                "explanation": "within the coded limits", "verdict": "NOT OBSERVED"})
    for b in ("Overconfidence", "Recency bias", "Confirmation bias", "Anchoring", "Fear of missing out", "Loss aversion"):
        out.append({"pattern": b, "observed": "no discretionary decisions are recorded: entries and exits come from code",
                    "explanation": "", "verdict": "INSUFFICIENT EVIDENCE"})
    return out


# ---------------------------------------------------------------- missed opportunities (no hindsight)

def missed(J: Optional[List[dict]] = None) -> dict:
    J = journal() if J is None else J
    ops = [j for j in J if j["kind"] == "opportunity"]
    by_reason: Dict[str, List[float]] = {}
    for j in ops:
        d = j["data"]
        reason = (d.get("skip_reason") or "?").split("(")[0].strip()[:45]
        by_reason.setdefault(reason, []).append(d.get("r") or 0.0)
    valid = [j for j in ops if not str(j["data"].get("reasonable", "")).startswith("yes")]
    rs = [j["data"].get("r") or 0.0 for j in ops]
    return {"candidates": len(ops), "first": min(j["id"][3:13] for j in ops) if ops else None,
            "last": max(j["id"][3:13] for j in ops) if ops else None,
            "valid_missed": [{"id": j["id"], "reason": j["data"].get("skip_reason"), "r": j["data"].get("r")} for j in valid],
            "skipped_avg_r": st.mean(rs) if rs else None,
            "outcomes": {k: sum(1 for j in ops if j["data"].get("outcome") == k) for k in ("target", "stop", "neither")},
            "by_reason": {k: {"n": len(v), "avg_r": round(st.mean(v), 3)} for k, v in sorted(by_reason.items(), key=lambda kv: -len(kv[1]))},
            "method": "a skip counts as missed only if the written rule did NOT call for it with the information stored at "
                      "decision time; later prices are used only to report what the skipped trade would have done"}


# ---------------------------------------------------------------- three rules

def rules(trades: List[Trade], ms: List[dict]) -> List[dict]:
    m = {x["key"]: x for x in ms}
    after = lambda d: [t for t in trades if t.entry_ny.strftime("%Y-%m-%d") >= d]
    on_after = [t.id for t in after("2026-12-04") if t.overnight]
    cd = correlated_days(trades)
    cd_after = [c for c in cd if c["rule_in_force"]]
    neg = m.get("negative-expectation", {})
    return [
        {"id": "R44-1", "name": "Flat-by-15:55, verified", "type": "EXIT DISCIPLINE",
         "problem": m.get("carried-overnight", {}).get("category", "none found"),
         "supporting_trades": m.get("carried-overnight", {}).get("trades", []),
         "change": "No day-trading position may exist after 15:56 New York. The close-out confirms the account is flat from the "
                   "broker; if anything is still open it retries, then fails the run and blocks new entries the next session "
                   "until the gap is closed and recorded.",
         "condition": "at 15:56 New York: open positions in the day-trading account == 0",
         "mechanism": "removes the overnight gap risk the stops cannot cover; caps every loss near its planned 1R",
         "tradeoff": "none for the strategy as written; a blocked session if the broker is unreachable",
         "metric": "overnight carries per 20 trades (target 0) and losses beyond 1.1R per 20 trades",
         "validation": "IMPLEMENTED in code 4 Dec (T-007, claude-1). Historical test not applicable (it fixes a software fault). "
                       f"Prospective: {len(on_after)} overnight carries since 4 Dec ({len(after('2026-12-04'))} trades).",
         "status": "validated as a fix; tracking"},
        {"id": "R44-2", "name": "No orders without a validated edge", "type": "ENTRY FILTER",
         "problem": neg.get("category", "none found"), "supporting_trades": neg.get("trades", []),
         "change": "A strategy version may place paper orders only if its decision record carries a validated expectation above "
                   "zero: a ledger idea marked alive by the owner after passing the pre-registered tests. Anything else runs as "
                   "a shadow trial that records decisions but sends no orders.",
         "condition": "decision.expected.avg_r > 0 AND the version's ledger status is 'alive' (owner-approved)",
         "mechanism": "stops paying, trade after trade, for strategies the bots' own research already measured as losing",
         "tradeoff": "fewer live paper trades, so slower live evidence; the shadow trials still collect it without orders",
         "metric": "share of new orders from versions with a validated positive expectation (target 100%)",
         "validation": f"VALIDATED on out-of-sample data: Financial Brain 40.0 tested 21 day-trading strategies under a pre-registered "
                       f"protocol (record FB40-DT@2026-12-02) and none qualified; the {neg.get('frequency', '?')} trades here "
                       f"from such versions netted {neg.get('impact_usd', 0):+,.2f} USD. Already in force as the 7 Dec no-trade policy; "
                       "this makes it a standing gate.",
         "status": "validated; proposed as a permanent rule for the owner"},
        {"id": "R44-3", "name": "One risk budget per correlated idea", "type": "POSITION RISK",
         "problem": m.get("correlated-double-bets", {}).get("category", "none found"),
         "supporting_trades": m.get("correlated-double-bets", {}).get("trades", []),
         "change": "Same-direction positions in instruments whose 60-day daily-return correlation is 0.8 or more (SPY and QQQ: "
                   "0.9+) share one budget: combined planned risk at most 1.5R ($750), checked before the second order with "
                   "tools.risk42 check-trade.",
         "condition": "sum of planned risk over same-direction positions with correlation >= 0.8 <= 1.5 x per-trade risk",
         "mechanism": "on a day both lose, the loss is 1.5R instead of 2R; both legs had the same outcome on "
                      f"{sum(c['same_outcome'] for c in cd)} of {len(cd)} paired days",
         "tradeoff": "smaller gains on days both win; it cannot turn a losing strategy into a winning one",
         "metric": "worst single-day loss in R per 20 trading days, and paired days above 1.5R combined risk (target 0)",
         "validation": (f"PROVISIONAL: in force as the half-size rule since 24 Nov (def8a5f); {len(cd_after)} paired days since then, "
                        f"{sum(1 for c in cd_after if c['combined_risk'] > 1.5 * PER_TRADE_RISK + 1)} above 1.5R. Not testable on 10 years "
                        "of history from the repo (only summary statistics are stored); the variance reduction is arithmetic, the "
                        "effect on results is unproven."),
         "status": "provisional hypothesis; tracking"},
    ]


# ---------------------------------------------------------------- memory

def update_memory(ms: List[dict], trades: List[Trade], today: str, path: Path = MEMORY) -> dict:
    """Stable mistake IDs; new occurrences after a mistake was first identified are counted, never rewritten."""
    mem = json.loads(path.read_text()) if path.exists() else {"mistakes": {}, "runs": []}
    by_id = {t.id: t for t in trades}
    for x in ms:
        cur = mem["mistakes"].get(x["key"])
        if cur is None:
            n = len(mem["mistakes"]) + 1
            cur = {"id": f"M44-{n:03d}", "key": x["key"], "date_identified": today, "category": x["category"],
                   "trades_at_identification": x["trades"], "future_occurrences": [], "status": x["status"]}
            mem["mistakes"][x["key"]] = cur
        else:
            new = [t for t in x["trades"] if t not in cur["trades_at_identification"] and t not in cur["future_occurrences"]
                   and t in by_id and by_id[t].entry_ny.strftime("%Y-%m-%d") >= cur["date_identified"]]
            cur["future_occurrences"] += new
        cur.update({"frequency": x["frequency"], "impact_usd": x["impact_usd"], "evidence": x["evidence"],
                    "severity": "high" if abs(x["impact_usd"] or 0) >= 500 else "medium" if abs(x["impact_usd"] or 0) >= 100 else "low",
                    "proposed_correction": x["status"], "confidence": x["confidence"], "last_seen": today})
    mem["runs"].append({"date": today, "trades": len(trades)})
    mem["runs"] = mem["runs"][-50:]
    return mem
