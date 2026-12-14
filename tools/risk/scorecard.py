"""The risk scorecard: the same five risk measures for every research-loop strategy, both paper bots and the two paper
accounts together, written to state/risk/scorecard.json. MEASUREMENT ONLY: it reads return tracks and the locked limits
(through bot.risk_lock, read-only), never changes a limit, never places or changes an order, and chooses nothing.

Tracks (every number comes from a repository file or a deterministic re-run of the repository's own code):
  loop strategies   each family's latest version in state/loop/experiments.jsonl, re-run with its frozen parameters and
                    patches (tools.loop.pipeline, the same code the loop judged it with). Backtest = 2007-07-03 to
                    2025-11-28 (the loop's last usable day); the rest (Dec 2025 onward) is the replay the owner allowed
                    on 9 Dec 2026 for learning only. Nothing here selects or changes a rule, so no window is used up.
  long-term bot     live paper equity (state/equity.csv, trial start equity state/trial.json). Its backtest is the
                    rule it trades (CORE, bot/backtest.py with the bot's own settings) up to the day before the paper
                    trial began.
  day-trader bot    live paper equity (state/daytrade_live.json). Its reference is the one-year replay of the ORB rules
                    (state/yearsim/daytrade_year.json): a replay, not a full backtest, and the bot itself has been in
                    no-trade mode since 4 Dec 2026, so the comparison says how far the account is from the ORB rules.
  portfolio         both paper accounts added together on the days both report. No combined backtest exists, so its
                    measures are shown and nothing is flagged against a range.
  market            SPY daily total return (data/history.csv adjusted closes) for beta and alpha.

Out-of-range flags. For each of beta, CVaR 95% and drawdown, the CURRENT value is measured on the latest W days
(W = 126 for beta, 252 for CVaR and drawdown, or the whole live record when it is shorter, never under MIN_JUDGE days).
The BACKTEST RANGE is the same measure on every W-day window of the backtest: the band is its 5th to 95th percentile,
the extremes its minimum and maximum. Comparing windows of the same length keeps short live records honest: a 15-day
beta is compared with 15-day betas, which are noisier. Status: inside, outside (outside the band) or beyond extremes
(never seen in the backtest), with the direction. Under LOW_CONF days the flag carries "low confidence".
"""
from __future__ import annotations

import csv
import json
import math
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import metrics as X

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "risk" / "scorecard.json"
VOL_WINDOW = 60
BETA_WINDOW = 126
TAIL_WINDOW = 252
MIN_JUDGE = 15                 # fewer live days than this: measured, not judged against a range
LOW_CONF = 60                  # fewer than this: judged, flagged "low confidence"
STEP = 5                       # stride of the backtest windows and of the stored rolling lines over long tracks
BAND = (0.05, 0.95)
LOOP_LAST_USABLE = "2025-11-28"
PAPER_START = "2026-11-12"     # the long-term bot's paper trial (state/trial.json)
RULE = "measurement only: never changes a limit, never trades, chooses nothing"

Track = Tuple[List[str], List[float]]


# ------------------------------------------------------------------------------------------------------ tracks
def _spy() -> Dict[str, float]:
    """SPY adjusted closes by date (returns are taken over each track's own date gaps, see _paired)."""
    from tools.loop import data as D
    return dict(D.prices(["SPY"], "1990-01-01", "2099-12-31")["SPY"])


def _from_equity(rows: Sequence[Tuple[str, float]], start_equity: Optional[float]) -> Track:
    rows = [(d, float(e)) for d, e in rows if e]
    if not rows:
        return [], []
    dates, r = [], []
    prev = start_equity if start_equity else None
    for d, e in rows:
        if prev:
            dates.append(d)
            r.append(e / prev - 1.0)
        prev = e
    return dates, r


def account(name: str) -> Tuple[Track, dict]:
    """A paper account's daily returns from its own equity record."""
    if name == "long-term":
        p = ROOT / "state" / "equity.csv"
        rows = [(x["date"], float(x["equity"])) for x in csv.DictReader(p.open()) if x.get("equity")] if p.exists() else []
        owed = _payouts()
        if owed:
            rows = [(d, e + sum(a for x, a in owed if x <= d)) for d, e in rows]
        start = None
        try:
            start = float(json.loads((ROOT / "state" / "trial.json").read_text()).get("start_equity") or 0) or None
        except Exception:  # noqa: BLE001
            pass
        return _from_equity(rows, start), {
            "source": "state/equity.csv", "start_equity_source": "state/trial.json" if start else None,
            "payouts_added": [{"ex_date": x, "amount": a} for x, a in owed],
            "payouts_note": "fund payouts the paper broker never credits (state/distributions.json) are added back from "
                            "their ex-date, so a payout is not measured as a loss (lesson L-003)" if owed else None}
    d = json.loads((ROOT / "state" / "daytrade_live.json").read_text())
    rows = [(x["date"], x["equity"]) for x in d.get("days", [])]
    return _from_equity(rows, d.get("start_equity")), {"source": "state/daytrade_live.json"}


