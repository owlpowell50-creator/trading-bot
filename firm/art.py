"""Shared drawing pieces for the Firm's pictures: the toga helpers (original cartoon workers, yellow, round
spectacles, white toga with a red sash and a laurel wreath), laurel branches, scrolls and flames. SVG strings only."""
from __future__ import annotations

from html import escape

GOLD, NAVY, MARBLE = "#c9a227", "#14284b", "#f3ece0"
TYPE_COLORS = {"REPORT": "#2e7d32", "REQUEST": "#1565c0", "PROPOSAL": "#6a1b9a", "VETO": "#c62828", "ALERT": "#ef6c00",
               "DECISION": "#283593"}


def t(s, n: int) -> str:
    s = str(s or "")
    return escape(s if len(s) <= n else s[: n - 1] + "…")


def laurel_wreath(cx: float, cy: float, w: float) -> str:
    leaves = []
    for k in range(7):
        dx = (k - 3) * w / 7
        rot = (k - 3) * 14
        leaves.append(f'<ellipse cx="{cx + dx:.1f}" cy="{cy + abs(k - 3) * 1.6:.1f}" rx="{w / 9:.1f}" ry="{w / 20:.1f}" '
                      f'fill="#3f8f3a" stroke="#215c1f" stroke-width="0.6" transform="rotate({rot} {cx + dx:.1f} {cy:.1f})"/>')
    return "".join(leaves)


HAIR = {
    "bald": "",
    "sprout": '<path d="M0 0 q-1 -7 -5 -10 M0 0 q0 -8 0 -11 M0 0 q1 -7 5 -10" stroke="#2b1d0e" stroke-width="1.2" fill="none"/>',
    "spiky": '<path d="M-8 1 l-2 -7 M-4 0 l-1 -8 M0 0 v-9 M4 0 l1 -8 M8 1 l2 -7" stroke="#2b1d0e" stroke-width="1.3" fill="none"/>',
    "combed": '<path d="M-9 2 q4 -7 12 -6 q4 1 6 4 M-7 1 q4 -5 10 -4" stroke="#2b1d0e" stroke-width="1.4" fill="none"/>',
    "mohawk": '<path d="M-2 1 q2 -12 4 0 z" fill="#2b1d0e"/><path d="M-1 1 l0 -9 M1 1 l1 -9" stroke="#2b1d0e" stroke-width="1"/>',
    "buzz": '<path d="M-10 2 a10 5 0 0 1 20 0" fill="#3e2a14" opacity="0.55"/>',
}
BUILDS = {"tall": (66, 26), "medium": (54, 26), "short": (42, 32)}


DEFS = (
    '<linearGradient id="mnBody" x1="0" x2="1"><stop offset="0" stop-color="#ffe680"/><stop offset="0.45" stop-color="#f9d330"/>'
    '<stop offset="1" stop-color="#d9a414"/></linearGradient>'
    '<linearGradient id="mnToga" x1="0" x2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#e3dccd"/></linearGradient>'
    '<radialGradient id="mnRim" cx="35%" cy="30%"><stop offset="0" stop-color="#fff6c8"/><stop offset="0.5" stop-color="#cfa53a"/>'
    '<stop offset="1" stop-color="#8a6b1f"/></radialGradient>'
    '<radialGradient id="mnGlass" cx="35%" cy="30%"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#eef1f4"/></radialGradient>'
)


