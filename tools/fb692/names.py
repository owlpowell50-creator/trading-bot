"""names.py - company-name normalisation for predecessor candidates (generation only: a candidate is mapped only when
its reported figures equal the successor's; a name match proves nothing on its own)."""
from __future__ import annotations

import re

from tools.fb692 import protocol as PR

_STOP = set(PR.NAME_STOP)


def tokens(name: str) -> list:
    s = re.sub(r"/[a-z]{2}/?", " ", (name or "").lower())          # state suffixes: /DE/, /MD
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return [t for t in s.split() if t and t not in _STOP]


def key(name: str):
    t = tokens(name)
    return t[0] if t else None


def similarity(a: str, b: str) -> float:
    ta, tb = set(tokens(a)), set(tokens(b))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)
