"""Command line for the portfolio risk agent. See tools/risk42/__init__.py for the commands."""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import numpy as np

from . import data as D, engine as E, hedges as H, rebalance as RB, report as RP, scenarios as SC
from .report import pct, usd, table

# ---------------------------------------------------------------- portfolios

DEMOS = {
    "1": ("Diversified (hypothetical)", {"SPY": 0.30, "EFA": 0.20, "IEF": 0.30, "VNQ": 0.05, "GLD": 0.05, "DBC": 0.05, "BIL": 0.05}, []),
    "2": ("Technology-concentrated (hypothetical)", {"QQQ": 0.40, "FSPTX": 0.30, "FSELX": 0.20, "BIL": 0.10}, []),
    "3": ("Hidden factor concentration: four different funds (hypothetical)", {"SPY": 0.25, "VIGRX": 0.25, "FSCPX": 0.25, "QQQ": 0.25}, []),
    "4": ("Stocks and bonds 60/40 (hypothetical)", {"VFINX": 0.60, "VBMFX": 0.40}, []),
    "5": ("S&P 500 with a 95% protective put on 90% of the value (hypothetical)", {"SPY": 0.90, "BIL": 0.10}, ["put95"]),
    "6": ("Incomplete market data: holds a stock with no price file (hypothetical)", {"SPY": 0.50, "NVDA": 0.30, "BIL": 0.20}, []),
}


def demo_portfolio(k: str, value: float = 100_000.0) -> D.Portfolio:
    name, w, ov = DEMOS[k]
    p = D.Portfolio(name, [D.Holding(t, x, value=x * value) for t, x in w.items()], value, "demo", "", "hypothetical demo", True)
    for o in ov:
        if o == "put95":
            st = H.price_structures(H.market_inputs())["Protective put 95%"]
            p.overlays.append({"legs": st["legs"], "notional_share": 0.90, "cost_pct_of_spy": st["cost_pct_of_spy"], "name": "95% put, 3 months"})
    return p


def load_portfolio(spec: str) -> D.Portfolio:
    if spec in ("paper-longterm", "longterm", "long-term"):
        return D.from_alpaca_snapshot()
    if spec in ("paper-daytrade", "daytrade", "day-trading"):
        return D.from_daytrade_state()
    if spec.startswith("demo:"):
        return demo_portfolio(spec.split(":")[1])
    path = Path(spec).expanduser()
    if path.exists():
        return D.from_markdown(path)
    raise SystemExit(f"unknown portfolio '{spec}': use paper-longterm, paper-daytrade, demo:1-6 or a path to a filled input note")


# ---------------------------------------------------------------- trade check for the bots

def check_trade(symbol: str, notional: float, port: D.Portfolio, other: Optional[D.Portfolio] = None) -> dict:
    """What a new paper position would do to an account's risk. Advisory only: it never blocks or places anything."""
    sym = symbol.upper()
    V = port.total_value or 100_000.0
    x = notional / V
    w = dict(port.weights)
    cash_key = D.CASH if D.CASH in w else None
    hs = [D.Holding(t, wt * (1 - x) if t != cash_key else wt * (1 - x)) for t, wt in w.items()]
    hs = [h for h in hs if h.ticker != sym] + [D.Holding(sym, x + w.get(sym, 0) * (1 - x))]
    after = D.Portfolio(port.name + f" + {sym}", hs, V, port.account, port.as_of, port.source)
    after.holdings = [h for h in after.holdings]
    tot = sum(h.weight for h in after.holdings)
    for h in after.holdings:
        h.weight /= tot
    mb = E.Model(port) if any(t != D.CASH for t in w) else None
    ma = E.Model(after)
    corr = {t: float(ma.R[sym].corr(ma.R[t])) for t in ma.risky() if t != sym}
    res = {"symbol": sym, "notional": notional, "account": port.account, "share_of_account": x,
           "vol_before": mb.port_vol if mb else 0.0, "vol_after": ma.port_vol, "beta_before": mb.port_beta if mb else 0.0,
           "beta_after": ma.port_beta, "risk_share_of_new": float(ma.rc_pct[sym]), "corr_with_holdings": corr, "warnings": []}
    for t, c in corr.items():
        if c >= 0.7 and ma.w[t] >= 0.1:
            res["warnings"].append(f"{sym} moves with {t} (correlation {c:.2f}); together they are one bet")
    if res["risk_share_of_new"] > 0.5 and res["vol_before"] > 0:
        res["warnings"].append(f"{sym} would carry {res['risk_share_of_new']:.0%} of the account's risk")
    if other is not None:
        mo = E.Model(D.Portfolio("x", [D.Holding(t, x_) for t, x_ in other.weights.items()] + [], 1.0))
        res["other_account"] = {"account": other.account, "note": "separate Alpaca account: positions are NOT shared",
                                "corr_with_its_holdings": {t: float(np.corrcoef(*_align(sym, mo.series[t]))[0, 1]) for t in mo.risky()}}
    return res


