"""The critic: an automated post-mortem for a strategy that lost money, and one patch as a new version.

1. The losing trades. A trade is a holding episode (backtest.episodes): the day a symbol was bought to the day it was
   sold, and its price return. Only trades that ENDED by the end of the validation years (tools.evidence.bar.VAL_END)
   are studied: the holdout years are never used to find or choose a patch.
2. What they have in common. Each trade gets the entry-time tags below, computed only from closes up to the entry
   day (they could have been known when the trade was opened). For each tag, the trades carrying it are compared with
   the trades that do not: mean return gap, and a one-sided permutation p value (the tagged trades did worse), Holm-
   corrected across all tags. A tag is a failure pattern only if it is on at least MIN_TAGGED trades, its trades did
   at least MIN_GAP worse on average, and its Holm p is at most MAX_HOLM_P. These numbers are fixed here, before any
   run, and are not changed after seeing results.
3. One patch. The pattern with the smallest Holm p becomes a filter: the strategy may not hold a symbol at a
   rebalance while that symbol carries the tag. The patched strategy is a new version (v2, v3 ... up to MAX_VERSION)
   of the same family; the old version stays in memory. No pattern, no patch: the post-mortem says so.
4. The patched version goes through the whole pipeline again (pipeline.run_idea), as a new protocol in the same trial
   family, so it is one more trial for the deflated Sharpe ratio. Whether it survived is written back.

The paper accounts' own losing trades are studied by tools/autopsy (PLAYBOOK section 28); its failure log is part of
the experiment memory, so both kinds of post-mortem are in one place.
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional

from tools.evidence import bar
from tools.evidence import stats as S

from .strategies.base import sma, vol

MAX_VERSION = 4            # v1 and at most three patches; then the family is closed
MIN_TAGGED = 8
MIN_GAP = 0.01             # tagged trades at least 1 percentage point worse on average
MAX_HOLM_P = 0.20          # lenient on purpose: the patch must then survive the full pipeline, deflated by its trial
PERMUTATIONS = 4000
SEED = 20261212


class _Cache:
    def __init__(self):
        self.d: Dict[tuple, list] = {}

    def get(self, col, key, fn):
        k = (id(col), key)
        hit = self.d.get(k)
        if hit is None or hit[0] is not col:
            hit = (col, fn())
            self.d[k] = hit
        return hit[1]


_C = _Cache()


def _sma(col, n):
    return _C.get(col, ("sma", n), lambda: sma(col, n))


def _vol20(col):
    return _C.get(col, ("vol20",), lambda: [vol(col, i, 20) for i in range(len(col))])


def tag_falling_knife(closes, days, i, s) -> bool:
    c, m = closes[s], _sma(closes[s], 200)
    return i >= 20 and None not in (c[i], m[i], m[i - 20]) and c[i] < m[i] and m[i] < m[i - 20]


def tag_below_200d(closes, days, i, s) -> bool:
    c, m = closes[s], _sma(closes[s], 200)
    return c[i] is not None and m[i] is not None and c[i] < m[i]


def tag_high_vol(closes, days, i, s) -> bool:
    v = _vol20(closes[s])
    past = [x for x in v[max(0, i - 252):i] if x is not None]
    return v[i] is not None and len(past) >= 126 and v[i] > sorted(past)[len(past) // 2]


def tag_down_month(closes, days, i, s) -> bool:
    c = closes[s]
    return i >= 21 and c[i] is not None and c[i - 21] is not None and c[i] < c[i - 21]


def tag_stretched(closes, days, i, s) -> bool:
    c, m = closes[s], _sma(closes[s], 50)
    return c[i] is not None and m[i] is not None and c[i] > 1.08 * m[i]


def tag_market_below_200d(closes, days, i, s) -> bool:
    return "SPY" in closes and tag_below_200d(closes, days, i, "SPY")


TAGS = {
    "falling_knife": ("bought a falling knife: the price was below its 200-day average and that average was still sinking",
                      tag_falling_knife),
    "below_200d": ("bought below the 200-day average", tag_below_200d),
    "high_vol": ("bought while the 20-day volatility was above its one-year median", tag_high_vol),
    "down_month": ("bought after a losing month (21-day return below zero)", tag_down_month),
    "stretched": ("bought after a run-up: more than 8% above the 50-day average", tag_stretched),
    "market_below_200d": ("bought while the US market (SPY) was below its 200-day average", tag_market_below_200d),
}
PATCH_TEXT = {
    "falling_knife": "do not hold an ETF while it is below a falling 200-day average",
    "below_200d": "do not hold an ETF while it is below its 200-day average",
    "high_vol": "do not hold an ETF while its 20-day volatility is above its one-year median",
    "down_month": "do not hold an ETF after a losing month",
    "stretched": "do not buy or keep an ETF more than 8% above its 50-day average",
    "market_below_200d": "hold nothing but cash while SPY is below its 200-day average",
}


def filters(patches: List[str]):
    """The filter functions of a version's patches, in order."""
    return [TAGS[p][1] for p in patches]