def _payouts() -> List[Tuple[str, float]]:
    """(ex-date, amount) of fund payouts the paper broker did not credit to the long-term account."""
    try:
        d = json.loads((ROOT / "state" / "distributions.json").read_text())
        return sorted((e["ex_date"], float(e["amount"])) for e in d.get("entries", []) if e.get("ex_date") and e.get("amount"))
    except Exception:  # noqa: BLE001
        return []


def combined_accounts() -> Tuple[Track, dict]:
    eq: Dict[str, Dict[str, float]] = {}
    p = ROOT / "state" / "equity.csv"
    if p.exists():
        owed = _payouts()
        eq["long-term"] = {x["date"]: float(x["equity"]) + sum(a for d, a in owed if d <= x["date"])
                           for x in csv.DictReader(p.open()) if x.get("equity")}
    d = json.loads((ROOT / "state" / "daytrade_live.json").read_text())
    eq["day-trader"] = {x["date"]: float(x["equity"]) for x in d.get("days", []) if x.get("equity")}
    common = sorted(set.intersection(*(set(v) for v in eq.values()))) if all(eq.values()) else []
    rows = [(x, sum(v[x] for v in eq.values())) for x in common]
    return _from_equity(rows, None), {"source": "state/equity.csv (with uncredited payouts added back) + state/daytrade_live.json, days both report",
                                     "from": common[0] if common else None}


def core_backtest() -> Tuple[Track, dict]:
    """The long-term bot's rule on history, with the bot's own settings ("02 - Risk Limits.md" via bot.config)."""
    from bot import backtest as bt, config as cfgmod, data, strategies as st
    cfg = cfgmod.load()
    s = data.build_series()
    strat = st.by_name(cfg["strategy"], cfg["vol_cap"], cfg["max_single_asset"])
    res = bt.run(s, strat, start="1997-06-01", cost_bps=cfg["cost_bps"], band=cfg["no_trade_band"])
    dates, r = [], []
    for (d0, e0), (d1, e1) in zip(zip(res.dates, res.equity), zip(res.dates[1:], res.equity[1:])):
        if d1 < PAPER_START:
            dates.append(d1)
            r.append(e1 / e0 - 1.0)
    return (dates, r), {"source": "bot/backtest.py run of " + str(cfg["strategy"]) + " with the bot's settings "
                        f"(vol cap {cfg['vol_cap']:.4f}, cost {cfg['cost_bps']} bp, band {cfg['no_trade_band']})",
                        "strategy": cfg["strategy"]}


def daytrade_replay() -> Tuple[Track, dict]:
    p = ROOT / "state" / "yearsim" / "daytrade_year.json"
    if not p.exists():
        return ([], []), {"source": None}
    d = json.loads(p.read_text())
    rows = [(x["date"], x["equity"]) for x in d.get("days", [])]
    return _from_equity(rows, d.get("capital")), {"source": "state/yearsim/daytrade_year.json (one-year ORB replay)",
                                                   "rule": d.get("rule")}


def loop_tracks() -> List[dict]:
    """Every loop family's latest version, re-run with its frozen parameters through the latest close."""
    from tools.loop import cycle, library, pipeline as P
    out = []
    names = {}
    try:
        names = {e["id"]: e["name"] for e in library.full()}
    except Exception:  # noqa: BLE001
        pass
    import importlib.util
    for fam, rec in sorted(cycle.latest_versions().items()):
        sid = fam.split(":", 1)[1]
        try:            # records other research tools file in the loop log (pairs, stat arb, merger arb) have no loop
            if not sid.replace("_", "").isalnum() or importlib.util.find_spec(f"tools.loop.strategies.{sid}") is None:
                continue    # module to re-run: their own tools report them
        except (ImportError, ValueError):
            continue
        item = {"id": f"loop:{sid}", "family": fam, "version": rec["version"], "status": rec.get("status"),
                "verdict": rec.get("verdict"), "params": rec.get("params"), "patches": rec.get("patches") or [],
                "name": (rec.get("idea") or names.get(rec.get("library_id")) or sid)}
        try:
            tr = P.track_for(sid, item["patches"], rec["params"], end="2099-12-31")
            ds = sorted(tr["returns"])
            item["track"] = (ds, [tr["returns"][d] for d in ds])
        except Exception as e:  # noqa: BLE001 - one failing module is reported, never filled in
            item["error"] = f"{type(e).__name__}: {e}"
        out.append(item)
    return out


