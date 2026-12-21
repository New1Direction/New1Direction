#!/usr/bin/env python3
"""Draw the project cards into assets/. Each card has its own small animated
illustration and the repo's live star count from data/stats.json.

Run from the repo root:  python3 scripts/build_assets.py
GitHub shows these through <img>, so they use no scripts or web fonts.
Motion is CSS-only and switches off for people who prefer reduced motion.
"""
from __future__ import annotations

import json
import textwrap
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
STATS = ROOT / "data" / "stats.json"

# The dusk palette shared with the city.
CORAL = "#ff7a59"
CREAM = "#f6f1e7"
MIST = "#a9a4c2"
SPARK = "#7ad7f0"
PANEL = "#110f20"
INSET = "#0b0a17"
LINE = "#2b2545"

SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
REDUCED_MOTION = "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }"

CARD_WIDTH, CARD_HEIGHT = 600, 176
ART_X, ART_Y, ART_W, ART_H = 426, 50, 146, 100
BLURB_WRAP = 43

LANGUAGE_COLORS = {"Rust": "#dea584", "Python": "#6ea8dc", "TypeScript": "#5b9bd5", "JavaScript": "#f1e05a", "Objective-C++": "#6866fb"}


# Each drawing fits a 146x100 box and returns (svg, css).
def art_chain() -> tuple[str, str]:
    """korg: a chain of blocks, sealed one after another."""
    blocks = "".join(
        f'<rect class="blk" style="animation-delay:{i * 0.9:.1f}s" x="{8 + i * 48}" y="34" width="32" height="32" rx="7" fill="none" stroke="{CREAM}" stroke-width="2"/>'
        f'<rect class="seal" style="animation-delay:{i * 0.9:.1f}s" x="{17 + i * 48}" y="43" width="14" height="14" rx="3" fill="{CORAL}"/>'
        for i in range(3)
    )
    links = "".join(f'<line x1="{40 + i * 48}" y1="50" x2="{56 + i * 48}" y2="50" stroke="{MIST}" stroke-width="2"/>' for i in range(2))
    css = """
    .seal { opacity: 0; animation: seal 3.6s ease-in-out infinite; }
    .blk { animation: blk 3.6s ease-in-out infinite; }
    @keyframes seal { 0%, 8% { opacity: 0; } 20%, 82% { opacity: 1; } 100% { opacity: 0; } }
    @keyframes blk { 0%, 8% { stroke-opacity: .35; } 20%, 82% { stroke-opacity: 1; } 100% { stroke-opacity: .35; } }"""
    return links + blocks, css


def art_checks() -> tuple[str, str]:
    """korgex: lines of work, each ticked off as it is recorded."""
    rows = "".join(
        f'<rect x="8" y="{14 + i * 22}" width="{width}" height="8" rx="4" fill="{MIST}" fill-opacity="0.45"/>'
        f'<path class="tick" style="animation-delay:{i * 0.7:.1f}s" d="M{118} {18 + i * 22} l5 5 l9 -10" fill="none" stroke="{CORAL}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        for i, width in enumerate([86, 62, 98, 74])
    )
    css = """
    .tick { stroke-dasharray: 22; stroke-dashoffset: 22; animation: tick 4.4s ease-out infinite; }
    @keyframes tick { 0%, 6% { stroke-dashoffset: 22; } 16%, 86% { stroke-dashoffset: 0; } 100% { stroke-dashoffset: 22; } }"""
    return rows, css


def art_burn() -> tuple[str, str]:
    """ningen-shikkaku: a key on a countdown that fades when time runs out."""
    art = (
        f'<circle cx="73" cy="50" r="38" fill="none" stroke="{LINE}" stroke-width="5"/>'
        f'<circle class="ring" cx="73" cy="50" r="38" fill="none" stroke="{CORAL}" stroke-width="5" stroke-linecap="round" transform="rotate(-90 73 50)"/>'
        f'<g class="key"><circle cx="62" cy="50" r="9" fill="none" stroke="{CREAM}" stroke-width="3.2"/>'
        f'<path d="M71 50 H94 M86 50 V58 M93 50 V56" fill="none" stroke="{CREAM}" stroke-width="3.2" stroke-linecap="round"/></g>'
    )
    css = """
    .ring { stroke-dasharray: 239; animation: ring 6s linear infinite; }
    .key { animation: key 6s linear infinite; }
    @keyframes ring { 0% { stroke-dashoffset: 0; } 84%, 100% { stroke-dashoffset: 239; } }
    @keyframes key { 0%, 70% { opacity: 1; } 84%, 94% { opacity: 0; } 100% { opacity: 1; } }"""
    return art, css


