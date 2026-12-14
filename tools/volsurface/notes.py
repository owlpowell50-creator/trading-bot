"""The vault notes: "Vol Surface/00 - Vol Surface.md" (Part A, rewritten each run) and
"Vol Surface/Volatility Premium Findings.md" (Part B, written by the one registered evaluation)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from . import charts


def _p(x, d=1):
    return "n/a" if x is None else f"{float(x) * 100:.{d}f}%"


def _pp(x, d=1):
    return "n/a" if x is None else f"{float(x) * 100:+.{d}f} pts"


def write_surface_note(state: Path, vault: Path, levels: dict | None):
    vault.mkdir(parents=True, exist_ok=True)
    latest = json.loads((state / "surface_latest.json").read_text()) if (state / "surface_latest.json").exists() else None
    hist = []
    if (state / "surface_history.csv").exists():
        with (state / "surface_history.csv").open() as f:
            hist = list(csv.DictReader(f))
    L = ["---", "categories:", '  - "[[Research]]"', "tags: [volatility, options, research-only]",
         f"updated: {latest['date'] if latest else 'not yet run'}", "---", "", "# Implied volatility surface (SPY, QQQ)", "",
         "> [!info] Context only, research only",
         "> Built every weekday after the close from the free Alpaca indicative options feed (delayed 15 minutes, quotes "
         "modified), by inverting Black-Scholes on out-of-the-money mid prices. It trades nothing and no bot reads it. "
         "Code: `tools/volsurface` (PLAYBOOK section 33). Part B findings: [[Volatility Premium Findings]].", ""]
    if not latest:
        L += ["> [!warning] No surface yet", "> The first run happens in GitHub Actions (Actions -> *Vol surface*).", ""]
    else:
        L += [f"## Latest: {latest['date']}", "",
              "| | Spot | ATM vol 30d | ATM vol 1y | Put skew 30d (90% minus ATM) | Term slope (1y minus 30d) | Expiries | Contracts used | Matches Alpaca's own IV (median gap) |",
              "|---|---|---|---|---|---|---|---|---|"]
        for s in latest["summaries"]:
            L.append(f"| {s['underlying']} | {s['spot']} | {_p(s['atm_iv_30d'])} | {_p(s['atm_iv_365d'])} | "
                     f"{_pp(s['put_skew_30d'])} | {_pp(s['term_slope_30_365'])} | {s['expiries']} | "
                     f"{s['contracts_used']} of {s['contracts_in']} | {_pp(s['alpaca_median_abs_diff'], 2)} |")
        if latest.get("errors"):
            L += ["", "> [!warning] Errors in this run", *[f"> - {e}" for e in latest["errors"]]]
        L += ["", "Drag-to-rotate 3D view with hover values and table views: [IV Surface.html](IV%20Surface.html)", ""]
        for s in latest["summaries"]:
            u = s["underlying"]
            L += [f"### {u}", "", f"![[charts/{u}-surface.svg]]", "", f"![[charts/{u}-skew.svg]]", ""]
        L += ["### Term structure", "", "![[charts/term-structure.svg]]", ""]
    if hist:
        L += ["## History (last 20 rows)", "", "| Date | | ATM 30d | ATM 1y | Put skew 30d | Slope |", "|---|---|---|---|---|---|"]
        for r in hist[-20:]:
            f = lambda k: None if r.get(k) in (None, "", "None") else float(r[k])
            L.append(f"| {r['date']} | {r['underlying']} | {_p(f('atm_iv_30d'))} | {_p(f('atm_iv_365d'))} | "
                     f"{_pp(f('put_skew_30d'))} | {_pp(f('term_slope_30_365'))} |")
        L.append("")
    L += ["## Options level of the paper accounts", ""]
    if levels and levels.get("accounts"):
        L += [f"Checked {levels['checked']} (read only, GET /v2/account; only the options fields are kept).", "",
              "| Account | Approved level | Trading level | Meaning |", "|---|---|---|---|"]
        for n, a in levels["accounts"].items():
            if "error" in a:
                L.append(f"| {n} | n/a | n/a | {a['error']} |")
            else:
                L.append(f"| {n} | {a.get('options_approved_level')} | {a.get('options_trading_level')} | {a.get('meaning') or 'n/a'} |")
        L += ["", "Alpaca's levels: 0 disabled; 1 covered calls and cash-secured puts; 2 adds buying calls and puts; 3 adds "
              "call and put spreads (Alpaca's options trading overview, linked in [[Volatility Premium Findings]]). "
              "Changing a level is an account change only the owner makes.", ""]
    else:
        L += ["Not checked yet: runs with the surface in GitHub Actions.", ""]
    L += ["## Method", "",
          "1. Forward and discount per expiry from put-call parity: a straight line through call minus put mid prices of "
          "strikes within 10% of spot (no rate or dividend assumed). Fallback: 4% rate and the pair nearest the money.",
          "2. Quotes dropped before any inversion: no bid, crossed, under 2 days to expiry, mid under $0.05, spread over "
          "50% of mid, mid at or below intrinsic or above the no-arbitrage bound. In-the-money contracts are skipped "
          "(American early exercise; the out-of-the-money side carries the same information).",
          "3. Implied vol by Newton-Raphson from a Brenner-Subrahmanyam start, inside a bracket, bisection when a Newton "
          "step leaves it; none when no vol from 0.5% to 500% reproduces the mid.",
          "4. Grid: moneyness ln(K/F) from -0.30 to +0.20 and tenors 7 days to 1 year, linear in strike, linear in total "
          "variance across expiries, never extrapolated.", "",
          "> [!warning] Limits",
          "> The free feed is indicative (delayed and modified), so a mid can sit away from the real market, mostly in "
          "far strikes. The European formula on American options adds a small error (about 2% of an out-of-the-money "
          "SPY put's value 3 months out, per the binomial cross-check). Nothing here is a forecast.", "",
          "Related: [[Volatility Premium Findings]] · [[00 - Research Loop]]", ""]
    (vault / "00 - Vol Surface.md").write_text("\n".join(L))


def live_check(vault: Path) -> list:
    """The model's skew against the latest real SPY surface (Part A), when there is one."""
    from . import crashtest as C, history as Hh
    st = vault.parent / "state" / "volsurface" / "surface_latest.json"
    if not st.exists():
        return []
    latest = json.loads(st.read_text())
    spy = next((x for x in latest["summaries"] if x["underlying"] == "SPY"), None)
    vix = Hh.load(("^VIX",)).get("^VIX", {}).get(latest["date"])
    if not spy or not vix or spy.get("atm_iv_30d") is None:
        return []
    import math
    m_atm = C.iv_model(1.0, 1.0, vix)
    m_90 = C.iv_model(math.exp(-0.10), 1.0, vix)
    return ["## Live check of the price model", "",
            f"On {latest['date']} (VIX {vix:.2f}), the real SPY surface from Part A against the model used above:", "",
            "| 30-day | Real (SPY, Alpaca indicative) | Model |", "|---|---|---|",
            f"| ATM implied vol | {_p(spy['atm_iv_30d'])} ({spy['atm_iv_30d'] / (vix / 100):.2f} x VIX) | {_p(m_atm)} ({C.ATM_RATIO} x VIX) |",
            f"| Strike 90% of forward minus ATM | {_pp(spy['put_skew_30d'])} | {_pp(m_90 - m_atm)} |", "",
            "One day is not a calibration; the surface history will be.", ""]


