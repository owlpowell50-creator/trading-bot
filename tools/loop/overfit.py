"""The overfitting audit of the research loop (owner request, 14 Dec 2026). Research only: it never trades and never
chooses a rule; it says how far a back-test result can be believed. Standard library only.

Three rules, and a regime-change view:

  1. Don't fit to noise. Every strategy family (every grid point of every version the loop tried) is run again on
     synthetic data made from the build period (2007-07-02 to 2020-12-31) only:
       - "shuffle": the real days in random order (the same day drawn for every symbol, so the cross-section and the
         size of moves are kept; any timing information is destroyed)
       - "random walk": independent normal daily moves with each series' own mean, volatility and the correlations
         between series
     If the best of the family's rules is not better than the best rule on noise (in at least 95% of the draws), the
     edge is noise. The in-sample Sharpe of every rule tried is shown next to the winner and the noise winners.
  2. Test once. The holdout (2023-01-01 to 2025-11-28) is used exactly once per idea. Every look is logged with its
     time in a hash-chained file (state/loop/holdout_looks.jsonl). A second look at the same holdout, by a patched
     version, a rerun or an informal check, counts as one more trial and burns the holdout: that result is no longer
     out of sample, so it can never be a pass. The history before this audit is recorded honestly (backfill()):
     the 12 Dec 2026 strategy hunt printed full-period results for its 17 new modules before their formal tests, and
     every patched version looked again at its family's holdout.
  3. Count the tries. Every rule and variant tested is counted (the evidence registry's declared trials plus the
     extra looks). The bar rises with the count: the Sharpe a rule needs before its deflated Sharpe reaches 0.95 is
     shown for the family's and the repository-wide count. Reported: the deflated Sharpe ratio at both counts and the
     probability of backtest overfitting (PBO, combinatorially symmetric cross-validation, tools.evidence.stats) over
     the family's rules in the build period, and over every rule of every family together.
  Regime change. Every fall of SPY of 15% or more from a peak gives three phases: calm (the 126 trading days before
     the peak), crash (peak to low) and after (the 126 days after the low, sideways or recovery). Each strategy's
     evaluated track is scored against SPY in each phase. Reported, not judged: no threshold for it exists.

Verdicts (one per strategy, its latest version): "looks like noise", "overfit (PBO x)", "falls apart out of sample",
"not significant after N tries", "holdout burned", or "no sign of overfitting" (the only passing one). The thresholds
are named below; the deflated Sharpe bar is the repository's (tools.evidence.bar.DSR_MIN); PBO 0.5 is the method's
own coin-flip line (Bailey, Borwein, Lopez de Prado and Zhu 2015).

    python -m tools.loop overfit [--draws N] [--only a,b] [--workers N]   audit, write state/loop/overfit.json + note
    python -m tools.loop overfit show | looks | verify
    from tools.loop import overfit; overfit.verdict_for("loop:tsmom"); overfit.audit({...})   (for other tools' gates)
"""
from __future__ import annotations

import hashlib
import html
import json
import math
import os
import random
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist
from typing import Dict, List, Optional

from tools import evidence as EV
from tools.evidence import bar
from tools.evidence import stats as S
from tools.fb46 import common as _chain

from . import backtest as B
from . import critic, data as D, memory as M, surface as SF

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "loop"
LOOKS = STATE / "holdout_looks.jsonl"
AUDITS = STATE / "audits.jsonl"
OUT = STATE / "overfit.json"
NOTE = ROOT / "Research Loop" / "Overfitting Check.md"
HOLDOUT_REGISTER = ROOT / "state" / "learn" / "holdout.jsonl"

BUILD_END = bar.DEV_END                      # 2020-12-31: the walk-forward chooses on data to here only
HOLDOUT = ("2023-01-01", D.LAST_USABLE)       # the same window as pipeline.HOLDOUT
DRAWS = 20                                    # noise datasets of each kind per family
SEED = 73
NOISE_P = 0.05                                # the winner must beat the noise winners in 95% of draws
PBO_MAX = 0.5                                 # PBO at or above a coin flip: the in-sample best is no better than median
DECAY = 0.5                                   # out-of-sample Sharpe below half the in-sample Sharpe: falls apart
CRASH = 0.15                                  # an SPY fall of 15% or more from its peak starts a crash episode
PHASE_DAYS = 126                              # calm before the peak, and after the low: six months of trading days
PASS = "no sign of overfitting"
N01 = NormalDist()

# The 17 modules the 12 Dec 2026 strategy hunt added. Before the formal tests, quick checks printed their full-period
# results, holdout years included (reported to the owner in the loop thread on 12 Dec 2026 17:57 UTC). Exact times were
# not logged, so those looks carry time_known = False and the latest time they can have happened.
HUNT_QUICK_CHECKS = ("country_mom", "country_reversal", "credit_lead", "high52", "ibs", "industry_lead",
                     "intermediate_mom", "low_beta_sectors", "min_var", "oil_signal", "seasonality", "sector_mom_ma",
                     "term_spread", "three_ma", "trend_broad", "vix_reversal", "vix_ts")
HUNT_QUICK_CHECKS_BY = "2026-12-12T17:37:45Z"     # the first formal hunt test; every quick check came before it


class RepeatLook(ValueError):
    """This version of this idea has already looked at the holdout: a rerun is a new version, and a new trial."""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _canon(x) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), default=str)


def _r(x, d=3):
    return None if x is None else round(float(x), d)


# =========================================================================================== rule 2: the holdout log
def looks_path_for(log_path: Path) -> Path:
    """The look log that goes with a memory log: the repository's for the repository's log, a sibling file otherwise
    (tests and dry runs never write the repository's state)."""
    return LOOKS if Path(log_path) == M.LOG else Path(log_path).parent / "holdout_looks.jsonl"


def looks(family: Optional[str] = None, path: Path = LOOKS) -> List[dict]:
    rows = [e["body"] for e in _chain.chain_read(Path(path))]
    return [b for b in rows if b.get("kind") == "look" and (family is None or b["family"] == family)]


def holdout_state(family: str, path: Path = LOOKS) -> dict:
    """{"looks", "used", "burned", "first_at", "formal_looks", "informal_looks"}: burned = the holdout is no longer
    out of sample for this idea (a second look, or any look that was not the one formal evaluation)."""
    ls = looks(family, path)
    formal = [x for x in ls if x["formal"]]
    return {"looks": len(ls), "used": bool(ls), "burned": len(ls) >= 2 or any(not x["formal"] for x in ls),
            "first_at": ls[0]["at"] if ls else None, "formal_looks": len(formal), "informal_looks": len(ls) - len(formal),
            "history": [{k: x.get(k) for k in ("look_number", "version", "at", "time_known", "formal", "by", "purpose")} for x in ls]}


