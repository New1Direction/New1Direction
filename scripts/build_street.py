#!/usr/bin/env python3
"""Draw the street under the towers, with traffic, and the "recently shipped"
feed of real commits from data/shipped.json.

Under the road is the square in front of Takadanobaba station, with the
Kabukicho Ichibangai gate at one end: students drinking 9% lemon chuhai round
a giant can, one asleep on the pavement, vending machines and the station.

Run from the repo root:  python3 scripts/build_street.py
"""
from __future__ import annotations

import json
from datetime import date
from html import escape
from pathlib import Path

from city_config import THEMES
from drawing import JP, NEON, SNOW, XMAS_BULBS, XMAS_GREEN, XMAS_GOLD, XMAS_RED, chuhai_can, is_christmas, scatter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SHIPPED = ROOT / "data" / "shipped.json"

SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
REDUCED_MOTION = "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }"

WIDTH = 1200
ROAD_HEIGHT = 46
SQUARE_HEIGHT = 132
STREET_HEIGHT = ROAD_HEIGHT + SQUARE_HEIGHT
FLOOR = STREET_HEIGHT - 8   # where people in the square stand
FEED_HEIGHT = 62
SECONDS_PER_LINE = 4

# (lane y, length, seconds to cross, start delay, drives right?, body colour key)
VEHICLES = [
    (10, 34, 13, 0.0, True, "accent"),
    (10, 26, 17, -6.0, True, "spark"),
    (10, 58, 21, -11.0, True, "soft"),      # a bus
    (27, 30, 15, -3.0, False, "ink"),
    (27, 26, 11, -8.0, False, "accent"),
    (27, 34, 19, -14.0, False, "spark"),
]


TREE_ON_ROOF = {0, 4}   # at Christmas these cars take a tree home on the roof
TAXIS = {1, 3}           # these carry a lit taxi lamp


def roof_tree(length: int) -> str:
    x = length / 2
    return (
        f'<path d="M{x - 9} -0.5 L{x + 9} -0.5" stroke="#5a3a24" stroke-width="1.4"/>'
        f'<path d="M{x - 10} -1 L{x + 8} -1 L{x + 10} -4 L{x - 6} -6.5 Z" fill="{XMAS_GREEN}"/>'
        f'<path d="M{x - 4} -1 l1 -5 M{x + 3} -1 l1 -4" stroke="{XMAS_GOLD}" stroke-width="0.9"/>'
    )


def taxi_lamp(length: int) -> str:
    x = length / 2 - 4
    return f'<rect x="{x}" y="-3.4" width="8" height="4" rx="1.2" fill="#ffd23f"/><rect x="{x + 1.5}" y="-2.6" width="5" height="1.2" fill="#b3261e"/>'


# ------------------------------------------------------------ the square
SKIN = "#f2c6a0"
PEOPLE_SCALE = 1.5


