"""
history.py - historical base rates for the swing rules of the Trading Opportunity Analyst (Financial Brain 41.0).

Replays each swing rule on every completed daily bar of the universe from 2016, through the SAME risk gate (fresh,
identified, liquidity, levels, costs, reward-to-risk after costs) and the SAME outcome rules as live setups (ledger.evaluate:
daily bars after the signal only; same-bar ambiguity is AMBIGUOUS, never a win or a loss). No look-ahead: indicator series
are causal (tests check it) and outcomes use only later bars.

What it is NOT: a validated edge. The universe is TODAY's S&P 500 (survivorship bias: companies that left the index are
missing), earnings dates are not checked historically, and every window has now been looked at. The protocol and the
"historically supported" bar are written to the record before the replay runs (kind 'protocol', id OPP-HISTORY-PROTOCOL-1).
A supported rule still needs the owner's adoption through the hypothesis ledger and prospective evidence before any bot
could trade it.
"""
from __future__ import annotations

import json
import math
import random
from datetime import datetime, timezone

from ..data import ROOT
from . import gate as GT
from . import indicators as I
from . import ledger as LG
from . import setups as SU

PROTOCOL_ID = "OPP-HISTORY-PROTOCOL-1"
OUT = ROOT / "state" / "opportunity" / "base_rates.json"
VAL = ROOT / "state" / "opportunity" / "validation.json"
PROTOCOL = {
    "rules": ["trend_pullback@1", "compression_breakout@1", "oversold_uptrend@1"],
    "universe": "the S&P 500 list in state/opportunity/universes/sp500.json (current members: survivorship-biased)",
    "window": ["2016-01-01", "2026-11-30"],
    "data": "Alpaca daily bars, SIP, adjusted for splits and dividends",
    "gate": "bot.opportunity.gate.review with fresh/identified assumed true, earnings unknown, equity $100,000; a signal counts only if "
            "the gate does not reject it (min reward-to-risk 2.0 after costs, 20 bp round trip)",
    "outcome": "bot.opportunity.ledger.evaluate on the daily bars after the signal; AMBIGUOUS and EXPIRED reported separately",
    "statistics": "per rule: signals, triggered, outcome shares, mean net R per triggered trade with a 95% interval from a bootstrap "
                  "over calendar months; the same in 2016-2022 and 2023-2026 (the last ~30%); and at double costs",
    "supported_if": "at least 200 triggered trades AND the 95% interval of mean net R above 0 AND mean net R above 0 in 2023-2026 AND "
                    "mean net R above 0 at double costs",
    "meaning": "historically supported is NOT validated: survivorship bias, one look at every window, no owner adoption",
}


def register(L, when=None):
    rec, added = L.append("protocol", PROTOCOL_ID, PROTOCOL, "bot/opportunity history (written before the replay)", recorded_at=when)
    return rec, added


def replay(daily: dict, cfg: dict, start="2016-01-01", end="2026-11-30", log=print):
    rows = {r.split("@")[0]: [] for r in PROTOCOL["rules"]}
    for n, (sym, bars) in enumerate(sorted(daily.items())):
        if len(bars) < 260 or I.check_bars(bars):
            continue
        pk = I.daily_pack(bars)
        for i in range(230, len(bars) - 1):
            d = bars[i]["d"]
            if d < start or d > end:
                continue
            for name, fn in SU.SWING_RULES.items():
                s = fn(sym, pk, i)
                if not s:
                    continue
                atr = pk["atr14"][i]
                ctx = {"fresh": {"ok": True, "detail": "history"}, "asset": {"id": "history", "symbol": sym, "status": "active", "tradable": True,
                       "exchange": "history", "shortable": False, "easy_to_borrow": False}, "cik": None, "data_problems": [],
                       "dvol20": pk["dvol20"][i], "avgvol20": pk["avgvol20"][i], "atr": atr,
                       "earnings": {"known": False, "why": "not checked in the replay"}, "events": {"events": [], "complete": True},
                       "validation": {"validated": False}, "routing": {"allowed": False}, "held": set(), "equity": 100000.0}
                g = GT.review(s, ctx, cfg)
                if g["status"] == GT.REJECTED:
                    continue
                o = LG.evaluate(s, bars[i + 1:i + 2 + s["expiry"]["sessions"] + s["hold_sessions"]], g["cost_bp_round_trip"])
                rows[name].append({"d": d, "sym": sym, "status": o["status"], "net_r": o.get("net_r"), "cost_r": o.get("cost_r")})
        if n % 100 == 0:
            log(f"  {n} symbols replayed")
    return rows


