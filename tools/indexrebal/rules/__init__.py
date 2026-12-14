"""Calendar rules on ETFs, in the research loop's strategy interface (tools/loop/strategies/base.py), so they run
through the loop's evidence pipeline unchanged. Kept here, not in tools/loop/strategies, so the loop's own module
list and catalogue stay as their owner left them."""
from __future__ import annotations

import importlib

IDS = ("russell_runup", "month_end_flows")


def load(sid: str):
    if sid not in IDS:
        raise KeyError(sid)
    return importlib.import_module(f"{__name__}.{sid}")
