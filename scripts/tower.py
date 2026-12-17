"""One tower of the city: a building for one repo, taller with more stars.

Each tower has its own neon colour, its own crown (flat, stepped or a spire)
and a blade sign down its side. Every tower is a separate picture, so each
one can be a link. Flagship towers, the main projects, are two windows wider.

From December 1 to January 6 the city dresses up for Christmas: snow on every
roof and at every door, string lights under each roofline, a little tree on
the flat roofs and a gold star on top of each flagship.

The street is Kabukicho, so every tower carries shop signs across its front
in neon: karaoke, ramen, the free info centre, all-you-can-drink.
"""
from __future__ import annotations

import math
import random
from datetime import date
from html import escape

from city_config import HUES, THEMES
from drawing import JP, MONO, NEON, REDUCED_MOTION, SNOW, XMAS_BULBS, XMAS_GOLD, XMAS_GREEN, XMAS_RED, chuhai_can, is_christmas, scatter

ACTIVE_WITHIN_DAYS = 30
GARDEN_GREENS = ["#5fbf7a", "#3f9d63", "#2f7a4d"]

WIDTH, HEIGHT, GROUND_Y = 100, 352, 344
COLUMNS, PITCH, CELL, LEFT = 5, 14, 11, 8
FLAGSHIP_COLUMNS = 7   # flagships are this many windows wide; WIDTH grows to match
WALL_MARGIN = 3     # wall showing around the block of windows
DEPTH_RUN = 6       # how far the side wall runs to the right
DEPTH_RISE = 5      # and how far it climbs, which is also the roof's depth
MIN_ROWS, MAX_ROWS, MAX_ROWS_UNDER_SPIRE = 10, 18, 16
FLAGSHIP_MAX_ROWS = 19   # flagships rise above every other tower, and `lift` adds floors on top of that

HUE_SHARE, WARM_SHARE = 0.30, 0.11   # of all windows: lit in the tower's colour, lit warm
WARM_LIGHT = {"dark": "#ffe2b0", "light": "#e7b469"}

SIGN_SIZE = 11.5
SIGN_ADVANCE = SIGN_SIZE * 0.6 + 0.7   # one monospace letter and its spacing
SIGN_PLATE_X, SIGN_PLATE_WIDTH = 86, 13.5


# Kabukicho shop signs, two to a tower, handed out left to right.
SHOP_SIGNS = ["カラオケ", "無料案内所", "居酒屋", "ラーメン", "飲み放題", "パチンコ", "焼肉", "ゲーセン",
              "BAR", "漫画喫茶", "朝まで営業", "スナック", "焼鳥", "ホスト", "激安", "ネットカフェ",
              "カラオケ", "立ち飲み", "大衆酒場", "おでん", "麻雀", "ホテル", "餃子", "回転寿司"]


def sign_rows(rows: int, base_rows: int, is_flagship: bool, index: int) -> list[int]:
    """Which floors of the main block are covered by a shop sign instead of windows."""
    low = 2 + scatter(index, 11) % 3
    picks = [low]
    if is_flagship or rows >= 14:
        picks.append(min(base_rows - 2, low + 4 + scatter(index, 13) % 4))
    return [r for r in picks if 0 < r < base_rows - 1]


