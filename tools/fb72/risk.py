"""
risk.py - the independent risk review and the execution review of every tested FB72 strategy.

The thresholds are fixed in specs.PROTOCOL["risk_veto"] before any result. The review reads only the lab's result
numbers and returns VETO or NO VETO with every failed check; the strategy inventor (ideas, priority, the decision code)
has no parameter that can override it. This is a role separation inside one model (claude-3), not an independent
person or model, and it is labelled so. The paper accounts' real gate stays the FB46 risk officer (bot/cro_gate.py),
which FB72 never calls and never changes.
"""
from __future__ import annotations

from .specs import PROTOCOL

LABEL = "RISK REVIEW (fixed thresholds; role separation inside one model, claude-3)"
KILL_SWITCH = {"daily_loss": 0.02, "drawdown": 0.08, "risk_per_order": 0.01}   # bot/killswitch.py, read-only reference


def review(sid: str, s: dict) -> dict:
    T = PROTOCOL["risk_veto"]
    avoid = s.get("sign_predicted", 1) < 0
    checks = []

    def chk(name, ok, value, limit):
        checks.append({"check": name, "ok": bool(ok), "value": value, "limit": limit})
    dd, ddb = s.get("max_drawdown_net"), s.get("max_drawdown_bench")
    if not avoid:
        chk("max drawdown no worse than 1.25x the universe's", dd is None or ddb is None or dd >= T["max_drawdown_vs_universe"] * ddb,
            dd, None if ddb is None else T["max_drawdown_vs_universe"] * ddb)
        chk("average holdings >= 20 names", (s.get("avg_names") or 0) >= T["min_avg_names"], s.get("avg_names"), T["min_avg_names"])
        chk("average largest sector share <= 40%", s.get("avg_largest_sector_share") is None or s["avg_largest_sector_share"] <= T["max_avg_sector_share"],
            s.get("avg_largest_sector_share"), T["max_avg_sector_share"])
        chk("beta to the universe <= 1.3", s.get("beta_to_universe") is None or s["beta_to_universe"] <= T["max_beta_to_universe"],
            s.get("beta_to_universe"), T["max_beta_to_universe"])
        chk("worst month excess >= -15%", s.get("worst_month_excess") is None or s["worst_month_excess"] >= T["worst_month_excess"],
            s.get("worst_month_excess"), T["worst_month_excess"])
    else:
        chk("an avoid list removes names; it opens no position", True, None, None)
    flags = []
    if dd is not None and dd < -KILL_SWITCH["drawdown"]:
        flags.append(f"its drawdown ({dd:.1%}) would have tripped the paper kill switch's 8% drawdown limit: a long-only stock "
                     "strategy cannot run under the current limits without a separate, owner-approved risk design (not proposed here)")
    veto = any(not c["ok"] for c in checks)
    return {"strategy": sid, "label": LABEL, "verdict": "VETO" if veto else "NO VETO", "checks": checks, "flags": flags,
            "override": "not possible: the inventor's code has no input to this function besides the result numbers"}


def execution(sid: str, s: dict) -> dict:
    ex = s.get("execution_sample") or {}
    uf = s.get("unfilled_entries") or {}
    st = s.get("stress_25bp") or {}
    ne = s.get("net_excess") or {}
    sign = s.get("sign_predicted", 1)
    items = []

    def it(name, ok, value, note=""):
        items.append({"check": name, "ok": bool(ok), "value": value, "note": note})
    it("unfilled entries <= 2%", (uf.get("share") or 0) <= 0.02, uf.get("share"), "no open within three sessions: weight kept in cash")
    it("max participation of a $100,000 account <= 1% of the fill day's volume", (ex.get("max_participation") or 0) <= 0.01,
       ex.get("max_participation"))
    it("BOT 1's level-2 cost per fill <= the lab's 10 bp base", ex.get("mean_cost_bps_per_side") is None or ex["mean_cost_bps_per_side"] <= 10,
       ex.get("mean_cost_bps_per_side"), "if not, the base cost was too low")
    it("the predicted sign survives 25 bp per side", st.get("mean") is not None and st["mean"] * sign > 0, st.get("mean"))
    it("cost drag per month", True, s.get("cost_drag_per_month"), "informational")
    au = s.get("audit_second_path") or {}
    it("second code path agrees (correlation >= 0.8, same sign)", (au.get("corr_monthly_excess") or 0) >= 0.8 and au.get("same_sign", False),
       au.get("corr_monthly_excess"), "month-end closes from FB40's index vs next-open fills: a different timing, so not identical")
    return {"strategy": sid, "label": "EXECUTION REVIEW (daily bars, level 2 at portfolio level; no quotes)",
            "verdict": "CONCERNS" if any(not i["ok"] for i in items) else "NO CONCERNS", "items": items,
            "limits": ["no historical quotes at universe scale: spreads are assumptions", "delisting payouts missing from bars",
                       "daily bars cannot show intraday liquidity at the open"], "mean_net_excess": ne.get("mean")}
