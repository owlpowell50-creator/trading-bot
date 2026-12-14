"""The version gate: may a new strategy version replace the one live on paper?

Owner's rule (Oliver, 14 Dec 2026): a new version must beat the current live-on-paper version OUT OF SAMPLE, AFTER
COSTS, on the SAME TEST PERIOD, with the OVERFITTING AUDIT PASSED and its TRIALS COUNTED. Then it runs in shadow
beside the live version (tools/gate/shadow.py) and goes to the owner's approval list; nothing here switches a bot.

Every criterion must hold (stricter is allowed, looser never):

  pipeline_pass       the candidate's own evidence-pipeline verdict is "pass" (tools/loop/pipeline.py or a
                      tools.evidence protocol result)
  audit_passed        the overfitting audit (tools/loop/overfit.py) says "no sign of overfitting"
  trials_counted      the audit counted the idea's tries and the repository-wide trial count
  same_period         candidate and incumbent cover the same out-of-sample days: 2021-01-01 (after the development
                      years, tools.evidence.bar.DEV_END) to 2025-11-28 (the last usable day, tools/loop/data.py);
                      at least 95% of those days present in both tracks
  sharpe_gain         Sharpe over cash after 1x costs at least 0.10 above the incumbent's (bar's
                      sharpe_gain_vs_benchmark_min)
  ci_excludes_zero    the 95% paired block-bootstrap interval of the Sharpe difference lies above zero
                      (bar's sharpe_diff_ci_level and tools.evidence.stats.sharpe_diff_bootstrap)
  double_costs        still a higher Sharpe than the incumbent when every trade costs twice as much
  return_not_lower    total return after costs on the same days at least the incumbent's
  holdout_not_worse   on the holdout alone (2023-01-01 to 2025-11-28) a Sharpe at least the incumbent's
  drawdown            worst fall inside the bot's limit (long-term 25% halt; day-trader 8% kill switch drawdown; read
                      through bot.risk_lock) and, against a strategy, no more than 5 points deeper than its worst fall

No current version: when nothing is live on paper for the bot (both bots are on the cash / no-trade policy for new
strategies since 7 Dec 2026), the incumbent is that cash policy itself ("cash-policy-<bot>@v0": the cash ETF BIL,
no costs). A candidate then has to clear its own evidence pipeline (which already demands beating SPY) AND beat
cash on the same days. The day-trader has no daily-track provider yet, so a day-trading candidate fails closed.

One gate evaluation per (candidate spec, incumbent spec): re-running returns the same record, so the holdout is not
read twice for the same pair and no extra trial is spent. Every evaluation is a trial and is counted (trials()).
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Callable, Optional

from . import registry as R, tracks as TR

ROOT = Path(__file__).resolve().parents[2]
CRITERIA_VERSION = "GATE-1 (14 Dec 2026)"
OOS = ("2021-01-01", "2025-11-28")
HOLDOUT = ("2023-01-01", "2025-11-28")
SHARPE_GAIN_MIN = 0.10
COVER_MIN = 0.95
DD_SLACK = 0.05
CI_LEVEL = 0.95


def _limits() -> dict:
    try:
        from bot import risk_lock as RL
        L = dict(RL.LIMITS)
        return {"long-term": float(L["MAX_DRAWDOWN_HALT_LONG_TERM"]), "day-trader": float(L["MAX_DRAWDOWN"])}
    except Exception:  # noqa: BLE001 - unreadable limits: use the tightest known values
        return {"long-term": 0.25, "day-trader": 0.08}


def _bar_values():
    """The gate reads its thresholds from the evidence bar when it can, so it can never be looser than the bar."""
    global SHARPE_GAIN_MIN, CI_LEVEL
    try:
        from tools.evidence import bar
        c = bar.default_criteria("long-term")
        SHARPE_GAIN_MIN = max(SHARPE_GAIN_MIN, float(c["sharpe_gain_vs_benchmark_min"]))
        CI_LEVEL = max(CI_LEVEL, float(c["sharpe_diff_ci_level"]))
    except Exception:  # noqa: BLE001
        pass


_bar_values()


# ------------------------------------------------------------------------------------------------------ adapters
def pipeline_verdict(spec: dict) -> dict:
    """The candidate's evidence-pipeline verdict, read from the record it names (never from the spec's own copy)."""
    ev = spec.get("evidence") or {}
    xid = ev.get("experiment_id")
    if xid:
        try:
            from tools.loop import memory as M
            hit = [r for r in M.records(kind="experiment") if r.get("experiment_id") == xid]
        except Exception as e:  # noqa: BLE001
            return {"verdict": None, "source": f"loop memory unreadable: {e}"}
        return {"verdict": hit[-1].get("verdict") if hit else None, "source": f"state/loop/experiments.jsonl {xid}"}
    pid = ev.get("protocol_id")
    if pid:
        try:
            from tools.evidence import registry as ER
            res = [r for r in ER.results() if r.get("protocol_id") == pid]
        except Exception as e:  # noqa: BLE001
            return {"verdict": None, "source": f"evidence registry unreadable: {e}"}
        v = (res[-1].get("result") or res[-1]).get("verdict") if res else None
        return {"verdict": v, "source": f"state/evidence/registry.jsonl {pid}"}
    return {"verdict": None, "source": "the spec names no evidence-pipeline record"}


def audit_for(spec: dict) -> dict:
    """The overfitting audit (tools/loop/overfit.py, built by the overfitting-audit work). Missing = not passed."""
    try:
        from tools.loop import overfit
    except Exception:  # noqa: BLE001
        return {"passed": False, "verdict": "not audited: tools/loop/overfit.py is not available", "tries": None,
                "tries_global": None, "record": None}
    t = spec["track"]
    try:
        if t.get("provider") == "loop":
            return overfit.verdict_for(f"loop:{t['sid']}", spec["version"])
        inp = (spec.get("evidence") or {}).get("audit_input")
        if inp:
            p = Path(inp) if Path(inp).is_absolute() else ROOT / inp
            return overfit.audit(json.loads(p.read_text()))
    except Exception as e:  # noqa: BLE001
        return {"passed": False, "verdict": f"audit failed to run: {type(e).__name__}: {e}", "tries": None,
                "tries_global": None, "record": None}
    return {"passed": False, "verdict": "not audited: the spec gives no audit input", "tries": None,
            "tries_global": None, "record": None}


# ------------------------------------------------------------------------------------------------------ maths
def _sharpe(x) -> Optional[float]:
    n = len(x)
    if n < 2:
        return None
    m = sum(x) / n
    v = sum((a - m) ** 2 for a in x) / (n - 1)
    return 0.0 if v <= 1e-18 else m / math.sqrt(v) * math.sqrt(252)


def _worst_fall(r) -> float:
    v, peak, dd = 1.0, 1.0, 0.0
    for x in r:
        v *= 1 + x
        peak = max(peak, v)
        dd = min(dd, v / peak - 1)
    return dd


def _total(r) -> float:
    return math.prod(1 + x for x in r) - 1


def compare(cand: dict, inc: dict, cash: dict, window=OOS, cost_mult: float = 1.0) -> dict:
    """Candidate vs incumbent on the same days, after costs, Sharpe over cash."""
    ab = TR.common(cand, inc, window[0], window[1], cost_mult)
    ac = TR.common(cand, cash, window[0], window[1])
    cr = dict(zip(ac["days"], ac["b"]))
    days = [d for d in ab["days"] if d in cr]
    ia = {d: x for d, x in zip(ab["days"], ab["a"])}
    ib = {d: x for d, x in zip(ab["days"], ab["b"])}
    a = [ia[d] for d in days]
    b = [ib[d] for d in days]
    xa = [ia[d] - cr[d] for d in days]
    xb = [ib[d] - cr[d] for d in days]
    sa, sb = _sharpe(xa), _sharpe(xb)
    return {"days": len(days), "first": days[0] if days else None, "last": days[-1] if days else None,
            "candidate": {"sharpe": sa, "total_return": _total(a), "worst_fall": _worst_fall(a)},
            "incumbent": {"sharpe": sb, "total_return": _total(b), "worst_fall": _worst_fall(b)},
            "sharpe_diff": None if sa is None or sb is None else sa - sb, "_x": (xa, xb)}


def _expected_days(window, track_fn: Callable = TR.daily) -> int:
    """Trading days in the window, from the cash ETF's own calendar."""
    try:
        t = track_fn({"provider": "cash"}, window[1])
        return sum(1 for d in t["net"] if window[0] <= d <= window[1])
    except Exception:  # noqa: BLE001
        return 0