def _align(a: str, b: str):
    P = D.prices(sorted({D.resolve(a)[0], b}))
    P = P[P.index >= P.dropna().index[-1].replace(year=P.dropna().index[-1].year - 10)].dropna().pct_change().dropna()
    return P[D.resolve(a)[0]].values, P[b].values


# ---------------------------------------------------------------- questions

INTENTS = [
    ("put_cost", r"(put|hedge).*(cost|price|premium)|cost.*(put|hedge)|protective put"),
    ("hedge_vs_reduce", r"hedg.*(versus|vs\.?|or|compared).*(reduc|sell|trim)|compare hedg"),
    ("defensive", r"defensive|compare .*(allocation|portfolio)"),
    ("drawdown", r"(lower|reduce|cut|smaller).*(drawdown|risk|loss)"),
    ("contributors", r"contribut|which holdings.*(risk|downside)|most .*risk"),
    ("shock", r"(drop|fall|crash|declin|lose|down|plunge|tank)s?\b.*?(\d+(?:\.\d+)?)\s*%|(\d+(?:\.\d+)?)\s*%.*(drop|fall|crash|declin)"),
    ("correlations", r"correlat|move together|hidden"),
    ("overexposed", r"overexpos|concentrat|exposure|too much"),
    ("analyze", r"analy[sz]e|overview|summary|how risky"),
]
HELP = """Questions I can answer with numbers (portfolio: --portfolio paper-longterm | paper-daytrade | demo:1-6 | <input note>):
  Analyze my portfolio. / Where am I overexposed? / Show my hidden correlations.
  What happens if the S&P 500 drops 20%? / What happens if semiconductor stocks fall 35%?
  How could I lower my expected drawdown? / Compare my portfolio with a more defensive allocation.
  What would a protective put cost? / Which holdings contribute most to downside risk?
  Compare hedging versus reducing positions."""


def route(q: str) -> str:
    ql = q.lower()
    for name, rx in INTENTS:
        if re.search(rx, ql):
            return name
    return "help"


