"""The "Research loop" view: a self-contained HTML page drawn from state/loop/status.json (no network, no scripts
from elsewhere, no account details). It is the view for the Performance tab; the same file opens in any browser.

Panels: the agent ring (library, coder, backtester, critic, memory, risk) with n/6 online; the current experiment and
its stage; paper P&L per account against the S&P 500, Dow and Nasdaq; the latest post-mortems; the memory map (ideas
linked by version and lineage); trial counts and the overfitting checks. A missing source shows a dash or a short
message, never an error or 0.00%.
"""
from __future__ import annotations

import html
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Research Loop" / "Research Loop Dashboard.html"
GREEN, RED, GREY, INK, MUTED = "#22c55e", "#ef4444", "#64748b", "#e2e8f0", "#94a3b8"


def _e(x) -> str:
    return html.escape(str(x))


def _pct(x):
    return "–" if x is None else f"{x:+.1%}"


def ring(agents) -> str:
    n = len(agents)
    on = sum(1 for a in agents if a["online"])
    cx, cy, R = 170, 170, 118
    parts = [f'<svg viewBox="0 0 340 340" width="340" height="340" role="img" aria-label="agent ring">',
             f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="#334155" stroke-width="2" stroke-dasharray="4 6"/>',
             f'<text x="{cx}" y="{cy - 4}" text-anchor="middle" font-size="34" font-weight="700" fill="{INK}">{on}/{n}</text>',
             f'<text x="{cx}" y="{cy + 20}" text-anchor="middle" font-size="13" fill="{MUTED}">online</text>']
    for k, a in enumerate(agents):
        t = -math.pi / 2 + 2 * math.pi * k / n
        x, y = cx + R * math.cos(t), cy + R * math.sin(t)
        col = GREEN if a["online"] else RED
        parts.append(f'<g><title>{_e(a["name"])}: {_e(a["detail"])}</title>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="30" fill="#0f172a" stroke="{col}" stroke-width="3"/>'
                     f'<circle cx="{x + 21:.1f}" cy="{y - 21:.1f}" r="6" fill="{col}"/>'
                     f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle" font-size="11" fill="{INK}">{_e(a["name"])}</text></g>')
    return "".join(parts) + "</svg>"


def line_chart(series: dict, title: str) -> str:
    """Each series rebased to 0% at its first point; x by date."""
    ser = {k: v for k, v in series.items() if v and len(v) >= 2}
    if not ser:
        return f'<div class="empty">{_e(title)}: no data yet</div>'
    dates = sorted({d for v in ser.values() for d, _ in v})
    W, H, P = 520, 260, 44
    pts = {k: [(d, x / v[0][1] - 1) for d, x in v] for k, v in ser.items()}
    ys = [y for v in pts.values() for _, y in v]
    lo, hi = min(ys + [0]), max(ys + [0])
    hi = hi if hi > lo else lo + 0.01
    X = lambda d: P + (W - 2 * P) * dates.index(d) / max(1, len(dates) - 1)
    Y = lambda y: H - P - (H - 2 * P) * (y - lo) / (hi - lo)
    cols = ["#38bdf8", "#f59e0b", "#a78bfa", "#94a3b8", "#22c55e"]
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{_e(title)}">',
           f'<line x1="{P}" x2="{W - P}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="#334155"/>',
           f'<text x="{P}" y="16" fill="{INK}" font-size="16" font-weight="600">{_e(title)}</text>',
           f'<text x="2" y="{Y(hi) + 4:.0f}" fill="{MUTED}" font-size="13">{hi:+.1%}</text>',
           f'<text x="2" y="{Y(lo) + 4:.0f}" fill="{MUTED}" font-size="13">{lo:+.1%}</text>',
           f'<text x="{P}" y="{H - 8}" fill="{MUTED}" font-size="13">{dates[0]}</text>',
           f'<text x="{W - P}" y="{H - 8}" fill="{MUTED}" font-size="13" text-anchor="end">{dates[-1]}</text>']
    for k, (name, v) in enumerate(pts.items()):
        c = cols[k % len(cols)]
        out.append(f'<polyline fill="none" stroke="{c}" stroke-width="{2.4 if k == 0 else 1.4}" points="'
                   + " ".join(f"{X(d):.1f},{Y(y):.1f}" for d, y in v) + '"/>')
        out.append(f'<text x="{W - 4}" y="{20 + 16 * k}" fill="{c}" font-size="13" text-anchor="end">{_e(name)} {v[-1][1]:+.1%}</text>')
    return "".join(out) + "</svg>"


