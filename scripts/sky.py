"""The sky above the city: the headline in lights, tonight's moon, the season's
weather, a banner plane, and three rows of far-off buildings that drift past.

From December 1 to January 6 the snow turns to flakes, the far-off roofs
whiten and Santa's sleigh takes over from the plane to tow the banner.

The nearest row of buildings is cut out of the picture, so the page itself
shows through as their silhouette whatever theme the reader uses. It is
Kabukicho, so those buildings hang tall neon signs, and the far rows glow.
"""
from __future__ import annotations

import random
from datetime import date
from html import escape

from city_config import THEMES
from drawing import JP, MONO, NEON, REDUCED_MOTION, SANS, SNOW, XMAS_GOLD, XMAS_RED, chuhai_can, is_christmas, scatter
from pixelfont import pixel_cells

HEADLINE = "i like computers"
WIDTH, HEIGHT = 1200, 460
TEXT_LEFT = 64
HEADLINE_TOP = 100
HEADLINE_PITCH = 13

TAGLINE = ("Open source that earns. Reinforcement learning on Apple silicon.", "A coding agent you can leave running.")
SPOKEN = ("i like computers. ares builds repo.ing, open source that earns; metalpuffer, reinforcement learning on Apple silicon; "
          "and Recodeing, a coding agent you can leave running.")


# ----------------------------------------------------------------- weather
def season_of(today: date) -> str:
    """Northern-hemisphere seasons by calendar month."""
    return {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
            6: "summer", 7: "summer", 8: "summer"}.get(today.month, "autumn")


def is_celebration(today: date, joined: str) -> bool:
    """New Year's Day, or the anniversary of joining GitHub."""
    if (today.month, today.day) == (1, 1):
        return True
    try:
        start = date.fromisoformat(joined)
    except ValueError:
        return False
    return (today.month, today.day) == (start.month, start.day) and today.year > start.year


def weather(theme: dict, today: date, is_night: bool) -> tuple[str, str]:
    """Snow, petals, fireflies or leaves, depending on the season."""
    season = season_of(today)
    festive = is_christmas(today)
    drop = HEIGHT + 30
    pieces = []
    for i in range(44 if festive else 30):
        x = 30 + (i * 173) % 1140
        delay = (i * 0.83) % 11
        duration = 10 + (i * 7) % 7
        style = f"animation-delay:-{delay:.1f}s;animation-duration:{duration}s"
        if festive and i % 3 == 0:
            # A six-armed flake that turns as it falls.
            size = 4 + i % 4
            arms = "".join(f'<line x1="0" y1="{-size}" x2="0" y2="{size}" transform="rotate({a})"/>' for a in (0, 60, 120))
            pieces.append(
                f'<g transform="translate({x} -12)"><g class="fall" style="{style}"><g class="spin" stroke="#ffffff" stroke-opacity="0.9" stroke-width="1.5" stroke-linecap="round">{arms}</g></g></g>'
            )
        elif season == "winter" or festive:
            pieces.append(f'<circle class="fall" style="{style}" cx="{x}" cy="-10" r="{2 + i % 3}" fill="#ffffff" fill-opacity="0.85"/>')
        elif season == "spring":
            pieces.append(f'<ellipse class="fall sway" style="{style}" cx="{x}" cy="-10" rx="5" ry="2.6" fill="#ffb7c9" fill-opacity="0.9"/>')
        elif season == "autumn":
            color = [theme["accent"], "#e0a23a", "#b5462c"][i % 3]
            pieces.append(f'<path class="fall sway" style="{style}" d="M{x} -10 q7 -7 12 0 q-5 7 -12 0z" fill="{color}" fill-opacity="0.9"/>')
        else:
            y = 40 + (i * 59) % 240
            glow = "#ffe58a" if is_night else "#e09a1f"
            pieces.append(f'<circle class="fly" style="{style}" cx="{x}" cy="{y}" r="2.6" fill="{glow}"/>')
    q = drop / 4
    css = f"""
    .fall {{ animation: fall 11s linear infinite; }}
    .sway {{ animation-name: fallsway; }}
    .fly {{ animation: fly 6s ease-in-out infinite; }}
    .spin {{ animation: spin 7s linear infinite; }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
    @keyframes fall {{ from {{ transform: translateY(0); }} to {{ transform: translateY({drop}px); }} }}
    @keyframes fallsway {{ 0% {{ transform: translate(0, 0) rotate(0deg); }} 25% {{ transform: translate(26px, {q:.0f}px) rotate(60deg); }} 50% {{ transform: translate(-8px, {2 * q:.0f}px) rotate(140deg); }} 75% {{ transform: translate(22px, {3 * q:.0f}px) rotate(220deg); }} 100% {{ transform: translate(0, {drop}px) rotate(300deg); }} }}
    @keyframes fly {{ 0%, 100% {{ opacity: .1; transform: translate(0, 0); }} 50% {{ opacity: 1; transform: translate(14px, -10px); }} }}"""
    return "".join(pieces), css


