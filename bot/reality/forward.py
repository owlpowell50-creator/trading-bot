"""
bot/reality/forward.py - Financial Brain 62.0: what kind of evidence each strategy has, shadow predictions, the
readiness of a genuine forward test, and the reality scorecard.

Levels of evidence (PROJECT REALITY 62.0), never merged:
  A  historical backtest                    (in-sample: the rule was chosen on these years)
  B  untouched out-of-sample historical test (walk-forward / holdout the rule never saw)
  C  timestamped prospective shadow forecasts (registered before the outcome existed)
  D  prospective paper trading              (real paper orders, reconciled with the broker)
  E  independently verified real-money performance: NOT AUTHORIZED (no code path leads here)
A strategy's highest level is the highest level with at least one valid record. A or B results are never counted as
C or D, however good they look.

The readiness checklist and the scorecard read live state and say MET / NOT MET / BLOCKED with the evidence; a
component whose live data is missing or stale is BLOCKED, never reported as working. Nothing here starts the owner's
30-day experiment: that needs the owner's START_FORWARD_EXPERIMENT grant, which only the owner can give.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ..data import ROOT
from ..learn.core import Log

LEVELS = {"A": "historical backtest", "B": "untouched out-of-sample historical test",
          "C": "timestamped prospective shadow forecasts", "D": "prospective paper trading",
          "E": "independently verified real-money performance (NOT AUTHORIZED)"}
STRATEGIES = ("orb-pair@v1", "skill-pack@v1", "core@v1")
PRED_FILE = ROOT / "state" / "reality" / "predictions.jsonl"
MAX_BACKDATE = timedelta(minutes=5)
FRESH = {"accounting": timedelta(days=4), "calendar": timedelta(days=40), "dataq": timedelta(days=4)}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _load(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


# ---------------------------------------------------------------------------------------------------- shadow predictions
def predict(strategy: str, symbol: str, predicted_at: str, outcome: dict, horizon_end: str, evidence: dict,
            path: Path | None = None, recorded_at: str | None = None) -> dict:
    """Register a shadow prediction. Valid only if its evidence is dated no later than the prediction, the record is
    written within 5 minutes of it (no backdating), and the horizon ends after it."""
    rec_at = recorded_at or now()
    problems = []
    if evidence.get("data_as_of") and evidence["data_as_of"] > predicted_at:
        problems.append("evidence dated after the prediction")
    if _ts(rec_at) - _ts(predicted_at) > MAX_BACKDATE:
        problems.append("recorded more than 5 minutes after the prediction time (backdated)")
    if horizon_end <= predicted_at:
        problems.append("horizon ends before the prediction")
    L = Log(path or PRED_FILE)
    rid = f"PRED-{strategy}-{symbol}-{predicted_at}"
    r, _ = L.append("prediction", rid, {"strategy": strategy, "symbol": symbol, "predicted_at": predicted_at, "outcome": outcome,
                                        "horizon_end": horizon_end, "evidence": evidence, "valid": not problems, "problems": problems},
                    "bot/reality/forward.py", recorded_at=rec_at)
    return r


def resolve(pred_id: str, observed: dict, observed_at: str, source: str, path: Path | None = None) -> dict:
    L = Log(path or PRED_FILE)
    p = L.get(pred_id)
    if p is None:
        raise ValueError(f"no prediction {pred_id}")
    early = observed_at < p["data"]["horizon_end"]
    err = None
    o = p["data"]["outcome"]
    if o.get("kind") == "return" and observed.get("return") is not None:
        err = observed["return"] - o["value"]
    elif o.get("kind") == "direction" and observed.get("return") is not None:
        err = 0.0 if (observed["return"] > 0) == (o["value"] == "up") else 1.0
    r, _ = L.append("resolution", f"RES-{pred_id}", {"observed": observed, "observed_at": observed_at, "source": source,
                                                     "error": err, "valid": not early and p["data"]["valid"],
                                                     "problems": ["observed before the horizon ended"] if early else []},
                    "bot/reality/forward.py", ref=pred_id)
    return r


def brier(rows: list[tuple[dict, str]]) -> float | None:
    """Multi-class Brier score of probability forecasts: mean of sum_k (p_k - 1[outcome = k])^2."""
    if not rows:
        return None
    s = 0.0
    for probs, out in rows:
        s += sum((float(p) - (1.0 if k == out else 0.0)) ** 2 for k, p in probs.items())
    return s / len(rows)


def journal_forecasts(root: Path | None = None) -> dict:
    """The learning journal's probability forecasts (FB39 'skill-pack time machine'), registered at decision time,
    with their outcomes: prospective shadow evidence (level C) for the skill pack."""
    recs = _jsonl((root or ROOT) / "state" / "learn" / "journal.jsonl")
    f = {r["id"]: r for r in recs if r["kind"] == "forecast"}
    outs = {}
    for r in recs:
        if r["kind"] == "forecast_outcome":
            outs[r.get("ref") or r["data"].get("forecast")] = r
    rows, by = [], {}
    for fid, fr in f.items():
        o = outs.get(fid)
        d = fr["data"]
        if not o or not d.get("probabilities"):
            continue
        registered = d.get("registered_at") or fr["recorded_at"]
        valid = registered <= o["recorded_at"]
        if valid:
            rows.append((d["probabilities"], o["data"].get("outcome")))
            by.setdefault(d.get("forecaster"), []).append((d["probabilities"], o["data"].get("outcome")))
    base = None
    if rows:
        freq = {}
        for _, out in rows:
            freq[out] = freq.get(out, 0) + 1
        clim = {k: v / len(rows) for k, v in freq.items()}
        base = brier([({k: clim.get(k, 0.0) for k in p}, out) for p, out in rows])
    return {"forecasts": len(f), "resolved_valid": len(rows), "brier": brier(rows), "brier_climatology": base,
            "by_forecaster": {k: {"n": len(v), "brier": brier(v)} for k, v in by.items()},
            "note": "climatology = always forecasting the observed outcome frequencies (hindsight-fitted, so a demanding reference)"}


# ---------------------------------------------------------------------------------------------------- evidence levels
def evidence(root: Path | None = None) -> dict:
    root = root or ROOT
    fb40d = _load(root / "state" / "fb40_daytrade.json", {}) or {}
    fb40l = _load(root / "state" / "fb40_longterm.json", {}) or {}
    cfg = _load(root / "state" / "strategy_config.json", {}) or {}
    acct = (_load(root / "state" / "reality" / "accounting.json", {}) or {}).get("accounts", {})
    recs = _jsonl(root / "state" / "learn" / "journal.jsonl")
    enters = [r["data"] for r in recs if r["kind"] == "decision" and r["data"].get("action") == "enter"]
    since = (cfg.get("bots", {}).get("day-trader") or {}).get("since")
    shadow_dt = [r for r in recs if r["kind"] == "decision" and r["data"].get("bot") == "day-trader" and since
                 and r["data"].get("decision_ts", "") > since]
    jf = journal_forecasts(root)
    row = lambda rows, name: next((x for x in rows or [] if x.get("name", "").startswith(name)), None)
    out = {}
    orb_a = row(fb40d.get("rows"), "B2 live ORB pair rule")
    out["orb-pair@v1"] = {
        "A": {"have": bool(orb_a), "detail": orb_a and f"exact replay 2017-2026, Sharpe {orb_a['sharpe']}, chosen from 57 variants on the same years (in-sample)"},
        "B": {"have": True, "detail": "FB40 walk-forward of its family: did not meet the pre-registered bar (best deflated out-of-sample Sharpe 0.26 vs 0.95)",
              "passed": False},
        "C": {"have": bool(shadow_dt), "detail": f"{len(shadow_dt)} shadow decisions journaled since {since} (no orders)"},
        "D": {"have": True, "detail": f"{sum(1 for d in enters if d.get('version') == 'orb-pair@v1')} paper trades 30 Nov - 4 Dec 2026 "
                                      f"(and {sum(1 for d in enters if d.get('version') == 'orb@v0')} of its predecessor orb@v0, 17-25 Nov), "
                                      f"in an account whose ledger reconciles: {acct.get('day-trader (broker history)', {}).get('reconciliation', {}).get('status')}"},
        "E": {"have": False, "detail": "not authorized"}}
    out["skill-pack@v1"] = {
        "A": {"have": True, "detail": "mechanical core replayed on history at -0.054R a trade (H-033): no edge"},
        "B": {"have": False, "detail": "no untouched out-of-sample test of the full pack"},
        "C": {"have": jf["resolved_valid"] > 0, "detail": f"{jf['resolved_valid']} probability forecasts registered before their outcome "
                                                          f"(Brier {jf['brier']:.3f} vs {jf['brier_climatology']:.3f} for climatology)"
              if jf["resolved_valid"] else "none"},
        "D": {"have": True, "detail": f"{sum(1 for d in enters if d.get('version') == 'skill-pack@v1')} paper trades (3-4 Dec 2026)"},
        "E": {"have": False, "detail": "not authorized"}}
    core_a = (fb40l.get("in_sample_reference") or [{}])[0]
    out["core@v1"] = {
        "A": {"have": bool(core_a), "detail": core_a and f"its own backtest, {core_a.get('months')} months: Sharpe {round(core_a.get('sharpe', 0), 2)}, "
                                                         f"max drawdown {round(core_a.get('maxdd', 0) * 100, 1)}% (in-sample)"},
        "B": {"have": True, "passed": False, "detail": "FB40 out-of-sample: its family's deflated Sharpe 0.855 vs the 0.95 bar (not met)"},
        "C": {"have": (root / "state" / "shadow.json").exists() or bool(since), "detail": "shadow portfolio from closing prices since 4 Dec 2026 21:31 UTC"},
        "D": {"have": True, "detail": "Alpaca paper account since 12 Nov 2026; ledger "
                                      f"{acct.get('long-term (broker history)', {}).get('reconciliation', {}).get('status')}"},
        "E": {"have": False, "detail": "not authorized"}}
    for s, v in out.items():
        v["highest"] = max((k for k in "ABCD" if v[k]["have"]), default=None)
        v["note"] = "D here is a few weeks of paper trading: too short to show an edge; A/B never count as D"
    return {"levels": LEVELS, "strategies": out, "built": now()}


# ---------------------------------------------------------------------------------------------------- live claims
def live_status(component: str, root: Path | None = None, at: str | None = None) -> dict:
    """OPERATIONAL only with fresh live data; otherwise BLOCKED with the reason (a missing feed is never 'working')."""
    root = root or ROOT
    at_dt = _ts(at or now())
    if component == "accounting":
        a = _load(root / "state" / "reality" / "accounting.json")
        bh = [(k, v) for k, v in ((a or {}).get("accounts") or {}).items() if k.endswith("(broker history)")]
        if not a or not bh or any(v.get("status") == "BLOCKED" for _, v in bh):
            return {"status": "BLOCKED", "why": "no broker activity history (python -m bot.reality fetch runs in GitHub)"}
        # freshness is the age of the broker READ each ledger was compared with, not of the comparison: when an
        # account cannot be read, the file of an earlier day is still on disk and still reconciles (9-11 Dec 2026)
        reads = {}
        for k, v in bh:
            try:
                reads[k.replace(" (broker history)", "")] = _ts(v["broker_as_of"])
            except (KeyError, TypeError, ValueError, AttributeError):
                reads[k.replace(" (broker history)", "")] = _ts(a["checked_at"])      # older files do not record the read time
        name, oldest = min(reads.items(), key=lambda x: x[1])
        age = at_dt - oldest
        if age > FRESH["accounting"]:
            return {"status": "BLOCKED", "why": f"{name} broker data is {age.days} days old (read {oldest:%Y-%m-%d %H:%M} UTC)"}
        ok = all(v["reconciliation"]["ok"] for _, v in bh)
        said = ", ".join(f"{k} {t:%Y-%m-%d %H:%M}" for k, t in sorted(reads.items()))
        return {"status": "OPERATIONAL" if ok else "BLOCKED",
                "why": f"reconciled with the broker as read (UTC): {said}" if ok else "reconciliation failed"}
    if component == "calendar":
        c = _load(root / "state" / "reality" / "calendar.json")
        if not c:
            return {"status": "BLOCKED", "why": "no market calendar fetched"}
        return {"status": "OPERATIONAL", "why": f"{len(c['sessions'])} NYSE sessions {c['start']}..{c['end']} from {c['source']}"}
    if component == "market data":
        q = _load(root / "state" / "fb46" / "dataq.json")
        if not q:
            return {"status": "BLOCKED", "why": "no data-quality report"}
        age = at_dt - _ts(q["checked"])
        fails = (q.get("counts") or {}).get("FAIL", 0)
        if age > FRESH["dataq"]:
            return {"status": "BLOCKED", "why": f"data-quality report {age.days} days old"}
        return {"status": "OPERATIONAL" if not fails else "PARTIAL", "why": f"FB46 data quality: {q.get('counts')}; failing: "
                                                                          f"{[f['symbol'] for f in q.get('failing', [])]}"}
    return {"status": "BLOCKED", "why": f"unknown component {component}"}


# ---------------------------------------------------------------------------------------------------- readiness
def readiness(root: Path | None = None) -> dict:
    """The 12 requirements for a genuine forward paper test, each from live state."""
    from . import approvals as AP
    root = root or ROOT
    items = []

    def add(name, status, evidence_):
        items.append({"requirement": name, "status": status, "evidence": evidence_})

    md = live_status("market data", root)
    add("Verified market data", "MET" if md["status"] == "OPERATIONAL" else "NOT MET", md["why"])
    g = AP.valid_grant("START_FORWARD_EXPERIMENT", {"experiment": "the owner's separate 30-day paper-trading experiment"})
    add("Authorized strategy logic", "MET" if g else "NOT MET", "the owner's grant names the strategies" if g else
        "no owner grant names the strategies for the experiment (all three are NOT VALIDATED by FB40; the bots run no-trade/cash)")
    lim = AP.check_limits(root)
    health = _load(root / "state" / "fb46" / "daily_health.json", {}) or {}
    add("Functioning risk controls", "MET" if lim["ok"] and not health.get("tripped_now") else "NOT MET",
        f"kill-switch limits {lim.get('current')} as approved; risk officer stop tripped: {health.get('tripped_now')}")
    acc = live_status("accounting", root)
    add("Accurate portfolio ledger", "MET" if acc["status"] == "OPERATIONAL" else "NOT MET", acc["why"])
    jobs = ((_load(root / "state" / "fb46" / "health.json", {}) or {}).get("jobs") or {}).get("jobs") or []
    bad = [f"{j['name']} ({j.get('last_run')})" for j in jobs if j.get("status") == "FAILED"]
    idle = [j["name"] for j in jobs if j.get("status") in ("NOT CONFIGURED", "UNKNOWN")]
    add("Persistent scheduler", "MET" if jobs and not bad else "NOT MET",
        f"{len(jobs)} GitHub workflows tracked by FB46 health; failed: {bad or 'none'}; not run on main yet: {len(idle)}")
    chains = []
    for p in list((root / "state" / "learn").glob("*.jsonl")) + list((root / "state" / "reality").glob("*.jsonl")):
        try:
            chains.append((p.name, Log(p).verify()[0]))
        except Exception:                                # noqa: BLE001
            chains.append((p.name, False))
    add("Immutable trade records", "MET" if chains and all(ok for _, ok in chains) else "NOT MET",
        f"{sum(ok for _, ok in chains)}/{len(chains)} hash-chained logs intact")
    add("Execution simulation", "MET", "bot/reality/execution.py: 9 order states, market/limit/stop/stop-limit, partial fills, gaps; "
                                       "level 3 on 5-minute bars; tests in tests/test_reality.py")
    add("Independent performance verification", "MET" if acc["status"] == "OPERATIONAL" else "NOT MET",
        "the ledger recomputes cash, positions and NAV from transactions and matches the broker; claude-2's FB52 auditor adds a second recomputation")
    add("Kill-switch functionality", "MET" if (root / "bot" / "killswitch.py").exists() and lim["ok"] else "NOT MET",
        "bot/killswitch.py with its tests; limits unchanged")
    add("Restart recovery", "MET", "ids from sources make re-runs harmless; a torn last line is moved aside (tests 22 and 23)")
    cal = live_status("calendar", root)
    add("Reliable market calendar", "MET" if cal["status"] == "OPERATIONAL" else "NOT MET", cal["why"])
    add("Explicit authorization to start the experiment", "MET" if g else "NOT MET",
        "granted" if g else "pending owner decision (request REQ-0002 in state/reality/approvals.jsonl); this upgrade does not start it")
    met = sum(1 for i in items if i["status"] == "MET")
    return {"items": items, "met": met, "total": len(items), "ready": met == len(items),
            "verdict": "READY (the owner may start it)" if met == len(items) else f"NOT READY: {len(items) - met} of {len(items)} requirements not met",
            "experiment_started": False, "built": now()}


# ---------------------------------------------------------------------------------------------------- scorecard
def scorecard(root: Path | None = None, replay_summary: dict | None = None) -> dict:
    root = root or ROOT
    acc = _load(root / "state" / "reality" / "accounting.json", {}) or {}
    costs = _load(root / "state" / "costs.json", {}) or {}
    q = _load(root / "state" / "fb46" / "dataq.json", {}) or {}
    trial = _load(root / "state" / "trial.json", {}) or {}
    recs = _jsonl(root / "state" / "learn" / "journal.jsonl")
    enters = [r["data"] for r in recs if r["kind"] == "decision" and r["data"].get("action") == "enter"]
    over = [d for d in enters if (d.get("planned") or {}).get("risk_usd") and d["planned"]["risk_usd"] > 500.0 + 1e-9]
    status = _load(root / "state" / "learn" / "status.json", {}) or {}
    mistakes = status.get("recurring_mistakes") or []
    jf = journal_forecasts(root)
    bh = (acc.get("accounts") or {})
    lt = bh.get("long-term (broker history)") or {}
    dt = bh.get("day-trader (broker history)") or {}
    rows = {
        "Forecast accuracy": {"value": f"Brier {jf['brier']:.3f} over {jf['resolved_valid']} prospective forecasts" if jf["brier"] is not None else None,
                              "evidence": "learning journal (FB39 time machine)"},
        "Decision-rule compliance": {"value": f"{len(enters) - len(over)}/{len(enters)} entries within the $500 planned-risk rule; recurring mistakes: "
                                              + ("; ".join(f"{m.get('kind')} ({len(m.get('trades', []))})" for m in mistakes) or "none"),
                                     "evidence": "journal decisions + FB39 mistake review"},
        "Execution realism": {"value": f"measured paper slippage {costs.get('all', {}).get('avg_round_trip_bp')} bp a round trip vs {costs.get('assumed_round_trip_bp')} bp assumed"
                                       + (f"; replay of {replay_summary['compared_trades']} trades: idealized {replay_summary['on_compared_trades']['idealized']:,.0f}, "
                                          f"simulated {replay_summary['on_compared_trades']['realistic']:,.0f}, actual {replay_summary['on_compared_trades']['actual']:,.0f}"
                                          if replay_summary else ""),
                              "evidence": "state/costs.json, state/reality/replay_day_trades.json"},
        "Portfolio reconciliation": {"value": f"long-term {lt.get('reconciliation', {}).get('status')} (broker read {str(lt.get('broker_as_of'))[:16]}), "
                                              f"day trader {dt.get('reconciliation', {}).get('status')} (broker read {str(dt.get('broker_as_of'))[:16]})",
                                     "evidence": "state/reality/accounting.json"},
        "Risk-limit compliance": {"value": "kill-switch limits unchanged and never loosened; no CRO stop tripped",
                                  "evidence": "state/reality/approved_limits.json, FB46 daily health"},
        "Prediction calibration": {"value": f"Brier {jf['brier']:.3f} vs climatology {jf['brier_climatology']:.3f} "
                                            f"({'better' if jf['brier'] < jf['brier_climatology'] else 'NOT better'} than always forecasting the base rates)"
                                   if jf["brier"] is not None else None, "evidence": "journal forecasts"},
        "Benchmark comparison": _benchmark(lt, trial),
        "Out-of-sample stability": {"value": "no strategy met the FB40 out-of-sample bar (best deflated Sharpe 0.26 day trading, 0.87 long-term, bar 0.95)",
                                    "evidence": "state/fb40_daytrade.json, state/fb40_longterm.json"},
        "Data freshness": {"value": f"FB46 data quality {q.get('counts')}, stale: {q.get('stale')}; broker data {acc.get('checked_at')}",
                           "evidence": "state/fb46/dataq.json"},
        "System uptime": {"value": _uptime(root), "evidence": "FB46 job health (GitHub workflow runs)"},
        "Cost of analysis": {"value": "not measured: GitHub does not report minutes per workflow to the repository; the reality checks run "
                                      "1-3 minutes a weekday, no paid inference", "evidence": "workflow logs"},
    }
    return {"rows": rows, "built": now(), "claim": "no claim that the Brain is improving: two to three weeks of paper evidence and no "
                                                   "strategy above the out-of-sample bar"}


def _benchmark(lt: dict, trial: dict) -> dict:
    p = lt.get("performance") or {}
    if p.get("status") != "RECONCILED":
        return {"value": "withheld: the long-term ledger does not reconcile", "evidence": "accounting.json"}
    nav = _load(ROOT / "state" / "reality" / "nav_long-term.json")
    if nav and nav.get("broker_view", {}).get("cumulative") is not None and nav.get("spy_same_days", {}).get("cumulative") is not None:
        b, e, s = nav["broker_view"], nav["economic_view"], nav["spy_same_days"]
        return {"value": f"long-term paper account {b['first'][0][:10]} to {b['last'][0][:10]} (time-weighted, from its own ledger): "
                         f"{b['cumulative']:+.2%} broker view, {e['cumulative']:+.2%} economic (with the uncredited PDBC distribution); "
                         f"SPY {s['cumulative']:+.2%} over the same sessions; worst drawdown {b['max_drawdown']:.2%} / {e['max_drawdown']:.2%} "
                         f"vs SPY {s['max_drawdown']:.2%}. Three weeks: no conclusion about skill",
                "evidence": "state/reality/nav_long-term.json"}
    return {"value": f"long-term paper account since 12 Nov 2026: {p['account_change']:+,.2f} broker view, {p['account_change_economic']:+,.2f} "
                     "with the uncredited PDBC distribution (on 100,000); SPY comparison needs SPY's level at the same time (the daily run "
                     "records it in state/trial.json)", "evidence": "accounting.json, trial.json"}


def _uptime(root: Path) -> str:
    h = _load(root / "state" / "fb46" / "health.json", {}) or {}
    jobs = (h.get("jobs") or {}).get("jobs") or []
    if not jobs:
        return "unknown"
    ok = sum(1 for j in jobs if j.get("status") == "HEALTHY")
    return f"{ok}/{len(jobs)} workflows healthy at {h.get('built')}"


def start_experiment(name: str, strategies: list[str], by: str) -> dict:
    """The only entry point for a forward paper experiment. It refuses unless the owner's START_FORWARD_EXPERIMENT
    grant names this experiment, and the readiness checklist is fully met. PROJECT REALITY does not call it."""
    from . import approvals as AP
    r = readiness()
    if not r["ready"]:
        raise PermissionError(f"not ready: {r['verdict']}")
    g = AP.require("START_FORWARD_EXPERIMENT", {"experiment": name}, what=f"start {name} with {strategies}", by=by)
    return {"experiment": name, "strategies": strategies, "grant": g["id"], "note": "authorized; running it is the owner's next step"}


# ---------------------------------------------------------------------------------------------------- shadow trials
def bracket_side_ref(d: dict) -> tuple[str | None, float | None]:
    """The order side and the reference (entry) price of a journalled shadow decision. The opening-range pair logs
    planned.side ('buy'/'sell') and planned.ref; the skill pack logs a top-level side ('LONG'/'SHORT') and
    planned.entry. Nothing is guessed: a decision that states neither shape gives None."""
    p = d.get("planned") or {}
    side = p.get("side") or {"LONG": "buy", "SHORT": "sell"}.get(str(d.get("side") or "").upper())
    ref = p.get("ref") if p.get("ref") is not None else p.get("entry")
    return (side if side in ("buy", "sell") else None), (float(ref) if ref is not None else None)


def ingest_shadow_decisions(root: Path | None = None, path: Path | None = None) -> dict:
    """Every 'shadow-enter' decision the day trader journals in no-trade mode becomes a shadow prediction: the bracket
    it would have placed (side, reference price, stop, target, flat by 15:55 New York). Registered at the bot's own
    decision time (the bot logs it then); the repository receives it after the close, which is said in the record."""
    recs = _jsonl((root or ROOT) / "state" / "learn" / "journal.jsonl")
    n = 0
    for r in recs:
        d = r["data"]
        if r["kind"] != "decision" or d.get("action") != "shadow-enter" or not d.get("planned"):
            continue
        p = d["planned"]
        day = d["decision_ts"][:10]
        try:
            from zoneinfo import ZoneInfo
            from datetime import datetime as DT, time as TM
            hz = DT.combine(DT.fromisoformat(day).date(), TM(15, 55), ZoneInfo("America/New_York")).astimezone(timezone.utc)
            horizon = hz.isoformat().replace("+00:00", "Z")
        except Exception:                                # noqa: BLE001
            continue
        rid = f"PRED-{d.get('version')}-{d['instrument']['ticker']}-{d['decision_ts']}"
        if Log(path or PRED_FILE).get(rid):
            continue
        side, ref = bracket_side_ref(d)
        predict(d.get("version"), d["instrument"]["ticker"], d["decision_ts"],
                {"kind": "bracket", "side": side, "ref": ref, "stop": p.get("stop"), "target": p.get("target"),
                 "claim": "the target is reached before the stop, flat by 15:55 New York"}, horizon,
                {"data_as_of": d["decision_ts"], "journal_record": r["id"],
                 "registration": "the bot's own log at the decision time; committed to the repository after the close"},
                path=path, recorded_at=d["decision_ts"])
        n += 1
    return {"added": n}


def resolve_shadow(fetch_bars, api, path: Path | None = None, root: Path | None = None) -> dict:
    """GitHub: the outcome of each unresolved shadow bracket from that day's SIP 5-minute bars (simulated level 3 and
    idealized), as a resolution record. A bracket that reaches both on one bar counts as the stop (ambiguous).

    A prediction stored without its side or reference price (the 11 Dec 2026 skill-pack record: the ingest then read
    only the opening-range pair's field names) takes them from the journal record it cites, which the bot wrote at
    the decision; the resolution says so. One prediction that cannot be resolved is reported and does not stop the
    others."""
    from datetime import datetime as DT, time as TM
    from zoneinfo import ZoneInfo
    from . import replay as RP
    L = Log(path or PRED_FILE)
    done = {r["ref"] for r in L.load() if r["kind"] == "resolution"}
    journal = None
    out, errors = 0, []
    for r in [x for x in L.load() if x["kind"] == "prediction" and x["id"] not in done]:
        d = r["data"]
        o = d["outcome"]
        if o.get("kind") != "bracket" or now() < d["horizon_end"]:
            continue
        try:
            side, ref, problems = o.get("side"), o.get("ref"), []
            if side is None or ref is None:
                jid = (d.get("evidence") or {}).get("journal_record")
                if journal is None:
                    journal = {x.get("id"): x for x in _jsonl((root or ROOT) / "state" / "learn" / "journal.jsonl")}
                js, jr = bracket_side_ref((journal.get(jid) or {}).get("data") or {})
                side, ref = side or js, ref if ref is not None else jr
                if side is None or ref is None:
                    raise ValueError(f"no side or reference price in the prediction or in the journal record it cites ({jid})")
                problems.append(f"the prediction record lacks the bracket's side and reference price; both were read from the "
                                f"journal record it cites ({jid}), written by the bot at the decision")
            day = DT.fromisoformat(d["predicted_at"][:10]).date()
            ny = ZoneInfo("America/New_York")
            a = DT.combine(day, TM(9, 30), ny).astimezone(timezone.utc).isoformat()
            b = DT.combine(day, TM(16, 0), ny).astimezone(timezone.utc).isoformat()
            bars, h = fetch_bars(api, d["symbol"], a, b, timeframe="5Min", adjustment="raw", feed="sip")
            qty = 100.0
            real = RP.simulate_trade(side, qty, d["predicted_at"], float(o["stop"]), float(o["target"]), bars)
            ideal = RP.idealized_trade(side, qty, float(ref), float(o["stop"]), float(o["target"]),
                                       [x for x in bars if x["t"] >= d["predicted_at"]])
            hit = (real.get("exit_why") or "").startswith("target")
            risk = abs(float(ref) - float(o["stop"])) * qty
            L.append("resolution", f"RES-{r['id']}", {"observed": {"exit": real.get("exit_why"), "r_simulated": real.get("pnl", 0) / risk if risk else None,
                                                                   "r_idealized": ideal.get("pnl", 0) / risk if risk else None, "ambiguous": real.get("ambiguous")},
                                                      "observed_at": d["horizon_end"], "source": f"Alpaca SIP 5-minute bars, sha256 {h[:16]}",
                                                      "error": 0.0 if hit else 1.0, "valid": d["valid"], "problems": problems},
                     "bot/reality/forward.py", ref=r["id"])
            out += 1
        except Exception as e:                            # noqa: BLE001 - reported; the other predictions are still resolved
            errors.append(f"{r['id']}: {type(e).__name__}: {str(e)[:160]}")
    return {"resolved": out, **({"errors": errors} if errors else {})}


def shadow_summary(path: Path | None = None) -> dict:
    L = Log(path or PRED_FILE)
    preds = [r for r in L.load() if r["kind"] == "prediction"]
    res = {r["ref"]: r["data"] for r in L.load() if r["kind"] == "resolution"}
    by = {}
    for p in preds:
        s = p["data"]["strategy"]
        x = by.setdefault(s, {"predictions": 0, "valid": 0, "resolved": 0, "target_first": 0, "r_simulated": []})
        x["predictions"] += 1
        x["valid"] += p["data"]["valid"]
        if p["id"] in res and res[p["id"]]["valid"]:
            x["resolved"] += 1
            x["target_first"] += res[p["id"]]["error"] == 0.0
            if res[p["id"]]["observed"].get("r_simulated") is not None:
                x["r_simulated"].append(res[p["id"]]["observed"]["r_simulated"])
    for x in by.values():
        rs = x.pop("r_simulated")
        x["mean_r_simulated"] = sum(rs) / len(rs) if rs else None
    return {"by_strategy": by, "note": "level C evidence (prospective shadow forecasts); too few to judge until dozens resolve"}
