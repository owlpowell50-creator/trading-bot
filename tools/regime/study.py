"""Do strategies behave differently by regime, and does switching strategies or sizes by regime beat always-on, after
costs, out of sample? Research only: nothing here trades or changes what a bot runs.

The rules below were written down (this file, 14 Dec 2026) before any switching result was computed.

Strategies: version 1 of every strategy family the research loop has tested (tools/loop, state/loop/experiments.jsonl,
its frozen parameters, no critic patches), plus SPY bought and held. Daily net returns from tools.loop.pipeline.track_for
(10 bp per unit of turnover). The regime word used for day t's return is the one known at day t-1's close.

Windows (tools.evidence.bar): development 2010-01-04 (first regime label) to 2020-12-31: every switching choice is
made here only. Out of sample: validation 2021-2022 and the holdout 2023-01-01 to 2025-11-28. The holdout has already
been looked at for these strategies always-on (the loop's runs), so it is out of sample for the switching choices, not
unseen history. Dec 2025 onward: replayed and reported only (owner's rule, 9 Dec 2026).

Part A, by regime. For every strategy and both models: return over cash in each regime (days, annual return, Sharpe,
return vs SPY). "Different by regime" = the spread of the regime means is larger than in 999 circular shifts of the
label sequence (shifting keeps how long regimes last), Holm-corrected across strategies; and whether each regime's
sign is the same in development and out of sample.

Part B, switching (each model separately):
  B1 crash-off     each strategy: in cash when the regime is "crash", else as usual (no fitted choice)
  B2 regime size   each strategy: held in a regime only if its development mean return over cash there was above 0
  B3 switch        one portfolio: in each regime, the strategy with the best development Sharpe in that regime (cash if
                   none is above 0); compared with the strategy that had the best development Sharpe overall, always on
Costs: turnover from switching is charged at 10 bp per unit (sizing: the change in exposure times the strategy's gross
weight; switching: the sum of absolute weight differences), on top of each strategy's own costs; also re-priced at 2x.
Pass = out-of-sample Sharpe over cash at least the bar's minimum gain (0.1) above always-on, the paired block-bootstrap
one-sided p below 0.05 after Holm across every comparison, and still ahead at 2x costs. Each B3 portfolio also goes
once through the evidence harness (tools.evidence.run) against SPY, registered first.
"""
from __future__ import annotations

import json
import math
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from tools.evidence import bar
from tools.evidence import stats as ES

from . import ROOT, STUDY, WORDS, history

DEV = ("2010-01-01", bar.DEV_END)
VAL = ("2021-01-01", bar.VAL_END)
HOLD = ("2023-01-01", "2025-11-28")
OOS = (VAL[0], HOLD[1])
COST_BPS = 10.0
SHIFTS = 999
FAMILY = "regime:switch"


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ inputs

def strategy_list(log: Path = ROOT / "state" / "loop" / "experiments.jsonl") -> List[dict]:
    """Version 1 of every tested family with its frozen parameters (first record of the family)."""
    seen = {}
    for line in log.read_text().splitlines():
        b = json.loads(line).get("body") or {}
        fam, v = b.get("family"), b.get("version")
        if fam and fam.startswith("loop:") and v == 1 and b.get("params") and fam not in seen:
            seen[fam] = {"sid": fam.split(":", 1)[1], "params": b["params"], "verdict": b.get("verdict")}
    return sorted(seen.values(), key=lambda x: x["sid"])


def load_tracks(strats: List[dict], end: str = "2099-12-31") -> dict:
    from tools.loop import data as D, pipeline as P
    tracks = {}
    for s in strats:
        t = P.track_for(s["sid"], [], s["params"], end=end)
        tracks[s["sid"]] = {"r": t["returns"], "w": t["weights"]}
    px = D.prices([D.BENCHMARK, D.CASH], D.START, end)
    days = D.calendar(px)
    cl = D.aligned(px, days)
    spy, cash = D.returns(cl[D.BENCHMARK]), D.returns(cl[D.CASH])
    tracks["spy_hold"] = {"r": {d: spy[i] for i, d in enumerate(days) if i}, "w": {d: {"SPY": 1.0} for d in days[1:]}}
    return {"tracks": tracks, "cash": {d: (cash[i] or 0.0) for i, d in enumerate(days) if i}, "days": days[1:]}


# ------------------------------------------------------------------ helpers

def _in(d, w):
    return w[0] <= d <= w[1]


