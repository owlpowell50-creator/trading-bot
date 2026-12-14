"""One module per strategy, coded from the library's rules (tools/loop/library.py). See base.py for the interface."""
from __future__ import annotations

import importlib
import pkgutil

BUILT_IN = ("tsmom", "volmanaged", "bll_ma", "donchian", "halloween", "risk_parity")


def load(sid: str):
    """The strategy module `sid` (built in, or generated from the owner's confirmed plain-English rules: user_*)."""
    return importlib.import_module(f"{__name__}.{sid}")


def all_ids():
    return sorted(m.name for m in pkgutil.iter_modules(__path__) if m.name not in ("base",))
