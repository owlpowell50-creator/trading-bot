"""dashboard.py - the Go-Live Check view: every criterion of every paper track as passed / failing / not yet
measurable, with its evidence. Self-contained HTML (no scripts, no network, no account details), plus the vault note
"Go-Live/00 - Go-Live Check.md". `panel(status)` is the same content as one card for the research-loop dashboard.
"""
from __future__ import annotations

import html
from datetime import date

from . import core as C

COL = {"passed": "#22c55e", "failing": "#ef4444", "not yet measurable": "#64748b"}
ICON = {"passed": "✅", "failing": "❌", "not yet measurable": "⏳"}
APPROVAL_COL = {"approved": "#22c55e", "rejected": "#ef4444", "changed": "#f59e0b"}
HTML_OUT = C.NOTES / "Go-Live Check.html"
NOTE_OUT = C.NOTES / "00 - Go-Live Check.md"


def _e(x) -> str:
    return html.escape(str(x))


def _nice(d: str) -> str:
    x = date.fromisoformat(d)
    return f"{x.day} {x:%b %Y}"


def quarter_line(st: dict) -> str:
    """Where the real-money quarter stands, in one or two plain sentences. Every page that mentions the quarter prints
    this line and no dates of its own, so the pages cannot disagree (they showed three different quarters on 21 Dec 2026)."""
    tracks = (st or {}).get("tracks") or []
    if not tracks:
        return "Whether the real-money quarter has started could not be read (`state/golive/status.json`)."
    n = tracks[0].get("days_needed") or C.TH["quarter_days"]["value"]["trading_days"]
    on = [t for t in tracks if t.get("started")]
    if on:
        return " ".join(f"The real-money quarter is running for {t['version']} on the {t['bot']} account: day {min(t['days_done'], n)} of {n}, "
                        f"from {_nice(t['start'])} to {_nice(t['quarter_end'])}." for t in on)
    return (f"**The real-money quarter hasn't started, so it has no dates yet.** It starts with the first paper trade of a strategy that has "
            f"passed its tests and that you've approved. Then it runs for {n} trading days, about three months.")


def quarter_now() -> str:
    """quarter_line() from the last saved go-live check."""
    return quarter_line(C.j(C.STATUS))


def _bar(done: int, need: int) -> str:
    w = 0 if not need else min(100, round(100 * done / need))
    return (f'<div class="bar" role="img" aria-label="{done} of {need} trading days"><div style="width:{w}%"></div></div>'
            f'<div class="sub">{done} of {need} trading days</div>')


def track_html(tr: dict) -> str:
    title = f"{tr['bot']}: {tr.get('version') or 'no strategy on paper'}"
    rows = ""
    for c in tr["criteria"]:
        ev = "".join(f"<li>{_e(e)}</li>" for e in c["evidence"])
        rows += (f'<details class="crit"><summary><span class="chip" style="background:{COL[c["status"]]}">{_e(c["status"])}</span>'
                 f'<b>{_e(c["id"])}</b> {_e(c["name"])}<span class="prog">{_e(c["progress"])}</span></summary><ul>{ev}</ul></details>')
    cnt = tr.get("counts") or {}
    return (f'<div class="card"><h2>{_e(title)}</h2><div class="verdict">{_e(tr["verdict"])}</div>'
            f'<div class="sub">{_e(tr["why"])}</div>{_bar(tr.get("days_done", 0), tr.get("days_needed", 63))}'
            f'<div class="kpi"><div><b style="color:{COL["passed"]}">{cnt.get("passed", 0)}</b><span>passed</span></div>'
            f'<div><b style="color:{COL["failing"]}">{cnt.get("failing", 0)}</b><span>failing</span></div>'
            f'<div><b style="color:{COL["not yet measurable"]}">{cnt.get("not yet measurable", 0)}</b><span>not yet measurable</span></div></div>'
            f'{rows}</div>')


