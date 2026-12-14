"""The vault note for the candlestick study, written from state/candles/results.json only."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from . import patterns as P
from .run import ALPHA, RESULTS, ROOT

NOTE = ROOT / "Research Loop" / "Candlestick Patterns.md"


def _bp(x: Optional[float]) -> str:
    return "n/a" if x is None else f"{x * 1e4:+.1f}"


def _p(x: Optional[float]) -> str:
    if x is None:
        return "n/a"
    return "<0.001" if x < 0.001 else f"{x:.3f}"


def _pct(x: Optional[float]) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def load(path: Path = RESULTS) -> Optional[dict]:
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def confusion_table(var: dict) -> List[str]:
    cm = var["test"]["confusion"]
    short = ["none"] + [c[:8] for c in P.CLASSES[1:]]
    head = "| true \\ predicted | " + " | ".join(short) + " |"
    lines = [head, "|" + "---|" * (len(short) + 1)]
    for name, row in zip(P.CLASSES, cm):
        lines.append(f"| {name} | " + " | ".join(str(v) for v in row) + " |")
    return lines


def note(res: dict) -> str:
    rec = res["recognition"]
    V = rec["variants"]
    tests = res["tests"]
    sel_sig = [r for r in tests if r["direction"] and (r.get("p_holm_selection") or 1) < ALPHA]
    raw_sig = [r for r in tests if (r["selection"].get("p_signal") or 1) < ALPHA]
    passed = [r for r in tests if r["decision"]["passed"]]
    L: List[str] = []
    L += ["---", "categories:", '  - "[[Research]]"', "type: research", f"updated: {res['generated'][:10]}",
          "tags:", "  - candlesticks", "  - machine-learning", "  - research-loop", "---", "",
          "# Candlestick patterns and machine learning", "",
          "Owner's ask (14 Dec 2026, ticket 17): can machine learning recognise candlestick patterns, and does "
          "recognising them predict anything? Research only: nothing here trades or changes a bot.", ""]
    verdict = "No candlestick pattern beats random candles of the same year and regime after costs." if not passed else \
        f"{len(passed)} pattern tests pass every window; they wait for the overfitting audit and the owner."
    L += ["> [!summary] Result", f"> **Recognition works; prediction does not.** {verdict}",
          f"> The small neural network labels unseen candles (2021 to Nov 2025) with "
          f"{_pct(V['mlp/full']['test']['accuracy'])} accuracy ({_pct(V['mlp/full']['test']['accuracy_patterns_only'])} "
          f"of the pattern candles found, but it also calls some plain candles patterns: always answering 'none' scores "
          f"{_pct(rec['majority_baseline_accuracy'])}); logistic regression on the same numbers gets "
          f"{_pct(V['logreg/full']['test']['accuracy'])}. "
          f"Of {len(tests)} pattern x horizon x label-source tests, {len(raw_sig)} had p < 0.05 in 2010-2020 before "
          f"correction (about {round(0.05 * len(tests))} expected by luck) and {len(sel_sig)} directional ones survived Holm "
          f"over all {res['trials']['holm_m']} trials. Protocol `{res['protocol_id']}`, verdict **{res['verdict']}**.", ""]
    L += ["## How it was tested", "",
          "- Pre-registered in `tools/candles/PREREG.md` (committed and pushed before the run).",
          f"- Data: daily OHLC of {len(res['universe'])} ETFs (`data/loop/prices.csv`), from {res['windows']['selection'][0]} "
          "(the first day with a regime label).",
          "- Candle as numbers: upper-wick, body and lower-wick shares of the day's range, and its size against the last "
          "20 days; three candles stacked. The `full` set adds where each open/high/low/close sits in the 3-day range "
          "and the 5-day trend before each candle.",
          "- 17 rule-based patterns with textbook thresholds (table in PREREG). Classifiers learn those labels.",
          "- Forward test: entry at the next open, exit at the close 1, 5 or 20 days later. Baseline: the same ETF's "
          "average over every day of the same calendar year and market regime (`tools.regime`, HMM labels). "
          f"Cost {res['costs']['round_trip_1x'] * 1e4:.0f} bp a round trip (repository convention), double cost "
          f"{res['costs']['round_trip_2x'] * 1e4:.0f} bp. Bearish patterns are read long-only (step aside).",
          f"- p values: random-date test ({res['draws']:,} draws, same ETFs, a random day of the same year and regime) "
          "and a Newey-West t over pattern dates; the larger counts.",
          f"- Trials counted: {res['trials']['trading']} trading tests (17 patterns x 3 horizons x rule or neural-network "
          f"labels) declared on the evidence registry, plus {res['trials']['recognition_variants']} recognition variants.",
          "- Windows: choose on 2010-2020, confirm on 2021-2022, holdout 2023 to 28 Nov 2025 looked at once "
          "(logged in `state/learn/holdout.jsonl`), Dec 2025 onward replay only.", ""]
    L += ["## Recognition (unseen candles, 2021 to Nov 2025)", "",
          f"Always answering \"none\" would score {_pct(rec['majority_baseline_accuracy'])}. Class-balanced training trades "
          "some plain accuracy for finding the rare patterns, so balanced accuracy is the fairer number.", "",
          "| Model | Features | Accuracy | Balanced accuracy | Macro F1 | Accuracy on pattern candles |",
          "|---|---|---|---|---|---|"]
    for k in ("logreg/shares", "mlp/shares", "logreg/full", "mlp/full"):
        v = V[k]
        L.append(f"| {'logistic regression' if v['model'] == 'logreg' else 'neural network (64)'} | {v['features']} "
                 f"({v['n_features']}) | {_pct(v['test']['accuracy'])} | {_pct(v['test']['balanced_accuracy'])} | "
                 f"{v['test']['macro_f1']:.2f} | {_pct(v['test']['accuracy_patterns_only'])} |")
    L += ["", "Recall by class (neural network, full features):", "",
          "| Class | Test candles | Recall | Precision |", "|---|---|---|---|"]
    t = V["mlp/full"]["test"]
    for i, c in enumerate(P.CLASSES):
        L.append(f"| {c} | {t['support'][i]:,} | {_pct(t['recall'][i])} | {_pct(t['precision'][i])} |")
    L += ["", "> [!note] What this shows",
          "> Wick and body shares alone are not enough: engulfing, harami, piercing and star patterns are defined by "
          "where one candle sits against the one before, and by the trend before it. With those numbers added the network "
          "learns the rules almost exactly, and logistic regression cannot, because the rules are AND-combinations of "
          "thresholds (not one straight line). That is a statement about copying a rule, not about markets.", "",
          "Confusion matrix (neural network, full features; rows = rule label, columns = model label):", ""]
    L += confusion_table(V["mlp/full"])
    L += ["", "## Does a pattern predict anything?", "",
          "Rule labels. Tradable excess = direction x (return - baseline) - 20 bp, in basis points; p = the larger of the "
          "two tests (one-sided, tradable > 0). Holm over all 102 trials in 2010-2020.", "",
          "| Pattern | h | Events 2010-20 | Signal 2010-20 | Tradable 2010-20 | p | Holm p | Tradable 2021-22 | p | "
          "Tradable holdout | p | Passed |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in tests:
        if r["source"] != "rule":
            continue
        s, v, h = r["selection"], r["validation"], r["holdout"]
        L.append(f"| {r['pattern']} | {r['h']}d | {s.get('events', 0):,} | {_bp(s.get('signal'))} | "
                 f"{_bp(s.get('tradable_1x'))} | {_p(s.get('p_tradable') if r['direction'] else s.get('p_signal'))} | "
                 f"{_p(r.get('p_holm_selection'))} | {_bp(v.get('tradable_1x'))} | {_p(v.get('p_tradable'))} | "
                 f"{_bp(h.get('tradable_1x'))} | {_p(h.get('p_tradable'))} | {'yes' if r['decision']['passed'] else 'no'} |")
    nn = [r for r in tests if r["source"] == "nn"]
    nn_best = sorted(nn, key=lambda r: (r["selection"].get("p_tradable") or 1))[:5]
    L += ["", "Neural-network labels give the same picture (they are almost the same candles). Their five lowest "
          "selection p values:", ""]
    for r in nn_best:
        s = r["selection"]
        L.append(f"- {r['pattern']} {r['h']}d: tradable {_bp(s.get('tradable_1x'))} bp, p {_p(s.get('p_tradable'))}, "
                 f"Holm p {_p(r.get('p_holm_selection'))}")
    L += ["", "> [!note] The 20-day column is mostly the trend filter",
          "> At 20 days, bullish patterns (which need a falling week before them) and bearish ones (a rising week) both "
          "lean the way the pattern says, and the doji, which has no trend rule, does not. That is the known one-week "
          "reversal of the trend filter, not the candle shape, and none of it survives the count of tries.", "",
          "> [!warning] Signal versus tradable",
          "> Even where a pattern moves the average a little (the Signal column, before costs), the move is a few basis "
          "points a day, smaller than one round trip. Recognising a pattern is easy; the information in it is too small "
          "to pay for trading it.", ""]
    ec = res.get("event_study") or {}
    if ec.get("available"):
        L += ["## Cross-check: event study (event lab, market model vs SPY)", "",
              "Mean cumulative abnormal return in 2010-2020 and its BMP p value (close-to-close, day 0 = the day after "
              "the pattern; SPY's own patterns left out). Reported only, not used to pass anything. Read the p values as "
              "too small: BMP treats every event as independent, but many patterns fall on the same day across "
              "correlated ETFs, and the clustered (Kolari-Pynnonen) version did not compute for these samples. The "
              "random-date test above keeps that clustering.", "",
              "| Pattern | CAR 1d | p | CAR 5d | p | CAR 20d | p |", "|---|---|---|---|---|---|---|"]
        for k, w in ec["patterns"].items():
            s = w.get("selection") or {}
            cells = []
            for h in ("1", "5", "20"):
                x = s.get(h) or {}
                cells += [_bp(x.get("mean_car")), _p(x.get("p_bmp"))]
            L.append(f"| {k} | " + " | ".join(cells) + " |")
        L.append("")
    else:
        L += ["## Cross-check: event study", "", f"Not run: {ec.get('why', 'unavailable')}.", ""]
    L += ["## Decisions made without the owner", "",
          "- Universe: the loop's tradable ETFs minus BIL and SHY (cash-like); ETFs only, because the S&P 500 stock "
          "file (PR 67) has closes but no open/high/low.",
          "- Start 2010-01-04, because the regime labels the baseline needs start there.",
          "- Costs: the repository's 10 bp per side (20 bp round trip), not the 3 bp measured on 7 paper fills, so a "
          "pattern has to clear the same bar as every other idea.",
          "- Class-balanced training; epochs chosen on 2020 candles with a model fitted to 2019 (labels only, no returns).",
          "- numpy only (no scikit-learn or torch), so it runs on the owner's Mac and in GitHub.",
          "- Before the registered run, a dry run printed the 1-day selection-period numbers (2010-2020) to check the "
          "machinery; nothing was changed after it.", "",
          "## What happens next", "",
          f"- Ledger: a verdict proposal for claude-1 is in `state/candles/ledger_proposal.json` "
          "(this thread does not write the ledger).",
          "- Strategy library: " + ("nothing goes in." if not passed else "candidates wait for the overfitting audit."),
          "- Rerun: `python -m tools.candles run` refuses a second look at the holdout; a new version is a new trial.", "",
          "Related: [[00 - Research Loop]] · [[Strategy Library]] · [[Candlestick recognition is not a trading edge]]", ""]
    return "\n".join(L)


def write(res: Optional[dict] = None, path: Path = NOTE) -> Path:
    res = res or load()
    if not res:
        raise FileNotFoundError("state/candles/results.json: run python -m tools.candles run first")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(note(res))
    return path