def person(x: float, coat: str, pose: str, n: int, hair: str = "#1d1a24", legs: str = "#2a2a3a", y: float = FLOOR, can: bool = False) -> str:
    """One person in the square, feet at (x, y). About 24 pixels tall before PEOPLE_SCALE.

    Poses: stand, cheer (can in the air, swaying), sit (on a kerb), lie (asleep on the pavement), walk.
    """
    if pose == "lie":
        body = (
            f'<rect x="-11" y="-6" width="12" height="6" rx="2" fill="{coat}"/>'
            f'<rect x="1" y="-5" width="13" height="2.6" rx="1" fill="{legs}"/><rect x="1" y="-2.6" width="12" height="2.6" rx="1" fill="{legs}"/>'
            f'<circle cx="-14" cy="-3.6" r="3.6" fill="{SKIN}"/><path d="M-17.6 -4 a3.6 3.6 0 0 1 4 -3.2 v2" fill="{hair}"/>'
            + (chuhai_can(-22, 0, 9, 90) if can else "")
        )
        zz = (
            f'<g class="zz" style="animation-delay:-{n * 0.9:.1f}s"><text x="-16" y="-10" font-family="ui-monospace, monospace" font-size="8" font-weight="700" fill="#8f9cff">z</text></g>'
            f'<g class="zz" style="animation-delay:-{n * 0.9 + 1.2:.1f}s"><text x="-13" y="-12" font-family="ui-monospace, monospace" font-size="6" font-weight="700" fill="#8f9cff">z</text></g>'
        )
        return f'<g transform="translate({x} {y}) scale({PEOPLE_SCALE})">{body}{zz}</g>'
    if pose == "sit":
        return (
            f'<g transform="translate({x} {y}) scale({PEOPLE_SCALE})">'
            f'<rect x="-1" y="-3" width="11" height="3" rx="1" fill="{legs}"/><rect x="8" y="-3" width="3" height="7" rx="1" fill="{legs}"/>'
            f'<rect x="-4" y="-14" width="8" height="11" rx="2.4" fill="{coat}"/>'
            f'<circle cx="0" cy="-17.6" r="3.6" fill="{SKIN}"/><path d="M-3.6 -18 a3.6 3.6 0 0 1 7.2 0 v-1 h-7.2 Z" fill="{hair}"/>'
            f'<path d="M3 -11 L7 -14" stroke="{SKIN}" stroke-width="2" stroke-linecap="round"/>'
            + (chuhai_can(8, -12, 8, 30) if can else "")
            + "</g>"
        )
    swing = ""
    if pose == "walk":
        swing = f' class="step" style="animation-delay:-{n * 0.23:.2f}s"'
    legs_drawn = (
        f'<g{swing}><rect x="-3.6" y="-8" width="3" height="8" rx="1" fill="{legs}"/></g>'
        f'<g{swing.replace("step", "step back") if swing else ""}><rect x="0.6" y="-8" width="3" height="8" rx="1" fill="{legs}"/></g>'
    )
    arm = (
        f'<path d="M3.5 -15 L7 -22" stroke="{SKIN}" stroke-width="2" stroke-linecap="round"/>{chuhai_can(7.4, -21, 9, 15)}'
        if pose == "cheer" else
        f'<path d="M3.6 -15 L5 -9" stroke="{coat}" stroke-width="2" stroke-linecap="round"/>' + (chuhai_can(6, -6, 8) if can else "")
    )
    body = (
        f'{legs_drawn}<rect x="-4" y="-18" width="8" height="11" rx="2.4" fill="{coat}"/>'
        f'<path d="M-3.6 -15 L-5 -9" stroke="{coat}" stroke-width="2" stroke-linecap="round"/>{arm}'
        f'<circle cx="0" cy="-21.6" r="3.6" fill="{SKIN}"/><path d="M-3.6 -22 a3.6 3.6 0 0 1 7.2 0 v-1 h-7.2 Z" fill="{hair}"/>'
    )
    sway = f' class="sway" style="animation-delay:-{n * 0.7:.1f}s"' if pose == "cheer" else ""
    return f'<g transform="translate({x} {y}) scale({PEOPLE_SCALE})"><g{sway}>{body}</g></g>'


