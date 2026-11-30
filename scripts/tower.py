"""One tower of the city: a building for one repo, taller with more stars.

Each tower has its own neon colour, its own crown (flat, stepped or a spire)
and a blade sign down its side. Every tower is a separate picture, so each
one can be a link.
"""
from __future__ import annotations

import math
import random
from datetime import date
from html import escape

from city_config import HUES, THEMES
from drawing import MONO, REDUCED_MOTION

ACTIVE_WITHIN_DAYS = 30
GARDEN_GREENS = ["#5fbf7a", "#3f9d63", "#2f7a4d"]

WIDTH, HEIGHT, GROUND_Y = 100, 304, 296
COLUMNS, PITCH, CELL, LEFT = 5, 14, 11, 8
WALL_MARGIN = 3     # wall showing around the block of windows
DEPTH_RUN = 6       # how far the side wall runs to the right
DEPTH_RISE = 5      # and how far it climbs, which is also the roof's depth
MIN_ROWS, MAX_ROWS, MAX_ROWS_UNDER_SPIRE = 10, 18, 16

HUE_SHARE, WARM_SHARE = 0.30, 0.11   # of all windows: lit in the tower's colour, lit warm
WARM_LIGHT = {"dark": "#ffe2b0", "light": "#e7b469"}

SIGN_SIZE = 11.5
SIGN_ADVANCE = SIGN_SIZE * 0.6 + 0.7   # one monospace letter and its spacing
SIGN_PLATE_X, SIGN_PLATE_WIDTH = 86, 13.5


def tower_rows(stars: int, is_flagship: bool, crown: str) -> int:
    """Taller with more stars."""
    rows = MIN_ROWS + round(2.6 * math.log2(1 + stars)) + (3 if is_flagship else 0)
    return max(MIN_ROWS, min(MAX_ROWS_UNDER_SPIRE if crown == "spire" else MAX_ROWS, rows))


def is_active(pushed: str, today: date) -> bool:
    try:
        return (today - date.fromisoformat(pushed)).days <= ACTIVE_WITHIN_DAYS
    except ValueError:
        return False


def sections_for(crown: str, rows: int) -> list[tuple[int, int, int, int]]:
    """The blocks a tower is stacked from, bottom first: (first row, row after last, first column, last column)."""
    if crown == "step":
        return [(0, rows - 2, 0, 4), (rows - 2, rows, 1, 3)]
    if crown == "spire":
        return [(0, rows - 4, 0, 4), (rows - 4, rows - 2, 1, 3), (rows - 2, rows, 2, 2)]
    return [(0, rows, 0, 4)]


def block_edges(section: tuple[int, int, int, int]) -> tuple[float, float, float, float]:
    """A block's front wall as (left, right, top, bottom)."""
    first_row, end_row, first_col, last_col = section
    left = LEFT + first_col * PITCH - WALL_MARGIN
    right = LEFT + (last_col + 1) * PITCH - (PITCH - CELL) + WALL_MARGIN
    top = GROUND_Y - end_row * PITCH - WALL_MARGIN
    bottom = GROUND_Y if first_row == 0 else GROUND_Y - first_row * PITCH - WALL_MARGIN
    return left, right, top, bottom


def shell(theme: dict, sections: list[tuple[int, int, int, int]]) -> str:
    """Front wall, side wall and roof of every block, drawn at a slant for depth."""
    parts = []
    for section in sections:
        left, right, top, bottom = block_edges(section)
        roof_y = top - DEPTH_RISE
        parts.append(
            f'<path d="M{right} {top} L{right + DEPTH_RUN} {roof_y} V{bottom - DEPTH_RISE if bottom != GROUND_Y else bottom} L{right} {bottom} Z" fill="{theme["side"]}"/>'
            f'<path d="M{left} {top} L{left + DEPTH_RUN} {roof_y} H{right + DEPTH_RUN} L{right} {top} Z" fill="{theme["roof"]}"/>'
            f'<rect x="{left}" y="{top}" width="{right - left}" height="{bottom - top}" fill="{theme["body"]}"/>'
        )
    return "".join(parts)


