"""Builds the Obsidian dashboard 'Company/00 - Portfolio Risk and Crash Protection.md' and the JSON record."""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from . import data as D, engine as E, hedges as H, rebalance as RB, review as RV, scenarios as SC


def pct(x, d=1, sign=False):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "—"
    x = float(x)
    if abs(x) < 0.5 * 10 ** -(d + 2):
        x = 0.0
    return f"{x:+.{d}%}" if sign else f"{x:.{d}%}"


def usd(x):
    return "—" if x is None else (f"−${abs(x):,.0f}" if x < 0 else f"${x:,.0f}")


def table(head: List[str], rows: List[List]) -> List[str]:
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out + [""]


def full_analysis(port: D.Portfolio, with_candidates: bool = True, with_hedges: bool = True) -> dict:
    m = E.Model(port)
    value = port.total_value
    res = {"model": m, "value": value, "scen": SC.scenario_set(m, value=value), "corr": m.correlations(),
           "clusters": m.clusters(), "regimes": m.vol_regimes(), "factors": m.factors(), "conc": m.concentration(),
           "var": m.var_es(value), "hist": m.history(), "liq": m.liquidity(value)}
    res["hedge"] = H.plan(m, value) if with_hedges else None
    res["cands"] = RB.evaluate(RB.menu_model(port), value) if with_candidates else None
    res["review"] = RV.review(m, res["scen"], res["hedge"], res["cands"])
    res["weak"] = weaknesses(res)
    return res


def weaknesses(r: dict) -> List[dict]:
    m, out = r["model"], []
    rc = m.rc_pct.sort_values(ascending=False)
    top, share = rc.index[0], float(rc.iloc[0])
    broad = D.classify(top)["sector"].startswith("Diversified")
    if share > 0.5 and broad:
        out.append({"kind": "Market risk", "title": f"{top} carries {share:.0%} of the risk: it is the broad stock market",
                    "positions": [top], "evidence": f"weight {m.w[top]:.0%}, volatility {m.vol[top]:.0%}, beta {m.beta[top]:.2f}; "
                    f"worst fall since {r['hist']['from'][:4]} {r['hist']['full']['max_drawdown']:.0%}",
                    "worse": "a broad fund is diversified across companies but not across the market's own falls",
                    "diversifiable": "not within stocks; only by adding other asset classes",
                    "options": "keep it with a long horizon, or add bonds/T-bills (candidates C, D, E)",
                    "tradeoff": "other assets have earned less over long periods", "score": share})
    elif share > 0.5:
        a = next(s for s in r["scen"] if s["name"].startswith("A.") and "stress" in s["name"])
        out.append({"kind": "Portfolio construction", "title": f"{top} carries {share:.0%} of the portfolio's risk",
                    "positions": [top], "evidence": f"weight {m.w[top]:.0%}, volatility {m.vol[top]:.0%}, beta {m.beta[top]:.2f}; "
                    f"in scenario A (stress) it falls {a['per_holding'][top]:+.0%}, {a['contrib'][top]/a['loss']:.0%} of the loss",
                    "worse": "its correlation with the S&P 500 rises in stress (see correlations)",
                    "diversifiable": "yes: the risk is concentrated in one fund, not in the market as a whole",
                    "options": "cap it (candidate B) or balance risk (candidate D)", "tradeoff": "less exposure to that asset's recoveries",
                    "score": share})
    groups = r["conc"]["groups"]["asset_class"]
    for k, v in groups.items():
        if k not in ("Cash", "Cash-like") and v > 0.35:
            out.append({"kind": "Portfolio construction", "title": f"{v:.0%} in one asset class ({k})", "positions":
                        [t for t in m.names if D.classify(t)["asset_class"] == k], "evidence": "fund mandates",
                        "worse": "one shock (rates, a sector slump) hits all of it at once", "diversifiable": "yes",
                        "options": "spread across asset classes (candidates B, D, E)", "tradeoff": "turnover and possible taxes in a real account",
                        "score": v * 0.9})
    for pair, p in r["corr"]["pairs"].items():
        if p["stress"] is not None and p["stress"] - p["full"] > 0.15:
            out.append({"kind": "Market risk", "title": f"{pair}: diversification weakens in stress",
                        "positions": pair.split("/"), "evidence": f"correlation {p['full']:.2f} over 10 years, {p['stress']:.2f} on stress days, "
                        f"{p['downside']:.2f} on the worst 10% of market days; 3-month range {p['min']:.2f} to {p['max']:.2f}",
                        "worse": "exactly when protection is needed", "diversifiable": "partly",
                        "options": "add assets whose stress correlation stays low (Treasuries before 2021, T-bills, gold)",
                        "tradeoff": "those assets have their own failure cases (see D1)", "score": 0.4 + p["stress"] - p["full"]})
    d1 = next((s for s in r["scen"] if s["name"].startswith("D1")), None)
    d2 = next((s for s in r["scen"] if s["name"].startswith("D2")), None)
    if d1 and d2 and d1["loss"] < -0.02:
        out.append({"kind": "Market risk", "title": "Interest-rate shock: losses if stocks and bonds fall together",
                    "positions": [t for t in m.names if abs(d1["per_holding"][t]) > 0.03],
                    "evidence": f"IEF -10%: {pct(d1['loss'], 1, True)} with 2022 co-movement, {pct(d2['loss'], 1, True)} with pre-2021 co-movement",
                    "worse": "if inflation stays high, the 2022 pattern applies", "diversifiable": "partly",
                    "options": "T-bills, shorter duration, inflation-linked bonds", "tradeoff": "less protection in a deflationary crash",
                    "score": -d1["loss"] * 3})
    if m.proxies:
        out.append({"kind": "Data uncertainty", "title": "Some holdings are measured through proxies", "positions": [p.split()[0] for p in m.proxies],
                    "evidence": "; ".join(m.proxies), "worse": "a proxy can drift from the real fund (index rules, costs)",
                    "diversifiable": "n/a", "options": "add the funds' own price history to data/history.csv", "tradeoff": "none", "score": 0.2})
    hg = r.get("hedge")
    if hg and hg["coverage"] > 1.5:
        out.append({"kind": "Portfolio construction", "title": "Too small for index-option hedges", "positions": [],
                    "evidence": hg["rounding_note"], "worse": "—", "diversifiable": "n/a",
                    "options": "diversify or hold more T-bills instead", "tradeoff": "—", "score": 0.15})
    return sorted(out, key=lambda w: -w["score"])


