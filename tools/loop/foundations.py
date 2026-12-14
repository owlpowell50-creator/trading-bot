"""Quant foundations for the research loop: error bars, autocorrelation, volatility drag, fat tails and Kelly for
every strategy the loop has tested, the long-term bot's live strategy (core@v1) and SPY. Research only; nothing here
trades, sizes an order or changes a verdict.

  python -m tools.loop foundations            rebuild state/loop/foundations.json, the note and the dashboard card
  python -m tools.loop foundations --show     print the table

What each strategy row is: the loop family's LATEST tested version, rebuilt exactly as the pipeline evaluated it (the
walk-forward stitched track, net of costs, 2007-07-02 to 2025-11-28, tools/loop/pipeline.py). core@v1 is the long-term
bot's own rule from bot/strategies.py with the settings bot.config reads (the risk-limits note), back-tested by
bot/backtest.py over the same days (settings read through bot.config). Cash = the cash ETF BIL on the same days. Nothing after 2025-11-28 is used.

Kelly is computed on these back-tests because no strategy has survived the evidence pipeline: the "surviving" set is
empty, and core@v1 (grandfathered, GRANT-0002) is the only rule live on paper. The numbers are a study, not a sizing.
"""
from __future__ import annotations

import html
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from tools.evidence import errorbars as EB, foundations as F, kelly as K

from . import data as D
from . import memory as M

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "loop" / "foundations.json"
NOTE = ROOT / "Research Loop" / "Quant Foundations.md"
INK, MUTED, GREEN, RED, AMBER, BLUE = "#e2e8f0", "#94a3b8", "#22c55e", "#ef4444", "#f59e0b", "#38bdf8"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def latest_versions(log_path: Path = M.LOG) -> Dict[str, dict]:
    out = {}
    for r in M.records(log_path, "experiment"):
        if r.get("status") == "skipped":
            continue
        out[r["family"]] = r
    from .strategies import all_ids
    mods = set(all_ids())
    # other research tools (pairs, stat arb, merger arb) file records in the loop log too; only loop modules re-run here
    return {f: r for f, r in out.items() if f.startswith("loop:") and f.split(":", 1)[1] in mods}


def loop_track(rec: dict) -> dict:
    """The walk-forward track the pipeline evaluated for this version (net of costs), with cash and SPY."""
    from . import backtest as B
    from . import pipeline as P
    sid = rec["family"].split(":", 1)[1]
    m = P.load(sid)
    T = P.build_tracks(m, rec.get("patches") or [])
    W = P.walk_forward(m, T)
    cash = B.D.returns(T["closes"][D.CASH])[1:]
    spy = B.D.returns(T["closes"][D.BENCHMARK])[1:]
    return {"dates": W["dates"], "r": W["returns"], "cash": cash, "spy": spy}


def core_track(end: str = D.LAST_USABLE) -> dict:
    """core@v1 as the long-term bot runs it (bot.config settings), on the loop's days, with BIL as cash."""
    from bot import backtest as BT, config as C, data as BD, strategies as ST
    cfg = C.load()
    strat = ST.by_name(cfg["strategy"], cfg["vol_cap"], cfg["max_single_asset"])
    res = BT.run(BD.build_series(), strat, start="2007-06-01", end=end, cost_bps=float(cfg["cost_bps"]),
                 band=float(cfg["no_trade_band"]))
    net = {b: e1 / e0 - 1 for b, e0, e1 in zip(res.dates[1:], res.equity, res.equity[1:]) if e0}
    px = D.prices([D.CASH, D.BENCHMARK], D.START, end)
    days = D.calendar(px)
    closes = D.aligned(px, days)
    cash = dict(zip(days[1:], D.returns(closes[D.CASH])[1:]))
    spy = dict(zip(days[1:], D.returns(closes[D.BENCHMARK])[1:]))
    dates = [d for d in days[1:] if d in net and d >= D.START]
    return {"dates": dates, "r": [net[d] for d in dates], "cash": [cash[d] for d in dates], "spy": [spy[d] for d in dates],
            "settings": {"strategy": cfg["strategy"], "vol_cap": cfg["vol_cap"], "max_single_asset": cfg["max_single_asset"],
                         "cost_bps": cfg["cost_bps"], "no_trade_band": cfg["no_trade_band"]}}


