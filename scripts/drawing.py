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
