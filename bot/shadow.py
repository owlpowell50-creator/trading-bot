"""
shadow.py - experimental (shadow) strategies: decisions are computed and journaled, no order is sent (FB 40.0).

Long-term: the shadow strategy's month-end target weights are applied to the daily closes of the same proxy series
the long-term bot already uses (bot/data.py: US, INTL, BONDS, LONGBONDS, REIT, GOLD, COMMOD, CASH), rebalanced only
when a new signal arrives, with 5 bp charged on each rebalance's turnover. The result is a simulated NAV in
state/shadow_long_term.json - labelled as a simulation from closing prices, never as broker fills.

Day trading: shadow entries are logged by the bots themselves (orb_log "shadow-enter", skill_log "shadow": true) and
replayed on 5-minute bars by the learning job (bot/learn/forecast.py replay_side).
"""
from __future__ import annotations

import json

from .data import ROOT

FILE_LT = ROOT / "state" / "shadow_long_term.json"
COST = 0.0005


def load(path=None) -> dict:
    p = path or FILE_LT
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {}


def update_long_term(s, target: dict | None, sig_date: str, strategy: str = "core@v1", path=None) -> dict:
    """Advance the shadow NAV to the newest close in `s`, then adopt `target` if it belongs to a new signal.
    Idempotent: running twice on the same data changes nothing."""
    p = path or FILE_LT
    st = load(p) or {"strategy": strategy, "label": "simulated from daily closes of the proxy series; no orders, no fills",
                     "nav": [], "weights": None, "signal": None, "rebalances": []}
    dates = s.dates
    if st["nav"]:
        last = st["nav"][-1][0]
        nav = st["nav"][-1][1]
        w = st["weights"] or {}
        i0 = dates.index(last) if last in dates else None
        if i0 is not None:
            for i in range(i0 + 1, len(dates)):
                r = 0.0
                for a, x in w.items():
                    lv = s.levels.get(a)
                    if lv and lv[i] and lv[i - 1]:
                        r += x * (lv[i] / lv[i - 1] - 1)
                nav *= 1 + r
                st["nav"].append([dates[i], round(nav, 6)])
    else:
        st["nav"].append([dates[-1], 1.0])
        st["start"] = dates[-1]
    if target is not None and sig_date != st.get("signal"):
        w_old = st.get("weights") or {}
        turn = sum(abs(target.get(a, 0.0) - w_old.get(a, 0.0)) for a in set(target) | set(w_old)) if w_old else 1.0
        nav = st["nav"][-1][1] * (1 - COST * turn)
        st["nav"][-1][1] = round(nav, 6)
        st["weights"] = {a: round(float(x), 6) for a, x in target.items() if x > 1e-9}
        st["signal"] = sig_date
        st["rebalances"].append({"signal": sig_date, "applied_after": st["nav"][-1][0], "weights": st["weights"],
                                 "turnover": round(turn, 4)})
    st["nav"] = st["nav"][-800:]
    p.write_text(json.dumps(st, indent=1))
    return st


def summary(path=None) -> dict:
    st = load(path)
    if not st.get("nav"):
        return {"started": None}
    nav = [x[1] for x in st["nav"]]
    peak, dd = nav[0], 0.0
    for v in nav:
        peak = max(peak, v)
        dd = min(dd, v / peak - 1)
    return {"strategy": st.get("strategy"), "started": st.get("start"), "as_of": st["nav"][-1][0], "return": round(nav[-1] / nav[0] - 1, 4),
            "worst_fall": round(dd, 4), "days": len(nav) - 1, "weights": st.get("weights"), "label": st.get("label")}
