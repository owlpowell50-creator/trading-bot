"""
optimize.py - the Financial Brain 40.0 Strategy Optimization dashboard and checkpoint (refreshed by every learning
run). Every figure comes from a file: the competitions (state/fb40_daytrade.json, state/fb40_longterm.json, produced
by tools/fb40_*.py), the strategy switch (state/strategy_config.json), the bots' paper records, the learning
journal and the shadow records. Groups too small to judge are shown as counts. Nothing here is a forecast.
"""
from __future__ import annotations

import json
from statistics import fmean

from ..data import ROOT
from .core import COMPANY, REGISTRY, challengers_log, journal, now_utc, strategies_log
from .report import _front, _usd, reviews

TITLE = "00 - Financial Brain 40.0 Strategy Optimization"


def _j(name, default=None):
    try:
        return json.loads((ROOT / "state" / name).read_text())
    except Exception:  # noqa: BLE001
        return default


def _pct(x, k=1):
    return "—" if x is None else f"{x:+.{k}%}"


def readiness() -> list:
    """(component, status, detail) - the exact simulation readiness of each piece."""
    dt = _j("daytrade_live.json", {}) or {}
    snap = _j("alpaca_snapshot.json", {}) or {}
    rows = [
        ("Paper broker, day trader", "OPERATIONAL", "Alpaca paper account (separate keys, GitHub secrets); last session "
                                                    f"{(dt.get('days') or [{}])[-1].get('date', '—')}; orders only to the paper endpoint (tested)"),
        ("Paper broker, long-term", "OPERATIONAL", f"Alpaca paper account; last snapshot {snap.get('as_of') or snap.get('time') or '—'}"),
        ("Scheduler", "OPERATIONAL", "GitHub Actions: daily run, day-trader morning and close jobs, research jobs (a few runs arrive late)"),
        ("Intraday market data", "OPERATIONAL in GitHub only", "Alpaca IEX 5-minute bars and SIP daily bars need the data key, which "
                                                               "exists only as a GitHub secret; this workspace cannot fetch them"),
        ("Daily fund data", "OPERATIONAL", "data/history.csv and data/universe.csv (Yahoo, refreshed by workflows)"),
        ("Point-in-time fundamentals", "OPERATIONAL in GitHub (5 Dec 2026)",
         "SEC first-filed annual values for every filer, delisted ones included, and Alpaca monthly bars for active and delisted "
         "stocks (tools/factor_data.py, Actions cache only); survivorship reduced, not removed: delisted stocks enter only when "
         "their name matches an SEC filer. The owner's warehouse still has prices only from 4 Nov 2024"),
        ("Shadow (experimental) trials", "READY - first records after the 4 Dec push",
         "day trader: decisions logged each session and replayed on bars by the close job; long-term: simulated NAV from daily closes"),
        ("AI inference provider", "NOT USED", "both bots are fixed rules; no language model makes trading decisions"),
        ("Model training (Type C)", "IMPLEMENTED as research", "a logistic filter retrained yearly (state/learn/models); it failed "
                                                               "its test and is not deployed"),
    ]
    return rows


