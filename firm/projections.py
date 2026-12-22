"""Projections page (owner's request 10 Dec 2026): where each live paper book could be at the quarter end and in a year.

Rewritten by every `python -m firm daily` run from real records, so it stays current:
- theme baskets: state/firm/themes_live.json (daily account and basket values) and their backtests in state/firm/equities.json
- long-term account (CORE): state/equity.csv and the F3-rotation-top3 backtest from the research run
- benchmark: the S&P 500 (SPY) backtest over the same years

Method (stated on the page): a backtest CAGR is flattered by hindsight, so the middle case shrinks it halfway toward
the stock market's long-run 8% a year. The range is one standard deviation (about 2 years in 3 land inside it), from
the backtest's volatility, approximated as (CAGR - 2%) / Sharpe. Once a book has 20+ live days its live pace is shown
next to the projection. Research only: nothing here trades or changes a strategy.
"""
import csv
import json
import math
from datetime import date
from typing import Dict, List, Optional

from .paths import FIRM_STATE, STATE
from . import report

LONG_RUN = 0.08      # stock market long-run annual return used to shrink backtests
RF = 0.02            # cash rate used to back out volatility from the Sharpe ratio
MIN_LIVE_DAYS = 20
CACHE = FIRM_STATE / "projections.json"


def _vol(cagr: float, sharpe: float) -> float:
    return max(0.08, min(0.80, (cagr - RF) / sharpe)) if sharpe and sharpe > 0 else 0.25


def _case(cagr: float, sharpe: float) -> dict:
    mid = (cagr + LONG_RUN) / 2
    return {"backtest_cagr": cagr, "middle": mid, "vol": _vol(cagr, sharpe)}


def _range(value: float, c: dict, years: float) -> tuple:
    mu = math.log(1 + c["middle"]) * years
    sd = c["vol"] * math.sqrt(years)
    return value * math.exp(mu - sd), value * math.exp(mu), value * math.exp(mu + sd)


def _live(path: List[tuple]) -> Optional[dict]:
    if len(path) < 2:
        return None
    (d0, v0), (d1, v1) = path[0], path[-1]
    out = {"days": len(path), "return": v1 / v0 - 1, "from": d0, "to": d1}
    if len(path) >= MIN_LIVE_DAYS:
        yrs = (date.fromisoformat(d1) - date.fromisoformat(d0)).days / 365.25
        out["pace"] = (v1 / v0) ** (1 / yrs) - 1 if yrs > 0 else None
    return out


def _themes() -> Dict[str, List[tuple]]:
    p = FIRM_STATE / "themes_live.json"
    if not p.exists():
        return {}
    hist = json.loads(p.read_text()).get("history", [])
    out: Dict[str, List[tuple]] = {"Theme account (all 5)": []}
    for h in hist:
        if h.get("account", {}).get("equity"):
            out["Theme account (all 5)"].append((h["date"], float(h["account"]["equity"])))
        for k, v in (h.get("sleeves") or {}).items():
            out.setdefault(k, []).append((h["date"], float(v)))
    return out


def _long_term(since: str) -> List[tuple]:
    try:
        with open(STATE / "equity.csv") as f:
            return [(r["date"], float(r["equity"])) for r in csv.DictReader(f) if r["date"] >= since]
    except Exception:  # noqa: BLE001
        return []


def build(today: str, research_results: Optional[dict] = None) -> dict:
    """Collect the books and their cases. `research_results` is the firm research run's results (for CORE's backtest)."""
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    eq = json.loads((FIRM_STATE / "equities.json").read_text()).get("themes", {}).get("results", {}) \
        if (FIRM_STATE / "equities.json").exists() else {}
    core = (research_results or {}).get("F3-rotation-top3") or cache.get("core_backtest")
    if core:
        core = {"cagr": core["cagr"], "sharpe_ann": core["sharpe_ann"]}
    q = report.quarter(today)
    live = _themes()
    books = []
    if live.get("Theme account (all 5)"):
        acct = live["Theme account (all 5)"]
        legs = [eq[k] for k in eq if k.startswith("T")]
        if legs:
            books.append({"name": "Theme account (all 5)", "path": acct,
                          "case": _case(sum(x["cagr"] for x in legs) / len(legs),
                                        sum(x["sharpe_ann"] for x in legs) / len(legs))})
        for k in sorted(eq):
            if k.startswith("T") and live.get(k):
                books.append({"name": k, "path": live[k], "case": _case(eq[k]["cagr"], eq[k]["sharpe_ann"])})
    lt = _long_term("2026-12-09")
    if core:
        books.append({"name": "Long-term account (CORE)", "path": lt or [(today, 0.0)], "waiting": not lt,
                      "case": _case(core["cagr"], core["sharpe_ann"])})
    spy = eq.get("SPY")
    out = {"date": today, "quarter_end": q["end"], "books": books,
           "spy_case": _case(spy["cagr"], spy["sharpe_ann"]) if spy else None}
    CACHE.write_text(json.dumps({"date": today, "core_backtest": core}, indent=1))
    return out


