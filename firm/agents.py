"""The firm's agent hierarchy and its daily cycle.

    OWNER (Oliver)            decides: strategies, rules, limits, schedules, real money. Only one who sends DECISION.
      |
      CIO                     runs the cycle, reads every report, PROPOSES to the owner, never trades or adopts.
      |-- RISK                independent: kill-switch status, limits, VETO power over any proposal; reports to the owner too.
      |-- RESEARCH            tests the registered strategy family; keeps the shadow books.
      |-- EXECUTION           checks the bots' own orders and fills (rejections, problems, off-hours, slippage).
      |-- REVIEW              scores every fill against the playbook; writes mistakes and lessons.
    GUARD                     outside the chain: proves keys and endpoints are paper; can stop the firm (VETO + ALERT).
    SKEPTIC                   independent auditor: attacks every rule that passed or came close; VETO on proposals.
    DATA                      data quality: stale, missing, zero or jumping prices; ALERT only (firm/auditors.py).

Order of the cycle: GUARD -> DATA -> RESEARCH -> SKEPTIC -> EXECUTION -> REVIEW -> RISK -> CIO. A guard STOP ends the cycle.
Each step is one function returning a REPORT body; every message goes on the hash-chained bus (firm/bus.py).
The agents are deterministic code, not language models: the same inputs give the same reports, and every claim in
a report carries the number it rests on. A Claude session can read the bus and write the CIO memo on top.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import List

from bot import killswitch

from . import auditors, bus, guard, playbook, report, research, review
from .paths import FIRM_STATE, STATE


def _exists(rel: str) -> bool:
    return (STATE / rel).exists()


def research_agent(hist, msgs) -> dict:
    r = research.run(hist)
    body = {"family": r["family"], "trials_of_record": r["trials_of_record"], "passed": r["passed"], "lead": r["lead"],
            "lead_dsr_family": round(r["results"][r["lead"]]["deflated_sharpe_family"], 3),
            "lead_dsr_of_record": round(r["results"][r["lead"]]["deflated_sharpe"], 3), "data_through": r["data_through"]}
    msgs.append(bus.send("RESEARCH", "CIO", "REPORT",
                         f"{len(r['passed'])} of {len(research.FAMILY)} rules pass the gate; lead {r['lead']} "
                         f"(deflated Sharpe {body['lead_dsr_of_record']} at the trial count of record, "
                         f"{body['lead_dsr_family']} at the family count)", body))
    return r


def execution_agent(msgs, rev=None) -> dict:
    """The Trade Desk (owner's decision 9 Dec 2026: Execution and Review merged): checks the bots' last orders and fills,
    and reviews every fill against the playbook, in one message."""
    lr = json.loads((STATE / "last_run.json").read_text()) if _exists("last_run.json") else {}
    rejected = [f for f in lr.get("fills", []) if isinstance(f, dict) and f.get("status") not in (None, "filled")]
    body = {"last_run": lr.get("date"), "mode": lr.get("mode"), "orders": len(lr.get("orders", []) or []),
            "fills": len(lr.get("fills", []) or []), "not_filled": len(rejected), "problems": lr.get("problems", []),
            "dry_run": lr.get("dry_run")}
    ok = not rejected and not body["problems"] and body["mode"] in ("alpaca-paper", "paper")
    if rev is not None:
        body["review"] = {"fills_reviewed": len(rev["fills"]), "breaks": rev["breaks"], "unknown": rev["unknown"],
                          "new_records": len(rev.get("new", []))}
    rv = (f"; reviewed {len(rev['fills'])} fills: {rev['breaks']} rule breaks, {len(rev.get('new', []))} new lessons"
          if rev is not None else "")
    msgs.append(bus.send("EXECUTION", "CIO", "REPORT" if ok else "ALERT",
                         f"Last bot run {body['last_run']} in {body['mode']}: {body['orders']} orders, {body['fills']} fills, "
                         f"{body['not_filled']} not filled, {len(body['problems'])} problems" + rv, body))
    return body


def review_agent(hist, msgs=None) -> dict:
    """The playbook review of every fill; since 9 Dec 2026 the Trade Desk reports it (no message of its own)."""
    rep = review.review(hist)
    rep["new"] = review.log_mistakes(rep)
    return rep


def themes_agent(msgs, today: str) -> dict:
    """Theme Watch (owner's decision 9 Dec 2026): reads the theme basket record (state/firm/themes_live.json) every day.
    Alerts when the basket run did not happen today, when an order failed, when the record is still simulated (no keys
    for the theme paper account), or when a basket is 15% or more below its own peak. Paper only; it never trades."""
    p = FIRM_STATE / "themes_live.json"
    if not p.exists():
        msgs.append(bus.send("THEMES", "CIO", "ALERT", "No theme basket record yet: the basket run has not saved anything", {}))
        return {}
    st = json.loads(p.read_text())
    h = st["history"]
    last = h[-1]
    peaks = {}
    for row in h:
        for b, v in row["sleeves"].items():
            peaks[b] = max(peaks.get(b, 0), v)
    since = {b: v / (100_000 / 5) - 1 for b, v in last["sleeves"].items()}
    dd = {b: 1 - v / peaks[b] for b, v in last["sleeves"].items() if peaks.get(b)}
    bench = st.get("bench") or {}
    spy = (last["spy"] / bench["SPY"] - 1) if bench.get("SPY") and last.get("spy") else None
    errors = [o for o in st.get("orders", []) if o.get("error") and o.get("date") == last["date"]]
    issues = []
    if last["date"] != today:
        issues.append(f"no basket run today (last {last['date']})")
    if "simulated" in last["account"]["mode"]:
        issues.append("still a simulated book: the theme paper account's keys are missing")
    if errors:
        issues.append(f"{len(errors)} order(s) failed")
    issues += [f"{b} is {x:.0%} below its peak" for b, x in dd.items() if x >= 0.15]
    best = max(since, key=since.get) if since else None
    body = {"date": last["date"], "since_start": since, "spy_since_start": spy, "drawdown": dd, "issues": issues,
            "account": last["account"]}
    head = (f"Baskets since {st.get('started')}: best {best} {since[best]:+.1%}, SPY {spy:+.1%}" if best and spy is not None
            else "Theme baskets checked")
    msgs.append(bus.send("THEMES", "CIO", "ALERT" if issues else "REPORT",
                         head + ("; " + "; ".join(issues[:2]) if issues else ""), body))
    return body


def risk_agent(msgs) -> dict:
    eq = review.load_equity()
    st = review.account_stats(eq)
    halts = {"bot halt file": _exists("halt.json"), "risk-officer kill file": _exists("fb46/kill.json"),
             "owner off switch": _exists("off_switch.json")}
    body = {"limits": {"daily_loss": killswitch.MAX_DAILY_LOSS, "drawdown": killswitch.MAX_DRAWDOWN,
                       "risk_per_order": killswitch.MAX_TRADE_RISK}, "account": st, "stops_present": halts}
    breach = st and (st["current_drawdown"] <= -killswitch.MAX_DRAWDOWN)
    if breach:
        msgs.append(bus.send("RISK", "OWNER", "ALERT",
                             f"Long-term paper account is {st['current_drawdown']:.2%} below its peak, past the "
                             f"{killswitch.MAX_DRAWDOWN:.0%} drawdown limit; the account holds cash by policy, so no new risk is "
                             f"being taken. Stops present: {', '.join(k for k, v in halts.items() if v) or 'none'}", body))
        msgs.append(bus.send("RISK", "CIO", "VETO", "No proposal that adds risk to the long-term account until the owner "
                             "reviews the drawdown breach", {"current_drawdown": st["current_drawdown"]}))
    else:
        msgs.append(bus.send("RISK", "CIO", "REPORT", "Account inside the kill-switch limits", body))
    body["breach"] = bool(breach)
    return body


def cio_agent(res, exe, rev, risk, msgs) -> List[str]:
    needs = []
    if risk.get("breach"):
        a = risk["account"]
        needs.append(f"Review the long-term account drawdown: {a['current_drawdown']:.2%} from peak (limit 8%), worst day "
                     f"{a['worst_day']:.2%}. It is in cash by your 4 Dec policy, so it takes no new risk. The 2%/8% kill switch "
                     "covers the day trader; this account halts at the 25% in '02 - Risk Limits' (max_drawdown_halt). "
                     "Decide whether the 8% limit should apply to this account too.")
    dq = res.get("data_quality") or {}
    if dq.get("issues"):
        needs.append(f"Data quality: {len(dq['issues'])} problem(s) in the price data, first: {dq['issues'][0]}. "
                     "The bots read the same prices; check before trusting today's numbers.")
    cleared = [k for k in res["passed"] if k in (res.get("skeptic") or {}).get("cleared", res["passed"])]
    if res["passed"] and not cleared:
        needs.append(f"{', '.join(res['passed'])} passed the gate, but the Skeptic blocked it: "
                     + "; ".join(res["skeptic"]["audited"][res["passed"][0]]["why"]) + ". Nothing is proposed.")
    elif not res["passed"]:
        lead = res["results"][res["lead"]]
        # The repository-wide trial count is the bar of record (decided 14 Dec 2026 on the owner's instruction to settle
        # open research calls), so this is a report, not a question for the owner.
        msgs.append(bus.send("CIO", "OWNER", "REPORT",
                             f"No strategy passes the gate at the trial count of record ({res['trials_of_record']:,})",
                             {"lead": res["lead"], "deflated_sharpe_family": lead["deflated_sharpe_family"],
                              "note": "The family count is reported for reference only; it is not the bar."}))
    else:
        if not risk.get("breach"):
            msgs.append(bus.send("CIO", "OWNER", "PROPOSAL", f"Paper-trade {cleared[0]} on the long-term account",
                                 {"how": "python -m bot.strategy_config set, citing your written approval (PLAYBOOK 13)"}))
            needs.append(f"Proposal: paper-trade {cleared[0]} (it passed every gate and the Skeptic's audit). Needs your written yes.")
    mac = risk.get("macro") or {}
    if mac.get("lights_on", 0) >= 2:
        needs.append(f"Macro watch: {mac['lights_on']} of {mac['lights']} FRED recession lights are on ({', '.join(mac['on'])}). "
                     "Data only: nothing changes by itself; consider whether the firm should hold more cash.")
    if exe.get("not_filled") or exe.get("problems"):
        needs.append(f"Execution: {exe['not_filled']} unfilled orders, problems: {exe['problems']}")
    if rev["breaks"]:
        needs.append(f"Playbook (shadow): {rev['breaks']} rule breaks in past fills, mostly P5 (single holding above "
                     f"{playbook.MAX_POSITION:.0%}; the bot's own cap is 60%). Decide whether the playbook should ENFORCE.")
    msgs.append(bus.send("CIO", "OWNER", "REPORT", f"Daily cycle done; {len(needs)} items need you", {"needs_owner": needs}))
    return needs


def macro_watch(msgs: List[dict]) -> dict:
    """Data only: the five FRED recession lights the macro job saves (state/macro.json). Two or more lights on makes
    Risk raise an ALERT for Oliver; it never changes a position or a rule."""
    p = FIRM_STATE.parent / "macro.json"
    try:
        m = json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {"available": False}
    on = [v.get("name", k) for k, v in (m.get("series") or {}).items() if v.get("warn")]
    out = {"available": True, "lights_on": len(on), "lights": m.get("lights", 5), "on": on, "as_of": m.get("generated")}
    if len(on) >= 2:
        msgs.append(bus.send("RISK", "CIO", "ALERT", f"Macro watch: {len(on)} of {out['lights']} recession lights on", out))
    return out


def daily(today: str = None, offline: bool = True) -> dict:
    from bot import data
    today = today or date.today().isoformat()
    msgs: List[dict] = []
    g = guard.check(offline=offline)
    (FIRM_STATE).mkdir(parents=True, exist_ok=True)
    (FIRM_STATE / "guard_last.json").write_text(json.dumps(g, indent=1))
    if g["status"] == "STOP" or guard.stopped():
        if g["status"] == "STOP":
            guard.STOP_FILE.write_text(json.dumps(g, indent=1))
        msgs.append(bus.send("GUARD", "OWNER", "ALERT", "Paper guard STOP: the firm did not run", g))
        from . import office
        office.write()
        return {"status": "STOPPED", "guard": g}
    msgs.append(bus.send("GUARD", "CIO", "REPORT", f"Paper guard {g['status']}", g))
    hist = data.load_history()
    report.quarter(today)
    dq = auditors.data_agent(hist, today, research.UNIVERSE, msgs)
    res = research_agent(hist, msgs)
    res["skeptic"] = auditors.skeptic_agent(res, msgs)
    res["data_quality"] = dq
    rev = review_agent(hist)
    exe = execution_agent(msgs, rev)
    themes_agent(msgs, today)
    rsk = risk_agent(msgs)
    rsk["macro"] = macro_watch(msgs)
    needs = cio_agent(res, exe, rev, rsk, msgs)
    mistakes = [json.loads(x) for x in review.MISTAKES.read_text().splitlines()] if review.MISTAKES.exists() else []
    with report.RUNS.open("a") as f:
        f.write(json.dumps({"date": today, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "guard": g["status"], "needs_owner": len(needs)}) + "\n")
    sc = report.scorecard(hist, today, mistakes, guard_stops=guard.stops_since(report.quarter(today)["start"]))
    state = {"date": today, "guard": g["status"], "needs_owner": needs, "messages": msgs,
             "research": {k: res[k] for k in ("passed", "lead", "skeptic")}, "data_quality": dq,
             "risk": rsk, "execution": exe, "scorecard": sc}
    (FIRM_STATE / "status.json").write_text(json.dumps(state, indent=1, default=str))
    report.write("00 - Firm Dashboard.md", dashboard(state, res, rev, mistakes))
    report.write("02 - Firm Playbook.md", playbook.note())
    from . import office
    office.write()
    report.write("03 - Quarter Scorecard.md", report.scorecard_note(hist, today, sc))
    try:  # Projections page (owner's request 10 Dec 2026); a failure here must not stop the firm's run
        from . import projections
        projections.write(today, res.get("results"))
    except Exception as e:  # noqa: BLE001
        print(f"projections: not written ({type(e).__name__}: {e})")
    if date.fromisoformat(today).weekday() == 4 or sc["finished"]:
        iso = date.fromisoformat(today).isocalendar()
        report.write(f"Weekly/{iso[0]}-W{iso[1]:02d}.md", report.weekly_note(hist, today, sc, state))
    return state


def dashboard(state, res, rev, mistakes) -> str:
    q = state["scorecard"]["quarter"]
    a = state["risk"]["account"]
    lines = ["---", "categories:", '  - "[[Bot docs]]"', f"date: {state['date']}", "tags: [firm, dashboard]", "---",
             "# Quant Firm dashboard (paper only)", "",
             f"Updated {state['date']}. Benchmark {q['benchmark']}.", "", report.review_line(q), "",
             "## Needs Oliver", ""] + ([f"- {x}" for x in state["needs_owner"]] or ["- Nothing today."])
    lines += ["", "## Accounts", "",
              f"- Long-term paper account: ${a.get('end', 0):,.0f}, {a.get('return', 0):+.2%} since {a.get('from')}, "
              f"drawdown {a.get('current_drawdown', 0):.2%} (limit -8%).",
              f"- Paper guard: **{state['guard']}**; bot mode {state['execution'].get('mode')}. Keys are checked in GitHub, where they live.", "",
              "## Research family (registered, no tuning)", "",
              "| Rule | Deflated Sharpe (record) | (family) | Out-of-sample Sharpe | Worst drawdown | Gate |", "|---|---|---|---|---|---|"]
    for k in research.FAMILY:
        r = res["results"][k]
        lines.append(f"| {k} | {r['deflated_sharpe']:.3f} | {r['deflated_sharpe_family']:.3f} | {r['oos_sharpe_ann']:.2f} | "
                     f"{r['max_drawdown']:.1%} | {r['gate']} |")
    b = res["results"]["SPY-buy-hold"]
    lines += [f"| S&P 500 buy and hold | | | {b['oos_sharpe_ann']:.2f} | {b['max_drawdown']:.1%} | benchmark |", "",
              f"## Post-trade review: {rev['breaks']} playbook breaks in {len(rev['fills'])} fills; {len(mistakes)} records in the mistake log", "",
              "## Links", "", "- [[01 - Agents and Protocol]]", "- [[02 - Firm Playbook]]", "- [[03 - Quarter Scorecard]] (the 13-week review)", "- [[04 - Firm Office]] (live picture)",
              "- Weekly reports: `Quant Firm/Weekly/`", "- Raw: `state/firm/status.json`, `state/firm/bus.jsonl`, `state/firm/mistakes.jsonl`", ""]
    return "\n".join(lines)
