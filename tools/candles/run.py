"""One registered run of the candlestick study (PREREG.md): recognition, then the forward-return test.

Fails closed: no regime labels (tools.regime) -> refuses; the protocol is registered on the evidence registry before
any forward return is computed (a registration failure stops the run); the holdout is touched once per version (a
second look needs a new version, which is one more trial); a pattern that passes every window still is not a pass
until the overfitting audit (tools.loop.overfit, PR 68) says "no sign of overfitting".
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from . import data as D, forward as F, ml, patterns as P

ROOT = D.ROOT
STATE = ROOT / "state" / "candles"
RESULTS = STATE / "results.json"
PROPOSAL = STATE / "ledger_proposal.json"
FAMILY = "candles:patterns"
SOURCES = ("rule", "nn")
EPOCHS = {"logreg": 60, "mlp": 150}       # chosen on candles of 2020 with a model fitted to 2019 (no returns used)
LRS = {"logreg": 0.02, "mlp": 0.005}
ALPHA = 0.05
WINDOWS = ("selection", "validation", "holdout", "replay")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class FailClosed(RuntimeError):
    pass


def regime_labels() -> Dict[str, str]:
    """tools.regime's point-in-time HMM labels (the repository's single regime source, PR 64). Missing -> refuse."""
    try:
        from tools import regime
    except ImportError as e:
        raise FailClosed(f"tools.regime is not available ({e}): the same-regime baseline cannot be built") from e
    h = regime.history("hmm")
    if not h:
        raise FailClosed("tools.regime returned no labels (state/regime/labels.csv missing?)")
    return h


def n_trials() -> int:
    return len(P.PATTERNS) * len(F.HORIZONS) * len(SOURCES)


# ---------------------------------------------------------------------------------------------------- recognition
def build(series: Dict[str, D.Series]) -> Dict[str, dict]:
    out = {}
    for s, ser in series.items():
        enc = P.encode(ser)
        flags = P.detect(ser, enc)
        out[s] = {"flags": flags, "y": P.classes(flags), "X": {k: P.features(enc, k) for k in P.FEATURE_SETS},
                  "dates": np.array(ser.dates)}
    return out


def recognition(B: Dict[str, dict], *, epochs: Optional[Dict[str, int]] = None) -> dict:
    """Train on candles to 2020-12-31, score on unseen candles 2021-01-01 to 2025-11-28. Returns the metrics and the
    `full` neural network (whose labels are the second label source)."""
    epochs = epochs or EPOCHS
    syms = sorted(B)
    y = np.concatenate([B[s]["y"] for s in syms])
    d = np.concatenate([B[s]["dates"] for s in syms])
    res, models = {}, {}
    for kind in P.FEATURE_SETS:
        X = np.concatenate([B[s]["X"][kind] for s in syms])
        ok = np.isfinite(X).all(1)
        tr = ok & (d <= D.SEL_END)
        te = ok & (d > D.SEL_END) & (d <= D.LAST_USABLE)
        for mk in ("logreg", "mlp"):
            m = ml.fit(mk, X[tr], y[tr], len(P.CLASSES), epochs=epochs[mk], lr=LRS[mk])
            sc = ml.scores(y[te], ml.predict(m, X[te]), len(P.CLASSES))
            sc_tr = ml.scores(y[tr], ml.predict(m, X[tr]), len(P.CLASSES))
            res[f"{mk}/{kind}"] = {"model": mk, "features": kind, "n_features": int(X.shape[1]),
                                   "train": {k: sc_tr[k] for k in ("n", "accuracy", "balanced_accuracy", "macro_f1")},
                                   "test": sc, "epochs": m["epochs"], "final_loss": m["loss"][-1]}
            models[(mk, kind)] = m
    base_none = float(np.mean(y[(d > D.SEL_END) & (d <= D.LAST_USABLE)] == 0))
    return {"classes": P.CLASSES, "variants": res, "majority_baseline_accuracy": base_none,
            "train_to": D.SEL_END, "test": [D.SEL_END, D.LAST_USABLE], "nn": models[("mlp", "full")]}


def nn_flags(B: Dict[str, dict], model: dict) -> Dict[str, Dict[str, np.ndarray]]:
    out = {}
    for s, b in B.items():
        X = b["X"]["full"]
        ok = np.isfinite(X).all(1)
        pred = np.zeros(len(X), dtype=int)
        if ok.any():
            pred[ok] = ml.predict(model, X[ok])
        out[s] = {k: pred == P.CLASSES.index(k) for k in P.PATTERNS}
    return out


# ---------------------------------------------------------------------------------------------------- registry
def spec() -> dict:
    from tools.evidence import bar
    return {
        "hypothesis": "Classic candlestick patterns (17 rules, PREREG.md), recognised by rule or by a small neural "
                      "network, predict ETF returns over the next 1, 5 or 20 days better than random candles from the "
                      "same year and market regime, after costs.",
        "bot": "long-term", "benchmark": "the same ETF's mean forward return over every day of the same calendar "
                                         "year and HMM regime (random candles from the same period and regime)",
        "metric": "mean over pattern dates of the date's average excess forward return (entry next open, exit close "
                  "t+h), direction-signed, minus the round-trip cost; random-date and Newey-West p values, the larger",
        "criteria": bar.default_criteria("long-term"),
        "data": [{"path": "data/loop/prices.csv"}],
        "cost_assumption": "10 bp per unit of turnover (the repository's cost_bps): 20 bp a round trip at 1x, 40 bp at 2x",
        "trial_family": {"name": FAMILY, "trials": n_trials()},
        "known_biases": [
            "the 2010-2025 ETF history has been studied by many earlier tests in this repository",
            "ETF universe fixed in advance: survivors of today's ETF market",
            "pattern thresholds are textbook conventions written down before the test, not fitted, but other "
            "conventions exist",
        ],
        "risk_review_facts": {"symbols": D.universe(), "selection": "predefined", "selected_through": D.SEL_END},
        "windows": {"selection": [D.REGIME_START, D.SEL_END], "validation_to": D.VAL_END, "holdout": list(D.HOLDOUT),
                    "replay_only_after": D.LAST_USABLE},
        "prereg": "tools/candles/PREREG.md",
        "trials_note": "17 patterns x 3 horizons x 2 label sources (rule, neural network); plus 4 recognition variants "
                       "that use no returns",
    }


# ---------------------------------------------------------------------------------------------------- the decision
def decide(row: Dict[str, dict], direction: int, adj_p: Optional[float]) -> dict:
    """Pre-registered pass rule for one pattern x horizon x source."""
    sel, val, ho = row.get("selection") or {}, row.get("validation") or {}, row.get("holdout") or {}
    why = []
    if not direction:
        return {"passed": False, "why": ["no direction (doji): tested for a signal only"]}

    def pos(x, k):
        return x.get(k) is not None and x[k] > 0
    if adj_p is None or adj_p >= ALPHA:
        why.append(f"selection: Holm p {adj_p if adj_p is None else round(adj_p, 3)} not below {ALPHA}")
    if not (pos(sel, "tradable_1x") and pos(sel, "tradable_2x")):
        why.append("selection: tradable excess not above 0 at 1x and 2x cost")
    if not (pos(val, "tradable_1x") and (val.get("p_tradable") or 1) < ALPHA):
        why.append("validation: tradable excess not significantly above 0")
    if not (pos(ho, "tradable_1x") and pos(ho, "tradable_2x") and (ho.get("p_tradable") or 1) < ALPHA):
        why.append("holdout: tradable excess not significantly above 0 at 1x (and above 0 at 2x)")
    return {"passed": not why, "why": why}


# ---------------------------------------------------------------------------------------------------- event lab
def event_check(series: Dict[str, D.Series], flags: Dict[str, Dict[str, np.ndarray]], windows=("selection", "validation", "holdout")) -> dict:
    """Cross-check with the event lab's market-model event study (PR 66). Reported, never used to pass anything."""
    try:
        from tools.eventlab import study
    except ImportError as e:
        return {"available": False, "why": f"tools.eventlab not available ({e})"}
    prices = {s: dict(zip(ser.dates, ser.c.tolist())) for s, ser in series.items()}
    if "SPY" not in prices:
        return {"available": False, "why": "SPY prices missing"}
    out = {"available": True, "model": "market (SPY)", "estimation": [-250, -11],
           "cars": {"1": [0, 0], "5": [0, 4], "20": [0, 19]},
           "timing": "amc: day 0 is the day after the pattern; close-to-close returns", "patterns": {}}
    for k, (direction, _) in P.PATTERNS.items():
        out["patterns"][k] = {}
        for w in windows:
            evs = []
            for s, f in flags.items():
                if s == "SPY":
                    continue
                ds = series[s].dates
                for t in np.flatnonzero(f[k]):
                    d = ds[t]
                    if d >= D.REGIME_START and D.window_of(d) == w:
                        evs.append({"id": f"{s}:{d}", "symbol": s, "date": d, "timing": "amc"})
            if len(evs) < 10:
                out["patterns"][k][w] = {"n": len(evs)}
                continue
            try:
                r = study.run(evs, prices, market="SPY", estimation=(-250, -11), window=(-1, 19),
                              cars=[(0, 0), (0, 4), (0, 19)], model="market")
            except Exception as e:  # noqa: BLE001 - a failed cross-check is reported, not hidden
                out["patterns"][k][w] = {"n": len(evs), "error": str(e)}
                continue
            row = {}
            for h, key in (("1", "0,0"), ("5", "0,4"), ("20", "0,19")):
                t = r["tests"].get(key) or {}
                row[h] = {x: t.get(x) for x in ("n", "mean_car", "p_bmp", "p_kp", "p_corrado", "pos_share")}
            row["excluded"] = len(r.get("excluded") or [])
            out["patterns"][k][w] = row
    return out