def answer(q: str, port: D.Portfolio) -> str:
    intent = route(q)
    if intent == "help":
        return HELP
    m = E.Model(port)
    V = port.total_value
    L = [f"[{intent}] {port.name}, as of {port.as_of or 'n/a'}; prices {m.window['from']} to {m.window['to']}"]
    if m.proxies:
        L.append("proxies: " + "; ".join(m.proxies))
    if intent == "analyze":
        h = m.history()
        a = SC.conditional(m, {E.MKT: -0.20}, "stress weeks (S&P 500 >10% below its 1-year high), all history")
        loss = sum(m.w[t] * a["per_holding"][t] for t in m.names)
        L += [f"volatility {pct(m.port_vol)} a year (market {pct(m.mkt_vol)}), beta {m.port_beta:.2f}",
              f"largest risk shares: " + ", ".join(f"{t} {pct(v, 0)}" for t, v in m.rc_pct.sort_values(ascending=False).items() if v > 0.01),
              f"S&P 500 -20% (stress co-movement): portfolio {pct(loss, 1, True)}" + (f" ({usd(loss * V)})" if V else ""),
              f"worst historical fall since {h['from'][:4]}: {pct(h['full']['max_drawdown'])} ({h['full']['peak']} to {h['full']['trough']})"]
    elif intent == "overexposed":
        c = m.concentration()
        L += ["by asset class: " + ", ".join(f"{k} {pct(v, 0)}" for k, v in c["groups"]["asset_class"].items()),
              f"effective holdings: {c['effective_n']:.1f} by weight, {c['effective_n_risk']:.1f} by risk",
              "share of risk: " + ", ".join(f"{t} {pct(v, 0)}" for t, v in m.rc_pct.sort_values(ascending=False).items())]
        f = m.factors()["loadings"]["PORTFOLIO"]
        sig = [f"{k} {v:+.2f}" for k, v in f["beta"].items() if abs(f["t"][k]) >= 2]
        L.append("significant factor exposures: " + (", ".join(sig) or "none"))
    elif intent == "correlations":
        c = m.correlations()
        for k, p in sorted(c["pairs"].items(), key=lambda kv: -kv[1]["full"]):
            L.append(f"{k}: {p['full']:.2f} normally, {p['downside']:.2f} on the worst 10% of days, "
                     f"{p['stress']:.2f} in stress" if p["stress"] is not None else f"{k}: {p['full']:.2f}")
        L += ["clusters: " + "; ".join(f"[{', '.join(k['members'])}] risk {pct(k['risk_share'], 0)}" for k in m.clusters())]
    elif intent == "shock":
        mv = re.search(r"(\d+(?:\.\d+)?)\s*%", q)
        move = -float(mv.group(1)) / 100
        inst = next((v for k, v in SC.KEYWORDS.items() if k in q.lower()), E.MKT)
        if inst == E.MKT:
            for s in SC.custom_shock(m, E.MKT, move, V):
                L.append(f"{s['name']}: portfolio {pct(s['loss'], 1, True)}" + (f" ({usd(s['loss_$'])})" if V else "") +
                         "; " + ", ".join(f"{t} {pct(x, 1, True)}" for t, x in s["per_holding"].items()))
            for s in SC.historical_analogs(m, value=V):
                L.append(f"{s['name']}: portfolio {pct(s['loss'], 1, True)}, scaled to a {abs(move):.0%} fall {pct(s['loss'] * move / s['market_fall'], 1, True)}")
        else:
            for s in SC.custom_shock(m, inst, move, V):
                L.append(f"{s['name']}: portfolio {pct(s['loss'], 1, True)}" + (f" ({usd(s['loss_$'])})" if V else "") +
                         f"; implied S&P 500 {pct(s['market_move'], 1, True)}; " + ", ".join(f"{t} {pct(x, 1, True)}" for t, x in s["per_holding"].items()))
        L.append("estimates from past co-movement, not predictions")
    elif intent in ("drawdown", "defensive"):
        cands = RB.evaluate(RB.menu_model(port), V)
        for c in cands:
            L.append(f"{c['name']}: vol {pct(c['vol'])}, beta {c['beta']:.2f}, S&P -20% (stress) {pct(c['stress_loss_A'], 1, True)}, "
                     f"2008 {pct(c['scenarios']['2008'], 0, True)}, historical worst fall {pct(c['hist_max_drawdown'], 0)}, "
                     f"turnover {pct(c['turnover'], 0)}" + (f" — {c['verdict']}" if "verdict" in c else ""))
            L.append("   " + ", ".join(f"{t} {pct(x, 0)}" for t, x in c["weights"].items()))
    elif intent == "contributors":
        a = SC.conditional(m, {E.MKT: -0.20}, "stress weeks (S&P 500 >10% below its 1-year high), all history")
        L += [f"{t}: weight {pct(m.w[t])}, share of volatility {pct(m.rc_pct[t], 0)}, loss in S&P -20% (stress) "
              f"{pct(m.w[t] * a['per_holding'][t], 2, True)} of the portfolio" for t in m.rc_pct.sort_values(ascending=False).index]
    elif intent in ("put_cost", "hedge_vs_reduce"):
        h = H.plan(m, V)
        L.append(h["rounding_note"])
        for o in h["options"]:
            L.append(f"{o['name']}: model premium {o['premium_per_share']:.2f} per share ({pct(o['cost_pct_of_spy'], 2)} of SPY) x {o['contracts']} "
                     f"contract(s) = {usd(o['cost_$'])} per quarter; portfolio at S&P -20%: {pct(o['outcomes']['-20%']['hedged'], 1, True)} "
                     f"vs {pct(o['outcomes']['-20%']['unhedged'], 1, True)} unhedged")
        if intent == "hedge_vs_reduce":
            cands = RB.evaluate(RB.menu_model(port), V)
            for c in cands[1:]:
                L.append(f"{c['name']}: S&P -20% {pct(-0.2 * c['beta'], 1, True)}, one-off cost {usd(c['trade_cost_$'])}, no ongoing premium")
            rp = H.replay()["rows"]
            L.append(f"history 1993-2026: S&P only {pct(rp['S&P 500 only']['cagr'])}/yr; with rolling 95% puts {pct(rp['Protective put 95%']['cagr'])}/yr")
        L.append("model prices from VIX and T-bill data, not quotes")
    return "\n".join(L)


# ---------------------------------------------------------------- report