def row(name: str, kind: str, t: dict, *, draws: Optional[int] = None, sim_years: int = K.SIM_YEARS) -> dict:
    r, c = t["r"], t["cash"]
    eb = EB.summary(r, c, n=draws)
    k = K.analyse(r, c, name, draws=draws, sim_years=sim_years)
    tails = F.var_comparison(r)
    return {"name": name, "kind": kind, "first": t["dates"][0], "last": t["dates"][-1], "days": len(r),
            "error_bars": eb, "kelly": k, "tails": tails}


def build(only: Optional[List[str]] = None, draws: Optional[int] = None, sim_years: int = K.SIM_YEARS,
          log_path: Path = M.LOG) -> dict:
    rows = []
    core = core_track()
    rows.append(row("core@v1 (long-term bot, live on paper)", "live", core, draws=draws, sim_years=sim_years))
    spy = {"dates": core["dates"], "r": core["spy"], "cash": core["cash"]}
    rows.append(row("SPY (buy and hold)", "benchmark", spy, draws=draws, sim_years=sim_years))
    for fam, rec in sorted(latest_versions(log_path).items()):
        sid = fam.split(":", 1)[1]
        if only and sid not in only:
            continue
        t = loop_track(rec)
        x = row(f"{sid} v{rec['version']}", "loop", t, draws=draws, sim_years=sim_years)
        x.update(verdict=rec.get("verdict"), family=fam, version=rec["version"])
        rows.append(x)
    return {"generated": _now(), "window": [D.START, D.LAST_USABLE], "cash": D.CASH,
            "rule": "research only: error bars and Kelly are reported, never used to size an order; Kelly is capped at "
                    "the locked limits and any sizing change goes through the version gate and the owner's approval list",
            "surviving_strategies": [r["name"] for r in rows if r.get("verdict") == "pass"],
            "kelly_basis": "no strategy has survived the evidence pipeline; Kelly is computed on core@v1 (the only rule live "
                           "on paper, grandfathered) and, for study, on every tested loop back-test",
            "drag_lines": drag_lines(core), "rows": rows}


def drag_lines(t: dict) -> dict:
    """For the Performance view: growth of $1 at the AVERAGE daily return (what an average-of-returns promises) against
    what compounding actually gave, for core@v1 and SPY. The gap between the two lines is the volatility drag."""
    out = {}
    for key, r in (("core@v1", t["r"]), ("SPY", t["spy"])):
        m = F.mean(r)
        actual, avg, e = [], [], 1.0
        for i, (d, x) in enumerate(zip(t["dates"], r)):
            e *= 1 + x
            if i % 5 == 0 or i == len(r) - 1:
                actual.append((d, e))
                avg.append((d, (1 + m) ** (i + 1)))
        out[key] = {"actual": actual, "at_average": avg, "drag": F.volatility_drag(r)}
    return out


# ------------------------------------------------------------------------------------------------------------ views
def _e(x) -> str:
    return html.escape(str(x))


def _f(x, d=2) -> str:
    return "–" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.{d}f}"


def _pct0(x) -> str:
    return "–" if x is None else f"{x:.0%}"


def _p(x, d=1) -> str:
    return "–" if x is None else f"{x:+.{d}%}"


