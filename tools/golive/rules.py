"""rules.py - did every trade follow its strategy exactly? (owner's rule, 14 Dec 2026: no skipped steps, no overrides)

Each paper trade is checked against the strategy's OWN journaled decision (state/learn/journal.jsonl), not against
what we think the rule should have done:

  day trader   a non-shadow `enter` decision exists for the trade (same day, symbol and entry minute)    else OVERRIDE
               the decision's version is the strategy being judged                                         else OVERRIDE
               a stop was set (trade and decision)                                                         else SKIPPED STEP
               size at or below the decision's size, risk at most 5% above the planned risk                else RULE BROKEN
               flat by 15:55 New York (the flatten order's fill accepted to 15:58)                        else RULE BROKEN
               loss no worse than -1.5R (a stop that was honoured; a gap through it must be explained)     else RULE BROKEN
               every check of the after-the-fact entry check true (where the learning job wrote one)       else RULE BROKEN
               every non-shadow `enter` decision has a trade (same day and symbol)                         else SKIPPED STEP
  long-term    every fill carries the strategy's tag and has a `traded` decision that day                  else OVERRIDE
               a `traded` decision has fills that day                                                      else SKIPPED STEP
               after each decision no weight is more than the 10% no-trade band from its target,
               unless the decision recorded a problem (a stop, the off switch, missing data)               else SKIPPED STEP

A violation listed in state/golive/explanations.jsonl (explain command) stays a violation: an explanation is shown
with it, it never turns it into a pass. Read-only.
"""
from __future__ import annotations

from . import clock as K
from . import core as C

LT_BAND = 0.10      # the long-term bot's no-trade band ("02 - Risk Limits.md"): within it a held weight is on target
FLAT_BY = "15:55"
FLAT_FILL_BY = "15:58"     # the 15:55 flatten order is sent at 15:55; its fill may print a minute or two later


def _v(kind: str, bot: str, day: str, what: str, ref: str | None = None) -> dict:
    return {"kind": kind, "bot": bot, "date": day, "what": what, "ref": ref}


def _others(st: dict, bot: str, version: str | None) -> set:
    """The bot's OTHER active strategies: their trades are judged on their own track, not as overrides of this one."""
    act = ((((st.get("config") or {}).get("bots") or {}).get(bot) or {}).get("active")) or []
    return {x for x in act if x != version}


def day_trader(st: dict, a: str, b: str, version: str | None = None) -> dict:
    others = _others(st, "day-trader", version)
    trades = [t for t in K.dt_trades(st) if a <= t.get("date", "") <= b and (version is None or t["version"] not in others)]
    checks = {r["ref"]: r for r in st.get("journal", []) if r.get("kind") == "entry_check"}
    viol, ok = [], 0
    for t in trades:
        d, day, sym = t["decision"], t["date"], t.get("symbol")
        tag = f"{sym} {t.get('side', '')} {t.get('entry_time', '')}Z"
        bad = []
        if not d:
            bad.append(_v("override", "day-trader", day, f"{tag}: no journaled entry decision behind this trade"))
        else:
            dd = d["data"]
            if dd.get("shadow"):
                bad.append(_v("override", "day-trader", day, f"{tag}: the decision was a shadow (no-order) decision", d["id"]))
            if version and dd.get("version") != version:
                bad.append(_v("override", "day-trader", day, f"{tag}: traded by {dd.get('version')}, not {version}", d["id"]))
            pl = dd.get("planned") or {}
            if t.get("stop") is None or pl.get("stop") is None:
                bad.append(_v("skipped", "day-trader", day, f"{tag}: no stop was set", d["id"]))
            dq = dd.get("qty") or pl.get("qty")
            if dq and float(t.get("qty") or 0) > float(dq) + 1e-6:
                bad.append(_v("rule", "day-trader", day, f"{tag}: {t.get('qty')} shares, above the decision's {dq}", d["id"]))
            if pl.get("risk_usd") and t.get("risk") and float(t["risk"]) > float(pl["risk_usd"]) * 1.05:
                bad.append(_v("rule", "day-trader", day, f"{tag}: risked ${t['risk']:,.0f}, above the planned ${pl['risk_usd']:,.0f}", d["id"]))
            ec = checks.get(d["id"])
            if ec:
                failed = [k for k, x in ((ec.get("data") or {}).get("checks") or {}).items() if x is False]
                if failed:
                    bad.append(_v("rule", "day-trader", day, f"{tag}: entry rule not met: {', '.join(failed)}", ec["id"]))
        if t.get("exit_time"):
            try:
                if C.ny_hm(t["exit_time"], day) > FLAT_FILL_BY:
                    bad.append(_v("rule", "day-trader", day, f"{tag}: closed {C.ny_hm(t['exit_time'], day)} New York, after the {FLAT_BY} flat-by "
                                                             f"(fills up to {FLAT_FILL_BY} accepted)"))
            except Exception:  # noqa: BLE001
                bad.append(_v("unverifiable", "day-trader", day, f"{tag}: exit time {t['exit_time']!r} unreadable"))
        else:
            bad.append(_v("unverifiable", "day-trader", day, f"{tag}: no exit time recorded"))
        if t.get("r") is not None and float(t["r"]) < -1.5:
            bad.append(_v("rule", "day-trader", day, f"{tag}: lost {float(t['r']):.2f}R, beyond the stop (-1.5R): explain the gap or the override"))
        viol += bad
        ok += not bad
    traded = {t["decision"]["id"] for t in trades if t["decision"]}
    traded_sym = {(t["date"], t.get("symbol")) for t in K.dt_trades(st)}     # a signal decision (SK-...) leads to the trade's own record
    for r in K.dt_decisions(st):
        dd = r["data"]
        day = (dd.get("decision_ts") or r["id"][3:13])[:10]
        if dd.get("action") == "enter" and not dd.get("shadow") and a <= day <= b and (version is None or dd.get("version") == version) \
                and r["id"] not in traded and (day, (dd.get("instrument") or {}).get("ticker")) not in traded_sym:
            viol.append(_v("skipped", "day-trader", day, f"{r['id']}: the strategy signalled an entry and no trade followed", r["id"]))
    return {"checked": len(trades), "compliant": ok, "violations": viol}


