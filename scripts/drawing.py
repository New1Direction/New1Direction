"""Small things every drawing script shares: the fonts, the reduced-motion rule and a repeatable scatter."""
from __future__ import annotations

SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
REDUCED_MOTION = "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }"


def scatter(*parts: int) -> int:
    """A repeatable 0-99 value, so the same data always draws the same city."""
    value = 17
    for part in parts:
        value = (value * 131 + part * 73 + 29) % 9973
    return value % 100
