"""The rooftop run: the city's own roofs as a level, and the physics of crossing them.

The level is measured from the same numbers that draw the towers, so a repo that
gains stars grows a taller tower, and the runners face a different jump.
Heights here are measured up from the street. Everything is vectorised with numpy,
so thousands of runners can train at once.
"""
from __future__ import annotations

import numpy as np

from city_config import TOWERS
from tower import DEPTH_RISE, GROUND_Y, block_edges, columns_for, sections_for, tower_rows, width_for

SHEAR = 3               # a runner's feet are halfway back on the roof, which is drawn at a slant
RUN_UP, RUN_OUT = 420, 160   # roof that carries on out of the picture, before the first tower and after the last

STEP = 1 / 60           # one tick of physics, in seconds
TICKS = 4               # ticks between decisions, so a runner thinks 15 times a second
GRAVITY = 1080.0
TOP_SPEED = 128.0
JUMP_SPEED = 335.0      # held to the top, a jump clears about 52 units: three and a half floors
CUT = 0.45              # letting go of the button early keeps this much of the climb
GRIP, DRIFT = 900.0, 420.0   # how fast speed changes on a roof and in the air
HALF_WIDTH = 3.0
STEP_UP = 2.0
MAX_SECONDS = 22.0

LOOK = np.array([-8, 0, 5, 10, 15, 20, 26, 32, 38, 45, 52, 60, 68, 77, 87, 98, 110, 123, 137, 152])
OBS = len(LOOK) + 7
ACTIONS = 3             # run, run holding jump, ease off


class Level:
    """The roofs as one height per unit of distance. Street level is 0."""

    def __init__(self, stats: dict):
        self.blocks = []        # (tower index, left, right, height) of every roof, in picture units
        x = 0
        for index, config in enumerate(TOWERS):
            columns = columns_for(config)
            crown = config.get("crown", "flat")
            rows = tower_rows(int(stats.get(config["repo"], {}).get("stars", 0)), bool(config.get("flagship")), crown, int(config.get("lift", 0)))
            for section in sections_for(crown, rows, columns):
                left, right, top, _ = block_edges(section)
                self.blocks.append((index, x + left + SHEAR, x + right + SHEAR, GROUND_Y - top + DEPTH_RISE / 2))
            x += width_for(columns)
        self.width = x
        self.offset = RUN_UP
        heights = np.zeros(RUN_UP + x + RUN_OUT + 400, dtype=np.float32)
        for _, left, right, height in self.blocks:
            a, b = int(round(left)) + RUN_UP, int(round(right)) + RUN_UP
            heights[a:b] = np.maximum(heights[a:b], height)
        first, last = self.blocks[0], self.blocks[-1]
        heights[: int(first[1]) + RUN_UP + 1] = first[3]
        heights[int(x) + RUN_UP - 2:] = last[3]
        self.heights = heights
        self.goal = x + 40.0

    def at(self, x):
        return self.heights[np.clip((x + self.offset).astype(np.int32), 0, len(self.heights) - 1)]


class Run:
    """A crowd of runners on one level."""

    def __init__(self, level: Level, count: int, rng: np.random.Generator, scatter_starts: bool):
        self.level, self.n, self.rng = level, count, rng
        self.scatter_starts = scatter_starts
        self.x, self.h, self.vx, self.vh = (np.zeros(count, np.float32) for _ in range(4))
        self.pace, self.spring = np.ones(count, np.float32), np.ones(count, np.float32)
        self.ground, self.held = np.ones(count, bool), np.zeros(count, bool)
        self.clock = np.zeros(count, np.float32)
        self.reset(np.arange(count))

    def reset(self, who):
        k = len(who)
        if not k:
            return
        rng, level = self.rng, self.level
        self.x[who] = -20 - rng.random(k) * 60
        if self.scatter_starts:
            # In training, most runners begin on some roof further along. Practice is short and starts fresh
            # each day, so without this the late jumps are hardly ever rehearsed and a class stalls near 50.
            later = rng.random(k) < 0.8
            pick = rng.integers(0, len(level.blocks), k)
            blocks = np.array([(b[1], b[2]) for b in level.blocks], np.float32)[pick]
            self.x[who] = np.where(later, blocks[:, 0] + 4 + rng.random(k) * 5, self.x[who])
        self.h[who] = level.at(self.x[who])
        self.pace[who] = 0.9 + 0.2 * rng.random(k)
        self.spring[who] = 0.97 + 0.06 * rng.random(k)
        self.vx[who] = TOP_SPEED * self.pace[who] * 0.8
        self.vh[who], self.clock[who] = 0, 0
        self.ground[who], self.held[who] = True, False

    def look(self):
        o = np.empty((self.n, OBS), np.float32)
        ahead = self.level.heights[np.clip((self.x[:, None] + LOOK + self.level.offset).astype(np.int32), 0, len(self.level.heights) - 1)]
        o[:, : len(LOOK)] = np.clip((ahead - self.h[:, None]) / 50, -2, 2)
        k = len(LOOK)
        o[:, k] = self.vx / 128
        o[:, k + 1] = self.vh / 335
        o[:, k + 2] = self.ground
        o[:, k + 3] = self.held
        o[:, k + 4] = (self.pace - 1) * 10
        o[:, k + 5] = (self.spring - 1) * 30
        o[:, k + 6] = (self.x % 1)
        return o

    def tick(self, action, alive):
        """One physics tick for the runners in `alive`. Returns who hit the street."""
        level = self.level
        jump = (action == 1) & alive
        target = np.where(action == 2, 0.4, 1.0) * TOP_SPEED * self.pace
        rate = np.where(self.ground, GRIP, DRIFT) * STEP
        self.vx += np.clip(target - self.vx, -rate, rate) * alive

        leap = jump & self.ground & ~self.held
        self.vh = np.where(leap, JUMP_SPEED * self.spring, self.vh)
        self.ground &= ~leap
        let_go = self.held & ~jump & ~self.ground & (self.vh > 0)
        self.vh = np.where(let_go, self.vh * CUT, self.vh)
        self.held = jump & (self.held | leap)

        # Sideways first: a wall taller than a step stops the runner and knocks it back a little.
        nx = self.x + self.vx * STEP * alive
        nose = level.at(nx + HALF_WIDTH)
        wall = (nose > self.h + STEP_UP) & (self.vx > 0) & alive
        back = level.at(nx - HALF_WIDTH) > self.h + STEP_UP
        blocked = wall | (back & (self.vx < 0) & alive)
        self.x = np.where(blocked, self.x, nx)
        self.vx = np.where(blocked, np.where(self.ground, 0, -0.25 * self.vx), self.vx)

        # Then up and down.
        floor = level.at(self.x)
        fall = ~self.ground & alive
        nh = self.h + (self.vh * STEP - 0.5 * GRAVITY * STEP * STEP) * fall
        self.vh = np.where(fall, self.vh - GRAVITY * STEP, self.vh)
        land = fall & (nh <= floor) & (self.h >= floor - STEP_UP) & (self.vh <= 0)
        self.h = np.where(land, floor, nh)
        self.vh = np.where(land, 0, self.vh)
        self.ground |= land
        # Walking off an edge starts a fall; a small step up is simply walked.
        step_up = self.ground & alive & (floor > self.h)
        self.h = np.where(step_up, floor, self.h)
        off = self.ground & alive & (floor < self.h - 0.5)
        self.ground &= ~off
        self.vh = np.where(off, 0, self.vh)
        self.clock += STEP * alive
        return alive & (self.h <= 0.5)