def long_term(st: dict, a: str, b: str, version: str | None = None) -> dict:
    fills = [f for f in K.lt_fills(st) if a <= f["at"][:10] <= b]
    decs = [r for r in K.lt_decisions(st) if a <= r["id"][3:13] <= b and (version is None or r["data"].get("version") == version)]
    traded_days = {r["id"][3:13] for r in decs if r["data"].get("action") == "traded"}
    viol, ok = [], 0
    for f in fills:
        day, tag = f["at"][:10], f"{f.get('symbol')} {f.get('side')} {f.get('qty', 0):.2f}"
        bad = []
        s = (f.get("meta") or {}).get("strategy")
        if version and s != version:
            bad.append(_v("override", "long-term", day, f"{tag}: fill tagged {s!r}, not {version}", f.get("source_id")))
        if day not in traded_days:
            bad.append(_v("override", "long-term", day, f"{tag}: no `traded` rebalance decision that day", f.get("source_id")))
        viol += bad
        ok += not bad
    fill_days = {f["at"][:10] for f in fills}
    for r in decs:
        dd, day = r["data"], r["id"][3:13]
        if dd.get("action") == "traded" and day not in fill_days:
            viol.append(_v("skipped", "long-term", day, f"{r['id']}: the decision says traded but no fill is on record", r["id"]))
        tgt, aft = dd.get("weights_target") or {}, dd.get("weights_after") or {}
        if tgt and aft and not dd.get("problems"):
            gap = max(abs(float(tgt.get(k, 0)) - float(aft.get(k, 0))) for k in set(tgt) | set(aft))
            if gap > LT_BAND + 1e-9:
                viol.append(_v("skipped", "long-term", day, f"{r['id']}: a weight ended {gap:.0%} from its target (band {LT_BAND:.0%}) with no recorded reason", r["id"]))
    return {"checked": len(fills), "compliant": ok, "decisions": len(decs), "violations": viol}


def audit(st: dict, bot: str, a: str, b: str, version: str | None = None) -> dict:
    r = (day_trader if bot == "day-trader" else long_term)(st, a, b, version)
    ex = {(e["data"].get("bot"), e["data"].get("date")): e for e in st.get("explanations", []) if e.get("kind") == "explanation"}
    for v in r["violations"]:
        e = ex.get((v["bot"], v["date"]))
        if e:
            v["explanation"] = e["data"].get("what")
    kinds = {k: sum(1 for v in r["violations"] if v["kind"] == k) for k in ("override", "skipped", "rule", "unverifiable")}
    r.update(kinds, share=(r["compliant"] / r["checked"]) if r["checked"] else None, window=[a, b], version=version, bot=bot)
    return r
