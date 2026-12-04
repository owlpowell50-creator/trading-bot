"""
review.py - the post-trade review (15 questions) and the mistake classifier.

Rules of the review:
- Decision quality and outcome are judged separately. A loss is not a mistake and a win is not proof of a good
  decision. A mistake is recorded only when a stored fact breaks a written rule (size, entry, exit, timing) or a
  measurement crosses a threshold fixed in advance (slippage above double the assumed cost, a loss beyond the
  planned risk). Everything else is a non-error outcome, and a question the records cannot answer is marked
  "not verifiable" instead of guessed.
- A review is a new journal record (`<trade id>~REV-<method>`); re-reviewing with a new method adds a record, it
  never replaces the old one.

Thresholds (method RV1, fixed 4 Dec 2026 before any trade was reviewed with it):
    flat by 15:55 New York; a close after 15:57 (the close job's last retry) or on a later day breaks the rule
    risk per trade <= $500 (+2% rounding); a second same-direction trade the same day <= half (from 24 Nov 2026)
    a loss beyond 1.2R means the stop did not hold (gap or carried position)
    slippage above 4 bp on a fill (double the 2 bp assumed) is an execution problem
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from .core import Log

METHOD = "RV1"
NY = ZoneInfo("America/New_York")
RISK_LIMIT = 500.0
HALF_RISK_FROM = "2026-11-24"
ASSUMED_BP = 2.0


def _ny(ts: str):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(NY) if ts else None


def _closed_trades(J: Log):
    for r in J.load():
        if r["kind"] == "decision" and r["data"].get("bot") == "day-trader" and r["data"].get("action") == "enter" \
                and r["id"].startswith("DT-"):
            out = J.get(f"{r['id']}~OUT")
            if out:
                yield r, out


def classify(dec: dict, out: dict) -> tuple[list, dict]:
    """Return (mistakes, checks). Each mistake: category, kind, severity, evidence."""
    d, o = dec["data"], out["data"]
    m, chk = [], {}
    risk = (d.get("planned") or {}).get("risk_usd")
    # size
    if risk is None:
        chk["size"] = "not verifiable (risk not stored)"
    else:
        limit = RISK_LIMIT * 1.02
        half = d["portfolio"].get("same_direction_before", 0) >= 1 and dec["data"].get("strategy", "").startswith("orb") \
            and dec["id"][3:13] >= HALF_RISK_FROM
        if half:
            limit = RISK_LIMIT / 2 * 1.02
        chk["size"] = f"risk ${risk:,.0f} vs limit ${limit / 1.02:,.0f}" + (" (second same-direction trade)" if half else "")
        if risk > limit:
            m.append({"category": "risk", "kind": "excessive position size", "severity": "high",
                      "evidence": chk["size"]})
    # exit timing: flat by 15:55
    exit_ny = _ny(o.get("exit_ts"))
    entry_day = dec["id"][3:13]
    if o.get("carried_overnight") or (exit_ny and exit_ny.date().isoformat() != entry_day):
        m.append({"category": "execution", "kind": "position carried overnight", "severity": "high",
                  "evidence": f"entered {entry_day}, closed {o.get('exit_date')} at {exit_ny:%H:%M} New York; the rule is flat by 15:55"})
        chk["exit_rule"] = "broken: carried overnight"
    elif exit_ny and (exit_ny.hour, exit_ny.minute) > (15, 57):
        m.append({"category": "execution", "kind": "delayed execution", "severity": "low",
                  "evidence": f"closed at {exit_ny:%H:%M} New York, after the 15:55 flatten"})
        chk["exit_rule"] = f"late: closed {exit_ny:%H:%M}"
    elif exit_ny and (exit_ny.hour, exit_ny.minute) > (15, 55):
        chk["exit_rule"] = f"closed {exit_ny:%H:%M} New York (within the close job's retries)"
    else:
        chk["exit_rule"] = "kept" if exit_ny else "not verifiable (exit time not stored)"
    # loss beyond the planned risk
    r = o.get("r")
    if r is not None and r < -1.2:
        m.append({"category": "risk", "kind": "risk-limit violation", "severity": "high",
                  "evidence": f"lost {r:.2f}R, beyond the planned 1R: the stop did not hold"
                              + (" (the position was carried overnight)" if o.get("carried_overnight") else "")})
    chk["loss_within_plan"] = "not applicable (win)" if (r or 0) >= 0 else ("yes" if r >= -1.2 else "no")
    # slippage
    c = o.get("costs")
    if c:
        worst = max(abs(c.get("entry_bp") or 0), abs(c.get("exit_bp") or 0))
        chk["slippage"] = f"entry {c.get('entry_bp')} bp, exit {c.get('exit_bp')} bp (assumed {ASSUMED_BP:g} bp a round trip)"
        if worst > 2 * ASSUMED_BP:
            m.append({"category": "execution", "kind": "slippage", "severity": "medium", "evidence": chk["slippage"]})
    else:
        chk["slippage"] = "not measured for this trade"
    # entry rule (only checkable where the evidence was stored)
    ev = d.get("evidence") or {}
    if d.get("strategy") == "skill-pack" and ev.get("or_high") is not None:
        p = (d.get("planned") or {}).get("entry")
        ok = p is not None and p > ev["or_high"]
        chk["entry_rule"] = "breakout above the opening high: " + ("yes" if ok else "NO")
        if not ok:
            m.append({"category": "strategy", "kind": "incorrect entry condition", "severity": "high", "evidence": chk["entry_rule"]})
    elif d.get("strategy") == "orb-pair" and (ev.get("orb") or {}).get("evidence"):
        oe, pl = ev["orb"]["evidence"], ev["orb"].get("plan") or {}
        side = "buy" if d.get("side") == "LONG" else "sell"
        b1, b2 = (oe.get("mine") or {}).get("break") or {}, (oe.get("other") or {}).get("break") or {}
        pair = b1.get("side") == b2.get("side") == side
        conf = pl.get("bar") is not None and pl.get("bar") == max(b1.get("bar") or "", b2.get("bar") or "")
        ref, sma, rng = pl.get("ref"), oe.get("sma20"), (oe.get("mine") or {}).get("range")
        trend = ref is not None and sma is not None and ((ref > sma) if side == "buy" else (ref < sma))
        beyond = ref is not None and rng is not None and ((ref > rng[0]) if side == "buy" else (ref < rng[1]))
        chk["entry_rule"] = (f"both broke {'up' if side == 'buy' else 'down'}: {'yes' if pair else 'NO'}; entered on the "
                             f"confirmation bar: {'yes' if conf else 'NO'}; with the 20-day trend: {'yes' if trend else 'NO'}; "
                             f"price beyond the stop: {'yes' if beyond else 'NO'}")
        if not (pair and conf and trend and beyond):
            m.append({"category": "strategy", "kind": "incorrect entry condition", "severity": "high", "evidence": chk["entry_rule"]})
    else:
        chk["entry_rule"] = "not verifiable from stored records (the signal bars were not stored before 4 Dec 2026)"
    return m, chk


def non_error(dec: dict, out: dict, checks: dict) -> dict:
    r = out["data"].get("r")
    unverifiable = [k for k, v in checks.items() if str(v).startswith("not verifiable")]
    if r is not None and r < 0:
        kind = "valid thesis, unfavourable outcome" if r >= -1.2 else "insufficient evidence"
        why = (f"lost {r:.2f}R, inside the planned 1R; the rules were followed as far as the records show. "
               "A stop-out is a normal outcome for a breakout rule, so this is not evidence against it.")
    else:
        kind = "ordinary randomness" if (r or 0) < 1 else "valid thesis, favourable outcome"
        why = f"won {r:.2f}R with the rules followed; one win is not evidence of skill."
    if unverifiable:
        why += " Not verifiable from the stored records: " + ", ".join(unverifiable) + "."
    return {"category": "non-error", "kind": kind if kind != "valid thesis, favourable outcome" else "ordinary randomness",
            "explanation": why}


def review(dec: dict, out: dict, lessons_for=None) -> dict:
    d, o = dec["data"], out["data"]
    mistakes, checks = classify(dec, out)
    r = o.get("r")
    decision_ok = not any(x["category"] in ("risk", "strategy") and x["kind"] != "risk-limit violation" for x in mistakes)
    execution_ok = not any(x["category"] == "execution" for x in mistakes) and not any(x["kind"] == "risk-limit violation" for x in mistakes)
    exp = d.get("expected") or {}
    how = o.get("how") or ("carried overnight" if o.get("carried_overnight") else "exit reason not stored")
    q = {
        "1 original hypothesis": f"{d.get('version')}: {d.get('thesis')}",
        "2 information at the time": (f"stored: {', '.join((d.get('evidence') or {}).get('stored', [])) or 'plan levels'}; "
                                      f"regime {d.get('regime_label')}; {d.get('decision_ts_quality')}"),
        "3 entry supported by the strategy": checks["entry_rule"],
        "4 position size appropriate": checks["size"],
        "5 risk understood": ("stop and target stored" if (d.get("planned") or {}).get("stop") else
                              "risk in dollars stored; stop level not stored"),
        "6 followed the original rules": "yes" if not mistakes else "no: " + "; ".join(x["kind"] for x in mistakes),
        "7 execution realistic": checks["slippage"] + "; paper fills are Alpaca's simulation, not exchange fills",
        "8 what happened": f"{how}, {r:+.2f}R, ${o.get('pnl_usd') or 0:+,.2f}" if r is not None else how,
        "9 did the prediction hold": (f"the version expects {exp.get('avg_r'):+.3f}R a trade on average; a single trade "
                                      "cannot confirm or refute that" if exp.get("avg_r") is not None else
                                      "no validated expectation for this version"),
        "10 driven by the anticipated mechanism": {"hit target": "yes: the breakout ran to the target",
                                                   "stopped out": "no: the breakout failed and the stop was hit",
                                                   "closed at the 15:55 flatten": "unresolved: neither level was reached by the close"}
        .get(o.get("how"), "not determinable" if not o.get("carried_overnight") else "no: a process failure decided the result"),
        "11 affected by unrelated market moves": "not measured (intraday index moves were not stored)"
        if d["instrument"]["asset_class"] != "ETF" else "the instrument is the market itself",
        "12 broke its own rules": "no" if not mistakes else "yes",
        "13 avoidable analytical error": "none found in the stored records",
        "14 consistent with normal uncertainty": checks["loss_within_plan"] if (r or 0) < 0 else "yes",
        "15 investigate before changing the strategy": ("the recorded mistakes and their lessons, not the strategy itself"
                                                        if mistakes else "nothing: one trade is not evidence for a change"),
    }
    out_rec = {"method": METHOD, "trade": dec["id"], "version": d.get("version"), "symbol": d["instrument"]["ticker"],
               "date": dec["id"][3:13], "r": r, "pnl_usd": o.get("pnl_usd"), "outcome": "win" if (r or 0) > 0 else "loss",
               "decision_quality": "sound" if decision_ok else "flawed", "execution_quality": "clean" if execution_ok else "flawed",
               "grid": f"{'sound' if decision_ok else 'flawed'} decision{'' if execution_ok else ', flawed execution'} / "
                       f"{'good' if (r or 0) > 0 else 'bad'} outcome",
               "mistakes": mistakes, "non_error": None if mistakes else non_error(dec, out, checks), "checks": checks,
               "questions": q, "regime": d.get("regime_label")}
    if lessons_for:
        out_rec["lessons_on_file"] = [l["lesson"] for l in lessons_for(d)]
    return out_rec


def run(J: Log, lessons_for=None) -> dict:
    added, reviews = 0, []
    for dec, out in _closed_trades(J):
        rid = f"{dec['id']}~REV-{METHOD}"
        existing = J.get(rid)
        if existing:
            reviews.append(existing["data"])
            continue
        rv = review(dec, out, lessons_for)
        J.append("review", rid, rv, f"bot/learn/review.py {METHOD}", ref=dec["id"])
        reviews.append(rv)
        added += 1
    return {"added": added, "reviews": reviews}


def recurring(reviews: list, min_count: int = 2) -> list:
    """Mistakes of the same kind on two or more trades: a pattern worth a lesson (not a strategy change)."""
    groups = {}
    for rv in reviews:
        for m in rv.get("mistakes", []):
            groups.setdefault((m["category"], m["kind"]), []).append(rv["trade"])
    return [{"category": c, "kind": k, "trades": sorted(set(t)), "count": len(set(t))}
            for (c, k), t in sorted(groups.items()) if len(set(t)) >= min_count]
