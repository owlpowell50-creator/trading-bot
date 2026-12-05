"""
signal.py - the explainable signal engine of the Technical Market Analyst (Financial Brain 45.0). Rules `ta-signal@1`.

Outputs exactly one of:
  BUY CANDIDATE                          not held; weekly and daily trends bullish; a trigger (a breakout above a resistance
                                         zone, or a pullback that held a support zone / the rising 50-day average); momentum
                                         family not bearish; not overextended; reward-to-risk to a real level >= 2 after costs
  HOLD / MAINTAIN EXISTING POSITION      only for a position a bot holds (or one the request declares as hypothetical)
  SELL / REDUCE CANDIDATE                held, and either both trends are bearish or a completed close broke the primary
                                         support zone with the daily trend bearish (technical invalidation)
  NO TRADE / INSUFFICIENT EVIDENCE       everything else, including any bearish view on a stock nobody holds (short paper
                                         orders are not allowed) and any stale or short price history

Daily and weekly bars cannot validate an intraday entry: these signals are for swing and longer research; the day trader
keeps its own intraday rules. Nothing here sizes beyond the existing limits or sends an order.
The evidence "strength" counts families, not indicators, and is NOT a probability.
"""
from __future__ import annotations

from ..opportunity import gate as GT
from ..opportunity.setups import up, down

VERSION = "ta-signal@1"
BUY, HOLD, SELL, NOTRADE = "BUY CANDIDATE", "HOLD / MAINTAIN EXISTING POSITION", "SELL / REDUCE CANDIDATE", "NO TRADE / INSUFFICIENT EVIDENCE"
EXPIRY, HOLD_MAX = 5, 30
MIN_DAILY, MIN_WEEKLY = 260, 60


def alignment(w, d):
    if "insufficient" in (w, d):
        return "insufficient data"
    if w == "neutral" or d == "neutral":
        return f"mixed or inconclusive (weekly {w}, daily {d})"
    return f"weekly {w} / daily {d}"


def evidence(W, D, regime, triggered=None):
    """Families: weekly trend, daily trend, momentum (one vote), volume, location vs levels, volatility, market regime."""
    fam = []

    def add(name, stance, why):
        fam.append({"family": name, "stance": stance, "why": why})
    add("weekly trend", W["trend"]["view"], f"{W['trend'].get('reference_ma')}: close {W['close']} vs {W['trend'].get('ma')}, slope {W['trend'].get('ma_slope_pct')}%; {W['trend']['structure'].get('label')}")
    add("daily trend", D["trend"]["view"], f"{D['trend'].get('reference_ma')}: close {D['close']} vs {D['trend'].get('ma')}, slope {D['trend'].get('ma_slope_pct')}%; {D['trend']['structure'].get('label')}")
    m = D["momentum"]
    dv = m.get("divergence")
    mv = m["family_vote"]
    add("momentum (RSI + MACD + ROC, one vote)", mv, "; ".join(f"{r['indicator']} {r['value']} {r['change'] or ''}" for r in m["rows"])
        + (f"; {dv['type']} divergence: {dv['detail']}" if dv else ""))
    add("volume", m["volume"]["reading"], f"up-day share {m['volume']['up_day_volume_share20']}, 20/50-day volume {m['volume']['trend']}, "
        f"relative volume {m['volume']['relative_volume_last']}")
    close, atr = D["close"], D["momentum"]["volatility"]["atr"] or 0
    res = (D["resistance"] + W["resistance"])
    near_res = [z for z in res if z["low"] - close <= 1.0 * atr]
    sup = D["support"]
    loc = "neutral"
    why = "no zone within 1 ATR"
    if triggered == "breakout":
        loc, why = "bullish", "closed above a resistance zone (breakout)"
    elif near_res:
        loc, why = "bearish", f"resistance zone {near_res[0]['low']}-{near_res[0]['high']} ({near_res[0]['timeframe']}) within 1 ATR overhead"
    elif sup and close - sup[0]["high"] <= 1.0 * atr:
        loc, why = "bullish", f"just above support zone {sup[0]['low']}-{sup[0]['high']}"
    add("location vs support / resistance", loc, why)
    pct = m["volatility"]["atr_pct_percentile"]
    add("volatility", "bearish" if pct is not None and pct > 0.8 else "neutral",
        f"ATR {m['volatility']['atr_pct']} of price, percentile {pct} of the last year (high volatility counts against new longs)")
    rt = (regime or {}).get("trend")
    add("market regime (S&P 500, method R1)", "bullish" if rt == "up" else ("bearish" if rt == "down" else "neutral"),
        f"S&P 500 trend {rt}, volatility {(regime or {}).get('volatility')}" if rt else "regime not classified")
    bull = sum(f["stance"] == "bullish" for f in fam)
    bear = sum(f["stance"] == "bearish" for f in fam)
    net = bull - bear
    label = "strong" if abs(net) >= 4 else ("moderate" if abs(net) >= 2 else "weak")
    return {"families": fam, "bullish": bull, "bearish": bear, "net": net,
            "strength": f"{label} {'bullish' if net > 0 else 'bearish' if net < 0 else 'balanced'} evidence ({bull} bullish, {bear} bearish of {len(fam)} families)",
            "note": "families, not indicators, are counted; the two trend families are related (same price series, different horizons). "
                    "Strength is not a probability."}


