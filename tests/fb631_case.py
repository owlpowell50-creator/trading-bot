"""Builds a Financial Brain 63.1 case folder from the frozen 63.0 NuScale snapshot, in a temporary data folder, so the
decision stage, its guard and the audit can be tested without any network. Never touches data/fb631."""
from __future__ import annotations

import gzip
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAP63 = ROOT / "data" / "fb63" / "snapshot"
CID = "FB631-2025-09-30-T1"


def make(tmp: Path, second: dict = None) -> Path:
    """tmp becomes FB631_DATA: protocol.json + cases/CID/snapshot (frozen)."""
    env = {**os.environ, "FB631_DATA": str(tmp)}
    if not (tmp / "protocol.json").exists():
        subprocess.run([sys.executable, "-m", "tools.fb631", "freeze"], cwd=ROOT, env=env, check=True, capture_output=True)
    snap = tmp / "cases" / CID / "snapshot.tmp"
    snap.mkdir(parents=True, exist_ok=True)
    ident63 = json.loads((SNAP63 / "identity.json").read_text())
    ident = {"case": CID, "symbol_at_decision": "SMR", "cik": ident63["cik"], "name_at_decision": ident63["name_at_decision"],
             "sic": ident63["sic"], "sic_description": ident63.get("sic_description"), "sector_etf_for_context": "XLI",
             "universe_rank": 1, "dollar_volume_3m": 1, "former_names_until_decision": ident63["former_names_until_decision"]}
    (snap / "identity.json").write_text(json.dumps(ident))
    for s in ("SMR", "SPY", "XLI"):
        shutil.copy(SNAP63 / f"prices_{s}.csv", snap / f"prices_{s}.csv")
    shutil.copy(SNAP63 / "sec_companyfacts.json.gz", snap / "sec_companyfacts.json.gz")
    fl = json.loads((SNAP63 / "sec_filings.json").read_text())
    (snap / "sec_filings.json").write_text(json.dumps({"cik": ident63["cik"], "filings": fl["filings"]}))
    (snap / "news_archive.json").write_text(json.dumps({"sec_8k": [], "alpaca": {"items": [], "count": 0},
                                                         "fomc": {}, "coverage": {"label": "INCOMPLETE"}}))
    (snap / "second_source.json").write_text(json.dumps({"label": "test", "index": second or {}}))
    mac = json.loads((SNAP63 / "macro.json").read_text())
    (snap / "macro.json").write_text(json.dumps({"DGS10": mac.get("DGS10", {})}))
    q630 = json.loads((SNAP63 / "quant_validation.json").read_text())
    (snap / "quant.json").write_text(json.dumps({"cio-630": q630, "cio-631": {"validated_edge": False, "verdict": "NO VALIDATED EDGE (test)"}}))
    sys.path.insert(0, str(ROOT))
    os.environ["FB631_DATA"] = str(tmp)
    import importlib
    from tools.fb631 import cohort as CO, collect as CL
    importlib.reload(CO)
    importlib.reload(CL)
    from tools.fb631 import strategy as ST
    from datetime import date
    CL.finalize_snapshot(snap, "2025-09-30", ST.decision_time(date(2025, 9, 30)))
    os.replace(snap, tmp / "cases" / CID / "snapshot")
    return tmp / "cases" / CID


def decide(tmp: Path, cid: str = CID, out: str = None):
    env = {**os.environ, "FB631_DATA": str(tmp)}
    args = [sys.executable, "-m", "tools.fb631", "decide-one", cid] + ([out] if out else [])
    return subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True)
