"""
gate.py - the independent risk gate of the Trading Opportunity Analyst (Financial Brain 41.0).

Every candidate setup passes through the same checks, recomputed here from the raw levels (not trusted from setups.py).
A check is PASS, FAIL or WARN with a reason. Outcomes:

  REJECTED              any check FAILS: the setup is recorded with its reasons and goes no further
  CANDIDATE             all hard checks pass, but the rule has no validated edge (or routing is closed): a research
                        candidate with UNCERTAIN outcome probability; never sent to a bot as an order
  QUALIFIED FOR PAPER   all checks pass AND the rule is validated (an owner-adopted hypothesis) AND the target bot's
                        configuration runs paper orders for it. Even then this module only marks it: the bots' own code,
                        kill switch and strategy configuration decide whether anything is traded.

Staying in cash is always an allowed answer: zero qualifying setups is a normal result.
"""
from __future__ import annotations

import math

from .setups import reward_risk, DAY

PASS, FAIL, WARN = "PASS", "FAIL", "WARN"
REJECTED, CANDIDATE, QUALIFIED = "REJECTED", "CANDIDATE", "QUALIFIED FOR PAPER"


def _chk(name, status, detail, hard=True):
    return {"check": name, "status": status, "detail": detail, "hard": hard}


def cost_bp(setup, cfg):
    """Assumed round-trip cost in basis points (spread + commission + slippage). Day: the research desk's 2 bp ETFs /
    4 bp stocks (tools.daytrade_kernels.COST_RT); swing and long: 2 x cost_bps from 02 - Risk Limits (10 bp a side)."""
    if setup["horizon"] == DAY:
        return 2.0 if setup["symbol"] in cfg.get("etfs", ()) else 4.0
    return 2.0 * float(cfg.get("cost_bps_per_side", 10.0))


def size(setup, cfg, equity):
    """Shares for the planned risk budget: min(owner's per-trade budget, the kill switch's 1% of equity), capped by the
    largest position allowed for the horizon. Costs are added to the per-share risk."""
    e, s = setup["entry"]["price"], setup["stop"]["price"]
    per = abs(e - s) + e * cost_bp(setup, cfg) / 1e4
    budget = min(float(cfg["risk_budget_usd"]), float(cfg["kill_switch_risk_per_order"]) * equity)
    cap = float(cfg["max_position_fraction"][setup["horizon"]]) * equity
    qty = math.floor(budget / per) if per > 0 else 0
    capped = False
    if qty * e > cap:
        qty, capped = math.floor(cap / e), True
    return {"qty": qty, "risk_usd": round(qty * per, 2), "position_usd": round(qty * e, 2), "budget_usd": round(budget, 2),
            "position_cap_usd": round(cap, 2), "capped_by_position_limit": capped, "equity_basis_usd": round(equity, 2)}


