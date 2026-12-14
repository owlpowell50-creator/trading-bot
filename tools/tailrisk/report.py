"""Outputs: state/tailrisk/latest.json (the run), the vault note "Research Loop/Tail-Risk Portfolio.md", a
self-contained HTML page with both efficient frontiers, and the card the research-loop dashboard embeds.
"""
from __future__ import annotations

import html
import json
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parents[2]
LATEST = ROOT / "state" / "tailrisk" / "latest.json"
NOTE = ROOT / "Research Loop" / "Tail-Risk Portfolio.md"
PAGE = ROOT / "Research Loop" / "Tail-Risk Portfolio.html"
SVG_CVAR = ROOT / "Research Loop" / "Tail-Risk Frontier CVaR.svg"
SVG_VOL = ROOT / "Research Loop" / "Tail-Risk Frontier Volatility.svg"
CVAR_C, MV_C, INK, MUTED, GRID = "#f97316", "#38bdf8", "#e2e8f0", "#94a3b8", "#1e293b"


def _e(x) -> str:
    return html.escape("–" if x is None else str(x))


def _p(x, d=1) -> str:
    return "–" if x is None else f"{x * 100:.{d}f}%"


def _f(x, d=2) -> str:
    return "–" if x is None else f"{x:.{d}f}"