def fireworks(theme: dict) -> tuple[str, str]:
    bursts = []
    for i, (x, y, color) in enumerate([(760, 80, theme["accent"]), (930, 150, theme["spark"]), (620, 60, "#ffe58a")]):
        rays = "".join(
            f'<line x1="0" y1="-8" x2="0" y2="-46" stroke="{color}" stroke-width="2.4" stroke-linecap="round" transform="rotate({angle})"/>'
            for angle in range(0, 360, 30)
        )
        bursts.append(f'<g transform="translate({x} {y})"><g class="burst" style="animation-delay:{i * 0.9:.1f}s">{rays}</g></g>')
    css = """
    .burst { opacity: 0; animation: burst 3.6s ease-out infinite; }
    @keyframes burst { 0% { opacity: 0; transform: scale(.1); } 12% { opacity: 1; } 55% { opacity: .9; transform: scale(1); } 100% { opacity: 0; transform: scale(1.15); } }"""
    return "".join(bursts), css


# -------------------------------------------------------------------- moon
SYNODIC_MONTH_DAYS = 29.530588853
KNOWN_NEW_MOON = date(2000, 1, 6)
MOON_X, MOON_Y, MOON_R = 1116, 54, 30
SUN_X, SUN_Y, SUN_R = 1000, 318, 84


def moon_phase(today: date) -> float:
    """0 at new moon, 0.5 at full moon, back towards 1 at the next new moon."""
    return ((today - KNOWN_NEW_MOON).days % SYNODIC_MONTH_DAYS) / SYNODIC_MONTH_DAYS


def moon(theme: dict, sky_color: str, today: date) -> str:
    """Tonight's moon, lit on the correct side by the correct amount."""
    cx, cy, r = MOON_X, MOON_Y, MOON_R
    phase = moon_phase(today)
    waxing = phase < 0.5
    # How far the shadow's edge bulges: r at new or full, 0 at the quarters.
    lit = phase * 2 if waxing else (1 - phase) * 2            # 0 dark .. 1 full
    bulge = abs(1 - 2 * lit) * r
    # Outer edge of the lit half, then the terminator back to the start.
    outer_sweep = 1 if waxing else 0
    inner_sweep = (0 if lit < 0.5 else 1) if waxing else (1 if lit < 0.5 else 0)
    lit_path = (
        f"M{cx} {cy - r} A{r} {r} 0 0 {outer_sweep} {cx} {cy + r} "
        f"A{bulge:.1f} {r} 0 0 {inner_sweep} {cx} {cy - r} Z"
    )
    craters = "".join(
        f'<circle cx="{cx + dx}" cy="{cy + dy}" r="{cr}" fill="{sky_color}" fill-opacity="0.13"/>'
        for dx, dy, cr in [(-9, -10, 5), (8, 5, 7), (-6, 12, 4), (12, -12, 3), (-17, 2, 3)]
    )
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{sky_color}"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{theme["orb"]}" fill-opacity="0.09"/>'
        f'<clipPath id="lit"><path d="{lit_path}"/></clipPath>'
        f'<path d="{lit_path}" fill="{theme["orb"]}"/><g clip-path="url(#lit)">{craters}</g>'
    )


# ------------------------------------------------------------------- plane
BANNER_TEXT = "tokenize your repo · repo.ing"
XMAS_BANNER_TEXT = "merry xmas from kabukicho · repo.ing"
BANNER_SLICE = 10.5     # width of one strip of cloth; every letter gets its own strip
BANNER_HEIGHT = 26
BANNER_GAP = 76         # from the plane's middle back to the banner's leading edge
BANNER_FLUTTER = 3.4    # how far the free end of the banner swings, in pixels
PLANE_LANE_Y = 36
PLANE_SPEED = 35        # pixels a second
FLIGHT_LEAD = 60        # how far left of the picture the plane starts


def banner_length(message: str = BANNER_TEXT) -> float:
    """One strip per letter plus a blank strip at each end."""
    return (len(message) + 2) * BANNER_SLICE


def banner(theme: dict, message: str = BANNER_TEXT, cloth_color: str = "") -> str:
    """The towed banner, cut into strips that ripple from the pole to the tail.

    The cloth is sized from the words, one letter to a strip, so the message
    always fits whatever font the viewer's device picks.
    """
    half = BANNER_HEIGHT / 2
    strips = len(message) + 2
    cloth_color = cloth_color or theme["accent"]
    parts = []
    for k in range(strips):
        right = -BANNER_GAP - k * BANNER_SLICE
        left = right - BANNER_SLICE
        swing = BANNER_FLUTTER * k / (strips - 1)
        style = f"--a:{swing:.2f};animation-delay:-{k * 0.09:.2f}s"
        if k == strips - 1:
            # The free end is cut into a swallowtail.
            cloth = (
                f'<path d="M{right + 0.4:.1f} {-half} L{left - 9:.1f} {-half} L{left - 1:.1f} 0 '
                f'L{left - 9:.1f} {half} L{right + 0.4:.1f} {half} Z" fill="{cloth_color}"/>'
            )
        else:
            cloth = f'<rect x="{left - 0.4:.1f}" y="{-half}" width="{BANNER_SLICE + 0.8:.1f}" height="{BANNER_HEIGHT}" fill="{cloth_color}"/>'
        trim = (
            f'<rect x="{left - 0.4:.1f}" y="{-half + 2.5}" width="{BANNER_SLICE + 0.8:.1f}" height="1.2" fill="#ffffff" fill-opacity="0.35"/>'
            f'<rect x="{left - 0.4:.1f}" y="{half - 3.7}" width="{BANNER_SLICE + 0.8:.1f}" height="1.2" fill="#ffffff" fill-opacity="0.35"/>'
        )
        letter = message[len(message) - k] if 1 <= k <= len(message) else " "
        text = (
            f'<text x="{(left + right) / 2:.1f}" y="5.2" text-anchor="middle" font-family="{MONO}" font-size="15" font-weight="700" fill="#ffffff">{escape(letter)}</text>'
            if letter != " " else ""
        )
        parts.append(f'<g class="cloth" style="{style}">{cloth}{trim}{text}</g>')
    pole = f'<line x1="{-BANNER_GAP}" y1="{-half - 2}" x2="{-BANNER_GAP}" y2="{half + 2}" stroke="{theme["orb"]}" stroke-width="2" stroke-linecap="round"/>'
    ropes = (
        f'<path d="M-34 0 L{-BANNER_GAP + 18} 0 M{-BANNER_GAP} {-half} L{-BANNER_GAP + 18} 0 L{-BANNER_GAP} {half}" '
        f'fill="none" stroke="{theme["soft"]}" stroke-width="1.1" stroke-linejoin="round"/>'
    )
    return "".join(parts) + pole + ropes


