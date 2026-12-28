#!/usr/bin/env python3
"""The swarm: 100 runners learning to cross the city's rooftops, drawn as one moving picture.

Every month a new class starts from nothing. Each day it practises a little on the
real skyline, then runs it once, and that run is what the page shows: first the
class on day 1, then the class today. A repo that gains stars grows a taller tower,
so the class has a new jump to learn.

Run from the repo root:  python3 scripts/swarm.py
The class's brain and its scores live in data/swarm.json. Running twice on the same
day practises once and draws the same run.
"""
from __future__ import annotations

import base64
import calendar
import json
import re
from datetime import date
from html import escape
from pathlib import Path

import numpy as np

from city_config import THEMES, TOWERS
from drawing import NEON, REDUCED_MOTION, scatter
from rooftops import GRAVITY, STEP, TICKS, Level, Run
from sky import HEIGHT as SKY_HEIGHT, WIDTH, sky
from tower import GROUND_Y, HEIGHT as TOWER_HEIGHT, columns_for, tower, width_for
from train_swarm import Brain, Trainer

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "swarm.json"
RUNNERS = 100
DOSE = 2                 # practice rounds a day. Two takes a class about a month to get good.
FIRST_SECONDS, TODAY_SECONDS = 6.2, 17.0   # how long each scene runs. Anyone still out there at the end didn't make it.

CITY_SCALE = WIDTH / sum(width_for(columns_for(t)) for t in TOWERS)
CITY_HEIGHT = TOWER_HEIGHT * CITY_SCALE
TOTAL_HEIGHT = round(SKY_HEIGHT + CITY_HEIGHT)


# ------------------------------------------------------------- the class
def pack(brain: Brain) -> dict:
    flat = np.concatenate([q.ravel() for part in (brain.p, brain.m, brain.v) for q in part]).astype(np.float32)
    return {"t": brain.t, "weights": base64.b64encode(flat.tobytes()).decode()}


def unpack(saved: dict) -> Brain:
    brain = Brain()
    flat = np.frombuffer(base64.b64decode(saved["weights"]), np.float32).copy()
    at = 0
    for part in (brain.p, brain.m, brain.v):
        for i, q in enumerate(part):
            part[i] = flat[at:at + q.size].reshape(q.shape)
            at += q.size
    brain.t = saved["t"]
    return brain


def record(level: Level, brain: Brain, seed: int, limit: float = TODAY_SECONDS) -> list[dict]:
    """Run the class once and keep every tick of every runner."""
    rng = np.random.default_rng(seed)
    run = Run(level, RUNNERS, rng, scatter_starts=False)
    run.x[:] = -14 - np.sort(rng.random(RUNNERS)) * 370
    alive, won = np.ones(RUNNERS, bool), np.zeros(RUNNERS, bool)
    ended = np.full(RUNNERS, -1)
    xs, hs, vs, air = [run.x.copy()], [run.h.copy()], [run.vh.copy()], [~run.ground]
    for step in range(int(limit * 60 / TICKS)):
        action, _, _ = brain.act(run.look(), rng)
        for _ in range(TICKS):
            dead = run.tick(action, alive)
            ended[dead] = len(xs)
            alive &= ~dead
            xs.append(run.x.copy()), hs.append(run.h.copy()), vs.append(run.vh.copy()), air.append(~run.ground)
            home = alive & (run.x > level.width + 14)
            ended[home] = len(xs) - 1
            won |= home
            alive &= ~home
        if not alive.any():
            break
    ended[ended < 0] = len(xs) - 1
    xs, hs, vs, air = map(np.array, (xs, hs, vs, air))
    return [{"x": xs[: ended[i] + 1, i], "h": np.maximum(hs[: ended[i] + 1, i], 0), "v": vs[: ended[i] + 1, i],
             "air": air[: ended[i] + 1, i], "won": bool(won[i]), "fell": not won[i] and hs[ended[i], i] <= 1} for i in range(RUNNERS)]


def made_it(traces: list[dict]) -> int:
    return sum(t["won"] for t in traces)