def write_dashboard() -> str:
    from .. import strategy_config as SC
    from .. import shadow as SH
    from .forecast import shadow_summary
    J = journal()
    C = challengers_log()
    V = strategies_log()
    dtc = _j("fb40_daytrade.json", {}) or {}
    _sa = _j("fb40_statarb.json", {}) or {}
    _fe = _j("fb40_factors_eval.json", {}) or {}
    ltc = _j("fb40_longterm.json", {}) or {}
    cfg = SC.load()
    rv = sorted(reviews(J), key=lambda r: r["trade"])
    rs = [r["r"] for r in rv if r.get("r") is not None]
    runs = (_j("runs.json", {}) or {}).get("runs", [])
    last = runs[-1] if runs else {}
    sb = (_j("scoreboard.json", {}) or {}).get("long_term") or {}
    acts = [r for r in V.load() if r["kind"] == "activation"]
    shadows = shadow_summary(J)
    lt_shadow = SH.summary()
    entry = [r["data"] for r in J.load() if r["kind"] == "entry_check"]
    L = _front(TITLE, "dashboard", {"categories": ["[[Decisions]]", "[[Bot docs]]", "[[Research]]"], "tags": ["financial-brain-40", "strategy"]})
    L += ["Paper money only. This page answers one question for each bot: is its strategy the best-supported choice, and what "
          "is it allowed to do on paper? The rules were written before the tests (record `FB40-PROTOCOL` in "
          "`state/learn/challengers.jsonl`): a strategy is activated only if it beats its baseline out of sample with a 95% "
          "luck-adjusted (deflated Sharpe) probability, stays inside the bot's risk limits, survives double costs and passes the "
          "independent risk review. **No strategy is guaranteed to make money, and no historical test can find a permanently "
          "optimal one.**", ""]
    # ---------------------------------------------------------------- day trader
    d = cfg["bots"]["day-trader"]
    L += ["## Day-trading bot", "", "| | |", "|---|---|",
          f"| Active paper policy | **{SC.describe('day-trader')}** |",
          f"| Since | {d.get('since', '—')} ({d.get('activation_record', 'configuration before 4 Dec 2026')}) |",
          f"| Why | {d.get('why', '—')} |",
          f"| Risk limits | {SC.RISK_LIMITS['day-trader']} |",
          f"| Research status | {len(dtc.get('rows', []))} tracks compared on 2017-2026 (5-minute kernels, {dtc.get('n_trials', '—')} trials "
          f"for the luck adjustment); eligible: {', '.join(dtc.get('eligible') or []) or 'none'}"
          + (f"; 5 Dec addendum: {len(_sa.get('rows', []))} pairs (statistical arbitrage) tracks, N = {_sa.get('n_trials')}, eligible: "
             f"{', '.join(_sa.get('eligible') or []) or 'none'}" if _sa.get("rows") else "") + " |",
          f"| Paper record (orders actually filled) | {len(rs)} closed trades since 17 Nov 2026, {_usd(sum(r.get('pnl_usd') or 0 for r in rv))}, "
          f"average {round(fmean(rs), 3) if rs else 0:+.2f}R: too few to judge |",
          "| Experimental (shadow) record since 7 Dec 2026 | " + ("; ".join(f"{k}: {v['trades']} entries, average {v['avg_r']:+.2f}R"
                                                                     for k, v in shadows.items()) or "none yet") + " |",
          ""]
    if dtc.get("rows"):
        L += ["### Validation evidence (walk-forward 2017-2026, same data and costs for every candidate)", "",
              "| Candidate | Kind | Sharpe | Annual return (1x) | Worst fall (1x) | Deflated Sharpe | Sharpe at 2x costs | Positive years | Eligible |",
              "|---|---|---|---|---|---|---|---|---|"]
        for x in dtc["rows"]:
            if x["kind"] == "baseline":
                L.append(f"| {x['name']} | baseline | 0.00 | 0.0% | 0.0% | — | — | — | baseline |")
                continue
            L.append(f"| {x['name']} | {x['kind']} | {x['sharpe']:+.2f} | {_pct(x['cagr'])} | {_pct(x['maxdd'])} | "
                     f"{x['deflated_sharpe']} | {x.get('sharpe_double_costs')} | {x.get('positive_years')}/{x.get('years')} | "
                     f"{'yes' if x.get('eligible') else 'no'} |")
        sa = _j("fb40_statarb.json", {}) or {}
        blocked = {k: v for k, v in (dtc.get("blocked") or {}).items() if not (sa and k == "statistical arbitrage")}
        L += ["", "Returns are on 1x notional per position (the live sizing differs); Sharpe ratios compare across rows. The live "
              "ORB pair rule's exact replay is in-sample (chosen on this history from 57 variants), so it cannot count as out-of-sample "
              "evidence." + (" Still blocked: " + "; ".join(f"{k} ({v})" for k, v in blocked.items()) + "." if blocked else ""), ""]
        if sa.get("rows"):
            L += ["### Statistical arbitrage: the blocked comparison, tested 5 Dec 2026", "",
                  "Intraday pairs on the same 5-minute bars and costs, rules and pairs written before the data was built "
                  "(FB40-PROTOCOL-A1): 16 pairs x 12 variants, the 10 best on earlier data re-picked each year. "
                  f"Luck adjustment counts every day-trading track so far (N = {sa['n_trials']}).", "",
                  "| Candidate | Sharpe | Annual return | Worst fall | Deflated Sharpe | Sharpe at 2x costs | Positive years | Eligible |",
                  "|---|---|---|---|---|---|---|---|"]
            for x in sa["rows"]:
                L.append(f"| {x['name']} | {x['sharpe']:+.2f} | {_pct(x['cagr'])} | {_pct(x['maxdd'])} | {x['deflated_sharpe']} | "
                         f"{x.get('sharpe_double_costs')} | {x.get('positive_years')}/{x.get('years')} | {'yes' if x.get('eligible') else 'no'} |")
            L += ["", f"Every pair x variant together: {sa.get('all_cells_mean_bp_per_trade')} bp a trade after costs; "
                      f"{(sa.get('share_of_cells_positive_after_costs') or 0):.0%} of the 192 combinations made money. "
                      "Verdict: dead ([[H-039]]).", ""]
    if entry:
        ok = sum(1 for e in entry if e["verdict"] == "follows its rule")
        L += [f"**Entry checks reconstructed from bars:** {ok} of {len(entry)} past ORB trades followed their rule.", ""]
    rec_m = [(r, m) for r in rv[-10:] for m in r["mistakes"]]
    L += ["### Recent mistakes (from the post-trade reviews)", ""]
    L += [f"- {r['date']} {r['symbol']} {r['version']}: {m['category']} - {m['kind']}" for r, m in rec_m] or ["- none in the last 10 trades"]
    # ---------------------------------------------------------------- long-term
    lt = cfg["bots"]["long-term"]
    bench = ltc.get("benchmark") or {}
    L += ["", "## Long-term investment bot", "", "| | |", "|---|---|",
          f"| Active paper policy | **{SC.describe('long-term')}** |",
          f"| Since | {lt.get('since', '—')} ({lt.get('activation_record', 'configuration before 4 Dec 2026')}) |",
          f"| Why | {lt.get('why', '—')} |",
          f"| Risk limits | {SC.RISK_LIMITS['long-term']} |",
          f"| Research status | {len(ltc.get('rows', []))} tracks on {ltc.get('window', ['—'])[0]} to {ltc.get('window', ['', '—'])[-1]} "
          f"({ltc.get('n_trials', '—')} trials); eligible: {', '.join(ltc.get('eligible') or []) or 'none'}"
          + (f"; 5 Dec addendum: {sum(1 for x in _fe['rows'] if x['kind'] == 'factor')} stock-factor tracks on {_fe['window'][0]} to "
             f"{_fe['window'][1]}, N = {_fe.get('n_trials')}, eligible: {', '.join(_fe.get('eligible') or []) or 'none'}"
             if _fe.get("rows") else "") + " |",
          f"| Paper record | "
          + (f"**{_pct(last['equity_with_distributions'] / 100000 - 1, 2)} counting the fund payouts the paper account never credited**; "
             if last.get("equity_with_distributions") else "")
          + f"broker equity {_pct((last.get('equity') or 100000) / 100000 - 1, 2)} on {last.get('date', '—')}"
          + f" (since 12 Nov 2026; S&P 500 price index {_pct((sb.get('benchmarks') or {}).get('S&P 500'), 2)} to {sb.get('as_of', '—')}) |",
          f"| Experimental shadow NAV | " + (f"{lt_shadow['strategy']}: {_pct(lt_shadow['return'], 2)} since {lt_shadow['started']} "
                                            f"({lt_shadow['days']} days; simulated from closing prices)" if lt_shadow.get("started") else "starts at the next daily run")
          + " |",
          f"| Investment theses | judged at each month-end from the account's own fills ({sum(1 for r in J.load() if r['kind'] == 'evaluation' and r['id'].startswith('LT-EVAL'))} judged so far) |",
          ""]
    if ltc.get("rows"):
        L += ["### Benchmark comparison (out of sample, 1999-2026, monthly)", "",
              f"Passive benchmark: S&P 500 fund bought and held: Sharpe {bench.get('sharpe', 0):.2f}, {bench.get('cagr', 0):.1%} a year, worst fall "
              f"{bench.get('maxdd', 0):.0%}.", "",
              "| Candidate | Sharpe | Annual return | Worst fall | Deflated Sharpe | vs S&P 500 a year (p) | Worst year | Eligible |",
              "|---|---|---|---|---|---|---|---|"]
        for x in ltc["rows"][:14] + [x for x in ltc["rows"][14:] if x["kind"] == "passive"]:
            L.append(f"| {x['name']} | {x['sharpe']:+.2f} | {_pct(x['cagr'])} | {_pct(x['maxdd'])} | {x['deflated_sharpe']:.3f} | "
                     f"{_pct(x.get('excess_vs_bench_pa'))} ({x.get('p_vs_bench', 0):.2f}) | {_pct(x['worst_year'])} | {'yes' if x['eligible'] else 'no'} |")
        fe = _j("fb40_factors_eval.json", {}) or {}
        if not fe.get("rows"):
            L += ["", "Blocked: " + "; ".join(f"{k}: {v}" for k, v in (ltc.get("blocked") or {}).items()), ""]
        else:
            fb = fe["benchmark"]
            L += ["", f"### Stock-picking factors: the blocked comparison, tested 5 Dec 2026 ({fe['window'][0]} to {fe['window'][1]})", "",
                  "Rules written before the data was built (FB40-PROTOCOL-A1): each month the 1,000 most traded US common stocks "
                  "(price at least $5, delisted ones included where they match an SEC filer), the top 20% by each composite, equal "
                  "weight, 20 bp per unit of turnover; SEC values used only after their first filing. Compared over the same "
                  f"months; luck adjustment N = {fe['n_trials']}; looks at this window: {fe['holdout_looks']}.", "",
                  f"Benchmark over these months: S&P 500 fund, Sharpe {fb['sharpe']:.2f}, {fb['cagr']:.1%} a year, worst fall {fb['maxdd']:.0%}.", "",
                  "| Candidate | Sharpe | Annual return | Worst fall | Deflated Sharpe | vs S&P 500 a year (p) | Worst year | Eligible |",
                  "|---|---|---|---|---|---|---|---|"]
            for x in fe["rows"]:
                L.append(f"| {x['name']} | {x['sharpe']:+.2f} | {_pct(x['cagr'])} | {_pct(x['maxdd'])} | {x['deflated_sharpe']:.3f} | "
                         f"{_pct(x.get('excess_vs_bench_pa'))} ({x.get('p_vs_bench', 0):.2f}) | {_pct(x['worst_year'])} | "
                         f"{('yes' if x.get('eligible') else 'no') if x['kind'] == 'factor' else 'reference'} |")
            L += ["", "Limits of this test:"] + [f"- {c}" for c in fe.get("caveats", [])] + [""]
    # ---------------------------------------------------------------- history, readiness
    L += ["## Improvement history (every activation is kept)", "", "| When | Bot | Event | Policy | Why |", "|---|---|---|---|---|"]
    L += [f"| {a['recorded_at'][:16].replace('T', ' ')} | {a['data']['bot']} | {a['data']['event']} | {a['data']['config']['mode']} "
          f"{', '.join(a['data']['config'].get('active') or [])} | {a['data']['why'][:140]} |" for a in acts] or ["| — | — | — | — | no change yet |"]
    L += ["", "Rollback: `python -m bot.strategy_config rollback <day-trader|long-term> --why \"...\"` restores the previous policy "
          "and records that too.", "", "## Simulation readiness", "", "| Component | Status | Detail |", "|---|---|---|"]
    L += [f"| {a} | {b} | {c} |" for a, b, c in readiness()]
    L += ["", "Related: [[Strategy Audit (Financial Brain 40.0)]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]] · "
          "[[Champion vs Challenger]] · [[21 - Best Strategies]] · [[19 - Scoreboard]] · [[A test period can only be used once]]", ""]
    COMPANY.mkdir(parents=True, exist_ok=True)
    (COMPANY / f"{TITLE}.md").write_text("\n".join(L), encoding="utf-8")
    write_audit()
    return TITLE


