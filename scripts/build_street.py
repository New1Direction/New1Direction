#!/usr/bin/env python3
"""Draw the street under the towers, with traffic, and the "recently shipped"
feed of real commits from data/shipped.json.

Under the road is the square in front of Takadanobaba station, with the
Kabukicho Ichibangai gate at one end: students and salarymen drinking 9% lemon
chuhai, smoking at the ashtray, one throwing up his ramen, one asleep on the
pavement, vending machines and the station.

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
SUITS = ["#2b3a67", "#3a3a46", "#4b5563"]
PEOPLE_SCALE = 1.5


def shadow(half: float, dx: float = 0) -> str:
    """A soft dark oval under someone's feet, so they stand on the pavement instead of floating."""
    return f'<ellipse cx="{dx}" cy="0.4" rx="{half}" ry="1.5" fill="#000000" fill-opacity="0.28"/>'


def person(x: float, coat: str, pose: str, n: int, hair: str = "#1d1a24", legs: str = "#2a2a3a", y: float = FLOOR, can: bool = False, tie: bool = False) -> str:
    """One person in the square, feet at (x, y). About 24 pixels tall before PEOPLE_SCALE.

    Poses: stand, drink (can at the mouth), sit (on a kerb), lie (asleep on the pavement), walk,
    smoke (cigarette, puffs of smoke), puke (bent double, noodles coming out).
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
        return f'<g transform="translate({x} {y}) scale({PEOPLE_SCALE})">{shadow(15, -3)}{body}{zz}</g>'
    if pose == "puke":
        noodle = "#f2cf5b"
        body = (
            f'<rect x="-4" y="-8" width="3" height="8" rx="1" fill="{legs}"/><rect x="0" y="-8" width="3" height="8" rx="1" fill="{legs}"/>'
            f'<g transform="rotate(42 0 -8)"><rect x="-4" y="-19" width="8" height="11" rx="2.4" fill="{coat}"/></g>'
            f'<path d="M5 -15 L14.4 -15.5" stroke="{coat}" stroke-width="2" stroke-linecap="round"/><circle cx="14.6" cy="-15.5" r="1.2" fill="{SKIN}"/>'
            f'<path d="M3 -12 L4 -6" stroke="{coat}" stroke-width="2" stroke-linecap="round"/>'
            f'<circle cx="9.5" cy="-15" r="3.6" fill="{SKIN}"/><path d="M6.2 -17 a3.6 3.6 0 0 1 6.6 -0.4 l-0.6 1.2 h-5.8 Z" fill="{hair}"/>'
            + (f'<rect x="-1" y="-17" width="2" height="7" fill="#c8202e" transform="rotate(42 0 -8)"/>' if coat in SUITS else "")
            + f'<ellipse cx="17" cy="0" rx="6" ry="1.6" fill="{noodle}" fill-opacity="0.85"/>'
            + "".join(
                f'<path class="hurl" style="animation-delay:-{k * 0.2:.1f}s" d="M{11.5 + k * 0.8:.1f} -13 q{2 + k} 3 {1 + k} 6 q-1 3 {1.5 + k} {6.6 - k * 0.3:.1f}" fill="none" stroke="{noodle}" stroke-width="1.1" stroke-linecap="round"/>'
                for k in range(3)
            )
            + f'<circle cx="14" cy="-1.2" r="0.9" fill="#e8743b"/><circle cx="19.5" cy="-0.6" r="0.8" fill="#6bbf59"/>'
        )
        return f'<g transform="translate({x} {y}) scale({PEOPLE_SCALE})">{shadow(9, 4)}{body}</g>'
    if pose == "sit":
        return (
            f'<g transform="translate({x} {y}) scale({PEOPLE_SCALE})">{shadow(9, 3)}'
            f'<rect x="-1" y="-3" width="11" height="3" rx="1" fill="{legs}"/><rect x="8" y="-3" width="3" height="7" rx="1" fill="{legs}"/>'
            f'<rect x="-4" y="-14" width="8" height="11" rx="2.4" fill="{coat}"/>'
            f'<circle cx="0" cy="-17.6" r="3.6" fill="{SKIN}"/><path d="M-3.6 -18 a3.6 3.6 0 0 1 7.2 0 v-1 h-7.2 Z" fill="{hair}"/>'
            f'<path d="M3 -11 L7 -7" stroke="{SKIN}" stroke-width="2" stroke-linecap="round"/>'
            + (chuhai_can(8, -3, 7) if can else "")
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
        f'<path d="M3.5 -15 L6.6 -17.6 L4.6 -19.6" fill="none" stroke="{SKIN}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>{chuhai_can(5.6, -17.2, 7, -48)}'
        if pose == "drink" else
        f'<path d="M3.5 -15 L8 -25" stroke="{SKIN}" stroke-width="2" stroke-linecap="round"/><rect x="6.5" y="-31" width="4" height="6.5" rx="1" fill="#2a2a3a"/>'
        f'<circle class="flash" cx="8.5" cy="-29" r="5" fill="#ffffff"/>'
        if pose == "selfie" else
        f'<path d="M3.5 -15 L6.5 -18.5 L2.4 -20.6" fill="none" stroke="{SKIN}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<rect x="1.6" y="-21.2" width="5" height="1.1" fill="#f4efe6"/><circle class="flick" cx="6.8" cy="-20.65" r="0.9" fill="#ff7a2f"/>'
        + "".join(f'<circle class="puff" style="animation-delay:-{n * 0.4 + k * 1.1:.1f}s" cx="7.5" cy="-23" r="{1.2 + k * 0.25:.2f}" fill="#d8d8e0" fill-opacity="0.8"/>' for k in range(3))
        if pose == "smoke" else
        f'<path d="M3.6 -15 L5 -9" stroke="{coat}" stroke-width="2" stroke-linecap="round"/>' + (chuhai_can(6, -6, 8) if can else "")
    )
    body = (
        f'{legs_drawn}<rect x="-4" y="-18" width="8" height="11" rx="2.4" fill="{coat}"/>'
        f'<path d="M-3.6 -15 L-5 -9" stroke="{coat}" stroke-width="2" stroke-linecap="round"/>{arm}'
        f'<circle cx="0" cy="-21.6" r="3.6" fill="{SKIN}"/><path d="M-3.6 -22 a3.6 3.6 0 0 1 7.2 0 v-1 h-7.2 Z" fill="{hair}"/>'
        + (f'<rect x="-4" y="-24.2" width="8" height="1.8" fill="#c8202e"/><path d="M3.6 -23.4 l4 3 l-1 1.2 Z" fill="#c8202e"/>' if tie else "")
        + (f'<rect x="-1" y="-17" width="2" height="7" fill="#c8202e"/>' if coat in SUITS and not tie else "")
    )
    return f'<g transform="translate({x} {y}) scale({PEOPLE_SCALE})">{shadow(7)}{body}</g>'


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


def smoking_spot(theme: dict, is_night: bool) -> str:
    """The square's smoking spot: a standing ashtray and its little sign."""
    cx = 585
    post = "#6d6f7a"
    ashtray = (
        f'<rect x="{cx - 4}" y="{FLOOR - 22}" width="8" height="22" rx="1.5" fill="{post}"/>'
        f'<ellipse cx="{cx}" cy="{FLOOR - 22}" rx="7" ry="2.4" fill="#8d909b"/>'
        f'<ellipse cx="{cx}" cy="{FLOOR - 22.6}" rx="5" ry="1.4" fill="#2a2a3a"/>'
        f'<rect x="{cx - 2}" y="{FLOOR - 25}" width="4" height="0.9" fill="#f4efe6" transform="rotate(-20 {cx} {FLOOR - 25})"/>'
        f'<rect x="{cx - 6}" y="{FLOOR - 1}" width="12" height="2" rx="1" fill="{post}"/>'
    )
    sign = (
        f'<rect x="{cx + 14}" y="{FLOOR - 52}" width="2.4" height="52" fill="{post}"/>'
        f'<rect x="{cx + 2}" y="{FLOOR - 64}" width="27" height="14" rx="1.5" fill="#1f7a4d"/>'
        f'<text x="{cx + 15.5}" y="{FLOOR - 53.5}" text-anchor="middle" font-family="{JP}" font-size="8.5" font-weight="800" fill="#ffffff">喫煙所</text>'
    )
    haze = f'<ellipse cx="{cx}" cy="{FLOOR - 40}" rx="42" ry="14" fill="#c9c9d6" opacity="{0.10 if is_night else 0.18}" filter="url(#glow)"/>'
    return f'{haze}{ashtray}{sign}'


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
        f'{wreath}{snow}'
        f'<circle cx="{left + 290}" cy="{roof + 70}" r="9" fill="#fbfbf7" stroke="{theme["side"]}" stroke-width="1.5"/>'
        f'<path d="M{left + 290} {roof + 70} v-6 M{left + 290} {roof + 70} h4" stroke="#1d1a24" stroke-width="1.2" stroke-linecap="round"/>'
        + "".join(f'<rect x="{x}" y="{roof + 62}" width="16" height="22" fill="{["#ff8fb3", "#7ad7f0", "#ffd84a"][k % 3]}"/><rect x="{x + 3}" y="{roof + 66}" width="10" height="6" fill="#ffffff" fill-opacity="0.6"/>'
                  for k, x in enumerate((892, 914, 936)))
        + f'<rect x="{left + 268}" y="{roof + 86}" width="30" height="{FLOOR - roof - 86}" fill="#5a6070"/>'
        + "".join(f'<rect x="{left + 271 + k * 9}" y="{roof + 90}" width="6" height="5" fill="#9fe3f5"/>' for k in range(3))
        + f'<text x="{left + 283}" y="{roof + 104}" text-anchor="middle" font-family="{JP}" font-size="6" font-weight="700" fill="#ffffff">きっぷ</text>'
    )