def attend(state: dict, level: Level, today: date) -> tuple[dict, list[dict], list[dict]]:
    """Bring the class up to today. Returns (state, day 1's run, today's run).

    A new month starts a new class. Days the job missed are caught up one by one.
    Both runs are on today's roofs, so what you see always matches the towers."""
    month, seed = today.strftime("%Y-%m"), today.year * 12 + today.month
    if state.get("month") != month or len(state.get("scores", [])) > today.day:
        state = {"month": month, "scores": []}
    brain = unpack(state) if state["scores"] else Brain(seed)
    while len(state["scores"]) < today.day:
        day = len(state["scores"]) + 1
        if day > 1:
            trainer = Trainer(level, brain, seed * 100 + day)
            for _ in range(DOSE):
                trainer.update()
        state["scores"].append(made_it(record(level, brain, seed * 100 + day)))
    now = record(level, brain, seed * 100 + today.day)
    state["scores"][-1] = made_it(now)   # a tower may have grown since this morning; the bar follows the run on show
    state.update(pack(brain))
    return state, record(level, Brain(seed), seed * 100 + 1, FIRST_SECONDS), now


# ------------------------------------------------------- a run as keyframes
def simplify(points: list[tuple[float, float]], slack: float) -> list[tuple[float, float]]:
    """Fewest straight pieces that stay within `slack` of the recorded line."""
    keep, stack = {0, len(points) - 1}, [(0, len(points) - 1)]
    t, x = np.array(points).T
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        line = x[a] + (x[b] - x[a]) * (t[a + 1:b] - t[a]) / (t[b] - t[a])
        off = np.abs(x[a + 1:b] - line)
        k = int(off.argmax())
        if off[k] > slack:
            keep.add(a + 1 + k)
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return [points[i] for i in sorted(keep)]


def arcs(trace: dict) -> list[tuple]:
    """The vertical motion as exact pieces: (start tick, end tick, start height, end height, starting speed or None on a roof)."""
    h, v, air = trace["h"], trace["v"], trace["air"]
    pieces, i, last = [], 0, len(h) - 1
    while i < last:
        j = i + 1
        if air[j]:
            # In the air, speed drops by the same amount every tick until something changes it.
            while j < last and air[j + 1] and abs((v[j + 1] - v[j]) + GRAVITY * STEP) < 1:
                j += 1
            if j < last and not air[j + 1]:
                j += 1
            seconds = (j - i) * STEP
            start = (h[j] - h[i]) / seconds + 0.5 * GRAVITY * seconds
            pieces.append((i, j, float(h[i]), float(h[j]), float(start)))
        else:
            while j < last and not air[j + 1]:
                j += 1
            pieces.append((i, j, float(h[i]), float(h[j]), None))
        i = j
    return pieces


def split_at_top(pieces: list[tuple]) -> list[tuple]:
    out = []
    for a, b, h0, h1, v in pieces:
        peak = v / GRAVITY / STEP if v else 0
        if v and 0.6 < peak < b - a - 0.6:
            top = h0 + v * v / 2 / GRAVITY
            out += [(a, a + peak, h0, top, v), (a + peak, b, top, h1, 0.0)]
        else:
            out.append((a, b, h0, h1, v))
    return out


class Clock:
    """Turns ticks within a scene into percentages of the whole loop."""

    def __init__(self, start: float, loop: float):
        self.start, self.loop = start, loop

    def __call__(self, tick: float) -> str:
        return f"{(self.start + tick * STEP) / self.loop * 100:.3f}".rstrip("0").rstrip(".") + "%"