def shop_sign(theme_name: str, theme: dict, left: float, right: float, row: int, word: str, color: str, filled: bool, index: int, is_night: bool) -> str:
    """One neon shop sign across the front, the height of a floor."""
    y = GROUND_Y - (row + 1) * PITCH - 1
    width = right - left - 2
    size = 9.6
    room = width - 7
    natural = len(word) * (size if not word.isascii() else size * 0.62)
    fit = f' textLength="{room:.1f}" lengthAdjust="spacingAndGlyphs"' if natural > room else ""
    text = (
        f'x="{left + 1 + width / 2:.1f}" y="{y + 10.4:.1f}" text-anchor="middle" font-family="{JP}" '
        f'font-size="{size}" font-weight="700"{fit}'
    )
    plate = color if filled else theme["plate"]
    ink = theme["plate"] if filled else color
    glow = (
        f'<rect x="{left + 1}" y="{y}" width="{width}" height="{CELL + 2}" rx="1.6" fill="{color}" filter="url(#b)" opacity="{0.55 if filled else 0.35}"/>'
        if is_night else ""
    )
    flicker = f' class="sign" style="animation-delay:-{index * 1.3:.1f}s"' if index % 2 == 0 else ""
    bulbs = "".join(
        f'<circle class="tw tw{k % 3}" cx="{left + 2.5 + k * (width - 3) / 13:.1f}" cy="{yy:.1f}" r="0.75" fill="#fff6d0"/>'
        for k in range(14) for yy in (y + 1.4, y + CELL + 0.6)
    ) if filled else ""
    return (
        f'{glow}<g{flicker}><rect x="{left + 1}" y="{y}" width="{width}" height="{CELL + 2}" rx="1.6" fill="{plate}" stroke="{color}" stroke-width="1.2"/>'
        f'<text {text} fill="{ink}">{escape(word)}</text>{bulbs}</g>'
    )