def _trigger(D):
    pk, i = D["_pk"], D["_i"]
    atr = pk["atr14"][i]
    zs = D["zones"]
    for z in zs:                                          # breakout: a zone that was resistance, closed above in the last 3 bars
        if z["highs"] >= 1 and z["high"] < pk["c"][i]:
            crossed = [j for j in range(max(1, i - 2), i + 1) if pk["c"][j] > z["high"] and pk["c"][j - 1] <= z["high"]]
            if crossed:
                return {"type": "breakout", "zone": z, "bar": pk["dates"][crossed[-1]], "rvol": pk["rvol20"][crossed[-1]]}
    sup = D["support"][0] if D["support"] else None
    s50 = pk["sma50"][i]
    for j in range(max(0, i - 4), i + 1):                 # pullback: touched support (zone or rising 50-day) and closed back above
        if sup and pk["l"][j] <= sup["high"] and pk["c"][i] > sup["high"]:
            return {"type": "pullback", "zone": sup, "bar": pk["dates"][j], "rvol": None}
        if s50 and D["trend"].get("ma_slope_pct", 0) and D["trend"]["ma_slope_pct"] > 0 and pk["l"][j] <= s50 + 0.25 * atr and pk["c"][i] > s50:
            return {"type": "pullback", "zone": {"low": round(s50 - 0.25 * atr, 4), "high": round(s50 + 0.25 * atr, 4), "timeframe": "daily",
                                                 "method": "the rising 50-day average +- 0.25 ATR", "tests": 1}, "bar": pk["dates"][j], "rvol": None}
    return None