AUDIT = [
    # name, bot, status, horizon, universe, hypothesis, rules, history, out of sample, costs, drawdown, weaknesses, validation
    ("ORB pair rule (orb-pair@v1)", "day trader", "active on paper until the FB 40.0 decision", "intraday, flat by 15:55",
     "SPY and QQQ",
     "when both index ETFs leave their 09:30-09:45 range the same way, with their 20-day trend, the move tends to continue",
     "both close a 5-minute bar outside the range on the same side, each on that side of its 20-day average; stop at the far side; "
     "target 3x the range; $500 risk, half on a second same-direction trade, at most 2x the account; no entries after 15:00",
     "2016-2026: +0.083R a trade over 2,368 trades before luck adjustment (+0.027R after, 57 variants tried); exact replay Sharpe 0.93",
     "the family's walk-forward track 2017-2026: Sharpe 0.37 (this test), 0.22 / 0.07 (3 Dec ecosystem, two seeds)",
     "2 bp a round trip in tests; measured live costs in 19 - Scoreboard", "exact replay -8.9% at 1x notional; live sizing -7.5% (3 Dec)",
     "chosen on all of 2016-2026 (no untouched years left); lost in 2016-2020; negative at double costs as a walk-forward track",
     "independent risk review: does not pass (3 of 11 checks); deflated Sharpe 0.83 even in-sample"),
    ("Skill pack (skill-pack@v1)", "day trader", "paper trial until the FB 40.0 decision", "intraday, flat by 15:55",
     "30 large US stocks, long only", "a breakout above the opening high, filtered by news and a 42-session replay, tends to run",
     "5-minute close above the 09:30-09:45 high between 09:50 and 10:45; news check; time machine must lean to the target; stop at "
     "mid-range, target 2R, $500 risk, at most 3 trades a day", "mechanical core 2016-2026: 8,110 trades at -0.054R",
     "exact replay of the core 2017-2026: Sharpe -0.80 (filters cannot be replayed)", "4 bp a round trip in tests",
     "core replay -84.9%", "the core loses on history; the filters have one scored forecast", "not validated (L-005)"),
    ("Momentum rotation (core@v1)", "long-term", "active on paper until the FB 40.0 decision", "monthly", "7 asset-class ETFs + T-bills",
     "asset classes with the best 3-, 6- and 12-month momentum keep outperforming T-bills",
     "month-end: rank 7 ETFs by the average of 3/6/12-month returns, hold the top 3 that beat T-bills, inverse-volatility weights, "
     "volatility capped at 22.34%, at most 80% in one ETF, 10% no-trade band, halt at a 25% drawdown",
     "1987-2026 backtest 9.6% a year, worst month-end fall -17.6% (in-sample, H-008)",
     "family walk-forward 1999-2026: Sharpe 0.61, 7.9% a year, worst fall -16.9%; 2017-2026: 7.8% a year vs 13.9% for the S&P 500",
     "2 bp per unit of turnover in tests", "-16.9% (family, out of sample)",
     "trailed the S&P 500 in the last decade; deflated Sharpe 0.855 (below 0.95); paper equity misses fund payouts (L-003)",
     "not validated at the 95% bar; best risk-adjusted family within the 25% limit together with the technology family"),
]
DATA_PROVIDERS = [("Alpaca paper API", "orders, fills, account (two paper accounts)", "GitHub secrets"),
                  ("Alpaca market data (IEX 5-minute, SIP daily)", "the day trader's bars; kernels 2016-2026 (research-data branch)", "GitHub secrets"),
                  ("Yahoo via GitHub workflows", "data/history.csv (the long-term bot), data/universe.csv (37 funds, 1990s-2026)", "public"),
                  ("FRED (state/macro.json)", "high-yield spread and macro series", "public"),
                  ("SEC EDGAR (owner's warehouse.db on the Mac)", "fundamentals with filing dates since 2009; prices only since Nov 2024", "local")]