def storefront(theme_name: str, theme: dict, left: float, right: float, hue: str, index: int, is_night: bool) -> str:
    """The ground floor is a shop: an awning, a lit front and a door. Three kinds take turns:
    a konbini, a ramen shop behind a red curtain with lanterns, and a bar."""
    top = GROUND_Y - PITCH - 1
    width = right - left
    kind = index % 3
    warm = "#ffe2b0" if is_night else "#fff1d6"
    glass = {0: "#eefaff" if is_night else "#ffffff", 1: warm, 2: "#ffb36b" if is_night else "#ffd7ad"}[kind]
    stripes = [hue, "#ffffff"] if kind != 1 else ["#c8202e", "#ffffff"]
    n = max(4, int(width // 7))
    awning = "".join(
        f'<path d="M{left + k * width / n:.1f} {top} h{width / n:.1f} v4 q{-width / n / 2:.1f} 2 {-width / n:.1f} 0 Z" fill="{stripes[k % 2]}"/>'
        for k in range(n)
    )
    front = f'<rect x="{left + 2}" y="{top + 5}" width="{width - 4}" height="{GROUND_Y - top - 5}" fill="{glass}"/>'
    door = f'<rect x="{left + width / 2 - 4:.1f}" y="{top + 6}" width="8" height="{GROUND_Y - top - 6}" fill="{theme["side"]}" fill-opacity="0.55"/>'
    extra = ""
    if kind == 0:
        extra = "".join(f'<rect x="{left + 4 + k * 5}" y="{top + 8}" width="3" height="2" fill="{["#ff8a3d", "#5fb4ff", "#6bd17f"][k % 3]}"/>' for k in range(int((width - 10) // 5)) if abs(left + 4 + k * 5 - (left + width / 2)) > 6)
    elif kind == 1:
        extra = (
            f'<rect x="{left + 3}" y="{top + 5}" width="{width - 6}" height="5" fill="#1d2a5c"/>'
            + "".join(f'<rect x="{left + 3 + k * (width - 6) / 4:.1f}" y="{top + 5}" width="0.8" height="5" fill="{glass}"/>' for k in range(1, 4))
            + "".join(f'<ellipse class="tw tw{k}" cx="{x:.1f}" cy="{top + 9}" rx="2.4" ry="3" fill="#ff3d3d"/>' for k, x in enumerate((left + 3, right - 3)))
        )
    else:
        extra = f'<circle class="tw" cx="{left + 6}" cy="{top + 9}" r="1.5" fill="#ff4fa3"/><circle class="tw tw1" cx="{right - 6}" cy="{top + 9}" r="1.5" fill="#4ff3ff"/>'
    spill = f'<ellipse cx="{(left + right) / 2:.1f}" cy="{GROUND_Y}" rx="{width / 2:.1f}" ry="5" fill="{glass}" filter="url(#b)" opacity="0.6"/>' if is_night else ""
    return f'{spill}{front}{door}{extra}{awning}'


def can_billboard(theme_name: str, theme: dict, left: float, right: float, roof_y: float, is_night: bool) -> str:
    """A rooftop billboard for a 9% lemon chuhai: one giant can and a cheers."""
    neon = NEON[theme_name]
    x0, x1 = left + 2, right + DEPTH_RUN - 2
    top, bottom = roof_y - 46, roof_y - 12
    posts = f'<path d="M{x0 + 8} {roof_y} V{bottom} M{x1 - 8} {roof_y} V{bottom}" stroke="{theme["soft"]}" stroke-width="2"/>'
    board = f'<rect x="{x0}" y="{top}" width="{x1 - x0}" height="{bottom - top}" rx="2" fill="{theme["plate"]}" stroke="{neon[1]}" stroke-width="1.4"/>'
    glow = f'<rect x="{x0}" y="{top}" width="{x1 - x0}" height="{bottom - top}" rx="2" fill="{neon[1]}" filter="url(#b)" opacity="0.4"/>' if is_night else ""
    words = (
        f'<text class="sign" x="{(x0 + x1) / 2 + 9:.1f}" y="{top + 19:.1f}" text-anchor="middle" font-family="{JP}" font-size="14" font-weight="800" fill="{neon[1]}">乾杯</text>'
        f'<text x="{(x0 + x1) / 2 + 9:.1f}" y="{bottom - 4:.1f}" text-anchor="middle" font-family="{MONO}" font-size="9" font-weight="700" fill="{neon[0]}">9% lemon</text>'
    )
    return f'{posts}{glow}{board}{chuhai_can(x0 + 13, bottom - 3, 28, -12)}{words}'


def columns_for(config: dict) -> int:
    return FLAGSHIP_COLUMNS if config.get("flagship") else COLUMNS


def width_for(columns: int) -> int:
    """The picture's width. The README sizes each tower by this, so every tower meets the street at the same height."""
    return WIDTH + (columns - COLUMNS) * PITCH


def tower_rows(stars: int, is_flagship: bool, crown: str, lift: int = 0) -> int:
    """Taller with more stars."""
    rows = MIN_ROWS + round(2.6 * math.log2(1 + stars)) + (3 if is_flagship else 0)
    if is_flagship:
        return max(MIN_ROWS, min(FLAGSHIP_MAX_ROWS, rows)) + lift
    return max(MIN_ROWS, min(MAX_ROWS_UNDER_SPIRE if crown == "spire" else MAX_ROWS, rows))


def is_active(pushed: str, today: date) -> bool:
    try:
        return (today - date.fromisoformat(pushed)).days <= ACTIVE_WITHIN_DAYS
    except ValueError:
        return False


def sections_for(crown: str, rows: int, columns: int = COLUMNS) -> list[tuple[int, int, int, int]]:
    """The blocks a tower is stacked from, bottom first: (first row, row after last, first column, last column)."""
    last = columns - 1
    if crown == "step":
        return [(0, rows - 2, 0, last), (rows - 2, rows, 1, last - 1)]
    if crown == "spire":
        return [(0, rows - 4, 0, last), (rows - 4, rows - 2, 1, last - 1), (rows - 2, rows, 2, last - 2)]
    return [(0, rows, 0, last)]


def block_edges(section: tuple[int, int, int, int]) -> tuple[float, float, float, float]:
    """A block's front wall as (left, right, top, bottom)."""
    first_row, end_row, first_col, last_col = section
    left = LEFT + first_col * PITCH - WALL_MARGIN
    right = LEFT + (last_col + 1) * PITCH - (PITCH - CELL) + WALL_MARGIN
    top = GROUND_Y - end_row * PITCH - WALL_MARGIN
    bottom = GROUND_Y if first_row == 0 else GROUND_Y - first_row * PITCH - WALL_MARGIN
    return left, right, top, bottom


def snow_cap(theme_name: str, left: float, right: float, top: float) -> str:
    """Snow lying on a roof, with a soft lip over the front edge and a few drips."""
    snow, shade = SNOW[theme_name]
    roof_y = top - DEPTH_RISE
    drips = "".join(
        f'<rect x="{left + 4 + k * 13 + scatter(int(left), int(top), k) % 5:.1f}" y="{top + 1}" width="2.4" height="{2.2 + scatter(k, int(right)) % 3:.1f}" rx="1.2" fill="{snow}"/>'
        for k in range(int((right - left - 6) // 13))
    )
    return (
        f'<path d="M{left - 1} {top + 0.6} L{left + DEPTH_RUN - 1} {roof_y - 1.8} H{right + DEPTH_RUN + 0.6} L{right + 1} {top + 0.6} Z" fill="{snow}"/>'
        f'<rect x="{left - 1.2}" y="{top - 0.8}" width="{right - left + 2.4}" height="3" rx="1.5" fill="{snow}"/>'
        f'<rect x="{left}" y="{top + 2}" width="{right - left}" height="0.8" fill="{shade}" fill-opacity="0.7"/>'
        f'{drips}'
    )


def shell(theme: dict, sections: list[tuple[int, int, int, int]], snowy_theme: str = "") -> str:
    """Front wall, side wall and roof of every block, drawn at a slant for depth.
    With a theme name in `snowy_theme`, every roof carries snow."""
    parts = []
    for section in sections:
        left, right, top, bottom = block_edges(section)
        roof_y = top - DEPTH_RISE
        parts.append(
            f'<path d="M{right} {top} L{right + DEPTH_RUN} {roof_y} V{bottom - DEPTH_RISE if bottom != GROUND_Y else bottom} L{right} {bottom} Z" fill="{theme["side"]}"/>'
            f'<path d="M{left} {top} L{left + DEPTH_RUN} {roof_y} H{right + DEPTH_RUN} L{right} {top} Z" fill="{theme["roof"]}"/>'
            f'<rect x="{left}" y="{top}" width="{right - left}" height="{bottom - top}" fill="{theme["body"]}"/>'
        )
        if snowy_theme:
            parts.append(snow_cap(snowy_theme, left, right, top))
    return "".join(parts)


def string_lights(sections: list[tuple[int, int, int, int]], theme: dict) -> str:
    """A string of coloured bulbs swagged under each roofline. One bulb in three twinkles."""
    parts = []
    bulb = 0
    for section in sections:
        left, right, top, _ = block_edges(section)
        y = top + 3.2
        spans = max(2, round((right - left) / 14))
        step = (right - left) / spans
        wire = f"M{left + 1} {y}" + "".join(f" Q{left + 1 + step * (k + 0.5):.1f} {y + 5} {left + 1 + step * (k + 1) - (2 if k == spans - 1 else 0):.1f} {y}" for k in range(spans))
        parts.append(f'<path d="{wire}" fill="none" stroke="{theme["side"]}" stroke-width="0.8"/>')
        for k in range(spans):
            for t in (0.3, 0.7):
                x = left + 1 + step * (k + t)
                sag = 5 * 4 * t * (1 - t) / 2 + 0.4   # where the curve sits at this point
                color = XMAS_BULBS[bulb % len(XMAS_BULBS)]
                twinkle = f' class="tw tw{bulb % 3}"' if bulb % 3 == 0 else ""
                parts.append(f'<circle{twinkle} cx="{x:.1f}" cy="{y + sag + 1.4:.1f}" r="1.7" fill="{color}"/>')
                bulb += 1
    return "".join(parts)


def roof_tree(left: float, right: float, roof_y: float) -> str:
    """A little Christmas tree on a flat roof, lit and topped with a star."""
    x = (left + right) / 2 + DEPTH_RUN / 2 - 4
    tiers = "".join(
        f'<path d="M{x - w} {roof_y - 4 - k * 6} L{x} {roof_y - 13 - k * 6} L{x + w} {roof_y - 4 - k * 6} Z" fill="{XMAS_GREEN}"/>'
        for k, w in enumerate([10, 8, 6])
    )
    bulbs = "".join(
        f'<circle class="tw tw{k % 3}" cx="{x + dx}" cy="{roof_y + dy}" r="1.3" fill="{XMAS_BULBS[k % 4]}"/>'
        for k, (dx, dy) in enumerate([(-5, -6), (4, -7), (-2, -12), (3, -14), (-3, -18), (1, -22)])
    )
    return (
        f'<rect x="{x - 1.6}" y="{roof_y - 5}" width="3.2" height="5" fill="#7a4a2a"/>'
        f'{tiers}{bulbs}{star(x, roof_y - 28, 3.4)}'
    )


def star(cx: float, cy: float, r: float, css_class: str = "") -> str:
    """A five-pointed gold star."""
    points = []
    for k in range(10):
        radius = r if k % 2 == 0 else r * 0.45
        angle = math.pi / 2 + k * math.pi / 5
        points.append(f"{cx + radius * math.cos(angle):.1f},{cy - radius * math.sin(angle):.1f}")
    klass = f' class="{css_class}"' if css_class else ""
    return f'<polygon{klass} points="{" ".join(points)}" fill="{XMAS_GOLD}"/>'


def ground_snow(theme_name: str, width: int) -> str:
    """A drift of snow along the foot of the tower."""
    snow, shade = SNOW[theme_name]
    lumps = "".join(
        f'<ellipse cx="{x + 6}" cy="{GROUND_Y}" rx="{8 + scatter(x, 3) % 4}" ry="{2.4 + scatter(x, 5) % 3 * 0.8:.1f}" fill="{snow}"/>'
        for x in range(-4, width, 11)
    )
    return f'{lumps}<rect x="0" y="{GROUND_Y - 0.5}" width="{width}" height="2.5" fill="{snow}"/><rect x="0" y="{GROUND_Y + 2}" width="{width}" height="1" fill="{shade}"/>'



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


def blade_sign(theme: dict, name: str, hue: str, is_night: bool, index: int, shift: float = 0) -> str:
    """The repo's name on a sign down the side wall. The plate is cut to the length of the name."""
    return f'<g transform="translate({shift} 0)">{blade_plate(theme, name, hue, is_night, index)}</g>' if shift else blade_plate(theme, name, hue, is_night, index)


def blade_plate(theme: dict, name: str, hue: str, is_night: bool, index: int) -> str:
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
    columns = columns_for(config)
    width = width_for(columns)
    festive = is_christmas(today)
    stars = int(stats.get("stars", 0))
    crown = "flat" if has_garden else config.get("crown", "flat")
    rows = tower_rows(stars, is_flagship, crown, int(config.get("lift", 0)))
    sections = sections_for(crown, rows, columns)

    base_rows = sections[0][1]
    signs_at = sign_rows(rows, base_rows, is_flagship, index)
    # Floors behind a shop sign have no windows, so a visitor's window never lands under one.
    slots = [(row, col) for first, end, c0, c1 in sections for row in range(first, end) for col in range(c0, c1 + 1)
             if row != 0 and not (row in signs_at and row < base_rows)]
    order = slots[:]
    random.Random(f"windows-{name}").shuffle(order)
    hue_count, warm_count = round(len(slots) * HUE_SHARE), round(len(slots) * WARM_SHARE)
    light_of = {slot: hue for slot in order[:hue_count]}
    light_of.update({slot: WARM_LIGHT[theme_name] for slot in order[hue_count:hue_count + warm_count]})
    guests = set(order[hue_count + warm_count:hue_count + warm_count + guest_windows])

    neon = NEON[theme_name]
    signs = "".join(
        shop_sign(theme_name, theme, *block_edges(sections[0])[:2], row, SHOP_SIGNS[(index * 2 + k) % len(SHOP_SIGNS)],
                  neon[(index * 2 + k) % len(neon)], (index + k) % 3 == 1, index + k, is_night)
        for k, row in enumerate(signs_at)
    )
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
    topper = ""
    if festive and is_flagship:
        # The main projects wear a star; the beacon, if lit, blinks at its heart.
        topper = (
            (f'<g filter="url(#b)" opacity="0.85">{star(center, roof_y - mast - 4, 7.5)}</g>' if is_night else "")
            + star(center, roof_y - mast - 4, 7.5, "topper")
            + (f'<circle class="beacon" cx="{center}" cy="{roof_y - mast - 3.4}" r="1.6" fill="#ffffff"/>' if active else "")
        )
        beacon = ""
    mast_lights = (
        f'<circle class="beacon" style="animation-delay:-.8s" cx="{center}" cy="{roof_y - 9}" r="1.6" fill="#ff5c5c"/>'
        if crown == "spire" else ""
    )
    if has_garden:
        rooftop = garden(top_left, top_right, roof_y)
    elif config.get("rooftop") == "can" and crown == "flat":
        rooftop = can_billboard(theme_name, theme, top_left, top_right, roof_y, is_night)
    elif crown == "flat" and festive:
        rooftop = roof_tree(top_left, top_right, roof_y)
    elif crown == "flat":
        rooftop = roof_kit(theme, index, top_left + WALL_MARGIN, top_right - WALL_MARGIN, roof_y)
    else:
        rooftop = ""

    night_air = (
        f'<rect y="{GROUND_Y - 150}" width="{width}" height="150" fill="url(#haze)"/>'
        f'<ellipse cx="{LEFT + columns * PITCH / 2 - 1}" cy="{GROUND_Y}" rx="{48 + (columns - COLUMNS) * 7}" ry="{rows * PITCH * 0.75:.0f}" fill="url(#up)"/>'
        if is_night else ""
    )
    lights = string_lights(sections, theme) if festive else ""
    light_bloom = f'<g filter="url(#b)" opacity="0.7">{lights}</g>' if festive and is_night else ""
    drift = ground_snow(theme_name, width) if festive else ""
    bloom = f'<g filter="url(#b)" opacity="0.8">{"".join(glows)}</g>' if is_night else ""
    label = ("Rooftop garden winner. " if has_garden else "") + f"{name}: {stars} star{'' if stars == 1 else 's'}" + (", updated this month" if active else "")
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{HEIGHT}" viewBox="0 0 {width} {HEIGHT}" role="img" aria-label="{escape(label)}">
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
    .tw {{ animation: twinkle 1.8s steps(2) infinite; }}
    .tw1 {{ animation-delay: -.6s; }} .tw2 {{ animation-delay: -1.2s; }}
    .topper {{ animation: topper 3s ease-in-out infinite; transform-box: fill-box; transform-origin: 50% 50%; }}
    @keyframes twinkle {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .3; }} }}
    @keyframes topper {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.14); }} }}
    @keyframes leaf {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.12); }} }}
    @keyframes glow {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .45; }} }}
    @keyframes guest {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .6; }} }}
    @keyframes beacon {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .15; }} }}
    @keyframes neon {{ 0%, 100% {{ opacity: 1; }} 91% {{ opacity: .45; }} 93% {{ opacity: 1; }} 95% {{ opacity: .6; }} 97% {{ opacity: 1; }} }}
    {REDUCED_MOTION}
  </style>
  {night_air}
  {shell(theme, sections, theme_name if festive else "")}
  <rect x="{center - 1}" y="{roof_y - mast}" width="2" height="{mast}" fill="{theme["soft"]}" fill-opacity="0.8"/>
  {mast_lights}{beacon}{topper}
  {rooftop}
  {bloom}
  {''.join(cells)}
  {signs}
  {storefront(theme_name, theme, *block_edges(sections[0])[:2], hue, index, is_night)}
  {light_bloom}{lights}
  {blade_sign(theme, name, hue, is_night, index, (columns - COLUMNS) * PITCH)}
  <rect x="0" y="{GROUND_Y}" width="{width}" height="2" fill="{theme["ground"]}"/>
  {drift}
</svg>"""