def kabukicho_gate(theme_name: str, is_night: bool, festive: bool) -> str:
    """The red Kabukicho Ichibangai gate, lit, at the left end of the square."""
    left, right, top = 34, 330, ROAD_HEIGHT + 8
    sign_h = 34
    post = "#5a0f19" if is_night else "#8f1d2a"
    posts = "".join(
        f'<rect x="{x}" y="{top + sign_h}" width="9" height="{FLOOR - top - sign_h + 2}" fill="{post}"/>'
        f'<rect x="{x - 2}" y="{FLOOR - 2}" width="13" height="4" rx="1" fill="{post}"/>'
        for x in (left + 18, right - 27)
    )
    arch = f'<path d="M{left + 27} {top + sign_h + 10} Q{(left + right) / 2} {top + sign_h + 2} {right - 27} {top + sign_h + 10}" fill="none" stroke="{post}" stroke-width="3"/>'
    glow = f'<rect x="{left - 4}" y="{top - 4}" width="{right - left + 8}" height="{sign_h + 8}" rx="6" fill="#ff2a3c" filter="url(#glow)" opacity="0.7"/>' if is_night else ""
    board = (
        f'<rect x="{left}" y="{top}" width="{right - left}" height="{sign_h}" rx="3" fill="#d81e2c"/>'
        f'<rect x="{left + 5}" y="{top + 5}" width="{right - left - 10}" height="{sign_h - 10}" rx="2" fill="#a3101e"/>'
        f'<text x="{(left + right) / 2}" y="{top + 25}" text-anchor="middle" font-family="{JP}" font-size="20" font-weight="800" letter-spacing="7" fill="#fff4e8">歌舞伎町一番街</text>'
    )
    bulbs = "".join(
        f'<circle class="bulb b{k % 3}" cx="{left + 4 + k * (right - left - 8) / 35:.1f}" cy="{y}" r="1.4" fill="#ffe7a1"/>'
        for k in range(36) for y in (top + 2.5, top + sign_h - 2.5)
    )
    snow = SNOW[theme_name][0]
    cap = f'<rect x="{left - 2}" y="{top - 3}" width="{right - left + 4}" height="4" rx="2" fill="{snow}"/>' if festive else ""
    return f'<g>{posts}{arch}{glow}{board}{bulbs}{cap}</g>'


def can_statue(theme_name: str, theme: dict, festive: bool, is_night: bool) -> str:
    """A giant can on a plinth in the middle of the square, where everyone meets."""
    cx = 585
    plinth_top = FLOOR - 16
    neon = NEON[theme_name]
    spot = f'<ellipse cx="{cx}" cy="{plinth_top - 30}" rx="40" ry="46" fill="#fff3c4" filter="url(#glow)" opacity="0.18"/>' if is_night else ""
    plinth = (
        f'<rect x="{cx - 26}" y="{plinth_top}" width="52" height="18" rx="2" fill="{theme["soft"]}"/>'
        f'<rect x="{cx - 26}" y="{plinth_top}" width="52" height="3" fill="#ffffff" fill-opacity="0.25"/>'
        f'<text x="{cx}" y="{plinth_top + 13}" text-anchor="middle" font-family="{JP}" font-size="10" font-weight="800" fill="{theme["plate"]}">9% 記念碑</text>'
    )
    can = chuhai_can(cx, plinth_top, 62, 0, "")
    hat = (
        f'<path d="M{cx - 15} {plinth_top - 60} L{cx + 16} {plinth_top - 60} L{cx - 4} {plinth_top - 80} Z" fill="{XMAS_RED}"/>'
        f'<rect x="{cx - 16}" y="{plinth_top - 63}" width="33" height="5" rx="2.5" fill="#ffffff"/><circle cx="{cx - 4}" cy="{plinth_top - 80}" r="3" fill="#ffffff"/>'
        if festive else ""
    )
    ring = "".join(
        f'<circle class="bulb b{k % 3}" cx="{cx - 30 + k * 6}" cy="{plinth_top + 18.5}" r="1.3" fill="{XMAS_BULBS[k % 4] if festive else neon[k % len(neon)]}"/>'
        for k in range(11)
    )
    return f'{spot}{plinth}{can}{hat}{ring}'


def vending_machines(theme_name: str, theme: dict, festive: bool, is_night: bool) -> str:
    """Two drink machines, glowing, stocked mostly with lemon chuhai."""
    parts = []
    for k, (x, body) in enumerate([(800, "#e8e9ee"), (836, "#d8323f")]):
        top = FLOOR - 60
        glow = f'<rect x="{x - 4}" y="{top - 2}" width="38" height="64" rx="4" fill="#dff4ff" filter="url(#glow)" opacity="0.35"/>' if is_night else ""
        rows = "".join(
            chuhai_can(x + 6 + c * 6, top + 14 + r * 12, 9) if (r + c + k) % 3 else
            f'<rect x="{x + 4 + c * 6:.1f}" y="{top + 5 + r * 12}" width="4" height="9" rx="1" fill="{["#5fb4ff", "#ff8a3d", "#6bd17f"][c % 3]}"/>'
            for r in range(3) for c in range(4)
        )
        snow = f'<rect x="{x - 1}" y="{top - 3}" width="32" height="4" rx="2" fill="{SNOW[theme_name][0]}"/>' if festive else ""
        parts.append(
            f'{glow}<rect x="{x}" y="{top}" width="30" height="60" rx="2" fill="{body}"/>'
            f'<rect x="{x + 2}" y="{top + 2}" width="26" height="38" rx="1" fill="#f4fbff"/>{rows}'
            + "".join(f'<rect class="bulb b{(c + k) % 3}" x="{x + 4 + c * 6}" y="{top + 42}" width="3" height="2" fill="#4ff38a"/>' for c in range(4))
            + f'<rect x="{x + 4}" y="{top + 49}" width="22" height="6" rx="1" fill="#1d1a24"/>{snow}'
        )
    return "".join(parts)


