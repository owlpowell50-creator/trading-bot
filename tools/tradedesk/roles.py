"""The six desk roles (owner request 14 Dec 2026): each has one job, one outbox it alone writes, the ticket types it
may open, and what it may never do.

The desk is an organisation of what already exists, not a second copy of it. Each role names the existing code it
runs (`runs`) and the pieces other threads are building for it (`pieces`, shown as "not merged yet" until a file
matching the probe exists). Nothing here trades: orders go only through the bots' own code, past bot/killswitch.py
and the FB46 risk officer (bot/cro_gate.py).

Who holds a role ("holder") is the default actor. Deterministic steps run in GitHub Actions as actor "workflow";
a Claude session acting in a role records its own name as the actor ("claude-1", "claude-3", ...).
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "desk"
OUTBOX = STATE / "outbox"

ORDER = ("researcher", "quant", "risk", "trader", "analyst", "auditor")
OWNER = "owner"          # not a role: Oliver. He answers through the approvals registry, never through the queue.

ROLES: Dict[str, dict] = {
    "researcher": {
        "title": "Researcher", "prefix": "RS", "holder": "claude-1",
        "job": "Finds and writes up strategy ideas from papers, data and markets.",
        "runs": ["tools/loop/catalogue.py", "tools/loop/hunt.py", "tools/loop/library.py", "tools/fb70"],
        "pieces": [],
        "opens": ["IDEA", "CODE_REVIEW"],
        "never": ["test or tune an idea (that is the Quant's job)", "mark an idea alive", "copy paid or licensed text"],
        "firm": ["firm RESEARCH (idea side)"],
    },
    "quant": {
        "title": "Quant", "prefix": "QN", "holder": "claude-3",
        "job": "Turns ideas into exact rules and backtests them through the evidence pipeline.",
        "runs": ["tools/loop/pipeline.py", "tools/loop/cycle.py", "tools/evidence", "tools/loop/strategies"],
        "pieces": [{"what": "overfitting audit in the evidence pipeline", "thread": "Add overfitting audit to evidence pipeline",
                    "probe": ["tools/evidence/*overfit*.py", "tools/*overfit*/*.py", "tools/*overfit*.py"]},
                   {"what": "strategy version gate", "thread": "Build strategy version gate",
                    "probe": ["tools/*version*gate*/*.py", "tools/*version_gate*.py", "bot/*version_gate*.py"]}],
        "opens": ["RISK_REVIEW", "CODE_REVIEW"],
        "never": ["choose parameters on the validation or holdout years", "skip the trial count", "promote a strategy"],
        "firm": ["firm RESEARCH (testing side)"],
    },
    "risk": {
        "title": "Risk manager", "prefix": "RK", "holder": "workflow",
        "job": "Runs the scorecard and the locked risk layer; can veto any ticket, never loosen a limit.",
        "runs": ["bot/risk_lock.py", "bot/killswitch.py", "bot/cro_gate.py", "tools/fb46/cro.py"],
        "pieces": [{"what": "risk scorecard for strategies", "thread": "Build risk scorecard for strategies",
                    "probe": ["tools/*scorecard*/*.py", "tools/*scorecard*.py", "bot/*scorecard*.py"]},
                   {"what": "locked risk layer and approval list", "thread": "Lock risk rules against agent changes",
                    "probe": ["bot/risk_locked*.py", "bot/*limits_lock*.py", "tools/*risk_lock*/*.py", "bot/locked_limits*.py"]}],
        "opens": ["AUDIT", "CODE_REVIEW"],
        "never": ["loosen, raise or delete a limit", "clear a halt or the risk officer's stop", "flip the off switch"],
        "firm": ["firm RISK", "firm GUARD"],
    },
    "trader": {
        "title": "Trader", "prefix": "TR", "holder": "workflow",
        "job": "Executes only approved strategies on the paper accounts (the bots' own runs), and checks that every "
               "active strategy carries the owner's recorded approval.",
        "runs": ["bot/live.py", "bot/daytrade_live.py", "bot/strategy_config.py", "bot/reality/approvals.py"],
        "pieces": [{"what": "go-live readiness plan", "thread": "Build go-live readiness plan",
                    "probe": ["tools/*readiness*/*.py", "tools/*go_live*.py", "tools/golive/*.py"]},
                   {"what": "pre-market briefing", "thread": "Add weekday pre-market briefing",
                    "probe": ["tools/*premarket*/*.py", "tools/*premarket*.py", "bot/*premarket*.py"]}],
        "opens": ["TRADE_REVIEW", "CODE_REVIEW"],
        "never": ["place, cancel or change an order outside the bots' code", "run a strategy without an approval record",
                  "touch real money or Robinhood"],
        "firm": ["firm EXECUTION (Trade Desk)"],
    },
    "analyst": {
        "title": "Analyst", "prefix": "AN", "holder": "claude-2",
        "job": "Reviews every trade, finds mistakes and proposes rule changes (as new ideas, never as edits).",
        "runs": ["firm/review.py", "tools/autopsy", "tools/trade_review", "bot/learn"],
        "pieces": [{"what": "trade journal and weekly lessons", "thread": "Learn from paper trades weekly",
                    "probe": ["tools/*journal*/*.py", "tools/*weekly*lesson*.py", "tools/tradejournal/*.py"]}],
        "opens": ["RULE_CHANGE", "CODE_REVIEW"],
        "never": ["change a rule or a strategy", "edit or delete a past record", "approve a lesson"],
        "firm": ["firm REVIEW"],
    },
    "auditor": {
        "title": "Auditor", "prefix": "AU", "holder": "workflow",
        "job": "Checks results and code independently before anything merges: recomputes the numbers from the "
               "registered records, verifies every hash chain, runs the safety checks.",
        "runs": ["tools/check_done.py", "tools/loop/memory.py (read)", "tools/evidence/registry.py (read)", "firm/auditors.py"],
        "pieces": [],
        "opens": ["APPROVAL", "CODE_REVIEW"],
        "never": ["audit a ticket it worked on", "call a same-model review independent", "approve: only the owner does"],
        "firm": ["firm SKEPTIC", "firm DATA"],
    },
}

# Ticket types: who opens them and who must work them. The queue refuses any other route.
ROUTES: Dict[str, dict] = {
    "IDEA":         {"from": ["researcher"], "to": "quant", "means": "an idea written up, for exact rules and a backtest"},
    "RISK_REVIEW":  {"from": ["quant"], "to": "risk", "means": "a backtest that passed the evidence gate, for the risk checks"},
    "AUDIT":        {"from": ["risk"], "to": "auditor", "means": "a candidate that passed risk, for the independent check"},
    "APPROVAL":     {"from": ["auditor"], "to": OWNER, "means": "a candidate for Oliver's decision (approvals registry)"},
    "TRADE_REVIEW": {"from": ["trader"], "to": "analyst", "means": "a paper run with fills, for review"},
    "RULE_CHANGE":  {"from": ["analyst"], "to": "researcher", "means": "a proposed rule change, to be written up as a new idea"},
    "CODE_REVIEW":  {"from": list(ORDER), "to": "auditor", "means": "code or results to check before they merge"},
}

# How independent a verdict really is. Same-model reviews were ruled "not independent" (CEO, Dec 2026).
INDEPENDENCE = {
    "recompute": "deterministic code re-reads the registered records and recomputes the checks; independent of the "
                 "author's code path, not of the data or of the people who wrote both",
    "same-model": "a Claude session reviewing Claude work: a second look, NOT independent",
    "different-model": "a reviewer on a different model: independent of the author's reasoning",
    "human": "a person: independent",
}
INDEPENDENT = {"different-model", "human"}


def outbox(role: str, base: Path = OUTBOX) -> Path:
    if role not in ROLES:
        raise ValueError(f"unknown role {role!r}")
    return base / f"{role}.jsonl"


def owner_of(path: str) -> str | None:
    """The one role that may write a desk file (state/desk/outbox/<role>.jsonl), or None for files that are not a
    role's (the desk view is written by tools/tradedesk/view.py only)."""
    p = Path(path)
    if p.parent.name == "outbox" and p.suffix == ".jsonl" and p.stem in ROLES:
        return p.stem
    return None


def pieces_status(root: Path = ROOT) -> List[dict]:
    out = []
    for r in ORDER:
        for pc in ROLES[r]["pieces"]:
            hit = next((str(f.relative_to(root)) for g in pc["probe"] for f in sorted(root.glob(g))), None)
            out.append({"role": r, "what": pc["what"], "thread": pc["thread"], "merged": bool(hit), "file": hit})
    return out