def sharpe_x(r: List[float], c: List[float]) -> Optional[float]:
    x = [a - b for a, b in zip(r, c)]
    if len(x) < 20:
        return None
    m = sum(x) / len(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
    return m / sd * math.sqrt(252) if sd > 0 else None


def _vol(r: List[float]) -> Optional[float]:
    if len(r) < 2:
        return None
    m = sum(r) / len(r)
    return math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1) * 252)


def summary(r: List[float], c: List[float]) -> dict:
    if not r:
        return {"days": 0}
    eq, pk, dd = 1.0, 1.0, 0.0
    for x in r:
        eq *= 1 + x
        pk = max(pk, eq)
        dd = min(dd, eq / pk - 1)
    return {"days": len(r), "total_return": eq - 1, "cagr": eq ** (252 / len(r)) - 1, "sharpe_over_cash": sharpe_x(r, c),
            "worst_fall": dd}


def boot_p(a: List[float], b: List[float], c: List[float], n: int = None, block: int = None, seed: int = None) -> Optional[float]:
    """One-sided p that Sharpe(a over cash) <= Sharpe(b over cash): paired moving-block bootstrap (bar's n, block, seed)."""
    n = n or bar.BOOTSTRAP["n"]
    block = block or bar.BOOTSTRAP["block"]
    rng = random.Random(bar.BOOTSTRAP["seed"] if seed is None else seed)
    xa = [x - y for x, y in zip(a, c)]
    xb = [x - y for x, y in zip(b, c)]
    m = len(xa)
    if m < 3 * block:
        return None
    if xa == xb:
        return 1.0

    def cum(v):
        p, q = [0.0], [0.0]
        for x in v:
            p.append(p[-1] + x)
            q.append(q[-1] + x * x)
        return p, q
    pa, qa = cum(xa)
    pb, qb = cum(xb)

    def sr(s1, s2):
        mu = s1 / m
        var = s2 / m - mu * mu
        return mu / math.sqrt(var) if var > 1e-18 else 0.0
    le = 0
    for _ in range(n):
        k = 0
        a1 = a2 = b1 = b2 = 0.0
        while k < m:
            st = rng.randrange(0, m - block + 1)
            en = st + min(block, m - k)
            a1 += pa[en] - pa[st]; a2 += qa[en] - qa[st]
            b1 += pb[en] - pb[st]; b2 += qb[en] - qb[st]
            k += en - st
        if sr(a1, a2) - sr(b1, b2) <= 0:          # share of resampled differences at or below 0
            le += 1
    return (le + 1) / (n + 1)


# ------------------------------------------------------------------ Part A

def by_regime(name: str, tr: dict, cash: Dict[str, float], spy: Dict[str, float], lab_prev: Dict[str, str], days: List[str]) -> dict:
    out = {}
    for wname, w in (("development", DEV), ("out_of_sample", OOS), ("all", (DEV[0], OOS[1]))):
        rows = {}
        for word in WORDS:
            ds = [d for d in days if _in(d, w) and lab_prev.get(d) == word and d in tr["r"]]
            r = [tr["r"][d] for d in ds]
            c = [cash[d] for d in ds]
            s = [spy[d] for d in ds]
            rows[word] = {"days": len(ds),
                          "annual_return_over_cash": (sum(r) - sum(c)) / len(ds) * 252 if ds else None,
                          "sharpe_over_cash": sharpe_x(r, c),
                          "annual_volatility": _vol(r),
                          "annual_return_vs_spy": (sum(r) - sum(s)) / len(ds) * 252 if ds else None}
        out[wname] = rows
    # circular-shift test on all labelled days to the holdout end
    ds = [d for d in days if _in(d, (DEV[0], OOS[1])) and d in lab_prev and d in tr["r"]]
    x = [tr["r"][d] - cash[d] for d in ds]
    lab = [lab_prev[d] for d in ds]
    out["shift_test"] = {"statistic": _disp(x, lab), "p": _shift_p(x, lab), "days": len(ds)}
    same = {}
    for word in WORDS:
        a, b = out["development"][word]["annual_return_over_cash"], out["out_of_sample"][word]["annual_return_over_cash"]
        same[word] = None if a is None or b is None or not out["out_of_sample"][word]["days"] else (a > 0) == (b > 0)
    out["same_sign_dev_vs_oos"] = same
    return out


def _disp(x: List[float], lab: List[str]) -> float:
    mu = sum(x) / len(x)
    s = 0.0
    for word in set(lab):
        v = [a for a, l in zip(x, lab) if l == word]
        s += len(v) * (sum(v) / len(v) - mu) ** 2
    return s / len(x)