def plane(theme: dict) -> str:
    """A small high-wing plane that crosses the sky towing the banner."""
    body, trim, glass = theme["orb"], theme["accent"], theme["spark"]
    craft = (
        # tail fin and tailplane
        f'<path d="M-33 -3 L-43 -19 L-31 -19 L-19 -8 Z" fill="{trim}"/>'
        f'<rect x="-42" y="-4.5" width="15" height="3.2" rx="1.6" fill="{theme["soft"]}"/>'
        # landing gear
        f'<path d="M9 7 L13 15 M-27 5 L-30 9" stroke="{theme["soft"]}" stroke-width="1.6" stroke-linecap="round"/>'
        f'<circle cx="13.5" cy="16" r="3.4" fill="{theme["near"]}" stroke="{theme["soft"]}" stroke-width="1.2"/>'
        f'<circle cx="-30.5" cy="10" r="1.7" fill="{theme["near"]}" stroke="{theme["soft"]}" stroke-width="0.9"/>'
        # fuselage, stripe, cockpit glass
        f'<path d="M-35 -3 C-20 -9 8 -11 25 -7 Q36 -4 36 1 Q34 7 20 8 L-8 8 Q-26 6 -35 -3 Z" fill="{body}"/>'
        f'<path d="M-30 -1 C-14 -3 12 -2 35 1 Q34.5 3 33.5 4 C12 2 -12 2 -27 2 Z" fill="{trim}"/>'
        f'<path d="M3 -9 L17 -8.2 Q22 -6 23 -3.4 L3 -3.4 Z" fill="{glass}" fill-opacity="0.9"/>'
        # wing on top, with its strut
        f'<path d="M4 -10 L11 3 M17 -10 L13 3" stroke="{theme["soft"]}" stroke-width="1.2"/>'
        f'<rect x="-9" y="-15" width="33" height="4.6" rx="2.3" fill="{trim}"/>'
        f'<rect x="-9" y="-15" width="33" height="1.6" rx="0.8" fill="#ffffff" fill-opacity="0.35"/>'
        # spinner, and the propeller as a spinning blade over a faint disc
        f'<ellipse cx="39" cy="0" rx="1.8" ry="15" fill="{body}" fill-opacity="0.16"/>'
        f'<ellipse class="prop" cx="39" cy="0" rx="1.5" ry="15" fill="{body}" fill-opacity="0.8"/>'
        f'<path d="M35 -3.4 Q41 0 35 3.4 Z" fill="{trim}"/>'
        f'<circle class="shiplight" cx="-37" cy="-19" r="2.1" fill="{trim}"/>'
    )
    return f'<g class="ship"><g class="shipbob">{banner(theme)}{craft}</g></g>'


def reindeer(x: float, y: float, delay: float, lead: bool) -> str:
    """One reindeer at a gallop. The lead one has the red nose."""
    coat, tan = "#9a6440", "#e6cfa8"
    legs = (
        f'<g class="legs" style="animation-delay:-{delay:.2f}s" stroke="{coat}" stroke-width="1.9" stroke-linecap="round">'
        f'<path d="M-9 3 l-4 7 M6 3 l5 6"/></g>'
        f'<g class="legs" style="animation-delay:-{delay + 0.18:.2f}s" stroke="{coat}" stroke-width="1.9" stroke-linecap="round">'
        f'<path d="M-6 3 l2 7 M9 3 l-2 7"/></g>'
    )
    nose = (
        f'<circle cx="19.6" cy="-9.4" r="4.2" fill="{XMAS_RED}" fill-opacity="0.35" class="nose"/>'
        f'<circle cx="19.6" cy="-9.4" r="1.9" fill="#ff2e3e" class="nose"/>'
        if lead else f'<circle cx="19.4" cy="-9.4" r="1.1" fill="#2a1a12"/>'
    )
    return (
        f'<g transform="translate({x} {y})">{legs}'
        f'<path d="M-12 -3 l-4 -3 l1 4 Z" fill="{tan}"/>'
        f'<rect x="-12" y="-5" width="23" height="9" rx="4.5" fill="{coat}"/>'
        f'<path d="M6 -3 L11 -12 L17 -12.5 L20 -9.5 L14 -7.5 L12 -1 Z" fill="{coat}"/>'
        f'<path d="M13 -12 l-2 -6 m1 3 l-3.5 -1.5 M15.5 -12.5 l1.5 -6 m-0.6 3 l3.5 -1.4" fill="none" stroke="{tan}" stroke-width="1.3" stroke-linecap="round"/>'
        f'<rect x="-2" y="-5" width="3" height="9" fill="{XMAS_RED}"/><circle cx="-0.5" cy="4.5" r="1.4" fill="{XMAS_GOLD}"/>'
        f'{nose}</g>'
    )


