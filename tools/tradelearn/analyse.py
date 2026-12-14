"""The weekly analysis of wins and losses. Research only.

For one ISO week (and, because a week holds few trades, for everything since the first record), per class (paper,
shadow, counterfactual, never mixed) and per bot:

  * what winning trades had in common and what losing trades had in common: every entry-time feature value, its share
    among winners and among losers, and the mean result of trades with it against trades without it (permutation
    test of the difference, Holm correction across every test of the run);
  * rule breaks: the trades that did not follow their own rules (from the reviews, the entry checks, the per-order
    risk limit and the day trader's flat-by-15:55 rule) and what they cost;
  * slippage problems: measured fills against the research cost model (tools.costs.ASSUMED_BP round trip);
  * regime effects: the mean result in each regime the trades were opened in;
  * outcome-only features (how the trade ended, how long it was held) are reported apart: they were not known at entry,
    so no rule may be built on them.

The thresholds below were written before the first run and do not change with the data. A group under MIN_GROUP
trades gets no verdict (PLAYBOOK section 12, [[A small sample cannot tell skill from luck]]).
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from statistics import mean, median
from typing import Dict, List, Optional, Tuple

MIN_GROUP = 20        # trades with the feature AND trades without it, before any verdict (PLAYBOOK section 12)
MIN_TEST = 5          # below this on either side no test is run at all
ALPHA = 0.05          # Holm-adjusted, for a proposal
WATCH_P = 0.10        # raw p for the watch list (shown, never acted on)
PERMUTATIONS = 4000
SEED = 20261214


def iso_week(d: str) -> str:
    y, w, _ = date.fromisoformat(d).isocalendar()
    return f"{y}-W{w:02d}"


def week_bounds(week: str) -> Tuple[str, str]:
    y, w = week.split("-W")
    mon = date.fromisocalendar(int(y), int(w), 1)
    return mon.isoformat(), (mon + timedelta(days=6)).isoformat()


def last_full_week(today: Optional[date] = None) -> str:
    """The latest trading week whose Friday has passed (a Saturday or Sunday run: this week; a weekday run: last week)."""
    today = today or date.today()
    back = 0 if today.isoweekday() >= 6 else 7
    return iso_week((today - timedelta(days=back)).isoformat())


def _val(t: dict) -> Optional[float]:
    v = (t.get("outcome") or {}).get("value")
    return None if v is None else float(v)


def summary(ts: List[dict]) -> dict:
    vals = [v for v in (_val(t) for t in ts) if v is not None]
    pnl = [t["outcome"].get("pnl_usd") for t in ts if (t.get("outcome") or {}).get("pnl_usd") is not None]
    return {"trades": len(ts), "wins": sum(1 for v in vals if v > 0), "losses": sum(1 for v in vals if v < 0),
            "win_rate": round(sum(1 for v in vals if v > 0) / len(vals), 3) if vals else None,
            "mean": round(mean(vals), 3) if vals else None, "total_pnl_usd": round(sum(pnl), 2) if pnl else None,
            "metric": ts[0]["outcome"]["metric"] if ts else None}


def _perm_p(a: List[float], b: List[float], rng: random.Random) -> float:
    """Two-sided permutation p of the difference in means."""
    obs = abs(mean(a) - mean(b))
    pool, k, hits = a + b, len(a), 0
    for _ in range(PERMUTATIONS):
        rng.shuffle(pool)
        if abs(mean(pool[:k]) - mean(pool[k:])) >= obs - 1e-12:
            hits += 1
    return (hits + 1) / (PERMUTATIONS + 1)


def _groups(ts: List[dict]) -> Dict[Tuple[str, str], List[dict]]:
    g: Dict[Tuple[str, str], List[dict]] = {}
    for t in ts:
        g.setdefault((t["class"], t["bot"]), []).append(t)
    return g


def features_table(ts: List[dict], key: str = "features") -> List[dict]:
    """Every feature value: share among winners and losers, mean with and without it."""
    vals = {(k, v) for t in ts for k, v in (t.get(key) or {}).items()}
    wins = [t for t in ts if (_val(t) or 0) > 0]
    losses = [t for t in ts if (_val(t) or 0) < 0]
    rows = []
    for k, v in sorted(vals, key=lambda x: (str(x[0]), str(x[1]))):
        has = [t for t in ts if (t.get(key) or {}).get(k) == v and _val(t) is not None]
        rest = [t for t in ts if (t.get(key) or {}).get(k) != v and _val(t) is not None]
        rows.append({"feature": k, "value": v, "n": len(has), "n_rest": len(rest),
                     "share_of_wins": round(sum(1 for t in wins if (t.get(key) or {}).get(k) == v) / len(wins), 3) if wins else None,
                     "share_of_losses": round(sum(1 for t in losses if (t.get(key) or {}).get(k) == v) / len(losses), 3) if losses else None,
                     "mean": round(mean(_val(t) for t in has), 3) if has else None,
                     "mean_rest": round(mean(_val(t) for t in rest), 3) if rest else None,
                     "win_rate": round(sum(1 for t in has if _val(t) > 0) / len(has), 3) if has else None})
    return rows


def test_features(rows: List[dict], ts: List[dict], label: str, rng: random.Random) -> List[dict]:
    """Permutation p for each entry-time feature value with at least MIN_TEST trades on both sides."""
    out = []
    for r in rows:
        if r["n"] < MIN_TEST or r["n_rest"] < MIN_TEST:
            continue
        a = [_val(t) for t in ts if (t.get("features") or {}).get(r["feature"]) == r["value"] and _val(t) is not None]
        b = [_val(t) for t in ts if (t.get("features") or {}).get(r["feature"]) != r["value"] and _val(t) is not None]
        out.append(dict(r, test=f"{label} | {r['feature']} = {r['value']}", p=round(_perm_p(a, b, rng), 4)))
    return out


def common_traits(rows: List[dict], side: str, top: int = 6) -> List[dict]:
    """Feature values most over-represented among winners (side='wins') or losers (side='losses')."""
    a, b = ("share_of_wins", "share_of_losses") if side == "wins" else ("share_of_losses", "share_of_wins")
    xs = [dict(r, gap=round((r[a] or 0) - (r[b] or 0), 3)) for r in rows if r[a] is not None and r[b] is not None]
    xs = [x for x in xs if x[a] >= 0.5 and x["gap"] > 0]
    return sorted(xs, key=lambda x: (-x["gap"], -x[a]))[:top]


def rule_breaks(ts: List[dict]) -> dict:
    br = [t for t in ts if (t.get("rules") or {}).get("rule_breaks")]
    ok = [t for t in ts if not (t.get("rules") or {}).get("rule_breaks")]
    kinds: Dict[str, int] = {}
    for t in br:
        for b in t["rules"]["rule_breaks"]:
            k = b.split(":")[0]
            kinds[k] = kinds.get(k, 0) + 1
    vb = [v for v in (_val(t) for t in br) if v is not None]
    vo = [v for v in (_val(t) for t in ok) if v is not None]
    return {"trades_with_breaks": len(br), "trades": len(ts), "by_kind": dict(sorted(kinds.items(), key=lambda x: -x[1])),
            "mean_with_breaks": round(mean(vb), 3) if vb else None, "mean_without": round(mean(vo), 3) if vo else None,
            "cost_of_breaks_usd": round(sum(t["outcome"].get("pnl_usd") or 0 for t in br), 2) if br else 0.0,
            "list": [{"trade": t["trade"], "breaks": t["rules"]["rule_breaks"], "result": _val(t)} for t in br]}


def slippage(ts: List[dict]) -> dict:
    s = [t for t in ts if t.get("slippage")]
    if not s:
        return {"measured": 0, "note": "no measured fills (shadow and replayed trades have none; long-term fills store no reference price)"}
    model = s[0]["slippage"]["model_round_trip_bp"]
    rt = [t["slippage"]["round_trip_bp"] for t in s]
    by: Dict[str, List[float]] = {}
    for t in s:
        by.setdefault(t["strategy"], []).append(t["slippage"]["round_trip_bp"])
    worst = sorted(s, key=lambda t: -t["slippage"]["round_trip_bp"])[:5]
    return {"measured": len(s), "model_round_trip_bp": model, "median_round_trip_bp": round(median(rt), 2),
            "mean_round_trip_bp": round(mean(rt), 2), "above_model": sum(1 for x in rt if x > model),
            "above_2x_model": sum(1 for x in rt if x > 2 * model),
            "mean_cost_r": round(mean(t["slippage"]["cost_r"] for t in s if t["slippage"].get("cost_r") is not None), 3)
            if any(t["slippage"].get("cost_r") is not None for t in s) else None,
            "by_strategy": {k: {"n": len(v), "median_bp": round(median(v), 2)} for k, v in sorted(by.items())},
            "worst": [{"trade": t["trade"], "round_trip_bp": t["slippage"]["round_trip_bp"], "cost_r": t["slippage"].get("cost_r")}
                      for t in worst],
            "problem": median(rt) > model}


def regime_effects(ts: List[dict]) -> List[dict]:
    rows = []
    parts = sorted({k for t in ts for k in ((t.get("regime") or {}).get("parts") or {})})
    for p in parts:
        for v in sorted({(t["regime"].get("parts") or {}).get(p) for t in ts} - {None}):
            g = [_val(t) for t in ts if (t["regime"].get("parts") or {}).get(p) == v and _val(t) is not None]
            if g:
                rows.append({"part": p, "value": v, "n": len(g), "mean": round(mean(g), 3),
                             "win_rate": round(sum(1 for x in g if x > 0) / len(g), 3),
                             "verdict": "no verdict (under 20 trades)" if len(g) < MIN_GROUP else "enough trades to compare"})
    return rows


def analyse(trades: List[dict], week: str) -> dict:
    """The week's analysis. Pattern tests use every trade closed up to the end of the week."""
    from tools.evidence import stats as ST
    lo, hi = week_bounds(week)
    upto = [t for t in trades if (t["exit"].get("date") or t["day"]) <= hi]
    this = [t for t in upto if lo <= (t["exit"].get("date") or t["day"]) <= hi]
    rng = random.Random(SEED)
    groups = {}
    tests = []
    for (klass, bot), ts in sorted(_groups(upto).items()):
        label = f"{klass} {bot}"
        rows = features_table(ts)
        tested = test_features(rows, ts, label, rng)
        tests += tested
        groups[label] = {"class": klass, "bot": bot, "summary": summary(ts),
                         "week": summary([t for t in this if t["class"] == klass and t["bot"] == bot]),
                         "winners_had": common_traits(rows, "wins"), "losers_had": common_traits(rows, "losses"),
                         "features": rows, "tested": len(tested), "rule_breaks": rule_breaks(ts),
                         "slippage": slippage(ts), "regimes": regime_effects(ts),
                         "after_entry": features_table(ts, "after_entry")}
    adj = ST.holm({t["test"]: t["p"] for t in tests}, ALPHA) if tests else {}
    for t in tests:
        t["p_holm"] = adj[t["test"]]["p_holm"]
        enough = t["n"] >= MIN_GROUP and t["n_rest"] >= MIN_GROUP
        worse = t["mean"] < t["mean_rest"] and t["mean"] < 0
        t["verdict"] = ("candidate for a proposal" if enough and worse and adj[t["test"]]["reject"] else
                        "no verdict (under 20 trades on one side)" if not enough else
                        "not significant after Holm" if not adj[t["test"]]["reject"] else "significant but not a losing group")
    candidates = [t for t in tests if t["verdict"] == "candidate for a proposal"]
    watch = [t for t in tests if t not in candidates and t["p"] < WATCH_P and t["mean"] < t["mean_rest"]]
    return {"week": week, "from": lo, "to": hi, "trades_this_week": len(this),
            "this_week": {f"{c} {b}": summary([t for t in this if t["class"] == c and t["bot"] == b])
                          for c, b in sorted({(t["class"], t["bot"]) for t in this})},
            "trades_to_date": len(upto), "groups": groups, "tests": tests, "tests_run": len(tests),
            "candidates": candidates, "watch": sorted(watch, key=lambda t: t["p"]),
            "rules": {"MIN_GROUP": MIN_GROUP, "MIN_TEST": MIN_TEST, "ALPHA": ALPHA, "WATCH_P": WATCH_P,
                      "PERMUTATIONS": PERMUTATIONS, "SEED": SEED}}