def station(theme_name: str, theme: dict, festive: bool, is_night: bool) -> str:
    """The front of Takadanobaba station, with its name board."""
    left, right = 880, 1194
    roof = ROAD_HEIGHT + 10
    wall = "#3a3550" if is_night else "#bdb5a2"
    door_glow = "#ffe9b8" if is_night else "#fff6dc"
    gates = "".join(f'<rect x="{x}" y="{FLOOR - 14}" width="5" height="14" rx="1" fill="#6b6f80"/><rect x="{x + 1}" y="{FLOOR - 13}" width="3" height="2" fill="#4ff38a"/>' for x in range(978, 1100, 20))
    board_glow = f'<rect x="{left + 20}" y="{roof + 14}" width="230" height="32" fill="#ffffff" filter="url(#glow)" opacity="0.45"/>' if is_night else ""
    snow = f'<rect x="{left - 4}" y="{roof - 4}" width="{right - left + 8}" height="5" rx="2.5" fill="{SNOW[theme_name][0]}"/>' if festive else ""
    wreath = (
        f'<circle cx="{right - 32}" cy="{roof + 30}" r="9" fill="none" stroke="{XMAS_GREEN}" stroke-width="4"/>'
        f'<circle cx="{right - 32}" cy="{roof + 39}" r="2" fill="{XMAS_RED}"/>' if festive else ""
    )
    return (
        f'<rect x="{left}" y="{roof}" width="{right - left}" height="{FLOOR - roof + 2}" fill="{wall}"/>'
        f'<rect x="{left - 4}" y="{roof}" width="{right - left + 8}" height="7" fill="{theme["side"]}"/>'
        f'<rect x="{960}" y="{roof + 52}" width="160" height="{FLOOR - roof - 52 + 2}" fill="{door_glow}"/>'
        f'<rect x="{960}" y="{roof + 52}" width="160" height="4" fill="{theme["side"]}"/>'
        f'{gates}{board_glow}'
        f'<rect x="{left + 20}" y="{roof + 14}" width="230" height="32" rx="2" fill="#fbfbf7"/>'
        f'<rect x="{left + 20}" y="{roof + 40}" width="230" height="6" fill="#80c241"/>'
        f'<text x="{left + 34}" y="{roof + 34}" font-family="{JP}" font-size="18" font-weight="800" fill="#1d1a24">高田馬場</text>'
        f'<text x="{left + 244}" y="{roof + 34}" text-anchor="end" font-family="{MONO}" font-size="11" font-weight="700" fill="#4a4a55">Takadanobaba</text>'
        f'<circle cx="{right - 32}" cy="{roof + 30}" r="0" fill="none"/>{wreath}{snow}'
    )