def portfolio_section(r: dict, title: str, level: str = "##") -> List[str]:
    m, value, L = r["model"], r["value"], []
    p = m.port
    L += [f"{level} {title}", "", f"Source: {p.source}. As of {p.as_of}." + (" **Hypothetical.**" if p.hypothetical else ""), ""]
    for n in p.notes:
        L += [f"> [!note] {n}", ""]
    rows = []
    for h in p.holdings:
        c = D.classify(h.ticker)
        unreal = (h.value - h.cost_basis) if (h.value is not None and h.cost_basis) else None
        rows.append([h.ticker, pct(h.weight), usd(h.value), f"{h.shares:,.2f}" if h.shares else "—", usd(h.cost_basis),
                     usd(unreal), c["asset_class"], c["sector"], D.resolve(h.ticker)[0] if D.resolve(h.ticker)[1] else ""])
    L += ["**Allocations** (weights reconcile to " + pct(sum(m.w.values()), 2) + ")", ""]
    L += table(["Holding", "Weight", "Value", "Shares", "Cost basis", "Unrealized", "Asset class", "Sector (mandate)", "Measured with"], rows)
    conc = r["conc"]
    L += [f"**Concentration:** largest holding {conc['largest'][0][0]} {pct(conc['largest'][0][1])}; effective number of holdings "
          f"{conc['effective_n']:.1f} by weight but **{conc['effective_n_risk']:.1f} by risk**; diversification ratio "
          f"{conc['diversification_ratio']:.2f} (1.0 = no diversification benefit).", ""]
    L += ["**Exposure by fund mandate**", ""]
    g = conc["groups"]
    L += table(["Dimension", "Breakdown"], [[lab, ", ".join(f"{k} {pct(v, 0)}" for k, v in g[key].items() if k != "-")
                                            or "—"] for lab, key in (("Asset class", "asset_class"), ("Sector", "sector"),
                                            ("Region", "region"), ("Currency", "currency"), ("Size", "size"), ("Style", "style"))])
    f = r["factors"]
    lp = f["loadings"]["PORTFOLIO"]
    L += [f"**Statistical factor exposures** (weekly regression, {f['weeks']} weeks, {f['from']} to {f['to']}; "
          f"R² {lp['r2']:.0%}). These are measured co-movements, not business relationships. |t| ≥ 2 marked ✱.", ""]
    rows = []
    def cell(ld, fac):
        b, t = ld["beta"][fac], ld["t"][fac]
        if ld["r2"] > 0.999:
            return "is a factor" if abs(b) > 0.99 else ""
        return f"{b:+.2f}{' ✱' if abs(t) >= 2 and abs(b) >= 0.005 else ''}"
    for fac in f["factors"]:
        rows.append([fac, cell(lp, fac)] + [cell(f["loadings"][t], fac) for t in m.risky()])
    L += table(["Factor", "Portfolio"] + m.risky(), rows)
    L += ["Rates row: return for a +1 percentage-point move in the 10-year yield (negative = loses when rates rise).", ""]
    # risk
    h = r["hist"]
    L += [f"### Risk ({m.window['from']} to {m.window['to']}, {m.window['days']} daily returns)", ""]
    L += table(["Measure", "Value", "Note"], [
        ["Volatility (annualized)", pct(m.port_vol), f"market (SPY) {pct(m.mkt_vol)}; shrunk-covariance check {pct(m.port_vol_shrunk)}"],
        ["Beta to the S&P 500", f"{m.port_beta:.2f}", f"down days {float(m.beta_down @ m.wvec):.2f}; stress days {float(np.nansum(m.beta_stress.fillna(m.beta).values * m.wvec)):.2f}"],
        ["Max drawdown, last 10 years", pct(h["window"]["max_drawdown"]), f"{h['window']['peak']} to {h['window']['trough']}"],
        [f"Max drawdown since {h['from'][:4]}", pct(h["full"]["max_drawdown"]), f"{h['full']['peak']} to {h['full']['trough']}, recovered {h['full']['recovered'] or 'not yet'}"],
        ["Downside deviation", pct(h["downside_dev"]), "annualized, below zero"],
        [f"Historical return {h['from'][:4]}-{h['to'][:4]}", pct(h["cagr"]), "constant weights; a record, not a forecast"],
        ["Historical Sharpe ratio", f"{h['sharpe_historical']:.2f}" if h["sharpe_historical"] is not None else "—",
         f"{h['years']} years, T-bill rate as risk-free; not a forecast"],
        ["Liquidity: cost to sell everything", f"{pct(r['liq']['normal_cost'], 2)} normal / {pct(r['liq']['stress_cost'], 2)} stress",
         f"{usd(r['liq']['normal_$'])} / {usd(r['liq']['stress_$'])}; assumed spreads"],
    ])
    L += table(["Value at Risk / expected shortfall (historical)", "VaR", "ES", "VaR $", "ES $"],
               [[k, pct(v["VaR"], 2), pct(v["ES"], 2), usd(v.get("VaR_$")), usd(v.get("ES_$"))] for k, v in r["var"].items()])
    L += ["**Where the risk comes from**", ""]
    L += table(["Holding", "Weight", "Volatility", "Beta", "Stress beta", "Marginal risk", "Share of risk"],
               [[t, pct(m.w[t]), pct(m.vol[t]), f"{m.beta[t]:.2f}", f"{m.beta_stress[t]:.2f}" if math.isfinite(m.beta_stress[t]) else "—",
                 pct(m.mcr[t]), f"**{pct(m.rc_pct[t], 0)}**"] for t in m.names])
    # correlations
    c = r["corr"]
    rk = c["names"]
    if len(rk) >= 2:
        L += [f"### Hidden correlations", ""]
        L += [f"Daily returns, {m.window['from']} to {m.window['to']}. Downside = the worst 10% of S&P 500 days ({c['n_down']}); "
              f"stress = days the S&P 500 was >10% below its 1-year high ({c['n_stress']}).", ""]
        L += table([""] + rk, [[a] + [f"{c['full'].loc[a, b]:.2f}" for b in rk] for a in rk])
        L += table(["Pair", "10 years", "Worst 10% days", "Stress days", "3-month low", "3-month high", "Latest 3 months"],
                   [[k, f"{p['full']:.2f}", f"{p['downside']:.2f}", f"{p['stress']:.2f}" if p["stress"] is not None else "—",
                     f"{p['min']:.2f}", f"{p['max']:.2f}", f"{p['last']:.2f}"] for k, p in sorted(c["pairs"].items(), key=lambda kv: -kv[1]["full"])[:12]])
    L += table(["Holding", "Correlation with S&P 500", "Worst 10% days", "Stress days"],
               [[t, f"{v['full']:.2f}", f"{v['down_days']:.2f}", f"{v['stress']:.2f}" if v["stress"] is not None else "—"]
                for t, v in c["with_market"].items()])
    L += ["**Clusters** (average correlation ≥ 0.6 counts as one bet)", ""]
    L += table(["Cluster", "Average correlation", "Weight", "Share of risk"],
               [[", ".join(k["members"]), "cash-like" if k.get("cash_like") else (f"{k['avg_corr']:.2f}" if len(k["members"]) > 1 else "single"),
                 pct(k["weight"]), pct(k["risk_share"], 0)] for k in r["clusters"]])
    L += table(["Volatility regime (VIX the day before)", "Days", "Portfolio volatility", "Market volatility", "Average correlation between holdings"],
               [[g["regime"], g["days"], pct(g.get("port_vol")), pct(g.get("mkt_vol")),
                 f"{g['avg_pair_corr']:.2f}" if g.get("avg_pair_corr") is not None else "—"] for g in r["regimes"]])
    return L