def build_report(input_paths: List[str], include_demos: bool = True) -> (str, dict):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lt = D.from_alpaca_snapshot()
    dt = D.from_daytrade_state()
    r = RP.full_analysis(lt)
    rv = r["review"]
    m = r["model"]
    cfg = json.loads((D.ROOT / "state" / "strategy_config.json").read_text())["bots"]
    L = ["---", "categories:", '  - "[[Research]]"', "tags:", "  - risk", "  - financial-brain-42", f"updated: {now}",
         "source: tools/risk42 (repo branch claude-3/fb42)", "---", "# Portfolio Risk and Crash Protection", "",
         "> [!important] Research and decision support only",
         "> Nothing here places, changes or cancels an order, buys an option, or changes a bot's strategy. Paper-strategy changes need "
         "independent validation and your written approval (PLAYBOOK section 13).", "",
         f"**Data freshness:** prices to {m.window['to']} (Yahoo Finance daily, adjusted for splits and dividends, in the repo's "
         f"data folder); account snapshot {lt.as_of}; VIX {r['hedge']['inputs']['vix_date']}. **Independent review:** "
         f"{len(rv['rows'])} checks, {rv['fails']} failed, {rv['warnings']} warnings. Built {now}.", "",
         "## Portfolios on record", ""]
    rows = [[lt.name, usd(lt.total_value), lt.as_of, "analysed below"],
            [dt.name, usd(dt.total_value), dt.as_of, "cash only between sessions (see below)"]]
    owner = []
    for pth in input_paths:
        try:
            p = D.from_markdown(Path(pth))
            if not p.holdings:
                rows.append([f"Manual what-if portfolio ([[Portfolio Input]])", "—", "—", "empty (optional)"])
                continue
            errs = p.validate()
            if errs:
                rows.append([p.name, usd(p.total_value), "—", "rejected: " + "; ".join(errs)])
                continue
            owner.append(RP.full_analysis(p))
            rows.append([p.account, usd(p.total_value) if p.total_value else "allocation only", p.as_of,
                         "analysed below" + ("" if p.total_value else " (percentages only; add the total value for dollar figures)")])
        except Exception as e:  # noqa: BLE001
            rows.append([pth, "—", "—", f"could not analyse: {e}"])
    L += table(["Portfolio", "Value", "As of", "Status"], rows)
    lt_cfg = cfg.get("long-term", {})
    L += [f"> [!note] The long-term bot switched to its **{lt_cfg.get('mode', '?')}** paper policy on {lt_cfg.get('since', '?')[:10]} "
          "(state/strategy_config.json). It sells into its T-bill fund at its next run, so the holdings below are expected to become "
          "almost all T-bills. This analysis measures the account as it stood at the snapshot.", ""]
    for o in owner:
        L += RP.portfolio_section(o, f"Your account: {o['model'].port.account}")
        L += RP.scenario_section(o) + RP.weakness_section(o) + RP.candidate_section(o) + RP.hedge_section(o) + RP.comparison_section(o) + RP.review_section(o["review"])
    L += RP.portfolio_section(r, "Long-term paper account")
    L += RP.scenario_section(r) + RP.weakness_section(r) + RP.candidate_section(r) + RP.hedge_section(r) + RP.comparison_section(r)
    L += RP.review_section(rv)
    # day trader and the bots
    L += ["## Day-trading paper account and trade checks", "",
          f"{dt.name}: {usd(dt.total_value)} at the {dt.as_of}. " + " ".join(dt.notes) + " The two accounts are separate; "
          "nothing is assumed shared. A trade check shows what a new paper position would add to an account's risk:", ""]
    tc_rows = []
    for sym in ("SPY", "QQQ"):
        tc = check_trade(sym, 20_000, dt, other=lt)
        oc = tc["other_account"]["corr_with_its_holdings"]
        tc_rows.append([f"{sym} $20,000", pct(tc["vol_before"]), pct(tc["vol_after"]), f"{tc['beta_after']:.2f}",
                        ", ".join(f"{k} {v:.2f}" for k, v in oc.items()), "; ".join(tc["warnings"]) or "none"])
    L += table(["Candidate (day-trading account)", "Account vol before", "After", "Beta after", "Correlation with long-term holdings (other account)", "Warnings"], tc_rows)
    L += ["The bots are not wired to this check: changing how they pick trades is a rule change for you to approve. "
          "It is offered to the day trader and the Trading Opportunity Agent (41.0) through the coordination handoff.", ""]
    if include_demos:
        L += demo_section()
    L += ["## Ask the agent", "", "In any Claude chat with the repo: `python -m tools.risk42 ask \"<question>\" --portfolio paper-longterm` "
          "(or `paper-daytrade`, `demo:1`…`demo:6`, or the path of your filled [[Portfolio Input]] note).", "", "```", HELP, "```", "",
          "## Data and limitations", "",
          "- Prices: Yahoo Finance daily closes in `data/history.csv` and `data/universe.csv`, adjusted for splits and dividends; US dollars. "
          "No intraday, bid/ask or volume data, so liquidity figures are assumptions.",
          "- Correlations and betas use synchronized daily returns over 10 years; factor regressions use weekly returns. Past co-movement "
          "is not stable: the stock-bond link flipped in 2022.",
          "- PDBC and SGOV use their own prices (data/risk42_extra.csv, Yahoo, fetched on GitHub) where they exist, and DBC and BIL before "
          "PDBC's 2014 and SGOV's 2020 launch. Sector and tech exposure inside broad funds is measured statistically; no look-through holdings.",
          "- Option prices are Black-Scholes model values from the VIX (a 30-day measure) used for 3-month options, plus an assumed skew. "
          "They are not quotes. Futures margin is not in the data.",
          "- No return forecasts are made. Historical returns and Sharpe ratios are records of the past.",
          "- Scope: the bots' Alpaca paper accounts and the records in this vault and the repo only; no personal brokerage connections. Anything you type into [[Portfolio Input]] stays in this vault and never goes to the public repo.", ""]
    return "\n".join(L), RP.to_json(r)


