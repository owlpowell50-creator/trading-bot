"""
Calibration (FB71.1): are FB71's probabilities worth their numbers? Three measurements, never mixed:

1. Stated beforehand, resolved now: every probability written into a registered challenge (challenge.py) or causal link
   (causal.py) before the code that tested it existed, scored against the outcome (Brier score, against a constant 0.5).
   FB71 v1 stated no probabilities (only LOW / MODERATE / HIGH labels), so its tests cannot be scored.
2. Out of time: probabilities fitted on fiscal years 2011-2016 (quintile frequencies) predict outcomes of fiscal years
   2018-2023 that the fit never saw; Brier score and reliability against the training base rate. The mechanisms were chosen
   on the full sample (T3, T8), so this measures the calibration of the probabilities, not the discovery of the idea.
3. Forward journal: predictions about filings not yet made, each with a probability, a rule and a due date. They resolve
   when the panel is rebuilt after the filings; until then they are PENDING and count for nothing.

    python -m tools.fb71 calibration
"""
from __future__ import annotations

import json
from pathlib import Path
from statistics import median

from . import evidence as E

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb71" / "calibration.json"


def brier(pairs):
    return sum((p - o) ** 2 for p, o in pairs) / len(pairs) if pairs else None


def reliability(pairs, bins=((0, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01))):
    out = []
    for lo, hi in bins:
        b = [(p, o) for p, o in pairs if lo <= p < hi]
        if b:
            out.append({"bin": f"{lo:.2f}-{min(hi, 1):.2f}", "n": len(b), "mean_p": round(sum(p for p, _ in b) / len(b), 3), "observed": round(sum(o for _, o in b) / len(b), 3)})
    return out


def stated(reg) -> dict:
    pairs, rows = [], []
    for e in reg.of_type("TEST_RESULT"):
        d = e["data"]
        if d.get("kind") == "challenge":
            o = 1 if d["verdict"] == "SURVIVES" else 0
            pairs.append((d["p_survive"], o))
            rows.append({"id": e["key"], "p": d["p_survive"], "outcome": o, "what": "conclusion survives the challenge"})
        elif d.get("kind") == "review" and d["verdict"] in ("HOLDS", "DOES NOT HOLD"):
            o = 1 if d["verdict"] == "HOLDS" else 0
            pairs.append((d["p"], o))
            rows.append({"id": e["key"], "p": d["p"], "outcome": o, "what": "review check of BOT 3's FB72 packages holds"})
        elif d.get("kind") == "causal chain":
            for lid, x in d["result"].items():
                if x.get("p_supported") is not None and x["verdict"] in ("SUPPORTED", "WEAK", "CONTRADICTED"):
                    o = 1 if x["verdict"] == "SUPPORTED" else 0
                    pairs.append((x["p_supported"], o))
                    rows.append({"id": lid, "p": x["p_supported"], "outcome": o, "what": "link measured as SUPPORTED"})
    b = brier(pairs)
    return {"n": len(pairs), "brier": round(b, 4) if b is not None else None, "brier_constant_half": 0.25 if pairs else None,
            "mean_p": round(sum(p for p, _ in pairs) / len(pairs), 3) if pairs else None, "hit_rate": round(sum(o for _, o in pairs) / len(pairs), 3) if pairs else None,
            "reliability": reliability(pairs), "rows": rows,
            "note": f"a small set: with {len(pairs)} outcomes one surprise moves the score; it shows the direction (over- or under-confidence), not a settled calibration"}


def _company_years():
    rows = []
    for c in E.companies():
        if not E.nonfinancial(c):
            continue
        es = E.ends(c)
        for i, e in enumerate(es[:-1]):
            n = es[i + 1]
            if e < "2011-01-01" or E.prior_end(c, n) != e:
                continue
            a, ni, ocf, ni1, a1 = E.val(c, e, "assets"), E.val(c, e, "net_income"), E.val(c, e, "ocf"), E.val(c, n, "net_income"), E.val(c, n, "assets")
            if not a or a < 1e9 or ni is None or ocf is None or ni1 is None or not a1:
                continue
            rows.append({"ticker": c["ticker"], "year": int(e[:4]), "acc": (ni - ocf) / a, "roa": ni / a, "dni": (ni1 - ni) / a, "roa_next": ni1 / a1})
    return rows


def _quintile_model(train, key, outcome):
    xs = sorted(r[key] for r in train)
    cuts = [xs[int(len(xs) * k / 5)] for k in range(1, 5)]
    q = lambda v: sum(1 for c in cuts if v >= c)  # noqa: E731
    freq = {}
    for k in range(5):
        b = [outcome(r) for r in train if q(r[key]) == k]
        freq[k] = sum(b) / len(b)
    return cuts, q, freq