def scenario_section(r: dict) -> List[str]:
    L = ["### Crash and stress scenarios", "",
         "> [!warning] Scenario estimates, not predictions",
         "> A 20% fall in the S&P 500 is not a 20% fall in this portfolio: each holding moves by its own measured link to the market. "
         "Linear estimates miss the non-linear tails of real crashes.", ""]
    rows = []
    for s in r["scen"]:
        worst = min(s["contrib"].items(), key=lambda kv: kv[1])
        rows.append([s["name"], f"**{pct(s['loss'], 1, True)}**", usd(s.get("loss_$")),
                     f"{worst[0]} {pct(worst[1], 1, True)}", pct(s["cash_effect"]["loss_on_invested_part"], 1, True),
                     pct(s.get("scaled_to_20"), 1, True) if "scaled_to_20" in s else "",
                     pct(s["correlation_effect"]["spillover_through_correlation"], 1, True) if s.get("correlation_effect") else "",
                     pct(s["loss_after_hedges"], 1, True) if "loss_after_hedges" in s else ""])
    L += table(["Scenario", "Portfolio", "$", "Biggest contributor", "Loss on the invested part", "History scaled to a 20% fall",
                "Via correlation", "After hedges"], rows)
    for s in r["scen"]:
        if s["method"] == "historical replay":
            continue
        L += [f"> [!example]- {s['name']}", f"> Method: {s['method']}. Assumptions: " + "; ".join(a for a in s["assumptions"] if a) + ".",
              "> Limitations: " + "; ".join(s["limitations"]) + ".",
              "> " + ", ".join(f"{t} {pct(v, 1, True)}" for t, v in s["per_holding"].items()) + " (holding moves)",
              "> By asset class: " + ", ".join(f"{k} {pct(v, 1, True)}" for k, v in s["by_asset_class"].items()) +
              (f". Exit cost {pct(s['exit_cost'], 2)}." if "exit_cost" in s else "."), ""]
    if not r["model"].port.overlays:
        L += ["**Existing hedges:** none. This portfolio holds no options or futures; T-bills and cash (if any) are the only "
              "buffer, and their effect is in the 'Loss on the invested part' column.", ""]
    ref = SC.reference_2022()
    L += ["Reference, 3 Jan to 12 Oct 2022 (from the price files): " + ", ".join(f"{k} {pct(v, 0, True)}" for k, v in ref.items()) + ".", ""]
    return L


