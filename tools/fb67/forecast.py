"""Research shadow forecasts on PROJECT REALITY's prediction journal (bot/reality/forward.py, BOT 1's code)."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from tools.fb66 import contracts as K

ROOT = K.ROOT
STATE = ROOT / "state" / "fb67"
JOURNAL = STATE / "forecasts.jsonl"                 # production: written only once the readiness gate is READY
DEMO = STATE / "demo" / "forecasts.jsonl"
MODELS = {
    "fb67-cio631-direction-1": {
        "what": "BOT 3's CIO engine (tools/fb631/strategy.decide, cio-631) turned into a directional research call: a BUY "
                "CANDIDATE predicts the stock beats SPY (total return) over the horizon; any other decision is an abstention",
        "probability": None,
        "uncertainty": "uncalibrated: the engine has no validated edge (FB63.1 strategy backtest 2016-2025: none), so no probability is "
                       "claimed; only the direction is tested",
    },
}
MAX_EVIDENCE_AGE_DAYS = 4                           # data freshness: the newest price must be this recent at the call
MAX_PER_RUN = 50                                    # resource limit: forecasts one run may register


def make(decision: dict, dossier: dict, decided_at: str, horizon_end: str, model: str = "fb67-cio631-direction-1",
         path: Optional[Path] = None, recorded_at: Optional[str] = None, price_as_of: Optional[str] = None) -> dict:
    """Register one forecast. `decision` is a BOT 3 decision (strategy.decide output), `dossier` BOT 2's dossier at the same
    cutoff. Refuses (raises) on a malformed call; anything the journal itself judges invalid is still recorded, marked."""
    from bot.reality import forward as F
    if model not in MODELS:
        raise ValueError(f"unknown research model {model}")
    t = K.parse_time(decided_at)
    if t is None:
        raise ValueError("decided_at needs a zone (AT-1)")
    ident = dossier.get("identity") or {}
    errs = K.check_identity({k: ident.get(k) for k in ("cik", "issuer_id", "ticker", "as_of", "name", "source")})
    if errs or not str(ident.get("status", "")).startswith("RESOLVED"):
        raise ValueError(f"identity not verified: {errs or ident.get('status')}")
    if K.parse_time(dossier["as_of"]) != t:
        raise ValueError("the dossier's cutoff is not the forecast's decision time")
    late = [x for x in dossier.get("items") or [] if K.parse_time(x["available_at"]) > t]
    if late:
        raise ValueError(f"dossier holds {len(late)} items after the decision time")
    stale = None
    if price_as_of:
        age = (t.date() - K._day(price_as_of)).days
        if age > MAX_EVIDENCE_AGE_DAYS:
            stale = f"newest price {price_as_of} is {age} days old at the call (limit {MAX_EVIDENCE_AGE_DAYS})"
    d = decision.get("spec_decision") or ""
    if d.startswith("BUY"):
        outcome = {"kind": "direction", "value": "up", "measure": "stock total return minus SPY total return", "benchmark": "SPY",
                   "probabilities": None}
    else:
        outcome = {"kind": "abstain", "value": None, "why": f"engine decision {d!r}: no directional call"}
    evidence = {
        "data_as_of": t.isoformat().replace("+00:00", "Z"),
        "company": {k: ident.get(k) for k in ("cik", "issuer_id", "ticker", "name", "as_of")},
        "information": {"dossier": dossier["id"], "dossier_sha256": dossier["sha256"], "items": len(dossier.get("items") or []),
                        "excluded_after_cutoff": dossier.get("excluded_after_cutoff"), "sec_fiscal_year": (dossier.get("sec") or {}).get("fiscal_year_end")},
        "research_model": {"version": model, **MODELS[model]},
        "engine_decision": {"decision": d, "stances": decision.get("stances"), "why": decision.get("why")},
        "risk_assumptions": {"risk_review": (decision.get("risk") or {}).get("decision"), "failed": (decision.get("risk") or {}).get("failed"),
                             "note": "shadow research: no order is placed or simulated"},
        "data_sources": list(dict.fromkeys((dossier.get("sec") or {}).get("sources", []) + ["BOT 3 tools/fb631/strategy.decide"])),
        "uncertainty": MODELS[model]["uncertainty"],
        "freshness": stale or "ok",
    }
    if stale:
        evidence["data_as_of"] = evidence["data_as_of"]          # kept; the staleness is a recorded problem below
    r = F.predict(model, ident["ticker"], evidence["data_as_of"], outcome, horizon_end, evidence, path=path or JOURNAL, recorded_at=recorded_at)
    if stale:
        from bot.learn.core import Log
        Log(path or JOURNAL).amend(r["id"], {"valid": False, "problems": (r["data"].get("problems") or []) + [stale]},
                                   "stale evidence at the call (data freshness rule)", "tools/fb67/forecast.py")
    return r


def resolve(pred_id: str, stock_return: float, spy_return: float, observed_at: str, source: str, path: Optional[Path] = None) -> dict:
    """The observed result, as a new record: excess return over SPY on the same dates."""
    from bot.reality import forward as F
    return F.resolve(pred_id, {"return": stock_return - spy_return, "stock_return": stock_return, "spy_return": spy_return},
                     observed_at, source, path=path or JOURNAL)