def _shift_p(x, lab, n=SHIFTS):
    obs = _disp(x, lab)
    N = len(x)
    lo, hi = 63, N - 63
    ge = 0
    for k in range(n):
        sh = lo + (hi - lo) * k // max(1, n - 1)
        if _disp(x, lab[sh:] + lab[:sh]) >= obs - 1e-18:
            ge += 1
    return (ge + 1) / (n + 1)


# ------------------------------------------------------------------ Part B

def _turn(wa: dict, wb: dict) -> float:
    return sum(abs(wa.get(s, 0.0) - wb.get(s, 0.0)) for s in set(wa) | set(wb))


def sized(tr: dict, cash: dict, lab_prev: dict, days: List[str], expo: Dict[str, float], cost_mult: float = 1.0) -> Dict[str, float]:
    """The strategy scaled by the exposure of the regime known at the previous close; the rest in the cash ETF."""
    out, e_prev, prev = {}, 1.0, None
    for d in days:
        if d not in tr["r"] or d not in lab_prev:
            prev = d
            continue
        e = expo.get(lab_prev[d], 1.0)
        gross = sum((tr["w"].get(prev) or {}).values()) if prev else 0.0
        cost = abs(e - e_prev) * gross * COST_BPS * cost_mult / 1e4
        out[d] = e * tr["r"][d] + (1 - e) * cash[d] - cost
        e_prev, prev = e, d
    return out


def switched(tracks: dict, cash: dict, lab_prev: dict, days: List[str], pick: Dict[str, Optional[str]], cost_mult: float = 1.0) -> Dict[str, float]:
    out, cur, prev = {}, None, None
    for d in days:
        if d not in lab_prev or any(d not in tracks[k]["r"] for k in set(pick.values()) if k):
            prev = d
            continue
        k = pick.get(lab_prev[d])
        cost = 0.0
        if k != cur and prev is not None:
            wa = (tracks[cur]["w"].get(prev) or {}) if cur else {}
            wb = (tracks[k]["w"].get(prev) or {}) if k else {}
            cost = _turn(wa, wb) * COST_BPS * cost_mult / 1e4
        out[d] = (tracks[k]["r"][d] if k else cash[d]) - cost
        cur, prev = k, d
    return out


def _cmp(new: Dict[str, float], base: Dict[str, float], cash: dict, new2x: Dict[str, float]) -> dict:
    res = {}
    for wname, w in (("development", DEV), ("validation", VAL), ("holdout", HOLD), ("out_of_sample", OOS)):
        ds = [d for d in sorted(new) if _in(d, w) and d in base]
        a, b, c = [new[d] for d in ds], [base[d] for d in ds], [cash[d] for d in ds]
        res[wname] = {"switched": summary(a, c), "always_on": summary(b, c)}
        sa, sb = res[wname]["switched"].get("sharpe_over_cash"), res[wname]["always_on"].get("sharpe_over_cash")
        res[wname]["sharpe_gain"] = None if sa is None or sb is None else sa - sb
        if wname == "out_of_sample":
            res[wname]["p_one_sided"] = boot_p(a, b, c)
            a2 = [new2x[d] for d in ds]
            s2 = sharpe_x(a2, c)
            res[wname]["sharpe_gain_at_2x_costs"] = None if s2 is None or sb is None else s2 - sb
    return res


def part_b(method: str, T: dict, lab_prev: dict, days: List[str]) -> dict:
    tracks, cash = T["tracks"], T["cash"]
    dev_days = [d for d in days if _in(d, DEV)]
    out = {"crash_off": {}, "regime_size": {}, "switch": None}
    dev_stats = {}
    for name, tr in tracks.items():
        per = {}
        for word in WORDS:
            ds = [d for d in dev_days if lab_prev.get(d) == word and d in tr["r"]]
            r, c = [tr["r"][d] for d in ds], [cash[d] for d in ds]
            per[word] = {"days": len(ds), "mean_over_cash": (sum(r) - sum(c)) / len(ds) if ds else None,
                         "sharpe_over_cash": sharpe_x(r, c)}
        ds = [d for d in dev_days if d in tr["r"]]
        per["_all"] = {"sharpe_over_cash": sharpe_x([tr["r"][d] for d in ds], [cash[d] for d in ds])}
        dev_stats[name] = per
        base = {d: tr["r"][d] for d in days if d in tr["r"] and d in lab_prev}
        e1 = {"crash": 0.0}
        out["crash_off"][name] = {"exposure": e1, **_cmp(sized(tr, cash, lab_prev, days, e1), base, cash,
                                                           sized(tr, cash, lab_prev, days, e1, 2.0))}
        e2 = {w: (1.0 if (per[w]["mean_over_cash"] or 0) > 0 else 0.0) for w in WORDS}
        out["regime_size"][name] = {"exposure": e2, **_cmp(sized(tr, cash, lab_prev, days, e2), base, cash,
                                                             sized(tr, cash, lab_prev, days, e2, 2.0))}
    pick = {}
    for word in WORDS:
        best = max(tracks, key=lambda k: dev_stats[k][word]["sharpe_over_cash"] if dev_stats[k][word]["sharpe_over_cash"] is not None else -9)
        sb = dev_stats[best][word]["sharpe_over_cash"]
        pick[word] = best if sb is not None and sb > 0 else None
    always = max(tracks, key=lambda k: dev_stats[k]["_all"]["sharpe_over_cash"] or -9)
    sw = switched(tracks, cash, lab_prev, days, pick)
    base = {d: tracks[always]["r"][d] for d in sw if d in tracks[always]["r"]}
    out["switch"] = {"pick": pick, "always_on": always, **_cmp(sw, base, cash, switched(tracks, cash, lab_prev, days, pick, 2.0))}
    spy = {d: tracks["spy_hold"]["r"][d] for d in sw}
    out["switch"]["vs_spy"] = _cmp(sw, spy, cash, switched(tracks, cash, lab_prev, days, pick, 2.0))
    out["dev_stats"] = dev_stats
    out["_switch_track"] = sw
    return out