def roof_kit(theme: dict, index: int, left: float, right: float, roof_y: float) -> str:
    """Something different on each flat roof: a water tank, a penthouse, a dish or a pair of vents."""
    metal, dark = theme["soft"], theme["side"]
    kind = index % 4
    if kind == 0:
        x = left + 4
        return (
            f'<path d="M{x + 2} {roof_y} v-4 M{x + 10} {roof_y} v-4" stroke="{metal}" stroke-width="1.2"/>'
            f'<rect x="{x}" y="{roof_y - 13}" width="12" height="9" rx="1.5" fill="{metal}"/>'
            f'<path d="M{x - 1} {roof_y - 13} L{x + 6} {roof_y - 17} L{x + 13} {roof_y - 13} Z" fill="{theme["accent"]}"/>'
        )
    if kind == 1:
        x = right - 26
        return (
            f'<rect x="{x}" y="{roof_y - 9}" width="24" height="9" fill="{theme["roof"]}" stroke="{dark}" stroke-width="0.8"/>'
            f'<rect class="w w1" x="{x + 4}" y="{roof_y - 6}" width="5" height="4" rx="1" fill="{theme["lit_star"]}"/>'
            f'<rect x="{x + 14}" y="{roof_y - 6}" width="5" height="4" rx="1" fill="{theme["cell_b"]}"/>'
        )
    if kind == 2:
        x = left + 12
        return (
            f'<path d="M{x} {roof_y} v-6" stroke="{metal}" stroke-width="1.4"/>'
            f'<path d="M{x - 7} {roof_y - 12} Q{x} {roof_y - 2} {x + 7} {roof_y - 12} Z" fill="{metal}"/>'
            f'<circle cx="{x}" cy="{roof_y - 13}" r="1.5" fill="{theme["accent"]}"/>'
        )
    x = right - 24
    return (
        f'<rect x="{x}" y="{roof_y - 6}" width="9" height="6" rx="1" fill="{metal}"/>'
        f'<rect x="{x + 12}" y="{roof_y - 8}" width="9" height="8" rx="1" fill="{metal}"/>'
        f'<path d="M{x + 2} {roof_y - 3} h5 M{x + 14} {roof_y - 4} h5" stroke="{dark}" stroke-width="1"/>'
    )


def garden(left: float, right: float, roof_y: float) -> str:
    """The rooftop garden the vote winner grows."""
    bushes = "".join(
        f'<circle class="leaf" style="animation-delay:-{i * 0.5:.1f}s" cx="{left + 9 + i * 11.5:.1f}" cy="{roof_y - 2 - (i % 2) * 3}" r="{6 + (i % 3)}" fill="{GARDEN_GREENS[i % 3]}"/>'
        for i in range(6)
    )
    return (
        f'<rect x="{left + 2}" y="{roof_y - 1}" width="{right - left}" height="5" rx="2" fill="{GARDEN_GREENS[2]}"/>{bushes}'
        f'<circle cx="{left + 17}" cy="{roof_y - 10}" r="2.2" fill="#ffd166"/><circle cx="{left + 47}" cy="{roof_y - 9}" r="2.2" fill="#ff8fab"/>'
    )


def blade_sign(theme: dict, name: str, hue: str, is_night: bool, index: int) -> str:
    """The repo's name on a sign down the side wall. The plate is cut to the length of the name."""
    run = len(name) * SIGN_ADVANCE - 0.7
    plate_bottom = GROUND_Y - 8
    plate_top = plate_bottom - run - 13
    text = (
        f'transform="translate({SIGN_PLATE_X + 10.2} {plate_bottom - 6.5}) rotate(-90)" font-family="{MONO}" font-size="{SIGN_SIZE}" '
        f'font-weight="700" textLength="{run:.1f}" lengthAdjust="spacing"'
    )
    glow = f'<text {text} fill="{hue}" filter="url(#b)" opacity="0.9">{escape(name)}</text>' if is_night else ""
    return (
        f'<rect x="{SIGN_PLATE_X - 2}" y="{plate_top + 8}" width="3" height="2.4" fill="{theme["soft"]}"/>'
        f'<rect x="{SIGN_PLATE_X - 2}" y="{plate_bottom - 10}" width="3" height="2.4" fill="{theme["soft"]}"/>'
        f'<rect x="{SIGN_PLATE_X}" y="{plate_top:.1f}" width="{SIGN_PLATE_WIDTH}" height="{plate_bottom - plate_top:.1f}" rx="3" '
        f'fill="{theme["plate"]}" stroke="{hue}" stroke-opacity="{0.75 if is_night else 0.9}"/>'
        f'{glow}<text class="sign" style="animation-delay:-{index * 0.7:.1f}s" {text} fill="{hue}">{escape(name)}</text>'
    )