def _perm_p(tagged: List[float], other: List[float], rng: random.Random) -> float:
    """One-sided: probability that a random split gives a tagged mean at least this much below the rest."""
    obs = sum(other) / len(other) - sum(tagged) / len(tagged)
    pool, k, hits = tagged + other, len(tagged), 0
    for _ in range(PERMUTATIONS):
        rng.shuffle(pool)
        a, b = pool[:k], pool[k:]
        if sum(b) / len(b) - sum(a) / len(a) >= obs - 1e-15:
            hits += 1
    return (hits + 1) / (PERMUTATIONS + 1)


def analyse(trades: List[dict], closes, days, already: List[str]) -> dict:
    """Tag every trade that ended by VAL_END, compare losers' tags with the rest, pick at most one pattern."""
    seen = [t for t in trades if t["exit"] <= bar.VAL_END]
    losers = [t for t in seen if t["return"] < 0]
    rng = random.Random(SEED)
    rows, pvals = [], {}
    for name, (text, fn) in TAGS.items():
        if name in already:
            continue
        tg = [t["return"] for t in seen if fn(closes, days, t["entry_i"], t["symbol"])]
        ot = [t["return"] for t in seen if not fn(closes, days, t["entry_i"], t["symbol"])]
        row = {"tag": name, "meaning": text, "tagged": len(tg), "untagged": len(ot),
               "tagged_mean": sum(tg) / len(tg) if tg else None, "untagged_mean": sum(ot) / len(ot) if ot else None,
               "tagged_loss_rate": sum(1 for x in tg if x < 0) / len(tg) if tg else None,
               "untagged_loss_rate": sum(1 for x in ot if x < 0) / len(ot) if ot else None, "p": None}
        if len(tg) >= MIN_TAGGED and len(ot) >= MIN_TAGGED:
            row["p"] = _perm_p(tg, ot, rng)
            pvals[name] = row["p"]
        rows.append(row)
    adj = S.holm(pvals, alpha=0.05) if pvals else {}
    for r in rows:
        a = adj.get(r["tag"])
        r["holm_p"] = None if a is None else a.get("p_holm")
        r["gap"] = None if r["tagged_mean"] is None or r["untagged_mean"] is None else r["untagged_mean"] - r["tagged_mean"]
        r["qualifies"] = (r["holm_p"] is not None and r["tagged"] >= MIN_TAGGED and (r["gap"] or 0) >= MIN_GAP
                          and r["holm_p"] <= MAX_HOLM_P)
    q = sorted([r for r in rows if r["qualifies"]], key=lambda r: (r["holm_p"], -(r["gap"] or 0)))
    worst = sorted(losers, key=lambda t: t["return"])[:5]
    return {"trades_studied": len(seen), "losing_trades": len(losers),
            "loss_total": sum(t["return"] for t in losers), "worst": worst, "tags": rows,
            "pattern": q[0]["tag"] if q else None, "rule": {"min_tagged": MIN_TAGGED, "min_gap": MIN_GAP,
                                                             "max_holm_p": MAX_HOLM_P, "permutations": PERMUTATIONS, "seed": SEED,
                                                             "trades": f"ended by {bar.VAL_END} (holdout never used)"}}


