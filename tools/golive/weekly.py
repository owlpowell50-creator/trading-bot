"""weekly.py - the Friday report (owner's rule, 14 Dec 2026).

Every Friday after the close: for each paper account, the week's and the quarter's paper P&L, the S&P 500, Nasdaq
and Dow over the same days, progress against the quarter's targets (the GO-LIVE CHECK thresholds), drawdown, trade
count and rule-following (every trade checked against its strategy's own decision; overrides and skipped steps
listed). Writes "Go-Live/Weekly/YYYY-MM-DD Friday report.md" and state/golive/weekly/YYYY-MM-DD.json. Read-only.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

from . import check as CK
from . import clock as K
from . import core as C
from . import rules as R

BM = {"^GSPC": "S&P 500", "^IXIC": "Nasdaq", "^DJI": "Dow"}


def friday(today: str) -> str:
    d = date.fromisoformat(today)
    return (d - timedelta(days=(d.weekday() - 4) % 7)).isoformat()


def _ret(series: list, a: str, b: str):
    """Return from the last value before `a` (or the first in [a, b]) to the last value on or before `b`."""
    before = [v for d, v in series if d < a]
    inside = [(d, v) for d, v in series if a <= d <= b]
    if not inside:
        return None, None, None
    v0 = before[-1] if before else inside[0][1]
    v1 = inside[-1][1]
    return v1 / v0 - 1, v1 - v0, inside[-1][0]


def bench(st: dict, a: str, b: str) -> dict:
    out = {}
    for k, nm in BM.items():
        ser = [(x[0], float(x[1])) for x in ((st.get("benchmarks") or {}).get("series") or {}).get(k, [])]
        r, _, _ = _ret(ser, a, b)
        out[nm] = r
    return out


def build(st: dict | None = None, today: str | None = None, status: dict | None = None) -> dict:
    st = st if st is not None else C.load_state()
    today = today or date.today().isoformat()
    fri = friday(today)
    mon = (date.fromisoformat(fri) - timedelta(days=4)).isoformat()
    status = status or CK.build(st, today=fri)
    accts = []
    for bot in C.BOTS:
        eq = K.equity(st, bot)
        wr, wd, last = _ret(eq, mon, fri)
        trs = [t for t in status["tracks"] if t["bot"] == bot]
        live = next((t for t in trs if t.get("started")), None)
        qa = live["start"] if live else None
        qr, qd, _ = _ret(eq, qa, fri) if qa else (None, None, None)
        pk, cur_dd = None, None
        for _, v in [x for x in eq if x[0] <= fri]:
            pk = v if pk is None else max(pk, v)
            cur_dd = v / pk - 1
        if bot == "day-trader":
            wk_trades = [t for t in K.dt_trades(st) if mon <= t["date"] <= fri]
            q_trades = [t for t in K.dt_trades(st) if qa and qa <= t["date"] <= fri and t["version"] == live["version"]]
            wk_n, q_n = len(wk_trades), len(q_trades)
        else:
            wk_n = sum(1 for f in K.lt_fills(st) if mon <= f["at"][:10] <= fri)
            q_n = sum(1 for f in K.lt_fills(st) if qa and qa <= f["at"][:10] <= fri)
        au = R.audit(st, bot, mon, fri, live["version"] if live else None)
        cfg = ((st.get("config") or {}).get("bots") or {}).get(bot) or {}
        accts.append({
            "bot": bot, "mode": cfg.get("mode"), "active": cfg.get("active") or [], "last_record": last,
            "week": {"return": wr, "pnl": wd, "benchmarks": bench(st, mon, fri), "trades": wk_n},
            "quarter": ({"start": qa, "return": qr, "pnl": qd, "benchmarks": bench(st, qa, fri), "trades": q_n,
                         "day": live["days_done"], "of": live["days_needed"], "review_on": live["review_on"]} if live else None),
            "drawdown_now": cur_dd,
            "targets": [{"id": c["id"], "name": c["name"], "status": c["status"], "progress": c["progress"]} for t in trs for c in t["criteria"]]
            if live else [], "clock": [t["why"] for t in trs],
            "rules": {"checked": au["checked"], "compliant": au["compliant"], "overrides": au["override"], "skipped": au["skipped"],
                      "rule": au["rule"], "unverifiable": au["unverifiable"], "violations": au["violations"]}})
    return {"friday": fri, "week": [mon, fri], "generated": today, "accounts": accts,
            "earliest_review": status.get("earliest_review"), "thresholds_all_approved": status.get("thresholds_all_approved")}


def _p(x, money=False):
    if x is None:
        return "–"
    return f"${x:+,.0f}" if money else f"{x:+.2%}"


def note(rep: dict) -> str:
    fri, (mon, _) = rep["friday"], rep["week"]
    L = ["---", "type: weekly-report", "categories:", '  - "[[Trades]]"', f"date: {fri}", "generated: tools/golive/weekly.py",
         "tags:", "  - trading-bot", "  - go-live", "---", "", f"# Friday report {fri}", "",
         f"Paper accounts only, week {mon} to {fri}. Every number is from the bots' own records (state/), the benchmarks "
         "from state/benchmarks.json. Rule-following checks each trade against its strategy's journaled decision.", ""]
    for a in rep["accounts"]:
        w, q = a["week"], a["quarter"]
        L += [f"## {a['bot']} ({a['mode']}{': ' + ', '.join(a['active']) if a['active'] else ''})", ""]
        L += [f"- **Week:** {_p(w['pnl'], True)} ({_p(w['return'])}); " + ", ".join(f"{k} {_p(v)}" for k, v in w["benchmarks"].items())
              + f"; trades {w['trades']}" + (f" (last record {a['last_record']})" if a["last_record"] else " (no record this week)")]
        if q:
            L += [f"- **Quarter** (day {q['day']} of {q['of']}, since {q['start']}, review from {q['review_on']}): {_p(q['pnl'], True)} "
                  f"({_p(q['return'])}); " + ", ".join(f"{k} {_p(v)}" for k, v in q["benchmarks"].items()) + f"; trades {q['trades']}"]
        else:
            L += ["- **Quarter:** not started. " + " ".join(a["clock"])]
        L += [f"- **Drawdown** from the account's peak: {_p(a['drawdown_now'])}"]
        r = a["rules"]
        L += [f"- **Rule-following:** {r['compliant']} of {r['checked']} trades followed their strategy exactly; overrides {r['overrides']}, "
              f"skipped steps {r['skipped']}, rules broken {r['rule']}, unverifiable {r['unverifiable']}"]
        L += [f"  - {v['date']} {v['kind']}: {v['what']}" + (f" (explained: {v['explanation']})" if v.get("explanation") else "")
              for v in r["violations"][:12]]
        if a["targets"]:
            L += ["", "| Target | Status | Progress |", "|---|---|---|"]
            L += [f"| {t['id']} {t['name']} | {t['status']} | {t['progress']} |" for t in a["targets"]]
        L += [""]
    er = rep.get("earliest_review") or {}
    L += ["## The real-money decision", "",
          f"No quarter is running. If an approved strategy made its first paper trade on {er.get('if_first_trade_on')}, its quarter would end "
          f"{er.get('quarter_end')} and the earliest decision would be {er.get('review_on')}." if not any(a["quarter"] for a in rep["accounts"])
          else "See [[00 - Go-Live Check]] for every criterion with its evidence.",
          "", "The owner decides. No agent switches to real money or connects a real-money account.", "",
          "Related: [[00 - Go-Live Check]] · [[19 - Scoreboard]] · [[PLAYBOOK]]", ""]
    return "\n".join(L)


def write(rep: dict) -> tuple:
    d = C.NOTES / "Weekly"
    d.mkdir(parents=True, exist_ok=True)
    C.WEEKLY.mkdir(parents=True, exist_ok=True)
    md = d / f"{rep['friday']} Friday report.md"
    md.write_text(note(rep))
    js = C.WEEKLY / f"{rep['friday']}.json"
    js.write_text(json.dumps(rep, indent=1, default=str) + "\n")
    return md, js