# ------------------------------------------------------------------------------------------------------ measures
def _seed(key: str) -> int:
    return zlib.crc32(key.encode()) & 0x7FFFFFFF


def _r4(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(x, 6)


def _paired(dates: Sequence[str], r: Sequence[float], mkt: Dict[str, float]) -> Tuple[List[float], List[float], List[str]]:
    """Each track return with SPY's return over the SAME span: from the track's previous date (for the first one,
    SPY's previous close) to this date. A paper account that skips a day (no record on 2 Dec) is then compared with
    SPY's two-day move, not its one-day move."""
    mdays = sorted(mkt)
    pos = {d: i for i, d in enumerate(mdays)}
    a, b, d = [], [], []
    prev = None
    for x, y in zip(dates, r):
        if x in pos:
            p0 = prev if prev in pos else (mdays[pos[x] - 1] if pos[x] > 0 else None)
            if p0 is not None:
                a.append(y)
                b.append(mkt[x] / mkt[p0] - 1.0)
                d.append(x)
        prev = x
    return a, b, d


def _line(dates: Sequence[str], vals: Sequence[Optional[float]], step: int) -> List[list]:
    pts = [[d, round(v, 4)] for d, v in zip(dates, vals) if v is not None]
    if step > 1 and len(pts) > 400:
        last = pts[-1]
        pts = pts[::step]
        if pts[-1] != last:
            pts.append(last)
    return pts


def measure(dates: Sequence[str], r: Sequence[float], mkt: Dict[str, float], key: str) -> Optional[dict]:
    """All five measures on one track."""
    if len(r) < 2:
        return None
    step = STEP if len(r) > 400 else 1
    ra, ma, pd_ = _paired(dates, r, mkt)
    draws = X.mc_draws(r, seed=_seed(key))
    rv = X.rolling_vol(r, VOL_WINDOW)
    rb = X.rolling_beta(ra, ma, BETA_WINDOW) if len(ra) >= BETA_WINDOW else []
    lr = X.logs(r)
    _, _, kurt = X._moments(lr) if len(lr) > 2 else (0, 0, 0.0)
    return {
        "from": dates[0], "to": dates[-1], "days": len(r),
        "total_return": X.equity(r)[-1] - 1.0,
        "volatility": X.volatility(r),
        "var": X.var_all(r, draws=draws),
        "cvar": X.cvar_all(r, draws=draws),
        "monte_carlo": {"draws": len(draws), "dist": "student-t", "dof": X.t_dof(kurt), "excess_kurtosis": kurt,
                        "seed": _seed(key)},
        "drawdown": X.drawdown(dates, r),
        "beta": X.beta_alpha(ra, ma),
        "rolling_vol_60": _line(dates, rv, step),
        "rolling_beta_126": _line(pd_, rb, step),
        "low_confidence": len(r) < LOW_CONF,
    }


def _windows(vals: Sequence[float], w: int, fn, step: int = STEP) -> List[float]:
    out = []
    for i in range(w, len(vals) + 1, step):
        v = fn(vals[i - w:i])
        if v is not None and not (isinstance(v, float) and math.isnan(v)):
            out.append(v)
    return out


def _beta_of(pairs):
    a = [x for x, _ in pairs]
    b = [y for _, y in pairs]
    return X.beta_alpha(a, b)["beta"]


def judge(measure_name: str, cur: Optional[float], ref: List[float], w: int, n_live: int, higher_is_risk: bool) -> dict:
    out = {"measure": measure_name, "current": _r4(cur), "window_days": w, "band": None, "extremes": None,
           "status": "not judged", "direction": None, "low_confidence": n_live < LOW_CONF, "windows": len(ref)}
    if cur is None:
        out["why"] = "no current value"
        return out
    if n_live < MIN_JUDGE:
        out["why"] = f"only {n_live} live days (needs {MIN_JUDGE})"
        return out
    if len(ref) < 20:
        out["why"] = "no backtest range" if not ref else f"only {len(ref)} backtest windows"
        return out
    lo, hi = X.quantile(ref, BAND[0]), X.quantile(ref, BAND[1])
    mn, mx = min(ref), max(ref)
    out["band"], out["extremes"] = [_r4(lo), _r4(hi)], [_r4(mn), _r4(mx)]
    if lo <= cur <= hi:
        out["status"] = "inside"
    else:
        out["status"] = "beyond extremes" if (cur < mn or cur > mx) else "outside"
        up = cur > hi
        out["direction"] = "higher" if up else "lower"
        out["more_risk"] = up if higher_is_risk else None
    return out


def flags(live: Track, ref: Optional[Track], mkt: Dict[str, float], n_live: int) -> List[dict]:
    """Beta, CVaR 95% (historical) and drawdown on the latest window against the same-length windows of the backtest."""
    ld, lr = live
    wb, wt = min(BETA_WINDOW, n_live), min(TAIL_WINDOW, n_live)
    la, lm, _ = _paired(ld, lr, mkt)
    cur_beta = X.beta_alpha(la[-wb:], lm[-wb:])["beta"] if wb >= 3 else None
    cur_cvar = X.cvar_hist(lr[-wt:], 0.95) if wt >= 2 else None
    cur_dd = X.max_dd(lr[-wt:]) if wt >= 1 else None
    rb = rc = rd = []
    if ref and ref[1] and n_live >= MIN_JUDGE:
        rdts, rr = ref
        ra, rm, _ = _paired(rdts, rr, mkt)
        pairs = list(zip(ra, rm))
        if wb >= 3:
            rb = _windows(pairs, wb, _beta_of)
        rc = _windows(rr, wt, lambda x: X.cvar_hist(x, 0.95))
        rd = _windows(rr, wt, X.max_dd)
    return [judge("beta", cur_beta, rb, wb, n_live, True),
            judge("cvar95", cur_cvar, rc, wt, n_live, True),
            judge("drawdown", cur_dd, rd, wt, n_live, True)]


def summary_flag(fl: List[dict]) -> str:
    st = [f["status"] for f in fl]
    if any(s in ("outside", "beyond extremes") for s in st):
        return "outside range"
    if all(s == "not judged" for s in st):
        return "not judged"
    return "inside range"


def entity(eid: str, name: str, kind: str, live: Track, ref: Optional[Track], mkt: Dict[str, float], meta: dict,
           ref_label: Optional[str], live_label: str) -> dict:
    n_live = len(live[1])
    fl = flags(live, ref, mkt, n_live)
    return {"id": eid, "name": name, "kind": kind, "meta": meta,
            "current_label": live_label, "backtest_label": ref_label,
            "current": measure(live[0], live[1], mkt, eid + ":current"),
            "backtest": measure(ref[0], ref[1], mkt, eid + ":backtest") if ref and len(ref[1]) > 1 else None,
            "flags": fl, "flag": summary_flag(fl)}


def _limits() -> dict:
    """The locked limits, read only (shown next to the measured drawdowns; never changed here)."""
    try:
        from bot import risk_lock as RL
        L = dict(RL.LIMITS)
        return {"day_trader_max_drawdown": L.get("MAX_DRAWDOWN"), "day_trader_max_daily_loss": L.get("MAX_DAILY_LOSS"),
                "long_term_drawdown_halt": L.get("MAX_DRAWDOWN_HALT_LONG_TERM"), "source": "bot/risk_lock.py (read-only)"}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}