def num(value: float, places: int = 1) -> str:
    text = f"{value:.{places}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def runner(name: str, trace: dict, clock: Clock, color: int, lane: float, stride: int, golden: str = "") -> tuple[str, str]:
    """One runner as (keyframes, drawing). Sideways and up-and-down are separate, so every jump is a true parabola."""
    n = len(trace["x"]) - 1
    across = simplify([(t, float(x)) for t, x in enumerate(trace["x"])], 0.8)
    x_frames = "".join(f"{clock(t)}{{transform:translateX({num(x)}px)}}" for t, x in across)
    pieces = split_at_top(arcs(trace))
    frames = [f"0%,{clock(0)}{{opacity:0}}"] if clock.start > 0.01 else []
    for k, (a, b, h0, h1, v) in enumerate(pieces):
        ease = ""
        if v is not None and abs(h1 - h0) > 0.3:
            slope = v * (b - a) * STEP / (h1 - h0)
            curve = "var(--d)" if v == 0 else "var(--u)" if abs(slope - 2) < 0.02 else f"cubic-bezier(.33,{num(slope / 3, 3)},.67,{num((1 + slope) / 3, 3)})"
            ease = f";animation-timing-function:{curve}"
        show = ";opacity:1" if k == 0 else ""
        frames.append(f"{clock(a + (0.06 if k == 0 else 0))}{{transform:translateY({num(-h0)}px){show}{ease}}}")
    end_h = pieces[-1][3]
    fell = trace["fell"]
    frames.append(f"{clock(n)}{{transform:translateY({num(-end_h)}px);opacity:1}}")
    frames.append(f"{clock(n + (22 if fell else 6))},to{{transform:translateY({num(-end_h)}px);opacity:0}}")
    css = f"@keyframes x{name}{{{x_frames}}}@keyframes y{name}{{{''.join(frames)}}}"
    tumble = ""
    if fell:
        # From the last time their feet left a roof: head over heels, then flat on the street.
        start = next((a for a, b, h0, h1, v in reversed(pieces) if v is None), 0)
        start = max((b for a, b, h0, h1, v in pieces if v is None), default=start)
        turns = 360 * (1 + scatter(int(name, 36), 5) % 2)
        css += (f"@keyframes z{name}{{0%,{clock(start + (n - start) * 0.35)}{{transform:rotate(0) scale(1)}}{clock(n)}{{transform:rotate({turns}deg) scale(1)}}"
                f"{clock(n + 5)},to{{transform:rotate({turns}deg) scale(2.1,.16)}}}}")
        tumble = f' class="z" style="animation-name:z{name}"'
    body = (
        f'<g class="x" style="animation-name:x{name}"><g class="y" style="animation-name:y{name}"><g{tumble}>'
        f'<use href="#{"best" if golden else "r"}{color}" y="{num(lane)}"/><path class="legs l{stride}" stroke="{golden or f"var(--c{color})"}" transform="translate(0 {num(lane)})" d="M0-5.6L3.4-3L4.2 0M0-5.6L-2.6-3.2L-5.4-2"/>'
        f'</g></g></g>'
    )
    return css, body


def light_trail(trace: dict, lane: float) -> str:
    """The same run as one line, as a long exposure would show it."""
    def at(tick):
        k = min(int(tick), len(trace["x"]) - 2)
        return float(trace["x"][k] + (trace["x"][k + 1] - trace["x"][k]) * (tick - k))
    pieces = arcs(trace)
    path = f"M{num(at(0), 0)} {num(GROUND_Y - pieces[0][2] - 6 + lane)}"
    for a, b, h0, h1, v in pieces:
        x0, x1 = at(a), at(b)
        y1 = num(GROUND_Y - h1 - 6 + lane)
        if v is None:
            path += f"H{num(x1, 0)}"
        else:
            path += f"Q{num((x0 + x1) / 2)} {num(GROUND_Y - (h0 + v * (b - a) * STEP / 2) - 6 + lane)} {num(x1)} {y1}"
    return path


# ------------------------------------------------------------ the airship
DIGITS = {
    "0": ".###.#...##..###.#.###..##...#.###.", "1": "..#...##....#....#....#....#...###.", "2": ".###.#...#....#...#...#...#...#####",
    "3": ".###.#...#....#..##.....##...#.###.", "4": "...#...##..#.#.#..#.#####...#....#.", "5": "######....####.....#....##...#.###.",
    "6": ".###.#....#....####.#...##...#.###.", "7": "#####....#...#...#...#....#....#...", "8": ".###.#...##...#.###.#...##...#.###.",
    "9": ".###.#...##...#.####....#....#.###.", "d": "....#....#.#####...##...##...#.####", "a": "...........###.....#.#####...#.####",
    "y": "..........#...##...#.####....#.###.",
}
PIXEL = 3.3


def led(text: str, x: float, y: float) -> str:
    return "".join(f'<use href="#g{ch}" x="{num(x + k * 6 * PIXEL)}" y="{num(y)}"/>' for k, ch in enumerate(text) if ch != " ")


def led_glyphs() -> str:
    out = []
    for ch, bits in DIGITS.items():
        cells = "".join(f"M{num(i % 5 * PIXEL)} {num(i // 5 * PIXEL)}h2.6v2.6h-2.6z" for i, bit in enumerate(bits) if bit == "#")
        out.append(f'<path id="g{ch}" d="{cells}"/>')
    return "".join(out)