def out_of_time() -> dict:
    rows = _company_years()
    train = [r for r in rows if 2011 <= r["year"] <= 2016]
    test = [r for r in rows if 2018 <= r["year"] <= 2023]
    out = {}
    for name, key, outcome in (("accruals -> next-year earnings fall", "acc", lambda r: 1 if r["dni"] < 0 else 0),
                               ("return on assets -> next-year return on assets lower", "roa", lambda r: 1 if r["roa_next"] < r["roa"] else 0)):
        cuts, q, freq = _quintile_model(train, key, outcome)
        base = sum(outcome(r) for r in train) / len(train)
        pm = [(freq[q(r[key])], outcome(r)) for r in test]
        pb = [(base, outcome(r)) for r in test]
        bm, bb = brier(pm), brier(pb)
        out[name] = {"train_years": "2011-2016", "test_years": "2018-2023", "n_train": len(train), "n_test": len(test),
                     "quintile_probabilities": {k: round(v, 3) for k, v in freq.items()}, "quintile_cuts": [round(x, 5) for x in cuts], "training_base_rate": round(base, 3),
                     "test_outcome_rate": round(sum(o for _, o in pm) / len(pm), 3), "brier_model": round(bm, 4), "brier_base_rate": round(bb, 4),
                     "skill_vs_base_rate": round(1 - bm / bb, 4), "reliability": reliability(pm, ((0, 0.45), (0.45, 0.5), (0.5, 0.55), (0.55, 0.6), (0.6, 1.01)))}
    return out


def forward(reg) -> list:
    """Forward predictions registered now; resolved only by filings made after today."""
    rows = _company_years()
    train = [r for r in rows if r["year"] <= 2023]
    cuts, q, freq = _quintile_model(train, "acc", lambda r: 1 if r["dni"] < 0 else 0)
    preds = []
    for tk, why in (("SOLV", "FD-70 D70-0028 (KEEP): high accruals"), ("EW", "FD-70 D70-0025 (KEEP): cash ahead of earnings")):
        c = E.company(tk)
        if not c:
            continue
        e = E.latest_end(c)
        a, ni, ocf = E.val(c, e, "assets"), E.val(c, e, "net_income"), E.val(c, e, "ocf")
        if not (a and ni is not None and ocf is not None):
            continue
        acc = (ni - ocf) / a
        p = freq[q(acc)]
        preds.append({"id": f"P71-{tk}-{e[:4]}", "claim": f"{tk}'s net income / assets falls in the fiscal year after {e} ({why}; accruals {acc:+.3f}, quintile {q(acc) + 1})",
                      "p": round(p, 3), "rule": "resolved from the first-filed 10-K for the next fiscal year: (NI_next - NI) / assets < 0", "due": "after the next 10-K (about 2027)",
                      "basis": "quintile frequency fitted on fiscal years 2011-2023"})
    yrs = sorted({r["year"] for r in rows})
    neg = 0
    tot = 0
    for y in yrs:
        b = sorted((r for r in rows if r["year"] == y), key=lambda r: r["acc"])
        k = len(b) // 5
        if k >= 20:
            tot += 1
            neg += median(r["dni"] for r in b[-k:]) < median(r["dni"] for r in b[:k])
    preds.append({"id": "P71-T3-FY2025", "claim": "among S&P 500 non-financial companies, the top accrual quintile of fiscal 2025 has a lower median next-year change in net income / assets than the bottom quintile",
                  "p": round((neg + 1) / (tot + 2), 3), "rule": "T3's computation on fiscal 2025 -> 2026 first-filed values", "due": "after fiscal-2026 10-Ks (about April 2027)",
                  "basis": f"the spread was negative in {neg} of {tot} fiscal years (Laplace-smoothed)"})
    have = {e["key"] for e in reg.of_type("PREDICTION")}
    for p in preds:
        if p["id"] not in have:
            reg.append("PREDICTION", p["id"], {**p, "status": "PENDING"})
    return [e["data"] for e in reg.of_type("PREDICTION")]


def revise(reg, pid: str, new_id: str, p: float, why: str) -> None:
    """A revised forecast is a NEW prediction that names the one it revises; the original keeps its probability and is scored too."""
    old = next((e["data"] for e in reg.of_type("PREDICTION") if e["key"] == pid), None)
    if old and new_id not in {e["key"] for e in reg.of_type("PREDICTION")}:
        reg.append("PREDICTION", new_id, {**old, "id": new_id, "p": p, "basis": why, "revises": pid, "status": "PENDING"})


def build(reg=None) -> dict:
    from .registry import Registry
    reg = reg or Registry()
    out = {"stated_beforehand": stated(reg), "out_of_time": out_of_time(), "forward_journal": forward(reg),
           "fb71_v1": "FB71 v1 recorded LOW / MODERATE / HIGH labels, never probabilities before results: not scorable"}
    OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    return {"stated_n": out["stated_beforehand"]["n"], "stated_brier": out["stated_beforehand"]["brier"],
            "out_of_time": {k: {"skill": v["skill_vs_base_rate"], "brier": v["brier_model"]} for k, v in out["out_of_time"].items()},
            "forward_pending": sum(1 for p in out["forward_journal"] if p["status"] == "PENDING")}
