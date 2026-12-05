"""
setups.py - the explicit trade-setup engine of the Trading Opportunity Analyst (Financial Brain 41.0).

Each rule below is fixed and versioned (`<type>@1`). A rule either finds its pattern on the LAST COMPLETED bar or
returns None. When it fires it states, in prices rounded to cents:
  entry     a conditional trigger (buy-stop above / sell-stop below a level), never "buy now"
  stop      the invalidation level and the method that set it
  targets   T1 and, where defensible, T2, each with its method (a confirmed swing level, the mean, or an R multiple
            when no level exists - the method says which)
  expiry    how many sessions an untriggered signal stays valid; holding period; pre-trigger invalidation rules
The risk gate (gate.py) then checks the numbers independently. Nothing here sizes, ranks or routes a trade.

Horizons use different logic on purpose:
  swing  daily bars, days to weeks: trend pullback, volatility-compression breakout, oversold in an uptrend
  long   daily bars + SEC fundamentals, months: quality company in a rising long-term trend
  day    intraday 5-minute bars of today's session: opening-range breakout above VWAP (the vendored trader-scanner's
         orb_hit and trader-exit's default stop), and the day trader's own ORB pair rule (bot.daytrade_live.plan_pair)
Short candidates exist only where the configuration allows them (swing: allow_short; day: the ORB pair rule, whose
experiment configuration trades both ways). They are research candidates; nothing here places an order.
"""
from __future__ import annotations

import math

from . import indicators as I

SWING, LONG, DAY = "swing", "long", "day"

LABELS = {
    "trend_pullback": "Trend pullback (buy the resumption of an uptrend)",
    "trend_rally_short": "Trend rally short (sell the resumption of a downtrend)",
    "compression_breakout": "Volatility-compression breakout",
    "oversold_uptrend": "Oversold in an uptrend (mean reversion)",
    "quality_trend": "Quality company in a rising long-term trend",
    "orb_vwap": "Opening-range breakout above VWAP",
    "orb_pair": "Day trader's ORB pair rule (SPY and QQQ break together, with the 20-day trend)",
}


def up(x):
    return math.ceil(round(x * 100, 6)) / 100


def down(x):
    return math.floor(round(x * 100, 6)) / 100


def reward_risk(direction, entry, stop, target):
    """Planned reward / planned risk, direction-correct. None when the levels are inconsistent."""
    if None in (entry, stop, target):
        return None
    if direction == "long":
        risk, reward = entry - stop, target - entry
    else:
        risk, reward = stop - entry, entry - target
    return reward / risk if risk > 0 and reward > 0 else None


def _targets(direction, entry, stop, levels, t1_override=None, t1_method=None, t2_override=None, t2_method=None):
    """T1 = the nearest confirmed level beyond the entry, else 2R; T2 = the next level, else 3R if beyond T1."""
    R = abs(entry - stop)
    sgn = 1 if direction == "long" else -1
    beyond = [x for x in levels if (x - entry) * sgn > 0]
    beyond.sort(key=lambda x: (x - entry) * sgn)
    if t1_override is not None:
        t1, m1 = t1_override, t1_method
    elif beyond:
        t1, m1 = beyond[0], "nearest confirmed swing " + ("high above" if sgn > 0 else "low below") + " the entry (252 sessions)"
        beyond = beyond[1:]
    else:
        t1, m1 = entry + sgn * 2 * R, "2R projection: no confirmed swing level beyond the entry within 252 sessions"
    if t2_override is not None and (t2_override - t1) * sgn > 0:
        t2, m2 = t2_override, t2_method
    else:
        nxt = [x for x in beyond if (x - t1) * sgn > 0]
        if nxt:
            t2, m2 = nxt[0], "next confirmed swing level beyond T1"
        elif (entry + sgn * 3 * R - t1) * sgn > 0:
            t2, m2 = entry + sgn * 3 * R, "3R projection"
        else:
            t2, m2 = None, "no defensible second target"
    rnd = down if sgn > 0 else up            # targets rounded toward the entry (conservative)
    return {"price": rnd(t1), "method": m1}, ({"price": rnd(t2), "method": m2} if t2 is not None else None)


