"""GDD §19.4 Bullet holes with depth - procedural maps for M_BulletHole (no downloads). 512 px, see tex_np.py for how to run.
T_Hole_<Surface>_0..2: R = height (0.8 = the wall's surface, 1 = lifted lip, 0 = bottom of the hole), G = freshly broken
material (0..1), B = coverage of the mark (chips, cracks, dust ring)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from tex_np import *

N = 512
yy, xx = np.mgrid[0:N, 0:N] / N - 0.5
R, A = np.hypot(xx, yy), np.arctan2(yy, xx)
TOP = 0.8


def ring(rng, amp, ks=range(2, 9)):
    return 1 + amp * sum(rng.uniform(0.3, 1) * np.cos(k * A + rng.uniform(0, 6.28)) / k ** 0.6 for k in ks)


def facets(rng, count=60):
    """Broken faces: each cell of a Worley pattern is a tilted plane."""
    px, py = rng.uniform(-0.5, 0.5, count), rng.uniform(-0.5, 0.5, count)
    best = np.full((N, N), 9.0); idx = np.zeros((N, N), int)
    for i in range(count):
        d = (xx - px[i]) ** 2 + (yy - py[i]) ** 2
        m = d < best; best[m] = d[m]; idx[m] = i
    gx, gy, o = rng.normal(0, 1.5, count), rng.normal(0, 1.5, count), rng.uniform(0, 1, count)
    return o[idx] * 0.5 + (xx - px[idx]) * gx[idx] + (yy - py[idx]) * gy[idx]


def cracks(rng, count, reach, width):
    out = np.zeros((N, N))
    for _ in range(count):
        a, x, y = rng.uniform(0, 6.28), 0.0, 0.0
        L = reach * rng.uniform(0.55, 1.0)
        for k in range(int(L * N / 2)):
            a += rng.normal(0, 0.16); x += np.cos(a) * 2 / N; y += np.sin(a) * 2 / N
            t = k / (L * N / 2)
            i, j = int((y + 0.5) * N), int((x + 0.5) * N)
            if not (3 <= i < N - 3 and 3 <= j < N - 3): break
            out[i - 1:i + 2, j - 1:j + 2] = np.maximum(out[i - 1:i + 2, j - 1:j + 2], (1 - t) * 0.9)
    return np.clip(blur(out, width) * (1 + 2.2 * width), 0, 1)


def concrete(rng):
    bowl_r = 0.235 * ring(rng, 0.13) + (fbm(N, 14, 4, rng) - 0.5) * 0.09
    bowl = smoothstep(1.0, 0.55, R / bowl_r)
    edge = smoothstep(1.0, 0.93, R / bowl_r)
    hole = smoothstep(1.0, 0.6, R / (0.075 * ring(rng, 0.10)))
    f = facets(rng)
    h = TOP - edge * 0.10 - bowl * (0.26 + 0.09 * f) - hole * 0.5 + (fbm(N, 60, 3, rng) - 0.5) * 0.05 * edge
    cr = cracks(rng, rng.integers(3, 6), 0.42, 0.9) * (1 - edge)
    h -= cr * 0.2
    dust = smoothstep(0.46, 0.2, R + (fbm(N, 10, 4, rng) - 0.5) * 0.16) * 0.42
    return h, edge * (0.65 + 0.35 * fbm(N, 30, 3, rng)) * (1 - hole), np.maximum(np.maximum(edge, cr * 0.85), dust)


def metal(rng):
    r = R / ring(rng, 0.035)
    hole = smoothstep(0.125, 0.105, r)
    petals = 0.5 + 0.5 * np.cos(A * rng.integers(5, 8) + rng.uniform(0, 6))
    lip = np.exp(-((r - 0.145) / 0.024) ** 2) * (0.6 + 0.4 * petals)
    dent = smoothstep(0.34, 0.14, r) * 0.13
    h = TOP - dent + lip * 0.27 - hole * 0.95
    bare_r = 0.215 * ring(rng, 0.10) + (fbm(N, 22, 4, rng) - 0.5) * 0.07        # the paint came off here
    bare = smoothstep(1.03, 0.97, r / bare_r) * (1 - hole)
    soot = smoothstep(0.42, 0.18, r + (fbm(N, 8, 4, rng) - 0.5) * 0.12) * 0.2
    return h, bare * (0.75 + 0.25 * noise(N, 90, rng)), np.maximum(np.maximum(bare, hole), np.maximum(soot, smoothstep(0.0, 0.2, dent * 2) * 0.35))


def wood(rng):
    sx = xx * 0.42                                         # fibres run along +X
    fib = fbm(N, 70, 2, rng) * 0.25 + noise(N, 5, rng) * 0.1
    grain = np.interp(yy + 0.5, np.linspace(0, 1, 120), rng.random(120))
    rr = np.hypot(sx, yy) + (grain - 0.5) * 0.055 + (fib - 0.17) * 0.05
    torn = smoothstep(0.135, 0.105, rr)
    hole = smoothstep(0.075, 0.055, np.hypot(xx * 0.85, yy) + (fib - 0.17) * 0.02)
    lifted = smoothstep(0.175, 0.14, rr) * (1 - torn) * (grain > 0.55)
    h = TOP - torn * (0.16 + 0.26 * grain) - hole * 0.55 + lifted * 0.14
    return h, torn * (0.55 + 0.45 * grain) * (1 - hole), np.maximum(np.maximum(torn, lifted), smoothstep(0.3, 0.1, R) * 0.3)


def ice(rng):
    bowl_r = 0.16 * ring(rng, 0.16) + (fbm(N, 14, 3, rng) - 0.5) * 0.06
    bowl = smoothstep(1.0, 0.5, R / bowl_r); edge = smoothstep(1.0, 0.95, R / bowl_r)
    hole = smoothstep(0.055, 0.035, R)
    cr = cracks(rng, rng.integers(9, 14), 0.47, 0.8)
    for q in (0.27, 0.38):                                 # broken rings between the long cracks
        cr = np.maximum(cr, np.exp(-((R - q * ring(rng, 0.06)) / 0.004) ** 2) * (noise(N, 7, rng) > 0.55) * 0.6)
    h = TOP - edge * 0.08 - bowl * (0.3 + 0.12 * facets(rng, 90)) - hole * 0.4 - cr * 0.22 * (1 - edge)
    frost = smoothstep(0.44, 0.1, R + (fbm(N, 12, 4, rng) - 0.5) * 0.22) * 0.5
    return h, np.clip(edge * 0.9 + cr * 0.8, 0, 1), np.maximum(np.maximum(edge, cr), frost)


def soft(rng):
    r = R / ring(rng, 0.09) + (fbm(N, 18, 4, rng) - 0.5) * 0.05
    bowl = smoothstep(0.24, 0.02, r)
    rim = np.exp(-((r - 0.27) / 0.05) ** 2)
    h = TOP - bowl * 0.62 + rim * 0.17 + (fbm(N, 50, 3, rng) - 0.5) * 0.07 * smoothstep(0.42, 0.25, r)
    return h, bowl * 0.6, smoothstep(0.45, 0.33, r)


for name, fn, seed in (("Concrete", concrete, 11), ("Metal", metal, 22), ("Wood", wood, 33), ("Ice", ice, 44), ("Soft", soft, 55)):
    for i in range(3):
        write_png("T_Hole_%s_%d" % (name, i), *fn(np.random.default_rng(seed * 100 + i)))