def write_premium_note(r: dict, vault: Path):
    vault.mkdir(parents=True, exist_ok=True)
    cdir = vault / "charts"
    cdir.mkdir(parents=True, exist_ok=True)
    ser = r.get("series") or []
    (cdir / "vix-vs-realised.svg").write_text(charts.line_svg(
        "S&P 500: implied (VIX) vs the realised vol of the next 30 days, month-end",
        [("VIX (implied)", "#257de0", [(x["date"], x["iv"]) for x in ser]),
         ("realised next 30d", "#f47230", [(x["date"], x["rv"]) for x in ser])], "annualised vol"))
    cv = r.get("curves") or {}
    names = [("V2 implied high vs HAR", "#257de0", "V2 spread overlay"),
             ("V1 always", "#00b894", "V1 spread overlay"),
             ("cash-secured put on the whole account (illustration)", "#f47230", "cash-secured put (illustration)")]
    (cdir / "premium-equity.svg").write_text(charts.line_svg(
        "Growth of $1: put-spread overlays (1% risk) vs a cash-secured put, modelled prices",
        [(lab, col, [(d, v) for d, v in cv.get(n, [])]) for n, col, lab in names if cv.get(n)], "growth of $1",
        pct=False))
    gw = r["gap"]["windows"]
    L = ["---", "categories:", '  - "[[Research]]"', "tags: [volatility, options, research-only, findings]",
         f"protocol: {r['protocol_id']}", f"verdict: {r['verdict']}", f"generated: {r['generated']}", "---", "",
         "# Volatility premium: findings before any strategy", "",
         "> [!important] Findings only",
         "> The owner asked for findings before any options strategy is built. Nothing here trades, nothing is proposed "
         "for the paper accounts, and options sit outside the locked risk layer (long only, no leverage).", "",
         "## Answer in four lines", ""]
    v2 = (r.get("overlay_only") or {}).get("V2 implied high vs HAR", {}).get("1990-2025", {})
    cs = r["full_period"].get("cash-secured put on the whole account (illustration)", {})
    ev = r["evaluation"]
    L += [f"- Implied vol was above the vol that followed most of the time: the VIX beat the next 30 days' realised "
          f"S&P 500 vol by {_pp(gw['fit (to 2020)']['gap']['mean'])} on average in 1990-2020, positive on "
          f"{gw['fit (to 2020)']['gap']['share_positive'] * 100:.0f}% of days, and similar since "
          f"({_pp(gw['validation 2021-22']['gap']['mean'])} in 2021-22, {_pp(gw['holdout 2023 to Nov 2025']['gap']['mean'])} in 2023-Nov 2025).",
          f"- The gap turns sharply negative in crashes: as low as {_pp(r['gap']['worst'][0]['gap'], 0)} "
          f"(from {r['gap']['worst'][0]['date']}). Selling undefined-risk puts on the whole account earned steadily for years, "
          f"then fell {_p(-cs.get('fit (to 2020)', {}).get('max_dd', 0), 0)} peak to trough (2008); the worst "
          f"single day was {_p(cs.get('1990-2025', {}).get('worst_day'))} (March 2020).",
          f"- Defined risk at our 1% risk limit removes the blow-up but also most of the return: the pre-chosen rule (V2) "
          f"added {_p(v2.get('cagr'), 2)} a year on top of cash over 1990-Nov 2025 (the overlay alone), worst fall {_p(v2.get('max_dd'))}. SPY returned about 10% a year over the same years.",
          f"- The registered evaluation (protocol `{r['protocol_id']}`, 2007-Nov 2025, against SPY): **{r['verdict']}**. "
          f"Sharpe over cash {ev['strategy'].get('sharpe', 0):.2f}, vs SPY's {ev['benchmark'].get('sharpe', 0):.2f}; status: {r['status']}.",
          "", "## 1. Crash tests first", "",
          "Each row is the strategy or illustration started in 1990 and measured inside the window. The spreads are "
          "sized so one trade can lose at most 1% of equity. Option prices are **modelled** from the VIX (see Method).", ""]
    rows = ["V1 always", "V2 implied high vs HAR", "V3 V2 and curve not inverted",
            "naked put, same contracts (illustration)", "cash-secured put on the whole account (illustration)"]
    for cname, res in r["crash_tests"].items():
        L += [f"### {cname}", "", "| | Return in window | Worst fall | Worst day | Kill switch would trip |", "|---|---|---|---|---|"]
        for n in rows:
            s = res.get(n)
            if not s or not s.get("days"):
                continue
            ks = s.get("kill_switch") or []
            k = ", ".join(sorted({x["rule"] for x in ks})) or "no"
            L.append(f"| {n} | {_p(s['total'], 2)} | {_p(s['max_dd'], 2)} | {_p(s['worst_day'], 2)} | {k} |")
        L.append("")
    L += ["Skew sensitivity (V1 and V2 with the put skew halved and 1.5x) is in `state/volsurface/premium.json`; it moves "
          "crash losses by tenths of a percent because the 1% cap binds.", "",
          "## 2. The gap between implied and realised volatility", "", "![[charts/vix-vs-realised.svg]]", "",
          "| Window | Days | Mean VIX | Mean realised | Mean gap | Median gap | Gap > 0 | Worst 5% |", "|---|---|---|---|---|---|---|---|"]
    for n, w in gw.items():
        g = w["gap"]
        if not g.get("n"):
            continue
        L.append(f"| {n} | {g['n']} | {_p(w['mean_iv'])} | {_p(w['mean_rv'])} | {_pp(g['mean'])} | {_pp(g['median'])} | "
                 f"{g['share_positive'] * 100:.0f}% | {_pp(g['p05'])} |")
    L += ["", "By VIX level (1990-Nov 2025): the gap is wider when the VIX is high, but so is its bad tail.", "",
          "| VIX | Days | Mean gap | Gap > 0 | Worst 5% |", "|---|---|---|---|---|"]
    for b, g in r["gap"]["by_vix"].items():
        L.append(f"| {b} | {g['n']} | {_pp(g['mean'])} | {g['share_positive'] * 100:.0f}% | {_pp(g['p05'])} |")
    har = r["har"]
    L += ["", f"\"Implied high relative to expected\": expected = HAR forecast of next-month realised vol (fitted "
          f"1990-2020 only, R^2 {har['r2']}); \"high\" = VIX minus forecast above its 1990-2020 median "
          f"({_pp(r['spread_cut'])}).", "", "| Window | Gap when high | Gap when low |", "|---|---|---|"]
    for n, x in r["gap"]["by_spread"].items():
        L.append(f"| {n} | {_pp(x['high'].get('mean'))} ({x['high'].get('n')} days) | {_pp(x['low'].get('mean'))} ({x['low'].get('n')} days) |")
    if r.get("qqq_vxn"):
        q = r["qqq_vxn"]
        L += ["", f"QQQ against the VXN (Nasdaq-100 implied vol, from {q['first']}; descriptive, added after the "
              "registered run):", "", "| Window | Days | Mean VXN | Mean realised | Mean gap | Gap > 0 | Worst 5% |",
              "|---|---|---|---|---|---|---|"]
        for n, w in q["windows"].items():
            g = w["gap"]
            if g.get("n"):
                L.append(f"| {n} | {g['n']} | {_p(w['mean_iv'])} | {_p(w['mean_rv'])} | {_pp(g['mean'])} | "
                         f"{g['share_positive'] * 100:.0f}% | {_pp(g['p05'])} |")
        L += ["", "QQQ in the crashes: " + "; ".join(f"{n}: mean gap {_pp(g.get('mean'))}" for n, g in q["crashes"].items()
                                                    if g.get("n")) + "."]
    else:
        L += ["", "QQQ: the VXN series is fetched by the *Vol surface* workflow (data/volsurface/vxn.csv); it was not "
              "in the repository when this evaluation ran, so the QQQ gap is not measured yet."]
    L += ["", "## 3. The registered evaluation", "", "![[charts/premium-equity.svg]]", "",
          f"Protocol `{r['protocol_id']}` in `state/evidence/registry.jsonl`, family `volpremium` (3 variants), "
          f"{ev['split']}" if isinstance(ev.get("split"), str) else f"Protocol `{r['protocol_id']}` in `state/evidence/registry.jsonl`, family `volpremium` (3 variants).",
          "", f"- Verdict: **{r['verdict']}**; status **{r['status']}**. Overfitting audit: {r['overfit_audit']}."]
    L += [f"  - {x}" for x in r["reasons"][:8]]
    L += [f"- Probability of backtest overfitting across the 3 variants: {(ev.get('pbo') or {}).get('pbo')}",
          f"- Trials counted: {(ev.get('trial_counts') or {}).get('total')} repository-wide.", "",
          "| Variant, cash (BIL) included, 2007-Nov 2025 | Total | A year | Worst fall | Worst day |", "|---|---|---|---|---|"]
    for n, s in r["variants_eval"].items():
        L.append(f"| {n} | {_p(s['total'])} | {_p(s['cagr'], 2)} | {_p(s['max_dd'])} | {_p(s['worst_day'], 2)} |")
    L += ["", "## 4. Which options levels the paper accounts support", "",
          "See [[00 - Vol Surface]] for the levels read from both paper accounts. Alpaca's levels: 0 disabled; 1 covered "
          "calls and cash-secured puts; 2 adds buying calls and puts; 3 adds call and put spreads "
          f"([docs]({r['sources']['alpaca_levels']})); Alpaca enabled level 3 on paper "
          f"([changelog]({r['sources']['alpaca_level3_paper']})). A defined-risk put spread needs level 3. Raising a level, "
          "or turning options on, is an account change that waits for the owner, and the locked risk layer would also "
          "need the owner's change (it allows long stock and ETF positions only).", "",
          "## 5. What the data could not show, and what would", "",
          "- Real historical option quotes are not free. Everything in sections 1 and 3 uses modelled prices from the "
          "VIX with an assumed skew; real crash-day quotes were wider and the skew steeper, which would most likely make the "
          "spread seller's results worse.",
          f"- ORATS near-end-of-day history (every strike, NBBO, from 2007) costs $599 one time, $99 a month after "
          f"([orats.com]({r['sources']['orats_near_eod']})). Cboe DataShop sells end-of-day quotes per symbol "
          f"([datashop]({r['sources']['cboe_datashop']})). Not bought: spending waits for the owner, and licensed data "
          "could not be committed to this public repository.",
          "- The daily surface from Part A starts collecting real SPY and QQQ skew from 14 Dec 2026. After a few months it "
          "can check the skew assumption here (ATM about 0.87 x VIX, slope 4.4).", "",
          *live_check(vault),
          "## Proposed next steps (none started)", "",
          f"1. Leave Part B at findings. At the 1% risk limit the premium added {_p(v2.get('cagr'), 2)} a year on top of "
          "cash (modelled), which does not clear the evidence bar or come near SPY.",
          "2. Ledger proposal for claude-1 (only claude-1 writes the ledger): \"Sell 1-month SPX put spreads when the VIX "
          "is above a HAR forecast\": dead at our limits (modelled prices); the gap itself is real.",
          "3. Keep the surface running for context, and re-check the skew assumption after three months of data.", "",
          "> [!warning] Known biases",
          "> Modelled option prices; the gap statistics were printed once before the protocol was registered (rules were "
          "not changed after); 2007-2025 is studied history; SPX options are European and cash-settled while the "
          "accounts could only use SPY/QQQ options (American, early assignment).", "",
          "Related: [[00 - Vol Surface]] · [[00 - Research Loop]]", ""]
    (vault / "Volatility Premium Findings.md").write_text("\n".join(L))