def demo_section() -> List[str]:
    L = ["## Demonstrations (hypothetical portfolios, not your holdings)", ""]
    rows = []
    for k in DEMOS:
        p = demo_portfolio(k)
        try:
            m = E.Model(p)
            a = SC.conditional(m, {E.MKT: -0.20}, "stress weeks (S&P 500 >10% below its 1-year high), all history")
            loss = sum(m.w[t] * a["per_holding"][t] for t in m.names)
            hedged = loss + SC.hedge_effect(m, -0.20)["pnl"] if p.overlays else None
            cl = m.clusters()
            big = max(cl, key=lambda c: c["risk_share"])
            h = m.history()
            rows.append([f"{k}. {p.name}", ", ".join(f"{t} {pct(x, 0)}" for t, x in p.weights.items()), pct(m.port_vol), f"{m.port_beta:.2f}",
                         pct(loss, 1, True) + (f" → {pct(hedged, 1, True)} with the put" if hedged is not None else ""),
                         f"[{', '.join(big['members'])}] {pct(big['risk_share'], 0)} of risk" + (f", avg corr {big['avg_corr']:.2f}" if big.get("avg_corr") and len(big["members"]) > 1 else ""),
                         f"{pct(h['full']['max_drawdown'], 0)} since {h['from'][:4]}"])
        except (E.MissingData, ValueError) as e:
            rows.append([f"{k}. {p.name}", ", ".join(f"{t} {pct(x, 0)}" for t, x in p.weights.items()), "refused", "", "", str(e), ""])
    L += table(["Demo", "Weights", "Volatility", "Beta", "S&P −20% (stress)", "Biggest cluster", "Worst historical fall"], rows)
    return L


# ---------------------------------------------------------------- cli

def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m tools.risk42")
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("ask"); a.add_argument("question"); a.add_argument("--portfolio", default="paper-longterm")
    a = sp.add_parser("report"); a.add_argument("--input", action="append", default=[]); a.add_argument("--out"); a.add_argument("--json")
    a.add_argument("--no-demos", action="store_true")
    a = sp.add_parser("check-trade"); a.add_argument("--symbol", required=True); a.add_argument("--notional", type=float, required=True)
    a.add_argument("--portfolio", default="paper-daytrade")
    sp.add_parser("demo")
    a = sp.add_parser("scenario"); a.add_argument("--portfolio", default="paper-longterm")
    args = ap.parse_args(argv)
    if args.cmd == "ask":
        print(answer(args.question, load_portfolio(args.portfolio)))
    elif args.cmd == "check-trade":
        print(json.dumps(check_trade(args.symbol, args.notional, load_portfolio(args.portfolio)), indent=1, default=float))
    elif args.cmd == "demo":
        print("\n".join(demo_section()))
    elif args.cmd == "scenario":
        p = load_portfolio(args.portfolio)
        for s in SC.scenario_set(E.Model(p), value=p.total_value):
            print(f"{s['name']}: {pct(s['loss'], 1, True)} {usd(s.get('loss_$'))}")
    elif args.cmd == "report":
        md, js = build_report(args.input, not args.no_demos)
        if args.out:
            Path(args.out).write_text(md)
            print("wrote", args.out)
        else:
            print(md)
        if args.json:
            Path(args.json).write_text(json.dumps(js, indent=1, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o)))
            print("wrote", args.json)


if __name__ == "__main__":
    main()