def _base(sym, kind, horizon, direction, pk, i, entry, entry_cond, stop, stop_method, t1, t2, expiry, hold, invalid, cond, evidence, strength):
    return {"symbol": sym, "setup_type": kind, "rule_version": f"{kind}@1", "label": LABELS[kind], "horizon": horizon,
            "direction": direction, "as_of": pk["dates"][i], "reference_price": round(pk["c"][i], 4),
            "entry": {"type": "buy-stop" if direction == "long" else "sell-stop", "price": entry, "condition": entry_cond},
            "stop": {"price": stop, "method": stop_method}, "target1": t1, "target2": t2,
            "expiry": {"sessions": expiry, "rule": f"cancel if not triggered within {expiry} session(s) after {pk['dates'][i]}"},
            "hold_sessions": hold, "invalidation": invalid, "conditions": cond, "evidence": evidence,
            "signal_strength": round(max(0.0, min(1.0, strength)), 3)}


def _clip01(x):
    return max(0.0, min(1.0, x))


# ------------------------------------------------------------------------------------------------ swing (daily)
def trend_pullback(sym, pk, i, short=False):
    c, h, l = pk["c"], pk["h"], pk["l"]
    s20, s50, s200, a, r14 = pk["sma20"][i], pk["sma50"][i], pk["sma200"][i], pk["atr14"][i], pk["rsi14"]
    if i < 210 or None in (s20, s50, s200, a, pk["sma50"][i - 10]) or a <= 0:
        return None
    rmin = [x for x in r14[i - 4:i + 1] if x is not None]
    if len(rmin) < 5:
        return None
    if not short:
        cond = {"close above 200-day average": c[i] > s200, "50-day above 200-day": s50 > s200,
                "50-day average rising (vs 10 sessions ago)": s50 > pk["sma50"][i - 10],
                "pullback touched the 20-day average (last 5 lows)": min(l[i - 4:i + 1]) <= s20,
                "RSI 14 dipped to 50 or lower (last 5)": min(rmin) <= 50, "close still above the 50-day": c[i] > s50}
        if not all(cond.values()):
            return None
        lvl = max(h[i], h[i - 1])
        entry = up(lvl + 0.05 * a)
        pull = min(l[i - 4:i + 1])
        stop = down(pull - 0.10 * a)
        lv = I.levels_at(h, l, i, entry)
        t1, t2 = _targets("long", entry, stop, lv["resistance"] + [lv["high_252"]])
        strength = 0.4 * _clip01((c[i] / s200 - 1) / 0.15) + 0.3 * _clip01((50 - min(rmin)) / 20) + 0.3 * _clip01((s50 / pk["sma50"][i - 10] - 1) / 0.03)
        return _base(sym, "trend_pullback", SWING, "long", pk, i, entry, f"buy if price trades above {entry:.2f} (2-session high {lvl:.2f} + 0.05 ATR)",
                     stop, f"below the pullback low {pull:.2f} by 0.10 ATR", t1, t2, 3, 15,
                     ["a close below the 50-day average before entry", "an open more than 1 ATR above the entry (do not chase a gap)"],
                     cond, [f"close {c[i]:.2f} > 200-day {s200:.2f} and 50-day {s50:.2f}", f"RSI 14 low of the last 5 sessions {min(rmin):.1f}",
                            f"ATR 14 {a:.2f} ({a / c[i]:.1%} of price)"], strength)
    cond = {"close below 200-day average": c[i] < s200, "50-day below 200-day": s50 < s200,
            "50-day average falling (vs 10 sessions ago)": s50 < pk["sma50"][i - 10],
            "rally touched the 20-day average (last 5 highs)": max(h[i - 4:i + 1]) >= s20,
            "RSI 14 rose to 50 or higher (last 5)": max(rmin) >= 50, "close still below the 50-day": c[i] < s50}
    if not all(cond.values()):
        return None
    lvl = min(l[i], l[i - 1])
    entry = down(lvl - 0.05 * a)
    rally = max(h[i - 4:i + 1])
    stop = up(rally + 0.10 * a)
    lv = I.levels_at(h, l, i, entry)
    t1, t2 = _targets("short", entry, stop, lv["support"] + [lv["low_252"]])
    strength = 0.4 * _clip01((1 - c[i] / s200) / 0.15) + 0.3 * _clip01((max(rmin) - 50) / 20) + 0.3 * _clip01((1 - s50 / pk["sma50"][i - 10]) / 0.03)
    return _base(sym, "trend_rally_short", SWING, "short", pk, i, entry, f"sell short if price trades below {entry:.2f} (2-session low {lvl:.2f} - 0.05 ATR)",
                 stop, f"above the rally high {rally:.2f} by 0.10 ATR", t1, t2, 3, 15,
                 ["a close above the 50-day average before entry", "an open more than 1 ATR below the entry"], cond,
                 [f"close {c[i]:.2f} < 200-day {s200:.2f} and 50-day {s50:.2f}", f"RSI 14 high of the last 5 sessions {max(rmin):.1f}"], strength)


