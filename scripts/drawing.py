"""Small things every drawing script shares: the fonts, the reduced-motion rule and a repeatable scatter."""
from __future__ import annotations

from datetime import date

SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
REDUCED_MOTION = "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }"


def scatter(*parts: int) -> int:
    """A repeatable 0-99 value, so the same data always draws the same city."""
    value = 17
    for part in parts:
        value = (value * 131 + part * 73 + 29) % 9973
    return value % 100


# Christmas colours, the same on both themes.
XMAS_RED, XMAS_GREEN, XMAS_GOLD, XMAS_BLUE = "#e8424b", "#2f9a5a", "#ffc94a", "#5fb4ff"
XMAS_BULBS = [XMAS_RED, XMAS_GOLD, XMAS_GREEN, XMAS_BLUE]
# Snow and the shade under it, at night and at dawn.
SNOW = {"dark": ("#f3f6ff", "#9aa6c8"), "light": ("#ffffff", "#bcc8de")}


def is_christmas(today: date) -> bool:
    """The city dresses up from December 1 to Twelfth Night, January 6."""
    return today.month == 12 or (today.month == 1 and today.day <= 6)


# Kabukicho. Japanese words on the signs use whatever Japanese font the viewer's device has.
JP = "'Hiragino Sans', 'Hiragino Kaku Gothic ProN', 'Yu Gothic', Meiryo, 'Noto Sans CJK JP', 'Noto Sans JP', IPAGothic, sans-serif"
# Neon tube colours, at night and at dawn (deeper, so they read on a pale page).
NEON = {
    "dark": ["#ff4fa3", "#ffe14d", "#4ff3ff", "#ff3d4f", "#6bff8f", "#b78bff"],
    "light": ["#e0287f", "#c99400", "#0e98ad", "#d9233a", "#1f9e4f", "#7b4fe0"],
}


def chuhai_can(x: float, y: float, height: float, tilt: float = 0, css_class: str = "") -> str:
    """A tall silver lemon chuhai can, the 9% kind, standing with its base at (x, y).
    Drawn for this page: silver body, a lemon band and a dark stripe, no real label."""
    w = height * 0.46
    h = height
    klass = f' class="{css_class}"' if css_class else ""
    turn = f" rotate({tilt} {x} {y})" if tilt else ""
    left = x - w / 2
    return (
        f'<g{klass} transform="translate(0 0){turn}">'
        f'<rect x="{left:.1f}" y="{y - h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{w * 0.18:.1f}" fill="#d9dee6"/>'
        f'<rect x="{left + w * 0.62:.1f}" y="{y - h:.1f}" width="{w * 0.38:.1f}" height="{h:.1f}" rx="{w * 0.18:.1f}" fill="#a7afbb"/>'
        f'<rect x="{left + w * 0.12:.1f}" y="{y - h + 0.6:.1f}" width="{w * 0.76:.1f}" height="{max(0.8, h * 0.05):.1f}" fill="#8b94a1"/>'
        f'<rect x="{left:.1f}" y="{y - h * 0.62:.1f}" width="{w:.1f}" height="{h * 0.3:.1f}" fill="#ffd84a"/>'
        f'<circle cx="{x - w * 0.08:.1f}" cy="{y - h * 0.47:.1f}" r="{w * 0.24:.1f}" fill="#fff4b0" stroke="#e8b400" stroke-width="{max(0.4, w * 0.06):.1f}"/>'
        f'<rect x="{left:.1f}" y="{y - h * 0.28:.1f}" width="{w:.1f}" height="{h * 0.09:.1f}" fill="#1d2a5c"/>'
        f'</g>'
    )
