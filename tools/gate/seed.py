"""Bring every existing strategy version into the registry, frozen, and run the gate's daily steps.

  seed()     the cash / no-trade policies (v0 of each bot), the bots' own rules as they run today (core@v1, the
             ORB pair and the skill pack, marked live_at_registration where the switch shows them active), and every
             version the research loop has tested (state/loop/experiments.jsonl), with the loop's own version number.
             A version the evidence pipeline rejected gets a "rejected" decision with the pipeline's reason, so the
             log says why every version stopped.
  daily()    seed, gate every version whose pipeline verdict is "pass" and has no gate record yet, start the shadow
             of each version that passed the gate, log the shadow days, file finished shadows on the approval list,
             and act on the owner's decisions there.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from . import decisions as DC, gate as G, registry as R, shadow as SH

ROOT = Path(__file__).resolve().parents[2]
CORE_RULES = ("CORE (bot/strategies.py): each month end, score the 7 asset classes (US, INTL, BONDS, LONGBONDS, REIT, "
              "GOLD, COMMOD) by the average of their 3-, 6- and 12-month returns; keep the top 3 that also beat cash; "
              "weight them by inverse volatility; scale the book to the volatility cap; never levered; trade only when "
              "the book is more than the no-trade band away from target.")


def _ledger(hid: str) -> dict:
    try:
        for x in json.loads((ROOT / "state" / "hypotheses.json").read_text())["entries"]:
            if x.get("id") == hid:
                return {k: x.get(k) for k in ("id", "idea", "status", "why", "evidence", "updated")}
    except Exception:  # noqa: BLE001
        pass
    return {"id": hid, "missing": True}


def bot_specs(cfg_path: Optional[Path] = None) -> list:
    from bot import config
    c = config.load()
    lt_live = R.live_keys("long-term", cfg_path)
    dt_live = R.live_keys("day-trader", cfg_path)
    out = [
        {"strategy": "cash-policy-long-term", "version": 0, "bot": "long-term",
         "rules": "Cash paper policy: hold the T-bill fund (bot/strategy_config.py long_term_policy); no strategy orders.",
         "params": {}, "universe": ["cash ETF"], "data_period": ["2007-07-02", "2025-11-28"],
         "evidence": {"note": "the fallback every candidate must beat when nothing is live"}, "track": {"provider": "cash"},
         "live_at_registration": not lt_live, "source": "bot/strategy_config.py"},
        {"strategy": "cash-policy-day-trader", "version": 0, "bot": "day-trader",
         "rules": "No-trade paper policy: no new day-trading orders (bot/strategy_config.py); shadows journaled only.",
         "params": {}, "universe": ["cash"], "data_period": ["2007-07-02", "2025-11-28"],
         "evidence": {"note": "the fallback every candidate must beat when nothing is live"}, "track": {"provider": "cash"},
         "live_at_registration": not dt_live, "source": "bot/strategy_config.py"},
        {"strategy": "core", "version": 1, "bot": "long-term", "rules": CORE_RULES,
         "params": {"vol_cap": c["vol_cap"], "max_weight": c["max_single_asset"], "no_trade_band": c["no_trade_band"],
                    "cost_bps": c["cost_bps"]},
         "universe": ["US", "INTL", "BONDS", "LONGBONDS", "REIT", "GOLD", "COMMOD", "CASH"],
         "data_period": ["1987-01-01", "2026-11-30"],
         "evidence": {"ledger": _ledger("H-008"), "validated": False,
                      "note": "experimental: does not meet the FB40 standard (deflated Sharpe 0.855 for its family vs 0.95)"},
         "track": {"provider": "bot-core", "name": "CORE", "vol_cap": c["vol_cap"], "max_weight": c["max_single_asset"],
                   "cost_bps": c["cost_bps"], "band": c["no_trade_band"]},
         "live_at_registration": "core@v1" in lt_live, "source": "bot/strategies.py, 02 - Risk Limits.md"},
        {"strategy": "orb-pair", "version": 1, "bot": "day-trader",
         "rules": "Live rule H-006: SPY+QQQ confirmed opening-range breakout, 20-day trend filter, 3x target (bot/daytrade_live.py)",
         "params": {"target_r": 3, "trend_days": 20}, "universe": ["SPY", "QQQ"], "data_period": ["2025-01-01", "2026-12-06"],
         "evidence": {"ledger": _ledger("H-006")},
         "track": {"provider": "none", "why": "intraday rule: no daily-track provider yet (needs a replay of 5-minute bars)"},
         "live_at_registration": "orb-pair@v1" in dt_live, "source": "bot/daytrade_live.py"},
        {"strategy": "skill-pack", "version": 1, "bot": "day-trader",
         "rules": "Skill-pack breakout filter (bot/skill_trader.py), paper trial H-007",
         "params": {}, "universe": ["US large caps"], "data_period": ["2026-11-24", "2026-12-01"],
         "evidence": {"ledger": _ledger("H-007")},
         "track": {"provider": "none", "why": "intraday rule: no daily-track provider yet"},
         "live_at_registration": "skill-pack@v1" in dt_live, "source": "bot/skill_trader.py"},
    ]
    return out


def loop_specs() -> list:
    from tools.loop import memory as M
    from tools.loop.strategies import load
    out, seen = [], set()
    for e in M.records(kind="experiment"):
        if e.get("status") == "skipped" or not e.get("params"):
            continue
        sid = e["family"].split(":", 1)[1]
        key = f"{sid}@v{e['version']}"
        if key in seen:
            continue                     # first freeze wins; a re-run of the same version is a new experiment, not a new spec
        seen.add(key)
        try:
            m = load(sid)
        except Exception:  # noqa: BLE001
            continue
        res = e.get("results") or {}
        split = res.get("split") or {}
        params = dict(x.split("=") for x in e["params"].split(","))
        out.append({"strategy": sid.replace("_", "-"), "version": e["version"], "bot": "long-term",
                    "rules": m.RULES + ("" if not e.get("patches") else f" Patches: {', '.join(e['patches'])}."),
                    "params": params, "params_grid": getattr(m, "GRID", None), "universe": sorted(m.UNIVERSE),
                    "data_period": e.get("period"),
                    "evidence": {"experiment_id": e["experiment_id"], "protocol_id": e.get("protocol_id"),
                                 "verdict": e.get("verdict"), "reason": e.get("reason"), "trials_family": e.get("trials"),
                                 "deflated_sharpe": res.get("deflated_sharpe"), "pbo": (res.get("pbo") or {}).get("pbo"),
                                 "oos": split.get("out_of_sample"), "holdout": split.get("holdout"),
                                 "trial_counts": res.get("trial_counts")},
                    "track": {"provider": "loop", "sid": sid, "patches": e.get("patches") or [], "params": e["params"]},
                    "library_id": e.get("library_id"), "source": "tools/loop (research loop)"})
    return out


def seed(*, path: Optional[Path] = None, cfg_path: Optional[Path] = None, include_loop: bool = True) -> dict:
    out = {"registered": [], "rejected": []}
    specs = bot_specs(cfg_path) + (loop_specs() if include_loop else [])
    for s in specs:
        n = s.pop("version")
        k = f"{s['strategy']}@v{n}"
        if R.spec(k, path) is not None:
            continue
        R.register(s, version=n, path=path, by="tools/gate seed")
        out["registered"].append(k)
        ev = s.get("evidence") or {}
        if ev.get("verdict") == "rejected":
            DC.reject(k, f"evidence pipeline rejected it ({ev.get('experiment_id')}): {ev.get('reason')}",
                      "tools/loop evidence pipeline", path=path)
            out["rejected"].append(k)
    return out


def daily(*, path: Optional[Path] = None, cfg_path: Optional[Path] = None, include_loop: bool = True, **kw) -> dict:
    out = {"seed": seed(path=path, cfg_path=cfg_path, include_loop=include_loop), "gated": [], "shadow_started": []}
    gated = {r["data"]["candidate"] for r in R.records("gate", path=path)}
    for v in R.versions(path=path):
        k = v["key"]
        if k in gated or R.stage(k, path, cfg_path) != "registered":
            continue
        if (v.get("evidence") or {}).get("verdict") != "pass":
            continue                     # the gate is spent only on versions their own pipeline passed
        G.evaluate(k, path=path, cfg_path=cfg_path, **{x: y for x, y in kw.items() if x in ("audit_fn", "verdict_fn", "track_fn")})
        out["gated"].append(k)
    for v in R.versions(path=path):
        if R.stage(v["key"], path, cfg_path) == "gate_passed":
            SH.start(v["key"], path=path, cfg_path=cfg_path, **{x: y for x, y in kw.items() if x == "track_fn"})
            out["shadow_started"].append(v["key"])
    out["shadow"] = SH.run(path=path, cfg_path=cfg_path, **{x: y for x, y in kw.items() if x == "track_fn"})
    out["approvals"] = DC.sync(path=path, cfg_path=cfg_path,
                               **{x: y for x, y in kw.items() if x in ("status_fn", "switch_fn", "propose_fn")})
    return out
