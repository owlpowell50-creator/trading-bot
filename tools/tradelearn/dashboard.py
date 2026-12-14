"""The trade-lessons panel on the research loop dashboard: open proposals with their stages, the watch list and the
week's counts, drawn from state/tradelearn/status.json. Self-contained HTML, no scripts, no account details; a
missing file shows a short message, never an error."""
from __future__ import annotations

import html
import json
from pathlib import Path

from .record import STATE

STATUS = STATE / "status.json"
COLOURS = {"PASS": "#22c55e", "FAIL": "#ef4444", "PENDING": "#64748b"}


def _e(x) -> str:
    return html.escape(str(x))


def load(path: Path = STATUS) -> dict:
    try:
        return json.loads(Path(path).read_text())
    except Exception:  # noqa: BLE001
        return {}


def _chip(stage: str, st: dict) -> str:
    s = st.get("state", "PENDING")
    return (f'<span title="{_e(st.get("why", ""))}" style="display:inline-block;padding:1px 7px;margin:1px;border-radius:9px;'
            f'font-size:11px;border:1px solid {COLOURS.get(s, "#64748b")};color:{COLOURS.get(s, "#64748b")}">{_e(stage)}: {_e(s)}</span>')


def panel(status: dict = None) -> str:
    s = load() if status is None else status
    if not s:
        return ('<div class="card wide" id="trade-lessons"><h2>Learning from paper trades</h2>'
                '<div class="empty">No weekly analysis yet (python -m tools.tradelearn weekly)</div></div>')
    props = s.get("proposals") or []
    op = [p for p in props if str(p.get("status", "")).startswith("OPEN")]
    rows = "".join(f'<tr><td>{_e(p["id"])}</td><td>{_e(p["rule_text"])}</td><td>{_e(p.get("week", "–"))}</td>'
                   f'<td>{"".join(_chip(k, (p.get("stages") or {}).get(k) or {}) for k in ("memory", "evidence", "overfit", "gate"))}</td>'
                   f'<td>{_e(p["status"])}</td></tr>' for p in props)
    table = (f'<div class="table-wrap"><table><tr><th>id</th><th>proposed rule</th><th>week</th><th>stages</th><th>status</th></tr>{rows}</table></div>'
             if props else '<div class="empty">No open proposals: no finding has passed the bar yet (20 trades each side, p &lt; 0.05 after Holm)</div>')
    watch = "".join(f'<tr><td>{_e(w["test"])}</td><td>{_e(w["n"])} / {_e(w["n_rest"])}</td><td>{_e(w["p"])}</td><td>{_e(w["p_holm"])}</td></tr>'
                    for w in (s.get("watch") or [])[:5])
    k = s.get("kpi") or {}
    kpi = "".join(f'<div><b>{_e(v if v is not None else "–")}</b><span>{_e(n)}</span></div>' for n, v in (
        ("paper trades recorded", k.get("paper")), ("shadow + replayed", k.get("other")), (f"records closed in {s.get('week', '–')}", k.get("this_week")),
        ("trades with rule breaks", k.get("rule_breaks")), ("open proposals", len(op)), ("tests run", k.get("tests"))))
    return (f'<div class="card wide" id="trade-lessons"><h2>Learning from paper trades</h2>'
            f'<div class="sub">Week {_e(s.get("week", "–"))} · note: {_e(s.get("note", "–"))} · updated {_e(s.get("generated", "–"))} · '
            f'proposals only: each passes memory, evidence on forward trades, the overfitting audit and the version gate, '
            f'then Claude 3, the Auditor and the owner</div><div class="kpi">{kpi}</div>'
            f'<h2 style="margin-top:14px">Proposals</h2>{table}'
            f'<h2 style="margin-top:14px">Watch list (too weak to act on)</h2>'
            + (f'<div class="table-wrap"><table><tr><th>test</th><th>trades with / without</th><th>p</th><th>p after Holm</th></tr>{watch}</table></div>'
               if watch else '<div class="empty">Nothing on the watch list</div>') + '</div>')