def levels(D, W, trig, cfg, equity):
    pk, i = D["_pk"], D["_i"]
    atr = pk["atr14"][i]
    entry = up(max(pk["h"][i], pk["h"][i - 1]) + 0.05 * atr)
    z = trig["zone"]
    stop = down(z["low"] - 0.25 * atr)
    R = entry - stop
    res = sorted([x for x in D["zones"] + W["zones"] if x["low"] > entry + 0.25 * R], key=lambda x: x["low"])
    if res:
        t1 = {"price": down(res[0]["low"]), "method": f"the lower edge of the nearest {res[0]['timeframe']} resistance zone above the entry "
                                                     f"({res[0]['low']}-{res[0]['high']}, {res[0]['tests']} test(s))"}
        t2 = ({"price": down(res[1]["low"]), "method": f"the next {res[1]['timeframe']} resistance zone ({res[1]['low']}-{res[1]['high']})"} if len(res) > 1 else None)
    else:
        height = z["high"] - z["low"] if trig["type"] == "breakout" else (max(pk["h"][i - 19:i + 1]) - min(pk["l"][i - 19:i + 1]))
        height = max(height, 2 * atr)
        t1 = {"price": down(entry + height), "method": f"measured move: no resistance zone above (at or near highs); the "
                                                       f"{'breakout zone' if trig['type'] == 'breakout' else '20-session range'} height {height:.2f} added to the entry"}
        t2 = {"price": down(entry + 2 * height), "method": "two measured moves"}
    setup = {"symbol": D.get("symbol", "?"), "setup_type": "ta_" + trig["type"], "rule_version": VERSION, "label": "technical " + trig["type"],
             "horizon": "swing", "direction": "long", "as_of": pk["dates"][i], "reference_price": pk["c"][i],
             "entry": {"type": "buy-stop", "price": entry, "condition": f"buy if price trades above {entry:.2f} (2-session high + 0.05 ATR) within {EXPIRY} sessions"},
             "stop": {"price": stop, "method": f"0.25 ATR below the {z['timeframe']} zone {z['low']}-{z['high']} that the {trig['type']} relies on"},
             "target1": t1, "target2": t2, "expiry": {"sessions": EXPIRY, "rule": f"cancel if not triggered within {EXPIRY} sessions after {pk['dates'][i]}"},
             "hold_sessions": HOLD_MAX, "invalidation": [f"a completed daily close below {stop:.2f}", "the weekly trend turns bearish"],
             "conditions": {"trigger": True}, "evidence": [], "signal_strength": 0.5}
    cb = GT.cost_bp(setup, cfg)
    cost = entry * cb / 1e4
    rr = (t1["price"] - entry) / R if R > 0 else None
    net = (t1["price"] - entry - cost) / (R + cost) if R > 0 else None
    return {"setup": setup, "risk_atr": round(R / atr, 2) if atr else None, "reward_risk": round(rr, 3) if rr else None,
            "reward_risk_after_costs": round(net, 3) if net else None, "cost_bp_round_trip": cb,
            "sizing": GT.size(setup, cfg, equity), "holding_period": f"until target 1 or the stop, at most {HOLD_MAX} sessions"}