SHIP_X, SHIP_Y = 900, 326


def airship(theme: dict, is_night: bool, scenes: list[dict], loop: float, scores: list[int], days: int) -> tuple[str, str]:
    """An airship with a screen on its side: the day, who is still up, and the class's scores so far."""
    lamp = "#ffd76a" if is_night else "#ffe08a"
    hull = ("#4a3f78", "#1d1738", "#ff7a59") if is_night else ("#ffffff", "#d9c6cf", "#e2553a")
    css, words = [], []
    pitch = 188 / days
    for k, scene in enumerate(scenes):
        clock, begin, end = scene["clock"], scene["clock"].start / loop * 100, scene["until"] / loop * 100
        hidden = "" if len(scenes) == 1 else f' class="scene" style="animation-name:s{k}"'
        if len(scenes) > 1:
            css.append(f"@keyframes s{k}{{0%{{opacity:{1 if begin < 0.1 else 0}}}{begin:.2f}%{{opacity:1}}{end:.2f}%,to{{opacity:{0 if end < 99.9 else 1}}}}}")
        up, rows, steps = RUNNERS, [str(RUNNERS)], []
        for tick in scene["falls"]:
            up -= 1
            rows.append(str(up))
            steps.append(f"{clock(tick)}{{transform:translateY({num(-len(steps) * 30 - 30)}px)}}")
        css.append(f"@keyframes c{k}{{0%{{transform:none}}{''.join(steps)}to{{transform:translateY({-30 * len(steps)}px)}}}}")
        strip = "".join(led(value, 100 - len(value) * 6 * PIXEL, row * 30) for row, value in enumerate(rows))
        rest = "" if k == len(scenes) - 1 else ' opacity="0"'
        i = scene["day"] - 1
        tall = max(1.6, scores[i] * 0.19)
        now = f'<rect x="{num(-93 + i * pitch)}" y="{num(17 - tall)}" width="{num(pitch - 1.2)}" height="{num(tall)}" fill="#fff"/>'
        words.append(
            f'<g{hidden}{rest}>{now}{led("day " + str(scene["day"]), -92, -34)}'
            f'<g clip-path="url(#led)"><g transform="translate(0 -34)"><g class="count" style="animation-name:c{k};--rest:{-30 * len(steps)}px">{strip}</g></g></g></g>'
        )
    bars = "".join(
        f'<rect x="{num(-93 + i * pitch)}" y="{num(17 - max(1.2, s * 0.19))}" width="{num(pitch - 1.2)}" height="{num(max(1.2, s * 0.19))}" fill="{lamp}" fill-opacity="0.5"/>'
        for i, s in enumerate(scores)
    ) + "".join(f'<rect x="{num(-93 + i * pitch)}" y="15.8" width="{num(pitch - 1.2)}" height="1.2" fill="{lamp}" fill-opacity="0.2"/>' for i in range(len(scores), days))
    glow = f'<rect x="-104" y="-44" width="208" height="68" rx="8" fill="{lamp}" opacity="0.28" filter="url(#shipglow)"/>' if is_night else ""
    defs = (
        f'<linearGradient id="hull" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{hull[0]}"/><stop offset=".78" stop-color="{hull[1]}"/><stop offset="1" stop-color="{hull[2]}"/></linearGradient>'
        f'<filter id="shipglow" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="10"/></filter>'
        f'<clipPath id="led"><rect x="20" y="-36" width="84" height="26"/></clipPath>{led_glyphs()}'
    )
    fin = hull[1]
    art = (
        f'<g transform="translate({SHIP_X} {SHIP_Y})"><g class="airship">'
        f'<path d="M-134 -14L-176 -46Q-186 -48 -184 -36L-168 -8L-184 22Q-186 34 -176 32L-134 4Z" fill="{fin}"/><path d="M-176 -46L-134 -14L-140 -8L-168 -8L-184 -36Q-186 -48 -176 -46Z" fill="{hull[0]}" fill-opacity=".55"/>'
        f'<path d="M-34 38h62q-3 15 -14 15h-34q-11 0 -14 -15Z" fill="{fin}"/><path d="M-22 43h7v5h-7zM-10 43h7v5h-7zM2 43h7v5h-7zM14 43h6v5h-6z" fill="{lamp}"/>'
        f'<path d="M-168 -8C-140 -46 -80 -62 0 -62C92 -62 150 -40 160 -10C150 22 92 42 0 42C-80 42 -140 28 -168 -8Z" fill="url(#hull)"/>'
        f'<path d="M-150 -20C-104 -48 -60 -56 0 -56C74 -56 130 -42 150 -18" fill="none" stroke="#fff" stroke-opacity="{0.22 if is_night else 0.9}" stroke-width="2"/>'
        f'{glow}<rect x="-103" y="-43" width="206" height="66" rx="7" fill="#0b0716" stroke="{lamp}" stroke-opacity=".55" stroke-width="1.6"/>'
        f'{bars}<g fill="{lamp}">{"".join(words)}</g>'
        f'<circle class="blinker" cx="160" cy="-10" r="3" fill="#ff5c5c"/><circle class="blinker" style="animation-delay:-.7s" cx="-181" cy="-44" r="2.4" fill="#ff5c5c"/>'
        f'</g></g>'
    )
    css.append(
        ".airship{animation:hover 16s ease-in-out infinite alternate}@keyframes hover{from{transform:translate(-16px,3px)}to{transform:translate(12px,-4px)}}"
        ".blinker{animation:blinker 1.4s steps(2) infinite}@keyframes blinker{50%{opacity:.15}}"
        f".scene{{animation:{loop}s step-end infinite}}.count{{animation:{loop}s step-end infinite;transform:translateY(var(--rest))}}"
    )
    return defs + f'<style>{"".join(css)}</style>', art