def compression_breakout(sym, pk, i):
    c, h, l = pk["c"], pk["h"], pk["l"]
    s50, s200, a, comp = pk["sma50"][i], pk["sma200"][i], pk["atr14"][i], pk["comp"][i]
    if i < 210 or None in (s50, s200, a, comp) or a <= 0:
        return None
    lvl = max(h[i - 54:i + 1])                     # the 55-session high, today included
    base_low = min(l[i - 54:i + 1])
    cond = {"ATR10 / ATR50 at or below 0.80 (range compressed)": comp <= 0.80, "close within 1 ATR of the 55-session high": c[i] >= lvl - a,
            "not broken out yet (close at or below the high)": c[i] <= lvl, "close above the 50-day": c[i] > s50, "close above the 200-day": c[i] > s200}
    if not all(cond.values()):
        return None
    entry = up(lvl + 0.05 * a)
    stop = down(max(min(l[i - 9:i + 1]) - 0.10 * a, entry - 2.5 * a))
    lv = I.levels_at(h, l, i, entry)
    measured = entry + (lvl - base_low)
    t1, t2 = _targets("long", entry, stop, lv["resistance"] + [lv["high_252"]], t2_override=measured,
                      t2_method=f"measured move: the 55-session base height {lvl - base_low:.2f} added to the entry")
    strength = 0.5 * _clip01((0.8 - comp) / 0.3) + 0.5 * _clip01(1 - (lvl - c[i]) / a)
    return _base(sym, "compression_breakout", SWING, "long", pk, i, entry, f"buy if price trades above {entry:.2f} (55-session high {lvl:.2f} + 0.05 ATR)",
                 stop, "the tighter of: below the 10-session low by 0.10 ATR, or 2.5 ATR under the entry", t1, t2, 5, 20,
                 ["a close below the 50-day average before entry", "an open more than 1 ATR above the entry"], cond,
                 [f"ATR10/ATR50 {comp:.2f}", f"close {c[i]:.2f} vs 55-session high {lvl:.2f}", f"base low {base_low:.2f}"], strength)


def oversold_uptrend(sym, pk, i):
    c, h, l = pk["c"], pk["h"], pk["l"]
    s20, s200, a, r2, z = pk["sma20"][i], pk["sma200"][i], pk["atr14"][i], pk["rsi2"][i], pk["z20"][i]
    if i < 230 or None in (s20, s200, a, r2, z, pk["sma200"][i - 20]) or a <= 0:
        return None
    cond = {"close above the 200-day": c[i] > s200, "200-day rising (vs 20 sessions ago)": s200 > pk["sma200"][i - 20],
            "RSI 2 at or below 10, or 2 standard deviations under the 20-day mean": r2 <= 10 or z <= -2.0}
    if not all(cond.values()):
        return None
    entry = up(h[i] + 0.02 * a)
    stop = down(min(l[i - 2:i + 1]) - 0.5 * a)
    hh20 = pk["hh20"][i]
    t1 = {"price": down(s20), "method": "return to the 20-day average (the mean)"}
    t2 = {"price": down(hh20), "method": "the prior 20-session high"} if hh20 and hh20 > s20 else None
    strength = 0.5 * _clip01((10 - r2) / 10) + 0.5 * _clip01((-z - 1.5) / 1.5)
    return _base(sym, "oversold_uptrend", SWING, "long", pk, i, entry, f"buy if price trades above {entry:.2f} (today's high {h[i]:.2f} + 0.02 ATR: a reversal confirmation)",
                 stop, "the 3-session low minus 0.5 ATR", t1, t2, 2, 10, ["a close below the 200-day average before entry"], cond,
                 [f"RSI 2 {r2:.1f}", f"z-score vs 20-day {z:.2f}", f"20-day average {s20:.2f} is the first target"], strength)


