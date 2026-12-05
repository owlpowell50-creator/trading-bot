"""Independent risk review: recompute each key number a second way and reject what does not reconcile.

The reviewer may conclude that no proposed change is sufficiently supported. A FAIL on any calculation check
marks every proposal built on it REJECTED.
"""
from __future__ import annotations

import math
from datetime import date, datetime
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from . import data as D, hedges as H
from .engine import MKT, TD, Model

MAX_DATA_AGE_DAYS = 7


def _row(name, ok, detail, level="FAIL"):
    return {"check": name, "result": "PASS" if ok else level, "detail": detail}


def review(model: Model, scen: List[dict], hedge: Optional[dict], cands: Optional[List[dict]], today: Optional[date] = None) -> dict:
    today = today or date.today()
    rows = []
    errs = model.port.validate()
    rows.append(_row("Weights including cash reconcile to 100%", not errs, "; ".join(errs) or
                     f"sum {sum(model.w.values()):.4%}"))
    last = datetime.strptime(model.window["to"], "%Y-%m-%d").date()
    age = (today - last).days
    rows.append(_row("Market data is fresh", age <= MAX_DATA_AGE_DAYS, f"last synchronized price {last} ({age} days old)"))
    rows.append(_row("Enough history", model.window["days"] >= 500,
                     f"{model.window['days']} daily returns, {model.window['from']} to {model.window['to']}"))
    rows.append(_row("Holdings measured through proxies", not model.proxies,
                     "; ".join(model.proxies) or "none", level="WARN"))
    for t, sp in model.splices.items():
        rows.append(_row(f"{t} tracks its proxy {sp['proxy']} where both have prices",
                         sp["overlap_corr"] >= 0.9 or sp["tracking_error"] < 0.01,
                         f"{sp['overlap_days']} days: correlation {sp['overlap_corr']:.3f}, tracking error {sp['tracking_error']:.2%} "
                         f"a year, average gap {sp['yearly_gap']:+.2%} a year", level="WARN"))
    unclassified = [t for t in model.names if D.classify(t)["asset_class"] == "Unclassified"]
    rows.append(_row("Every holding classified", not unclassified, ", ".join(unclassified) or "all classified", level="WARN"))
    ev = np.linalg.eigvalsh(model.cov.values)
    rows.append(_row("Covariance matrix is valid (no negative variance)", ev.min() > -1e-12, f"smallest eigenvalue {ev.min():.2e}"))
    C = model.R.corr().values
    okc = np.nanmax(np.abs(C)) <= 1 + 1e-12
    rows.append(_row("Correlations lie between -1 and 1", okc, f"largest |correlation| {np.nanmax(np.abs(C)):.4f}"))
    d = abs(model.port_vol - model.port_vol_series)
    rows.append(_row("Volatility: covariance formula = realized portfolio series", d < 1e-9,
                     f"{model.port_vol:.6%} vs {model.port_vol_series:.6%}"))
    d = abs(model.rc.sum() - model.port_vol)
    rows.append(_row("Risk contributions add up to total volatility (Euler)", d < 1e-12, f"sum {model.rc.sum():.6%}, vol {model.port_vol:.6%}"))
    slope = np.polyfit(model.m.values, model.rp.values, 1)[0]
    rows.append(_row("Beta: regression slope = covariance / variance", abs(slope - model.port_beta) < 1e-9,
                     f"{slope:.6f} vs {model.port_beta:.6f}"))
    ve = model.var_es()
    bad = [k for k, v in ve.items() if v["ES"] < v["VaR"] - 1e-12]
    rows.append(_row("Expected shortfall >= Value at Risk at every level", not bad, ", ".join(bad) or "all levels"))
    for s in scen:
        if "contrib" in s and s.get("method") not in ("A + exit cost", "historical replay"):
            tot = sum(s["contrib"].values())
            if abs(tot - s["loss"]) > 1e-12:
                rows.append(_row(f"Scenario '{s['name']}' adds up", False, f"{tot} vs {s['loss']}"))
                break
    else:
        rows.append(_row("Scenario losses equal the sum of holding contributions", True, f"{len(scen)} scenarios"))
    if hedge:
        inp = hedge["inputs"]
        S, r, q, T, v = inp["S"], inp["r"], inp["q"], hedge["T"], inp["vix"]
        K = 0.95 * S
        c, p = H.bs(S, K, T, r, q, v, "call"), H.bs(S, K, T, r, q, v, "put")
        par = c - p - (S * math.exp(-q * T) - K * math.exp(-r * T))
        rows.append(_row("Option model: put-call parity holds", abs(par) < 1e-8, f"residual {par:.2e}"))
        lo, hi = max(K * math.exp(-r * T) - S * math.exp(-q * T), 0), K * math.exp(-r * T)
        rows.append(_row("Option model: put price inside no-arbitrage bounds", lo <= p <= hi, f"{lo:.2f} <= {p:.2f} <= {hi:.2f}"))
        mc = _mc_put(S, K, T, r, q, v)
        rows.append(_row("Option model: Monte Carlo check of the put price", abs(mc - p) / p < 0.02, f"Black-Scholes {p:.3f}, Monte Carlo {mc:.3f}"))
        vd = datetime.strptime(inp["vix_date"], "%Y-%m-%d").date()
        rows.append(_row("Volatility input is recent", (today - vd).days <= MAX_DATA_AGE_DAYS, f"VIX close of {vd}"))
        o = hedge["options"][0]
        rows.append(_row("Hedge size arithmetic", abs(o["notional"] - o["contracts"] * H.MULT * S) < 1e-6,
                         f"{o['contracts']} x {H.MULT} x {S}"))
        rows.append(_row("Hedge covers a sensible share of the exposure", 0.5 <= hedge["coverage"] <= 1.5,
                         hedge["rounding_note"], level="WARN"))
        rows.append(_row("Basis risk: S&P 500 explains most of the portfolio's moves", hedge["r2_vs_spy"] >= 0.7,
                         f"R-squared {hedge['r2_vs_spy']:.0%}; residual volatility {hedge['resid_vol']:.1%} a year", level="WARN"))
    if cands:
        for c in cands:
            w = np.array(list(c["weights"].values()))
            ok = abs(w.sum() - 1) < 1e-6 and (w >= -1e-12).all()
            rows.append(_row(f"Candidate '{c['name']}' weights valid", ok, f"sum {w.sum():.6f}, min {w.min():.4f}"))
    fails = [r for r in rows if r["result"] == "FAIL"]
    verdicts = {}
    for c in cands or []:
        if c["name"].startswith("A."):
            continue
        verdicts[c["name"]] = "REJECTED: a calculation check failed" if fails else c.get("verdict", "")
    supported = [k for k, v in verdicts.items() if v.startswith("SUPPORTED")]
    base = next((c for c in cands or [] if c["name"].startswith("A.")), None)
    hist = {c["name"]: c.get("hist_cagr") for c in cands or []}
    if not supported:
        concl = "No proposed change is sufficiently supported."
    else:
        parts = [k + (f" (historical return {hist[k]:.1%} a year vs {base['hist_cagr']:.1%} for the current mix)"
                      if base and hist.get(k) is not None else "") for k in supported]
        concl = ("Supported as risk reductions: " + "; ".join(parts) + ". Lower risk is what the evidence supports; "
                 "a better return is not established, and a mix that earned less in the past may keep doing so. "
                 "Choosing between them is a question of how much fall you can live with, not something the data decides.")
    return {"rows": rows, "fails": len(fails), "warnings": sum(r["result"] == "WARN" for r in rows),
            "verdicts": verdicts, "conclusion": concl, "date": today.isoformat()}


def _mc_put(S, K, T, r, q, v, n=400_000, seed=7):
    z = np.random.default_rng(seed).standard_normal(n // 2)
    z = np.concatenate([z, -z])
    ST = S * np.exp((r - q - v * v / 2) * T + v * math.sqrt(T) * z)
    return float(math.exp(-r * T) * np.maximum(K - ST, 0).mean())
