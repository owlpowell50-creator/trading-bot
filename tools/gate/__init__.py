"""The strategy version gate (owner request, 14 Dec 2026; PLAYBOOK section 34). Research and record-keeping only:
it never sends an order, and it switches a bot only through bot.strategy_config.activate after the owner's approval.

    from tools.gate import check, status, history, current, spec
"""
from .registry import current, history, spec  # noqa: F401
from .gate import check, status  # noqa: F401