def before_look(family: str, version: int, path: Path = LOOKS) -> dict:
    """Called before an evaluation is registered. Refuses a second formal look by the same version; otherwise says
    how many looks came before and whether this one is an extra trial."""
    ls = looks(family, path)
    if any(x["formal"] and x.get("version") == version for x in ls):
        raise RepeatLook(f"{family} v{version} already looked at the holdout: a rerun is a new version (and a new trial)")
    return {"prior": len(ls), "extra_trial": 1 if ls else 0, "burned": bool(ls)}


def record_look(family: str, version: Optional[int], *, by: str, purpose: str, formal: bool = True,
                declared: bool = False, at: Optional[str] = None, time_known: bool = True, protocol_id: Optional[str] = None,
                source: str = "tools/loop/pipeline.py", path: Path = LOOKS) -> dict:
    """Append one look. look_number counts every look at this idea's holdout; from the second on it is a new trial
    (`declared` = that trial is already in the protocol's declared count, so the audit does not add it twice)."""
    n = len(looks(family, path)) + 1
    body = {"kind": "look", "family": family, "version": version, "holdout": list(HOLDOUT), "at": at or _now(),
            "time_known": time_known, "formal": formal, "look_number": n, "counts_as_new_trial": n > 1,
            "declared_in_protocol": bool(declared and n > 1), "holdout_clean_after": False, "by": by,
            "purpose": purpose, "protocol_id": protocol_id, "source": source}
    _chain.chain_append(Path(path), body)
    return body


def backfill(path: Path = LOOKS, register: Path = HOLDOUT_REGISTER) -> dict:
    """Record the loop's holdout history once, honestly: the hunt's informal quick checks, then every formal look the
    research loop wrote to the learning journal's holdout register (with its original time), then the hunt modules
    that have only been looked at informally. A second call does nothing."""
    rows = [e["body"] for e in _chain.chain_read(Path(path))]
    if any(b.get("kind") == "backfill" for b in rows):
        return {"done": False, "why": "already recorded"}
    formal: Dict[str, List[dict]] = {}
    if Path(register).exists():
        for line in Path(register).read_text().splitlines():
            if not line.strip():
                continue
            e = json.loads(line)
            d = e.get("data") or {}
            if e.get("kind") == "holdout_touch" and str(d.get("family", "")).startswith("loop:"):
                formal.setdefault(d["family"], []).append({"at": e["recorded_at"], "by": d["by"], "seq": e["seq"],
                                                           "purpose": d.get("purpose", "")})
    fams = sorted(set(formal) | {f"loop:{s}" for s in HUNT_QUICK_CHECKS})
    n = 0
    for f in fams:
        if f.split(":", 1)[1] in HUNT_QUICK_CHECKS:
            record_look(f, None, by="strategy hunt quick check", formal=False, at=HUNT_QUICK_CHECKS_BY, time_known=False,
                        purpose="12 Dec 2026: quick checks before the formal tests printed full-period results, holdout "
                                "years included (nothing was changed after seeing them; reported to the owner that day)",
                        source="loop thread report, 12 Dec 2026 17:57 UTC", path=path)
            n += 1
        for t in sorted(formal.get(f, []), key=lambda t: t["seq"]):
            v = t["by"].rsplit("@v", 1)
            record_look(f, int(v[1]) if len(v) == 2 and v[1].isdigit() else None, by=t["by"], purpose=t["purpose"],
                        at=t["at"], declared=False, source=f"state/learn/holdout.jsonl seq {t['seq']}", path=path)
            n += 1
    _chain.chain_append(Path(path), {"kind": "backfill", "looks": n, "families": len(fams), "at": _now(),
                                     "note": "history before the overfitting audit (14 Dec 2026); a look's own time is in 'at'"})
    return {"done": True, "looks": n, "families": len(fams)}


def verify(path: Path = LOOKS) -> dict:
    ok, msg = _chain.chain_verify(Path(path)) if Path(path).exists() else (True, "no look log yet")
    return {"ok": bool(ok), "detail": msg, "records": len(_chain.chain_read(Path(path)))}


# =========================================================================================== rule 3: count the tries
def tries(family: str, registry_path: Path = EV.REGISTRY, looks_path: Path = LOOKS) -> dict:
    declared = EV.family_trials(Path(registry_path), family) if Path(registry_path).exists() else 0
    extra = sum(1 for x in looks(family, looks_path) if x["counts_as_new_trial"] and not x["declared_in_protocol"])
    return {"declared": declared, "extra_looks": extra, "total": declared + extra}


def global_tries(registry_path: Path = EV.REGISTRY, looks_path: Path = LOOKS) -> dict:
    g = EV.global_trial_count(Path(registry_path))
    extra = sum(1 for x in looks(None, looks_path) if x["counts_as_new_trial"] and not x["declared_in_protocol"])
    tot = g.get("total")
    return {"repository": tot, "extra_looks": extra, "total": None if tot is None else tot + extra,
            "complete": bool(g.get("complete"))}


def bar_sharpe(n_trials: int, days: int, confidence: Optional[float] = None) -> Optional[float]:
    """The annual Sharpe a track of `days` daily returns needs before its deflated Sharpe reaches `confidence` after
    n_trials tries (normal returns; skew and fat tails raise it further). It rises with every try."""
    confidence = bar.DSR_MIN if confidence is None else confidence
    if days < 3 or n_trials < 1:
        return None
    return (N01.inv_cdf(confidence) + S.expected_max_sharpe(n_trials)) / math.sqrt(days - 1) * math.sqrt(S.PERIODS)


# =========================================================================================== rule 1: noise
def _cholesky(A: List[List[float]]) -> List[List[float]]:
    n = len(A)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                L[i][j] = math.sqrt(max(A[i][i] - s, 1e-12))
            else:
                L[i][j] = (A[i][j] - s) / L[j][j]
    return L


