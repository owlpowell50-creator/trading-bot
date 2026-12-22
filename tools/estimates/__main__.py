import sys

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "collect":
        from .replay import collect
        collect()
    elif cmd == "draw":
        from .draw import draw
        draw()
    else:
        raise SystemExit("usage: python -m tools.estimates collect | draw")