def sleigh(theme: dict) -> str:
    """Santa's sleigh and two reindeer, towing a Christmas banner in place of the plane."""
    skin, white = "#f2c6a0", "#ffffff"
    reins = f'<path d="M8 -6 Q22 -1 36 -3 M36 -3 Q50 0 66 -3" fill="none" stroke="{XMAS_GOLD}" stroke-width="1" stroke-opacity="0.9"/>'
    craft = (
        # the sack of presents, then Santa, then the sleigh's body in front of them both
        f'<path d="M-35 -9 Q-38 -22 -30 -24 Q-27 -27 -24 -24 Q-18 -21 -21 -9 Z" fill="#c8954f"/>'
        f'<rect x="-31" y="-20" width="6" height="6" fill="{XMAS_RED}"/><rect x="-28.6" y="-20" width="1.2" height="6" fill="{XMAS_GOLD}"/>'
        f'<rect x="-17" y="-17" width="12" height="12" rx="4" fill="{XMAS_RED}"/>'
        f'<circle cx="-10" cy="-20" r="3.4" fill="{skin}"/>'
        f'<path d="M-14 -20 Q-10 -12 -6 -20 Q-8 -16.5 -10 -16.5 Q-12 -16.5 -14 -20 Z" fill="{white}"/>'
        f'<path d="M-14.5 -22 L-6 -22 L-12.5 -30 Z" fill="{XMAS_RED}"/><circle cx="-12.8" cy="-30" r="1.8" fill="{white}"/>'
        f'<rect x="-15" y="-23.2" width="9.6" height="2.4" rx="1.2" fill="{white}"/>'
        f'<path d="M-4 -12 L1 -17" stroke="{skin}" stroke-width="2.2" stroke-linecap="round"/>{chuhai_can(2, -16, 9, 20)}'
        f'<path d="M-37 -12 L-33 6 L3 6 Q11 6 11 -2 Q11 -7 7 -7 Q4 -7 4 -4 Q4 -1 0 -1 L-21 -1 L-25 -12 Z" fill="{XMAS_RED}"/>'
        f'<path d="M-35.5 -5 L-21.8 -5 M-33 2 H3" stroke="{XMAS_GOLD}" stroke-width="1.4" stroke-linecap="round"/>'
        f'<path d="M-30 6 v5 M-4 6 v5 M-38 11 H6 Q14 11 14 4" fill="none" stroke="{XMAS_GOLD}" stroke-width="2" stroke-linecap="round"/>'
    )
    deer = reindeer(34, 2, 0.0, False) + reindeer(64, 1, 0.3, True)
    return (
        f'<g class="ship"><g class="shipbob">{banner(theme, XMAS_BANNER_TEXT, XMAS_RED)}{reins}{craft}{deer}</g></g>'
    )


# ------------------------------------------------------- far-off buildings
# (colour key, lowest roofline, highest roofline, narrowest, widest, seconds to drift one picture-width)
DRIFTING_ROWS = [("far", 356, 286, 34, 86, 320), ("mid", 398, 326, 26, 64, 210)]
NEAR_ROW = (432, 362, 22, 58)
WINDOW_COLORS = ["#ffd9a0", "#ffe9c4", "#ffb38a", "#9fe3f5"]


def roofline(seed: int, low: float, high: float, narrow: int, wide: int) -> list[tuple[float, float, float]]:
    """One picture-width of buildings standing edge to edge, as (x, top, width).

    Seeded by name, so every run draws the same skyline. Most buildings are
    low and a few stand tall, which is what makes a roofline read as a city.
    """
    rng = random.Random(f"roofline-{seed}")
    buildings = []
    x = 0.0
    while x < WIDTH:
        span = min(rng.randint(narrow, wide), WIDTH - x)
        if WIDTH - x - span < narrow:
            span = WIDTH - x          # the last building closes the row exactly
        top = low - (low - high) * rng.random() ** 1.8
        buildings.append((x, top, span))
        x += span
    return buildings


def drifting_row(theme: dict, index: int, spec: tuple, snowy: bool = False, neon: list[str] | None = None) -> str:
    """A row drawn twice side by side, so it can slide one width and loop without a seam.
    Given `neon` colours, some buildings show a strip of sign light."""
    key, low, high, narrow, wide, _seconds = spec
    shapes = []
    caps = []
    glows = []
    for i, (x, top, span) in enumerate(roofline(index + 1, low, high, narrow, wide)):
        for shift in (0, WIDTH):
            shapes.append(f'<rect x="{x + shift:.0f}" y="{top:.0f}" width="{span + 0.6:.1f}" height="{HEIGHT - top:.0f}"/>')
            if snowy:
                caps.append(f'<rect x="{x + shift + 1:.0f}" y="{top - 1.5:.1f}" width="{span - 1.4:.1f}" height="3" rx="1.5"/>')
            if scatter(index, i, 4) < 24 and span > 30:
                shapes.append(f'<rect x="{x + shift + span / 2 - 0.9:.1f}" y="{top - 18:.0f}" width="1.8" height="18"/>')
            elif scatter(index, i, 6) < 20 and span > 40:
                shapes.append(f'<rect x="{x + shift + 8:.0f}" y="{top - 9:.0f}" width="{span - 16:.0f}" height="9"/>')
            if neon and scatter(index, i, 8) < 55:
                color = neon[scatter(i, index, 3) % len(neon)]
                tall = 12 + scatter(i, 2) % 14
                glows.append(f'<rect class="st st{i % 3}" x="{x + shift + 4 + scatter(i, 5) % max(1, int(span) - 10):.0f}" y="{top + 5:.0f}" width="3" height="{tall}" rx="1" fill="{color}"/>')
    snow = f'<g fill="#ffffff" fill-opacity="{0.5 + index * 0.2:.1f}">{"".join(caps)}</g>' if caps else ""
    lit = f'<g opacity="{0.55 + index * 0.25:.2f}">{"".join(glows)}</g>' if glows else ""
    return f'<g class="pan pan{index}"><g fill="{theme[key]}">{"".join(shapes)}</g>{snow}{lit}</g>'