def synthetic(closes: Dict[str, list], kind: str, rng: random.Random) -> Dict[str, list]:
    """Noise versions of aligned closes. Each series keeps its first price and its availability (None stays None).
    Pseudo-series SYMBOL.open/.high/.low/.close keep their ratio to SYMBOL's close on the day they are drawn from."""
    n = len(next(iter(closes.values())))
    base = [s for s in closes if "." not in s or s.split(".")[0] not in closes]
    derived = [s for s in closes if s not in base]
    first = {s: next((i for i, x in enumerate(closes[s]) if x is not None), None) for s in closes}
    lr = {s: [None] + [math.log(b / a) if a and b else None for a, b in zip(closes[s], closes[s][1:])] for s in base}
    pool = {s: [x for x in lr[s] if x is not None] for s in base}
    out: Dict[str, list] = {}
    if kind == "shuffle":
        perm = list(range(1, n))
        rng.shuffle(perm)
        src = [0] + perm
        for s in base:
            col, f = [None] * n, first[s]
            if f is not None:
                col[f] = closes[s][f]
                for i in range(f + 1, n):
                    x = lr[s][src[i]]
                    if x is None:
                        x = rng.choice(pool[s]) if pool[s] else 0.0
                    col[i] = col[i - 1] * math.exp(x)
            out[s] = col
    elif kind == "random_walk":
        src = [rng.randrange(1, n) for _ in range(n)]           # the day a pseudo-series borrows its ratio from
        mu, sd = {}, {}
        for s in base:
            p = pool[s]
            mu[s] = sum(p) / len(p) if p else 0.0
            sd[s] = math.sqrt(sum((x - mu[s]) ** 2 for x in p) / (len(p) - 1)) if len(p) > 1 else 0.0
        live = [s for s in base if sd[s] > 0]
        common = [i for i in range(1, n) if all(lr[s][i] is not None for s in live)]
        k = len(live)
        if k and len(common) >= 60:
            z = {s: [(lr[s][i] - mu[s]) / sd[s] for i in common] for s in live}
            C = [[sum(a * b for a, b in zip(z[x], z[y])) / (len(common) - 1) for y in live] for x in live]
            L = _cholesky(C)
        else:
            L = [[1.0 if i == j else 0.0 for j in range(k)] for i in range(k)]
        draws = [None] * n
        for i in range(1, n):
            e = [rng.gauss(0.0, 1.0) for _ in range(k)]
            draws[i] = [sum(L[a][b] * e[b] for b in range(a + 1)) for a in range(k)]
        pos = {s: j for j, s in enumerate(live)}
        for s in base:
            col, f = [None] * n, first[s]
            if f is not None:
                col[f] = closes[s][f]
                for i in range(f + 1, n):
                    x = mu[s] + sd[s] * draws[i][pos[s]] if s in pos else 0.0
                    col[i] = col[i - 1] * math.exp(x)
            out[s] = col
    else:
        raise ValueError(f"unknown noise kind {kind!r}")
    for s in derived:
        b = s.split(".")[0]
        ratio = [x / y if x is not None and y else None for x, y in zip(closes[s], closes[b])]
        avail = [x for x in ratio if x is not None]
        col = [None] * n
        for i in range(n):
            if closes[s][i] is None or out[b][i] is None:
                continue
            q = ratio[src[i]] if src[i] < n else None
            if q is None:
                q = ratio[i] if ratio[i] is not None else (rng.choice(avail) if avail else 1.0)
            col[i] = out[b][i] * q
        out[s] = col
    return out


def _rule_tracks(m, versions: List[List[str]], days: List[str], closes: Dict[str, list]) -> Dict[str, dict]:
    """Every rule tried: {"v{n}|{grid label}": {"sharpe": in-sample Sharpe over cash, "returns": daily net returns}}."""
    cash = D.returns(closes[D.CASH])[1:]
    out = {}
    for v, patches in enumerate(versions, 1):
        flt = critic.filters(patches)
        for p in SF.grid_points(m.GRID):
            bt = B.run(m, p, days, closes, flt)
            out[f"v{v}|{SF.label(p)}"] = {"sharpe": SF.sharpe_excess(bt["returns"], cash), "returns": bt["returns"]}
    return out


def _histogram(xs: List[float], lo: float = -2.0, hi: float = 2.0, width: float = 0.1) -> List[int]:
    k = int(round((hi - lo) / width))
    h = [0] * k
    for x in xs:
        h[min(k - 1, max(0, int((x - lo) / width)))] += 1
    return h