def memory_svg(mm: dict) -> str:
    nodes = mm.get("nodes") or []
    if not nodes:
        return '<div class="empty">No experiments in memory yet</div>'
    fams = sorted({n["family"] for n in nodes})
    W, row = 520, 50
    H = 30 + row * len(fams)
    pos = {}
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="memory map">']
    for i, f in enumerate(fams):
        y = 30 + row * i
        out.append(f'<text x="6" y="{y + 4}" fill="{MUTED}" font-size="14">{_e(f.split(":", 1)[1])}</text>')
        for n in [n for n in nodes if n["family"] == f]:
            x = 160 + 100 * (n["version"] - 1)
            pos[n["id"]] = (x, y)
            col = {"survivor": GREEN, "dead": RED}.get(n["status"], GREY)
            out.append(f'<g><title>{_e(n["id"])}: {_e(n["verdict"])} {_e(", ".join(n.get("patches") or []))}</title>'
                       f'<rect x="{x - 34}" y="{y - 13}" width="68" height="24" rx="12" fill="#0f172a" stroke="{col}" stroke-width="2"/>'
                       f'<text x="{x}" y="{y + 4}" text-anchor="middle" fill="{INK}" font-size="14">v{n["version"]}</text></g>')
    for a, b in mm.get("edges") or []:
        if a in pos and b in pos:
            (x1, y1), (x2, y2) = pos[a], pos[b]
            out.insert(1, f'<line x1="{x1 + 34}" y1="{y1}" x2="{x2 - 34}" y2="{y2}" stroke="{MUTED}" stroke-width="1.5"/>')
    return "".join(out) + "</svg>"


def _f2(x) -> str:
    return "–" if x is None else f"{x:.2f}"


def _check_row(c: dict) -> str:
    cls = "ok" if c["verdict"] == "pass" else "bad"
    cells = [_e(c["family"].split(":", 1)[1]), f"v{c['version']}", f'<span class="{cls}">{_e(c["verdict"])}</span>',
             _e(c["trials_family"] or "–"), _f2(c["dsr_family"]), _e(c["trials_global"] or "–"), _f2(c["dsr_global"]),
             _f2(c["pbo"]), _e(c["surface"] or "–"), _f2(c["holdout_sharpe"])]
    return "<tr>" + "".join(f"<td>{x}</td>" for x in cells) + "</tr>"


GRADE_COL = {"A": "#22c55e", "B": "#38bdf8", "C": "#f59e0b", "D": "#ef4444"}


def _stage_cls(st: str) -> str:
    if st.startswith("survivor"):
        return "ok"
    if st.startswith(("tested", "already tested")):
        return "bad"
    return "mut"


def library_view(h: dict) -> str:
    """The "Strategy library" view: hunt counts, the family x grade matrix and every entry with its pipeline stage."""
    if not h or not h.get("table"):
        return '<div class="empty">Strategy library: no catalogue yet</div>'
    c = h.get("counts") or {}
    kpi = "".join(f'<div><b>{_e(c.get(k, 0))}</b><span>{lab}</span></div>' for k, lab in (
        ("sources_checked", "sources checked"), ("ideas_found", "ideas found"), ("catalogued", "catalogued"),
        ("shortlisted", "shortlisted"), ("tested", "tested"), ("survivors", "survivors"), ("promoted", "promoted")))
    fg = c.get("by_family_grade") or {}
    grades = ("A", "B", "C", "D")
    mat = "<tr><th>family</th>" + "".join(f'<th style="color:{GRADE_COL[g]}">{g}</th>' for g in grades) + "<th>all</th></tr>"
    for f, row in fg.items():
        mat += f"<tr><td>{_e(f)}</td>" + "".join(f"<td>{row.get(g, 0) or ''}</td>" for g in grades) + f"<td>{sum(row.values())}</td></tr>"
    rows = ""
    for r in h["table"]:
        g = r["grade"]
        rows += (f'<tr><td>{_e(r["rank"] or "")}</td><td title="{_e(r.get("grade_why") or "")}">{_e(r["name"])}</td><td>{_e(r["family"])}</td>'
                 f'<td><b style="color:{GRADE_COL.get(g, MUTED)}">{_e(g)}</b></td><td>{_e(r.get("account") or "–")}</td>'
                 f'<td class="{_stage_cls(r["stage"])}">{_e(r["stage"])}</td></tr>')
    return (f'<div class="kpi">{kpi}</div><div class="sub" style="margin-top:8px">Shortlist frozen {_e(h.get("frozen") or "–")} '
            f'before any of it was tested · grades: A replicated, B one solid study, C weak or practitioner, D social media</div>'
            f'<div class="grid"><div class="table-wrap"><table>{mat}</table></div>'
            f'<div class="table-wrap" style="max-height:520px;overflow-y:auto"><table><tr><th>#</th><th>strategy</th><th>family</th>'
            f'<th>grade</th><th>account</th><th>stage</th></tr>{rows}</table></div></div>')