BACK_LINE = FLOOR - 40   # where the shops along the back of the square meet the pavement


def back_shops(theme_name: str, theme: dict, festive: bool, is_night: bool) -> str:
    """The row of shops along the back of the square, between the gate and the vending machines."""
    neon = NEON[theme_name]
    top = ROAD_HEIGHT + 14
    wall = theme["body"]
    warm = "#ffe2b0" if is_night else "#fff1d6"
    parts = [f'<rect x="338" y="{top}" width="452" height="{BACK_LINE - top}" fill="{wall}"/>',
             f'<rect x="338" y="{top - 3}" width="452" height="3" fill="{theme["roof"]}"/>']
    # Ramen shop: red curtain, two lanterns, steam.
    x0, x1 = 344, 446
    parts.append(
        f'<rect x="{x0}" y="{top + 20}" width="{x1 - x0}" height="{BACK_LINE - top - 20}" fill="{warm}"/>'
        f'<rect x="{x0}" y="{top + 20}" width="{x1 - x0}" height="15" fill="#b3161f"/>'
        + "".join(f'<rect x="{x0 + k * (x1 - x0) / 4:.1f}" y="{top + 20}" width="1.2" height="15" fill="{warm}"/>' for k in range(1, 4))
        + "".join(f'<text x="{x0 + (k + 0.5) * (x1 - x0) / 4:.1f}" y="{top + 32}" text-anchor="middle" font-family="{JP}" font-size="11" font-weight="800" fill="#ffffff">{ch}</text>' for k, ch in enumerate("らーめん"))
        + f'<rect x="{x0 + 4}" y="{top + 2}" width="{x1 - x0 - 8}" height="14" rx="1" fill="{theme["plate"]}" stroke="{neon[1]}"/>'
        f'<text x="{(x0 + x1) / 2}" y="{top + 13}" text-anchor="middle" font-family="{JP}" font-size="10" font-weight="800" fill="{neon[1]}">深夜二時まで</text>'
        + "".join(
            f'<g class="bulb b{k}"><rect x="{x - 0.8}" y="{top + 18}" width="1.6" height="3" fill="#2a2a2a"/>'
            f'<ellipse cx="{x}" cy="{top + 27}" rx="5.5" ry="7" fill="#ff3d3d"/><rect x="{x - 4}" y="{top + 21}" width="8" height="1.5" fill="#2a2a2a"/>'
            f'<rect x="{x - 4}" y="{top + 32.5}" width="8" height="1.5" fill="#2a2a2a"/></g>'
            for k, x in enumerate((x0 - 1, x1 + 1))
        )
        + "".join(f'<path class="steam" style="animation-delay:-{k * 0.8:.1f}s" d="M{x0 + 30 + k * 18} {top + 44} q-3 -5 0 -9 q3 -4 0 -8" fill="none" stroke="#ffffff" stroke-opacity="0.7" stroke-width="1.4" stroke-linecap="round"/>' for k in range(3))
        + f'<rect x="{x0 + 18}" y="{top + 46}" width="{x1 - x0 - 36}" height="3" fill="{theme["side"]}"/>'
        + "".join(f'<circle cx="{x0 + 26 + k * 16}" cy="{top + 42}" r="4" fill="{theme["side"]}"/><rect x="{x0 + 22 + k * 16}" y="{top + 45}" width="8" height="8" rx="2" fill="{theme["side"]}"/>' for k in range(4))
    )
    # Konbini: bright glass, a stripe, shelves.
    x0, x1 = 452, 552
    shelves = "".join(
        f'<rect x="{x0 + 6 + c * 7}" y="{top + 24 + r * 8}" width="5" height="4" fill="{["#ff8a3d", "#5fb4ff", "#6bd17f", "#ffd84a", "#ff6f91"][(r + c) % 5]}"/>'
        for r in range(3) for c in range(13)
    )
    spill = f'<rect x="{x0 - 10}" y="{BACK_LINE - 6}" width="{x1 - x0 + 20}" height="22" fill="#eefaff" filter="url(#glow)" opacity="0.35"/>' if is_night else ""
    parts.append(
        f'{spill}<rect x="{x0}" y="{top + 2}" width="{x1 - x0}" height="{BACK_LINE - top - 2}" fill="#f4fbff"/>'
        f'<rect x="{x0}" y="{top + 2}" width="{x1 - x0}" height="5" fill="#2f9a5a"/><rect x="{x0}" y="{top + 7}" width="{x1 - x0}" height="4" fill="#3d6fd1"/>'
        f'<rect x="{x0}" y="{top + 11}" width="{x1 - x0}" height="3" fill="#ff8a3d"/>'
        f'<text x="{x1 - 6}" y="{top + 21}" text-anchor="end" font-family="{MONO}" font-size="8" font-weight="700" fill="#2f9a5a">OPEN 24H</text>'
        f'{shelves}<rect x="{(x0 + x1) / 2 - 9}" y="{BACK_LINE - 18}" width="18" height="18" fill="#cfe8f5"/><rect x="{(x0 + x1) / 2 - 0.5}" y="{BACK_LINE - 18}" width="1" height="18" fill="#9bb7c6"/>'
    )
    # Pachinko parlour behind the smoking spot: chasing bulbs and a big sign.
    x0, x1 = 558, 652
    chase = "".join(
        f'<circle class="bulb b{k % 3}" cx="{x0 + 3 + k * (x1 - x0 - 6) / 23:.1f}" cy="{yy}" r="1.5" fill="{["#ffe14d", "#ff4fa3", "#4ff3ff"][k % 3]}"/>'
        for k in range(24) for yy in (top + 3, top + 28)
    )
    glow = f'<rect x="{x0}" y="{top}" width="{x1 - x0}" height="32" fill="#ff4fa3" filter="url(#glow)" opacity="0.45"/>' if is_night else ""
    parts.append(
        f'{glow}<rect x="{x0}" y="{top}" width="{x1 - x0}" height="{BACK_LINE - top}" fill="#3b0f3f"/>'
        f'<rect x="{x0 + 3}" y="{top + 6}" width="{x1 - x0 - 6}" height="19" fill="#ff2a8a"/>'
        f'<text class="flick" x="{(x0 + x1) / 2}" y="{top + 21}" text-anchor="middle" font-family="{JP}" font-size="14" font-weight="900" fill="#fff36b">パチンコ</text>{chase}'
        f'<rect x="{x0 + 10}" y="{top + 34}" width="{x1 - x0 - 20}" height="{BACK_LINE - top - 34}" fill="#ffcf6b"/>'
        f'<text x="{(x0 + x1) / 2}" y="{top + 44}" text-anchor="middle" font-family="{JP}" font-size="8" font-weight="800" fill="#b3161f">新台入替</text>'
    )
    # Karaoke box: a tall sign and windows with people singing in them.
    x0, x1 = 658, 786
    rooms = "".join(
        f'<rect x="{x0 + 8 + c * 30}" y="{top + 22 + r * 18}" width="24" height="12" fill="{neon[(r + c) % len(neon)]}" fill-opacity="{0.85 if is_night else 0.6}"/>'
        f'<g class="sing" style="animation-delay:-{(r + c) * 0.4:.1f}s"><circle cx="{x0 + 16 + c * 30}" cy="{top + 28 + r * 18}" r="2.6" fill="{theme["side"]}"/>'
        f'<rect x="{x0 + 13.5 + c * 30}" y="{top + 30.5 + r * 18}" width="5" height="4" fill="{theme["side"]}"/></g>'
        for r in range(2) for c in range(4)
    )
    parts.append(
        f'<rect x="{x0}" y="{top + 2}" width="{x1 - x0}" height="16" rx="2" fill="{theme["plate"]}" stroke="{neon[0]}" stroke-width="1.4"/>'
        f'<text class="flick" style="animation-delay:-2s" x="{(x0 + x1) / 2}" y="{top + 14.5}" text-anchor="middle" font-family="{JP}" font-size="12" font-weight="900" letter-spacing="3" fill="{neon[0]}">カラオケ 24時</text>'
        f'{rooms}<rect x="{x0 + 50}" y="{BACK_LINE - 14}" width="28" height="14" fill="{warm}"/>'
    )
    # A string of red lanterns across the top, and snow on the roofs at Christmas.
    lanterns = "".join(
        f'<ellipse class="bulb b{k % 3}" cx="{350 + k * 22}" cy="{top - 7 + 3 * __import__("math").sin(k / 20 * 3.14159):.1f}" rx="4" ry="5" fill="#ff3d3d"/>'
        for k in range(21)
    )
    wire = f'<path d="M338 {top - 11} Q564 {top - 3} 790 {top - 11}" fill="none" stroke="{theme["side"]}" stroke-width="1"/>'
    lantern_glow = f'<g filter="url(#glow)" opacity="0.6">{lanterns}</g>' if is_night else ""
    snow = f'<rect x="336" y="{top - 5}" width="456" height="4" rx="2" fill="{SNOW[theme_name][0]}"/>' if festive else ""
    pavement = f'<rect x="0" y="{BACK_LINE}" width="{WIDTH}" height="5" fill="{theme["soft"]}" fill-opacity="0.35"/>'
    return "".join(parts) + snow + wire + lantern_glow + lanterns + pavement