# ------------------------------------------------------------------------------------------------------------ svg
def frontier_svg(front: dict, xkey: str, title: str, w: int = 520, h: int = 320) -> str:
    """Both frontiers on one chart: x = daily CVaR95 or annual volatility, y = annualised mean return."""
    series = [("min-CVaR frontier", CVAR_C, front.get("cvar") or []), ("mean-variance frontier", MV_C, front.get("mv") or [])]
    xs = [p[xkey] * (252 ** 0.5 if xkey == "vol" else 1) for _, _, pts in series for p in pts]
    ys = [p["mean"] * 252 for _, _, pts in series for p in pts]
    if not xs:
        return '<div class="empty">No frontier yet</div>'
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    padx, pady = (x1 - x0) * 0.06 or 0.001, (y1 - y0) * 0.08 or 0.001
    x0, x1, y0, y1 = x0 - padx, x1 + padx, y0 - pady, y1 + pady
    L, R, T, B = 58, 30, 30, 44
    X = lambda v: L + (v - x0) / (x1 - x0) * (w - L - R)  # noqa: E731
    Y = lambda v: h - B - (v - y0) / (y1 - y0) * (h - T - B)  # noqa: E731
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{_e(title)}" '
           f'style="max-width:{w}px;font:11px -apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
           f'<text x="{L}" y="16" fill="{INK}" font-size="13" font-weight="600">{_e(title)}</text>']
    for k in range(5):
        yv = y0 + (y1 - y0) * k / 4
        xv = x0 + (x1 - x0) * k / 4
        out.append(f'<line x1="{L}" x2="{w - R}" y1="{Y(yv):.1f}" y2="{Y(yv):.1f}" stroke="{GRID}"/>'
                   f'<text x="{L - 6}" y="{Y(yv) + 4:.1f}" fill="{MUTED}" text-anchor="end">{yv * 100:.1f}%</text>'
                   f'<text x="{X(xv):.1f}" y="{h - B + 16}" fill="{MUTED}" text-anchor="middle">{xv * 100:.2f}%</text>')
    xl = "worst-5%-day loss (daily CVaR95)" if xkey == "cvar" else "annual volatility"
    out.append(f'<text x="{(L + w - R) / 2}" y="{h - 8}" fill="{MUTED}" text-anchor="middle">{xl}</text>'
               f'<text transform="translate(13 {(T + h - B) / 2}) rotate(-90)" fill="{MUTED}" text-anchor="middle">'
               f'mean return a year</text>')
    style = {0: 'stroke-width="5" stroke-opacity="0.55"', 1: 'stroke-width="1.6" stroke-dasharray="5 3"'}
    for i, (name, col, pts) in enumerate(series):
        P = [(X(p[xkey] * (252 ** 0.5 if xkey == "vol" else 1)), Y(p["mean"] * 252)) for p in pts]
        out.append(f'<polyline fill="none" stroke="{col}" {style[i]} points="'
                   + " ".join(f"{a:.1f},{b:.1f}" for a, b in P) + '"/>')
        out += [f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{3.2 if i == 0 else 2}" fill="{col}"/>' for a, b in P]
        ly = h - B - 42 + i * 16
        out.append(f'<line x1="{w - R - 190}" x2="{w - R - 172}" y1="{ly - 4}" y2="{ly - 4}" stroke="{col}" {style[i]}/>'
                   f'<text x="{w - R - 166}" y="{ly}" fill="{INK}">{_e(name)}</text>')
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------------------------------------------------- table
ROWS = ("min-CVaR", "min-variance", "min-CVaR @ EW return", "mean-variance @ EW return", "equal weight",
        "60/40 SPY/IEF", "SPY")


def oos_table(res: dict, seg: str = "pooled", universe: str = "main") -> str:
    u = (res.get("universes") or {}).get(universe) or {}
    head = "<tr><th>portfolio</th><th>return/yr</th><th>volatility</th><th>VaR95 (day)</th><th>CVaR95 (day)</th>" \
           "<th>max drawdown</th><th>Sharpe</th><th>turnover/yr</th></tr>"
    rows = ""
    for k in ROWS:
        p = (u.get("policies") or {}).get(k)
        if not p:
            continue
        s = (p.get("segments") or {}).get(seg) or {}
        rows += (f"<tr><td>{_e(k)}</td><td>{_p(s.get('cagr'))}</td><td>{_p(s.get('vol'))}</td><td>{_p(s.get('var95'), 2)}</td>"
                 f"<td>{_p(s.get('cvar95'), 2)}</td><td>{_p(s.get('max_dd'))}</td><td>{_f(s.get('sharpe'))}</td>"
                 f"<td>{_f(p.get('turnover_per_year'))}</td></tr>")
    return f'<div class="table-wrap"><table>{head}{rows}</table></div>'


def card_html(res: Optional[dict] = None) -> str:
    """The dashboard card (id tail-risk). A missing run shows a short message, never an error."""
    if res is None:
        try:
            res = json.loads(LATEST.read_text())
        except (OSError, ValueError):
            return '<div class="empty">No tail-risk run yet: python -m tools.tailrisk run</div>'
    pr = res.get("proposal") or {}
    ps = pr.get("path") or {}
    bs = (res.get("comparison") or {}).get("min_risk") or {}
    w = "".join(f"<tr><td>{_e(pol)}</td><td>{_e(', '.join(f'{k} {v:.0%}' for k, v in sorted(ws.items(), key=lambda x: -x[1]) if v >= 0.005))}</td></tr>"
                for pol, ws in sorted((pr.get("weights") or {}).items(), key=lambda x: ROWS.index(x[0]) if x[0] in ROWS else 99))
    return (f'<div class="sub">PROPOSAL ONLY · {_e(ps.get("why"))} · out of sample {_e(res.get("oos_first"))} to '
            f'{_e(res.get("oos_last"))} (development, validation, holdout pooled; replay shown apart)</div>'
            f'<div class="grid"><div>{frontier_svg(res.get("frontier") or {}, "cvar", "Frontiers in CVaR space (2007-2020, in sample)")}</div>'
            f'<div>{frontier_svg(res.get("frontier") or {}, "vol", "Frontiers in volatility space (2007-2020, in sample)")}</div></div>'
            f'<div class="sub">Thick orange = min-CVaR frontier, dashed blue = mean-variance frontier; where they lie on top of each other the two risk measures pick nearly the same portfolios. Below: out of sample.</div>'
            f'{oos_table(res)}'
            f'<div class="sub">CVaR95 gap min-CVaR minus min-variance: {_p(bs.get("gap"), 3)} a day '
            f'(95% interval {_p((bs.get("ci95") or [None])[0], 3)} to {_p((bs.get("ci95") or [None, None])[1], 3)})</div>'
            f'<h2 style="margin-top:12px">Proposed weights at {_e(pr.get("as_of"))}</h2><table>{w}</table>')


def page(res: dict) -> str:
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tail-risk portfolio</title><style>
body{{margin:0;background:#020617;color:{INK};font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:20px}} h1{{font-size:20px;margin:0 0 4px}} .sub{{color:{MUTED};margin:8px 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}}
.card{{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:14px;min-width:0}}
h2{{font-size:14px;margin:0 0 10px;color:{MUTED};text-transform:uppercase;letter-spacing:.06em}}
table{{width:100%;border-collapse:collapse;font-size:12px}} td,th{{padding:5px 6px;border-bottom:1px solid #1e293b;text-align:left}}
th{{color:{MUTED};font-weight:600}} .empty{{color:{MUTED}}} .table-wrap{{overflow-x:auto}}
</style></head><body><main><h1>Tail-risk portfolio construction</h1>
<div class="sub">Generated {_e(res.get("generated"))} · protocol {_e(res.get("protocol"))} · research only: a proposal, never a live change</div>
<div class="card">{card_html(res)}</div></main></body></html>
"""


# ----------------------------------------------------------------------------------------------------------- note
def note(res: dict) -> str:
    u = res["universes"]["main"]
    pol = u["policies"]
    c = res["comparison"]

    def row(k, seg):
        s = (pol.get(k) or {}).get("segments", {}).get(seg) or {}
        return (f"| {k} | {_p(s.get('cagr'))} | {_p(s.get('vol'))} | {_p(s.get('var95'), 2)} | {_p(s.get('cvar95'), 2)} | "
                f"{_p(s.get('max_dd'))} | {_f(s.get('sharpe'))} | {_f((pol.get(k) or {}).get('turnover_per_year'))} |")

    def tab(seg, policies=ROWS, uni=None):
        P = (uni or u)["policies"]
        lines = ["| Portfolio | Return/yr | Volatility | VaR95 day | CVaR95 day | Max drawdown | Sharpe | Turnover/yr (whole run) |",
                 "|---|---|---|---|---|---|---|---|"]
        for k in policies:
            if k in P:
                s = P[k]["segments"].get(seg) or {}
                lines.append(f"| {k} | {_p(s.get('cagr'))} | {_p(s.get('vol'))} | {_p(s.get('var95'), 2)} | "
                             f"{_p(s.get('cvar95'), 2)} | {_p(s.get('max_dd'))} | {_f(s.get('sharpe'))} | "
                             f"{_f(P[k].get('turnover_per_year'))} |")
        return "\n".join(lines)

    segs = res["segments"]
    seg_txt = "\n\n".join(f"**{name}** ({segs[name]['first']} to {segs[name]['last']})\n\n{tab(name)}"
                          for name in ("development", "validation", "holdout", "replay") if segs.get(name))
    pr = res["proposal"]
    wlines = "\n".join(f"- {k}: " + ", ".join(f"{s} {v:.0%}" for s, v in sorted(ws.items(), key=lambda x: -x[1]) if v >= 0.005)
                       for k, ws in sorted(pr["weights"].items(), key=lambda x: ROWS.index(x[0]) if x[0] in ROWS else 99))
    mr, mt = c["min_risk"], c["matched_return"]
    v = res["universes"].get("variant")
    var_txt = tab("pooled", ("min-CVaR", "min-variance", "min-CVaR @ EW return", "mean-variance @ EW return",
                             "equal weight"), v) if v else "_not run_"
    flags = "\n".join(f"- {f}" for f in res["flags"]) or "- none"
    return f"""---
categories:
  - "[[Research]]"
type: research-note
updated: {res['generated'][:10]}
protocol: {res['protocol']}
status: proposal-only
tags:
  - tail-risk
  - portfolio
  - research-loop
---

# Tail-Risk Portfolio

> [!warning] Proposal only
> Nothing here changes a live allocation. {pr['path']['why']}. A change needs a strategy version through the version gate, Claude 3's and the Auditor's review, and the owner's approval on the approval list.

Minimum-CVaR weights (Rockafellar-Uryasev linear programme, CVXPY) against mean-variance, on the research loop's multi-asset ETFs ({", ".join(res["universe_main"])}), long only, fully invested, no ETF above {res["limits"]["cap"]:.0%} (the locked limit from `bot/risk_lock.py`). Every month-end each rule sees only the past {res["lookback"]} trading days and is judged on the month after, with {res["cost_bps"]:.0f} bp per unit of turnover. Measures: {res["measures_source"]}. Protocol {res['protocol']} (sha256 `{res['protocol_sha256'][:16]}`) was registered in `state/tailrisk/log.jsonl` before the run; holdout look: {res['holdout_look']['id']} ({'the formal one' if res['holdout_look']['formal'] else 'a repeat: ' + str(res['holdout_look']['earlier_looks']) + ' earlier'}).

## What was included, and what was not

- **Assets:** the seven multi-asset ETFs every loop strategy can hold since 2007 (QQQ left out: its file stops on 2026-11-11; BIL, the cash ETF, is the Sharpe hurdle, not an asset, so the minimum-risk portfolios are not simply 80% cash).
- **Strategies:** none survive the evidence pipeline (the overfitting audit, PR 68, reads all 18 tested families as noise), so there is no surviving strategy to allocate to. The rejected ones are left out: their parameters were chosen on 2007-2020, so walk-forward weights on their tracks would be look-ahead. `core@v1`, the long-term bot's grandfathered rule, is run as a sleeve in a separate variant for information only (its rule was also picked with hindsight, and its look-through ETF weights are not checked against the 80% cap).

## Result (out of sample, {res['oos_first']} to {res['oos_last']}, development + validation + holdout pooled)

{tab("pooled")}

- **Minimum-risk pair:** min-CVaR minus min-variance CVaR95 = {_p(mr['gap'], 3)} a day, 95% interval {_p(mr['ci95'][0], 3)} to {_p(mr['ci95'][1], 3)} (block bootstrap; {mr['share_below_zero']:.0%} of draws below zero).
- **Matched-return pair:** {_p(mt['gap'], 3)} a day, 95% interval {_p(mt['ci95'][0], 3)} to {_p(mt['ci95'][1], 3)} ({mt['share_below_zero']:.0%} below zero).
- **Verdict:** {res['verdict']}

## By window

{seg_txt}

## Variant with the core@v1 sleeve (information only, pooled)

{var_txt}

## Efficient frontiers ({res['frontier_window']}, in sample, descriptive)

![[Tail-Risk Frontier CVaR.svg]]

![[Tail-Risk Frontier Volatility.svg]]

The same charts are on the HTML page ([[Tail-Risk Portfolio.html]]) and on the research-loop dashboard (card *Tail-risk portfolio*). Each min-CVaR point is at least as good as the mean-variance point of the same return on CVaR, and the reverse on volatility, by construction; the gap between the curves is how much the two risk measures disagree on these assets.

## Proposed weights (rule applied at {pr['as_of']}, the latest month-end)

{wlines}

Limit check (`bot.risk_lock.clip_weights`): {"inside the limits" if not pr['limit_problems'] else "; ".join(pr['limit_problems'])}.

## Flags

{flags}

## How to rerun

`python -m tools.tailrisk run` (needs `pip install cvxpy`), `python -m tools.tailrisk status`, `python -m tools.tailrisk verify`. PLAYBOOK section *Tail-risk portfolio construction*.

Related: [[00 - Research Loop]] · [[Risk Scorecard]] · [[02 - Risk Limits]]
"""


def write(res: dict) -> List[Path]:
    LATEST.parent.mkdir(parents=True, exist_ok=True)
    LATEST.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    NOTE.parent.mkdir(parents=True, exist_ok=True)
    NOTE.write_text(note(res))
    PAGE.write_text(page(res))
    bg = '<rect width="100%" height="100%" fill="#020617"/>'
    for path, key, title in ((SVG_CVAR, "cvar", "Frontiers in CVaR space"), (SVG_VOL, "vol", "Frontiers in volatility space")):
        svg = frontier_svg(res.get("frontier") or {}, key, f"{title} ({res.get('frontier_window')}, in sample)")
        path.write_text(svg.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ', 1).replace(">", ">" + bg, 1) + "\n")
    return [LATEST, NOTE, PAGE, SVG_CVAR, SVG_VOL]