def _risk_lock_card() -> str:
    """The locked risk layer's card (bot/risk_guard.py, PLAYBOOK section 31): every limit, its value and the last time it
    triggered. Read-only; a missing layer shows a message, never an error."""
    try:
        from bot import risk_guard
        return risk_guard.limits_html()
    except Exception as e:  # noqa: BLE001
        return f'<div class="empty">Locked risk limits unavailable ({_e(type(e).__name__)})</div>'


def golive_panel() -> str:
    """The go-live check's card (tools/golive, owner request 14 Dec 2026), read from state/golive/status.json."""
    try:
        from tools.golive import dashboard as GD
        return GD.panel(json.loads((ROOT / "state" / "golive" / "status.json").read_text()))
    except Exception:  # noqa: BLE001 - the loop view never fails for a missing panel
        return '<div class="empty">Go-live check: not run yet</div>'


def _version_history() -> str:
    """The strategy version gate's card (tools/gate/view.py): every version per strategy, its stage and why."""
    try:
        from tools.gate import view
        return view.card()
    except Exception as e:  # noqa: BLE001 - the dashboard never breaks on one card
        return f'<div class="empty">Version history unavailable: {_e(type(e).__name__)}</div>'


def _trade_lessons() -> str:
    """The open proposals from the bots' own trades (tools/tradelearn, PLAYBOOK section 30); a short message if absent."""
    try:
        from tools.tradelearn import dashboard as TL
        return TL.panel()
    except Exception as e:  # noqa: BLE001
        return f'<div class="card wide" id="trade-lessons"><h2>Learning from paper trades</h2><div class="empty">Not available ({_e(type(e).__name__)})</div></div>'


def _tail_risk_card() -> str:
    """tools/tailrisk's card, read from state/tailrisk/latest.json; a missing or broken run shows a line, never an error."""
    try:
        from tools.tailrisk.report import card_html
        return card_html()
    except Exception as e:  # noqa: BLE001
        return f'<div class="empty">Tail-risk card unavailable: {_e(type(e).__name__)}</div>'


def _foundations_card() -> str:
    """Error bars, autocorrelation, volatility drag and Kelly (tools/loop/foundations.py; card id quant-foundations)."""
    try:
        from . import foundations
        return foundations.card()
    except Exception as e:  # noqa: BLE001 - a broken card never breaks the page
        return f'<div class="card wide" id="quant-foundations"><div class="empty">quant foundations card unavailable: {_e(e)}</div></div>'


def write(status: dict, out: Path = OUT) -> Path:
    a = status.get("accounts") or {}
    bm = a.get("benchmarks") or {}
    names = {"^GSPC": "S&P 500", "^DJI": "Dow", "^IXIC": "Nasdaq"}
    acct_charts = ""
    for k in ("long-term", "day-trader"):
        s = {f"{k} (paper)": a.get(k) or []}
        if s[f"{k} (paper)"]:
            first = s[f"{k} (paper)"][0][0]
            for b, v in bm.items():
                s[names.get(b, b)] = [x for x in v if x[0] >= first]
        acct_charts += f'<div>{line_chart(s, f"Paper account: {k}")}</div>'
    cur = status.get("current") or {}
    cy = status.get("cycle") or {}
    pms = "".join(f'<details class="pm"><summary><b>{_e(p["family"])} v{p["version"]}</b> · pattern: {_e(p.get("pattern") or "none")} · '
                  f'patch: {_e(p.get("patch") or "none")} · survived: {_e({True: "yes", False: "no", None: "–"}[p.get("survived")])}'
                  f'</summary><pre>{_e(p["text"])}</pre></details>' for p in (status.get("postmortems") or [])[:5]) \
        or '<div class="empty">No post-mortems yet</div>'
    tr = (status.get("trials") or {})
    g = tr.get("global") or {}
    rows = "".join(_check_row(c) for c in tr.get("checks") or [])
    m = status.get("memory") or {}
    loop = m.get("loop") or {}
    try:                                  # the trading desk's view (tools/tradedesk, PLAYBOOK section 30)
        from tools.tradedesk import view as DV
        desk_css, desk = DV.CSS, DV.panel()
    except Exception as x:  # noqa: BLE001
        desk_css, desk = "", f'<div class="empty">Trading desk view unavailable ({_e(type(x).__name__)})</div>'
    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Research loop</title><style>