def street_lamp(x: float, theme: dict, is_night: bool) -> str:
    top = ROAD_HEIGHT + 22
    glow = f'<ellipse cx="{x}" cy="{FLOOR}" rx="26" ry="8" fill="#fff3c4" filter="url(#glow)" opacity="0.5"/><circle cx="{x + 6}" cy="{top + 3}" r="9" fill="#fff3c4" filter="url(#glow)" opacity="0.7"/>' if is_night else ""
    return (
        f'{glow}<rect x="{x - 1.5}" y="{top}" width="3" height="{FLOOR - top}" fill="{theme["side"]}"/>'
        f'<path d="M{x} {top + 1} q4 -4 9 -1" fill="none" stroke="{theme["side"]}" stroke-width="2.4"/>'
        f'<rect x="{x + 4}" y="{top + 2}" width="9" height="4" rx="1.5" fill="#fff3c4"/>'
    )


def crow(x: float) -> str:
    """A crow helping itself to a dropped can."""
    return (
        f'<g transform="translate({x} {FLOOR})"><g class="peck">'
        f'<ellipse cx="0" cy="-6" rx="7" ry="4.5" fill="#15131c"/><circle cx="6" cy="-10" r="3.2" fill="#15131c"/>'
        f'<path d="M9 -10.5 l4.5 1.6 l-4.5 1 Z" fill="#3a3a46"/><circle cx="6.8" cy="-10.8" r="0.7" fill="#ffffff"/>'
        f'<path d="M-6 -7 l-6 -2 l1 4 Z" fill="#15131c"/><path d="M-1 -2 v2 M2 -2 v2" stroke="#3a3a46" stroke-width="1"/></g>'
        f'{chuhai_can(16, 1, 10, 90)}</g>'
    )


