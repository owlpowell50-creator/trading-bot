"""
Compare the main run with extra runs (another seed, a bigger population): python -m evolution.robustness 11 100
Reads state/evolution.json (main) and evolution/runs/<seed>/summary.json; writes state/evolution_robustness.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def row(S, label):
    t, au, ho = S["totals"], S["audit"], S["holdout"] or {}
    cg = au.get("control_group") or {}
    mut = [r["beat_parent"] for r in S["mutations"] if r["children"] >= 30]
    return {"label": label, "seed": S["seed"], "initial": t["initial_population"], "created": t["bots_created"], "alive": t["alive"],
            "dead": t["dead"], "survival": t["survival_rate"], "generations": t["generations"], "trials": au.get("trials"),
            "bh_significant": au.get("bh_significant"), "evaluated": au.get("evaluated_at_freeze"), "dsr_above_95": au.get("dsr_above_95"),
            "max_dsr": au.get("max_dsr_at_freeze"), "candidates": au.get("candidates"), "watch_pre": ho.get("pre_median_cagr"),
            "watch_hold": ho.get("median_cagr"), "sp500_hold": ho.get("sp500_cagr"), "beat_sp500": ho.get("beat_sp500_with_same_costs"),
            "watch_n": ho.get("candidates"), "div_pre_sharpe": (ho.get("diversified10") or {}).get("pre", {}).get("sharpe"),
            "div_hold_sharpe": (ho.get("diversified10") or {}).get("holdout", {}).get("sharpe"), "heritability": S["heritability"],
            "hybrids_beat_parent": S["hybrids_beat_parent"], "mut_beat_min": min(mut) if mut else None, "mut_beat_max": max(mut) if mut else None,
            "persist_pos": sum(p["rank_corr"] > 0 for p in S["persistence"]), "persist_n": len(S["persistence"]),
            "persist_neg": [f"{p['from'][:4]}-{p['to'][:4]}" for p in S["persistence"] if p["rank_corr"] < 0],
            "profitable": S["most_profitable_species"][:3], "resilient": S["most_resilient_species"][:3],
            "random_sig_uncorrected": cg.get("share_significant_uncorrected"), "random_sig_corrected": cg.get("share_bh_significant"), "random_best_dsr": cg.get("best_dsr"),
            "deaths_from_costs": S["graveyard"]["reasons"].get("markets were not the problem: costs and expenses ate it", 0),
            "sim_seconds": S["compute"]["simulation_wall_s"], "peak_gb": S["compute"].get("peak_rss_gb_analysis"),
            "run_peak_gb": S["compute"].get("run_rss_gb"), "bot_days": t["bot_days_simulated"],
            "species": t.get("species_simulated"),
            "version": (f"{t.get('species_simulated')} species, after-tax book (3 Dec 2026)" if "ranking" in S
                        else f"earlier version: {t.get('species_simulated')} species, no taxes, no walk-forward ranking"),
            "picks_pre_tax": (S.get("ranking") or {}).get("pre_tax", {}).get("picks"),
            "picks_after_tax": (S.get("ranking") or {}).get("after_tax", {}).get("picks"),
            "family_sharpe_pre_tax": {r["family"]: round(r["sharpe"], 3) for r in (S.get("ranking") or {}).get("pre_tax", {}).get("rows", [])},
            "family_sharpe_after_tax": {r["family"]: round(r["sharpe"], 3) for r in (S.get("ranking") or {}).get("after_tax", {}).get("rows", [])}}


def main(extra):
    rows = [row(json.loads((ROOT / "state" / "evolution.json").read_text()), "Main run")]
    for s in extra:
        S = json.loads((ROOT / "evolution" / "runs" / str(s) / "summary.json").read_text())
        rows.append(row(S, "Second seed" if S["totals"]["initial_population"] <= 10000 else f"{S['totals']['initial_population']:,} bots"))
    (ROOT / "state" / "evolution_robustness.json").write_text(json.dumps({"runs": rows}, indent=1))
    return rows


if __name__ == "__main__":
    for r in main(sys.argv[1:]):
        print(r["label"], r["created"], r["max_dsr"], r["watch_pre"], r["watch_hold"])