def thresholds_html(st: dict) -> str:
    rows = "".join(f'<tr><td>{_e(t["id"])}</td><td>{_e(t["title"])}</td><td><code>{_e(t["value"])}</code></td>'
                   f'<td style="color:{APPROVAL_COL.get(t["approval"]["state"], "#f59e0b")}">{_e(t["approval"]["state"])}'
                   f'{" · " + _e(t["approval"]["approval_id"]) if t["approval"].get("approval_id") else ""}</td></tr>'
                   for t in st["thresholds"])
    return f'<table><tr><th>id</th><th>threshold</th><th>value</th><th>owner\'s approval</th></tr>{rows}</table>'


def panel(st: dict) -> str:
    """One card for the research-loop dashboard."""
    if not st or not st.get("tracks"):
        return '<div class="empty">Go-live check: not run yet (python -m tools.golive check)</div>'
    rows = ""
    for tr in st["tracks"]:
        chips = "".join(f'<span class="chip" title="{_e(c["name"])}: {_e(c["progress"])}" style="background:{COL[c["status"]]}">'
                        f'{_e(c["id"][-1])}</span>' for c in tr["criteria"])
        rows += f'<tr><td>{_e(tr["bot"])}</td><td>{_e(tr.get("version") or "–")}</td><td>{chips}</td><td>{_e(tr["verdict"])}</td></tr>'
    er = st.get("earliest_review") or {}
    return (f'<div class="sub">Criteria 1-8: green passed, red failing, grey not yet measurable · thresholds approved: '
            f'{"yes" if st.get("thresholds_all_approved") else "not yet"} · earliest decision if an approved strategy starts trading '
            f'{_e(er.get("if_first_trade_on"))}: {_e(er.get("review_on"))}</div>'
            f'<div class="table-wrap"><table><tr><th>account</th><th>strategy</th><th>criteria</th><th>verdict</th></tr>{rows}</table></div>'
            f'<div class="sub">Full view: Go-Live/Go-Live Check.html</div>')


CSS = """body{margin:0;background:#020617;color:#e2e8f0;font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
main{max-width:1180px;margin:0 auto;padding:20px}h1{font-size:20px;margin:0 0 4px}.sub{color:#94a3b8;margin:4px 0 10px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}
.card{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:14px;min-width:0}.wide{grid-column:1/-1}
.card h2{font-size:14px;margin:0 0 8px;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em}
.verdict{font-size:16px;font-weight:600}.kpi{display:flex;gap:18px;margin:8px 0}.kpi b{display:block;font-size:22px}.kpi span{color:#94a3b8;font-size:12px}
.bar{height:8px;background:#1e293b;border-radius:4px;overflow:hidden;margin-top:6px}.bar div{height:100%;background:#38bdf8}
details.crit{border-top:1px solid #1e293b;padding:6px 0}summary{cursor:pointer;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.chip{display:inline-block;color:#020617;font-size:11px;font-weight:700;border-radius:9px;padding:1px 8px;margin-right:2px}
.prog{color:#94a3b8;margin-left:auto;font-size:12px}ul{margin:6px 0 0 18px;padding:0;color:#cbd5e1;font-size:12.5px}
table{width:100%;border-collapse:collapse;font-size:12.5px}td,th{padding:5px 6px;border-bottom:1px solid #1e293b;text-align:left;vertical-align:top}
th{color:#94a3b8}code{font-size:11.5px;color:#cbd5e1;word-break:break-word}.table-wrap{overflow-x:auto}.warn{color:#f59e0b}"""