def square(theme_name: str, theme: dict, festive: bool, is_night: bool) -> str:
    top = ROAD_HEIGHT
    ground = theme["ground"]
    tiles = "".join(f'<rect x="{x}" y="{top}" width="1" height="{SQUARE_HEIGHT}" fill="{theme["cell_b"]}"/>' for x in range(0, WIDTH, 24))
    tiles += "".join(f'<rect x="0" y="{y}" width="{WIDTH}" height="1" fill="{theme["cell_b"]}"/>' for y in range(top + 20, STREET_HEIGHT, 22))
    students = ["#e26d5a", "#4f9d69", "#3d6fd1", "#d9a23a", "#8a5cd1", "#2b2b38"]
    suits = ["#2b3a67", "#3a3a46", "#4b5563"]
    crowd = (
        person(395, students[0], "lie", 0, can=True)
        + person(470, students[1], "sit", 1, can=True, y=FLOOR - 2)
        + person(520, students[2], "cheer", 2)
        + person(642, students[3], "cheer", 3, hair="#c9853f")
        + person(668, suits[0], "stand", 4, can=True)
        + person(720, students[4], "sit", 5, can=True, y=FLOOR - 2)
        + person(752, students[5], "lie", 6, can=True)
        + person(190, suits[1], "stand", 7, can=True)
        + person(240, students[0], "cheer", 8, hair="#6b3b1f")
    )
    litter = "".join(chuhai_can(x, FLOOR + 2, 11, tilt) for x, tilt in [(360, 90), (430, -90), (505, 80), (612, 90), (700, 100), (778, -80), (870, 90), (282, 90)])
    rolling = f'<g class="roll"><g class="spin">{chuhai_can(0, FLOOR + 1, 11, 90)}</g></g>'
    bubble = (
        f'<g class="pop"><rect x="498" y="{FLOOR - 66}" width="54" height="15" rx="7" fill="#ffffff"/>'
        f'<path d="M514 {FLOOR - 52} l-3 6 l8 -6 Z" fill="#ffffff"/>'
        f'<text x="525" y="{FLOOR - 55}" text-anchor="middle" font-family="{JP}" font-size="9" font-weight="800" fill="#1d1a24">かんぱーい</text></g>'
    )
    walkers = "".join(
        f'<g class="walk" style="animation-duration:{secs}s;animation-delay:-{delay}s">{person(0, coat, "walk", i, y=FLOOR + 5)}</g>'
        for i, (coat, secs, delay) in enumerate([(suits[2], 46, 0), (students[2], 38, 17), (suits[0], 52, 30)])
    )
    snow_edge = "".join(
        f'<ellipse cx="{x}" cy="{STREET_HEIGHT}" rx="{9 + scatter(x, 7) % 6}" ry="{2.4 + scatter(7, x) % 3 * 0.6:.1f}" fill="{SNOW[theme_name][0]}" fill-opacity="0.9"/>'
        for x in range(0, WIDTH + 12, 17)
    ) if festive else ""
    return (
        f'<rect y="{top}" width="{WIDTH}" height="{SQUARE_HEIGHT}" fill="{ground}"/>{tiles}'
        f'{kabukicho_gate(theme_name, is_night, festive)}'
        f'{station(theme_name, theme, festive, is_night)}'
        f'{vending_machines(theme_name, theme, festive, is_night)}'
        f'{can_statue(theme_name, theme, festive, is_night)}'
        f'{litter}{crowd}{bubble}{rolling}{walkers}{snow_edge}'
    )


def vehicle(theme: dict, index: int, lane: int, length: int, seconds: int, delay: float, heads_right: bool, color: str, is_night: bool, festive: bool = False) -> str:
    front = length if heads_right else 0
    back = 0 if heads_right else length
    beam_to = front + (60 if heads_right else -60)
    beam = (
        f'<path d="M{front} 2 L{beam_to} -5 L{beam_to} 16 L{front} 9 Z" fill="#fff3c4" fill-opacity="0.16"/>'
        if is_night else ""
    )
    return (
        f'<g class="v {"right" if heads_right else "left"}" style="animation-duration:{seconds}s;animation-delay:{delay}s">'
        f'<g transform="translate(0 {lane})">{beam}{roof_tree(length) if festive and index in TREE_ON_ROOF else ""}'
        f'{taxi_lamp(length) if index in TAXIS else ""}'
        f'<rect width="{length}" height="11" rx="4" fill="{theme[color]}"/>'
        f'<rect x="{length * 0.28:.0f}" y="2" width="{length * 0.44:.0f}" height="4" rx="2" fill="{theme["cell_a"]}" fill-opacity="0.75"/>'
        f'<circle cx="{front + (-2 if heads_right else 2)}" cy="5.5" r="1.8" fill="#fff3c4"/>'
        f'<circle cx="{back + (2 if heads_right else -2)}" cy="5.5" r="1.6" fill="#ff4d4d"/>'
        f"</g></g>"
    )


