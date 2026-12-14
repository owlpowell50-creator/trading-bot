"""The risk scorecard's measures on the stat arb track (research only; reads state/statarb/daily.json, writes the
"scorecard" block of state/statarb/result.json). Nothing here is re-evaluated or re-registered: it describes the one
walk-forward track the evidence run judged.

The measures come from the risk-scorecard thread's tools/risk/metrics.py (volatility, VaR and CVaR three ways, max
drawdown, beta and alpha against SPY, rolling 126-day beta). Until that module is on this branch, pass its path:
    python -m tools.statarb audit [path/to/tools/risk/metrics.py]
The overfitting figures (deflated Sharpe at both trial counts, PBO over the grid, minimum track record, the bootstrap
interval) are the evidence harness's own and are already in the result.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Optional

from . import report

DAILY = report.RESULT.parent / "daily.json"


def _metrics(path: Optional[str]):
    if path:
        spec = importlib.util.spec_from_file_location("risk_metrics_ext", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod, path
    from tools.risk import metrics as mod  # noqa: WPS433 - present once the risk scorecard merges
    return mod, "tools/risk/metrics.py"


def scorecard(path: Optional[str] = None, source_note: str = "") -> dict:
    M, where = _metrics(path)
    d = json.loads(DAILY.read_text())
    r, m, dates = d["walk_forward_net"], d["spy"], d["dates"]
    ho = [i for i, x in enumerate(dates) if x >= "2023-01-01"]
    rb = [x for x in M.rolling_beta(r, m, 126) if x is not None]
    out = {"module": where + (f" ({source_note})" if source_note else ""),
           "volatility": M.volatility(r), "var": M.var_all(r), "cvar": M.cvar_all(r),
           "drawdown": M.drawdown(dates, r), "beta_alpha": M.beta_alpha(r, m),
           "beta_alpha_holdout": M.beta_alpha([r[i] for i in ho], [m[i] for i in ho]),
           "rolling_beta_126": {"min": min(rb), "max": max(rb), "last": rb[-1]} if rb else None,
           "spy_for_comparison": {"volatility": M.volatility(m), "var": M.var_all(m), "drawdown": M.drawdown(dates, m)}}
    res = json.loads(report.RESULT.read_text())
    res["results"]["scorecard"] = out
    report.RESULT.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    return out