TOOLS = ["tools/orb_research.py (ORB variants)", "evolution/ (long-term and day-trading survival ecosystems, walk-forward family ranking)",
         "tools/learn_challengers.py and bot/learn/evaluate.py (criteria first, holdout register, risk review)",
         "tools/fb40_daytrade.py and tools/fb40_longterm.py (this competition)", "tools/scoreboard.py (paper verdict and go-live gate)"]


def write_audit() -> str:
    title = "Strategy Audit (Financial Brain 40.0)"
    L = _front(title, "audit", {"categories": ["[[Bot docs]]", "[[Research]]"], "tags": ["financial-brain-40", "audit"]})
    L += ["What the two paper bots ran before the Financial Brain 40.0 decision, with the evidence for each. Numbers come from "
          "the files named in [[00 - Financial Brain 40.0 Strategy Optimization]]; nothing missing is filled in.", "",
          "| Strategy | Bot | Status | Horizon | Universe |", "|---|---|---|---|---|"]
    L += [f"| {a[0]} | {a[1]} | {a[2]} | {a[3]} | {a[4]} |" for a in AUDIT]
    for a in AUDIT:
        L += ["", f"## {a[0]}", "", f"- **Hypothesis:** {a[5]}", f"- **Exact rules:** {a[6]}", f"- **Historical:** {a[7]}",
              f"- **Out of sample:** {a[8]}", f"- **Costs:** {a[9]}", f"- **Drawdown:** {a[10]}", f"- **Known weaknesses:** {a[11]}",
              f"- **Validation status:** {a[12]}"]
    L += ["", "## Risk controls (unchanged by Financial Brain 40.0)", "",
          "- Day trader: kill switch 2% daily loss, 8% drawdown, 1% risk per order (bot/killswitch.py, halts until a person resets it); "
          "$500 a trade and $5,000 a day; combined limit 10% below both bots' peak; flat by 15:55; no order on data over 8 minutes old; "
          "the owner's off switch.",
          "- Long-term: 25% drawdown halt; at most 80% in one fund; 10% no-trade band; skips a rebalance on stale data; the off switch.",
          "", "## Market data and tools", "", "| Source | Used for | Access |", "|---|---|---|"]
    L += [f"| {a} | {b} | {c} |" for a, b, c in DATA_PROVIDERS]
    L += ["", "Evaluation tools: " + "; ".join(TOOLS) + ".", "",
          "Trade journals and learning memory: `state/learn/` (Financial Brain 39.0); mistakes and lessons in [[Lesson Registry]].", ""]
    (COMPANY / "Learning").mkdir(parents=True, exist_ok=True)
    (COMPANY / "Learning" / f"{title}.md").write_text("\n".join(L), encoding="utf-8")
    return title