def helper(x: float, y: float, s: float = 1.0, awake: bool = True, carry: bool = False, sash: str = "#9b1b30",
           build: str = "medium", eyes: int = 2, hair: str = "sprout") -> str:
    """An original yellow toga helper standing at (x, y) = feet centre, scale s (needs DEFS in the picture's <defs>).
    build tall/medium/short, one or two eyes behind gold goggles, a hair style from HAIR, a laurel wreath.
    Awake: blinks and waves; asleep: eyes shut."""
    h, w = BUILDS.get(build, BUILDS["medium"])
    hw, top, ey = w / 2, -h - 2, -h + 14
    if eyes == 1:
        eye_xs, er = [0], 8.5
    else:
        eye_xs, er = [-6 * w / 26, 6 * w / 26], 6.5
    ev = f'<rect x="{-hw - 0.5}" y="{ey - 2}" width="{w + 1}" height="4" rx="1" fill="#2f2a25"/>'
    ev += "".join(f'<circle cx="{ex:.1f}" cy="{ey}" r="{er + 1.6}" fill="url(#mnRim)"/>'
                  f'<circle cx="{ex:.1f}" cy="{ey}" r="{er - 0.4}" fill="url(#mnGlass)"/>' for ex in eye_xs)
    if awake:
        ev += "".join(f'<circle cx="{ex + 0.8:.1f}" cy="{ey + 0.6}" r="{er * 0.42:.1f}" fill="#6b4423"/>'
                      f'<circle cx="{ex + 0.8:.1f}" cy="{ey + 0.6}" r="{er * 0.2:.1f}" fill="#1e140b"/>'
                      f'<circle cx="{ex - er * 0.25:.1f}" cy="{ey - er * 0.3:.1f}" r="{er * 0.16:.1f}" fill="#fff"/>' for ex in eye_xs)
        ev += "".join(f'<rect x="{ex - er:.1f}" y="{ey - er}" width="{2 * er}" height="0" rx="2" fill="#f2c81f">'
                      f'<animate attributeName="height" values="0;0;{2 * er};0" keyTimes="0;0.93;0.965;1" dur="{4 + len(hair) * 0.3:.1f}s" '
                      'repeatCount="indefinite"/></rect>' for ex in eye_xs)
        ev += (f'<path d="M-6 {ey + 12} Q0 {ey + 18} 6 {ey + 12}" stroke="#5d3a1a" stroke-width="1.3" fill="#7a2e1f"/>'
               f'<path d="M-4.5 {ey + 13} h9" stroke="#fff" stroke-width="1.4"/>'
               f'<circle cx="{-hw + 4}" cy="{ey + 10}" r="2.2" fill="#f08a5d" opacity="0.35"/>'
               f'<circle cx="{hw - 4}" cy="{ey + 10}" r="2.2" fill="#f08a5d" opacity="0.35"/>')
    else:
        ev += "".join(f'<path d="M{ex - er + 2:.1f} {ey + 1} q{er - 2:.1f} 3 {2 * er - 4:.1f} 0" stroke="#5d3a1a" stroke-width="1.6" fill="none"/>'
                      for ex in eye_xs)
        ev += f'<path d="M-3 {ey + 13} q3 2 6 0" stroke="#5d3a1a" fill="none"/>'
    wave = ('<animateTransform attributeName="transform" type="rotate" values="0 {0} -22;-28 {0} -22;0 {0} -22" dur="1.1s" '
            'calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/>')
    right = (f'<path d="M{hw - 1} -22 q8 -2 9 -11" stroke="#e9b820" stroke-width="4.2" stroke-linecap="round" fill="none">'
             + wave.format(hw) + '</path>') if awake else \
        f'<path d="M{hw - 1} -20 q4 6 2 11" stroke="#e9b820" stroke-width="4.2" stroke-linecap="round" fill="none"/>'
    left = f'<path d="M{-hw + 1} -21 q-5 6 -3 12" stroke="#e9b820" stroke-width="4.2" stroke-linecap="round" fill="none"/>'
    scroll = (f'<g transform="translate({-hw - 10},-15)"><rect x="0" y="0" width="13" height="9" rx="2" fill="#f5e6c4" stroke="#8d6e3a"/>'
              '<rect x="-1" y="-1" width="3" height="11" rx="1.5" fill="#d7c08f"/><circle cx="7" cy="9" r="2" fill="#b71c1c"/></g>') if carry else ""
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s})">'
            f'<ellipse cx="0" cy="1" rx="{hw + 2}" ry="3.6" fill="#3b2a12" opacity="0.25"/>'
            '<rect x="-8" y="-6" width="6" height="6" rx="2" fill="#3a3a3a"/><rect x="2" y="-6" width="6" height="6" rx="2" fill="#3a3a3a"/>'
            '<path d="M-10 -1 h9 M1 -1 h9" stroke="#7b4a22" stroke-width="2.4" stroke-linecap="round"/>'
            f'<rect x="{-hw}" y="{top}" width="{w}" height="{h}" rx="{hw}" fill="url(#mnBody)" stroke="#b8902a" stroke-width="0.8"/>'
            f'<rect x="{-hw + 3}" y="{top + 6}" width="3" height="{h * 0.45:.0f}" rx="1.5" fill="#fff" opacity="0.35"/>'
            f'<path d="M{-hw} -25 h{w} v18 a7 7 0 0 1 -7 7 h{-(w - 14)} a7 7 0 0 1 -7 -7 z" fill="url(#mnToga)" stroke="#c9c3b5" stroke-width="0.7"/>'
            f'<path d="M{-hw + 3} -25 q{hw} 6 {w - 6} 0" stroke="#d8d1c2" fill="none" stroke-width="0.8"/>'
            f'<path d="M{hw - 9} -25 L{hw} -25 L{hw} -9 L{hw - 13} -1 Z" fill="{sash}"/>'
            f'<path d="M{hw - 9} -25 L{hw} -25" stroke="#c9a227" stroke-width="1.2"/>'
            f'<rect x="{-hw}" y="-17" width="{w}" height="3" fill="#7a4b24"/><rect x="-2" y="-17.5" width="4" height="4" rx="1" fill="#c9a227"/>'
            + left + ev + f'<g transform="translate(0,{top + 1})">{HAIR.get(hair, "")}</g>'
            + laurel_wreath(0, top + 2, w - 2) + right + scroll + '</g>')


