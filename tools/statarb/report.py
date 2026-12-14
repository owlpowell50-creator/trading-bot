"""The note for the statistical-arbitrage research: "Research Loop/Statistical Arbitrage.md", written from
state/statarb/result.json (numbers come from the run, never typed). Research only."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "state" / "statarb" / "result.json"
NOTE = ROOT / "Research Loop" / "Statistical Arbitrage.md"


def _p(x, d=1):
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def _f(x, d=2):
    return "n/a" if x is None else f"{x:.{d}f}"


def _m(x):
    if x is None:
        return "n/a"
    return f"${x / 1e9:g}B" if x >= 1e9 else f"${x / 1e6:g}M" if x >= 1e6 else f"${x / 1e3:g}k"


def headline(out: dict) -> str:
    s = out["results"]
    st, bm = s["strategy"], s["benchmark"]
    dsr = (s["deflated_sharpe"].get("global") or {}).get("value")
    return (f"{out['verdict']}: {out['period'][0]} to {out['period'][1]}, pick {out['params']}; CAGR {_p(st['cagr'])}, "
            f"Sharpe {_f(st['sharpe'])} vs SPY {_f(bm['sharpe'])}, worst fall {_p(st['worst_fall'])}, beta to SPY "
            f"{_f(s['beta']['beta_spy'])}, deflated Sharpe (all trials) {_f(dsr, 3)}, capacity "
            f"{_m(s['capacity']['largest_capital_keeping_half_the_sharpe'])}")


def write(out: dict) -> Path:
    s = out["results"]
    st, bm = s["strategy"], s["benchmark"]
    dsr = s["deflated_sharpe"]
    g = (dsr.get("global") or {})
    fam = (dsr.get("family") or {})
    sp = s["split"]
    m1, m2 = s["measures"]["development_2007_2020"], s["measures"]["after_2020_to_last_usable"]
    cap = s["capacity"]
    be, bh = s["beta"], s["beta_holdout"]
    sv = s["survivorship"]
    pbo = s.get("pbo") or {}
    L: List[str] = []
    a = L.append
    a("---")
    a("categories:\n  - \"[[Research]]\"\n  - \"[[Hypotheses]]\"")
    a(f"created: {out['recorded_at'][:10]}")
    a(f"verdict: {out['verdict']}")
    a(f"protocol: {out['protocol_id']}")
    a("tags: [research-loop, statistical-arbitrage]")
    a("---")
    a("# Statistical arbitrage across S&P 500 stocks\n")
    a(f"> [!{'success' if out['verdict'] == 'pass' else 'failure'}] Verdict: **{out['verdict']}**")
    a(f"> {out['reason']}")
    a("> Research only. This book needs short selling, which the paper accounts' locked limits forbid "
      "(`bot/risk_lock.py`: long only), so it could not be run on paper even if it passed. Nothing here is promoted: a "
      "survivor would only be a candidate for Claude 3's and the Auditor's review and Oliver's decision.\n")
    m1_ = s["measures"]["development_2007_2020"]
    m2_ = s["measures"]["after_2020_to_last_usable"]
    gross_ = m1_["costs"]["gross_minus_cash_bps_per_year"]
    cost_ = m1_["costs"]["trading_bps_per_year"] + m1_["costs"]["borrow_bps_per_year"]
    cs_ = (s.get("cost_sensitivity") or {}).get("multiples") or {}
    a("**In plain words.** " + (
        f"The idea works before costs and not after them. In 2007-2020 the hedged book earned about "
        f"{gross_ / 100:.1f}% a year over cash before costs, and trading and borrowing took {cost_ / 100:.1f}% of it (after 2020: "
        f"{m2_['costs']['gross_minus_cash_bps_per_year'] / 100:.1f}% earned, "
        f"{(m2_['costs']['trading_bps_per_year'] + m2_['costs']['borrow_bps_per_year']) / 100:.1f}% costs), "
        f"because the signal lives for days (median half-life {_f(m1_['half_life_days_at_entry']['median'], 1)} days) and so the "
        f"book turns over about {m1_['turnover']['stock_per_year_x_capital']:.0f} times its capital a year. "
        f"What is left (Sharpe {_f(st['sharpe'])} against SPY's {_f(bm['sharpe'])}) cannot be told from luck, does not "
        f"survive doubled costs, and shrinks to nothing above about {_m(cap['largest_capital_keeping_half_the_sharpe'])} "
        f"of capital. The market neutrality did work: beta to SPY {_f(be['beta_spy'])}. The pipeline's word is "
        f"\"{out['verdict']}\" only because a Sharpe this close to zero would need decades more data to judge; "
        f"on every performance line it fails.") + "\n")
    a("## What was tested\n")
    a("Oliver's request of 14 Dec 2026: extend pairs trading into statistical arbitrage across many stocks. Coded from "
      "Avellaneda and Lee (2010), *Statistical arbitrage in the US equities market* (Quantitative Finance 10(7); SSRN "
      "1153505), our reading. Code `tools/statarb/`, tests `tests/test_statarb.py`.\n")
    a("1. **Universe**: S&P 500 members on each day (point-in-time list since 1996 from the MIT-licensed GitHub "
      "repository fja05680/sp500), price at least $5 and median dollar volume at least $5M in the previous month.")
    a("2. **Residual returns**, each day from the last 60 days only: `etf` = regression on SPY and the stock's sector "
      "SPDR made orthogonal to SPY; `pca` = regression on the top 15 eigenportfolios of the 252-day correlation matrix. "
      "Sectors are assigned statistically each month (the SPDR whose market-removed returns correlate best over the "
      f"previous year); against today's GICS sectors they agree for {_p(s['sector_check']['share'], 0)} of "
      f"{s['sector_check']['stocks_compared']} current members.")
    a("3. **Ornstein-Uhlenbeck** fit to the running sum of the residuals (AR(1)); s-score = distance from the fitted "
      "mean in equilibrium standard deviations. Only stocks with a mean-reversion time under 30 trading days may open.")
    a("4. **Trades**: buy when s < -entry, short when s > +entry; close a long when s > -0.50, a short when s < +0.75. "
      "1% of capital per stock, at most 50 longs and 50 shorts. **Hedge**: every day SPY and the nine sector SPDRs are "
      "set to minus each holding's betas, so the book is market- and sector-neutral before the fact; the rest of "
      "the capital sits in T-bills (BIL).")
    a("5. **Costs**: half-spread by liquidity tier (2-15 bp), square-root market impact, sell fees, short borrow "
      "30-100 bp a year on stocks and 30 bp on ETFs (`tools/statarb/costs.py`, shared with the pairs thread). "
      "Costed at $1M of capital; capacity re-prices the same trades at other sizes.")
    a(f"6. **Choice**: the grid is factor model (etf, pca) x entry level (1.0, 1.25, 1.5) = 6 books. Each year from "
      f"2010 to 2020 uses the point with the best smoothed Sharpe on the years before; frozen after 2020. "
      f"Walk-forward picks: {', '.join(f'{y}: {v}' for y, v in sorted(s['walk_forward_picks'].items()))}. Frozen: "
      f"**{out['params']}**. Validation 2021-2022 and the holdout Jan 2023 to 28 Nov 2025 chose nothing.\n")
    a("## Results (walk-forward track, net of all costs)\n")
    a("The track uses the paper's own setting (pca, entry 1.25) until 2009 and the walk-forward pick after; "
      "Sharpe as the evidence harness computes it.\n")
    a("| | Strategy | SPY |")
    a("|---|---|---|")
    a(f"| Period | {out['period'][0]} to {out['period'][1]} | same days |")
    a(f"| CAGR | {_p(st['cagr'])} | {_p(bm['cagr'])} |")
    a(f"| Sharpe | {_f(st['sharpe'])} | {_f(bm['sharpe'])} |")
    a(f"| Worst fall | {_p(st['worst_fall'])} | {_p(bm['worst_fall'])} |")
    for k in ("development", "validation", "holdout"):
        x = sp.get(k) or {}
        a(f"| Sharpe, {k} | {_f(x.get('strategy_sharpe'))} | {_f(x.get('benchmark_sharpe'))} |")
    a(f"\nDeflated Sharpe: {_f(fam.get('value'), 3)} counting this family's {fam.get('trials', 'n/a')} trials, "
      f"{_f(g.get('value'), 3)} counting all {g.get('trials', 'n/a')} trials in the repository (the bar is 0.95). "
      f"Probability of backtest overfitting over the 6 books: {_f(pbo.get('pbo'))}.\n")
    a("Every grid point (each its own book, whole period 2007-07 to 2025-11, Sharpe over cash):\n")
    a("| Grid point | Sharpe 2007-2020 | Sharpe all | CAGR all | Gross CAGR (before costs) | Worst fall |")
    a("|---|---|---|---|---|---|")
    for k, v in sorted(s["grid"].items()):
        a(f"| {k} | {_f(v['sharpe_over_cash_2007_2020'])} | {_f(v['sharpe_over_cash_all'])} | {_p(v['cagr_all'])} | "
          f"{_p(v['gross_cagr_all'])} | {_p(v['worst_fall_all'])} |")
    a(f"\nParameter surface: {s['surface']['shape']} (plateau share {_f(s['surface'].get('plateau_share'))}).\n")
    a("### Why the pipeline said so\n")
    for r in s["reasons"][:12]:
        a(f"- {r}")
    a("\n## The measures Oliver asked for\n")
    a("| | 2007-2020 | 2021 to Nov 2025 |")
    a("|---|---|---|")
    rows = [
        ("Half-life at entry, median (days)", m1["half_life_days_at_entry"]["median"], m2["half_life_days_at_entry"]["median"], _f),
        ("Half-life at entry, 25-75%", None, None, None),
        ("Holding period, median (days)", m1["holding_days"]["median"], m2["holding_days"]["median"], _f),
        ("Round trips per year", m1["round_trips_per_year"], m2["round_trips_per_year"], lambda x: _f(x, 0)),
        ("Average longs / shorts held", None, None, None),
        ("Stock turnover per year (x capital)", m1["turnover"]["stock_per_year_x_capital"], m2["turnover"]["stock_per_year_x_capital"], _f),
        ("Hedge turnover per year (x capital)", m1["turnover"]["etf_hedge_per_year_x_capital"], m2["turnover"]["etf_hedge_per_year_x_capital"], _f),
        ("Earned over cash before costs (bp of capital a year)", m1["costs"]["gross_minus_cash_bps_per_year"], m2["costs"]["gross_minus_cash_bps_per_year"], lambda x: _f(x, 0)),
        ("Trading costs (bp of capital a year)", m1["costs"]["trading_bps_per_year"], m2["costs"]["trading_bps_per_year"], lambda x: _f(x, 0)),
        ("Borrow (bp of capital a year)", m1["costs"]["borrow_bps_per_year"], m2["costs"]["borrow_bps_per_year"], lambda x: _f(x, 0)),
        ("Hit rate (price moved the traded way)", m1["hit_rate_price_direction"], m2["hit_rate_price_direction"], _p),
    ]
    for name, x, y, fm in rows:
        if name.startswith("Half-life at entry, 25"):
            h1, h2 = m1["half_life_days_at_entry"], m2["half_life_days_at_entry"]
            a(f"| {name} | {_f(h1['p25'])}-{_f(h1['p75'])} | {_f(h2['p25'])}-{_f(h2['p75'])} |")
        elif name.startswith("Average longs"):
            a(f"| {name} | {m1['positions']['mean_long']:.0f} / {m1['positions']['mean_short']:.0f} | "
              f"{m2['positions']['mean_long']:.0f} / {m2['positions']['mean_short']:.0f} |")
        else:
            a(f"| {name} | {fm(x)} | {fm(y)} |")
    a("\n**Beta** (daily excess return on SPY's, the risk scorecard's measure until that thread's module lands): "
      f"{_f(be['beta_spy'], 3)} (standard error {_f(be['beta_spy_se'], 3)}) over the whole track, "
      f"{_f(bh['beta_spy'], 3)} in the holdout; rolling 126-day beta between {_f(be['rolling_126d']['min'])} and "
      f"{_f(be['rolling_126d']['max'])}; correlation with SPY {_f(be['corr_spy'])}. Largest sector-ETF beta (made "
      f"orthogonal to SPY): {_f(be['max_abs_sector_beta'], 3)}. Yearly betas: "
      + ", ".join(f"{y} {_f(v)}" for y, v in sorted(be["beta_spy_by_year"].items())) + ".\n")
    a("**Capacity** (the frozen pick's book over the whole period, same trades re-priced; impact grows with the square root of trade size over dollar volume):\n")
    a("| Capital | CAGR | Sharpe over cash |")
    a("|---|---|---|")
    for k, v in cap["by_capital"].items():
        a(f"| {_m(v['capital'])} | {_p(v['cagr'])} | {_f(v['sharpe_over_cash'])} |")
    pa = cap["participation_of_adv_at_base_capital"]
    a(f"\nLargest capital keeping at least half the $1M Sharpe: {_m(cap['largest_capital_keeping_half_the_sharpe'])}. "
      f"At $1M a trade is a median {_p(pa['median'], 4)} of the stock's daily dollar volume (95th percentile "
      f"{_p(pa['p95'], 3)}).\n")
    scd = s.get("scorecard")
    if scd:
        ba, dd = scd["beta_alpha"], scd["drawdown"]
        a(f"**Risk scorecard** (measures from {scd['module']}): beta {_f(ba['beta'], 3)} (alpha {_p(ba['alpha_annual'])} a "
          f"year, t {_f(ba['alpha_t'])}, R-squared {_f(ba['r2'], 3)}); in the holdout beta {_f(scd['beta_alpha_holdout']['beta'], 3)}; "
          f"rolling 126-day beta {_f(scd['rolling_beta_126']['min'])} to {_f(scd['rolling_beta_126']['max'])}; volatility "
          f"{_p(scd['volatility'].get('annual'))} a year (SPY {_p(scd['spy_for_comparison']['volatility'].get('annual'))}); "
          f"max drawdown {_p(dd['max'])} from {dd['peak']} to {dd['low']}.\n")
    a("**Overfitting audit**: the evidence harness's deflated Sharpe (above), probability of backtest overfitting "
      f"{_f(pbo.get('pbo'))} over the 6 books (0.5 = the in-sample best is no better than a coin flip out of sample), "
      "and the minimum track record. The overfitting-audit thread's extra checks were not on any branch when this ran.\n")
    a("## What could make these numbers wrong\n")
    a(f"- **Survivorship**: {_p(sv['share_missing'])} of S&P 500 member-days from {s['measures']['development_2007_2020']['period'][0][:4]} "
      f"to 2025 have no prices ({sv['tickers_without_prices']} tickers: mostly companies taken over or bankrupt, which "
      "Yahoo no longer serves). The book never sees them, so it never shorted a stock into a takeover premium and never "
      "held one into bankruptcy. Direction of the bias for a long/short book: unknown.")
    a("- A ticker later reused by another company carries the later company's prices on the earlier dates.")
    a("- Hard-to-borrow fees (5-50% a year on some names), recalls and the uptick rule are not in free data; the 2x and "
      "3x cost stresses are the only cover.")
    a("- The paper's sample ended in 2007 and it reported the edge shrinking after 2002; we start in mid-2007.")
    a("- The 2007-2025 market has been studied by many earlier tests in this repository (every trial is counted in the "
      "deflated Sharpe).")
    rep = s.get("replay_after_last_usable") or {}
    if rep.get("days"):
        a(f"\n**Dec 2025 onward (replay only, decides nothing)**: {rep['from']} to {rep['to']}, strategy "
          f"{_p(rep['strategy_return'])}, SPY {_p(rep['benchmark_return'])}.")
    a("\n## Status\n")
    a(f"Hypothesis ledger: {'dead' if out['verdict'] == 'rejected' else 'testing'} (only Oliver marks anything alive). "
      f"Experiment memory: `{out['experiment_id']}`. Protocol `{out['protocol_id']}` on `state/evidence/registry.jsonl`.")
    a("\nSee also: [[00 - Research Loop]] · [[Strategy Library]] · [[PLAYBOOK]]")
    NOTE.parent.mkdir(parents=True, exist_ok=True)
    NOTE.write_text("\n".join(L) + "\n")
    return NOTE


def verify() -> List[str]:
    probs = []
    d = ROOT / "data" / "statarb"
    for f in ("membership.csv", "gics_current.csv"):
        if not (d / f).exists():
            probs.append(f"data/statarb/{f} missing")
    if (d / "membership.csv").exists():
        for r in csv.DictReader((d / "membership.csv").open()):
            if not r["ticker"] or not r["start"] or (r["end"] and r["end"] < r["start"]):
                probs.append(f"membership row malformed: {r}")
                break
    if RESULT.exists():
        out = json.loads(RESULT.read_text())
        from tools.evidence import registry as RG
        try:
            RG.get_protocol(out["protocol_id"])
        except Exception as e:  # noqa: BLE001
            probs.append(f"result names an unregistered protocol: {e}")
        if out.get("verdict") == "pass" and "alive" in json.dumps(out.get("status", "")):
            probs.append("a statarb result claims alive")
    return probs
