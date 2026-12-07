"""artifacts.py - checks that can explain an anomaly away before anyone reasons about markets. A data artifact stops
the anomaly (it is not an anomaly of the company); an accounting or corporate event is kept as an alternative
explanation that lowers the candidate's priority and must be ruled out first."""
from __future__ import annotations

from datetime import date

from tools.fb70 import protocol as PR

FINANCIAL_SIC2 = {"60", "61", "62", "63", "64", "65", "67"}
# detectors whose inputs (gross margin, capex, accruals) are not defined the same way for banks, insurers and REITs
NOT_FOR_FINANCIALS = {"A02", "A03", "A04", "A07", "A18"}


def months_between(a: str, b: str) -> int:
    da, db = date.fromisoformat(a[:10]), date.fromisoformat(b[:10])
    return (db.year - da.year) * 12 + db.month - da.month


def blocking(det: str, x: dict, years_needed: int) -> list:
    """Reasons the detector must not run on this company at all (data, not markets)."""
    out = []
    if x.get("status") != "OK":
        out.append(f"data {x.get('status', 'missing').lower()}: " + "; ".join(x.get("issues") or []))
    elif x.get("comparable_years", 0) < years_needed:
        out.append(f"only {x.get('comparable_years', 0)} comparable fiscal year(s) before the cutoff; {years_needed} needed")
    if det in NOT_FOR_FINANCIALS and (x.get("industry") in FINANCIAL_SIC2):
        out.append("financial company: this measure is not defined the same way for banks, insurers and REITs")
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