def flame(x: float, y: float, s: float = 1.0) -> str:
    return (f'<g transform="translate({x},{y}) scale({s})">'
            '<ellipse cx="0" cy="6" rx="16" ry="7" fill="#8d6e3a" stroke="#5d4523"/>'
            '<ellipse cx="0" cy="3" rx="12" ry="4" fill="#3e2a14"/>'
            '<path d="M-8 3 Q-9 -10 0 -22 Q9 -10 8 3 Z" fill="#ff9800">'
            '<animate attributeName="d" values="M-8 3 Q-9 -10 0 -22 Q9 -10 8 3 Z;M-8 3 Q-6 -12 2 -26 Q10 -8 8 3 Z;M-8 3 Q-9 -10 0 -22 Q9 -10 8 3 Z" '
            'dur="0.7s" repeatCount="indefinite"/></path>'
            '<path d="M-4 3 Q-4 -5 0 -13 Q4 -5 4 3 Z" fill="#ffeb3b">'
            '<animate attributeName="opacity" values="1;0.6;1" dur="0.5s" repeatCount="indefinite"/></path>'
            '<circle r="26" cy="-6" fill="#ffb300" opacity="0.10"><animate attributeName="r" values="24;30;24" dur="1.2s" repeatCount="indefinite"/></circle></g>')


def flying_scroll(path: str, a: float, b: float, loop: float, color: str, label: str) -> str:
    return (f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{max(0, a - 0.001):.4f};{a:.4f};{max(a, b - 0.01):.4f};{b:.4f};1" dur="{loop}s" repeatCount="indefinite"/>'
            f'<animateMotion dur="{loop}s" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="0;{a:.4f};{b:.4f};1" '
            f'calcMode="linear" path="{path}"/>'
            '<rect x="-11" y="-6" width="22" height="12" rx="3" fill="#f5e6c4" stroke="#8d6e3a"/>'
            '<rect x="-13" y="-7" width="4" height="14" rx="2" fill="#d7c08f"/><rect x="9" y="-7" width="4" height="14" rx="2" fill="#d7c08f"/>'
            f'<circle cx="0" cy="6" r="3" fill="{color}"/>'
            f'<text x="0" y="-11" text-anchor="middle" font-size="9" font-weight="bold" fill="{color}">{escape(label)}</text></g>')