def forest_svg(rows: List[dict], key: str = "sharpe", title: str = "Sharpe over cash, 95% bootstrap interval") -> str:
    """One horizontal error bar per strategy; a bar that crosses zero could be luck."""
    items = [(r["name"], (r["error_bars"].get("bootstrap") or {}).get(key)) for r in rows]
    items = [(n, b) for n, b in items if b]
    if not items:
        return '<div class="empty">no error bars yet</div>'
    lo = min(min(b["lo"] for _, b in items), 0.0)
    hi = max(max(b["hi"] for _, b in items), 0.0)
    W, L, R, rowh = 640, 230, 20, 18
    H = 34 + rowh * len(items)
    X = lambda v: L + (W - L - R) * (v - lo) / ((hi - lo) or 1)  # noqa: E731
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{_e(title)}">',
           f'<text x="4" y="14" fill="{INK}" font-size="13" font-weight="600">{_e(title)}</text>',
           f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="22" y2="{H - 4}" stroke="{MUTED}" stroke-dasharray="3 3"/>',
           f'<text x="{X(0):.1f}" y="{H}" fill="{MUTED}" font-size="10" text-anchor="middle">0</text>']
    for i, (n, b) in enumerate(items):
        y = 30 + rowh * i
        col = MUTED if b["includes_zero"] else GREEN
        out.append(f'<g><title>{_e(n)}: {b["value"]:.2f} ({b["lo"]:.2f} to {b["hi"]:.2f})</title>'
                   f'<text x="{L - 6}" y="{y + 4}" fill="{INK}" font-size="11" text-anchor="end">{_e(n[:34])}</text>'
                   f'<line x1="{X(b["lo"]):.1f}" x2="{X(b["hi"]):.1f}" y1="{y}" y2="{y}" stroke="{col}" stroke-width="3"/>'
                   f'<circle cx="{X(b["value"]):.1f}" cy="{y}" r="4" fill="{INK}"/></g>')
    return "".join(out) + "</svg>"


def drag_svg(lines: dict) -> str:
    """Average return vs compound growth: two lines per track (log scale)."""
    ser = []
    for k, col in (("core@v1", BLUE), ("SPY", AMBER)):
        v = lines.get(k)
        if v:
            ser.append((f"{k} at its average return", v["at_average"], col, "4 3"))
            ser.append((f"{k} compounded (actual)", v["actual"], col, ""))
    if not ser:
        return '<div class="empty">no drag lines yet</div>'
    W, H, P = 640, 260, 46
    dates = [d for d, _ in ser[0][1]]
    ys = [math.log(y) for _, s, _, _ in ser for _, y in s]
    lo, hi = min(ys), max(ys)
    X = lambda i: P + (W - 2 * P) * i / max(1, len(dates) - 1)  # noqa: E731
    Y = lambda y: H - P - (H - 2 * P) * (math.log(y) - lo) / ((hi - lo) or 1)  # noqa: E731
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="volatility drag">',
           f'<text x="4" y="14" fill="{INK}" font-size="13" font-weight="600">Volatility drag: $1 at the average daily return '
           f'(dashed) vs compounded (solid)</text>',
           f'<text x="{P}" y="{H - 10}" fill="{MUTED}" font-size="11">{dates[0]}</text>',
           f'<text x="{W - P}" y="{H - 10}" fill="{MUTED}" font-size="11" text-anchor="end">{dates[-1]}</text>']
    for j, (name, s, col, dash) in enumerate(ser):
        out.append(f'<polyline fill="none" stroke="{col}" stroke-width="{1.4 if dash else 2.2}" '
                   f'{f"stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""} points="'
                   + " ".join(f"{X(i):.1f},{Y(y):.1f}" for i, (_, y) in enumerate(s)) + '"/>')
        out.append(f'<text x="{P + 4}" y="{34 + 14 * j}" fill="{col}" font-size="11">{_e(name)} x{s[-1][1]:.2f}</text>')
    return "".join(out) + "</svg>"