def weakness_section(r: dict) -> List[str]:
    L = ["### Biggest weaknesses (ranked)", ""]
    for i, w in enumerate(r["weak"], 1):
        L += [f"{i}. **{w['title']}** ({w['kind']}). Positions: {', '.join(w['positions']) or '—'}.",
              f"   - Evidence: {w['evidence']}.", f"   - In a downturn: {w['worse']}. Diversifiable: {w['diversifiable']}.",
              f"   - Ways to reduce it: {w['options']}. Trade-off: {w['tradeoff']}.", ""]
    if not r["weak"]:
        L += ["No weakness crossed the reporting thresholds.", ""]
    return L


def candidate_section(r: dict) -> List[str]:
    cands = r["cands"]
    if not cands:
        return []
    L = ["### Rebalancing candidates (research only; nothing is traded)", "",
         "Built from risk alone: no return forecasts. Menu: current holdings plus SPY, EFA, IEF, TLT, GLD, VNQ, DBC, T-bills. "
         f"Costs at {RB.COST_BPS} bp per side (02 - Risk Limits). Historical figures are a record of {cands[0]['hist_from'][:4]} onward, not forecasts.", ""]
    names = [c["name"] for c in cands]
    alltick = sorted({t for c in cands for t in c["weights"]}, key=lambda t: -max(c["weights"].get(t, 0) for c in cands))
    rows = [[t] + [pct(c["weights"].get(t, 0), 0) if c["weights"].get(t, 0) > 0.0005 else "" for c in cands] for t in alltick]
    L += table(["Weight"] + names, rows)
    def r_(lab, f):
        return [lab] + [f(c) for c in cands]
    rows = [r_("Volatility", lambda c: pct(c["vol"])), r_("Beta", lambda c: f"{c['beta']:.2f}"),
            r_("Effective holdings", lambda c: f"{c['effective_n']:.1f}"), r_("Largest risk share", lambda c: pct(c["risk_share_max"], 0)),
            r_("Diversification ratio", lambda c: f"{c['diversification_ratio']:.2f}" if c["diversification_ratio"] else "—")]
    for k in cands[0]["scenarios"]:
        rows.append(r_(f"Scenario {k}", lambda c, k=k: pct(c["scenarios"][k], 1, True)))
    rows += [r_("Historical return / yr", lambda c: pct(c["hist_cagr"])), r_("Historical worst fall", lambda c: pct(c["hist_max_drawdown"])),
             r_("Turnover", lambda c: pct(c["turnover"], 0)), r_("Trading cost", lambda c: usd(c["trade_cost_$"]) if c["trade_cost_$"] is not None else pct(c["trade_cost_share"], 2)),
             r_("Robustness: lower risk in resamples", lambda c: pct(c["robustness"]["share_both"], 0) if "robustness" in c else "—"),
             r_("Verdict", lambda c: c.get("verdict", "baseline").split(":")[0])]
    L += table([""] + names, rows)
    L += ["**Tax to investigate before any real trade:** paper accounts have no tax. Inside a US Roth IRA, trades are not taxed in the US; "
          "if you are taxed elsewhere (the risk-limits note mentions Italy's 26%), check how that country treats the account. "
          "In a taxable account, selling a winner realizes a gain and selling a loser can realize a deductible loss.", ""]
    return L