def art_pulse() -> tuple[str, str]:
    """thumper: a heartbeat that keeps running."""
    beat = "M4 56 H38 L48 30 L60 78 L72 20 L84 62 L92 56 H142"
    art = (
        f'<path d="{beat}" fill="none" stroke="{LINE}" stroke-width="3" stroke-linejoin="round"/>'
        f'<path class="beat" d="{beat}" fill="none" stroke="{CORAL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    css = """
    .beat { stroke-dasharray: 70 300; animation: beat 2.4s linear infinite; }
    @keyframes beat { from { stroke-dashoffset: 70; } to { stroke-dashoffset: -300; } }"""
    return art, css


def art_graph() -> tuple[str, str]:
    """OntologyEX: a map of how the parts of a business connect."""
    nodes = [(24, 50), (62, 20), (62, 80), (104, 34), (124, 74)]
    edges = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (2, 4)]
    art = "".join(
        f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}" stroke="{MIST}" stroke-opacity="0.55" stroke-width="1.8"/>'
        for a, b in edges
    ) + "".join(
        f'<circle class="node" style="animation-delay:{i * 0.55:.2f}s" cx="{x}" cy="{y}" r="8" fill="{CREAM}"/>'
        for i, (x, y) in enumerate(nodes)
    )
    css = f"""
    .node {{ animation: node 3.3s ease-in-out infinite; }}
    @keyframes node {{ 0%, 100% {{ fill: {CREAM}; }} 12% {{ fill: {CORAL}; }} 30% {{ fill: {CREAM}; }} }}"""
    return art, css


def art_plug() -> tuple[str, str]:
    """webmcp-anything: a web address turning into tools."""
    tools = "".join(
        f'<rect class="tool" style="animation-delay:{0.9 + i * 0.35:.2f}s" x="112" y="{16 + i * 26}" width="22" height="18" rx="5" fill="{CREAM}"/>'
        for i in range(3)
    )
    art = (
        f'<rect x="4" y="38" width="62" height="24" rx="12" fill="none" stroke="{CREAM}" stroke-width="2"/>'
        f'<circle cx="17" cy="50" r="4" fill="{SPARK}"/><rect x="26" y="47" width="30" height="6" rx="3" fill="{MIST}"/>'
        f'<path class="wire" d="M68 50 H88 M88 50 C100 50 98 25 112 25 M88 50 H112 M88 50 C100 50 98 77 112 77" fill="none" stroke="{CORAL}" stroke-width="2" stroke-linecap="round"/>'
        + tools
    )
    css = f"""
    .wire {{ stroke-dasharray: 5 7; animation: wire 1.2s linear infinite; }}
    .tool {{ animation: tool 3.6s ease-in-out infinite; }}
    @keyframes wire {{ to {{ stroke-dashoffset: -24; }} }}
    @keyframes tool {{ 0%, 100% {{ fill: {CREAM}; }} 10% {{ fill: {CORAL}; }} 28% {{ fill: {CREAM}; }} }}"""
    return art, css


def art_lens() -> tuple[str, str]:
    """RepoLens: a lens sweeping across a repo."""
    lines = "".join(
        f'<rect x="8" y="{16 + i * 20}" width="{width}" height="8" rx="4" fill="{MIST}" fill-opacity="0.45"/>'
        for i, width in enumerate([112, 84, 124, 70])
    )
    art = lines + (
        f'<g class="lens"><circle cx="34" cy="44" r="22" fill="{PANEL}" fill-opacity="0.55" stroke="{CORAL}" stroke-width="3.2"/>'
        f'<line x1="50" y1="60" x2="64" y2="76" stroke="{CORAL}" stroke-width="4.5" stroke-linecap="round"/>'
        f'<path d="M24 46 l7 7 l13 -15" fill="none" stroke="{CREAM}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></g>'
    )
    css = """
    .lens { animation: lens 5s ease-in-out infinite alternate; }
    @keyframes lens { from { transform: translateX(0); } to { transform: translateX(72px); } }"""
    return art, css


def art_stream() -> tuple[str, str]:
    """okto: broken packets go in one side and come out mended."""
    packets = "".join(f'<rect x="{-150 + i * 30}" y="42" width="16" height="16" rx="4"/>' for i in range(11))
    art = (
        f'<clipPath id="in"><rect x="0" y="0" width="73" height="100"/></clipPath><clipPath id="out"><rect x="73" y="0" width="73" height="100"/></clipPath>'
        f'<g clip-path="url(#in)"><g class="flow" fill="{CORAL}" transform="skewX(-14)">{packets}</g></g>'
        f'<g clip-path="url(#out)"><g class="flow" fill="{CREAM}">{packets}</g></g>'
        f'<rect x="69" y="14" width="8" height="72" rx="4" fill="{SPARK}"/>'
    )
    css = """
    .flow { animation: flow 2.4s linear infinite; }
    @keyframes flow { from { translate: 0 0; } to { translate: 60px 0; } }"""
    return art, css


def art_chip() -> tuple[str, str]:
    """metalpuffer: an Apple-silicon chip pouring out environment steps."""
    pins = "".join(
        f'<rect x="{14 + k * 8}" y="22" width="3" height="6" rx="1" fill="{MIST}"/><rect x="{14 + k * 8}" y="72" width="3" height="6" rx="1" fill="{MIST}"/>'
        f'<rect x="4" y="{32 + k * 8}" width="6" height="3" rx="1" fill="{MIST}"/>'
        for k in range(4)
    )
    lanes = "".join(
        f'<g class="steps" style="animation-duration:{0.5 + k * 0.17:.2f}s">'
        + "".join(f'<rect x="{58 + j * 16}" y="{33 + k * 10}" width="8" height="4" rx="2" fill="{SPARK if k % 2 else CREAM}"/>' for j in range(7))
        + "</g>"
        for k in range(4)
    )
    art = (
        f'<clipPath id="lanes"><rect x="56" y="20" width="90" height="60"/></clipPath>{pins}'
        f'<rect x="10" y="28" width="44" height="44" rx="7" fill="{PANEL}" stroke="{CREAM}" stroke-width="2"/>'
        f'<rect class="core" x="20" y="38" width="24" height="24" rx="4" fill="{CORAL}"/>'
        f'<text x="32" y="55" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" fill="{PANEL}">M4</text>'
        f'<g clip-path="url(#lanes)">{lanes}</g>'
    )
    css = """
    .steps { animation: steps .6s linear infinite; }
    .core { animation: core 1.2s ease-in-out infinite; }
    @keyframes steps { from { transform: translateX(-16px); } to { transform: translateX(0); } }
    @keyframes core { 0%, 100% { opacity: 1; } 50% { opacity: .7; } }"""
    return art, css


def art_sandbox() -> tuple[str, str]:
    """Recodeing: an agent at work inside a locked sandbox, every step written to the log."""
    log = "".join(
        f'<rect class="entry" style="animation-delay:{i * 0.8:.1f}s" x="10" y="{24 + i * 14}" width="{w}" height="6" rx="3" fill="{MIST}"/>'
        for i, w in enumerate([60, 44, 70, 52])
    )
    art = (
        f'<rect x="2" y="12" width="142" height="80" rx="10" fill="none" stroke="{CORAL}" stroke-width="2" stroke-dasharray="6 5"/>'
        f'{log}'
        f'<text x="92" y="58" font-family="{MONO}" font-size="20" font-weight="700" fill="{CREAM}">&gt;</text>'
        f'<rect class="cursor" x="108" y="44" width="9" height="16" rx="2" fill="{CORAL}"/>'
        f'<g transform="translate(118 2)"><path d="M4 10 v-4 a5 5 0 0 1 10 0 v4" fill="none" stroke="{CREAM}" stroke-width="2.2"/>'
        f'<rect x="1" y="10" width="16" height="12" rx="3" fill="{CREAM}"/><circle cx="9" cy="16" r="2" fill="{PANEL}"/></g>'
    )
    css = """
    .entry { opacity: 0; animation: entry 4s ease-out infinite; }
    .cursor { animation: cursor 1.1s steps(1) infinite; }
    @keyframes entry { 0% { opacity: 0; transform: translateX(-6px); } 10%, 85% { opacity: .55; transform: none; } 100% { opacity: 0; } }
    @keyframes cursor { 0%, 55% { opacity: 1; } 56%, 100% { opacity: 0; } }"""
    return art, css


def art_pin() -> tuple[str, str]:
    """tack: a log sheet pinned in place, lines added and never rewritten."""
    lines = "".join(
        f'<rect class="logline" style="animation-delay:{i * 0.6:.1f}s" x="38" y="{46 + i * 13}" width="{w}" height="6" rx="3" fill="{MIST}"/>'
        for i, w in enumerate([70, 48, 60])
    )
    art = (
        f'<rect x="26" y="26" width="94" height="66" rx="8" fill="none" stroke="{CREAM}" stroke-width="2"/>'
        f'{lines}'
        f'<g class="pin"><line x1="73" y1="20" x2="73" y2="36" stroke="{CORAL}" stroke-width="3" stroke-linecap="round"/>'
        f'<circle cx="73" cy="16" r="9" fill="{CORAL}"/><circle cx="70" cy="13" r="2.5" fill="{CREAM}" fill-opacity="0.7"/></g>'
    )
    css = """
    .logline { animation: logline 4.2s ease-out infinite; }
    .pin { animation: pin 4.2s cubic-bezier(.3, 1.6, .5, 1) infinite; }
    @keyframes logline { 0% { opacity: 0; } 12%, 88% { opacity: .6; } 100% { opacity: 0; } }
    @keyframes pin { 0% { transform: translateY(-12px); } 10%, 100% { transform: none; } }"""
    return art, css


def art_folder() -> tuple[str, str]:
    """dogu: tools kept as files in a folder, picked one at a time."""
    rows = "".join(
        f'<rect x="24" y="{45 + i * 15}" width="8" height="8" rx="2" fill="{SPARK}"/>'
        f'<rect x="38" y="{46 + i * 15}" width="{w}" height="6" rx="3" fill="{MIST}" fill-opacity="0.6"/>'
        for i, w in enumerate([64, 46, 72])
    )
    art = (
        f'<path d="M12 30 a6 6 0 0 1 6 -6 h30 l9 9 h71 a6 6 0 0 1 6 6 v45 a6 6 0 0 1 -6 6 h-110 a6 6 0 0 1 -6 -6 z" fill="none" stroke="{CREAM}" stroke-width="2" stroke-linejoin="round"/>'
        f'<rect class="pick" x="18" y="41" width="110" height="16" rx="5" fill="{CORAL}" fill-opacity="0.2" stroke="{CORAL}" stroke-width="1.5"/>'
        f'{rows}'
    )
    css = """
    .pick { animation: pick 3.6s steps(1) infinite; }
    @keyframes pick { 0% { transform: translateY(0); } 33% { transform: translateY(15px); } 66% { transform: translateY(30px); } }"""
    return art, css


def art_voice() -> tuple[str, str]:
    """kotoba: a voice held down on one side, words coming out the other."""
    bars = "".join(
        f'<rect class="bar" style="animation-delay:{i * 0.13:.2f}s" x="{8 + i * 11}" y="{50 - h // 2}" width="6" height="{h}" rx="3" fill="{CORAL}"/>'
        for i, h in enumerate([22, 46, 30, 58, 26])
    )
    words = "".join(
        f'<rect class="word" style="animation-delay:{0.4 + i * 0.5:.1f}s" x="78" y="{28 + i * 16}" width="{w}" height="8" rx="4" fill="{CREAM if i == 0 else MIST}"/>'
        for i, w in enumerate([60, 44, 54])
    )
    art = bars + f'<path d="M64 50 h6" stroke="{MIST}" stroke-width="2" stroke-linecap="round"/>' + words
    css = """
    .bar { transform-box: fill-box; transform-origin: center; animation: bar .9s ease-in-out infinite alternate; }
    .word { transform-box: fill-box; transform-origin: left center; animation: word 3.6s ease-out infinite; }
    @keyframes bar { from { transform: scaleY(.35); } to { transform: scaleY(1); } }
    @keyframes word { 0% { transform: scaleX(0); } 18%, 88% { transform: scaleX(1); } 100% { transform: scaleX(0); } }"""
    return art, css


def art_wrap() -> tuple[str, str]:
    """pretexter: lines of text measured and wrapped again as the column narrows."""
    lines = "".join(
        f'<rect class="wrap" x="10" y="{14 + i * 16}" width="112" height="8" rx="4" fill="{CREAM if i == 0 else MIST}" fill-opacity="{1 if i == 0 else 0.6}"/>'
        for i in range(3)
    )
    art = (
        lines
        + f'<rect class="wrap spill" x="10" y="62" width="40" height="8" rx="4" fill="{MIST}" fill-opacity="0.6"/>'
        f'<rect class="extra" x="10" y="78" width="30" height="8" rx="4" fill="{MIST}" fill-opacity="0.6"/>'
        f'<g class="rule"><line x1="128" y1="6" x2="128" y2="94" stroke="{CORAL}" stroke-width="2" stroke-dasharray="4 4"/>'
        f'<path d="M122 6 h12 M122 94 h12" stroke="{CORAL}" stroke-width="2" stroke-linecap="round"/></g>'
    )
    css = """
    .wrap { transform-box: fill-box; transform-origin: left center; animation: narrow 5s ease-in-out infinite alternate; }
    .spill { animation-name: spill; }
    .extra { animation: extra 5s ease-in-out infinite alternate; }
    .rule { animation: rule 5s ease-in-out infinite alternate; }
    @keyframes narrow { from { transform: scaleX(1); } to { transform: scaleX(.62); } }
    @keyframes spill { from { transform: scaleX(1); } to { transform: scaleX(1.65); } }
    @keyframes extra { 0%, 45% { opacity: 0; } 100% { opacity: 1; } }
    @keyframes rule { from { transform: translateX(0); } to { transform: translateX(-44px); } }"""
    return art, css


def art_blur() -> tuple[str, str]:
    """redact: a screen recording where the secret turns into pixels."""
    pixels = "".join(
        f'<rect class="px" style="animation-delay:{i * 0.07:.2f}s" x="{18 + i * 12}" y="43" width="11" height="12" fill="{[CORAL, CREAM, MIST][i % 3]}"/>'
        for i in range(7)
    )
    art = (
        f'<rect x="6" y="14" width="134" height="72" rx="9" fill="none" stroke="{CREAM}" stroke-width="2"/>'
        f'<circle class="rec" cx="126" cy="27" r="4.5" fill="{CORAL}"/>'
        f'<rect x="18" y="26" width="64" height="7" rx="3.5" fill="{MIST}" fill-opacity="0.45"/>'
        f'<rect x="18" y="66" width="92" height="7" rx="3.5" fill="{MIST}" fill-opacity="0.45"/>'
        f'<rect class="plain" x="18" y="44" width="83" height="10" rx="3" fill="{SPARK}"/>'
        f'{pixels}'
    )
    css = """
    .plain { animation: plain 4.5s ease-in-out infinite; }
    .px { animation: px 4.5s ease-in-out infinite; }
    .rec { animation: rec 1.4s steps(1) infinite; }
    @keyframes plain { 0%, 22% { opacity: 1; } 34%, 90% { opacity: 0; } 100% { opacity: 1; } }
    @keyframes px { 0%, 22% { opacity: 0; } 34%, 90% { opacity: 1; } 100% { opacity: 0; } }
    @keyframes rec { 0%, 60% { opacity: 1; } 61%, 100% { opacity: .25; } }"""
    return art, css


CARDS = [
    ("metalpuffer", "Objective-C++", "Reinforcement learning on Apple silicon. Native Metal, zero dependencies, 60M+ steps a second on an M4.", art_chip),
    ("Recodeing", "Rust", "A coding agent you can leave running: sandboxed, can't push, stops at the spend limit you set.", art_sandbox),
    ("korg", "Rust", "A tamper-evident, replayable ledger of what an AI agent did and why.", art_chain),
    ("korgex", "Python", "A coding agent for any model that keeps a checkable record of every change.", art_checks),
    ("ningen-shikkaku", "Rust", "Secrets for AI agents that live in locked memory and vanish when your session ends.", art_burn),
    ("thumper", "Rust", "The fast local runner under korgex, with warm sandboxes and self-repair.", art_pulse),
    ("OntologyEX", "Python", "Point an agent at a repo and get back the business it runs, every claim cited.", art_graph),
    ("webmcp-anything", "TypeScript", "Turn any URL into tools an AI agent can call. One endpoint, no per-site build.", art_plug),
    ("RepoLens", "JavaScript", "A Chrome extension with a straight answer on whether a repo is ready to use.", art_lens),
    ("okto", "Python", "A self-healing local proxy for AI agent traffic: inspect, repair and replay.", art_stream),
    ("tack", "TypeScript", "A terminal coding agent that runs tools in an OS sandbox and keeps a log you can verify.", art_pin),
    ("dogu", "Rust", "Code mode for your MCP tools: a quarter of the cost, half the time.", art_folder),
    ("kotoba", "Rust", "An offline hold-to-talk dictation keyboard for Android, with the speech engine written in Rust.", art_voice),
    ("pretexter", "TypeScript", "Text layout without the DOM, and the toolkit that makes AI agents experts at it.", art_wrap),
    ("redact", "Rust", "Blur secrets in screen recordings. OCR finds API keys, wallets and emails, then pixelates them.", art_blur),
]


def load_stats() -> dict:
    try:
        return json.loads(STATS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def card(name: str, language: str, blurb: str, draw, stars: int | None) -> str:
    art, css = draw()
    lines = textwrap.wrap(blurb, BLURB_WRAP)[:3]
    text = "\n".join(
        f'<text x="28" y="{84 + i * 23}" font-family="{SANS}" font-size="16" fill="{MIST}">{escape(line)}</text>'
        for i, line in enumerate(lines)
    )
    star_text = "" if stars is None else f'<text x="{CARD_WIDTH - 28}" y="33" text-anchor="end" font-family="{SANS}" font-size="14" fill="{CREAM}" fill-opacity="0.85">★ {stars}</text>'
    nudge = max(0, len(language) - 10) * 8   # long language names move left, clear of the star count
    spoken = f"{name}: {blurb} {language}." + ("" if stars is None else f" {stars} stars.")
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_WIDTH}" height="{CARD_HEIGHT}" viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" role="img" aria-label="{escape(spoken)}">
  <title>{escape(name)}</title>
  <style>{css}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{CARD_WIDTH - 1}" height="{CARD_HEIGHT - 1}" rx="16.5" fill="{PANEL}" stroke="{LINE}"/>
  <rect x="{ART_X - 10}" y="{ART_Y - 6}" width="{ART_W + 20}" height="{ART_H + 12}" rx="12" fill="{INSET}"/>
  <text x="28" y="48" font-family="{MONO}" font-size="21" font-weight="700" fill="{CREAM}">{escape(name)}</text>
  <circle cx="{CARD_WIDTH - 148 - nudge}" cy="28" r="5" fill="{LANGUAGE_COLORS[language]}"/>
  <text x="{CARD_WIDTH - 138 - nudge}" y="33" font-family="{SANS}" font-size="14" fill="{MIST}">{language}</text>
  {star_text}
  {text}
  <g transform="translate({ART_X} {ART_Y})">{art}</g>
</svg>"""


def main() -> None:
    stats = load_stats()
    ASSETS.mkdir(exist_ok=True)
    for name, language, blurb, draw in CARDS:
        stars = stats.get(name, {}).get("stars")
        (ASSETS / f"card-{name.lower()}.svg").write_text(card(name, language, blurb, draw, stars).strip() + "\n", encoding="utf-8")
    print(f"Cards drawn: {len(CARDS)}")


if __name__ == "__main__":
    main()
