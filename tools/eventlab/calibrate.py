"""Check the cost model against real data. Research only; reads repository files, no network.

Two real yardsticks:
  1. the paper accounts' own fills (state/costs.json, written by the day trader's cost review): what each entry and
     exit paid against the quote at the order, in basis points. The broker simulates its paper fills
     against the real quote, so they measure spread-crossing, not market impact.
  2. spread estimates from daily bars (data/loop/prices.csv): Abdi and Ranaldo (2017) and Corwin and Schultz (2012).
     Result (14 Dec 2026): they give 13-48 bp for these ETFs, two orders of magnitude above SPY's real one-cent
     spread; for liquid funds they measure intraday volatility, so they are reported and NOT used to set the model.

    python -m tools.eventlab calibrate
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from .costs import CostModel, abdi_ranaldo, corwin_schultz
from .data import ROOT, load_ohlcv

SYMBOLS = ("SPY", "QQQ", "IWM", "XLK", "XLE", "XLU", "EFA", "EEM", "EWZ", "TLT", "HYG", "DBA")
WINDOW = ("2023-01-01", "2025-11-28")


def paper_fills() -> dict:
    p = ROOT / "state" / "costs.json"
    if not p.exists():
        return {"available": False}
    d = json.loads(p.read_text())
    a = d.get("all", {})
    return {"available": True, "generated": d.get("generated"), "trades": a.get("n"),
            "avg_entry_bp": a.get("avg_entry_bp"), "avg_exit_bp": a.get("avg_stop_exit_bp"),
            "avg_round_trip_bp": a.get("avg_round_trip_bp"), "source": "state/costs.json"}


def spreads(symbols=SYMBOLS, window=WINDOW) -> Dict[str, dict]:
    path = ROOT / "data" / "loop" / "prices.csv"
    if not path.exists():
        return {}
    bars = load_ohlcv(path, symbols, *window)
    out = {}
    for s in symbols:
        ser = bars.get(s)
        if not ser:
            continue
        ds = sorted(ser)
        h: List[float] = [ser[d]["high"] for d in ds]
        lo = [ser[d]["low"] for d in ds]
        c = [ser[d]["close"] for d in ds]
        ar, cs = abdi_ranaldo(h, lo, c), corwin_schultz(h, lo)
        out[s] = {"days": len(ds), "abdi_ranaldo_bp": None if ar is None else round(ar * 1e4, 2),
                  "corwin_schultz_bp": None if cs is None else round(cs * 1e4, 2)}
    return out


def report() -> dict:
    cm = CostModel()
    model_entry = cm.half_spread_bps + cm.slippage_bps
    pf = paper_fills()
    sp = spreads()
    verdict = []
    if pf.get("available") and pf.get("avg_entry_bp") is not None:
        gap = pf["avg_entry_bp"] - model_entry
        verdict.append(f"continuous fills: the model charges {model_entry:.2f} bp a side; the paper accounts paid "
                       f"{pf['avg_entry_bp']} bp per entry on {pf['trades']} trades ({'+' if gap >= 0 else ''}{gap:.2f} bp)."
                       + (" The model is below what was paid: run the 2x and 3x cost checks before trusting a result."
                          if gap > 0 else ""))
    est = [v["abdi_ranaldo_bp"] for v in sp.values() if v.get("abdi_ranaldo_bp") is not None]
    if est:
        verdict.append(f"daily-bar spread estimates (Abdi-Ranaldo, {WINDOW[0]} to {WINDOW[1]}) come out at a median "
                       f"{sorted(est)[len(est) // 2]:.1f} bp across {len(est)} ETFs, SPY {sp.get('SPY', {}).get('abdi_ranaldo_bp')} bp, "
                       "against a real one-cent SPY spread under 0.3 bp: for funds this liquid the estimators measure "
                       "intraday volatility, not the spread (Jahan-Parvar and Zikes, Review of Financial Studies 2023, "
                       "find the same). They are not used to set the model; the paper fills are the real check.")
    verdict.append(f"auction fills: {cm.auction_slippage_bps} bp a side with no spread. No auction imbalance data is "
                   "free, so this cannot be checked against a real auction yet: it is the weakest assumption here.")
    return {"model": {"continuous_bp_a_side": model_entry, "auction_bp_a_side": cm.auction_slippage_bps,
                      "impact_coef": cm.impact_coef, "borrow_bps_year": cm.borrow_bps_year},
            "paper_fills": pf, "spread_estimates": sp, "verdict": verdict}