def card(data: Optional[dict] = None) -> str:
    """The dashboard card (id quant-foundations)."""
    data = data if data is not None else load()
    if not data:
        return ('<div class="card wide" id="quant-foundations"><h2>Error bars, autocorrelation, drag and Kelly</h2>'
                '<div class="empty">not built yet: python -m tools.loop foundations</div></div>')
    rows = data["rows"]
    body = ""
    for r in rows:
        eb, k = r["error_bars"], r["kelly"]
        b = eb.get("bootstrap") or {}
        sh, cg = b.get("sharpe") or {}, b.get("cagr") or {}
        lo = eb.get("lo") or {}
        lb = eb.get("ljung_box") or {}
        dr = eb.get("volatility_drag") or {}
        q = (k.get("rows") or {}).get("quarter") or {}
        luck = "could be luck" if sh.get("includes_zero") else "clear of zero"
        body += (f'<tr><td>{_e(r["name"])}</td><td>{_f(sh.get("value"))} <span class="mut">({_f(sh.get("lo"))} to {_f(sh.get("hi"))})</span></td>'
                 f'<td class="{"mut" if sh.get("includes_zero") else "ok"}">{luck}</td>'
                 f'<td>{_p(cg.get("value"))} <span class="mut">({_p(cg.get("lo"))} to {_p(cg.get("hi"))})</span></td>'
                 f'<td>{_f(lb.get("p"), 3)}</td><td>{_f(lo.get("sharpe_lo"))}{" ◆" if eb.get("autocorrelated") else ""}</td>'
                 f'<td>{_p(dr.get("arithmetic_annual"))} / {_p(dr.get("geometric_annual"))}</td>'
                 f'<td>{_f(k.get("kelly"))} <span class="mut">({_f((k.get("kelly_ci") or {}).get("lo"))} to {_f((k.get("kelly_ci") or {}).get("hi"))})</span></td>'
                 f'<td>{_f((k.get("rows") or {}).get("half", {}).get("exposure"))} / {_f(q.get("exposure"))}</td>'
                 f'<td>{_f(k.get("recommended"))}</td></tr>')
    return (f'<div class="card wide" id="quant-foundations"><h2>Error bars, autocorrelation, drag and Kelly</h2>'
            f'<div class="sub">{_e(data["window"][0])} to {_e(data["window"][1])}, net of costs, over cash ({_e(data["cash"])}); '
            f'95% moving-block bootstrap (20-day blocks, seed 7). A Sharpe bar that crosses zero could be luck. '
            f'◆ = autocorrelated (Ljung-Box p &lt; 0.05): Lo\'s Sharpe is the one to read. {_e(data["kelly_basis"])}. '
            f'Kelly is a recommendation only, capped at the locked limits.</div>'
            f'<div class="grid"><div>{forest_svg(rows)}</div><div>{drag_svg(data.get("drag_lines") or {})}</div></div>'
            f'<div class="table-wrap"><table><tr><th>track</th><th>Sharpe (95% range)</th><th>luck?</th><th>CAGR (95% range)</th>'
            f'<th>Ljung-Box p</th><th>Lo Sharpe</th><th>avg / compound a year</th><th>Kelly exposure (95% range)</th>'
            f'<th>half / quarter Kelly</th><th>quarter Kelly within limits</th></tr>{body}</table></div></div>')


