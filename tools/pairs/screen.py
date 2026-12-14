"""Which pairs may be traded, and when. Standard library; research only.

  build_screen(D, pairs)     Engle-Granger and Johansen on the BUILD period only (START to DEV_END, 2020-12-31), each
                             pair once. A pair qualifies when Engle-Granger rejects "no cointegration" at 5% (MacKinnon
                             p < 0.05) AND Johansen's trace test rejects rank 0 at 95%, and the spread's half-life is
                             between HL_MIN and HL_MAX trading days (a spread that takes years to close cannot be traded).
  retest(D, pairs)           the scheduled re-test: on the last trading day of every quarter, Engle-Granger on the last
                             RETEST_WINDOW days (data up to that day only). A pair is retired (closed, no new entries)
                             when p >= RETIRE_P, and re-admitted when p < ADMIT_P; between tests the state is held.
  active_paths(...)          each pair's day-by-day "may be held" flag for a universe rule:
                               "build"   = qualified on the build period AND not retired by the latest re-test
                               "rolling" = not retired by the latest re-test (no build screen; fully point in time)

Lags of the ADF regressions are chosen by AIC up to MAXLAG_BUILD (build) or MAXLAG_RETEST (re-tests): fewer than
statsmodels' default (about 29 at 3,400 days), so the pure-Python test stays quick; tests/test_pairs.py checks the
statistic equals statsmodels' at the same lag limit.
"""
from __future__ import annotations

from typing import Dict, List

from tools.evidence import bar

from . import coint as C

HL_MIN, HL_MAX = 2.0, 126.0
EG_P = 0.05
RETEST_WINDOW = 504
RETEST_MIN = 252
ADMIT_P, RETIRE_P = 0.05, 0.10
MAXLAG_BUILD, MAXLAG_RETEST = 10, 4


def _both(D: dict, y: str, x: str, i0: int, i1: int):
    ly, lx = D["logp"].get(y), D["logp"].get(x)
    if ly is None or lx is None:
        return [], []
    a, b = [], []
    for t in range(i0, i1 + 1):
        if ly[t] is not None and lx[t] is not None:
            a.append(ly[t])
            b.append(lx[t])
    return a, b


def build_screen(D: dict, pairs: List[tuple], end: str = bar.DEV_END) -> Dict[str, dict]:
    days = D["days"]
    i1 = max(i for i, d in enumerate(days) if d <= end)
    out = {}
    for y, x, *_ in pairs:
        nm = f"{y}/{x}"
        a, b = _both(D, y, x, 0, i1)
        if len(a) < RETEST_MIN:
            out[nm] = {"pair": nm, "testable": False, "why": f"only {len(a)} days with both prices in the build period",
                       "qualified": False}
            continue
        eg = C.engle_granger(a, b, maxlag=MAXLAG_BUILD)
        jo = C.johansen_trace(a, b)
        hl = eg["half_life"]
        q = eg["p"] < EG_P and jo["rank_95"] >= 1 and hl is not None and HL_MIN <= hl <= HL_MAX
        out[nm] = {"pair": nm, "testable": True, "days": len(a), "from": days[next(t for t in range(i1 + 1) if D["logp"][y][t] is not None and D["logp"][x][t] is not None)],
                   "eg_stat": eg["stat"], "eg_p": eg["p"], "eg_crit_5": eg["crit"]["5%"], "beta": eg["beta"],
                   "half_life": hl, "johansen_trace_r0": jo["trace"][0], "johansen_crit_95": jo["crit_trace"]["r=0"]["95%"],
                   "johansen_rank_95": jo["rank_95"], "qualified": q}
    return out


def quarter_ends(days: List[str]) -> List[int]:
    return [i for i in range(len(days) - 1) if days[i][:7] != days[i + 1][:7] and days[i][5:7] in ("03", "06", "09", "12")]


def retest(D: dict, pairs: List[tuple]) -> Dict[str, List[dict]]:
    """{pair: [{"i", "date", "p", "n"}]} at every quarter end with at least RETEST_MIN days of both prices."""
    days = D["days"]
    qe = quarter_ends(days)
    out = {}
    for y, x, *_ in pairs:
        nm = f"{y}/{x}"
        rows = []
        for i in qe:
            a, b = _both(D, y, x, max(0, i - RETEST_WINDOW + 1), i)
            if len(a) < RETEST_MIN:
                continue
            eg = C.engle_granger(a, b, maxlag=MAXLAG_RETEST)
            rows.append({"i": i, "date": days[i], "p": eg["p"], "n": len(a), "beta": eg["beta"], "half_life": eg["half_life"]})
        out[nm] = rows
    return out


def active_paths(D: dict, pairs: List[tuple], tests: Dict[str, List[dict]], rule: str,
                 qualified: Dict[str, dict] = None) -> Dict[str, List[bool]]:
    n = len(D["days"])
    out = {}
    for y, x, *_ in pairs:
        nm = f"{y}/{x}"
        flag = [False] * n
        if rule == "build" and not (qualified or {}).get(nm, {}).get("qualified"):
            out[nm] = flag
            continue
        state = False
        rows = {r["i"]: r for r in tests.get(nm, [])}
        for i in range(n):
            r = rows.get(i)
            if r is not None:
                if state and r["p"] >= RETIRE_P:
                    state = False
                elif not state and r["p"] < ADMIT_P:
                    state = True
            flag[i] = state
        out[nm] = flag
    return out


def retirements(tests: Dict[str, List[dict]]) -> Dict[str, dict]:
    """How often each pair was admitted and retired by the re-test schedule (the same hysteresis as active_paths)."""
    out = {}
    for nm, rows in tests.items():
        state, adm, ret, on = False, 0, 0, 0
        for r in rows:
            if state and r["p"] >= RETIRE_P:
                state, ret = False, ret + 1
            elif not state and r["p"] < ADMIT_P:
                state, adm = True, adm + 1
            on += state
        out[nm] = {"tests": len(rows), "admitted": adm, "retired": ret, "quarters_active": on}
    return out
