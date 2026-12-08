"""artifacts.py - checks that can explain an anomaly away before anyone reasons about markets. A data artifact stops
the anomaly (it is not an anomaly of the company); an accounting or corporate event is kept as an alternative
explanation that lowers the candidate's priority and must be ruled out first."""
from __future__ import annotations

from datetime import date

from tools.fb70 import protocol as PR

FINANCIAL_SIC2 = {"60", "61", "62", "63", "64", "65", "67"}
# detectors whose inputs (gross margin, capex, accruals) are not defined the same way for banks, insurers and REITs
NOT_FOR_FINANCIALS = {"A02", "A03", "A04", "A07", "A18", "A08", "A20"}


def months_between(a: str, b: str) -> int:
    da, db = date.fromisoformat(a[:10]), date.fromisoformat(b[:10])
    return (db.year - da.year) * 12 + db.month - da.month


# amendment 1 (7 Dec 2026): data artifacts found among the first run's registered candidates
LABELS_OF = {"A02": ["capex"], "A04": ["capex"], "A06": ["shares_wad"], "A07": ["gross_profit", "cogs"], "A18": ["gross_profit", "cogs"]}
FALLBACK_CAPEX = "PaymentsToAcquireProductiveAssets"     # second concept of FB40's capex list: not always plant and equipment
MARGIN_MAX = 1.0                                           # amendment 2: |net margin| above 100% (revenue tiny against costs)
SHARE_JUMP_MAX = 2.0                                       # +200% in a year: more often a unit or scale error than an issue


def blocking(det: str, x: dict, years_needed: int) -> list:
    """Reasons the detector must not run on this company at all (data, not markets)."""
    out = []
    if x.get("status") != "OK":
        out.append(f"data {x.get('status', 'missing').lower()}: " + "; ".join(x.get("issues") or []))
    elif x.get("comparable_years", 0) < years_needed:
        out.append(f"only {x.get('comparable_years', 0)} comparable fiscal year(s) before the cutoff; {years_needed} needed")
    if det in NOT_FOR_FINANCIALS and (x.get("industry") in FINANCIAL_SIC2):
        out.append("financial company: this measure is not defined the same way for banks, insurers and REITs")
    inp = x.get("inputs") or {}
    for lab in LABELS_OF.get(det, []):
        concepts = {r.get("concept") for k, r in (inp.get(lab) or {}).items() if k <= years_needed and r.get("concept")}
        if len(concepts) > 1:
            out.append(f"concept changed between the compared years ({lab}: {', '.join(sorted(concepts))}): not like for like")
        if lab == "capex" and FALLBACK_CAPEX in concepts:
            out.append(f"capex read from {FALLBACK_CAPEX}: not necessarily property, plant and equipment")
    if det in ("A07", "A18"):                              # amendment 2
        m = x.get("metrics") or {}
        nm = [v for v in (m.get("net_margin") or []) if v is not None]
        gm = [v for v in (m.get("gross_margin") or [])[:3 if det == "A18" else 2] if v is not None]
        if any(abs(v) > MARGIN_MAX for v in nm) or any(v < -MARGIN_MAX for v in gm):
            out.append("revenue too small against costs: margins beyond +/-100% are not comparable from year to year")
    if det == "A06":
        g = (x.get("metrics") or {}).get("diluted_shares_growth")
        if g is not None and (g > SHARE_JUMP_MAX or g < -0.75):
            out.append(f"implausible share change ({g:+.0%}): a unit or scale mismatch between the two reports is likelier "
                       "than an issuance (verify in the 10-K)")
    return out


def alternatives(det: str, x: dict, cutoff: str) -> list:
    """Checkable alternative explanations (recorded facts only)."""
    m, v = x.get("metrics") or {}, x.get("values") or {}
    out = []
    ag = m.get("assets_growth")
    if ag is not None and ag > 0.5:
        out.append({"kind": "acquisition or merger", "evidence": f"total assets grew {ag:.0%} in the year",
                    "test": "read the 10-K's business-combination note; compare organic growth"})
    idn = x.get("identity") or {}
    pf = idn.get("period_from")
    if idn.get("kind") == "combined" and pf and pf != "0000" and months_between(pf, cutoff) <= PR.RECENT_COMBINATION_MONTHS:
        out.append({"kind": "recent combination (identity changed)", "evidence": f"FB69.1 identity period from {pf[:10]}",
                    "test": "compare with the accounting predecessor's history; years before the closing describe another entity"})
    acq = (x.get("cov") or {}).get("acquisitions_to_prior_revenue")
    if acq is not None and acq >= PR.ACQUIRED_GROWTH_MIN and det in ("A01", "A04", "A07", "A09", "A18", "A06"):
        out.append({"kind": "acquired growth", "evidence": f"cash paid for acquisitions {acq:.0%} of the prior year's revenue "
                    f"(PaymentsToAcquireBusinessesNetOfCashAcquired, FB69.2 coverage)",
                    "test": "organic growth = growth minus the acquired companies' revenue (business-combination note)"})
    rev = (v.get("revenue") or [None, None])
    if len(rev) > 1 and rev[1] is not None and 0 < rev[1] < 50e6:
        out.append({"kind": "small base", "evidence": f"prior-year revenue {rev[1] / 1e6:.1f} million USD",
                    "test": "growth rates from a small base are noisy; check the absolute change"})
    ni = (v.get("net_income") or [None])[0]
    if det in ("A17",) and ni is not None and ni < 0:
        out.append({"kind": "loss-making", "evidence": "negative net income", "test": "earnings yield is not a valuation here"})
    sfc = m.get("split_factor_change")
    if det == "A06" and sfc and abs(sfc - 1) > 0.01:
        out.append({"kind": "stock split between the two dates", "evidence": f"split factor changed {sfc:.3f}x (already adjusted)",
                    "test": "check the split ratio against the company's 8-K"})
    return out