def note(data: dict) -> str:
    rows = data["rows"]
    lines = ["---", "categories:", '  - "[[Research]]"', "tags: [research-loop, quant-foundations]",
             f"generated: {data['generated']}", "---", "", "# Quant foundations: error bars, autocorrelation, drag and Kelly", "",
             "> [!info] Generated by `python -m tools.loop foundations` (do not edit by hand). Research only: nothing here "
             "trades or sizes an order.", "",
             f"Window {data['window'][0]} to {data['window'][1]}, daily returns net of costs, Sharpe over cash ({data['cash']}). "
             "Each strategy row is the loop family's latest tested version, rebuilt as the pipeline evaluated it.", "",
             "## Error bars", "",
             "| track | Sharpe | 95% range | could be luck? | CAGR | 95% range | Ljung-Box p | Lo Sharpe | variance ratio 21d |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        eb = r["error_bars"]
        b = eb.get("bootstrap") or {}
        sh, cg = b.get("sharpe") or {}, b.get("cagr") or {}
        vr = (eb.get("variance_ratio") or {}).get("21") or {}
        lines.append(f"| {r['name']} | {_f(sh.get('value'))} | {_f(sh.get('lo'))} to {_f(sh.get('hi'))} | "
                     f"{'yes' if sh.get('includes_zero') else 'no'} | {_p(cg.get('value'))} | {_p(cg.get('lo'))} to {_p(cg.get('hi'))} | "
                     f"{_f((eb.get('ljung_box') or {}).get('p'), 3)} | {_f((eb.get('lo') or {}).get('sharpe_lo'))}"
                     f"{' (autocorrelated)' if eb.get('autocorrelated') else ''} | {_f(vr.get('ratio'))} |")
    lines += ["", "## Volatility drag (book chapter 9)", "",
              "| track | average a year | compound a year | drag | sigma²/2 |", "|---|---|---|---|---|"]
    for r in rows:
        d = r["error_bars"].get("volatility_drag") or {}
        lines.append(f"| {r['name']} | {_p(d.get('arithmetic_annual'))} | {_p(d.get('geometric_annual'))} | "
                     f"{_p(d.get('drag'), 2)} | {_p(d.get('formula_drag'), 2)} |")
    lines += ["", "## Fat tails: normal VaR against historical VaR (chapters 16-17)", "",
              "| track | excess kurtosis | 99% VaR normal | 99% VaR historical | 99% ES normal | 99% ES historical | days beyond normal 99% VaR (expected) |",
              "|---|---|---|---|---|---|---|"]
    for r in rows:
        t = r["tails"]
        v = t["levels"]["99"]
        lines.append(f"| {r['name']} | {_f(t['excess_kurtosis'], 1)} | {v['normal_var']:.2%} | {v['historical_var']:.2%} | "
                     f"{v['normal_es']:.2%} | {v['historical_es']:.2%} | {v['days_beyond_normal_var']} ({v['expected_days_beyond']:.0f}) |")
    lines += ["", "## Kelly (chapter 14): recommendation only", "",
              f"> [!warning] {data['kelly_basis']}. Kelly can never raise a position above the locked limits "
              "(100% gross, long only); any sizing change goes through the version gate and the owner's approval list.", "",
              "| track | Kelly f* | 95% range | half | quarter | within limits | growth at quarter | chance ever down 8% at quarter |",
              "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        k = r["kelly"]
        if k.get("kelly") is None:
            lines.append(f"| {r['name']} | – | – | – | – | – | – | – |")
            continue
        q = k["rows"]["quarter"]
        ci = k.get("kelly_ci") or {}
        lines.append(f"| {r['name']} | {_f(k['kelly'])} | {_f(ci.get('lo'))} to {_f(ci.get('hi'))} | "
                     f"{_f(k['rows']['half']['exposure'])} | {_f(q['exposure'])} | {_f(k.get('recommended'))} | "
                     f"{_p(q.get('growth_at_capped'))} | {_pct0(q.get('chance_ever_down_8pct'))} |")
    lines += ["", "Related: [[A Sharpe ratio is measured over cash and read with its error bar]] · "
              "[[Learning/Quant Foundations/00 - Quant Foundations Index|Quant Foundations study library]] · "
              "[[Research Loop Dashboard]]", ""]
    return "\n".join(lines)


def load(path: Path = OUT) -> Optional[dict]:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def save(data: dict, path: Path = OUT, note_path: Path = NOTE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True, default=float))
    note_path.parent.mkdir(parents=True, exist_ok=True)
    note_path.write_text(note(data))


def show(data: Optional[dict] = None) -> str:
    data = data or load()
    if not data:
        return "not built yet: python -m tools.loop foundations"
    out = []
    for r in data["rows"]:
        b = (r["error_bars"].get("bootstrap") or {}).get("sharpe") or {}
        out.append(f"{r['name']:<42} Sharpe {_f(b.get('value'))} [{_f(b.get('lo'))}, {_f(b.get('hi'))}]  "
                   f"Kelly {_f(r['kelly'].get('kelly'))}  quarter-within-limits {_f(r['kelly'].get('recommended'))}")
    return "\n".join(out)
