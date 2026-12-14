"""Two independent checkers added on 9 Dec 2026 with the owner's approval.

DATA (data quality)  runs right after the paper guard. It checks the prices the bots and the research read: stale
                     data, missing days, zero or negative prices and one-day jumps too large to be real. It never
                     edits data and never stops a bot; it reports, and raises an ALERT when something is wrong.
SKEPTIC (auditor)    runs after research. It attacks every rule that passed the gate or came close, looking for
                     the usual ways a backtest fools you: too many tests (deflated Sharpe at the trial count of
                     record), a result that fades out of sample, too few trades to mean anything, not beating plain
                     SPY, a rule that was never registered before testing, or one already retired. A rule the Skeptic
                     does not CLEAR cannot be proposed to the owner (the Skeptic sends a VETO to the CIO).

Both are deterministic code: the same inputs give the same findings, and each finding carries the number it rests on.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Dict, List

from . import bus
from .paths import FIRM_STATE

STALE_BUSINESS_DAYS = 3        # newest SPY bar older than this many weekdays -> stale
LOOKBACK_DAYS = 60             # trading days checked for gaps and jumps
MAX_ONE_DAY_MOVE = 0.20        # a 20% one-day move in a liquid ETF is far more likely a data error than real
NEAR_MISS_DSR = 0.90           # rules at or above this family deflated Sharpe are audited even if they failed
OOS_FADE = 0.5                 # out-of-sample Sharpe below half the full-sample Sharpe counts as fading
SKIP_JUMP = {"BIL", "SGOV", "SHY"}


def _weekdays_between(a: date, b: date) -> int:
    n, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def data_quality(hist: Dict[str, Dict[str, tuple]], today: str, symbols: List[str]) -> dict:
    issues: List[str] = []
    spy = sorted((hist.get("SPY") or {}))
    if not spy:
        return {"status": "ALERT", "issues": ["no SPY prices at all: the price history is empty or unreadable"], "checked": []}
    last = spy[-1]
    lag = _weekdays_between(date.fromisoformat(last), date.fromisoformat(today))
    if lag > STALE_BUSINESS_DAYS:
        issues.append(f"prices are stale: newest SPY bar is {last}, {lag} weekdays before {today}")
    window = spy[-LOOKBACK_DAYS:]
    checked = []
    for s in symbols:
        ser = hist.get(s)
        if not ser:
            issues.append(f"{s}: no prices")
            continue
        checked.append(s)
        missing = [d for d in window if d not in ser]
        if len(missing) > 2:
            issues.append(f"{s}: missing {len(missing)} of the last {len(window)} trading days (first {missing[0]})")
        prev = None
        for d in window:
            if d not in ser:
                continue
            o, c, a = ser[d]
            if min(o, c, a) <= 0 and s not in SKIP_JUMP:
                issues.append(f"{s}: zero or negative price on {d}")
            if prev and s not in SKIP_JUMP and abs(a / prev - 1) > MAX_ONE_DAY_MOVE:
                issues.append(f"{s}: {a / prev - 1:+.0%} one-day move on {d}, likely a bad bar")
            prev = a
    try:
        eq = json.loads((FIRM_STATE / "equities.json").read_text())
        dt = eq.get("data_through")
        if dt and (date.fromisoformat(today) - date.fromisoformat(dt)).days > 45:
            issues.append(f"stock research data is old: through {dt}")
    except Exception:  # noqa: BLE001
        pass
    return {"status": "ALERT" if issues else "OK", "issues": issues, "checked": checked, "newest_bar": last}


def data_agent(hist, today: str, symbols: List[str], msgs: List[dict]) -> dict:
    r = data_quality(hist, today, symbols)
    if r["issues"]:
        msgs.append(bus.send("DATA", "CIO", "ALERT", f"Data quality: {len(r['issues'])} problem(s): {r['issues'][0]}", r))
    else:
        msgs.append(bus.send("DATA", "CIO", "REPORT", f"Data quality OK: {len(r['checked'])} symbols, newest bar {r['newest_bar']}", r))
    return r


def _retired() -> set:
    try:
        rows = [json.loads(x) for x in (FIRM_STATE / "verdicts.jsonl").read_text().splitlines() if x.strip()]
    except Exception:  # noqa: BLE001
        return set()
    return {k for v in rows if v.get("verdict") == "RETIRED" for k in v.get("rules", [])}


def _registered() -> set:
    try:
        return {json.loads(x)["family"] for x in (FIRM_STATE / "registry.jsonl").read_text().splitlines() if x.strip()}
    except Exception:  # noqa: BLE001
        return set()


def audit_rule(name: str, r: dict, family: str, bench: dict, retired: set, registered: set) -> List[str]:
    why = []
    if name in retired:
        why.append("already retired by a recorded verdict")
    if family not in registered:
        why.append(f"family {family} was not registered before testing")
    if r.get("deflated_sharpe", 0) < 0.95:
        why.append(f"too many tests: deflated Sharpe {r.get('deflated_sharpe', 0):.3f} at the trial count of record (needs 0.95)")
    full, oos = r.get("sharpe_ann", 0), r.get("oos_sharpe_ann", 0)
    if full > 0 and oos < OOS_FADE * full:
        why.append(f"fades out of sample: Sharpe {oos:.2f} after the cut vs {full:.2f} overall")
    if r.get("changes", 0) < 10:
        why.append(f"too few changes to judge: {r.get('changes', 0)}")
    if bench and r.get("sharpe_ann", 0) <= bench.get("sharpe_ann", 0):
        why.append(f"does not beat holding SPY: Sharpe {r.get('sharpe_ann', 0):.2f} vs {bench.get('sharpe_ann', 0):.2f}")
    return why


def skeptic(res: dict) -> dict:
    """Audit the ETF family (res from research.run) and the stock and sector families (state/firm/equities.json)."""
    retired, registered = _retired(), _registered()
    books = [(res["family"], res["results"], res["results"].get("SPY-buy-hold"))]
    try:
        eq = json.loads((FIRM_STATE / "equities.json").read_text())
        books.append((eq["family"], eq["results"], eq["results"].get("SPY")))
        for part in ("sectors", "custom", "themes"):
            if eq.get(part):
                books.append((eq[part]["family"], eq[part]["results"], eq[part]["results"].get("SPY")))
    except Exception:  # noqa: BLE001
        pass
    audits = {}
    for fam, results, bench in books:
        for k, r in results.items():
            if "gate" not in r:
                continue
            if r["gate"] != "PASS" and r.get("deflated_sharpe_family", 0) < NEAR_MISS_DSR:
                continue
            why = audit_rule(k, r, fam, bench or {}, retired, registered)
            audits[k] = {"family": fam, "gate": r["gate"], "verdict": "CLEAR" if not why else "BLOCK", "why": why}
    return {"audited": audits, "cleared": [k for k, a in audits.items() if a["verdict"] == "CLEAR"]}


def skeptic_agent(res: dict, msgs: List[dict]) -> dict:
    s = skeptic(res)
    blocked_passes = [k for k, a in s["audited"].items() if a["gate"] == "PASS" and a["verdict"] == "BLOCK"]
    if blocked_passes:
        msgs.append(bus.send("SKEPTIC", "CIO", "VETO", f"Do not propose {', '.join(blocked_passes)}: it passed the gate but "
                             "fails the audit", {k: s["audited"][k] for k in blocked_passes}))
    msgs.append(bus.send("SKEPTIC", "CIO", "REPORT", f"Audited {len(s['audited'])} rule(s) that passed or came close; "
                         f"{len(s['cleared'])} cleared", s))
    return s