def regime_breaks(evaluation: dict, regimes4: Optional[dict] = None) -> List[str]:
    """Market regimes in which the strategy LOST money, or fell further than the benchmark while the benchmark fell
    (it failed to protect): the loop's four regimes and the harness's fixed bear windows."""
    out = []
    rows = dict(regimes4 or {})
    for k, v in (((evaluation or {}).get("regimes") or {}).get("windows") or {}).items():
        rows[f"window {k}"] = v
    for label, v in rows.items():
        if not isinstance(v, dict):
            continue
        sr, br = v.get("strategy_return"), v.get("benchmark_return")
        if sr is None:
            continue
        if sr < 0 and (br is None or br >= 0 or sr < br):
            out.append(f"{label}: lost {sr:.1%} (SPY {'-' if br is None else f'{br:.1%}'})")
    return out


def lost_money(evaluation: dict) -> bool:
    """A strategy 'lost money' when a calendar year was negative or it trailed the benchmark over the track."""
    cal = (evaluation or {}).get("calendar_years") or {}
    years = cal.get("years", cal) if isinstance(cal, dict) else {}
    neg = any(isinstance(v, dict) and (v.get("strategy_return") or 0) < 0 for v in years.values()) if isinstance(years, dict) else False
    ex = ((evaluation or {}).get("excess") or {}).get("total_return")
    return bool(neg or (ex is not None and ex < 0) or (evaluation or {}).get("verdict") != "pass")


def postmortem_text(family: str, version: int, an: dict, patch: Optional[str], breaks: List[str], evaluation: dict) -> str:
    """The post-mortem in plain English (what went wrong, the evidence, the patch)."""
    L = [f"### {family}: what went wrong", ""]
    st = (evaluation or {}).get("strategy") or {}
    if st:
        L.append(f"- Over the whole track it returned {st.get('cagr', 0) or 0:.1%} a year with a worst fall of "
                 f"{st.get('worst_fall', 0) or 0:.1%}; the verdict was **{evaluation.get('verdict')}**.")
    avg = an["loss_total"] / an["losing_trades"] if an["losing_trades"] else 0.0
    L.append(f"- {an['losing_trades']} of the {an['trades_studied']} trades that ended by {bar.VAL_END} lost money "
             f"(an average loss of {avg:.1%} each).")
    for t in an["worst"][:3]:
        L.append(f"  - {t['symbol']} bought {t['entry']}, sold {t['exit']}: {t['return']:.1%}")
    if breaks:
        L.append("- Regimes where it lost money (and did worse than SPY or SPY rose): " + "; ".join(breaks[:6]) + ".")
    L += ["", "**The evidence** (trades carrying each entry-time tag against the rest; Holm-corrected permutation test):", "",
          "| tag | trades | mean return | rest | gap | Holm p |", "|---|---|---|---|---|---|"]
    for r in an["tags"]:
        f = lambda x: "-" if x is None else f"{x:.1%}"
        L.append(f"| {r['meaning']} | {r['tagged']} | {f(r['tagged_mean'])} | {f(r['untagged_mean'])} | {f(r['gap'])} | "
                 f"{'-' if r['holm_p'] is None else round(r['holm_p'], 3)} |")
    L.append("")
    if patch:
        L.append(f"**Diagnosis:** the losers share one entry-time trait: {TAGS[patch][0]}. **Patch (v{version + 1}):** "
                 f"{PATCH_TEXT[patch]}. It is tested as a new version through the whole pipeline and counts as one more trial.")
    else:
        L.append("**Diagnosis:** no entry-time trait separates the losing trades from the winners under the fixed rule, "
                 "so no patch is proposed: a filter chosen anyway would be fitted to noise.")
    return "\n".join(L)
