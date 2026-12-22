"""GDD §19.4 Blood (Karahan 22.12.2026, "the splats look like paint") - procedural stains, no downloads.
T_Blood_Drop_0..3 (512: a few round drops with scalloped rims), T_Blood_Splat_0..5 (1024: torn core, thin spines, satellites
that point away from the impact), T_Blood_Exit_0..3 (1024: fan + mist + runs), T_Blood_Pool_0..1 (1024).
Direction of travel = +X of the image: a decal maps U along its Z axis (DeferredDecal.usf SwizzlePos), which the gore subsystem
points along the flight or down the wall. (The old masks used +Y, so blood ran sideways on walls.)
R = liquid thickness, G = coverage, B = arrival time 0..1 (runs and pools grow: M_GoreDecal compares it with DecalColor.r)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from tex_np import *


def liquid(field, rng, n, k=1.0):
    """Coverage and thickness of a metaball field: thin film with islands, liquid pulled to the rim, deep where it is wide."""
    warp = fbm(n, 24, 4, rng) - 0.5
    cover = smoothstep(0.92, 1.12, field * (1 + warp * 0.55))
    wide = blur(cover, 22 * k) * 0.55 + blur(cover, 9 * k) * 0.45
    islands = fbm(n, 9, 5, rng)
    rim = np.clip(cover - blur(cover, 3.0 * k), 0, 1) * 2.2
    thick = cover * np.clip(wide ** 1.5 * (0.35 + 1.1 * smoothstep(0.32, 0.68, islands)) + rim * 0.35 + 0.08, 0, 1)
    return cover, thick


def drop(seed, n=512):
    rng = np.random.default_rng(seed)
    f = np.zeros((n, n))
    for i in range(rng.integers(1, 4)):
        r = n * (rng.uniform(0.10, 0.15) if i == 0 else rng.uniform(0.025, 0.06))
        x, y = (n * 0.45, n * 0.5) if i == 0 else (n * rng.uniform(0.2, 0.85), n * rng.uniform(0.2, 0.8))
        add_ball(f, x, y, r, rng.uniform(1.0, 1.35))
        for a in np.arange(0, 6.283, 6.283 / rng.integers(14, 24)):      # scalloped rim: little beads thrown out by the impact
            a += rng.normal(0, 0.08)
            d = r * rng.uniform(1.0, 1.22) * (1 + 0.25 * max(0, np.cos(a)))
            add_ball(f, x + np.cos(a) * d, y + np.sin(a) * d, r * rng.uniform(0.05, 0.13), rng.uniform(1.2, 2.6), a)
            if rng.random() < 0.35:
                d *= rng.uniform(1.25, 1.9)
                add_ball(f, x + np.cos(a) * d, y + np.sin(a) * d, r * rng.uniform(0.03, 0.08), rng.uniform(1.0, 2.2), a)
    c, t = liquid(f, rng, n, 0.6)
    write_png("T_Blood_Drop_%d" % (seed % 10), t, c, np.zeros((n, n)))


def core(f, rng, cx, cy, r, spread):
    for _ in range(rng.integers(20, 30)):
        add_ball(f, cx + rng.normal(0, r * spread), cy + rng.normal(0, r * 0.62), r * rng.uniform(0.16, 0.5), rng.uniform(1, 1.6), rng.uniform(0, 3.1))


def spines(f, rng, cx, cy, r, count, fwd, longest):
    for _ in range(count):
        a = rng.vonmises(0, fwd)
        L = r * (0.5 + min(longest, rng.pareto(2.2) + 0.25) * (0.6 + 0.4 * np.cos(a)))
        w = r * rng.uniform(0.05, 0.13)
        x, y = cx + np.cos(a) * r * 0.75, cy + np.sin(a) * r * 0.75
        steps = max(4, int(L / 5)); bend = rng.normal(0, 0.012)
        for k in range(steps):
            t = k / steps
            a += bend + rng.normal(0, 0.02)
            x += np.cos(a) * L / steps; y += np.sin(a) * L / steps
            add_ball(f, x, y, max(1.0, w * (1 - t) ** 1.3), 1.6, a)
        if rng.random() < 0.6:
            g = rng.uniform(8, 30)
            add_ball(f, x + np.cos(a) * g, y + np.sin(a) * g, w * rng.uniform(0.35, 0.8), rng.uniform(1.4, 3), a)


def satellites(f, rng, cx, cy, r, count, fwd, far, big, n):
    for _ in range(count):
        a = rng.vonmises(0, fwd)
        d = r * 0.9 + abs(rng.normal(0, far)) * (0.65 + 0.35 * np.cos(a))
        x, y = cx + np.cos(a) * d, cy + np.sin(a) * d
        if 14 < x < n - 14 and 14 < y < n - 14:
            s = min(big, 1.1 + rng.pareto(1.6) * 1.3)
            add_ball(f, x, y, s, 1 + min(2.6, d / (r * 3)) * rng.uniform(0.3, 1.0), a + rng.normal(0, 0.12))


def splat(i, n=1024):
    rng = np.random.default_rng(300 + i * 7)
    f = np.zeros((n, n))
    r = n * rng.uniform(0.09, 0.135)
    cx, cy = n * 0.42, n * 0.5
    core(f, rng, cx, cy, r, 0.72)
    spines(f, rng, cx, cy, r, rng.integers(16, 28), 0.9, 2.6)
    satellites(f, rng, cx, cy, r, rng.integers(170, 280), 0.8, n * 0.15, 13, n)
    c, t = liquid(f, rng, n)
    write_png("T_Blood_Splat_%d" % i, t, c, np.zeros((n, n)))


def exit_wound(i, n=1024):
    rng = np.random.default_rng(900 + i * 13)
    f = np.zeros((n, n)); arrive = np.ones((n, n))
    r = n * rng.uniform(0.07, 0.10)
    cx, cy = n * 0.27, n * 0.5
    core(f, rng, cx, cy, r, 0.8)
    spines(f, rng, cx, cy, r, rng.integers(20, 34), 1.4, 3.4)
    satellites(f, rng, cx, cy, r, rng.integers(420, 620), 1.1, n * 0.2, 11, n)
    satellites(f, rng, cx, cy, r * 0.5, rng.integers(900, 1300), 0.4, n * 0.17, 2.0, n)      # fine mist
    still = f > 0.85
    # Runs: a bead that slides down, slows, leaves a thin film behind. They arrive later (B).
    for _ in range(rng.integers(5, 9)):
        y = cy + rng.normal(0, r * 1.1); x = cx + rng.uniform(-0.2, 1.2) * r
        L = n * rng.uniform(0.16, 0.60); w = rng.uniform(4.0, 8.5); start = rng.uniform(0.02, 0.35)
        steps = int(L / 4)
        for k in range(steps):
            t = k / steps
            x += 4; y += rng.normal(0, 0.45)
            if x > n - 18: break
            add_ball(f, x, y, w * (0.5 + 0.18 * np.sin(k * 0.11 + w)), 1.4, 0, 2.6, start + (1 - start) * t ** 1.5 * 0.96, arrive)
        add_ball(f, min(x + 3, n - 18), y, w * 1.05, 1.5, 0, 2.8, 0.97, arrive)
    arrive[still] = 0
    c, t = liquid(f, rng, n)
    write_png("T_Blood_Exit_%d" % i, t, c, arrive)


def pool(i, n=1024):
    rng = np.random.default_rng(70 + i)
    yy, xx = np.mgrid[0:n, 0:n] / n - 0.5
    ang = np.arctan2(yy, xx); r = np.hypot(xx, yy)
    lobes = sum(rng.uniform(0.02, 0.085) * np.cos(k * ang + rng.uniform(0, 6.28)) for k in range(2, 8))
    edge = 0.335 * (1 + lobes * 1.4) + (fbm(n, 6, 5, rng) - 0.5) * 0.12 + (fbm(n, 40, 3, rng) - 0.5) * 0.018
    d = np.clip(r / edge, 0, 1.6)
    f = smoothstep(1.02, 0.985, d) * 1.5
    for _ in range(26):                                        # drops beside it
        a, q = rng.uniform(0, 6.28), rng.uniform(0.36, 0.46)
        add_ball(f, (0.5 + np.cos(a) * q) * n, (0.5 + np.sin(a) * q) * n, 1.5 + rng.pareto(1.5) * 2 % 9)
    cover = smoothstep(0.9, 1.1, f)
    body = 0.62 + 0.38 * smoothstep(0.3, 0.7, fbm(n, 5, 4, rng))
    thick = cover * body
    write_png("T_Blood_Pool_%d" % i, thick, cover, np.where(d < 1.03, np.clip(d, 0, 1) * 0.97, 0.0))


for s in range(4): drop(40 + s)
for s in range(6): splat(s)
for s in range(4): exit_wound(s)
for s in range(2): pool(s)