SWING_RULES = {"trend_pullback": trend_pullback, "compression_breakout": compression_breakout, "oversold_uptrend": oversold_uptrend}


def swing_setups(sym, pk, i, allow_short=False, rules=None):
    out = []
    for name, fn in SWING_RULES.items():
        if rules and name not in rules:
            continue
        s = fn(sym, pk, i)
        if s:
            out.append(s)
    if allow_short and (not rules or "trend_rally_short" in rules):
        s = trend_pullback(sym, pk, i, short=True)
        if s:
            out.append(s)
    return out


# ------------------------------------------------------------------------------------------------ long (daily + fundamentals)
def quality_trend(sym, pk, i, fund, quality):
    """Months-long thesis: a financially healthy company (SEC 10-K data) in a rising long-term trend, bought on strength."""
    c, h, l = pk["c"], pk["h"], pk["l"]
    s50, s200, a = pk["sma50"][i], pk["sma200"][i], pk["atr14"][i]
    if i < 230 or None in (s50, s200, a, pk["sma200"][i - 20]) or a <= 0:
        return None
    q = (quality or {}).get("score")
    cond = {"fundamentals available and current": bool(fund and fund.get("available") and not fund.get("stale")),
            "quality checks passed: at least 60% of at least 4 known (financial companies are not scored)": q is not None and q >= 0.6 and quality.get("known", 0) >= 4,
            "close above the 200-day": c[i] > s200, "200-day rising (vs 20 sessions ago)": s200 > pk["sma200"][i - 20],
            "50-day above the 200-day": s50 > s200}
    if not all(cond.values()):
        return None
    lvl = max(h[i - 9:i + 1])
    entry = up(lvl + 0.05 * a)
    stop = down(s200 - 1.0 * a)
    lv = I.levels_at(h, l, i, entry)
    R = entry - stop
    hi = lv["high_252"]
    t1o = hi if hi > entry + R else None
    t1, t2 = _targets("long", entry, stop, [], t1_override=t1o if t1o else entry + 2 * R,
                      t1_method="the 252-session high (prior peak)" if t1o else "2R projection: the prior peak is less than 1R above the entry",
                      t2_override=entry + 3 * R, t2_method="3R projection")
    strength = 0.6 * q + 0.4 * _clip01((c[i] / s200 - 1) / 0.2)
    return _base(sym, "quality_trend", LONG, "long", pk, i, entry, f"buy if price trades above {entry:.2f} (10-session high {lvl:.2f} + 0.05 ATR)",
                 stop, f"thesis invalidation: 1 ATR below the 200-day average ({s200:.2f})", t1, t2, 10, 126,
                 ["a close below the 200-day average before entry", "the next 10-K shows falling revenue or negative free cash flow"],
                 cond, [f"quality score {q:.0%} of {quality.get('known')} known checks", f"close {c[i]:.2f} vs 200-day {s200:.2f}"], strength)