def hedge_section(r: dict) -> List[str]:
    h = r["hedge"]
    if not h:
        return []
    inp = h["inputs"]
    L = ["### Hedging research", "",
         "> [!caution] Model prices, not quotes",
         f"> Black-Scholes with SPY {inp['S']:.2f} ({inp['S_date']}), VIX {inp['vix']:.2%} ({inp['vix_date']}), T-bill {inp['r']:.2%} "
         f"({inp['r_date']}), dividend yield {inp['q']:.2%} (trailing year, from the price files). Assumed: 3-month options, skew "
         f"+{H.PUT_SKEW*100:.1f} vol points per 1% below spot, trading cost {H.OPTION_SPREAD:.0%} of premium. Real quotes will differ.", "",
         f"Portfolio beta {h['beta']:.2f} (stress {h['beta_stress']:.2f}); the S&P 500 explains {h['r2_vs_spy']:.0%} of its moves. "
         f"**Basis risk:** even a perfect index hedge leaves about ±{pct(h['basis_risk_1sd'])} (one standard deviation) over 3 months "
         f"that the hedge does not touch. {h['rounding_note']}." + (" **Dollar figures are per $100,000**: the account's value is not on record." if h["value_assumed"] else ""), ""]
    rows = []
    for o in h["options"]:
        rows.append([o["name"], f"{o['premium_per_share']:.2f} ({pct(o['cost_pct_of_spy'], 2)} of SPY)", o["contracts"], usd(o["notional"]),
                     usd(o["cost_$"]), pct(o["annualized_cost_share"], 2), o["max_protection_note"], o["collateral"]])
    L += table(["Structure", "Model premium per share", "Contracts", "Notional", "Cost per quarter", "Cost per year (portfolio)", "Protection", "Capital"], rows)
    moves = list(h["options"][0]["outcomes"])
    rows = [["Unhedged"] + [pct(h["options"][0]["outcomes"][k]["unhedged"], 1, True) for k in moves]]
    rows += [[o["name"]] + [pct(o["outcomes"][k]["hedged"], 1, True) for k in moves] for o in h["options"]]
    fu = h["futures"]
    rows.append([f"{fu['name']} ({fu['contracts']} of {fu['contracts_needed_exact']:.2f} needed)"] + [pct(fu["outcomes"][k]["hedged"], 1, True) for k in moves])
    rows.append([h["cash"]["name"]] + [pct(h["cash"]["outcomes"][k]["hedged"], 1, True) for k in moves])
    L += ["**Portfolio return at expiry for each S&P 500 move** (beta-based, before basis risk)", ""]
    L += table(["Hedge"] + [f"S&P {k}" for k in moves], rows)
    L += ["Volatility sensitivity of the model premium (share of SPY price): " + "; ".join(
        f"{k}: " + ", ".join(f"{n.split(' ')[0]} {n.split(' ')[-1]} {pct(v, 2)}" for n, v in d.items()) for k, d in h["sensitivity"].items()) + ".", ""]
    rp = h.get("replay") or H.replay()
    h["replay"] = rp
    L += [f"**What the hedges cost historically** (S&P 500, rolling 3-month hedges, {rp['from']} to {rp['to']}, {rp['quarters']} quarters)", ""]
    L += table(["Strategy", "Return / yr", "Volatility", "Worst quarter", "Best quarter", "Worst fall (quarter ends)"],
               [[k, pct(v["cagr"]), pct(v["vol"]), pct(v["worst_quarter"]), pct(v["best_quarter"]), pct(v["max_drawdown_quarterly"])]
                for k, v in rp["rows"].items()])
    L += [f"Note: {rp['note']}. Lesson: [[Rolling protective puts cost far more than they save in a long crash]].", ""]
    return L


