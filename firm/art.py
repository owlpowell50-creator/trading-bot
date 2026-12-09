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


def helper(x: float, y: float, s: float = 1.0, awake: bool = True, carry: bool = False, sash: str = "#9b1b30",
           build: str = "medium", eyes: int = 2, hair: str = "sprout") -> str:
    """An original yellow toga helper standing at (x, y) = feet centre, scale s. build tall/medium/short, one or two
    eyes behind gold goggles, a hair style from HAIR, a laurel wreath. Awake: blinks and waves; asleep: eyes shut."""
    h, w = BUILDS.get(build, BUILDS["medium"])
    hw, top, ey = w / 2, -h - 2, -h + 14
    if eyes == 1:
        eye_xs = [0]
        er = 8.5
    else:
        eye_xs = [-6 * w / 26, 6 * w / 26]
        er = 6.5
    ev = f'<rect x="{-hw}" y="{ey - 2}" width="{w}" height="4" fill="#2b2b2b"/>'
    ev += "".join(f'<circle cx="{ex:.1f}" cy="{ey}" r="{er}" fill="#fff" stroke="#b8902a" stroke-width="2.4"/>' for ex in eye_xs)
    if awake:
        ev += "".join(f'<circle cx="{ex + 1:.1f}" cy="{ey + 0.5}" r="{er * 0.4:.1f}" fill="#5d3a1a"/>' for ex in eye_xs)
        ev += (f'<rect x="{-hw}" y="{ey - er - 1}" width="{w}" height="0" fill="#f6d33c">'
               f'<animate attributeName="height" values="0;0;{2 * er + 2};0" keyTimes="0;0.92;0.96;1" dur="4s" repeatCount="indefinite"/></rect>'
               f'<path d="M-5 {ey + 13} Q0 {ey + 17} 5 {ey + 13}" stroke="#5d3a1a" stroke-width="1.4" fill="#fff"/>')
    else:
        ev += "".join(f'<path d="M{ex - er + 2:.1f} {ey} h{2 * er - 4:.1f}" stroke="#5d3a1a" stroke-width="1.6"/>' for ex in eye_xs)
        ev += f'<path d="M-3 {ey + 13} h6" stroke="#5d3a1a"/>'
    arm = (f'<path d="M{hw - 1} -20 q8 -2 9 -10" stroke="#f6d33c" stroke-width="4" stroke-linecap="round" fill="none">'
           f'<animateTransform attributeName="transform" type="rotate" values="0 {hw} -20;-25 {hw} -20;0 {hw} -20" dur="0.8s" '
           'repeatCount="indefinite"/></path>') if awake else \
        f'<path d="M{hw - 1} -18 q4 6 2 10" stroke="#f6d33c" stroke-width="4" stroke-linecap="round" fill="none"/>'
    scroll = (f'<g transform="translate({-hw - 9},-18)"><rect x="0" y="0" width="12" height="9" rx="2" fill="#f5e6c4" stroke="#8d6e3a"/>'
              '<circle cx="6" cy="9" r="2" fill="#b71c1c"/></g>') if carry else ""
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s})">'
            f'<ellipse cx="0" cy="1" rx="{hw + 1}" ry="3.5" fill="#000" opacity="0.18"/>'
            '<rect x="-9" y="-4" width="7" height="5" rx="2" fill="#7b4a22"/><rect x="2" y="-4" width="7" height="5" rx="2" fill="#7b4a22"/>'
            f'<rect x="{-hw}" y="{top}" width="{w}" height="{h}" rx="{hw}" fill="#f6d33c" stroke="#b8902a" stroke-width="1"/>'
            f'<path d="M{-hw} -24 h{w} v17 a6 6 0 0 1 -6 6 h{-(w - 12)} a6 6 0 0 1 -6 -6 z" fill="#fbfbf7" stroke="#c9c3b5" stroke-width="0.8"/>'
            f'<path d="M{hw - 8} -24 L{hw} -24 L{hw} -8 L{hw - 12} -2 Z" fill="{sash}"/>'
            f'<rect x="{-hw}" y="-17" width="{w}" height="3" fill="#8d5a2b"/>'
            + ev + f'<g transform="translate(0,{top + 1})">{HAIR.get(hair, "")}</g>'
            + laurel_wreath(0, top + 2, w - 2) + arm + scroll + '</g>')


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