body{{margin:0;background:#020617;color:{INK};font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:20px}} h1{{font-size:20px;margin:0 0 4px}} .sub{{color:{MUTED};margin-bottom:16px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}}
.card{{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:14px;min-width:0}}
.card h2{{font-size:14px;margin:0 0 10px;color:{MUTED};text-transform:uppercase;letter-spacing:.06em}}
.kpi{{display:flex;gap:18px;flex-wrap:wrap}} .kpi div b{{display:block;font-size:22px}} .kpi div span{{color:{MUTED};font-size:12px}}
table{{width:100%;border-collapse:collapse;font-size:12px}} td,th{{padding:5px 6px;border-bottom:1px solid #1e293b;text-align:left}}
th{{color:{MUTED};font-weight:600}} .ok{{color:{GREEN}}} .bad{{color:{RED}}} .mut{{color:{MUTED}}} .empty{{color:{MUTED};padding:18px 0}}
pre{{white-space:pre-wrap;font-size:12px;color:#cbd5e1}} details.pm{{border-bottom:1px solid #1e293b;padding:6px 0}} summary{{cursor:pointer}}
.chip{{display:inline-block;color:#020617;font-size:11px;font-weight:700;border-radius:9px;padding:1px 7px;margin-right:2px}}
.agents td:first-child{{white-space:nowrap}} .wide{{grid-column:1/-1}} .table-wrap{{overflow-x:auto}}
{desk_css}
</style></head><body><main>
<h1>Research loop</h1><div class="sub">Updated {_e(status.get("generated") or "–")} · research only: the loop proposes, it never trades</div>
<div class="grid">
<div class="card"><h2>Agents</h2>{ring(status.get("agents") or [])}
<table class="agents">{"".join(f'<tr><td class="{"ok" if x["online"] else "bad"}">● {_e(x["name"])}</td><td>{_e(x["detail"])}</td></tr>' for x in status.get("agents") or [])}</table></div>
<div class="card"><h2>Now</h2><div class="kpi"><div><b>{_e(cur.get("experiment", "idle"))}</b><span>current experiment</span></div>
<div><b>{_e(cur.get("stage", "–"))}</b><span>stage</span></div><div><b>{_e(cur.get("next") or "queue empty")}</b><span>next up</span></div></div>
<h2 style="margin-top:16px">Last cycle</h2><div class="kpi">{"".join(f'<div><b>{_e(cy.get(k, 0))}</b><span>{k}</span></div>' for k in ("tested", "killed", "patched", "survivors", "errors"))}</div>
<h2 style="margin-top:16px">Experiment memory</h2><div class="kpi"><div><b>{sum(loop.values()) if loop else 0}</b><span>loop tested</span></div>
<div><b>{loop.get("dead", 0)}</b><span>dead</span></div><div><b>{loop.get("survivor", 0)}</b><span>alive (survivors)</span></div>
<div><b>0</b><span>promoted</span></div><div><b>{_e(m.get("rows", "–"))}</b><span>all registries</span></div></div></div>
<div class="card wide" id="risk-lock"><h2>Locked risk limits</h2>{_risk_lock_card()}</div>


<div class="card wide" id="trading-desk">{desk}</div>
<div class="card wide"><h2>Live paper P&amp;L against the benchmarks</h2><div class="grid">{acct_charts}</div></div>
<div class="card wide"><h2>Trial counts and overfitting checks</h2><div class="sub">Repository-wide trials {_e(g.get("total", "–"))}
({"complete" if g.get("complete") else "incomplete"}) · pass needs deflated Sharpe ≥ 0.95 at both counts</div><div class="table-wrap"><table>
<tr><th>idea</th><th>ver</th><th>verdict</th><th>family trials</th><th>DSR family</th><th>global trials</th><th>DSR global</th><th>PBO</th><th>surface</th><th>holdout Sharpe</th></tr>{rows}</table></div></div>
<div class="card wide" id="go-live"><h2>Go-live check (real-money readiness)</h2>{golive_panel()}</div>


{__import__("tools.risk.cards", fromlist=["panel"]).panel()}


{_trade_lessons()}
<div class="card wide" id="strategy-library"><h2>Strategy library</h2>{library_view(status.get("hunt") or {})}</div>
<div class="card wide" id="version-history"><h2>Version history</h2>{_version_history()}</div>


<div class="card wide" id="tail-risk"><h2>Tail-risk portfolio (proposal only)</h2>{_tail_risk_card()}</div>
<div class="card"><h2>Latest post-mortems</h2>{pms}</div>
<div class="card"><h2>Memory map</h2>{memory_svg(status.get("memory_map") or {})}<div class="sub">green survivor · red dead · grey other; lines = patch lineage</div></div>
{_overfit_card(status)}


{_foundations_card()}
</div></main></body></html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)
    return out


def _overfit_card(status: dict) -> str:
    """The "Overfitting check" panel (tools/loop/overfit.py), from the audit's own file."""
    from . import overfit
    return overfit.panel()