# ------------------------------------------------------------------------------------------------------ the gate
def gate_id(cand_spec: dict, inc_spec: dict) -> str:
    h = hashlib.sha256(f"{cand_spec['spec_hash']}|{inc_spec['spec_hash']}|{CRITERIA_VERSION}".encode()).hexdigest()
    return f"GV-{h[:12]}"


def evaluate(key: str, incumbent: Optional[str] = None, *, path: Optional[Path] = None, cfg_path: Optional[Path] = None,
             audit_fn: Callable = audit_for, verdict_fn: Callable = pipeline_verdict,
             track_fn: Callable = TR.daily) -> dict:
    """Run the gate for one candidate version and record the result (idempotent per candidate/incumbent pair)."""
    cs = R.spec(key, path)
    if cs is None:
        raise KeyError(f"{key} is not registered (tools.gate.registry.register first)")
    inc_key = incumbent or R.incumbent(cs["bot"], cs["strategy"], cfg_path)
    if inc_key == key:
        raise ValueError(f"{key} is already the live version")
    ins = R.spec(inc_key, path)
    if ins is None:
        raise KeyError(f"incumbent {inc_key} has no frozen spec in the registry (run `python -m tools.gate seed`)")
    gid = gate_id(cs, ins)
    old = R.log(path).get(gid)
    if old is not None:
        return old
    crit, facts = {}, {"incumbent": inc_key, "window": list(OOS), "holdout": list(HOLDOUT)}
    pv = verdict_fn(cs)
    crit["pipeline_pass"] = {"ok": pv.get("verdict") == "pass", "value": pv.get("verdict"), "source": pv.get("source")}
    au = audit_fn(cs) or {}
    crit["audit_passed"] = {"ok": au.get("passed") is True, "value": au.get("verdict"), "record": au.get("record")}
    crit["trials_counted"] = {"ok": bool(au.get("tries")) and au.get("tries_global") is not None,
                              "value": {"tries": au.get("tries"), "tries_global": au.get("tries_global")}}
    try:
        ct = track_fn(cs["track"], OOS[1])
        it = track_fn(ins["track"], OOS[1])
        cash = track_fn({"provider": "cash"}, OOS[1])
    except TR.NoTrack as e:
        ct = None
        crit["same_period"] = {"ok": False, "value": f"no daily track: {e}"}
    except Exception as e:  # noqa: BLE001 - a track that cannot be rebuilt fails the gate, it is never skipped
        ct = None
        crit["same_period"] = {"ok": False, "value": f"track could not be rebuilt: {type(e).__name__}: {e}"}
    if ct is not None:
        exp = _expected_days(OOS, track_fn) or 1
        full = compare(ct, it, cash, OOS)
        two = compare(ct, it, cash, OOS, cost_mult=2.0)
        hold = compare(ct, it, cash, HOLDOUT)
        cover = full["days"] / exp
        crit["same_period"] = {"ok": cover >= COVER_MIN, "value": round(cover, 4),
                               "days": full["days"], "first": full["first"], "last": full["last"]}
        crit["sharpe_gain"] = {"ok": full["sharpe_diff"] is not None and full["sharpe_diff"] >= SHARPE_GAIN_MIN,
                               "value": full["sharpe_diff"], "threshold": SHARPE_GAIN_MIN}
        from tools.evidence import stats as ES
        bs = ES.sharpe_diff_bootstrap(full["_x"][0], full["_x"][1], level=CI_LEVEL)
        crit["ci_excludes_zero"] = {"ok": bool(bs) and bs["lo"] > 0, "value": None if not bs else
                                    {"lo": bs["lo"], "hi": bs["hi"], "level": bs["level"]}}
        crit["double_costs"] = {"ok": two["sharpe_diff"] is not None and two["sharpe_diff"] > 0, "value": two["sharpe_diff"]}
        crit["return_not_lower"] = {"ok": full["candidate"]["total_return"] >= full["incumbent"]["total_return"],
                                    "value": [full["candidate"]["total_return"], full["incumbent"]["total_return"]]}
        hs = (hold["candidate"]["sharpe"], hold["incumbent"]["sharpe"])
        crit["holdout_not_worse"] = {"ok": None not in hs and hs[0] >= hs[1], "value": list(hs)}
        lim = _limits()[cs["bot"]]
        cw, iw = full["candidate"]["worst_fall"], full["incumbent"]["worst_fall"]
        rel = inc_key.startswith("cash-policy-") or cw >= iw - DD_SLACK     # vs cash only the bot's own limit applies
        crit["drawdown"] = {"ok": rel and cw >= -lim, "value": [cw, iw], "limit": -lim}
        facts.update({"oos": {k: v for k, v in full.items() if k != "_x"},
                      "double_costs": {k: v for k, v in two.items() if k != "_x"},
                      "holdout_only": {k: v for k, v in hold.items() if k != "_x"}})
    passed = all(c["ok"] for c in crit.values())
    failed = [k for k, c in crit.items() if not c["ok"]]
    data = {"candidate": key, "incumbent": inc_key, "passed": passed, "failed": failed, "criteria": crit,
            "facts": facts, "criteria_version": CRITERIA_VERSION, "audit": {k: au.get(k) for k in ("verdict", "record", "flags")},
            "pipeline": pv, "data_fingerprint": data_fingerprint(),
            "note": "the out-of-sample years were never used to choose the parameters; the holdout is re-read here "
                    "for the comparison only. The real unseen test is the forward shadow run."}
    return R.event("gate", gid, data, ref=key, path=path)


