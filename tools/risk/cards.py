"""Views of the risk scorecard (state/risk/scorecard.json). Views only: they read the scorecard, compute nothing new,
and show a dash or a short message where a value is missing, never an error or 0.00%.

  card_md(entity)        the "Risk" card (an Obsidian callout) for one strategy, bot or the portfolio
  card_for_strategy(s, v)  the card for a strategy page in Company/Learning/Strategies (bot.learn.report calls it)
  note(sc)               "Research Loop/Risk Scorecard.md": the portfolio table and every card
  panel(sc)              the HTML card for the loop dashboard (the Performance tab's view): the table, the flags,
                         and the rolling 60-day volatility and rolling beta lines
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Dict, List, Optional

from . import scorecard as S

NOTE = S.ROOT / "Research Loop" / "Risk Scorecard.md"
LABEL = {"inside": "inside", "outside": "OUTSIDE", "beyond extremes": "BEYOND BACKTEST EXTREMES", "not judged": "not judged"}
MEASURE = {"beta": "Beta vs SPY", "cvar95": "CVaR 95% (1 day)", "drawdown": "Max drawdown"}
# strategy-page name -> scorecard entity (a page with no entry gets a card that says so)
PAGE_ENTITY = {("core", "v1"): "bot:long-term", ("orb", "v0"): "strategy:orb-v0"}


def _p(x, d=1, signed=False) -> str:
    if x is None:
        return "–"
    if round(x * 100, d) == 0:
        x = 0.0
    return f"{x:+.{d}%}" if signed else f"{x:.{d}%}"


def _n(x, d=2) -> str:
    if x is None:
        return "–"
    return f"{0.0 if round(x, d) == 0 else x:.{d}f}"


def _flag_text(f: dict) -> str:
    st = f["status"]
    if st == "not judged":
        return f"not judged ({f.get('why') or 'no range'})"
    fmt = _n if f["measure"] == "beta" else _p
    band = f"{fmt(f['band'][0])} to {fmt(f['band'][1])}" if f.get("band") else "–"
    ext = f"{fmt(f['extremes'][0])} to {fmt(f['extremes'][1])}" if f.get("extremes") else "–"
    s = f"**{LABEL[st]}**" if st != "inside" else "inside"
    if f.get("direction"):
        s += f" ({f['direction']})"
    s += f": {fmt(f['current'])} over the latest {f['window_days']} days; backtest band {band}, extremes {ext}"
    if f.get("low_confidence"):
        s += " · low confidence (under 60 days)"
    return s


def _measure_rows(m: Optional[dict]) -> List[str]:
    if not m:
        return ["| – | – |"]
    v, var, cv, dd, b = m["volatility"], m["var"], m["cvar"], m["drawdown"], m["beta"]
    rows = [
        f"| Period | {m['from']} to {m['to']} ({m['days']} days){' · low confidence' if m.get('low_confidence') else ''} |",
        f"| Volatility (log returns) | {_p(v['daily'], 2)} a day · {_p(v['annual'])} a year |",
        f"| Rolling 60-day volatility, latest | {_p(m['rolling_vol_60'][-1][1]) if m['rolling_vol_60'] else '– (under 60 days)'} |",
    ]
    for c in ("95", "99"):
        rows.append(f"| VaR {c}% (historical · parametric · Monte Carlo) | {_p(var[c]['historical'], 2)} · "
                    f"{_p(var[c]['parametric'], 2)} · {_p(var[c]['monte_carlo'], 2)} |")
    for c in ("95", "99"):
        rows.append(f"| CVaR {c}% (historical · parametric · Monte Carlo) | {_p(cv[c]['historical'], 2)} · "
                    f"{_p(cv[c]['parametric'], 2)} · {_p(cv[c]['monte_carlo'], 2)} |")
    rec = (f"recovered {dd['recovered']} after {dd['recovery_days']} trading days" if dd.get("recovered")
           else ("not recovered" if dd.get("max") else "no drawdown"))
    rows += [
        f"| Max drawdown | {_p(dd.get('max'))}" + (f" (peak {dd['peak']}, low {dd['low']}, {rec})" if dd.get("max") else "") + " |",
        f"| Current drawdown | {_p(dd.get('current'))}" + (f" ({dd['days_under']} days below the peak at {dd['current_peak']})" if dd.get("current") else "") + " |",
        f"| Beta vs SPY · alpha a year (t) | {_n(b.get('beta'))} · {_p(b.get('alpha_annual'), 1, True)} ({_n(b.get('alpha_t'), 1)}) · R² {_n(b.get('r2'))} |",
        f"| Rolling 126-day beta, latest | {_n(m['rolling_beta_126'][-1][1]) if m['rolling_beta_126'] else '– (under 126 days)'} |",
    ]
    return rows


def card_md(e: Optional[dict], title: str = "Risk") -> List[str]:
    """One Obsidian callout: flags first, then the measures for the current period and the backtest."""
    if not e:
        return [f"> [!note]- {title}", "> No daily return track for this yet, so there is no risk card. "
                "Measurement only (`python -m tools.risk run`).", ""]
    kind = {"outside range": "warning", "inside range": "success", "not judged": "note"}[e["flag"]]
    L = [f"> [!{kind}] {title}: {e['flag']}"]
    L += [f"> - {MEASURE[f['measure']]}: {_flag_text(f)}" for f in e["flags"]]
    L += [">", f"> | {e['current_label']} | |", "> |---|---|"] + ["> " + r for r in _measure_rows(e.get("current"))]
    if e.get("backtest"):
        L += [">", f"> | {e['backtest_label']} | |", "> |---|---|"] + ["> " + r for r in _measure_rows(e["backtest"])]
    for k in ("note", "payouts_note"):
        if (e.get("meta") or {}).get(k):
            L += [">", f"> {e['meta'][k]}"]
    L += [">", "> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.", ""]
    return L


def _by_id(sc: Optional[dict]) -> Dict[str, dict]:
    return {e["id"]: e for e in (sc or {}).get("entities", [])}


def card_for_strategy(strategy: str, version: str, sc: Optional[dict] = None) -> List[str]:
    sc = sc if sc is not None else S.load()
    eid = PAGE_ENTITY.get((strategy, version))
    e = _by_id(sc).get(eid) if eid else None
    return ["## Risk", ""] + card_md(e, "Risk" + (f" ({e['name']})" if e else ""))


def _row(e: dict) -> str:
    c = e.get("current") or {}
    v = (c.get("volatility") or {}).get("annual")
    var = ((c.get("var") or {}).get("95") or {}).get("historical")
    cv = ((c.get("cvar") or {}).get("95") or {}).get("historical")
    dd = c.get("drawdown") or {}
    b = (c.get("beta") or {}).get("beta")
    fl = {f["measure"]: f["status"] for f in e["flags"]}
    short = lambda s: {"inside": "ok", "outside": "OUT", "beyond extremes": "OUT!", "not judged": "–"}[s]  # noqa: E731
    return (f"| {e['name']} | {e['kind']} | {c.get('days', '–')} | {_p(v)} | {_p(var, 2)} | {_p(cv, 2)} | "
            f"{_p(dd.get('max'))} | {_p(dd.get('current'))} | {_n(b)} | "
            f"{short(fl['beta'])} / {short(fl['cvar95'])} / {short(fl['drawdown'])} | **{e['flag']}** |")


def note(sc: dict) -> str:
    ents = sc.get("entities", [])
    lim = sc.get("limits") or {}
    L = ["---", "categories:", '  - "[[Research]]"', '  - "[[Bot docs]]"', "type: risk-scorecard",
         f"updated: {sc['generated'][:10]}", "tags:", "  - risk", "  - research-loop",
         "generated: tools/risk (python -m tools.risk run; never edit by hand)", "---", "",
         "# Risk Scorecard", "",
         f"> [!info] Measurement only. Generated {sc['generated']} from `state/risk/scorecard.json`; market data through "
         f"{sc.get('market_through') or '–'}. It never changes a limit and never trades.", "",
         "Five measures for every strategy, both paper bots and the two accounts together: volatility of log returns "
         "(daily and ×√252, with a rolling 60-day line), one-day VaR at 95% and 99% three ways (historical, parametric "
         "normal, Monte Carlo Student-t), CVaR beyond each VaR, max drawdown with its dates, recovery and the current "
         "drawdown, and beta against SPY from R = α + βRm + ε with a rolling 126-day beta.", "",
         "## Portfolio table", "",
         "Current period: the live paper record for the bots and the accounts, the replay since Dec 2025 for the loop "
         "strategies. Flags = beta / CVaR / drawdown against the backtest range (ok inside, OUT outside the 5th-95th "
         "percentile band, OUT! beyond anything the backtest saw, – not judged).", "",
         "| Name | Kind | Days | Vol a year | VaR 95% | CVaR 95% | Max DD | Current DD | Beta | Flags | Result |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    L += [_row(e) for e in ents]
    c = sc.get("counts") or {}
    L += ["", f"{c.get('outside', 0)} outside their backtest range, {c.get('inside', 0)} inside, "
          f"{c.get('not_judged', 0)} not judged.", "",
          f"Locked limits for reference (read-only, `bot/risk_lock.py`): day trader max drawdown "
          f"{_p(lim.get('day_trader_max_drawdown'), 0)}, daily loss {_p(lim.get('day_trader_max_daily_loss'), 0)}; long-term "
          f"halt at {_p(lim.get('long_term_drawdown_halt'), 0)} drawdown. This scorecard does not apply or change them.", "",
          "## How the flags work", "",
          f"For beta, CVaR 95% and drawdown, the current value is measured on the latest {S.BETA_WINDOW} days (beta) or "
          f"{S.TAIL_WINDOW} days (CVaR, drawdown), or on the whole live record when it is shorter, never under "
          f"{S.MIN_JUDGE} days. The backtest range is the same measure on every window of the same length in the backtest "
          f"(stepped every {S.STEP} days): the band is its 5th to 95th percentile and the extremes its minimum and maximum. "
          "Same-length windows keep a short live record honest: 15 live days are compared with 15-day backtest windows, "
          f"which are noisier. Under {S.LOW_CONF} days a flag says low confidence. Higher beta, CVaR or drawdown means more "
          "risk; a value below the band is flagged too, because a strategy that stops moving like its backtest has changed.", "",
          "> [!warning] Read with care",
          "> - The bots' live records are a few weeks long, so their flags are low confidence.",
          "> - The day trader has been in no-trade mode since 4 Dec 2026; its reference is a one-year replay of the ORB "
          "rules (`state/yearsim`), not a backtest of what the account does now.",
          "> - The loop strategies' current period is the Dec 2025 onward replay the owner allowed for learning only "
          "(9 Dec 2026). Nothing here selects or changes a rule.", ""]
    if sc.get("errors"):
        L += ["## Errors", ""] + [f"- {x['id']}: {x['error']}" for x in sc["errors"]] + [""]
    L += ["## Cards", ""]
    for e in ents:
        L += [f"### {e['name']}", ""] + card_md(e)
    L += ["Related: [[00 - Research Loop]] · [[02 - Risk Limits]] · [[Strategy Library]] · "
          "[[A short live record must be compared with backtest windows of the same length]]", ""]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------ HTML panel
INK, MUTED, GRID, LINE, BANDC = "#e2e8f0", "#94a3b8", "#334155", "#38bdf8", "#1e293b"
STATUS = {"inside range": ("#22c55e", "✓"), "outside range": ("#f59e0b", "▲"), "not judged": ("#94a3b8", "–")}


def _e(x) -> str:
    return html.escape(str(x))


def spark(pts: List[list], band: Optional[List[float]], title: str, fmt) -> str:
    """One series, its latest value labelled; the backtest band (if any) shaded behind it."""
    if not pts or len(pts) < 2:
        return f'<div class="empty">{_e(title)}: not enough days yet</div>'
    W, H, P = 300, 92, 6
    ys = [y for _, y in pts] + (list(band) if band else [])
    lo, hi = min(ys), max(ys)
    hi = hi if hi > lo else lo + 1e-6
    X = lambda i: P + (W - 2 * P - 46) * i / (len(pts) - 1)  # noqa: E731
    Y = lambda y: H - 18 - (H - 34) * (y - lo) / (hi - lo)  # noqa: E731
    o = [f'<svg viewBox="0 0 {W} {H}" width="100%" style="max-width:{W}px;display:block" role="img" aria-label="{_e(title)}"><title>{_e(title)}</title>']
    if band:
        y1, y0 = Y(band[1]), Y(band[0])
        o.append(f'<rect x="{P}" y="{y1:.1f}" width="{W - 2 * P - 46}" height="{max(1.0, y0 - y1):.1f}" fill="{BANDC}"/>')
    o.append(f'<text x="{P}" y="11" fill="{MUTED}" font-size="11">{_e(title)}</text>')
    o.append(f'<polyline fill="none" stroke="{LINE}" stroke-width="2" stroke-linejoin="round" points="'
             + " ".join(f"{X(i):.1f},{Y(y):.1f}" for i, (_, y) in enumerate(pts)) + '"/>')
    lx, ly = X(len(pts) - 1), Y(pts[-1][1])
    o.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="4" fill="{LINE}" stroke="#0f172a" stroke-width="2"><title>{_e(pts[-1][0])}: {_e(fmt(pts[-1][1]))}</title></circle>')
    o.append(f'<text x="{lx + 8:.1f}" y="{ly + 4:.1f}" fill="{INK}" font-size="12">{_e(fmt(pts[-1][1]))}</text>')
    o.append(f'<text x="{P}" y="{H - 3}" fill="{MUTED}" font-size="10">{_e(pts[0][0])}</text>'
             f'<text x="{W - 52}" y="{H - 3}" fill="{MUTED}" font-size="10" text-anchor="end">{_e(pts[-1][0])}</text>')
    return "".join(o) + "</svg>"


def panel(sc: Optional[dict] = None) -> str:
    """The dashboard card: the portfolio table with flags, then per entity the rolling lines (click to open)."""
    sc = sc if sc is not None else S.load()
    if not sc or not sc.get("entities"):
        return ('<div class="card wide" id="risk-scorecard"><h2>Risk scorecard</h2><div class="empty">No scorecard yet '
                '(python -m tools.risk run)</div></div>')
    rows, det = "", ""
    for e in sc["entities"]:
        c = e.get("current") or {}
        col, ic = STATUS[e["flag"]]
        dd = c.get("drawdown") or {}
        fl = " · ".join(f"{MEASURE[f['measure']].split(' (')[0]}: {LABEL[f['status']].lower()}"
                        + (f" ({f['direction']})" if f.get("direction") else "") for f in e["flags"])
        rows += (f'<tr><td>{_e(e["name"])}</td><td>{_e(e["kind"])}</td><td>{_e(c.get("days", "–"))}</td>'
                 f'<td>{_p((c.get("volatility") or {}).get("annual"))}</td>'
                 f'<td>{_p(((c.get("var") or {}).get("95") or {}).get("historical"), 2)}</td>'
                 f'<td>{_p(((c.get("cvar") or {}).get("95") or {}).get("historical"), 2)}</td>'
                 f'<td>{_p(dd.get("max"))}</td><td>{_p(dd.get("current"))}</td>'
                 f'<td>{_n((c.get("beta") or {}).get("beta"))}</td>'
                 f'<td title="{_e(fl)}"><span style="color:{col}">{ic}</span> {_e(e["flag"])}</td></tr>')
        bf = {f["measure"]: f for f in e["flags"]}
        det += (f'<details class="pm"><summary><b>{_e(e["name"])}</b> · <span style="color:{col}">{ic}</span> {_e(e["flag"])} · {_e(fl)}</summary>'
                f'<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,320px))">'
                f'<div>{spark(c.get("rolling_vol_60") or [], None, "Rolling 60-day volatility, a year", lambda v: f"{v:.1%}")}</div>'
                f'<div>{spark(c.get("rolling_beta_126") or [], bf["beta"].get("band"), "Rolling 126-day beta" + (" (shaded: backtest 5-95%)" if bf["beta"].get("band") else ""), lambda v: f"{v:.2f}")}</div>'
                + (f'<div>{spark((e.get("backtest") or {}).get("rolling_beta_126") or [], None, "Rolling 126-day beta, " + ("backtest" if e["kind"] == "strategy" or e["id"] == "bot:long-term" else "reference"), lambda v: f"{v:.2f}")}</div>' if e.get("backtest") else "")
                + "</div></details>")
    cnt = sc.get("counts") or {}
    return (f'<div class="card wide" id="risk-scorecard"><h2>Risk scorecard</h2><div class="sub">Generated {_e(sc["generated"])} · '
            f'{cnt.get("outside", 0)} outside their backtest range, {cnt.get("inside", 0)} inside, {cnt.get("not_judged", 0)} not judged · '
            f'measurement only: never changes a limit, never trades</div><div class="table-wrap"><table>'
            f'<tr><th>name</th><th>kind</th><th>days</th><th>vol a year</th><th>VaR 95%</th><th>CVaR 95%</th><th>max DD</th>'
            f'<th>current DD</th><th>beta</th><th>vs backtest range</th></tr>{rows}</table></div>'
            f'<div class="sub" style="margin-top:8px">Current period: live paper record (bots, accounts) or the Dec 2025 onward replay '
            f'(loop strategies). VaR and CVaR are one-day historical losses; the three-way figures are in the cards.</div>{det}</div>')


def write_note(sc: dict, path: Path = NOTE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(note(sc), encoding="utf-8")
    return path