# Words on the tall signs that hang off the nearest buildings, read top to bottom.
TALL_SIGNS = ["カラオケ", "酒場", "ラーメン", "ホテル", "焼肉", "スナック", "麻雀", "BAR", "居酒屋", "ゲーム", "寿司", "案内所", "バー", "酒", "湯"]


def tall_sign(x: float, top: float, word: str, color: str, plate: str, is_night: bool, n: int) -> str:
    """A vertical neon sign, one character under the next."""
    size = 10 if not word.isascii() else 8
    height = len(word) * (size + 1) + 6
    glyphs = "".join(
        f'<text x="{x + 6.5:.1f}" y="{top + 4 + (k + 1) * (size + 1) - 1.5:.1f}" text-anchor="middle" font-family="{JP}" font-size="{size}" font-weight="700" fill="{plate}">{escape(ch)}</text>'
        for k, ch in enumerate(word)
    )
    glow = f'<rect x="{x}" y="{top}" width="13" height="{height}" rx="2" fill="{color}" filter="url(#neon)" opacity="0.6"/>' if is_night else ""
    return f'{glow}<g class="st st{n % 3}" style="animation-duration:{5 + n % 4}s"><rect x="{x}" y="{top}" width="13" height="{height}" rx="2" fill="{color}"/>{glyphs}</g>'


