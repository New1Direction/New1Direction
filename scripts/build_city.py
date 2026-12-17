#!/usr/bin/env python3
"""Draw the living city: a sky with a headline made of lights, one tower per
repo, and a ticker of the people who lit a window.

Run from the repo root:  python3 scripts/build_city.py
Each piece is drawn twice, as night (dark theme) and dawn (light theme).
The art is plain SVG with CSS motion, which GitHub shows through <img>.
"""
from __future__ import annotations

import json
from datetime import date
from html import escape
from pathlib import Path

from city_config import THEMES, TOWERS
from drawing import MONO, REDUCED_MOTION, SANS
from sky import sky
from tower import COLUMNS, GARDEN_GREENS, PITCH, columns_for, tower, width_for

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"

TICKER_NAMES = 24

def load(name: str, fallback):
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fallback


def write(name: str, svg: str) -> None:
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / name).write_text(svg.strip() + "\n", encoding="utf-8")


# ---------------------------------------------------------------- the towers
def share_guest_windows(total: int, towers: int) -> list[int]:
    """Spread visitor windows across the towers, one at a time."""
    return [total // towers + (1 if i < total % towers else 0) for i in range(towers)]


# ---------------------------------------------------------------- the ticker
def avatar_for(login: str) -> str | None:
    try:
        return (DATA / "avatars" / f"{login.lower()}.b64").read_text(encoding="utf-8").strip()
    except OSError:
        return None


def empty_ticker(theme: dict, width: int, height: int) -> str:
    """Before anyone has lit a window, the strip holds still and asks for the first one."""
    invite = "Be the first to light a window."
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{invite} Press here and your name joins the skyline.">
  <title>Light a window</title>
  <style>
    .dot {{ animation: pulse 1.8s ease-in-out infinite; }}
    .go {{ animation: nudge 1.8s ease-in-out infinite; }}
    @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .25; }} }}
    @keyframes nudge {{ 0%, 100% {{ transform: translateX(0); }} 50% {{ transform: translateX(5px); }} }}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="26.5" fill="{theme["cell_a"]}" fill-opacity="0.55" stroke="{theme["ground"]}"/>
  <circle class="dot" cx="26" cy="27" r="5" fill="{theme["accent"]}"/>
  <text x="46" y="33" font-family="{SANS}" font-size="17" font-weight="700" fill="{theme["ink"]}">{invite}</text>
  <text x="{width - 56}" y="32.5" text-anchor="end" font-family="{MONO}" font-size="14" fill="{theme["soft"]}">press here and your name joins the skyline</text>
  <path class="go" d="M{width - 44} 27 h14 m-5 -5 l5 5 l-5 5" fill="none" stroke="{theme["accent"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""


def ticker(theme_name: str, visitors: list[dict]) -> str:
    theme = THEMES[theme_name]
    width, height = 1200, 54
    count = len(visitors)
    if count == 0:
        return empty_ticker(theme, width, height)
    char = 9.1  # rough width of one monospace letter at this size
    lead = f"{count} window{'' if count == 1 else 's'} lit by visitors"
    parts = [f'<text x="0" y="33" font-family="{MONO}" font-size="15" fill="{theme["ink"]}" fill-opacity="0.9">{escape(lead)}</text>']
    x = len(lead) * char + 34
    defs = []
    for index, visitor in enumerate(reversed(visitors[-TICKER_NAMES:])):
        login = visitor["login"]
        image = avatar_for(login)
        if image:
            defs.append(f'<clipPath id="a{index}"><circle cx="{x + 15:.0f}" cy="27" r="15"/></clipPath>')
            parts.append(f'<image href="{image}" x="{x:.0f}" y="12" width="30" height="30" clip-path="url(#a{index})"/>')
        else:
            parts.append(f'<circle cx="{x + 15:.0f}" cy="27" r="15" fill="{theme["cell_b"]}"/>')
        parts.append(f'<circle cx="{x + 15:.0f}" cy="27" r="15" fill="none" stroke="{theme["lit_guest"]}" stroke-opacity="0.6"/>')
        parts.append(f'<text x="{x + 38:.0f}" y="33" font-family="{MONO}" font-size="15" fill="{theme["ink"]}">@{escape(login)}</text>')
        x += 38 + (len(login) + 1) * char + 30
    # The strip repeats after `run` pixels, so the loop is seamless at any length.
    run = max(width, int(x) + 60)
    line = "".join(parts)
    spoken = lead + ("" if not count else ". Latest: " + ", ".join(v["login"] for v in reversed(visitors[-TICKER_NAMES:])))
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(spoken)}">
  <title>Windows lit by visitors</title>
  <defs><clipPath id="c"><rect x="44" width="{width - 60}" height="{height}"/></clipPath>{''.join(defs)}</defs>
  <style>
    .run {{ animation: scroll {max(20, run // 50)}s linear infinite; }}
    .dot {{ animation: pulse 1.8s ease-in-out infinite; }}
    @keyframes scroll {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-{run}px); }} }}
    @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .25; }} }}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="26.5" fill="{theme["cell_a"]}" fill-opacity="0.55" stroke="{theme["ground"]}"/>
  <circle class="dot" cx="26" cy="27" r="5" fill="{theme["lit_guest"] if count else theme["accent"]}"/>
  <g clip-path="url(#c)"><g class="run">
    <g transform="translate(56 0)">{line}</g>
    <g transform="translate({56 + run} 0)">{line}</g>
  </g></g>