def fb40_lessons() -> int:
    """Lessons from the competitions, filed once (ids are fixed)."""
    from .core import add_evidence, add_lesson, fold_lessons, lessons_log, set_status
    L = lessons_log()
    have = fold_lessons(L)
    dtc, ltc = _j("fb40_daytrade.json", {}) or {}, _j("fb40_longterm.json", {}) or {}
    n = 0
    rows = {x["name"]: x for x in dtc.get("rows", [])}
    base, model = rows.get("ORB_PAIR (walk-forward)"), rows.get("C6 ORB pair + trained regime filter (Type C)")
    if base and model and "L-011" not in have:
        add_lesson(L, "L-011", title="A regime filter trained on past days made the ORB pair worse out of sample",
                   kind="strategy", category="strategy", subcategory="overfitting", bots=["day-trader"], strategies=["orb-pair"],
                   scope="strategy", transferable=False, negative_knowledge=True, supporting=[f"FB40-DT@{dtc['dataset'].split('@')[1]}"],
                   evidence=f"Logistic regression on six point-in-time SPY/QQQ features, retrained each year on earlier days only "
                            f"({dtc.get('model_store')}). As a filter on the ORB pair walk-forward track 2017-2026 it cut Sharpe from "
                            f"{base['sharpe']:+.2f} to {model['sharpe']:+.2f}.",
                   confidence="ten out-of-sample years; one model specification (no tuning)", correction="do not deploy the filter",
                   validation="out of sample 2017-2026", status="BACKTESTED", date_recorded="2026-12-04", source="bot/learn/optimize.py")
        set_status(L, "L-011", "OUT-OF-SAMPLE TESTED", "yearly retraining, predictions only on later days")
        n += 1
    if dtc.get("rows") and ltc.get("rows") and "L-012" not in have:
        best_d = max((x for x in dtc["rows"] if x.get("deflated_sharpe") is not None and x["kind"] != "current"),
                     key=lambda x: x["deflated_sharpe"])
        best_l = max(ltc["rows"], key=lambda x: x["deflated_sharpe"])
        add_lesson(L, "L-012", title="No day-trading or long-term candidate cleared the 95% luck-adjusted bar",
                   kind="research", category="strategy", subcategory="inadequate testing", bots=["day-trader", "long-term"],
                   strategies=["all"], scope="general", transferable=True,
                   supporting=[f"FB40-DT@{dtc['dataset'].split('@')[1]}", f"FB40-LT@{ltc['window'][1]}"],
                   evidence=f"Day trading: {len(dtc['rows'])} tracks 2017-2026, best out-of-sample deflated Sharpe "
                            f"{best_d['deflated_sharpe']} ({best_d['name']}). Long-term: {len(ltc['rows'])} tracks 1999-2026, best "
                            f"{best_l['deflated_sharpe']} ({best_l['name']}); the live rule's family {next((x['deflated_sharpe'] for x in ltc['rows'] if x['name'].startswith('livecore')), None)}.",
                   confidence="the bar counts every track compared; promising is not proven",
                   correction="the owner's rule for this case: a cash / no-trade paper policy, with the strategies as experiments",
                   validation="out of sample, both bots", status="BACKTESTED", date_recorded="2026-12-04", source="bot/learn/optimize.py")
        set_status(L, "L-012", "OUT-OF-SAMPLE TESTED", "walk-forward tracks, deflated for every track compared")
        n += 1
    return n


def checkpoint40(extra: dict | None = None) -> dict:
    REGISTRY.mkdir(parents=True, exist_ok=True)
    p = REGISTRY / "expansion_checkpoint_40.json"
    old = {}
    if p.exists():
        try:
            old = json.loads(p.read_text())
        except Exception:  # noqa: BLE001
            old = {}
    from .. import strategy_config as SC
    doc = dict(old, **(extra or {}), version="40.0", updated=now_utc(),
               active={b: SC.describe(b) for b in SC.MODES})
    p.write_text(json.dumps(doc, indent=1, default=str))
    return doc