# ---------------------------------------------------- putting it together
def parts_of(svg: str, own: str, shared: str) -> tuple[str, str, str]:
    """Take a finished picture apart so it can live inside a bigger one: (defs, css, drawing).
    Its ids get the prefix `own`; its classes and keyframes get `shared`."""
    svg = re.sub(r'\bid="([^"]+)"', rf'id="{own}\1"', svg)
    svg = re.sub(r"url\(#([^)]+)\)", rf"url(#{own}\1)", svg)
    svg = re.sub(r'class="([^"]+)"', lambda m: 'class="' + " ".join(shared + c for c in m[1].split()) + '"', svg)
    css = re.search(r"<style>(.*?)</style>", svg, re.S)[1].replace(REDUCED_MOTION, "")
    names = re.findall(r"@keyframes (\w+)", css)
    css = re.sub(r"(?<![\w.#-])\.([a-zA-Z]\w*)(?=[^{}]*\{)", rf".{shared}\1", css)
    css = re.sub(rf"(@keyframes |animation: |, )({'|'.join(names)})\b", rf"\1{shared}\2", css)
    defs = re.search(r"<defs>(.*?)</defs>", svg, re.S)[1]
    drawing = re.sub(r"<style>.*?</style>|<defs>.*?</defs>|<title>.*?</title>", "", svg, flags=re.S)
    drawing = re.sub(r"^\s*<svg[^>]*>|</svg>\s*$", "", drawing.strip())
    return defs, css, drawing


def city(theme_name: str, stats: dict, guests: list[int], garden: str | None, today: date) -> tuple[str, str, str]:
    """Every tower in one row, in the towers' own units."""
    defs, css, drawing, x = [], "", [], 0
    for index, config in enumerate(TOWERS):
        name = config["repo"]
        d, css, art = parts_of(tower(theme_name, index, config, stats.get(name, {}), guests[index], today, has_garden=name == garden), f"t{index}", "t-")
        defs.append(d)
        drawing.append(f'<g transform="translate({x} 0)">{art}</g>')
        x += width_for(columns_for(config))
    return "".join(defs), css, "".join(drawing)


def runner_shapes(colors: list[str], is_night: bool) -> str:
    out = []
    for i, color in enumerate(colors):
        out.append(
            f'<radialGradient id="h{i}"><stop offset="0" stop-color="{color}" stop-opacity="{0.75 if is_night else 0.35}"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="k{i}" x1="1" x2="0" y1="0" y2="0"><stop offset="0" stop-color="{color}" stop-opacity=".85"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient>'
        )
        for name, ink, size in (("r", color, 11), ("best", "#ffffff" if is_night else "#2a2440", 17)):
            out.append(
                f'<g id="{name}{i}"><circle cy="-8" r="{size}" fill="url(#h{i})"/><path d="M0-12.5L{-22 if name == "r" else -40}-8L0-6Z" fill="url(#k{i})"/>'
                f'<circle cx="1.8" cy="-13.4" r="2.5" fill="{ink}"/><path d="M1.2-10.6L0-5.6M1-9.8L4.4-8L6.4-10M1-9.8L-2.6-8L-3.6-5.6" stroke="{ink}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>'
            )
    return "".join(out)