# ------------------------------------------------------------------------------------------------ day (intraday 5-minute bars)
def orb_vwap(sym, bars, scan, now_hm, avg_daily_volume=None, no_entries_after="10:45"):
    """Today's completed 5-minute bars (oldest first; each with 'start' (naive New York datetime), 'hm', o/h/l/c/v).
    Uses the vendored trader-scanner's orb_hit (first close above the 15-minute range high) and trader-exit's default
    stop (the range midpoint). Long only, like the pack. Fresh only: the breakout bar must be the newest completed bar."""
    if len(bars) < 4 or bars[0]["hm"] != "09:30" or now_hm > no_entries_after:
        return None
    hit = scan.orb_hit([{"start": b["start"], "c": b["c"], "h": b["h"], "l": b["l"], "v": b["v"]} for b in bars], 3)
    if not hit or hit["bar_index"] != len(bars) - 1:
        return None
    vw = I.vwap(bars)
    b = bars[-1]
    cum_v = sum(x["v"] for x in bars)
    frac = len(bars) / 78.0
    rvol = cum_v / (avg_daily_volume * frac) if avg_daily_volume else None
    cond = {"first close above the 15-minute range high (trader-scanner orb_hit)": True, "breakout bar is the newest completed bar": True,
            "close above session VWAP": b["c"] > vw[-1], "time-of-day relative volume at least 1.5 (IEX bars vs 20-day SIP average, approximate)": rvol is not None and rvol >= 1.5}
    if not all(cond.values()):
        return None
    entry = up(b["h"] + 0.01)
    stop = down((hit["or_high"] + hit["or_low"]) / 2)
    R = entry - stop
    t1 = {"price": down(entry + 2 * R), "method": "2R (the skill pack's target)"}
    t2 = {"price": down(entry + 3 * R), "method": "3R"}
    return {"symbol": sym, "setup_type": "orb_vwap", "rule_version": "orb_vwap@1", "label": LABELS["orb_vwap"], "horizon": DAY,
            "direction": "long", "as_of": f"{b['start'].date().isoformat()} {b['hm']}", "reference_price": round(b["c"], 4),
            "entry": {"type": "buy-stop", "price": entry, "condition": f"buy if price trades above {entry:.2f} (breakout bar high + 1 cent)"},
            "stop": {"price": stop, "method": f"opening-range midpoint ({hit['or_low']:.2f}-{hit['or_high']:.2f}), trader-exit's default"},
            "target1": t1, "target2": t2, "expiry": {"sessions": 0, "rule": f"cancel if not triggered within 3 bars (15 minutes) or after {no_entries_after}"},
            "hold_sessions": 0, "flat_by": "15:55", "invalidation": ["a 5-minute close back below VWAP before entry", "a close back inside the opening range"],
            "conditions": cond, "evidence": [f"breakout at {hit['at']} New York", f"VWAP {vw[-1]:.2f}", f"relative volume {rvol:.2f}" if rvol else "relative volume unknown"],
            "signal_strength": round(_clip01(((rvol or 1) - 1) / 2) * 0.6 + 0.4 * _clip01((b["c"] - hit["or_high"]) / max(R, 1e-9)), 3)}


def orb_pair(bars_by_sym, sma20, equity, today):
    """The day trader's own ORB pair rule (bot.daytrade_live.plan_pair), unchanged, wrapped as candidate setups.
    The bot is in its no-trade policy from 7 Dec 2026, so these are shadow research candidates only."""
    from ..daytrade_live import plan_pair, SYMBOLS
    out = []
    for s in SYMBOLS:
        p = plan_pair(bars_by_sym, s, equity, sma=sma20)
        if not p or "side" not in p:
            continue
        direction = "long" if p["side"] == "buy" else "short"
        out.append({"symbol": s, "setup_type": "orb_pair", "rule_version": "orb-pair@v1", "label": LABELS["orb_pair"], "horizon": DAY,
                    "direction": direction, "as_of": f"{today} {p['bar']}", "reference_price": p["ref"],
                    "entry": {"type": "market at the confirming bar's close (the bot's rule)", "price": round(p["ref"], 2),
                              "condition": f"both SPY and QQQ closed {'above' if direction == 'long' else 'below'} their 09:30-09:45 range; confirmed {p['confirmed']}"},
                    "stop": {"price": p["stop"], "method": "far side of the opening range (the bot's rule)"},
                    "target1": {"price": p["target"], "method": "3x the opening-range height from the entry (the bot's rule)"}, "target2": None,
                    "expiry": {"sessions": 0, "rule": "only at the confirming bar"}, "hold_sessions": 0, "flat_by": "15:55",
                    "invalidation": ["price back inside the opening range"], "conditions": {"bot rule plan_pair returned a trade": True},
                    "evidence": [f"range {p['lo']:.2f}-{p['hi']:.2f}", f"20-day average {sma20.get(s):.2f}" if sma20.get(s) else ""],
                    "signal_strength": 0.5, "bot_plan": {k: p.get(k) for k in ("side", "qty", "risk", "stop", "target")}})
    return out