def review(setup, ctx, cfg):
    """ctx: fresh (dict), asset (dict|None), data_problems (list), dvol20, avgvol20, atr, fundamentals, earnings, events,
    validation (dict), routing (dict), held (set of symbols held by the bots), equity. Returns the gate record."""
    checks = []
    d = setup["direction"]
    e, s = setup["entry"]["price"], setup["stop"]["price"]
    t1 = (setup.get("target1") or {}).get("price")
    t2 = (setup.get("target2") or {}).get("price")
    atr = ctx.get("atr")

    # 1 fresh price
    f = ctx.get("fresh") or {}
    checks.append(_chk("price is fresh", PASS if f.get("ok") else FAIL, f.get("detail", "no freshness information")))
    # 2 identity
    a = ctx.get("asset")
    if a is None:
        checks.append(_chk("instrument identified", FAIL, "no matching asset at the broker (Alpaca /v2/assets)"))
    else:
        ok = a.get("symbol") == setup["symbol"] and a.get("status") == "active"
        cik = ctx.get("cik")
        detail = f"Alpaca asset {a.get('id', '?')[:8]}... on {a.get('exchange')}" + (f"; SEC CIK {cik}" if cik else "; no SEC CIK (ETF or foreign filer)")
        checks.append(_chk("instrument identified", PASS if ok else FAIL, detail))
    # 3 eligible
    if a is not None:
        elig = a.get("tradable") and a.get("exchange") not in ("OTC", None) and setup["reference_price"] >= cfg["min_price"]
        why = [] if elig else [x for x, bad in (("not tradable", not a.get("tradable")), ("OTC", a.get("exchange") == "OTC"),
                                                (f"price under ${cfg['min_price']:.0f}", setup["reference_price"] < cfg["min_price"])) if bad]
        if d == "short" and not (a.get("shortable") and a.get("easy_to_borrow")):
            elig, why = False, why + ["not shortable / not easy to borrow"]
        checks.append(_chk("security eligible", PASS if elig else FAIL, "tradable, listed, price above the minimum" if elig else ", ".join(why)))
    # 4 liquidity
    dv, av = ctx.get("dvol20"), ctx.get("avgvol20")
    need = cfg["min_dollar_volume"][setup["horizon"]]
    if dv is None:
        checks.append(_chk("liquidity sufficient", FAIL, "no 20-day dollar volume"))
    else:
        checks.append(_chk("liquidity sufficient", PASS if dv >= need else FAIL, f"20-day average traded value ${dv / 1e6:,.0f}M (minimum ${need / 1e6:,.0f}M)"))
    # 5 levels valid
    probs = []
    for name, v in (("entry", e), ("stop", s), ("target 1", t1)):
        if v is None or not math.isfinite(v) or v <= 0:
            probs.append(f"{name} missing or not positive")
    if not probs:
        sgn = 1 if d == "long" else -1
        if (e - s) * sgn <= 0:
            probs.append("stop is not on the losing side of the entry")
        if (t1 - e) * sgn <= 0:
            probs.append("target 1 is not on the winning side of the entry")
        if t2 is not None and (t2 - t1) * sgn <= 0:
            probs.append("target 2 is not beyond target 1")
        if atr:
            rk = abs(e - s) / atr
            lo, hi = cfg["risk_atr_band"][setup["horizon"]]
            if not lo <= rk <= hi:
                probs.append(f"stop distance {rk:.2f} ATR outside {lo}-{hi} ATR")
        if abs(e - s) < 0.001 * e:
            probs.append("stop closer than 0.1% of the price (inside the noise)")
    checks.append(_chk("levels valid", FAIL if probs else PASS, "; ".join(probs) if probs else "stop, entry and targets in order and at a sensible distance"))
    # 6 costs
    cb = cost_bp(setup, cfg)
    cost = e * cb / 1e4
    frac = cost / abs(e - s) if e != s else float("inf")
    checks.append(_chk("transaction costs reasonable", PASS if frac <= cfg["max_cost_fraction_of_risk"] else FAIL,
                       f"assumed {cb:.0f} bp round trip = ${cost:.2f}/share = {frac:.0%} of the planned risk (limit {cfg['max_cost_fraction_of_risk']:.0%})"))
    # 7 reward/risk recomputed
    rr = reward_risk(d, e, s, t1)
    net = None
    if rr is not None:
        net = (abs(t1 - e) - cost) / (abs(e - s) + cost)
    ok = rr is not None and net is not None and net >= cfg["min_rr"]
    checks.append(_chk("reward-to-risk correct and above the threshold", PASS if ok else FAIL,
                       f"gross {rr:.2f}, after costs {net:.2f} to target 1 (minimum {cfg['min_rr']:.2f})" if rr else "inconsistent levels"))
    # 8 strategy validation (soft: decides CANDIDATE vs QUALIFIED)
    v = ctx.get("validation") or {}
    checks.append(_chk("strategy supported by validation", PASS if v.get("validated") else WARN, v.get("detail", "no validation record"), hard=False))
    # 9 scheduled events
    ew = ctx.get("earnings") or {}
    if ew.get("known") and ew.get("overlaps"):
        w = ew["windows"][0]
        st = FAIL if setup["horizon"] != "long" else WARN
        checks.append(_chk("no earnings in the holding window", st, f"possible report window {w['window'][0]} to {w['window'][1]} "
                           f"(quarter ended {w['quarter_end']}; {ew['method']})", hard=st == FAIL))
    elif ew.get("known"):
        checks.append(_chk("no earnings in the holding window", PASS, "no estimated report window in the holding period (estimate)"))
    else:
        checks.append(_chk("no earnings in the holding window", WARN, ew.get("why", "earnings dates unknown"), hard=False))
    ev = ctx.get("events") or {}
    if ev.get("events"):
        checks.append(_chk("scheduled macro events noted", WARN, "; ".join(f"{x['date']} {x['event']}" for x in ev["events"][:4]), hard=False))
    else:
        checks.append(_chk("scheduled macro events noted", PASS if ev.get("complete", True) else WARN,
                           "none in the holding window" if ev.get("complete", True) else "calendar not known that far ahead", hard=False))
    # 10 position limits
    sz = size(setup, cfg, ctx.get("equity") or cfg["equity_fallback"])
    advp = sz["qty"] / av if av else None
    ok = sz["qty"] >= 1 and (advp is None or advp <= cfg["max_adv_fraction"])
    checks.append(_chk("within position limits", PASS if ok else FAIL,
                       f"{sz['qty']} shares, ${sz['position_usd']:,.0f} position, ${sz['risk_usd']:,.0f} at risk (budget ${sz['budget_usd']:,.0f})"
                       + (f"; {advp:.2%} of average daily volume" if advp is not None else "") + ("; capped by the position limit" if sz["capped_by_position_limit"] else "")))
    # 11 overlap with what the bots hold
    held = ctx.get("held") or set()
    checks.append(_chk("no overlap with existing positions", FAIL if setup["symbol"] in held else PASS,
                       "a bot already holds it" if setup["symbol"] in held else "not held by either bot"))
    # 12 data complete
    dp = ctx.get("data_problems") or []
    checks.append(_chk("market data complete", FAIL if dp else PASS, "; ".join(dp[:3]) if dp else "bars complete and consistent"))
    # 13 simulated order allowed (routing, soft)
    ro = ctx.get("routing") or {}
    if d == "short" and not ro.get("short_allowed"):
        ro = dict(ro, allowed=False, detail=(ro.get("detail", "") + "; short paper orders are not allowed by the configuration").strip("; "))
    checks.append(_chk("simulated paper order allowed", PASS if ro.get("allowed") else WARN, ro.get("detail", "routing closed"), hard=False))

    hard_fail = [c for c in checks if c["status"] == FAIL and c["hard"]]
    if hard_fail:
        status = REJECTED
    elif v.get("validated") and ro.get("allowed") and not (d == "short" and not ro.get("short_allowed")):
        status = QUALIFIED
    else:
        status = CANDIDATE
    return {"status": status, "checks": checks, "reasons": [c["check"] + ": " + c["detail"] for c in hard_fail],
            "reward_risk": round(rr, 3) if rr else None, "reward_risk_after_costs": round(net, 3) if net else None,
            "reward_risk_t2": round(reward_risk(d, e, s, t2), 3) if t2 and reward_risk(d, e, s, t2) else None,
            "cost_bp_round_trip": cb, "cost_per_share": round(cost, 4), "sizing": sz,
            "probability": "uncertain: no calibrated success probability exists for this rule" if not v.get("calibrated") else v.get("calibrated")}