def build(loop: bool = True) -> dict:
    mkt = _spy()
    ents: List[dict] = []
    errors: List[dict] = []
    # bots
    lt, lt_meta = account("long-term")
    try:
        core, core_meta = core_backtest()
    except Exception as e:  # noqa: BLE001
        core, core_meta = None, {"error": f"{type(e).__name__}: {e}"}
        errors.append({"id": "bot:long-term", "error": core_meta["error"]})
    ents.append(entity("bot:long-term", "Long-term bot (paper)", "bot", lt, core, mkt, {**lt_meta, "backtest": core_meta,
                       "strategy_page": "Strategy core v1"},
                       f"{core_meta.get('strategy', 'CORE')} backtest 1997-06 to {core[0][-1] if core and core[0] else '-'}",
                       "live paper account"))
    dt, dt_meta = account("day-trader")
    rp, rp_meta = daytrade_replay()
    ents.append(entity("bot:day-trader", "Day-trader bot (paper)", "bot", dt, rp if rp[1] else None, mkt,
                       {**dt_meta, "backtest": rp_meta, "note": "the bot has been in no-trade mode since 4 Dec 2026; "
                        "the reference is a one-year replay of the ORB rules, not a full backtest"},
                       "one-year ORB replay" if rp[1] else None, "live paper account"))
    if rp[1]:
        ents.append(entity("strategy:orb-v0", "ORB rules, one-year replay (SPY and QQQ)", "strategy", rp, None, mkt,
                           {**rp_meta, "strategy_page": "Strategy orb v0", "note": "the replay is the only daily track "
                            "of these rules, so there is no separate backtest range and nothing is flagged"},
                           None, "one-year replay (learning only)"))
    pf, pf_meta = combined_accounts()
    ents.append(entity("portfolio:paper", "Both paper accounts together", "portfolio", pf, None, mkt,
                       {**pf_meta, "note": "no combined backtest exists, so nothing is flagged against a range"},
                       None, "both live paper accounts"))
    # strategies
    if loop:
        for it in loop_tracks():
            if "error" in it:
                errors.append({"id": it["id"], "error": it["error"]})
                continue
            ds, r = it["track"]
            k = sum(1 for d in ds if d <= LOOP_LAST_USABLE)
            ref, live = (ds[:k], r[:k]), (ds[k:], r[k:])
            meta = {k2: it[k2] for k2 in ("family", "version", "status", "verdict", "params", "patches")}
            meta["source"] = "tools.loop.pipeline.track_for (frozen parameters, patches) on data/history.csv"
            ents.append(entity(it["id"], f"{it['name']}", "strategy", live, ref, mkt, meta,
                               f"backtest {ref[0][0]} to {ref[0][-1]}" if ref[0] else None,
                               "replay since Dec 2025 (learning only)"))
    return {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "rule": RULE,
            "method": {"vol_window": VOL_WINDOW, "beta_window": BETA_WINDOW, "tail_window": TAIL_WINDOW,
                       "min_judge_days": MIN_JUDGE, "low_confidence_days": LOW_CONF, "band": list(BAND),
                       "window_step": STEP, "var_levels": list(X.LEVELS), "mc_draws": X.MC_DRAWS,
                       "market": "SPY daily total return (data/history.csv adjusted closes)",
                       "losses": "VaR, CVaR and drawdown are positive fractions of equity lost; one-day horizon"},
            "market_through": max(mkt) if mkt else None, "limits": _limits(),
            "entities": ents, "errors": errors,
            "counts": {"entities": len(ents), "outside": sum(1 for e in ents if e["flag"] == "outside range"),
                       "inside": sum(1 for e in ents if e["flag"] == "inside range"),
                       "not_judged": sum(1 for e in ents if e["flag"] == "not judged")}}


