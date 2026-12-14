"""The vault note for market regimes: Research Loop/Market Regimes.md (generated; never edit by hand)."""
from __future__ import annotations

import json
from pathlib import Path

from . import ROOT, STUDY, WORDS, today

NOTE = ROOT / "Research Loop" / "Market Regimes.md"


def _pct(x, d=1):
    return "–" if x is None else f"{100 * x:.{d}f}%"


def _n(x, d=2):
    return "–" if x is None else f"{x:.{d}f}"


def write(path: Path = NOTE) -> str:
    t = today() or {}
    s = json.loads(STUDY.read_text()) if STUDY.exists() else {}
    L = ["---", "categories:", '  - "[[Research]]"', "type: regime-report", f"updated: {(t.get('built') or '')[:10]}",
         "generated: tools/regime/report.py", "tags:", "  - regime", "  - research-loop", "---", "",
         "# Market regimes", "",
         "> [!info] Description, not a signal",
         "> This note describes the market; no bot reads it to trade. Switching strategies or sizes by regime is a "
         "strategy change: it goes through the version gate and Oliver's approval (PLAYBOOK section 37).", ""]
    if t:
        L += [f"## Today: **{t['label']}** (close of {t['date']})", "",
              f"Hidden Markov model, filtered (uses no later data); in this regime since {t.get('since')}. "
              f"K-Means says **{t.get('kmeans_label')}** ({'agrees' if t.get('models_agree') else 'disagrees'}).", "",
              "| Regime | Probability |", "|---|---|"]
        L += [f"| {w} | {_pct(t['probabilities'].get(w))} |" for w in WORDS]
        L += ["", "| Feature | Today |", "|---|---|"]
        L += [f"| {k.replace('_', ' ')} | {v} |" for k, v in t["features"].items()]
        L += ["", f"Models fitted on {t['fit']['n_days']} days to {t['fit']['data_through']} (refit {t['fit']['refit']}; "
              "re-fitted every quarter on past data only).", "",
              "What each regime looked like in that fit (average features of the HMM state):", "",
              "| Regime | 1m return | 1m volatility | vs 200-day | sectors above 200-day | HYG − IEF 3m | VIX / VIX3M | share of days |",
              "|---|---|---|---|---|---|---|---|"]
        for w in WORDS:
            st = (t.get("state_means", {}).get("hmm", {}) or {}).get(w)
            if st:
                f = st["features"]
                L.append(f"| {w} | {f['spy_1m_return_pct']}% | {f['spy_1m_volatility_pct']}% | {f['spy_vs_200d_pct']}% | "
                         f"{f['sectors_above_200d_pct']:.0f}% | {f['hyg_minus_ief_3m_pct']}% | {f['vix_over_vix3m']} | {_pct(st['share_of_fit_days'], 0)} |")
        L.append("")
    L += ["## How it works", "",
          "- **Features** (daily, each from closes up to that day): S&P 500 one-month return and volatility, S&P 500 vs its "
          "200-day average (trend), share of the nine sector SPDRs above their 200-day average (breadth), HYG minus IEF "
          "three-month return (credit spreads, ETF proxy) and VIX over VIX3M (term structure).",
          "- **Models**: K-Means and a Gaussian hidden Markov model with four states, written in numpy, fitted on "
          "standardised features of every day before the refit date. Refits: the first trading day of each quarter "
          "from 2010; a fit is never redone (`state/regime/fits.json`).",
          "- **Words**: each state is named from its own averages: the most stressed one is *crash*, the most volatile "
          "of the rest *volatile*, the higher trend of the last two *calm uptrend*, the other *sideways*.",
          "- **Point in time**: the HMM's word for a day is its filtered probability (forward pass only); K-Means uses "
          "the nearest centre. Labels: `state/regime/labels.csv`; today: `state/regime/today.json`.", ""]
    if s:
        L += ["## Do strategies behave differently by regime?", "",
              f"Strategies: version 1 of the {len(s['strategies']) - 1} tested library strategies plus SPY bought and held; "
              "the regime known at the previous close; 2010-01 to 2025-11-28. Annual return over cash by regime (HMM):", "",
              "| Strategy | calm uptrend | sideways | volatile | crash | different? (Holm p) |", "|---|---|---|---|---|---|"]
        for name, v in s["methods"]["hmm"]["by_regime"].items():
            row = [_pct(v["all"][w]["annual_return_over_cash"]) + f" ({v['all'][w]['days']}d)" for w in WORDS]
            L.append(f"| {name} | " + " | ".join(row) + f" | {'yes' if v['shift_test']['different_by_regime'] else 'no'} ({_n(v['shift_test']['p_holm'], 3)}) |")
        km = sum(1 for v in s["methods"]["kmeans"]["by_regime"].values() if v["shift_test"]["different_by_regime"])
        hm = sum(1 for v in s["methods"]["hmm"]["by_regime"].values() if v["shift_test"]["different_by_regime"])
        sv = s["methods"]["hmm"]["by_regime"]["spy_hold"]["all"]
        L += ["", "SPY's annual volatility by regime (HMM): " + "; ".join(f"{w} {_pct(sv[w].get('annual_volatility'), 0)}" for w in WORDS)
              + f". The *crash* column has only {sv['crash']['days']} days, so its annualised numbers are noise.", ""]
        L += [f"Mean returns differ by regime beyond chance (999 circular shifts of the labels, Holm) for {hm} of "
              f"{len(s['strategies'])} with the HMM and {km} with K-Means. Volatility differs a lot by regime (that is how "
              "the regimes are built); average returns mostly do not, and the days after a *crash* or *volatile* "
              "label were on average the best days, not the worst (rebounds).", "",
              "## Does switching by regime beat always-on?", "",
              f"{s['trials']} comparisons, rules fixed on 2010-2020, judged out of sample (2021 to 2025-11-28) after "
              "costs; pass = Sharpe gain at least 0.1, Holm-corrected bootstrap p below 0.05, still ahead at 2x costs.", "",
              "| Model | Switch portfolio (regime: strategy) | Out-of-sample Sharpe vs always-on best | Holm p | vs SPY (CAGR) | Evidence harness |",
              "|---|---|---|---|---|---|"]
        for m in ("hmm", "kmeans"):
            sw = s["methods"][m]["switching"]["switch"]
            o = sw["out_of_sample"]
            pick = "; ".join(f"{w}: {sw['pick'][w] or 'cash'}" for w in WORDS)
            vs = sw["vs_spy"]["out_of_sample"]
            ev = (s.get("evidence") or {}).get(m) or {}
            L.append(f"| {m.upper()} | {pick} | {_n(o['switched']['sharpe_over_cash'])} vs {_n(o['always_on']['sharpe_over_cash'])} "
                     f"({sw['always_on']}) | {_n(o.get('p_holm'), 3)} | {_pct(vs['switched']['cagr'])} vs {_pct(vs['always_on']['cagr'])} | "
                     f"{ev.get('verdict', 'not run')} {ev.get('protocol_id', '')} |")
        for m in ("hmm", "kmeans"):
            B = s["methods"][m]["switching"]
            for kind, title in (("crash_off", "cash in crash"), ("regime_size", "sized by regime")):
                gains = [(k, v["out_of_sample"]["sharpe_gain"]) for k, v in B[kind].items() if v["out_of_sample"]["sharpe_gain"]]
                best = max(gains, key=lambda x: x[1]) if gains else None
                L.append(f"- {m.upper()}, {title}: best out-of-sample Sharpe gain "
                         f"{(best[0] + ' ' + _n(best[1])) if best else 'none (no change in exposure)'}; passes: "
                         f"{sum(1 for v in B[kind].values() if v.get('beats_always_on'))}")
        L += ["", f"**Result: {len(s['passes'])} of {s['trials']} switching rules beat always-on.** "
              + ("Nothing to propose." if not s["passes"] else "Candidates for the version gate: " + ", ".join(s["passes"])), ""]
        rp = s.get("replay_after_holdout") or {}
        if rp:
            L += ["Dec 2025 onward, replay only (decides nothing): " + "; ".join(
                f"{m.upper()} switch {_pct(v.get('switch_return'))} vs SPY {_pct(v.get('spy_return'))} ({v.get('days')} days)" for m, v in rp.items()), ""]
    L += ["## Related", "", "- [[00 - Research Loop]]", "- [[Strategy Library]]", "- [[A small sample cannot tell skill from luck]]", ""]
    text = "\n".join(L)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return text