def comparison_section(r: dict) -> List[str]:
    h, cands = r["hedge"], r["cands"] or []
    if not h:
        return []
    base = h["options"][0]["outcomes"]
    d = next((c for c in cands if c["name"].startswith("D.")), None)
    c = next((c for c in cands if c["name"].startswith("C.")), None)
    rp = h["replay"]["rows"]
    rows = [["Unhedged (current)", "none", pct(base["-20%"]["unhedged"], 1, True), pct(base["+20%"]["unhedged"], 1, True), "none", "none", "—"]]
    if c:
        rows.append(["Cash-heavy / defensive (candidate C)", f"turnover {pct(c['turnover'], 0)}, {usd(c['trade_cost_$']) if c['trade_cost_$'] is not None else pct(c['trade_cost_share'], 2)} once; gives up market gains",
                     pct(-0.20 * c["beta"], 1, True), pct(0.20 * c["beta"], 1, True), "low", "none", "strong, but also cuts gains"])
    if d:
        rows.append(["Diversified (candidate D)", f"turnover {pct(d['turnover'], 0)}, {usd(d['trade_cost_$']) if d['trade_cost_$'] is not None else pct(d['trade_cost_share'], 2)} once",
                     pct(-0.20 * d["beta"], 1, True), pct(0.20 * d["beta"], 1, True), "low", "none", "good if correlations hold; weaker in scenario E"])
    for o in h["options"]:
        nm = o["name"]
        k = next((x for x in rp if x.split()[0] == nm.split()[0] and x.split()[-1].rstrip("%") == nm.split()[-1].rstrip("%")), None)
        drag = f"; history: {pct(rp[k]['cagr'] - rp['S&P 500 only']['cagr'], 1, True)}/yr vs index" if k else ""
        rows.append([nm, f"{pct(o['annualized_cost_share'], 2)} of the portfolio a year (model){drag}", pct(o["outcomes"]["-20%"]["hedged"], 1, True),
                     pct(o["outcomes"]["+20%"]["hedged"], 1, True), "medium" if "Collar" not in nm else "high",
                     "options approval; premium in cash" if "Collar" not in nm else "options approval; shares cover the call",
                     "pays only below the strike, only until expiry; basis risk"])
    fu = h["futures"]
    rows.append([fu["name"], "no premium; carry built into the price", pct(fu["outcomes"]["-20%"]["hedged"], 1, True),
                 pct(fu["outcomes"]["+20%"]["hedged"], 1, True), "high", "futures account and margin", "linear both ways; contract too big for small accounts"])
    L = ["### Hedge comparison", "", "Outcome columns: portfolio return at expiry if the S&P 500 moves −20% or +20%, from beta (before basis risk).", ""]
    L += table(["Approach", "Cost", "S&P −20%", "S&P +20%", "Complexity", "Liquidity / capital needed", "Weak spots"], rows)
    L += ["**The trade-off, in numbers:** in the 1993-2026 replay a permanent 95% protective put cut the yearly return from "
          f"{pct(rp['S&P 500 only']['cagr'])} to {pct(rp['Protective put 95%']['cagr'])}; its worst quarter improved from "
          f"{pct(rp['S&P 500 only']['worst_quarter'])} to {pct(rp['Protective put 95%']['worst_quarter'])}, but the worst multi-quarter fall "
          f"barely changed ({pct(rp['S&P 500 only']['max_drawdown_quarterly'])} vs {pct(rp['Protective put 95%']['max_drawdown_quarterly'])}) "
          "because each new put is struck below an already lower price.", ""]
    return L