def _boot(rs, months, reps=2000, seed=5):
    by = {}
    for r, m in zip(rs, months):
        by.setdefault(m, []).append(r)
    keys = list(by)
    rng = random.Random(seed)
    means = []
    for _ in range(reps):
        pick = [x for _ in keys for x in by[keys[rng.randrange(len(keys))]]]
        means.append(sum(pick) / len(pick))
    means.sort()
    return means[int(0.025 * reps)], means[int(0.975 * reps)]


def summarize(rows):
    out = {}
    for name, rs in rows.items():
        trig = [r for r in rs if r["net_r"] is not None]
        res = {"signals_passing_gate": len(rs), "triggered_with_result": len(trig),
               "outcomes": {k: sum(1 for r in rs if r["status"] == k) for k in sorted({r["status"] for r in rs})}}
        if trig:
            nr = [r["net_r"] for r in trig]
            res["mean_net_r"] = round(sum(nr) / len(nr), 4)
            lo, hi = _boot(nr, [r["d"][:7] for r in trig]) if len(trig) >= 20 else (None, None)
            res["ci95_mean_net_r"] = [round(lo, 4), round(hi, 4)] if lo is not None else None
            late = [r["net_r"] for r in trig if r["d"] >= "2023-01-01"]
            early = [r["net_r"] for r in trig if r["d"] < "2023-01-01"]
            res["mean_net_r_2016_2022"] = round(sum(early) / len(early), 4) if early else None
            res["mean_net_r_2023_2026"] = round(sum(late) / len(late), 4) if late else None
            dbl = [r["net_r"] - (r["cost_r"] or 0) for r in trig]
            res["mean_net_r_double_costs"] = round(sum(dbl) / len(dbl), 4)
            t1 = sum(1 for r in rs if r["status"].startswith("TARGET 1"))
            st = sum(1 for r in rs if r["status"].startswith("STOPPED"))
            res["t1_first_share_of_t1_or_stop"] = round(t1 / (t1 + st), 4) if t1 + st else None
            res["supported"] = bool(len(trig) >= 200 and lo is not None and lo > 0 and (res["mean_net_r_2023_2026"] or -1) > 0
                                    and res["mean_net_r_double_costs"] > 0)
        else:
            res["supported"] = False
        out[name] = res
    return out


def write(summary, meta):
    doc = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "protocol": PROTOCOL_ID, **meta, "rules": summary,
           "caveat": PROTOCOL["meaning"]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1))
    val = json.loads(VAL.read_text()) if VAL.exists() else {}
    for name, s in summary.items():
        key = f"{name}@1"
        v = val.get(key, {})
        br = {"window": "2016-2026 (current S&P 500)", "triggered": s["triggered_with_result"],
              "t1_first_rate": s.get("t1_first_share_of_t1_or_stop") or 0.0, "avg_net_r": s.get("mean_net_r") or 0.0,
              "note": "survivorship-biased replay, not a calibrated forecast"}
        v.update(base_rate=br, historical_score=1.0 if s["supported"] else (0.3 if (s.get("mean_net_r") or 0) > 0 else 0.0),
                 supported=s["supported"])
        val[key] = v
    VAL.write_text(json.dumps(val, indent=1))
    return doc