def decide(sym, W, D, ctx, cfg):
    """ctx: held (bool), hypothetical (bool), fresh (dict), regime (dict), equity, routing (dict). Returns the signal with every step."""
    steps = []
    held = ctx.get("held") or ctx.get("hypothetical")
    D["symbol"] = sym
    if not ctx["fresh"]["ok"]:
        steps.append(f"1. Data: {ctx['fresh']['detail']} -> stale data: no signal")
        return {"assessment": NOTRADE, "steps": steps, "reason": "stale data", "levels": None}
    if D["bars"] < MIN_DAILY or W["bars"] < MIN_WEEKLY:
        steps.append(f"1. Data: {D['bars']} daily and {W['bars']} complete weekly bars (need {MIN_DAILY} and {MIN_WEEKLY}) -> no exact levels")
        return {"assessment": NOTRADE, "steps": steps, "reason": "insufficient price history", "levels": None}
    steps.append(f"1. Data: fresh ({ctx['fresh']['detail']}); {D['bars']} daily and {W['bars']} complete weekly bars")
    w, d = W["trend"]["view"], D["trend"]["view"]
    al = alignment(w, d)
    steps.append(f"2. Weekly trend (broader direction): {w}. 3. Daily trend (timing): {d}. Alignment: {al}")
    trig = _trigger(D)
    ev = evidence(W, D, ctx.get("regime"), trig["type"] if trig else None)
    steps.append(f"4. Evidence by family: {ev['strength']}")
    mom = D["momentum"]["family_vote"]
    ext = D["moving_averages"]["overextended"]
    sup = D["support"][0] if D["support"] else None
    pk, i = D["_pk"], D["_i"]
    atr = pk["atr14"][i]
    if held:
        broke = sup is not None and pk["c"][i] < sup["low"] - 0.25 * atr
        prim = (D["support"][0] if D["support"] else None)
        if prim:
            inval = f"{prim['low'] - 0.25 * atr:.2f} (0.25 ATR below the primary support zone {prim['low']}-{prim['high']})"
        else:                                             # no zone below (e.g. at all-time highs): the 60-session low instead
            lo60 = min(pk["l"][max(0, i - 59):i + 1])
            inval = f"{lo60 - 0.25 * atr:.2f} (0.25 ATR below the 60-session low {lo60:.2f}; no support zone below)"
        if (w == "bearish" and d == "bearish") or (broke and d == "bearish"):
            steps.append("5. Position held: " + ("both trends bearish" if w == d == "bearish" else "a completed close broke the primary support zone with the daily trend bearish")
                         + " -> SELL / REDUCE CANDIDATE")
            return {"assessment": SELL, "steps": steps, "evidence": ev, "alignment": al, "invalidation": inval, "levels": None,
                    "reason": "technical invalidation" if broke else "bearish alignment"}
        steps.append(f"5. Position held, no sell condition (sell needs both trends bearish, or a support break with the daily trend bearish) -> HOLD; "
                     f"invalidation: a completed close below {inval}")
        return {"assessment": HOLD, "steps": steps, "evidence": ev, "alignment": al, "invalidation": inval, "levels": None, "reason": "no sell condition"}
    why = []
    if w != "bullish" and not ctx.get("ignore_weekly"):      # ignore_weekly: research only (the timeframe-agreement test)
        why.append(f"weekly trend is {w} (a buy needs the broader trend bullish)")
    if d != "bullish":
        why.append(f"daily trend is {d}")
    if not trig:
        why.append("no trigger: neither a breakout above a resistance zone in the last 3 sessions nor a pullback that held support")
    if mom == "bearish":
        why.append("momentum family bearish")
    if ext:
        why.append(f"overextended ({D['moving_averages']['extension_atr']} ATR from the 50-day average)")
    if w == "bearish" and d == "bearish" and not ctx.get("ignore_weekly"):
        why.append("bearish alignment: short candidates are not permitted, so no trade")
    lv = None
    if not why:
        lv = levels(D, W, trig, cfg, ctx.get("equity") or cfg["equity_fallback"])
        lo, hi = 0.5, 3.5
        if lv["risk_atr"] is None or not lo <= lv["risk_atr"] <= hi:
            why.append(f"stop distance {lv['risk_atr']} ATR outside {lo}-{hi}: levels not defensible")
        elif (lv["reward_risk_after_costs"] or 0) < cfg["min_rr"]:
            why.append(f"reward-to-risk {lv['reward_risk_after_costs']} after costs to target 1 is below {cfg['min_rr']}")
        elif lv["sizing"]["qty"] < 1:
            why.append("size rounds to zero within the risk limits")
    if why:
        steps.append("5. Not held: " + "; ".join(why) + " -> NO TRADE")
        return {"assessment": NOTRADE, "steps": steps, "evidence": ev, "alignment": al, "trigger": trig, "levels": lv if lv and why else None,
                "reason": why[0], "all_reasons": why}
    steps.append(f"5. Not held: both trends bullish, {trig['type']} trigger ({trig['zone']['low']}-{trig['zone']['high']}, bar {trig['bar']}), momentum {mom}, "
                 f"reward-to-risk {lv['reward_risk_after_costs']} after costs -> BUY CANDIDATE (research only; uncertain outcome probability)")
    return {"assessment": BUY, "steps": steps, "evidence": ev, "alignment": al, "trigger": trig, "levels": lv, "reason": "all conditions met"}