def page(st: dict) -> str:
    pq = st.get("pre_quarter") or {}
    warn = ""
    for bot in C.BOTS:
        m = (pq.get(bot) or {}).get("missed_since_1_dec") or []
        if m:
            warn += f'<li class="warn">{_e(bot)}: no daily record on {_e(", ".join(m))} (last record {_e(pq[bot].get("last_record"))})</li>'
    ld = pq.get("last_drill")
    warn += (f'<li>Latest kill-switch drill {_e(ld["at"])}: {"passed" if ld["passed"] else "FAILED"}</li>' if ld
             else '<li class="warn">No kill-switch drill has run yet</li>')
    er = st.get("earliest_review") or {}
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Go-live check</title><style>{CSS}</style></head><body><main>
<h1>Go-live check</h1><div class="sub">Updated {_e(st.get("generated"))} · paper accounts only · {_e(st.get("rule"))}</div>
<div class="grid">{"".join(track_html(t) for t in st["tracks"])}
<div class="card wide"><h2>Proposed thresholds</h2><div class="sub">Proposals until the owner approves each one on his approval list
{"" if st.get("approval_list_available") else "(the approval list is not on main yet: nothing can be approved, so no track can be READY)"}</div>{thresholds_html(st)}</div>
<div class="card"><h2>When could the owner decide?</h2><div class="sub">No quarter runs until an approved strategy trades on paper.
If one made its first paper trade on {_e(er.get("if_first_trade_on"))}, its quarter would end {_e(er.get("quarter_end"))} and the
earliest decision would be <b>{_e(er.get("review_on"))}</b>.</div></div>
<div class="card"><h2>Early warnings (before any quarter)</h2><ul>{warn}</ul></div>
</div></main></body></html>
"""


def note(st: dict) -> str:
    er = st.get("earliest_review") or {}
    L = ["---", "type: dashboard", "categories:", '  - "[[Bot docs]]"', f"updated: {st['generated']}", "generated: tools/golive/dashboard.py",
         "tags:", "  - trading-bot", "  - go-live", "---", "", "# 00 - Go-Live Check", "",
         "> [!important] The owner decides on real money after a full quarter of paper results.",
         "> No agent switches to real money, opens or connects a real-money account, or changes a risk limit. "
         "When every criterion passes and every threshold is approved, the evidence package is built and the check waits.", "",
         quarter_line(st), "",
         f"If one started on {_nice(er['if_first_trade_on'])}, the earliest you could decide on real money would be {_nice(er['review_on'])}." if er else "", ""]
    for tr in st["tracks"]:
        L += [f"## {tr['bot']}: {tr.get('version') or 'no strategy on paper'}", "", f"**{tr['verdict']}.** {tr['why']}", ""]
        if not tr.get("started"):
            L += ["What the checks below show is a preview of recent days. It counts toward nothing.", ""]
        # before the clock starts, the reason (already above) and the end date of a quarter that does not exist are left out
        hide = () if tr.get("started") else (tr["why"], "quarter ends ")
        L += [f"- {ICON[c['status']]} **{c['id']} {c['name']}**: {c['status']}" + (f" ({c['progress']})" if c["progress"] else "")
              + "".join(f"\n    - {e}" for e in c["evidence"] if not (hide and str(e).startswith(hide))) for c in tr["criteria"]]
        L += [""]
    L += ["## Proposed thresholds", "", "| Id | Threshold | Value | Owner's approval |", "|---|---|---|---|"]
    L += [f"| {t['id']} | {t['title']} | `{t['value']}` | {t['approval']['state']}"
          + (f" ({t['approval']['approval_id']})" if t["approval"].get("approval_id") else "") + " |" for t in st["thresholds"]]
    L += ["", "Why each value: `tools/golive/core.py` (THRESHOLDS). Friday reports: `Go-Live/Weekly/`. Full view: `Go-Live/Go-Live Check.html`.", "",
          "Related: [[19 - Scoreboard]] · [[02 - Risk Limits]] · [[PLAYBOOK]]", ""]
    return "\n".join(L)


def write(st: dict) -> tuple:
    C.NOTES.mkdir(parents=True, exist_ok=True)
    HTML_OUT.write_text(page(st))
    NOTE_OUT.write_text(note(st))
    return HTML_OUT, NOTE_OUT