LANES = [-2.4, -1.2, 0, 1.2, 2.4]
CURTAIN, AFTERGLOW = 0.5, 4.6    # seconds between the two scenes, and for the light trails at the end
REVEAL = 1.3                     # how long the light takes to cross the city


def picture(theme_name: str, stats: dict, runs: list[tuple[int, list[dict]]], scores: list[int], days: int, today: date,
            joined: str = "", guests: list[int] | None = None, garden: str | None = None) -> str:
    """`runs` is what to show, in order, as (day, traces). The last one is today."""
    theme, is_night = THEMES[theme_name], theme_name == "dark"
    colors = NEON[theme_name]
    sky_defs, sky_css, sky_art = parts_of(sky(theme_name, today, joined), "", "s-")
    city_defs, city_css, city_art = city(theme_name, stats, guests or [0] * len(TOWERS), garden, today)

    lengths = [max(len(t["x"]) for t in traces) * STEP for _, traces in runs]
    loop = round(sum(lengths) + CURTAIN * len(runs) + AFTERGLOW, 2)
    css, bodies, scenes, at = [], [], [], 0.0
    for s, (day, traces) in enumerate(runs):
        clock = Clock(at, loop)
        winners = [i for i, t in enumerate(traces) if t["won"]]
        champion = min(winners, key=lambda i: len(traces[i]["x"])) if winners else max(range(len(traces)), key=lambda i: traces[i]["x"].max())
        for i, trace in enumerate(traces):
            name = np.base_repr(s * RUNNERS + i, 36).lower()
            frames, body = runner(name, trace, clock, i % len(colors), LANES[scatter(i, 3) % 5], i % 4, golden=("#fff" if is_night else "#2a2440") if i == champion else "")
            css.append(frames)
            bodies.append((i == champion, body))
        falls = sorted(len(t["x"]) - 1 for t in traces if not t["won"])
        at += lengths[s] + CURTAIN
        scenes.append({"day": day, "clock": clock, "falls": falls, "until": at if s < len(runs) - 1 else loop, "champion": champion})
    bodies = "".join(body for _, body in sorted(bodies, key=lambda b: b[0]))

    # Light trails of today's run: they appear behind the last runner still up, then the whole crossing glows.
    traces, last = runs[-1][1], scenes[-1]
    trails = "".join(f'<path d="{light_trail(t, LANES[scatter(i, 3) % 5])}"/>' for i, t in enumerate(traces) if i != last["champion"])
    best = f'<path d="{light_trail(traces[last["champion"]], LANES[scatter(last["champion"], 3) % 5])}" stroke="{"#fff8dc" if is_night else "#2a2440"}" stroke-width="2.2" stroke-opacity="1"/>'
    champion = traces[last["champion"]]
    done = last["clock"].start + max(len(t["x"]) for t in traces) * STEP
    at_done, lit = f"{done / loop * 100:.2f}%", f"{(done + REVEAL) / loop * 100:.2f}%"
    follow = simplify([(t, float(x)) for t, x in enumerate(champion["x"])], 5)
    at_tick = last["clock"]
    steps = "".join(f"{at_tick(t)}{{transform:translateX({num(x - 1304)}px)}}" for t, x in follow[1:])
    css.append(
        f"@keyframes wave{{0%,{at_done}{{transform:translateX(-1500px)}}{lit},to{{transform:none}}}}"
        f"@keyframes expose{{0%{{opacity:1}}2.2%,{at_done}{{opacity:0}}{(done + 0.05) / loop * 100:.2f}%,to{{opacity:1}}}}"
        f"@keyframes chase{{0%,{at_tick(0)}{{transform:translateX(-1340px)}}{steps}to{{transform:none}}}}"
        f"@keyframes line{{0%{{opacity:1}}2.2%,{at_tick(0)}{{opacity:0}}{at_tick(30)},to{{opacity:1}}}}"
    )
    tour = [colors[k] for k in (0, 3, 1, 4, 2, 5, 0)]
    spectrum = (
        '<linearGradient id="spectrum" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1284" y2="0">'
        + "".join(f'<stop offset="{num(k / 6, 3)}" stop-color="{c}"/>' for k, c in enumerate(tour))
        + '</linearGradient><linearGradient id="fade"><stop offset=".86" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
    )
    ship_defs, ship = airship(theme, is_night, scenes, loop, scores, days)
    made = scores[-1]
    label = (f"i like computers. A neon city at night where each tower is one of my repos. {RUNNERS} small runners learn to cross the rooftops. "
             f"On day {runs[0][0]} of the month {sum(t['won'] for t in runs[0][1])} of them made it. Today, day {runs[-1][0]}, {made} did.")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{TOTAL_HEIGHT}" viewBox="0 0 {WIDTH} {TOTAL_HEIGHT}" role="img" aria-label="{escape(label)}">