def near_row(is_night: bool, snow: str = "", neon: list[str] | None = None, plate: str = "#0b0918") -> tuple[str, str]:
    """The closest buildings, as (the shapes to cut out of the picture, their lit windows and signs).
    Given a colour in `snow`, each roof gets a cap of it, drawn over the cut-out."""
    low, high, narrow, wide = NEAR_ROW
    cut, lights = [], []
    signs = []
    for i, (x, top, span) in enumerate(roofline(7, low, high, narrow, wide)):
        room = int((HEIGHT - top - 12) // 11)
        if neon and span > 20 and room >= 2 and scatter(7, i, 12) < 85:
            fits = [w for w in TALL_SIGNS if len(w) <= room]
            word = fits[i % len(fits)]
            signs.append(tall_sign(x + 4 + scatter(i, 4) % max(1, int(span) - 20), top + 6, word, neon[i % len(neon)], plate, is_night, i))
        cut.append(f'<rect x="{x:.0f}" y="{top:.0f}" width="{span + 0.6:.1f}" height="{HEIGHT - top + 1:.0f}"/>')
        if snow:
            lights.append(f'<rect x="{x + 0.5:.0f}" y="{top - 2:.0f}" width="{span - 0.4:.1f}" height="3.5" rx="1.6" fill="{snow}" fill-opacity="0.92"/>')
        if scatter(7, i, 4) < 26 and span > 26:
            cut.append(f'<rect x="{x + span / 2 - 1:.1f}" y="{top - 22:.0f}" width="2" height="22"/>')
        if not is_night:
            continue
        for row in range(int((HEIGHT - top - 10) // 9)):
            for col in range(int((span - 8) // 8)):
                if scatter(i, row, col, 9) < 22:
                    blink = f' class="st st{(row + col) % 3}"' if scatter(i, col, row, 5) < 26 else ""
                    color = WINDOW_COLORS[scatter(i, row, col, 2) % len(WINDOW_COLORS)]
                    lights.append(f'<rect{blink} x="{x + 5 + col * 8:.0f}" y="{top + 7 + row * 9:.0f}" width="3.6" height="4.6" rx="0.8" fill="{color}"/>')
    return "".join(cut), "".join(lights) + "".join(signs)


HOTEL_X, HOTEL_TOP, HOTEL_W = 1128, 236, 44   # a made-up, very narrow business hotel on the right of the skyline


def business_hotel(theme: dict, is_night: bool, snow: str = "") -> str:
    """Hotel Kikka: tall, thin, every room the same, a red sign on the roof and 空室 lit at the door."""
    x, top, w = HOTEL_X, HOTEL_TOP, HOTEL_W
    body = "#1a1830" if is_night else "#f3ece2"
    trim = "#2c2946" if is_night else "#ddd2c2"
    lit, dark = ("#ffd98a", "#232040") if is_night else ("#fff7e6", "#b9c4d6")
    floors = int((HEIGHT - top - 34) // 9)
    rooms = []
    for f in range(floors):
        for c in range(3):
            on = scatter(f, c, 31) % 100 < (58 if is_night else 30)
            blink = f' class="st st{(f + c) % 3}"' if on and scatter(c, f, 5) % 9 == 0 else ""
            rooms.append(f'<rect{blink} x="{x + 9 + c * 11}" y="{top + 30 + f * 9}" width="7" height="5" rx="0.6" fill="{lit if on else dark}"/>')
    # one guest at the window with a can, one TV on
    guest_f = floors // 3
    gy = top + 30 + guest_f * 9
    guest = (
        f'<rect x="{x + 20}" y="{gy}" width="7" height="5" rx="0.6" fill="{lit}"/>'
        f'<circle cx="{x + 23.5}" cy="{gy + 2}" r="1.3" fill="#1d1a24"/><rect x="{x + 22.3}" y="{gy + 3.1}" width="2.4" height="1.9" fill="#1d1a24"/>'
        f'<rect x="{x + 25}" y="{gy + 1.2}" width="1.2" height="2" fill="#d6dbe3"/>'
    )
    tv_y = top + 30 + (floors // 2 + 2) * 9
    tv = f'<rect class="tv" x="{x + 9}" y="{tv_y}" width="7" height="5" rx="0.6" fill="#7fb6ff"/>' if is_night else ""
    strip = (
        f'<rect x="{x + 1.5}" y="{top + 28}" width="5" height="{floors * 9 - 2}" fill="#c8202e"/>'
        + "".join(f'<text x="{x + 4}" y="{top + 37 + k * 9}" text-anchor="middle" font-family="ui-monospace, monospace" font-size="6.5" font-weight="800" fill="#ffffff">{ch}</text>' for k, ch in enumerate("HOTEL"))
    )
    crown_glow = f'<rect x="{x - 3}" y="{top - 3}" width="{w + 6}" height="22" rx="3" fill="#ff2a3c" filter="url(#neon)" opacity="0.65"/>' if is_night else ""
    crown = (
        f'{crown_glow}<rect x="{x + 1}" y="{top + 18}" width="2" height="8" fill="{trim}"/><rect x="{x + w - 3}" y="{top + 18}" width="2" height="8" fill="{trim}"/>'
        f'<rect x="{x - 1}" y="{top}" width="{w + 2}" height="18" rx="1.5" fill="#d81e2c"/>'
        f'<text x="{x + w / 2}" y="{top + 13}" text-anchor="middle" font-family="ui-monospace, monospace" font-size="10.5" font-weight="900" letter-spacing="0.5" fill="#ffffff">KIKKA</text>'
    )
    vacancy_glow = f'<rect x="{x + 9}" y="{HEIGHT - 26}" width="28" height="11" rx="2" fill="#4fff8f" filter="url(#neon)" opacity="0.5"/>' if is_night else ""
    vacancy = (
        f'{vacancy_glow}<rect x="{x + 10}" y="{HEIGHT - 25}" width="26" height="9" rx="1.5" fill="#0d3b25"/>'
        f'<text x="{x + 23}" y="{HEIGHT - 18.2}" text-anchor="middle" font-family="{JP}" font-size="7" font-weight="800" fill="#6bff8f">空室あり</text>'
    )
    cap = f'<rect x="{x - 2}" y="{top - 3}" width="{w + 4}" height="4" rx="2" fill="{snow}"/>' if snow else ""
    return (
        f'<g><rect x="{x}" y="{top + 18}" width="{w}" height="{HEIGHT - top - 18}" fill="{body}"/>'
        f'<rect x="{x + w - 4}" y="{top + 18}" width="4" height="{HEIGHT - top - 18}" fill="{trim}"/>'
        f'{"".join(rooms)}{guest}{tv}{strip}{crown}{vacancy}{cap}</g>'
    )


SCREEN_TEXT = "repo.ing ★ metalpuffer ★ Recodeing ★ 乾杯 ★ "
SCREEN_RUN = 290   # width of one pass of the words; the scroll loops after exactly this


def big_screen(is_night: bool) -> tuple[str, str]:
    """A big video screen on the widest near building, scrolling the main projects. Returns (defs, drawing)."""
    low, high, narrow, wide = NEAR_ROW
    x, top, span = max((b for b in roofline(7, low, high, narrow, wide) if 300 < b[0] < 900 and HEIGHT - b[1] > 40), key=lambda b: b[2])
    sx, sy, sw, sh = x + 4, top + 6, max(40, span - 8), 20
    run = "".join(
        f'<text x="{k * SCREEN_RUN}" y="{sy + 14.5}" textLength="{SCREEN_RUN - 6}" lengthAdjust="spacingAndGlyphs" font-family="{JP}" font-size="13" font-weight="800" fill="#ffffff">{escape(SCREEN_TEXT.strip())}</text>'
        for k in range(4)
    )
    glow = f'<rect x="{sx - 2}" y="{sy - 2}" width="{sw + 4}" height="{sh + 4}" fill="#4ff3ff" filter="url(#neon)" opacity="0.5"/>' if is_night else ""
    defs = f'<clipPath id="scr"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}"/></clipPath>'
    drawing = (
        f'{glow}<rect x="{sx - 1.5}" y="{sy - 1.5}" width="{sw + 3}" height="{sh + 3}" rx="1.5" fill="#2a2a3a"/>'
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="#0b2a5c"/>'
        f'<g clip-path="url(#scr)"><g class="scroll" style="--x:{sx}px">{run}</g></g>'
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#scanlines)"/>'
    )
    return defs, drawing


# --------------------------------------------------------------------- sky
def sky(theme_name: str, today: date, joined: str) -> str:
    theme = THEMES[theme_name]
    is_night = theme_name == "dark"
    top, upper, lower, horizon = theme["sky"]
    headline, end_x = pixel_cells(HEADLINE, TEXT_LEFT, HEADLINE_TOP, HEADLINE_PITCH, theme["ink"])
    bloom, _ = pixel_cells(HEADLINE, TEXT_LEFT, HEADLINE_TOP, HEADLINE_PITCH, theme["accent"], css_class="")
    headline_bottom = HEADLINE_TOP + 7 * HEADLINE_PITCH
    stars = "".join(
        f'<circle class="st st{i % 3}" cx="{(i * 197 + 40) % WIDTH}" cy="{12 + (i * 83) % 268}" '
        f'r="{0.9 + (i % 4) * 0.42:.2f}" fill="{theme["orb"]}"/>'
        for i in range(84)
    ) if is_night else ""
    drifting = (
        # Night: slow aurora ribbons. Dawn: soft clouds.
        f'<g filter="url(#blur)" opacity="0.55">'
        f'<ellipse class="au au1" cx="840" cy="84" rx="380" ry="40" fill="{theme["spark"]}"/>'
        f'<ellipse class="au au2" cx="1010" cy="150" rx="300" ry="30" fill="{theme["accent"]}"/>'
        f'<ellipse class="au au3" cx="640" cy="44" rx="280" ry="24" fill="#9b8cff"/></g>'
        if is_night else
        f'<g filter="url(#blur)" opacity="0.9">'
        f'<ellipse class="au au1" cx="880" cy="96" rx="240" ry="30" fill="#ffffff"/>'
        f'<ellipse class="au au2" cx="1050" cy="176" rx="200" ry="24" fill="#ffffff"/>'
        f'<ellipse class="au au3" cx="640" cy="52" rx="180" ry="18" fill="#ffffff"/></g>'
    )
    shooting = (
        f'<g class="sh sh1"><line x1="0" y1="0" x2="-110" y2="-32" stroke="{theme["orb"]}" stroke-width="2.4" stroke-linecap="round" stroke-opacity="0.9"/></g>'
        f'<g class="sh sh2"><line x1="0" y1="0" x2="-80" y2="-23" stroke="{theme["spark"]}" stroke-width="1.8" stroke-linecap="round" stroke-opacity="0.9"/></g>'
        if is_night else ""
    )
    orb = (
        moon(theme, top, today)
        if is_night else
        f'<circle class="sun" cx="{SUN_X}" cy="{SUN_Y}" r="{SUN_R}" fill="{theme["orb"]}"/>'
    )
    halo_x, halo_y, halo_r = (MOON_X, MOON_Y, 170) if is_night else (SUN_X, SUN_Y, 230)
    festive = is_christmas(today)
    falling, falling_css = weather(theme, today, is_night)
    party, party_css = fireworks(theme) if is_celebration(today, joined) else ("", "")
    neon = NEON[theme_name]
    rows = "".join(drifting_row(theme, i, spec, festive, neon) for i, spec in enumerate(DRIFTING_ROWS))
    pan_css = " ".join(f".pan{i} {{ animation-duration: {spec[5]}s; }}" for i, spec in enumerate(DRIFTING_ROWS))
    cutout, city_lights = near_row(is_night, SNOW[theme_name][0] if festive else "", neon, theme["plate"])
    screen_defs, screen = big_screen(is_night)
    hotel = business_hotel(theme, is_night, SNOW[theme_name][0] if festive else "")
    # The plane starts with its nose off the left edge and leaves once the banner's tail has cleared the right.
    flight_end = round(WIDTH + BANNER_GAP + banner_length(XMAS_BANNER_TEXT if festive else BANNER_TEXT) + 40)
    lead = FLIGHT_LEAD + (40 if festive else 0)   # the reindeer run further ahead than the plane's nose
    flight_seconds = round((flight_end + lead) / PLANE_SPEED)
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{SPOKEN}">
  <title>i like computers</title>
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{top}"/><stop offset="0.42" stop-color="{upper}"/>
      <stop offset="0.72" stop-color="{lower}"/><stop offset="0.93" stop-color="{horizon}"/>
    </linearGradient>
    <linearGradient id="haze" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{horizon}" stop-opacity="0"/><stop offset="1" stop-color="{horizon}" stop-opacity="{0.55 if is_night else 0.5}"/>
    </linearGradient>
    <mask id="m">
      <rect width="{WIDTH}" height="{HEIGHT + 40}" rx="22" fill="#fff"/>
      <g fill="#000">{cutout}</g>
    </mask>
    <filter id="blur" x="-30%" y="-200%" width="160%" height="500%"><feGaussianBlur stdDeviation="28"/></filter>
    <filter id="bloom" x="-10%" y="-60%" width="120%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>
    {screen_defs}
    <pattern id="scanlines" width="4" height="2" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000000" fill-opacity="0.25"/></pattern>
    <filter id="neon" x="-150%" y="-40%" width="400%" height="180%"><feGaussianBlur stdDeviation="5"/></filter>
    <radialGradient id="halo" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{theme["glow"]}" stop-opacity="0.62"/><stop offset="1" stop-color="{theme["glow"]}" stop-opacity="0"/></radialGradient>
  </defs>
  <style>
    .px {{ animation: appear .5s ease-out both, sweep 7s ease-in-out infinite; }}
    .ship {{ animation: cross {flight_seconds}s linear infinite; }}
    .shipbob {{ animation: shipbob 5s ease-in-out infinite; }}
    .cloth {{ animation: flutter 1.5s ease-in-out infinite; }}
    .prop {{ animation: prop .16s linear infinite; transform-box: fill-box; transform-origin: 50% 50%; }}
    .shiplight {{ animation: twinkle 1.4s ease-in-out infinite; }}
    .legs {{ animation: gallop .5s ease-in-out infinite alternate; transform-box: fill-box; transform-origin: 50% 0; }}
    .nose {{ animation: twinkle 1.2s ease-in-out infinite; }}
    @keyframes gallop {{ from {{ transform: rotate(-18deg); }} to {{ transform: rotate(18deg); }} }}
    .pan {{ animation: pan linear infinite; }} {pan_css}
    .glowpulse {{ animation: glowpulse 7s ease-in-out infinite; }}
    .scroll {{ animation: scroll 14s linear infinite; }}
    .tv {{ animation: tv 1.7s steps(4) infinite; }}
    @keyframes tv {{ 0% {{ fill: #7fb6ff; }} 25% {{ fill: #b6ffd9; }} 50% {{ fill: #ffffff; }} 75% {{ fill: #6f8fff; }} }}
    @keyframes scroll {{ from {{ transform: translateX(var(--x)); }} to {{ transform: translateX(calc(var(--x) - {SCREEN_RUN}px)); }} }}
    @keyframes appear {{ from {{ opacity: 0; transform: translateY(-10px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes cross {{ from {{ transform: translate(-{lead}px, {PLANE_LANE_Y}px); }} to {{ transform: translate({flight_end}px, {PLANE_LANE_Y - 3}px); }} }}
    @keyframes shipbob {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(3px); }} }}
    @keyframes flutter {{ 0%, 100% {{ transform: translateY(calc(var(--a) * -1px)); }} 50% {{ transform: translateY(calc(var(--a) * 1px)); }} }}
    @keyframes prop {{ 0%, 100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(.12); }} }}
    @keyframes pan {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-{WIDTH}px); }} }}
    @keyframes glowpulse {{ 0%, 14%, 100% {{ opacity: {0.5 if is_night else 0.28}; }} 6% {{ opacity: {0.85 if is_night else 0.5}; }} }}
    .st {{ animation: twinkle 4s ease-in-out infinite; }}
    .st1 {{ animation-delay: -1.4s; }} .st2 {{ animation-delay: -2.7s; }}
    .au {{ animation: drift 18s ease-in-out infinite alternate; }}
    .au2 {{ animation-duration: 24s; animation-direction: alternate-reverse; }} .au3 {{ animation-duration: 30s; }}
    .sh {{ opacity: 0; animation: shoot 11s linear infinite; }}
    .sh2 {{ animation-delay: 6.2s; animation-duration: 14s; }}
    .sun {{ animation: breathe 9s ease-in-out infinite; transform-origin: {SUN_X}px {SUN_Y}px; }}
    .caret {{ animation: blink 1.1s steps(1) infinite; }}
    @keyframes sweep {{ 0%, 14%, 100% {{ fill: {theme["ink"]}; }} 6% {{ fill: {theme["accent"]}; }} }}
    @keyframes twinkle {{ 0%, 100% {{ opacity: .85; }} 50% {{ opacity: .15; }} }}
    @keyframes drift {{ from {{ transform: translateX(-70px); }} to {{ transform: translateX(70px); }} }}
    @keyframes shoot {{ 0% {{ opacity: 0; transform: translate(340px, -10px); }} 2% {{ opacity: 1; }} 9% {{ opacity: 0; transform: translate(940px, 190px); }} 100% {{ opacity: 0; transform: translate(940px, 190px); }} }}
    @keyframes breathe {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.05); }} }}
    @keyframes blink {{ 0%, 55% {{ opacity: 1; }} 56%, 100% {{ opacity: 0; }} }}{falling_css}{party_css}
    {REDUCED_MOTION}
  </style>
  <g mask="url(#m)">
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#sky)"/>
    <circle cx="{halo_x}" cy="{halo_y}" r="{halo_r}" fill="url(#halo)"/>
    {drifting}
    {stars}
    {shooting}
    {orb}
    {rows}
    <rect y="{HEIGHT - 170}" width="{WIDTH}" height="170" fill="url(#haze)"/>
    {sleigh(theme) if festive else plane(theme)}
    {party}
    {falling}
    <text x="{TEXT_LEFT}" y="72" font-family="{MONO}" font-size="17" fill="{theme["soft"]}" letter-spacing="0.8">ares / New1Direction</text>
    <g class="glowpulse" filter="url(#bloom)">{bloom}</g>
    {headline}
    <rect class="caret" x="{end_x + 2:.1f}" y="{HEADLINE_TOP}" width="10" height="{headline_bottom - HEADLINE_TOP - 3}" rx="2.5" fill="{theme["accent"]}"/>
    <text x="{TEXT_LEFT}" y="{headline_bottom + 50}" font-family="{SANS}" font-size="25" font-weight="500" fill="{theme["ink"]}" fill-opacity="0.92">{escape(TAGLINE[0])}</text>
    <text x="{TEXT_LEFT}" y="{headline_bottom + 83}" font-family="{SANS}" font-size="25" font-weight="500" fill="{theme["ink"]}" fill-opacity="0.92">{escape(TAGLINE[1])}</text>
  </g>
  {city_lights}
  {screen}
  {hotel}
</svg>"""