def noise_test(sid: str, versions: Optional[List[List[str]]] = None, draws: int = DRAWS, seed: int = SEED,
               end: str = BUILD_END, keep_returns: bool = False) -> dict:
    """The family's rules on the real build period and on `draws` noise datasets of each kind."""
    from . import pipeline as P
    from .strategies import load
    m = load(sid)
    versions = versions or [[]]
    px = D.prices(P._universe(m), D.START, end)
    days = D.calendar(px)
    closes = D.aligned(px, days)
    real = _rule_tracks(m, versions, days, closes)
    vals = {k: v["sharpe"] for k, v in real.items() if v["sharpe"] is not None}
    winner = max(vals, key=vals.get) if vals else None
    rng = random.Random(f"{seed}:{sid}")
    noise = {}
    for kind in ("shuffle", "random_walk"):
        winners, pooled = [], []
        for _ in range(draws):
            syn = synthetic(closes, kind, rng)
            sh = [v["sharpe"] for v in _rule_tracks(m, versions, days, syn).values() if v["sharpe"] is not None]
            if sh:
                winners.append(max(sh))
                pooled.extend(sh)
        w = vals.get(winner)
        p = None if w is None or not winners else (1 + sum(1 for x in winners if x >= w)) / (1 + len(winners))
        noise[kind] = {"draws": len(winners), "winners": [_r(x) for x in winners], "p": _r(p, 4),
                       "winner_median": _r(sorted(winners)[len(winners) // 2]) if winners else None,
                       "winner_95th": _r(sorted(winners)[min(len(winners) - 1, int(0.95 * len(winners)))]) if winners else None,
                       "histogram": _histogram(pooled)}
    variants = {k: v["returns"] for k, v in real.items()}
    out = {"strategy": sid, "rules": len(real), "build_period": [days[1], days[-1]], "days": len(days) - 1,
           "rules_sharpe": {k: _r(v) for k, v in sorted(vals.items(), key=lambda t: -t[1])},
           "winner": winner, "winner_sharpe": _r(vals.get(winner)), "histogram_real": _histogram(list(vals.values())),
           "noise": noise, "pbo_build": None}
    pb = S.pbo_cscv(variants) if len(variants) >= 2 else None
    if pb:
        out["pbo_build"] = {k: _r(v, 4) if isinstance(v, float) else v for k, v in pb.items()}
    if keep_returns:
        out["_returns"] = variants
    return out


# =========================================================================================== regime change
def episodes(closes: List[Optional[float]], days: List[str], depth: float = CRASH, phase: int = PHASE_DAYS) -> List[dict]:
    """Every fall of `depth` or more from a running peak: its peak, low and recovery days (indexes into `days`)."""
    out, peak, i_low, in_dd = [], None, None, False
    for i, x in enumerate(closes):
        if x is None:
            continue
        if peak is None or x >= closes[peak]:
            if in_dd:
                out.append({"peak": peak, "low": i_low, "recovered": i})
                in_dd = False
            peak, i_low = i, i
            continue
        if x < closes[i_low]:
            i_low = i
        if x / closes[peak] - 1 <= -depth:
            in_dd = True
    if in_dd:
        out.append({"peak": peak, "low": i_low, "recovered": None})
    res = []
    for e in out:
        p, lo = e["peak"], e["low"]
        res.append({"peak": days[p], "low": days[lo], "recovered": None if e["recovered"] is None else days[e["recovered"]],
                    "fall": closes[lo] / closes[p] - 1,
                    "phases": {"calm": (max(0, p - phase), p), "crash": (p, lo), "after": (lo, min(len(days) - 1, lo + phase))}})
    return res


def _window(d: str) -> str:
    if d <= BUILD_END:
        return "build"
    if d < HOLDOUT[0]:
        return "validation"
    return "holdout" if d <= HOLDOUT[1] else "replay"


def regime_change(dates: List[str], returns: List[float], spy: List[Optional[float]], days: List[str]) -> dict:
    """The strategy against SPY in the calm before, the crash and the six months after every 15% fall."""
    r = dict(zip(dates, returns))
    out = []
    for e in episodes(spy, days):
        row = {"peak": e["peak"], "low": e["low"], "recovered": e["recovered"], "spy_fall": _r(e["fall"]),
               "window": _window(e["peak"]), "phases": {}}
        for k, (a, b) in e["phases"].items():
            ds = [days[i] for i in range(a + 1, b + 1)]
            sr = [r[d] for d in ds if d in r]
            sp = [spy[i] / spy[i - 1] - 1 for i in range(a + 1, b + 1) if spy[i] and spy[i - 1] and days[i] in r]
            row["phases"][k] = {"days": len(sr), "strategy": _r(math.prod(1 + x for x in sr) - 1) if sr else None,
                                "spy": _r(math.prod(1 + x for x in sp) - 1) if sp else None}
        out.append(row)

    def avg_gap(k):
        g = [x["phases"][k]["strategy"] - x["phases"][k]["spy"] for x in out
             if x["phases"][k]["strategy"] is not None and x["phases"][k]["spy"] is not None]
        return _r(sum(g) / len(g)) if g else None
    summ = {k: avg_gap(k) for k in ("calm", "crash", "after")}
    held = [x for x in out if x["phases"]["crash"]["strategy"] is not None]
    breaks = summ["calm"] is not None and summ["calm"] > 0 and any(
        summ[k] is not None and summ[k] < 0 for k in ("crash", "after"))
    return {"episodes": out, "average_gap_vs_spy": summ,
            "lost_less_than_spy_in_crash": f"{sum(1 for x in held if x['phases']['crash']['strategy'] > x['phases']['crash']['spy'])}/{len(held)}",
            "breaks_after_change": breaks,
            "rule": "reported, not judged: no threshold for regime breaks exists in the repository"}


# =========================================================================================== one strategy's audit
def _versions(family: str, log_path: Path = M.LOG) -> List[dict]:
    return sorted([r for r in M.records(log_path, "experiment") if r["family"] == family], key=lambda r: r["version"])


def _flags(noise: Optional[dict], pbo: Optional[float], is_sh, oos_sh, dsr_g, n_global, ho: dict, n_rules: int) -> List[dict]:
    f = []
    if noise:
        ps = [v["p"] for v in noise.values() if v.get("p") is not None]
        if ps and max(ps) > NOISE_P:
            f.append({"kind": "noise", "headline": "looks like noise",
                      "text": f"the best of {n_rules} rules is not better than the best rule on random data in 95% of draws "
                              f"(p {max(ps):.2f})"})
    if pbo is not None and pbo >= PBO_MAX:
        f.append({"kind": "overfit", "headline": f"overfit (PBO {pbo:.2f})",
                  "text": f"the in-sample best rule lands at or below the median out of sample in {pbo:.0%} of the splits"})
    if is_sh is not None and oos_sh is not None and (oos_sh <= 0 or (is_sh > 0 and oos_sh < DECAY * is_sh)):
        f.append({"kind": "decay", "headline": "falls apart out of sample",
                  "text": f"in-sample Sharpe {is_sh:.2f}, holdout Sharpe {oos_sh:.2f}"})
    if dsr_g is None or dsr_g < bar.DSR_MIN:
        f.append({"kind": "dsr", "headline": f"not significant after {n_global} tries",
                  "text": f"deflated Sharpe {'n/a' if dsr_g is None else f'{dsr_g:.2f}'} at {n_global} tries; the bar is {bar.DSR_MIN}"})
    if ho.get("burned"):
        f.append({"kind": "holdout", "headline": "holdout burned",
                  "text": f"{ho['looks']} looks at the 2023-2025 holdout ({ho['informal_looks']} informal): not out of sample any more"})
    return f


def _record_id(row: dict) -> str:
    return hashlib.sha256(_canon({k: v for k, v in row.items() if k not in ("record", "audited_at")}).encode()).hexdigest()[:16]


def audit_family(sid: str, noise: dict, g: dict, *, log_path: Path = M.LOG, registry_path: Path = EV.REGISTRY,
                 looks_path: Path = LOOKS) -> dict:
    from . import pipeline as P
    from .strategies import load
    family = f"loop:{sid}"
    vers = _versions(family, log_path)
    ho = holdout_state(family, looks_path)
    t = tries(family, registry_path, looks_path)
    row = {"family": family, "strategy": sid, "name": getattr(load(sid), "NAME", None) or P._entry_for(load(sid)).get("name", sid),
           "version": vers[-1]["version"] if vers else None, "tested": bool(vers), "tries": t, "tries_global": g.get("total"),
           "holdout": ho, "noise": noise, "rules_tried": noise.get("rules") if noise else None}
    days_is = noise.get("days") if noise else None
    row["bar"] = {"family": _r(bar_sharpe(max(1, t["total"]), days_is or 0), 2) if days_is else None,
                  "global": _r(bar_sharpe(g["total"], days_is or 0), 2) if days_is and g.get("total") else None,
                  "rule": "annual Sharpe needed in the build period for deflated Sharpe >= 0.95 at that many tries"}
    pbo = ((noise or {}).get("pbo_build") or {}).get("pbo")
    if not vers:
        row.update({"verdict": "not tested by the pipeline yet", "passed": False, "flags": [], "is_sharpe": None,
                    "oos_sharpe": None, "validation_sharpe": None, "pbo": pbo, "deflated_sharpe": None, "regime_change": None})
        if ho["used"]:
            row["flags"].append({"kind": "holdout", "headline": "holdout burned",
                                 "text": "already looked at informally; a formal test would be a second look"})
        row["record"] = _record_id(row)
        row["audited_at"] = _now()
        return row
    last = vers[-1]
    s = last.get("results") or {}
    sp = s.get("split") or {}
    is_sh = (sp.get("development") or {}).get("strategy_sharpe")
    oos_sh = (sp.get("holdout") or {}).get("strategy_sharpe")
    m = load(sid)
    T = P.build_tracks(m, last.get("patches") or [])
    W = P.walk_forward(m, T)        # the same evaluated track as the recorded look (deterministic); chooses nothing
    cash = D.returns(T["closes"][D.CASH])[1:]
    rx = [x - (c or 0.0) for x, c in zip(W["returns"], cash)]      # over the cash ETF, as the evidence engine does
    dsr_f = S.deflated_sharpe(rx, max(1, t["total"]))
    dsr_g = S.deflated_sharpe(rx, g["total"]) if g.get("total") else None
    rc = regime_change(W["dates"], W["returns"], T["closes"][D.BENCHMARK], T["days"])
    flags = _flags((noise or {}).get("noise"), pbo, is_sh, oos_sh, dsr_g, g.get("total"), ho, (noise or {}).get("rules", 0))
    row.update({"is_sharpe": _r(is_sh, 2), "oos_sharpe": _r(oos_sh, 2),
                "validation_sharpe": _r((sp.get("validation") or {}).get("strategy_sharpe"), 2),
                "benchmark_oos_sharpe": _r((sp.get("holdout") or {}).get("benchmark_sharpe"), 2),
                "pbo": pbo, "pbo_pipeline": ((s.get("pbo") or {}).get("pbo")),
                "deflated_sharpe": {"family": {"tries": t["total"], "value": _r(dsr_f)},
                                    "global": {"tries": g.get("total"), "value": _r(dsr_g)},
                                    "recorded": s.get("deflated_sharpe")},
                "evidence_verdict": last.get("verdict"), "regime_change": rc, "flags": flags,
                "verdict": flags[0]["headline"] if flags else PASS, "passed": not flags})
    row["record"] = _record_id(row)
    row["audited_at"] = _now()
    return row


# =========================================================================================== the whole audit
def _noise_job(args):
    sid, versions, draws, seed = args
    return noise_test(sid, versions, draws, seed, keep_returns=True)


def run(draws: int = DRAWS, only: Optional[List[str]] = None, workers: Optional[int] = None, seed: int = SEED, *,
        write: bool = True, log_path: Path = M.LOG, registry_path: Path = EV.REGISTRY, looks_path: Path = LOOKS,
        out_path: Path = OUT) -> dict:
    """Audit every strategy module (tested or not). Writes state/loop/overfit.json and the note."""
    from .strategies import all_ids
    if Path(looks_path) == LOOKS:
        backfill(looks_path)
    sids = list(only) if only else list(all_ids())
    jobs = []
    for sid in sids:
        vers = _versions(f"loop:{sid}", log_path)
        jobs.append((sid, [v.get("patches") or [] for v in vers] or [[]], draws, seed))
    workers = workers or min(len(jobs), os.cpu_count() or 1)
    if workers > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=workers) as ex:
            res = list(ex.map(_noise_job, jobs))
    else:
        res = [_noise_job(j) for j in jobs]
    g = global_tries(registry_path, looks_path)
    rows = {}
    for (sid, _, _, _), nz in zip(jobs, res):
        rets = nz.pop("_returns")
        tested = bool(_versions(f"loop:{sid}", log_path))
        nz["_tested"] = tested
        rows[f"loop:{sid}"] = audit_family(sid, {k: v for k, v in nz.items() if k != "_tested"}, g, log_path=log_path,
                                           registry_path=registry_path, looks_path=looks_path)
        nz["_returns"] = rets
    # every rule of every TESTED family together: the loop's own search, as one family
    allv, best_real, noise_best = {}, [], {"shuffle": [], "random_walk": []}
    for nz in res:
        if not nz["_tested"]:
            continue
        for k, v in nz["_returns"].items():
            allv[f"{nz['strategy']}:{k}"] = v
        best_real.append(nz["winner_sharpe"])
        for kind in noise_best:
            noise_best[kind].append(nz["noise"][kind]["winners"])
    loop_wide = {"rules": len(allv), "families": len(best_real)}
    if allv:
        win = max(x for x in best_real if x is not None)
        loop_wide["winner_sharpe"] = win
        loop_wide["winner"] = max((r for r in rows.values() if r["tested"]), key=lambda r: r["noise"].get("winner_sharpe") or -9)["family"]
        for kind, lists in noise_best.items():
            k = min(len(x) for x in lists) if lists else 0
            mx = [max(x[i] for x in lists if x[i] is not None) for i in range(k)]
            loop_wide[f"noise_{kind}"] = {"winners": mx, "p": _r((1 + sum(1 for x in mx if x >= win)) / (1 + len(mx)), 4) if mx else None}
        pb = S.pbo_cscv(allv)
        loop_wide["pbo_build"] = {kk: _r(vv, 4) if isinstance(vv, float) else vv for kk, vv in (pb or {}).items()}
        allsh = [v for r in rows.values() if r["tested"] for v in r["noise"]["rules_sharpe"].values() if v is not None]
        loop_wide["histogram_real"] = _histogram(allsh)
        days_is = next(iter(rows.values()))["noise"]["days"]
        loop_wide["bar_global"] = _r(bar_sharpe(g["total"], days_is), 2) if g.get("total") else None
    for nz in res:
        nz.pop("_returns", None)
        nz.pop("_tested", None)
    out = {"generated": _now(), "rule": "research only: the audit judges evidence, it chooses and trades nothing",
           "settings": {"draws_per_kind": draws, "seed": seed, "build_period": [D.START, BUILD_END], "holdout": list(HOLDOUT),
                        "noise_p": NOISE_P, "pbo_max": PBO_MAX, "decay": DECAY, "dsr_min": bar.DSR_MIN, "crash": CRASH,
                        "phase_days": PHASE_DAYS},
           "data": [{"path": d["path"]} for d in D.file_hash_inputs()],
           "tries": g, "loop_wide": loop_wide, "looks": verify(looks_path),
           "bar_table": [{"tries": n, "sharpe": _r(bar_sharpe(n, 3400), 2)} for n in (1, 10, 100, 1000, 10000)],
           "strategies": rows}
    if write:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(out, indent=1, default=str) + "\n")
        if Path(out_path) == OUT:
            NOTE.parent.mkdir(parents=True, exist_ok=True)
            NOTE.write_text(note(out))
    return out


