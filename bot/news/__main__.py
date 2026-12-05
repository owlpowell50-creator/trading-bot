"""python -m bot.news <command>   (the full command list is filled in below as the agent is built)"""
from __future__ import annotations

import json
import sys


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "help"
    if cmd == "probe":
        from .sources import probe
        r = probe()
        print(json.dumps(r, indent=1))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