def cat(x: float) -> str:
    """A cat asleep by the station, ignoring all of it."""
    return (
        f'<g transform="translate({x} {FLOOR})">'
        f'<ellipse cx="0" cy="-4" rx="9" ry="5" fill="#e0a25a"/><circle cx="7" cy="-7" r="4" fill="#e0a25a"/>'
        f'<path d="M4.5 -10 l1 -3.5 l2 2.4 Z M8 -10.5 l1.5 -3.2 l1.4 2.8 Z" fill="#e0a25a"/>'
        f'<path d="M6 -7 h2.2 M8.8 -7 h1.4" stroke="#5a3a24" stroke-width="0.7"/>'
        f'<path d="M-9 -3 q-5 1 -3 -5" fill="none" stroke="#e0a25a" stroke-width="2.4" stroke-linecap="round"/>'
        f'<path d="M-4 -7 h4 M-3 -4 h4" stroke="#c07f3a" stroke-width="0.8"/></g>'
    )


def square(theme_name: str, theme: dict, festive: bool, is_night: bool) -> str:
    top = ROAD_HEIGHT
    ground = theme["ground"]
    tiles = "".join(f'<rect x="{x}" y="{top}" width="1" height="{SQUARE_HEIGHT}" fill="{theme["cell_b"]}"/>' for x in range(0, WIDTH, 24))
    tiles += "".join(f'<rect x="0" y="{y}" width="{WIDTH}" height="1" fill="{theme["cell_b"]}"/>' for y in range(top + 20, STREET_HEIGHT, 22))
    students = ["#e26d5a", "#4f9d69", "#3d6fd1", "#d9a23a", "#8a5cd1", "#2b2b38"]
    suits = SUITS
    crowd = (
        # three salarymen under the gate, finishing a round
        person(150, suits[0], "stand", 9, can=True)
        + person(176, suits[1], "drink", 7, tie=True)
        + person(204, students[0], "drink", 8, hair="#6b3b1f")
        + person(262, students[3], "selfie", 10, hair="#c9853f")
        # outside the ramen shop: one sat on the kerb, one asleep
        + person(392, students[1], "sit", 1, can=True, y=FLOOR - 2)
        + person(452, students[5], "lie", 0, can=True)
        # the smoking spot
        + person(558, suits[1], "smoke", 2)
        + person(614, students[3], "smoke", 3, hair="#c9853f")
        + person(638, suits[2], "smoke", 11, tie=True)
        # a friend waits while he throws up his ramen against the lamp post
        + person(722, students[2], "drink", 4)
        + person(758, students[4], "puke", 5, hair="#6b3b1f")
        # at the station: people going home
        + person(1010, suits[1], "stand", 13)
        + person(1052, students[1], "drink", 14)
        + person(1096, suits[2], "stand", 12)
    )
    litter = "".join(chuhai_can(x, FLOOR + 2, 11, tilt) for x, tilt in [(420, 90), (510, 80), (600, 90), (868, 90)])
    rolling = f'<g class="roll"><g class="spin">{chuhai_can(0, FLOOR + 1, 11, 90)}</g></g>'
    bubble = (
        f'<g class="pop"><rect x="164" y="{FLOOR - 66}" width="54" height="15" rx="7" fill="#ffffff"/>'
        f'<path d="M180 {FLOOR - 52} l-3 6 l8 -6 Z" fill="#ffffff"/>'
        f'<text x="191" y="{FLOOR - 55}" text-anchor="middle" font-family="{JP}" font-size="9" font-weight="800" fill="#1d1a24">かんぱーい</text></g>'
    )
    walkers = "".join(
        f'<g class="walk" style="animation-duration:{secs}s;animation-delay:-{delay}s">{person(0, coat, "walk", i, y=FLOOR + 5)}</g>'
        for i, (coat, secs, delay) in enumerate([(suits[2], 46, 0), (students[2], 38, 17), (suits[0], 52, 30)])
    )
    snow_edge = "".join(
        f'<ellipse cx="{x}" cy="{STREET_HEIGHT}" rx="{9 + scatter(x, 7) % 6}" ry="{2.4 + scatter(7, x) % 3 * 0.6:.1f}" fill="{SNOW[theme_name][0]}" fill-opacity="0.9"/>'
        for x in range(0, WIDTH + 12, 17)
    ) if festive else ""
    pools = "".join(
        f'<ellipse cx="{cx}" cy="{FLOOR + 3}" rx="{rx}" ry="11" fill="{color}" opacity="{alpha}" filter="url(#glow)"/>'
        for cx, rx, color, alpha in [
            (190, 120, "#ff3d4f", 0.30),   # under the red gate
            (402, 52, "#ffcf8a", 0.30),    # ramen shop
            (515, 50, "#eaf6ff", 0.32),    # konbini
            (616, 46, "#ff4fa3", 0.26),    # pachinko
            (735, 60, "#b78bff", 0.24),    # karaoke
            (835, 36, "#dff4ff", 0.30),    # vending machines
            (1050, 120, "#fff1cf", 0.30),  # station
        ]
    ) if is_night else ""
    shade = (
        f'<rect y="{top}" width="{WIDTH}" height="{SQUARE_HEIGHT}" fill="url(#dusk)"/>'
    )
    return (
        f'<rect y="{top}" width="{WIDTH}" height="{SQUARE_HEIGHT}" fill="{ground}"/><g opacity="0.45">{tiles}</g>{shade}'
        f'{back_shops(theme_name, theme, festive, is_night)}'
        f'{kabukicho_gate(theme_name, is_night, festive)}'
        f'{station(theme_name, theme, festive, is_night)}'
        f'{vending_machines(theme_name, theme, festive, is_night)}'
        f'{street_lamp(449, theme, is_night)}{street_lamp(784, theme, is_night)}'
        f'{smoking_spot(theme, is_night)}'
        f'{pools}{litter}{crow(872)}{cat(1150)}{crowd}{bubble}{rolling}{walkers}{snow_edge}'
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
              "Takadanobaba station, where people drink 9% lemon chuhai, smoke at the ashtray, throw up noodles and sleep on the pavement.")
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{STREET_HEIGHT}" viewBox="0 0 {WIDTH} {STREET_HEIGHT}" role="img" aria-label="{spoken}">
  <title>Kabukicho and the station square</title>
  <defs>
    <linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000000" stop-opacity="{0.28 if theme_name == "dark" else 0.08}"/><stop offset="0.7" stop-color="#000000" stop-opacity="0"/></linearGradient>
    <clipPath id="road"><rect width="{WIDTH}" height="{STREET_HEIGHT}" rx="10"/></clipPath>
    <filter id="glow" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="6"/></filter>
  </defs>
  <style>
    .v {{ animation: linear infinite; }}
    .right {{ animation-name: right; }}
    .left {{ animation-name: left; }}
    @keyframes right {{ from {{ transform: translateX(-130px); }} to {{ transform: translateX({WIDTH + 70}px); }} }}
    @keyframes left {{ from {{ transform: translateX({WIDTH + 70}px); }} to {{ transform: translateX(-130px); }} }}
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
    .steam {{ animation: steam 2.4s ease-out infinite; }}
    .puff {{ animation: puff 3.3s ease-out infinite; transform-box: fill-box; transform-origin: 50% 50%; opacity: .5; }}
    @keyframes puff {{ 0% {{ opacity: 0; transform: translate(0, 0) scale(.5); }} 15% {{ opacity: .75; }} 100% {{ opacity: 0; transform: translate(5px, -16px) scale(1.8); }} }}
    .hurl {{ stroke-dasharray: 2.4 1.6; animation: hurl .5s linear infinite; }}
    @keyframes hurl {{ to {{ stroke-dashoffset: -4; }} }}
    @keyframes steam {{ 0% {{ opacity: 0; transform: translateY(4px); }} 30% {{ opacity: .8; }} 100% {{ opacity: 0; transform: translateY(-8px); }} }}
    .flash {{ opacity: 0; animation: flash 4s steps(1) infinite; }}
    @keyframes flash {{ 0%, 92%, 100% {{ opacity: 0; }} 93%, 95% {{ opacity: .95; }} }}
    .flick {{ animation: flick 5s steps(1) infinite; }}
    @keyframes flick {{ 0%, 100% {{ opacity: 1; }} 71% {{ opacity: .3; }} 73% {{ opacity: 1; }} 75% {{ opacity: .5; }} 77% {{ opacity: 1; }} }}
    .sing {{ animation: sing .9s ease-in-out infinite alternate; }}
    @keyframes sing {{ from {{ transform: translateY(0); }} to {{ transform: translateY(-1.6px); }} }}
    .peck {{ animation: peck 1.6s steps(1) infinite; transform-box: fill-box; transform-origin: 30% 100%; }}
    @keyframes peck {{ 0%, 60%, 100% {{ transform: rotate(0); }} 65%, 80% {{ transform: rotate(18deg); }} }}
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