# ------------------------------------------------------------------ run

def prev_labels(method: str, days: List[str]) -> Dict[str, str]:
    """{day: the word known at the previous trading day's close} (no word if that day has no label)."""
    h = history(method)
    return {d: h[p] for p, d in zip(days, days[1:]) if p in h}


def run(register: bool = False, write: bool = True) -> dict:
    strats = strategy_list()
    T = load_tracks(strats)
    days = T["days"]
    res = {"built": _now(), "strategies": [s["sid"] for s in strats] + ["spy_hold"], "rules": __doc__.split("Part A")[1].strip(),
           "windows": {"development": DEV, "validation": VAL, "holdout": HOLD, "replay_only_after": HOLD[1]},
           "methods": {}}
    spy = T["tracks"]["spy_hold"]["r"]
    pvals = {}
    for method in ("hmm", "kmeans"):
        lab_prev = prev_labels(method, days)
        A = {name: by_regime(name, tr, T["cash"], spy, lab_prev, days) for name, tr in T["tracks"].items()}
        hp = ES.holm({k: v["shift_test"]["p"] for k, v in A.items()})
        for k in A:
            A[k]["shift_test"]["p_holm"] = hp[k]["p_holm"]
            A[k]["shift_test"]["different_by_regime"] = hp[k]["reject"]
        Bres = part_b(method, T, lab_prev, days)
        for kind in ("crash_off", "regime_size"):
            for name, v in Bres[kind].items():
                pvals[f"{method}:{kind}:{name}"] = v["out_of_sample"]["p_one_sided"]
        pvals[f"{method}:switch"] = Bres["switch"]["out_of_sample"]["p_one_sided"]
        res["methods"][method] = {"by_regime": A, "switching": Bres}
    holm = ES.holm(pvals)
    n_trials = len(pvals)
    verdicts = {}
    for key, h in holm.items():
        method, rest = key.split(":", 1)
        B = res["methods"][method]["switching"]
        v = B["switch"] if rest == "switch" else B[rest.split(":")[0]][rest.split(":", 1)[1]]
        o = v["out_of_sample"]
        ok = (o["sharpe_gain"] is not None and o["sharpe_gain"] >= bar.MIN_SHARPE_GAIN and h["p_holm"] is not None
              and h["p_holm"] < 0.05 and (o.get("sharpe_gain_at_2x_costs") or -1) > 0)
        v["out_of_sample"]["p_holm"] = h["p_holm"]
        v["beats_always_on"] = ok
        verdicts[key] = ok
    res["trials"] = n_trials
    res["passes"] = sorted(k for k, ok in verdicts.items() if ok)
    res["evidence"] = {}
    if register:
        res["evidence"] = harness(res, T, n_trials)
    for m in res["methods"].values():
        m["switching"].pop("_switch_track", None)
    res["replay_after_holdout"] = replay(res, T)
    if write:
        STUDY.parent.mkdir(parents=True, exist_ok=True)
        STUDY.write_text(json.dumps(res, indent=1, default=_j))
    return res


def _j(o):
    if isinstance(o, tuple):
        return list(o)
    return str(o)