</svg>"""


# ------------------------------------------------------------------ the vote
def tally(votes: dict) -> dict[str, int]:
    counts = {tower["repo"]: 0 for tower in TOWERS}
    for choice in votes.values():
        if choice in counts:
            counts[choice] += 1
    return counts


def garden_winner(counts: dict[str, int]) -> str | None:
    """The tower with the most votes. Ties go to the tower further left."""
    best = max(counts.values(), default=0)
    return next((name for name, votes in counts.items() if votes == best), None) if best else None


def vote_button(theme_name: str, name: str, votes: int, is_winning: bool, columns: int = COLUMNS) -> str:
    """A leaf under each tower. It stays a quiet leaf until the tower has votes, then shows the count."""
    theme = THEMES[theme_name]
    fill = GARDEN_GREENS[1] if is_winning else theme["cell_a"]
    ink = "#ffffff" if is_winning else theme["ink"]
    leaf = "#ffffff" if is_winning else GARDEN_GREENS[0]
    label = f"Vote for {name} to get the rooftop garden. {votes} vote{'' if votes == 1 else 's'} so far."
    if votes:
        pill = (
            f'<rect x="12.5" y="5.5" width="62" height="25" rx="12.5" fill="{fill}" stroke="{GARDEN_GREENS[0] if is_winning else theme["ground"]}"/>'
            f'<path d="M29 24 q-5 -9.5 5 -11 q1.6 9.5 -5 11z" fill="{leaf}"/>'
            f'<text x="52" y="23" text-anchor="middle" font-family="{SANS}" font-size="13.5" font-weight="700" fill="{ink}">{votes}</text>'
        )
    else:
        pill = (
            f'<rect x="27.5" y="5.5" width="32" height="25" rx="12.5" fill="{fill}" fill-opacity="0.7" stroke="{theme["ground"]}"/>'
            f'<path class="leaf" d="M41 24 q-5 -9.5 5 -11 q1.6 9.5 -5 11z" fill="{leaf}"/>'
        )
    # Under a wider flagship the picture widens to match, and the leaf moves to stay under the windows.
    width = width_for(columns)
    shift = (columns - COLUMNS) * PITCH / 2
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="36" viewBox="0 0 {width} 36" role="img" aria-label="{escape(label)}">
  <title>Vote for {escape(name)}</title>
  <style>
    .leaf {{ animation: sway 3.4s ease-in-out infinite; transform-box: fill-box; transform-origin: 30% 100%; }}
    @keyframes sway {{ 0%, 100% {{ transform: rotate(-7deg); }} 50% {{ transform: rotate(9deg); }} }}
    {REDUCED_MOTION}
  </style>
  <g transform="translate({shift:g} 0)">{pill}</g>
</svg>"""


# --------------------------------------------------------- repo.ing, live
REPOING_MINT = "#5fe3a1"


def fees_strip(fees_sol: str) -> str:
    """One live figure from repo.ing's public badge. Dark on both themes,
    to sit under the repo.ing showcase."""
    width, height = 1200, 64
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(fees_sol)} SOL in builder fees earned by the repo.ing repository's own market, including paid and unpaid fees. Refreshed daily from repo.ing.">
  <title>repo.ing builder fees</title>
  <style>
    .live {{ animation: live 1.8s ease-in-out infinite; }}
    @keyframes live {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .2; }} }}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="18.5" fill="#0b120f" stroke="{REPOING_MINT}" stroke-opacity="0.28"/>
  <circle class="live" cx="34" cy="32" r="6" fill="{REPOING_MINT}"/>
  <text x="54" y="41" font-family="{SANS}" font-size="27" font-weight="800" letter-spacing="-0.6" fill="{REPOING_MINT}">{escape(fees_sol)} SOL</text>
  <text x="{66 + len(fees_sol + ' SOL') * 15.5:.0f}" y="39" font-family="{SANS}" font-size="18" fill="#ffffff" fill-opacity="0.82">in builder fees earned by the repo.ing repo's own market</text>
  <text x="{width - 28}" y="38" text-anchor="end" font-family="{MONO}" font-size="13" fill="#ffffff" fill-opacity="0.45">live from repo.ing, daily</text>
</svg>"""


def main() -> None:
    stats = load("stats.json", {})
    visitors = load("visitors.json", [])
    extras = load("extras.json", {})
    counts = tally(load("votes.json", {}))
    winner = garden_winner(counts)
    today = date.today()
    shares = share_guest_windows(len(visitors), len(TOWERS))
    if extras.get("repoing_fees_sol"):
        write("repoing-fees.svg", fees_strip(str(extras["repoing_fees_sol"])))
    for theme_name in THEMES:
        write(f"sky-{theme_name}.svg", sky(theme_name, today, str(extras.get("joined", ""))))
        write(f"ticker-{theme_name}.svg", ticker(theme_name, visitors))
        for index, config in enumerate(TOWERS):
            name = config["repo"]
            slug = name.lower().replace(".", "-")
            write(
                f"tower-{slug}-{theme_name}.svg",
                tower(theme_name, index, config, stats.get(name, {}), shares[index], today, has_garden=name == winner),
            )
            write(f"vote-{slug}-{theme_name}.svg", vote_button(theme_name, name, counts[name], name == winner, columns_for(config)))
    print(f"City drawn: {len(TOWERS)} towers, {len(visitors)} visitor windows, garden on {winner or 'no tower yet'}")


if __name__ == "__main__":
    main()