def load_out(path: Path = OUT) -> Optional[dict]:
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def status_summary(data: Optional[dict]) -> Optional[dict]:
    """What status.json keeps of the audit (the panel reads the full file)."""
    if not data:
        return None
    return {"generated": data.get("generated"), "tries": (data.get("tries") or {}).get("total"),
            "verdicts": {f: {"version": r.get("version"), "verdict": r.get("verdict"), "passed": r.get("passed")}
                         for f, r in (data.get("strategies") or {}).items()}}


# =========================================================================================== for other tools' gates
def _shape(row: dict) -> dict:
    return {"family": row.get("family"), "name": row.get("name"), "version": row.get("version"),
            "passed": bool(row.get("passed")) and row.get("verdict") == PASS, "verdict": row.get("verdict"),
            "flags": [f["headline"] if isinstance(f, dict) else f for f in row.get("flags") or []],
            "tries": (row.get("tries") or {}).get("total") if isinstance(row.get("tries"), dict) else row.get("tries"),
            "tries_global": row.get("tries_global"),
            "deflated_sharpe": ((row.get("deflated_sharpe") or {}).get("global") or {}).get("value")
            if isinstance(row.get("deflated_sharpe"), dict) else row.get("deflated_sharpe"),
            "pbo": row.get("pbo"), "is_sharpe": row.get("is_sharpe"), "oos_sharpe": row.get("oos_sharpe"),
            "holdout_used": bool((row.get("holdout") or {}).get("used")) if isinstance(row.get("holdout"), dict) else bool(row.get("holdout_used")),
            "record": row.get("record"), "audited_at": row.get("audited_at")}