def review_section(rv: dict) -> List[str]:
    L = ["### Independent risk review", "", f"{len(rv['rows'])} checks, {rv['fails']} failed, {rv['warnings']} warnings ({rv['date']}).", ""]
    L += table(["Check", "Result", "Detail"], [[x["check"], {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️"}[x["result"]] + " " + x["result"], x["detail"]] for x in rv["rows"]])
    if rv["verdicts"]:
        L += table(["Proposal", "Verdict"], [[k, v] for k, v in rv["verdicts"].items()])
    L += [f"**Conclusion:** {rv['conclusion']}", ""]
    return L


def to_json(r: dict) -> dict:
    m = r["model"]
    clean = lambda x: None if x is None or (isinstance(x, float) and not math.isfinite(x)) else x
    return {"portfolio": m.port.name, "as_of": m.port.as_of, "value": r["value"], "weights": m.w, "window": m.window,
            "proxies": m.proxies, "vol": m.port_vol, "beta": m.port_beta, "risk_share": m.rc_pct.round(4).to_dict(),
            "var_es": r["var"], "history": {k: v for k, v in r["hist"].items()},
            "scenarios": [{"name": s["name"], "loss": s["loss"], "loss_$": s.get("loss_$")} for s in r["scen"]],
            "clusters": r["clusters"], "candidates": [{k: v for k, v in c.items() if k != "scenarios"} | {"scenarios": c["scenarios"]} for c in (r["cands"] or [])],
            "hedge": {k: v for k, v in (r["hedge"] or {}).items() if k in ("beta", "r2_vs_spy", "basis_risk_1sd", "rounding_note", "inputs")},
            "review": {"fails": r["review"]["fails"], "warnings": r["review"]["warnings"], "conclusion": r["review"]["conclusion"],
                       "verdicts": r["review"]["verdicts"]}}