<title>i like computers</title>
<defs>{sky_defs}{city_defs}{ship_defs}{runner_shapes(colors, is_night)}{spectrum}<mask id="behind" maskUnits="userSpaceOnUse" x="-20" y="-120" width="1330" height="480"><rect class="wave" x="-20" y="-120" width="1500" height="480" fill="url(#fade)"/></mask><clipPath id="chased"><rect class="chase" x="-20" y="-200" width="1330" height="620"/></clipPath></defs>
<style>{sky_css}{city_css}
svg{{{';'.join(f'--c{i}:{c}' for i, c in enumerate(colors))};--u:cubic-bezier(.33,.67,.67,1);--d:cubic-bezier(.33,0,.67,.33)}}
.x{{animation:{loop}s linear infinite}}.y{{opacity:0;animation:{loop}s linear infinite}}.z{{animation:{loop}s linear infinite;transform-origin:0 -7px}}
.legs{{fill:none;stroke-width:2.1;stroke-linecap:round;stroke-linejoin:round;animation:legs .26s steps(1) infinite}}.l1{{animation-delay:-.07s}}.l2{{animation-delay:-.13s}}.l3{{animation-delay:-.2s}}
@keyframes legs{{50%{{d:path("M0-5.6L1-2.8L-1.4 0M0-5.6L1.8-3.4L.6-1.4")}}}}
.wave{{animation:wave {loop}s linear infinite}}.chase{{animation:chase {loop}s linear infinite}}.expose{{animation:expose {loop}s linear infinite}}.line{{animation:line {loop}s linear infinite}}
{''.join(css)}
{REDUCED_MOTION}</style>
<svg width="{WIDTH}" height="{SKY_HEIGHT}">{sky_art}</svg>
{ship}
<g transform="translate(0 {SKY_HEIGHT}) scale({CITY_SCALE:.5f})">{city_art}
<g class="expose"><g mask="url(#behind)" fill="none" stroke="url(#spectrum)" stroke-width="1.2" stroke-opacity="{0.42 if is_night else 0.4}" stroke-linejoin="round">{trails}</g></g>
<g class="line"><g clip-path="url(#chased)" fill="none" stroke-linejoin="round">{best}</g></g>
<g transform="translate(0 {GROUND_Y})">{bodies}</g></g>
</svg>
"""


def main() -> None:
    from build_city import garden_winner, load, share_guest_windows, tally
    stats, today = load("stats.json", {}), date.today()
    state, first, now = attend(load("swarm.json", {}), Level(stats), today)
    STATE.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    runs = [(today.day, now)] if today.day == 1 else [(1, first), (today.day, now)]
    guests = share_guest_windows(len(load("visitors.json", [])), len(TOWERS))
    garden = garden_winner(tally(load("votes.json", {})))
    for theme_name in THEMES:
        svg = picture(theme_name, stats, runs, state["scores"], calendar.monthrange(today.year, today.month)[1], today,
                      str(load("extras.json", {}).get("joined", "")), guests, garden)
        (ROOT / "assets" / f"swarm-{theme_name}.svg").write_text(svg, encoding="utf-8")
    print(f"Swarm drawn: {state['month']} class, day {today.day}, {state['scores'][-1]} of {RUNNERS} made it")


if __name__ == "__main__":
    main()