def verdict_for(family: str, version: Optional[int] = None, path: Path = OUT) -> dict:
    """The audit's verdict for one loop strategy ("loop:tsmom" or "tsmom"). Fails closed: never audited, or audited
    at another version, gives passed False with verdict "not audited"."""
    family = family if family.startswith("loop:") else f"loop:{family}"
    data = load_out(path) or {}
    row = (data.get("strategies") or {}).get(family)
    if not row or (version is not None and row.get("version") != version):
        return _shape({"family": family, "version": version, "verdict": "not audited", "passed": False,
                       "flags": ["not audited" + ("" if not row else f" at v{version} (audited v{row.get('version')})")]})
    return _shape(row)


def audit(result: dict, *, path: Path = AUDITS, looks_path: Path = LOOKS, registry_path: Path = EV.REGISTRY) -> dict:
    """The audit for a result that is not a loop strategy (another tool's proposal). result = {"name", "variants":
    {label: {date: daily return}} (every variant tried), "chosen": label, "tries": every rule or variant tried for
    this idea, optional "build_end"}. The noise check is the theoretical one (the best of `tries` noise rules); the
    holdout look is logged, so call it once per idea: a second call is a second look and burns the holdout.
    A dict with only "family" (and "version") is a loop strategy: verdict_for."""
    if "variants" not in result:
        if result.get("family"):
            return verdict_for(result["family"], result.get("version"))
        return _shape({"name": result.get("name"), "verdict": "not audited", "passed": False,
                       "flags": ["not audited: no variants given"]})
    variants, chosen = result["variants"], result.get("chosen")
    if not variants or chosen not in variants:
        raise ValueError("variants must be a non-empty dict and chosen one of its labels")
    name = str(result.get("name") or chosen)
    build_end = result.get("build_end", BUILD_END)
    n_tries = max(int(result.get("tries") or 0), len(variants))
    common = sorted(set.intersection(*(set(v) for v in variants.values())))
    r = [variants[chosen][d] for d in common]
    ins = [x for d, x in zip(common, r) if d <= build_end]
    oos = [x for d, x in zip(common, r) if d > build_end]
    is_sh, oos_sh = S.sharpe(ins) if len(ins) > 1 else None, S.sharpe(oos) if len(oos) > 1 else None
    pb = S.pbo_cscv({k: [v[d] for d in common if d <= build_end] for k, v in variants.items()}) if len(variants) >= 2 else None
    g = global_tries(registry_path, looks_path)
    n_global = (g.get("total") or 0) + n_tries
    dsr_g = S.deflated_sharpe(r, n_global)
    key = f"ext:{name}"
    prior = looks(key, looks_path)
    if oos:
        record_look(key, len(prior) + 1, by=name, purpose="overfitting audit of an outside proposal", source="tools.loop.overfit.audit",
                    path=looks_path)
    ho = holdout_state(key, looks_path)
    bar_is = bar_sharpe(n_tries, len(ins)) if ins else None
    noise = None if bar_is is None else {"theoretical": {"p": 1.0 if is_sh is None or is_sh <= bar_is else 0.0}}
    flags = _flags(noise, (pb or {}).get("pbo"), is_sh, oos_sh, dsr_g, n_global, ho, n_tries)
    row = {"name": name, "version": len(prior) + 1, "tries": n_tries, "tries_global": n_global, "is_sharpe": _r(is_sh, 2),
           "oos_sharpe": _r(oos_sh, 2), "pbo": _r((pb or {}).get("pbo"), 4), "deflated_sharpe": _r(dsr_g),
           "holdout_used": bool(oos), "flags": flags, "verdict": flags[0]["headline"] if flags else PASS,
           "passed": not flags, "bar_in_sample": _r(bar_is, 2)}
    row["record"] = _record_id(row)
    row["audited_at"] = _now()
    _chain.chain_append(Path(path), {"kind": "audit", **row})
    return _shape(row)


# =========================================================================================== views
_GREEN, _RED, _AMBER, _GREY, _INK, _MUTED = "#22c55e", "#ef4444", "#f59e0b", "#64748b", "#e2e8f0", "#94a3b8"


def _e(x) -> str:
    return html.escape(str(x))


def _f(x, d=2) -> str:
    return "–" if x is None else f"{x:.{d}f}"