def street(theme_name: str) -> str:
    theme = THEMES[theme_name]
    is_night = theme_name == "dark"
    dashes = "".join(f'<rect x="{x}" y="22" width="22" height="2" rx="1" fill="{theme["soft"]}" fill-opacity="0.5"/>' for x in range(8, WIDTH, 52))
    crossing = "".join(f'<rect x="{x}" y="4" width="6" height="{ROAD_HEIGHT - 8}" fill="#ffffff" fill-opacity="{0.22 if is_night else 0.6}"/>' for x in range(1004, 1080, 12))
    festive = is_christmas(date.today())
    traffic = "".join(vehicle(theme, i, *spec, is_night, festive) for i, spec in enumerate(VEHICLES))
    snow, _shade = SNOW[theme_name]
    kerbs = "".join(
        f'<ellipse cx="{x}" cy="{y}" rx="{9 + scatter(x, y) % 6}" ry="{2.2 + scatter(y, x) % 3 * 0.6:.1f}" fill="{snow}" fill-opacity="0.9"/>'
        for x in range(0, WIDTH + 12, 17) for y in (0, ROAD_HEIGHT)
    ) if festive else ""
    spoken = ("Kabukicho at night. Taxis run past the lit Kabukicho Ichibangai gate and the square in front of "
              "Takadanobaba station, where students drink 9% lemon chuhai round a giant can and one sleeps on the pavement.")
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{STREET_HEIGHT}" viewBox="0 0 {WIDTH} {STREET_HEIGHT}" role="img" aria-label="{spoken}">
  <title>Kabukicho and the station square</title>
  <defs>
    <clipPath id="road"><rect width="{WIDTH}" height="{STREET_HEIGHT}" rx="10"/></clipPath>
    <filter id="glow" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="6"/></filter>
  </defs>
  <style>
    .v {{ animation: linear infinite; }}
    .right {{ animation-name: right; }}
    .left {{ animation-name: left; }}
    @keyframes right {{ from {{ transform: translateX(-130px); }} to {{ transform: translateX({WIDTH + 70}px); }} }}
    @keyframes left {{ from {{ transform: translateX({WIDTH + 70}px); }} to {{ transform: translateX(-130px); }} }}
    .sway {{ animation: sway 2.4s ease-in-out infinite; transform-box: fill-box; transform-origin: 50% 100%; }}
    @keyframes sway {{ 0%, 100% {{ transform: rotate(-7deg); }} 50% {{ transform: rotate(7deg); }} }}
    .zz {{ animation: zz 3.6s ease-out infinite; }}
    @keyframes zz {{ 0% {{ opacity: 0; transform: translate(0, 0); }} 20% {{ opacity: 1; }} 100% {{ opacity: 0; transform: translate(6px, -14px); }} }}
    .bulb {{ animation: bulb 1.5s steps(2) infinite; }}
    .b1 {{ animation-delay: -.5s; }} .b2 {{ animation-delay: -1s; }}
    @keyframes bulb {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .35; }} }}
    .roll {{ animation: roll 16s linear infinite; }}
    @keyframes roll {{ from {{ transform: translateX(330px); }} to {{ transform: translateX(880px); }} }}
    .spin {{ animation: spin 1.2s linear infinite; transform-box: fill-box; transform-origin: 50% 50%; }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
    .pop {{ animation: pop 5s ease-in-out infinite; transform-box: fill-box; transform-origin: 30% 100%; }}
    @keyframes pop {{ 0%, 55%, 100% {{ opacity: 0; transform: scale(.6); }} 62%, 92% {{ opacity: 1; transform: scale(1); }} }}
    .walk {{ animation: walk linear infinite; }}
    @keyframes walk {{ from {{ transform: translateX(-30px); }} to {{ transform: translateX({WIDTH + 30}px); }} }}
    .step {{ animation: step .5s ease-in-out infinite alternate; transform-box: fill-box; transform-origin: 50% 0; }}
    .back {{ animation-direction: alternate-reverse; }}
    @keyframes step {{ from {{ transform: rotate(-22deg); }} to {{ transform: rotate(22deg); }} }}
    {REDUCED_MOTION}
  </style>
  <g clip-path="url(#road)">
    <rect width="{WIDTH}" height="{ROAD_HEIGHT}" fill="{theme["cell_a"]}"/>
    <rect width="{WIDTH}" height="1.5" fill="{theme["ground"]}"/>
    {dashes}
    {crossing}
    {traffic}
    {square(theme_name, theme, festive, is_night)}
    {kerbs}
  </g>
</svg>"""


def how_long_ago(when: str, today: date) -> str:
    try:
        days = (today - date.fromisoformat(when)).days
    except ValueError:
        return ""
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 14:
        return f"{days} days ago"
    if days < 60:
        return f"{days // 7} weeks ago"
    return f"{days // 30} months ago"


def feed(theme_name: str, commits: list[dict], today: date) -> str:
    """The latest commits, shown one at a time."""
    theme = THEMES[theme_name]
    cycle = max(1, len(commits)) * SECONDS_PER_LINE
    visible = 100 / max(1, len(commits))
    lines = "".join(
        f'<g class="line" style="animation-delay:{i * SECONDS_PER_LINE}s">'
        f'<text x="212" y="38" font-family="{MONO}" font-size="16" font-weight="700" fill="{theme["accent"]}">{escape(c["repo"])}</text>'
        f'<text x="{224 + len(c["repo"]) * 9.8:.0f}" y="38" font-family="{SANS}" font-size="16.5" fill="{theme["ink"]}">{escape(c["subject"])}</text>'
        f'<text x="{WIDTH - 26}" y="38" text-anchor="end" font-family="{MONO}" font-size="13" fill="{theme["soft"]}">{how_long_ago(c["date"], today)}</text>'
        f"</g>"
        for i, c in enumerate(commits)
    )
    spoken = "Recently shipped: " + "; ".join(f'{c["repo"]}: {c["subject"]}' for c in commits)
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{FEED_HEIGHT}" viewBox="0 0 {WIDTH} {FEED_HEIGHT}" role="img" aria-label="{escape(spoken)}">
  <title>Recently shipped</title>
  <style>
    .line {{ opacity: 0; animation: show {cycle}s ease-in-out infinite; }}
    .cursor {{ animation: blink 1.1s steps(1) infinite; }}
    @keyframes show {{ 0% {{ opacity: 0; transform: translateY(8px); }} {visible * 0.12:.1f}% {{ opacity: 1; transform: none; }} {visible * 0.9:.1f}% {{ opacity: 1; transform: none; }} {visible:.1f}%, 100% {{ opacity: 0; transform: translateY(-8px); }} }}
    @keyframes blink {{ 0%, 55% {{ opacity: 1; }} 56%, 100% {{ opacity: 0; }} }}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{FEED_HEIGHT - 1}" rx="16.5" fill="{theme["cell_a"]}" fill-opacity="0.55" stroke="{theme["ground"]}"/>
  <text x="26" y="38" font-family="{MONO}" font-size="15" fill="{theme["soft"]}">recently shipped</text>
  <rect class="cursor" x="186" y="22" width="9" height="20" rx="2" fill="{theme["accent"]}"/>
  {lines}
</svg>"""


def main() -> None:
    try:
        commits = json.loads(SHIPPED.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        commits = []
    ASSETS.mkdir(exist_ok=True)
    today = date.today()
    for theme_name in THEMES:
        (ASSETS / f"street-{theme_name}.svg").write_text(street(theme_name).strip() + "\n", encoding="utf-8")
        if commits:
            (ASSETS / f"feed-{theme_name}.svg").write_text(feed(theme_name, commits, today).strip() + "\n", encoding="utf-8")
    print(f"Street drawn, feed has {len(commits)} commits")


if __name__ == "__main__":
    main()