def _clean(o):
    if isinstance(o, float):
        return None if (math.isnan(o) or math.isinf(o)) else round(o, 6)
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    return o


def write(sc: dict, out: Path = OUT) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(_clean(sc), separators=(",", ":")) + "\n")
    if out == OUT:
        SLIM.write_text(json.dumps(_clean(slim(sc)), indent=1) + "\n")
    return out


SLIM = ROOT / "state" / "risk" / "portfolio.json"


def slim(sc: dict) -> dict:
    """The portfolio table alone (a few KB), for pages that fetch it over the network (the vault's Performance tab)."""
    rows = []
    for e in sc.get("entities", []):
        c = e.get("current") or {}
        dd = c.get("drawdown") or {}
        b = c.get("beta") or {}
        rows.append({"id": e["id"], "name": e["name"], "kind": e["kind"], "period": e.get("current_label"),
                     "from": c.get("from"), "to": c.get("to"), "days": c.get("days"),
                     "vol_annual": (c.get("volatility") or {}).get("annual"),
                     "var95": ((c.get("var") or {}).get("95")), "var99": ((c.get("var") or {}).get("99")),
                     "cvar95": ((c.get("cvar") or {}).get("95")), "cvar99": ((c.get("cvar") or {}).get("99")),
                     "max_dd": dd.get("max"), "dd_peak": dd.get("peak"), "dd_low": dd.get("low"),
                     "dd_recovered": dd.get("recovered"), "current_dd": dd.get("current"),
                     "beta": b.get("beta"), "alpha_annual": b.get("alpha_annual"), "alpha_t": b.get("alpha_t"),
                     "rolling_beta_126": (c.get("rolling_beta_126") or [])[-1:] or None,
                     "low_confidence": c.get("low_confidence"),
                     "flags": [{k: f.get(k) for k in ("measure", "status", "direction", "current", "band", "extremes",
                                                       "window_days", "low_confidence", "why")} for f in e["flags"]],
                     "flag": e["flag"]})
    return {"generated": sc.get("generated"), "rule": sc.get("rule"), "counts": sc.get("counts"),
            "limits": sc.get("limits"), "rows": rows, "full": "state/risk/scorecard.json"}


def load(path: Path = OUT) -> Optional[dict]:
    try:
        return json.loads(path.read_text())
    except Exception:  # noqa: BLE001
        return None