def strip_svg(row: dict, w: int = 300, h: int = 70) -> str:
    """Every rule's in-sample Sharpe (grey ticks), the winner (blue), the noise winners (amber band: median to 95th),
    and the bar for the global count (red line)."""
    nz = row.get("noise") or {}
    vals = [v for v in (nz.get("rules_sharpe") or {}).values() if v is not None]
    if not vals:
        return '<div class="empty">no rules run</div>'
    nw = [x for k in ("shuffle", "random_walk") for x in ((nz.get("noise") or {}).get(k) or {}).get("winners") or [] if x is not None]
    b = (row.get("bar") or {}).get("global")
    xs = vals + nw + ([b] if b is not None else []) + [0.0]
    lo, hi = min(xs) - 0.05, max(xs) + 0.05
    X = lambda v: 8 + (w - 16) * (v - lo) / (hi - lo)
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="in-sample Sharpe of every rule tried">',
           f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="8" y2="{h - 18}" stroke="#334155"/>']
    if nw:
        nw = sorted(nw)
        a, c = nw[len(nw) // 2], nw[min(len(nw) - 1, int(0.95 * len(nw)))]
        out.append(f'<rect x="{X(a):.1f}" y="10" width="{max(1.5, X(c) - X(a)):.1f}" height="{h - 30}" fill="{_AMBER}" opacity=".28">'
                   f'<title>noise winners: median {a:.2f}, 95th {c:.2f}</title></rect>')
    for v in vals:
        out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="18" y2="{h - 26}" stroke="{_MUTED}" stroke-width="1" opacity=".7"/>')
    win = nz.get("winner_sharpe")
    if win is not None:
        out.append(f'<line x1="{X(win):.1f}" x2="{X(win):.1f}" y1="12" y2="{h - 20}" stroke="#38bdf8" stroke-width="3">'
                   f'<title>winner {win:.2f}</title></line>')
    if b is not None:
        out.append(f'<line x1="{X(b):.1f}" x2="{X(b):.1f}" y1="8" y2="{h - 18}" stroke="{_RED}" stroke-dasharray="3 3"><title>bar {b:.2f}</title></line>')
    out.append(f'<text x="8" y="{h - 4}" fill="{_MUTED}" font-size="11">{lo:.1f}</text>'
               f'<text x="{w - 8}" y="{h - 4}" fill="{_MUTED}" font-size="11" text-anchor="end">{hi:.1f}</text>'
               f'<text x="{w / 2:.0f}" y="{h - 4}" fill="{_MUTED}" font-size="11" text-anchor="middle">in-sample Sharpe, 2007-2020</text>')
    return "".join(out) + "</svg>"


def hist_svg(real: List[int], noise_winners: List[float], winner: Optional[float], bar_g: Optional[float],
             w: int = 520, h: int = 150) -> str:
    """The loop-wide distribution: every rule tried (bars), noise winners (amber ticks), the winner and the bar."""
    if not real or not sum(real):
        return '<div class="empty">no rules run yet</div>'
    k, lo, width = len(real), -2.0, 0.1
    X = lambda v: 10 + (w - 20) * (v - lo) / (k * width)
    top = max(real)
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="in-sample Sharpe of all rules tried">']
    for i, c in enumerate(real):
        if c:
            bh = (h - 40) * c / top
            out.append(f'<rect x="{X(lo + i * width):.1f}" y="{h - 22 - bh:.1f}" width="{(w - 20) / k - 1:.1f}" height="{bh:.1f}" fill="{_GREY}">'
                       f'<title>{c} rule(s) with Sharpe {lo + i * width:.1f} to {lo + (i + 1) * width:.1f}</title></rect>')
    for v in noise_winners or []:
        out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{h - 20}" y2="{h - 12}" stroke="{_AMBER}" stroke-width="2"/>')
    if winner is not None:
        out.append(f'<line x1="{X(winner):.1f}" x2="{X(winner):.1f}" y1="8" y2="{h - 22}" stroke="#38bdf8" stroke-width="3"/>'
                   f'<text x="{X(winner) + 4:.1f}" y="16" fill="#38bdf8" font-size="12">winner {winner:.2f}</text>')
    if bar_g is not None:
        out.append(f'<line x1="{X(bar_g):.1f}" x2="{X(bar_g):.1f}" y1="8" y2="{h - 22}" stroke="{_RED}" stroke-dasharray="4 3"/>'
                   f'<text x="{X(bar_g) + 4:.1f}" y="30" fill="{_RED}" font-size="12">bar {bar_g:.2f}</text>')
    for v in (-1, 0, 1):
        out.append(f'<text x="{X(v):.1f}" y="{h - 1}" fill="{_MUTED}" font-size="11" text-anchor="middle">{v}</text>')
    return "".join(out) + "</svg>"


def _verdict_col(row: dict) -> str:
    if row.get("passed"):
        return _GREEN
    if not row.get("tested"):
        return _GREY
    return _RED if any(f["kind"] in ("noise", "overfit", "decay") for f in row.get("flags") or []) else _AMBER


def _regime_cells(rc: Optional[dict]) -> str:
    if not rc:
        return '<tr><td colspan="4" class="mut">not tested yet</td></tr>'
    g = rc.get("average_gap_vs_spy") or {}
    return ("<tr>" + "".join(f'<td class="{"ok" if (g.get(k) or 0) >= 0 else "bad"}">{"–" if g.get(k) is None else f"{g[k]:+.1%}"}</td>'
                             for k in ("calm", "crash", "after")) + f'<td>{_e(rc.get("lost_less_than_spy_in_crash"))}</td></tr>')


def panel(data: Optional[dict] = None) -> str:
    """The dashboard's "Overfitting check" card: loop-wide numbers, the distribution of every rule tried next to the
    winner, and one small panel per strategy."""
    data = data if data is not None else load_out()
    if not data or not data.get("strategies"):
        return ('<div class="card wide" id="overfitting-check"><h2>Overfitting check</h2><div class="empty">'
                'Not run yet: python -m tools.loop overfit</div></div>')
    lw, tr = data.get("loop_wide") or {}, data.get("tries") or {}
    rows = sorted(data["strategies"].values(), key=lambda r: (not r.get("tested"), r["family"]))
    tested = [r for r in rows if r.get("tested")]
    nflag = sum(1 for r in tested if not r.get("passed"))
    nw = (lw.get("noise_shuffle") or {}).get("winners", []) + (lw.get("noise_random_walk") or {}).get("winners", [])
    kpi = "".join(f'<div><b>{_e(v)}</b><span>{_e(k)}</span></div>' for k, v in (
        ("rules tried (loop)", lw.get("rules", "–")), ("tries, repository-wide", tr.get("total", "–")),
        ("PBO, all loop rules", _f(((lw.get("pbo_build") or {}).get("pbo")))),
        ("noise p, loop winner", _f((lw.get("noise_shuffle") or {}).get("p"))),
        ("strategies flagged", f"{nflag}/{len(tested)}"), ("passed", sum(1 for r in tested if r.get("passed")))))
    cards = []
    for r in rows:
        col = _verdict_col(r)
        ho = r.get("holdout") or {}
        dsr = r.get("deflated_sharpe") or {}
        t = r.get("tries") or {}
        nz = (r.get("noise") or {}).get("noise") or {}
        flags = "".join(f'<li>{_e(f["text"])}</li>' for f in r.get("flags") or [])
        ver = "" if r.get("version") is None else f" v{r['version']}"
        extra = "" if not t.get("extra_looks") else f" (incl. {t['extra_looks']} extra looks)"
        spy = "" if r.get("benchmark_oos_sharpe") is None else f" (SPY {r['benchmark_oos_sharpe']:.2f})"
        nlook = f" ({ho.get('looks')} looks)" if ho.get("looks", 0) > 1 else ""
        why = f'<details><summary>why</summary><ul>{flags}</ul></details>' if flags else ""
        cards.append(
            f'<div class="ofc" style="border-color:{col}"><div class="ofh"><b>{_e(r.get("name") or r["strategy"])}</b>'
            f'<span class="mut"> {_e(r["strategy"])}{ver}</span></div>'
            f'<div class="ofv" style="color:{col}">{_e(r.get("verdict"))}</div>'
            f'<table><tr><td>tries counted</td><td>{_e(t.get("total", "–"))} family{extra} · {_e(r.get("tries_global") or "–")} global</td></tr>'
            f'<tr><td>Sharpe in / out of sample</td><td>{_f(r.get("is_sharpe"))} / {_f(r.get("oos_sharpe"))}{spy}</td></tr>'
            f'<tr><td>deflated Sharpe</td><td>{_f((dsr.get("family") or {}).get("value"))} family · {_f((dsr.get("global") or {}).get("value"))} global</td></tr>'
            f'<tr><td>PBO (build period)</td><td>{_f(r.get("pbo"))}</td></tr>'
            f'<tr><td>noise p (shuffle · walk)</td><td>{_f((nz.get("shuffle") or {}).get("p"))} · {_f((nz.get("random_walk") or {}).get("p"))}</td></tr>'
            f'<tr><td>holdout used</td><td>{"yes" if ho.get("used") else "no"}{nlook}</td></tr>'
            f'</table>{strip_svg(r)}'
            f'<table class="rg"><tr><th>calm</th><th>crash</th><th>after</th><th>held up</th></tr>{_regime_cells(r.get("regime_change"))}</table>'
            f'{why}</div>')
    style = ('<style>.ofg{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px;margin-top:12px}'
             '.ofc{border:1px solid;border-radius:12px;padding:10px;background:#020617;min-width:0}.ofh{font-size:13px}'
             '.ofv{font-weight:700;margin:4px 0 6px}.ofc td{padding:2px 4px;font-size:12px}.ofc td:first-child{color:#94a3b8}'
             '.ofc table.rg th,.ofc table.rg td{text-align:center}.ofc ul{margin:4px 0;padding-left:18px;font-size:12px}</style>')
    return (f'<div class="card wide" id="overfitting-check">{style}<h2>Overfitting check</h2>'
            f'<div class="sub">Audit {_e(data.get("generated"))} · {(data.get("settings") or {}).get("draws_per_kind")} noise datasets '
            f'of each kind per family · holdout once per idea (second look = new trial, holdout burned) · bar = deflated Sharpe '
            f'{bar.DSR_MIN} at the repository-wide count · regimes: strategy minus SPY, average over every 15% fall</div>'
            f'<div class="kpi">{kpi}</div>'
            f'{hist_svg(lw.get("histogram_real") or [], nw, lw.get("winner_sharpe"), lw.get("bar_global"))}'
            f'<div class="sub">Grey: in-sample Sharpe (2007-2020) of every rule the loop tried. Blue: the best of them. '
            f'Amber ticks: the best rule on each noise dataset. Red: the Sharpe the bar asks for at {_e(tr.get("total", "–"))} tries.</div>'
            f'<div class="ofg">{"".join(cards)}</div></div>')


def note(data: dict) -> str:
    lw, tr = data.get("loop_wide") or {}, data.get("tries") or {}
    rows = sorted(data["strategies"].values(), key=lambda r: (not r.get("tested"), r["family"]))
    L = ["---", "categories:", '  - "[[Research]]"', f"generated: {data['generated']}",
         "source: python -m tools.loop overfit (tools/loop/overfit.py); do not edit by hand", "---",
         "# Overfitting check", "",
         "> [!info] Research only. The audit judges how far a back-test can be believed; it chooses no rule and trades nothing.",
         "", "Three rules ([[PLAYBOOK]] section 29): don't fit to noise, test once, count the tries. Also: how each strategy "
         "did when the market changed. Dashboard: *Overfitting check* in [[Research Loop Dashboard.html]].", "",
         "## The whole loop", "",
         f"- Rules tried by the loop (every grid point of every version): **{lw.get('rules', '–')}** in {lw.get('families', '–')} families.",
         f"- Tries counted repository-wide: **{tr.get('total', '–')}** ({tr.get('repository', '–')} on the registries + "
         f"{tr.get('extra_looks', 0)} extra holdout looks).",
         f"- Best in-sample Sharpe of all of them (2007-2020, over cash): {_f(lw.get('winner_sharpe'))} ({lw.get('winner', '–')}).",
         f"- The same search on noise: p = {_f((lw.get('noise_shuffle') or {}).get('p'))} (shuffled days), "
         f"{_f((lw.get('noise_random_walk') or {}).get('p'))} (random walk). A p above {NOISE_P} means the loop's best rule "
         "is no better than the best rule on random data.",
         f"- Probability of backtest overfitting over all loop rules (build period, CSCV): {_f((lw.get('pbo_build') or {}).get('pbo'))}.",
         f"- The bar at {tr.get('total', '–')} tries: an in-sample Sharpe of {_f(lw.get('bar_global'))} before the deflated Sharpe reaches {bar.DSR_MIN}.",
         "", "How the bar rises with the tries (14 years of daily data, normal returns):", "",
         "| tries | Sharpe needed |", "|---|---|"]
    L += [f"| {b['tries']} | {_f(b['sharpe'])} |" for b in data.get("bar_table") or []]
    L += ["", "## Per strategy", "",
          "| strategy | ver | verdict | tries (family / global) | Sharpe in / out | DSR global | PBO | noise p (shuffle / walk) | holdout looks |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        nz = (r.get("noise") or {}).get("noise") or {}
        dsr = ((r.get("deflated_sharpe") or {}).get("global") or {}).get("value")
        L.append(f"| {r['strategy']} | {r.get('version') or '-'} | {r.get('verdict')} | {(r.get('tries') or {}).get('total')} / "
                 f"{r.get('tries_global')} | {_f(r.get('is_sharpe'))} / {_f(r.get('oos_sharpe'))} | {_f(dsr)} | {_f(r.get('pbo'))} | "
                 f"{_f((nz.get('shuffle') or {}).get('p'))} / {_f((nz.get('random_walk') or {}).get('p'))} | {(r.get('holdout') or {}).get('looks', 0)} |")
    L += ["", "## After the market changed", "",
          "Strategy minus SPY in each phase of every SPY fall of 15% or more (calm = 126 days before the peak, crash = peak "
          "to low, after = 126 days after the low). A fall counts from the last peak, so 2011 sits inside the 2007-2012 "
          "episode (SPY's total return regained its 2007 peak only in 2012). Falls after 2020 are in the validation or "
          "holdout years.", "",
          "| strategy | calm | crash | after | lost less than SPY in the crash |", "|---|---|---|---|---|"]
    for r in rows:
        rc = r.get("regime_change")
        if not rc:
            continue
        g = rc["average_gap_vs_spy"]
        L.append(f"| {r['strategy']} | " + " | ".join("–" if g.get(k) is None else f"{g[k]:+.1%}" for k in ("calm", "crash", "after"))
                 + f" | {rc['lost_less_than_spy_in_crash']} |")
    ep = next((r["regime_change"]["episodes"] for r in rows if r.get("regime_change")), [])
    if ep:
        L += ["", "Falls found: " + "; ".join(f"{e['peak']} to {e['low']} ({e['spy_fall']:+.0%}, {e['window']})" for e in ep) + "."]
    L += ["", "## Method", "",
          f"- Noise: {data['settings']['draws_per_kind']} datasets of each kind per family, made from the build period only "
          "(shuffled days with the cross-section kept; correlated normal random walks with each series' own mean and "
          f"volatility). p = (1 + noise winners at or above the real winner) / (1 + draws). Seed {data['settings']['seed']}.",
          "- Holdout: every look is in `state/loop/holdout_looks.jsonl` (hash chain, `python -m tools.loop overfit verify`). "
          "The 12 Dec 2026 hunt's quick checks are recorded as informal looks with time_known false; patched versions are "
          "second looks. From now on the pipeline refuses a second look by the same version, adds one declared trial for "
          "any later look at an idea's holdout, and never passes it.",
          f"- Thresholds: noise p above {NOISE_P}; PBO at or above {PBO_MAX}; holdout Sharpe at or below 0 or below "
          f"{DECAY:.0%} of the in-sample Sharpe; deflated Sharpe below {bar.DSR_MIN} at the repository-wide count.",
          "- In-sample and holdout Sharpe are the pipeline's recorded split; the deflated Sharpe is recomputed on the same "
          "evaluated track at the counts above (extra looks included).", "",
          "Related: [[A backtest must beat the best rule on random data, not zero]] · "
          "[[A patch that fixes a backtest's losers is one more trial, not a cure]] · [[00 - Research Loop]]", ""]
    return "\n".join(L)