def tower(theme_name: str, index: int, config: dict, stats: dict, guest_windows: int, today: date, has_garden: bool = False) -> str:
    theme = THEMES[theme_name]
    is_night = theme_name == "dark"
    name = config["repo"]
    hue = HUES[config["hue"]][0 if is_night else 1]
    is_flagship = bool(config.get("flagship"))
    stars = int(stats.get("stars", 0))
    crown = "flat" if has_garden else config.get("crown", "flat")
    rows = tower_rows(stars, is_flagship, crown)
    sections = sections_for(crown, rows)

    slots = [(row, col) for first, end, c0, c1 in sections for row in range(first, end) for col in range(c0, c1 + 1)]
    order = slots[:]
    random.Random(f"windows-{name}").shuffle(order)
    hue_count, warm_count = round(len(slots) * HUE_SHARE), round(len(slots) * WARM_SHARE)
    light_of = {slot: hue for slot in order[:hue_count]}
    light_of.update({slot: WARM_LIGHT[theme_name] for slot in order[hue_count:hue_count + warm_count]})
    guests = set(order[hue_count + warm_count:hue_count + warm_count + guest_windows])

    cells, glows = [], []
    for n, (row, col) in enumerate(slots):
        x = LEFT + col * PITCH
        y = GROUND_Y - (row + 1) * PITCH
        box = f'x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.4"'
        if (row, col) in guests:
            cells.append(f'<rect class="guest" style="animation-delay:-{n % 5 * 0.6:.1f}s" {box} fill="{theme["lit_guest"]}"/>')
            glows.append(f'<rect {box} fill="{theme["lit_guest"]}"/>')
        elif (row, col) in light_of:
            # One lit window in three breathes; the rest hold steady, so the tower never looks half asleep.
            breathing = f'class="w w{n % 4}" ' if n % 3 == 0 else ""
            cells.append(f'<rect {breathing}{box} fill="{light_of[(row, col)]}"/>')
            glows.append(f'<rect {box} fill="{light_of[(row, col)]}"/>')
        else:
            cells.append(f'<rect {box} fill="{theme["cell_a"] if (row + col) % 2 else theme["cell_b"]}"/>')

    top_left, top_right, top_wall, _ = block_edges(sections[-1])
    roof_y = top_wall - DEPTH_RISE
    center = (top_left + top_right) / 2 + DEPTH_RUN / 2
    mast = {"spire": 26, "step": 16}.get(crown, 12)
    active = is_active(stats.get("pushed", ""), today)
    beacon = f'<circle class="beacon" cx="{center}" cy="{roof_y - mast - 3}" r="3.2" fill="{hue}"/>' if active else ""
    mast_lights = (
        f'<circle class="beacon" style="animation-delay:-.8s" cx="{center}" cy="{roof_y - 9}" r="1.6" fill="#ff5c5c"/>'
        if crown == "spire" else ""
    )
    if has_garden:
        rooftop = garden(top_left, top_right, roof_y)
    elif crown == "flat":
        rooftop = roof_kit(theme, index, top_left + WALL_MARGIN, top_right - WALL_MARGIN, roof_y)
    else:
        rooftop = ""

    night_air = (
        f'<rect y="{GROUND_Y - 150}" width="{WIDTH}" height="150" fill="url(#haze)"/>'
        f'<ellipse cx="{LEFT + 34}" cy="{GROUND_Y}" rx="48" ry="{rows * PITCH * 0.75:.0f}" fill="url(#up)"/>'
        if is_night else ""
    )
    bloom = f'<g filter="url(#b)" opacity="0.8">{"".join(glows)}</g>' if is_night else ""
    label = ("Rooftop garden winner. " if has_garden else "") + f"{name}: {stars} star{'' if stars == 1 else 's'}" + (", updated this month" if active else "")
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{escape(label)}">
  <title>{escape(name)}</title>
  <defs>
    <filter id="b" x="-60%" y="-20%" width="220%" height="140%"><feGaussianBlur stdDeviation="3.2"/></filter>
    <linearGradient id="haze" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{theme["glow"]}" stop-opacity="0"/><stop offset="1" stop-color="{theme["glow"]}" stop-opacity="0.2"/></linearGradient>
    <radialGradient id="up" cx="0.5" cy="1" r="1" gradientTransform="translate(0.25 0) scale(0.5 1)"><stop offset="0" stop-color="{hue}" stop-opacity="0.3"/><stop offset="1" stop-color="{hue}" stop-opacity="0"/></radialGradient>
  </defs>
  <style>
    .w {{ animation: glow 5s ease-in-out infinite; }}
    .w1 {{ animation-delay: -1.3s; }} .w2 {{ animation-delay: -2.6s; }} .w3 {{ animation-delay: -3.9s; }}
    .guest {{ animation: guest 3s ease-in-out infinite; }}
    .beacon {{ animation: beacon 1.6s ease-in-out infinite; }}
    .sign {{ animation: neon 6s steps(1) infinite; }}
    .leaf {{ animation: leaf 4s ease-in-out infinite; transform-box: fill-box; transform-origin: 50% 100%; }}
    @keyframes leaf {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.12); }} }}
    @keyframes glow {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .45; }} }}
    @keyframes guest {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .6; }} }}
    @keyframes beacon {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .15; }} }}
    @keyframes neon {{ 0%, 100% {{ opacity: 1; }} 91% {{ opacity: .45; }} 93% {{ opacity: 1; }} 95% {{ opacity: .6; }} 97% {{ opacity: 1; }} }}
    {REDUCED_MOTION}
  </style>
  {night_air}
  {shell(theme, sections)}
  <rect x="{center - 1}" y="{roof_y - mast}" width="2" height="{mast}" fill="{theme["soft"]}" fill-opacity="0.8"/>
  {mast_lights}{beacon}
  {rooftop}
  {bloom}
  {''.join(cells)}
  {blade_sign(theme, name, hue, is_night, index)}
  <rect x="0" y="{GROUND_Y}" width="{WIDTH}" height="2" fill="{theme["ground"]}"/>
</svg>"""