def replay(res: dict, T: dict) -> dict:
    """Dec 2025 onward with the development choices: reported only, decides nothing (owner's rule, 9 Dec 2026)."""
    out = {}
    for method, m in res["methods"].items():
        lab_prev = prev_labels(method, T["days"])
        pick = m["switching"]["switch"]["pick"]
        sw = switched(T["tracks"], T["cash"], lab_prev, T["days"], pick)
        ds = [d for d in sorted(sw) if d > HOLD[1]]
        spy = T["tracks"]["spy_hold"]["r"]
        out[method] = {"from": ds[0] if ds else None, "to": ds[-1] if ds else None, "days": len(ds),
                       "switch_return": math.prod(1 + sw[d] for d in ds) - 1 if ds else None,
                       "spy_return": math.prod(1 + spy[d] for d in ds) - 1 if ds else None}
    return out


def harness(res: dict, T: dict, n_trials: int) -> dict:
    """Register each model's switching portfolio on the evidence registry, then evaluate it once against SPY."""
    from tools import evidence as EV
    from tools.loop import data as D
    done = [p["protocol_id"] for p in EV.registry.protocols() if (p["spec"].get("trial_family") or {}).get("name") == FAMILY]
    if done:
        raise RuntimeError(f"the regime switching study is already on the evidence registry ({', '.join(done)}): "
                           "it is evaluated once; a new rule is a new family, written down before it runs")
    out = {}
    for method in ("hmm", "kmeans"):
        m = res["methods"][method]["switching"]["switch"]
        lab_prev = prev_labels(method, T["days"])
        sw = switched(T["tracks"], T["cash"], lab_prev, T["days"], m["pick"])
        sw = {d: r for d, r in sw.items() if d <= HOLD[1]}
        spec = {
            "hypothesis": f"Regime switching ({method.upper()} labels): in each market regime hold the library strategy "
                          f"with the best 2010-2020 Sharpe in that regime ({json.dumps(m['pick'], sort_keys=True)}); "
                          "beats SPY after costs out of sample",
            "bot": "long-term", "benchmark": "SPY buy and hold, total return (adjusted closes), same days",
            "metric": "daily net returns; Sharpe over the cash ETF BIL; deflated Sharpe at the family and repository-wide trial counts",
            "criteria": bar.default_criteria("long-term"),
            "data": D.file_hash_inputs() + [{"path": "state/regime/labels.csv", "what": "point-in-time regime labels"},
                                            {"path": "state/regime/fits.json", "what": "the quarterly model fits"}],
            "cost_assumption": f"{COST_BPS:g} bp per unit of turnover on every strategy trade and every switch; re-priced at 0x, 2x, 3x",
            "trial_family": {"name": FAMILY, "trials": n_trials // 2},
            "known_biases": [
                "the 2010-2025 history has been studied by earlier tests in this repository; the holdout was already looked at for these strategies always-on",
                "the regime vocabulary (four states) and the six features were chosen by the researcher before the test, from common practice",
                "the candidate strategies are the library's tested strategies, all of which failed the bar on their own",
            ],
            "risk_review_facts": {"symbols": ["SPY"], "min_symbols": 1, "allowed_universe": list(D.TRADABLE),
                                  "selection": "fixed rules chosen on 2010-2020", "selected_through": bar.DEV_END,
                                  "overlap_note": "research only; no paper order; any switching is a strategy change for the owner"},
            "rules": __doc__, "windows": res["windows"], "pick": m["pick"], "tool": "tools/regime/study.py",
        }
        try:
            proto = EV.register(spec)
        except Exception as e:  # noqa: BLE001 - reported, never hidden
            out[method] = {"error": f"not registered: {e}"}
            continue
        bmk = {d: T["tracks"]["spy_hold"]["r"][d] for d in sw}
        rf = {d: T["cash"][d] for d in sw}
        ev = EV.run(proto["protocol_id"], sw, bmk, risk_free=rf)
        try:
            from bot.learn import core as LC, evaluate as LE
            LE.touch_holdout(LC.Log(ROOT / "state" / "learn" / "holdout.jsonl"), "data/history.csv (daily ETF closes)",
                             HOLD, FAMILY, f"{FAMILY}:{method}", f"regime study: one evaluation of protocol {proto['protocol_id']}")
        except Exception as e:  # noqa: BLE001
            ev.setdefault("problems", []).append(f"holdout register not written: {e}")
        out[method] = {"protocol_id": proto["protocol_id"], "verdict": ev["verdict"], "reasons": ev["reasons"][:8],
                       "strategy": ev["strategy"], "benchmark": ev["benchmark"], "deflated_sharpe": ev["deflated_sharpe"]}
    return out
