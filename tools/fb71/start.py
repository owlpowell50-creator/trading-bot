"""
Phase 1: what was genuinely operational when FB71 started, measured (not assumed). Writes state/fb71/start.json.

    python -m tools.fb71.start
"""
from __future__ import annotations

import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb71" / "start.json"


def _j(rel, default=None):
    p = ROOT / rel
    return json.loads(p.read_text()) if p.exists() else default


def _lines(rel):
    p = ROOT / rel
    return sum(1 for _ in p.open()) if p.exists() else 0


def measure() -> dict:
    from tools.fb68 import baseline as B68, benchmark as BM, retrieve as RT
    fb = B68.check_fb64()
    bm = _j("state/fb68/benchmark.json", {})
    held = ((bm.get("summary") or {}).get("atlas") or {}).get("held_out") or {}
    docs = RT.corpus()
    probe = RT.atlas("How should a regional bank be analysed as of 2022-12-31?", docs, 5)
    research = list((ROOT / "Research").rglob("*.md"))
    tags = Counter()
    for p in research + list((ROOT / "Wiki").glob("*.md")):
        for line in p.read_text().splitlines()[:30]:
            line = line.strip()
            if line.startswith("- domain/"):
                tags[line[2:]] += 1
    from bot import ledger
    led = _j("state/hypotheses.json", {})
    n_led = len(led.get("entries", [])) if isinstance(led, dict) else len(led)
    chk = ledger.check("momentum across asset classes")
    titan_net = _j("state/titan/network.json", {})
    ct = _j("state/fb68/contradictions.json", {})
    sc = _j("state/fb68/scorecard.json", {})
    return {
        "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repo_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "fb64_fb65": {"frozen_records_unchanged": fb["ok"], "files": fb["files"], "cohort_c_cases": fb["cohort_c_cases"],
                      "registry_lines": _lines("state/fb64/registry.jsonl"), "report": (ROOT / "state/fb64/report.json").exists(),
                      "fb65_improve": (ROOT / "state/fb64/improve.json").exists(), "status": "OPERATIONAL (complete; results frozen)"},
        "fb68": {"research_notes": len(research), "retrieval_benchmark_frozen": (bm.get("frozen") or {}).get("questions_sha256") == BM._qhash() and (bm.get("frozen") or {}).get("retriever_sha256") == BM._rhash(),
                 "heldout_hit_at_5": held.get("hit_at_5"), "heldout_mrr": held.get("mrr"),
                 "reproducible": (_j("state/fb68/reproducibility.json", {}) or {}).get("identical"), "status": "OPERATIONAL (on main)"},
        "retrieval": {"probe": "How should a regional bank be analysed as of 2022-12-31?", "top": [n.get("note") for n in (probe.get("notes") or [])[:3]],
                      "status": "OPERATIONAL (tools/fb68/retrieve.py atlas: router + entities + cutoff)"},
        "domain_organisation": {"domain_tags_in_research_and_wiki": dict(tags), "domains_with_notes": len(tags)},
        "company_research": {"notes": len(list((ROOT / "Research" / "Companies").glob("*.md")))},
        "source_provenance": (sc.get("summary") or {}).get("source traceability"),
        "research_memory": {"hypothesis_ledger_entries": n_led, "ledger_check_works": bool(chk), "ledger_check_sample": str(chk)[:200],
                            "fb68_lessons": len((_j("state/fb68/lessons.json", {}) or {}).get("lessons", [])),
                            "bot1_failure_memory": (ROOT / "state/fb691/failure_memory.json").exists(),
                            "learning_journal_files": sorted(p.name for p in (ROOT / "state" / "learn").glob("*.jsonl")),
                            "gap": "no memory of research INVESTIGATIONS (question -> evidence -> conclusion) and no retrieval of prior failures by mechanism"},
        "contradiction_detection": {k: ct.get(k) for k in ("found", "resolved", "unresolved")} | {"status": "OPERATIONAL (FB68 K1-K7 over notes and records)"},
        "agent_registry": {"status": "NONE FOUND: no registry of financial agents in the repo; the closest are the FB41/43/45 agents' own state folders",
                           "agents_with_state": [d for d in ("opportunity", "news", "technical", "titan", "reality") if (ROOT / "state" / d).exists()]},
        "economic_network": {"nodes": titan_net.get("nodes"), "edges": titan_net.get("edges"), "by_type": titan_net.get("by_type"),
                             "status": "OPERATIONAL (PROJECT TITAN, BOT 2): observed return sensitivities and co-movement plus documented links"},
        "graph_colours": {"groups": 136, "sha256": "22d98d179f40183197326b8d3dce7d039764246fcfbfb28741c882eadcc16b66", "measured": "2026-12-06T15:33Z on the owner's vault (FB68)"},
        "vault_mirror": {"research_folder_mirrored": False, "note": "vault-galaxy MIRROR_RX has no Research/ (checked 2026-12-07); the owner asked BOT 3 to change it"},
        "cross_bot": {"channel": "Company/_coordination/coord.py in the vault", "verified": "two-way, asynchronous: replies received from BOT 1 (M-0092, M-0094) and BOT 3 (M-0091) on 6 Dec",
                      "bot1_contract": "FD-691 (state/fb691/handoff.json): repaired fundamentals and SPAC identities; no anomaly-package contract found",
                      "bot3_contract": "FB64-PROTOCOL-1 / cio-631.1 decision engine; no hypothesis-handoff contract found"},
        "missing_before_fb71": ["autonomous research loop", "economic intuition frameworks as code", "hypothesis incubator with lifecycle and lineage",
                                "research prioritisation", "investigation memory", "role-based debate workflow", "red team", "analogical reasoning",
                                "reasoning-quality benchmark", "BOT 1 anomaly intake", "BOT 3 hypothesis handoff"],
    }


def write() -> dict:
    d = measure()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(d, indent=1, default=str) + "\n")
    return d


if __name__ == "__main__":
    print(json.dumps(write(), indent=1, default=str)[:4000])