def data_fingerprint() -> dict:
    out = {}
    for rel in ("data/history.csv", "data/loop/prices.csv"):
        p = ROOT / rel
        out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None
    return out


def trials(strategy: Optional[str] = None, path: Optional[Path] = None) -> int:
    """Gate evaluations so far (each one is a selection between versions, so each is a trial)."""
    return sum(1 for r in R.records("gate", path=path)
               if strategy is None or R.split(r["data"]["candidate"])[0] == strategy)


def status(key: str, path: Optional[Path] = None, cfg_path: Optional[Path] = None) -> dict:
    """Read-only: {"key", "stage", "passed", "record"} for the approval list and other modules."""
    g = [r for r in R.records("gate", path=path) if r["data"]["candidate"] == key]
    st = R.stage(key, path, cfg_path)
    last = g[-1] if g else None
    return {"key": key, "stage": st, "passed": bool(last and last["data"]["passed"]),
            "record": last["id"] if last else None, "failed": last["data"]["failed"] if last else None}


def check(candidate: dict, *, path: Optional[Path] = None, cfg_path: Optional[Path] = None, **kw) -> dict:
    """Entry point for other producers (e.g. the weekly paper-trade learner): register the frozen spec (or name an
    existing key) and run the gate. Returns {"key", "verdict": "pass"|"fail", "passed", "stage", "reasons", "record"}."""
    if candidate.get("key"):
        key = candidate["key"]
    else:
        spec = {k: v for k, v in candidate.items() if k != "version"}
        key = R.register(spec, path=path, by=candidate.get("source") or "tools.gate.check")["id"]
    rec = evaluate(key, path=path, cfg_path=cfg_path, **kw)
    d = rec["data"]
    reasons = [f"{k}: {d['criteria'][k].get('value')}" for k in d["failed"]]
    return {"key": key, "verdict": "pass" if d["passed"] else "fail", "passed": d["passed"],
            "stage": R.stage(key, path, cfg_path), "reasons": reasons, "record": rec["id"]}