# ---------------------------------------------------------------------------------------------------- the run
def run(*, registry_path: Optional[Path] = None, holdout_path: Optional[Path] = None, out_path: Path = RESULTS,
        proposal_path: Path = PROPOSAL, prices_path: Path = D.PRICES, regime: Optional[Dict[str, str]] = None,
        version: int = 1, draws: int = F.DRAWS, epochs: Optional[Dict[str, int]] = None, events: bool = True,
        register: bool = True, dry_run: bool = False, symbols: Optional[List[str]] = None) -> dict:
    """dry_run: selection years only, nothing registered or logged, no file written (to check the machinery without
    looking at validation, holdout or replay)."""
    regime = regime if regime is not None else regime_labels()
    series = D.load(prices_path, symbols=symbols or D.universe())
    B = build(series)
    rec = recognition(B, epochs=epochs)
    flags = {"rule": {s: B[s]["flags"] for s in B}, "nn": nn_flags(B, rec.pop("nn"))}

    protocol_id = None
    if register and not dry_run:
        from tools import evidence as EV
        rp = Path(registry_path) if registry_path else EV.REGISTRY
        sp = spec()
        sp["version"] = version
        proto = EV.register(sp, rp)                        # refuses a duplicate: a rerun is a new version
        protocol_id = proto["protocol_id"]

    spy = series["SPY"].dates
    cal = [d for d in spy if d >= D.REGIME_START]
    panel = F.Panel(series, cal, regime)
    wmask = {w: np.array([D.window_of(d) == w for d in panel.days]) for w in WINDOWS}
    dates = {s: series[s].dates for s in series}

    # the one holdout look of this version, logged before the holdout is computed
    from bot.learn import core as LC, evaluate as LE
    H = LC.Log(Path(holdout_path) if holdout_path else ROOT / "state" / "learn" / "holdout.jsonl")
    prior = LE.holdout_touches(H, "data/loop/prices.csv (daily ETF OHLC)", D.HOLDOUT, FAMILY)
    if prior >= version:
        raise FailClosed(f"{FAMILY}: the holdout was already looked at {prior} time(s); a rerun is version {prior + 1} "
                         "and counts as one more trial")

    rows: List[dict] = []
    EV_ = {(src, k): panel.events({s: flags[src][s][k] for s in flags[src]}, dates) for src in SOURCES for k in P.PATTERNS}
    if dry_run:
        for src in SOURCES:
            for k, (direction, ncand) in P.PATTERNS.items():
                for h in F.HORIZONS:
                    rows.append({"source": src, "pattern": k, "direction": direction, "h": h,
                                 "selection": F.test(panel, EV_[src, k], h, direction, draws=draws, day_mask=wmask["selection"])})
        return {"dry_run": True, "recognition": rec, "tests": rows}
    for src in SOURCES:
        for k, (direction, ncand) in P.PATTERNS.items():
            ev = EV_[src, k]
            for h in F.HORIZONS:
                row = {"source": src, "pattern": k, "direction": direction, "candles": ncand, "h": h}
                for w in ("selection", "validation"):
                    row[w] = F.test(panel, ev, h, direction, draws=draws, day_mask=wmask[w])
                rows.append(row)
    adj = F.holm([r["selection"].get("p_tradable") for r in rows])
    LE.touch_holdout(H, "data/loop/prices.csv (daily ETF OHLC)", D.HOLDOUT, FAMILY, f"{FAMILY}@v{version}",
                     f"candlestick study: the one look of protocol {protocol_id}")
    for r, a in zip(rows, adj):
        ev = EV_[r["source"], r["pattern"]]
        r["holdout"] = F.test(panel, ev, r["h"], r["direction"], draws=draws, day_mask=wmask["holdout"])
        r["replay"] = F.test(panel, ev, r["h"], r["direction"], draws=draws, day_mask=wmask["replay"])
        r["p_holm_selection"] = a
        r["decision"] = decide(r, r["direction"], a)

    passers = [r for r in rows if r["decision"]["passed"]]
    for r in passers:
        # fail closed: the overfitting audit takes a daily return track; an event result has none until one is built
        r["overfit"] = {"verdict": "awaiting overfitting audit", "passed": False,
                        "why": "tools.loop.overfit.audit needs a daily track of this pattern as a strategy"}
    library = [r for r in passers if (r.get("overfit") or {}).get("passed")]

    ec = event_check(series, flags["rule"]) if events else {"available": False, "why": "skipped"}
    verdict = "pass" if library else "rejected"
    result = {
        "verdict": verdict, "reasons": [f"{len(passers)} of {len(rows)} pattern x horizon x source tests pass every window; "
                                        f"{len(library)} cleared the overfitting audit"],
        "passed": [{k: r[k] for k in ("source", "pattern", "h")} for r in passers],
    }
    if register:
        from tools import evidence as EV
        EV.record_result(protocol_id, result, Path(registry_path) if registry_path else EV.REGISTRY)

    meta = {s: series[s].meta for s in series}
    counts = {}
    for src in SOURCES:
        counts[src] = {}
        for k in P.PATTERNS:
            d = EV_[src, k]["d"]
            counts[src][k] = {w: int(wmask[w][d].sum()) for w in WINDOWS}
    out = {
        "generated": _now(), "version": version, "protocol_id": protocol_id, "family": FAMILY,
        "trials": {"trading": n_trials(), "recognition_variants": len(rec["variants"]), "holm_m": len(rows)},
        "windows": {"selection": [D.REGIME_START, D.SEL_END], "validation": [D.SEL_END, D.VAL_END],
                    "holdout": list(D.HOLDOUT), "replay": [D.HOLDOUT[1], cal[-1]]},
        "costs": {"round_trip_1x": F.COST_RT, "round_trip_2x": 2 * F.COST_RT, "measured_round_trip": F.MEASURED_RT},
        "universe": sorted(series), "data": meta, "regime_words": panel.regime_words,
        "regime_labels_sha256": hashlib.sha256(json.dumps(sorted(regime.items())).encode()).hexdigest(),
        "draws": draws, "recognition": rec, "event_counts": counts, "tests": rows,
        "verdict": verdict, "passed": result["passed"], "strategy_library": [],
        "event_study": ec,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(_clean(out), indent=1, sort_keys=False) + "\n")
    write_proposal(out, proposal_path)
    return out


def write_proposal(out: dict, path: Path = PROPOSAL) -> dict:
    """The ledger verdict, written for claude-1 (the only ledger writer); nothing here writes the ledger file."""
    sel = [r for r in out["tests"] if r["direction"] and (r.get("p_holm_selection") or 1) < ALPHA]
    prop = {
        "for": "claude-1 (ledger writer)", "written": out["generated"], "status": "dead" if out["verdict"] != "pass" else "testing",
        "area": "long-term",
        "idea": "Candlestick patterns (17 classic rules, or the same patterns recognised by a small neural network) "
                "predict ETF returns over 1, 5 or 20 days vs random candles of the same year and regime, after costs",
        "why": f"{len(out['passed'])} of {len(out['tests'])} tests pass every window; "
               f"{len(sel)} directional tests significant in 2010-2020 after Holm",
        "numbers": f"protocol {out['protocol_id']}; trials {out['trials']['trading']}; see state/candles/results.json",
        "variants": out["trials"]["trading"],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(prop, indent=1) + "\n")
    return prop


def _clean(x):
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (np.floating, float)):
        v = float(x)
        return None if v != v or v in (float("inf"), float("-inf")) else round(v, 6)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.ndarray):
        return _clean(x.tolist())
    return x
