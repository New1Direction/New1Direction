"""Teach the swarm. A small PPO in plain numpy: one policy, shared by every runner."""
from __future__ import annotations

import numpy as np

from rooftops import ACTIONS, MAX_SECONDS, OBS, TICKS, Level, Run

HIDDEN = 64
ENVS, STEPS = 384, 48
GAMMA, LAMBDA, CLIP, ENTROPY = 0.985, 0.94, 0.2, 0.006
EPOCHS, BATCHES = 3, 6


class Brain:
    """Two small layers, then a choice of move and a guess at how the run will go."""

    def __init__(self, seed: int = 7):
        rng = np.random.default_rng(seed)

        def layer(a, b, gain):
            w = rng.normal(size=(a, b)).astype(np.float32)
            return w / np.linalg.norm(w, axis=0, keepdims=True) * gain

        self.p = [layer(OBS, HIDDEN, 1.4), np.zeros(HIDDEN, np.float32), layer(HIDDEN, HIDDEN, 1.4), np.zeros(HIDDEN, np.float32),
                  layer(HIDDEN, ACTIONS, 0.01), np.array([0.9, 0.0, -1.2], np.float32), layer(HIDDEN, 1, 1.0), np.zeros(1, np.float32)]
        self.m = [np.zeros_like(q) for q in self.p]
        self.v = [np.zeros_like(q) for q in self.p]
        self.t = 0

    def forward(self, o):
        w1, b1, w2, b2, wa, ba, wv, bv = self.p
        a = np.tanh(o @ w1 + b1)
        b = np.tanh(a @ w2 + b2)
        logits = b @ wa + ba
        logits = logits - logits.max(1, keepdims=True)
        pi = np.exp(logits)
        pi /= pi.sum(1, keepdims=True)
        return a, b, pi, (b @ wv + bv)[:, 0]

    def act(self, o, rng):
        _, _, pi, value = self.forward(o)
        u = rng.random(len(o))[:, None]
        action = (u > np.cumsum(pi, 1)).sum(1).clip(0, ACTIONS - 1)
        return action, np.log(pi[np.arange(len(o)), action] + 1e-9), value

    def learn(self, o, action, logp_old, adv, ret, lr):
        n = len(o)
        a, b, pi, value = self.forward(o)
        rows = np.arange(n)
        logp = np.log(pi[rows, action] + 1e-9)
        ratio = np.exp(logp - logp_old)
        live = np.where(adv > 0, ratio < 1 + CLIP, ratio > 1 - CLIP)
        onehot = np.zeros_like(pi)
        onehot[rows, action] = 1
        g_logits = -(adv * ratio * live)[:, None] * (onehot - pi)
        logs = np.log(pi + 1e-9)
        g_logits += ENTROPY * pi * (logs - (pi * logs).sum(1, keepdims=True))
        g_logits /= n
        g_value = 0.5 * (value - ret)[:, None] / n
        w1, b1, w2, b2, wa, ba, wv, bv = self.p
        gb = (g_logits @ wa.T + g_value @ wv.T) * (1 - b * b)
        ga = (gb @ w2.T) * (1 - a * a)
        grads = [o.T @ ga, ga.sum(0), a.T @ gb, gb.sum(0), b.T @ g_logits, g_logits.sum(0), b.T @ g_value, g_value.sum(0)]
        norm = np.sqrt(sum(float((g * g).sum()) for g in grads))
        scale = min(1.0, 0.5 / (norm + 1e-8))
        self.t += 1
        for q, g, m, v in zip(self.p, grads, self.m, self.v):
            g = g * scale
            m += 0.1 * (g - m)
            v += 0.001 * (g * g - v)
            q -= lr * (m / (1 - 0.9 ** self.t)) / (np.sqrt(v / (1 - 0.999 ** self.t)) + 1e-5)


class Trainer:
    def __init__(self, level: Level, brain: Brain, seed: int):
        self.rng = np.random.default_rng(seed)
        self.brain, self.level = brain, level
        self.run = Run(level, ENVS, self.rng, scatter_starts=True)
        self.steps = 0

    def update(self, lr=5e-4):
        run, brain, rng = self.run, self.brain, self.rng
        O = np.empty((STEPS, ENVS, OBS), np.float32)
        A = np.empty((STEPS, ENVS), np.int64)
        L, V, R, D = (np.empty((STEPS, ENVS), np.float32) for _ in range(4))
        for t in range(STEPS):
            o = run.look()
            action, logp, value = brain.act(o, rng)
            before = run.x.copy()
            dead = np.zeros(ENVS, bool)
            for _ in range(TICKS):
                dead |= run.tick(action, ~dead)
            won = run.x > self.level.goal
            late = run.clock > MAX_SECONDS
            O[t], A[t], L[t], V[t] = o, action, logp, value
            R[t] = (run.x - before) / 100 - 0.02 - 1.5 * dead + 2.0 * won
            over = dead | won | late
            D[t] = over
            run.reset(np.flatnonzero(over))
        last = brain.forward(run.look())[3]
        adv = np.zeros_like(R)
        trace = np.zeros(ENVS, np.float32)
        for t in range(STEPS - 1, -1, -1):
            follow = last if t == STEPS - 1 else V[t + 1]
            keep = 1 - D[t]
            delta = R[t] + GAMMA * follow * keep - V[t]
            trace = delta + GAMMA * LAMBDA * keep * trace
            adv[t] = trace
        ret = adv + V
        o, action, logp, adv, ret = O.reshape(-1, OBS), A.ravel(), L.ravel(), adv.ravel(), ret.ravel()
        size = len(o) // BATCHES
        for _ in range(EPOCHS):
            order = rng.permutation(len(o))
            for k in range(BATCHES):
                i = order[k * size:(k + 1) * size]
                g = adv[i]
                brain.learn(o[i], action[i], logp[i], (g - g.mean()) / (g.std() + 1e-6), ret[i], lr)
        self.steps += len(o)


def score(level: Level, brain: Brain, count: int, seed: int) -> tuple[float, np.ndarray]:
    """How many of `count` runners cross the whole city, and how far each one got."""
    rng = np.random.default_rng(seed)
    run = Run(level, count, rng, scatter_starts=False)
    alive = np.ones(count, bool)
    won = np.zeros(count, bool)
    for _ in range(int(MAX_SECONDS / TICKS * 60)):
        action, _, _ = brain.act(run.look(), rng)
        for _ in range(TICKS):
            alive &= ~run.tick(action, alive)
        won |= alive & (run.x > level.goal)
        alive &= ~won
        if not alive.any():
            break
    return won.mean(), run.x.copy()