def _money(v: float) -> str:
    return f"${v:,.0f}"


def note(b: dict) -> str:
    today, qend = b["date"], b["quarter_end"]
    yq = max(0.0, (date.fromisoformat(qend) - date.fromisoformat(today)).days / 365.25)
    lines = ["---", "categories:", '  - "[[Bot docs]]"', f"date: {today}", "tags: [firm, projections, experimental]",
             "generated: firm/projections.py", "---", "# Projections (paper books)", "",
             f"Updated {today} by the nightly firm run. The firm's 13-week review ends {qend}. That isn't the real-money quarter: "
             "[[00 - Go-Live Check]] says where that stands.", "",
             "> [!warning] These are ranges, not promises",
             "> Every book here failed the firm's research gate. Backtests are flattered by hindsight, so the middle case",
             f"> takes each backtest's yearly return halfway toward the stock market's long-run {LONG_RUN:.0%}.",
             "> The low and high cases are one standard deviation: about 2 years in 3 land between them, 1 in 3 does not.", "",
             "## Where each book could be", "",
             "| Book | Value now | Live so far | End of the review (low / middle / high) | One year (low / middle / high) | Backtest a year → used |",
             "|---|---|---|---|---|---|"]
    chart_rows = []
    for bk in b["books"]:
        if bk.get("waiting"):
            lines.append(f"| {bk['name']} | | no CORE run since 9 Dec yet | | | {bk['case']['backtest_cagr']:+.0%} → "
                         f"{bk['case']['middle']:+.0%} |")
            continue
        v = bk["path"][-1][1]
        c = bk["case"]
        lv = _live(bk["path"])
        if lv is None:
            live = f"started {bk['path'][0][0]}, no full day yet"
        elif "pace" in lv and lv["pace"] is not None:
            live = f"{lv['return']:+.1%} in {lv['days']} days ({lv['pace']:+.0%} a year pace)"
        else:
            live = f"{lv['return']:+.1%} in {lv['days']} days (too early for a pace)"
        ql, qm, qh = _range(v, c, yq)
        al, am, ah = _range(v, c, 1.0)
        lines.append(f"| {bk['name']} | {_money(v)} | {live} | {_money(ql)} / {_money(qm)} / {_money(qh)} | "
                     f"{_money(al)} / {_money(am)} / {_money(ah)} | {c['backtest_cagr']:+.0%} → {c['middle']:+.0%} |")
        chart_rows.append((bk["name"], v, am))
    if not b["books"]:
        lines.append("| No live book yet | | | | | |")
    if b.get("spy_case"):
        s = b["spy_case"]
        l, m, h = _range(100_000, s, 1.0)
        lines += ["", f"For comparison, $100,000 in the S&P 500 on the same method: {_money(l)} / {_money(m)} / {_money(h)} "
                  f"in a year (backtest {s['backtest_cagr']:+.0%} a year → {s['middle']:+.0%} used)."]
    acct = next((bk for bk in b["books"] if bk["name"] == "Theme account (all 5)"), None)
    if acct:
        path = acct["path"][-60:]
        steps = 6
        fut = [(f"+{i}m", _range(path[-1][1], acct["case"], i / 12)) for i in range(1, steps + 1)]
        labels = [d for d, _ in path] + [d for d, _ in fut]
        nul = ["null"] * (len(path) - 1)
        actual = [f"{v:.0f}" for _, v in path] + ["null"] * steps
        proj = lambda j: nul + [f"{path[-1][1]:.0f}"] + [f"{r[j]:.0f}" for _, r in fut]  # noqa: E731
        lines += ["", "## Theme account: actual and the next six months", "",
                  "```chart", "type: line", f"labels: [{', '.join(repr(x) for x in labels)}]", "series:",
                  "  - title: Actual", f"    data: [{', '.join(actual)}]",
                  "  - title: Middle case", f"    data: [{', '.join(proj(1))}]",
                  "  - title: Low case", f"    data: [{', '.join(proj(0))}]",
                  "  - title: High case", f"    data: [{', '.join(proj(2))}]",
                  "tension: 0.2", "width: 100%", "labelColors: true", "fill: false", "beginAtZero: false",
                  "spanGaps: true", "```"]
    lines += ["", "## How it is made", "",
              "- Values: the theme account's own record (`state/firm/themes_live.json`) and the long-term account's "
              "equity (`state/equity.csv`), both from Alpaca paper.",
              "- Backtests: `state/firm/equities.json` (theme baskets and S&P 500, 2016 to the latest month end) and the "
              "firm research run (F3-rotation-top3, the CORE rule).",
              f"- Live pace appears after {MIN_LIVE_DAYS} trading days; before that a few days say nothing.",
              "- The long-term account is shown from 9 Dec 2026, when CORE was approved for paper.", ""]
    return "\n".join(lines)


def write(today: Optional[str] = None, research_results: Optional[dict] = None) -> str:
    today = today or date.today().isoformat()
    return report.write("09 - Projections.md", note(build(today, research_results)))
