# GDD §6.1 row 4, §6.2 · HL-07 "Vektor", the Helios prototype (own model). The barrel is three claws round an open core that pulls things in.
# Unreal space in cm like the Lyra rifle: +y barrel, +z up, pistol grip near y -16, sight line z 9.15. Slots: Shell, Panel, Steel, Rubber, Gold, Glow, Lens.
# blender --background --factory-startup --python build_vektor.py -- <out folder> [preview.png]
import bpy, sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
p = Part("SM_Vektor", ["Shell", "Panel", "Steel", "Rubber", "Gold", "Glow", "Lens"])
pi = math.pi


def slab(prof, w, mat, taper=0.0, x=0.0):
    """Convex outline [(y, z)] pulled w wide in x; taper narrows the upper half."""
    zs = [z for _, z in prof]; lo, hi = min(zs), max(zs)
    p.hull([(x + s * (w / 2) * (1 - taper * (z - lo) / max(hi - lo, 0.1)), y, z) for y, z in prof for s in (-1, 1)], mat)


def both(prof, x0, x1, mat):
    for s in (-1, 1):
        p.hull([(s * x, y, z) for y, z in prof for x in (x0, x1)], mat)


# receiver and hand guard
slab([(-21, 0.2), (-21, 5.4), (-18, 6.6), (17, 6.6), (24, 4.6), (24, 0.6), (18, -0.6), (-16, -0.6)], 4.6, "Shell", 0.12)
slab([(2, -0.6), (4, -3.4), (20, -3.0), (25, 0.4), (20, 0.8)], 4.4, "Shell")
for k in range(5):
    slab([(6.2 + k * 2.6, -3.7), (7.4 + k * 2.6, -3.7), (7.9 + k * 2.6, -0.2), (6.7 + k * 2.6, -0.2)], 4.75, "Rubber")
# ceramic side plates with a line of light between them
both([(-19.5, 3.7), (-18, 5.6), (13, 5.6), (18.5, 4.4), (18.5, 3.7)], 2.0, 2.62, "Panel")
both([(-19.5, 0.4), (-19.5, 2.7), (18.5, 2.7), (21, 0.9), (4, 0.4)], 2.1, 2.75, "Panel")
both([(-18, 2.95), (-18, 3.45), (19.5, 3.45), (19.5, 2.95)], 2.0, 2.42, "Glow")
for k in range(4):                                                              # cooling slits
    both([(-15 + k * 2.2, 0.9), (-14.1 + k * 2.2, 0.9), (-13.5 + k * 2.2, 2.2), (-14.4 + k * 2.2, 2.2)], 2.6, 2.79, "Lens")
both([(6, 1.0), (13.5, 1.0), (13.5, 2.1), (6, 2.1)], 2.6, 2.80, "Gold")         # prototype plate
# stock: beam, strut, butt
slab([(-41, 1.4), (-41, 5.0), (-20, 5.6), (-20, 1.0)], 3.4, "Shell", 0.15)
both([(-38, 2.6), (-38, 4.2), (-23, 4.5), (-23, 2.4)], 1.4, 1.95, "Panel")
slab([(-41, -7.6), (-39, -8.6), (-21, 0.6), (-24, 1.2)], 1.9, "Steel")
slab([(-44.4, -9.6), (-41.6, -10.4), (-40.4, -8.0), (-40.4, 5.6), (-43.6, 6.2)], 3.9, "Rubber")
slab([(-41.4, -9.4), (-39.6, -8.6), (-39.6, 5.2), (-41.4, 5.8)], 3.5, "Shell")
# pistol grip, guard, trigger
slab([(-21.0, -14.6), (-17.0, -15.4), (-12.4, -0.4), (-18.6, -0.4)], 2.9, "Rubber", -0.12)
slab([(-21.6, -15.2), (-16.6, -16.2), (-16.4, -15.0), (-21.0, -14.2)], 3.2, "Steel")
for a, b in (((0, -13.4, -5.6), (0, -4.6, -5.9)), ((0, -4.6, -5.9), (0, -3.2, -0.6)), ((0, -14.8, -4.6), (0, -13.4, -5.6))):
    p.tube(a, b, 0.42, "Steel", 8)
slab([(-9.4, -4.4), (-8.7, -4.5), (-7.7, -0.6), (-9.0, -0.6)], 0.8, "Gold")
# energy cell in place of a magazine: glass drum between two caps
slab([(-3.0, -2.6), (-3.0, 0), (5.4, 0), (5.4, -2.6)], 4.2, "Steel")
p.tube((0, 1.2, -11.2), (0, 1.2, -2.6), 1.75, "Glow", 20); p.tube((0, 1.2, -13.2), (0, 1.2, -11.2), 2.35, "Steel", 20, 2.45); p.tube((0, 1.2, -13.9), (0, 1.2, -13.2), 1.7, "Gold", 20)
for k in range(5):
    a = k * 2 * pi / 5 + 0.3; x, y = 2.15 * math.cos(a), 1.2 + 2.15 * math.sin(a); p.tube((x, y, -11.4), (x, y, -2.4), 0.34, "Steel", 6)
p.tube((0, 1.2, -7.4), (0, 1.2, -6.6), 2.3, "Steel", 20)
# the core: a lit rod in coils, held by three claws that stay open to the front
C = 2.4                                                                         # axis height
p.tube((0, 23, C), (0, 26, C), 3.0, "Steel", 24, 2.2); p.tube((0, 25, C), (0, 41.5, C), 0.85, "Glow", 16); p.tube((0, 41.5, C), (0, 43.2, C), 1.5, "Glow", 16, 0.5)


def ring(y, r, t, w, mat, n=28):
    P = [[(x, yy, z) for x, yy, z in ((math.cos(a) * rr, y + dy, C + math.sin(a) * rr) for rr, dy in ((r - t, -w), (r + t, -w), (r + t, w), (r - t, w), (r - t, -w)))] for a in [2 * pi * k / n for k in range(n + 1)]]
    p.grid(P, [[(0, 0, 0, 1)] * 5 for _ in P], mat)


for y, r, m in ((27.6, 2.5, "Gold"), (30.4, 2.5, "Steel"), (33.2, 2.4, "Gold"), (36.0, 2.3, "Steel")):
    ring(y, r, 0.42, 0.55, m)
for k in range(3):
    a = pi / 2 + k * 2 * pi / 3; ca, sa = math.cos(a), math.sin(a)
    P_ = lambda y, r, s, h=0.0: ((r + h) * ca - s * sa, y, C + (r + h) * sa + s * ca)
    st = [(21.0, 2.6, 1.35, 1.2), (27.0, 3.3, 1.30, 1.35), (38.0, 3.35, 1.05, 1.25), (46.0, 2.9, 0.80, 1.0), (52.0, 1.75, 0.45, 0.6)]
    for (y0, r0, w0, h0), (y1, r1, w1, h1) in zip(st, st[1:]):
        p.hull([P_(y0, r0, s * w0 * (0.75 if h else 1), h * h0) for s in (-1, 1) for h in (0, 1)] + [P_(y1, r1, s * w1 * (0.75 if h else 1), h * h1) for s in (-1, 1) for h in (0, 1)], "Shell")
    for (y0, r0, w0, h0), (y1, r1, w1, h1) in list(zip(st, st[1:]))[1:3]:      # ceramic back on each claw
        p.hull([P_(y, r, s * w * 0.55, h + e) for (y, r, w, h) in ((y0 + 0.6, r0, w0, h0), (y1 - 0.6, r1, w1, h1)) for s in (-1, 1) for e in (-0.2, 0.28)], "Panel")
    p.hull([P_(y, r, s * w, -0.16) for y, r, w in ((29, 3.3, .28), (38, 3.3, .26), (46, 2.86, .2), (50.6, 2.0, .14)) for s in (-1, 1)] + [P_(y, r, 0, 0.1) for y, r in ((29, 3.4), (50.6, 2.1))], "Glow")
# rail and reflex sight: an open frame, the eye looks through z 9.15
slab([(-19, 6.4), (-19, 7.2), (15, 7.2), (16.5, 6.4)], 1.9, "Steel")
for k in range(12):
    slab([(-18 + k * 2.7, 7.1), (-16.6 + k * 2.7, 7.1), (-16.6 + k * 2.7, 7.45), (-18 + k * 2.7, 7.45)], 2.1, "Steel")
slab([(-8.6, 7.1), (-8.6, 7.7), (-1.0, 7.7), (-1.0, 7.1)], 3.3, "Shell")
for s in (-1, 1):
    p.hull([(s * x, y, z) for x in (1.75, 2.15) for y, z in ((-6.6, 7.4), (-1.6, 7.4), (-2.4, 10.9), (-5.2, 10.9))], "Shell")
p.hull([(s * 2.15, y, z) for s in (-1, 1) for y, z in ((-5.2, 10.8), (-2.4, 10.8), (-2.7, 11.35), (-5.0, 11.35))], "Shell")
p.hull([(s * 0.5, y, z) for s in (-1, 1) for y, z in ((-8.3, 7.6), (-7.2, 7.6), (-7.4, 7.95), (-8.1, 7.95))], "Glow")
# cables from the cell to the core
for s in (-1, 1):
    p.path([(s * 2.0, 5.0, -2.0), (s * 2.7, 10, -1.2), (s * 2.7, 18, -0.9), (s * 2.3, 23.5, 0.8)], 0.38, "Rubber", 8)
o = p.done(bevel=0.12, angle=35, uv=0.2)
if args[0] != "-":
    export(o, args[0])
if len(args) > 1:
    col = {"Shell": (0.035, 0.038, 0.046), "Panel": (0.55, 0.56, 0.58), "Steel": (0.16, 0.165, 0.18), "Rubber": (0.015, 0.015, 0.017), "Gold": (0.62, 0.36, 0.085), "Glow": (0.35, 0.45, 1.0), "Lens": (0.004, 0.004, 0.006)}
    s = args[1].replace(".png", "_%d.png"); T = {k: (c, c) for k, c in col.items()}
    for i, (eye, look, lens) in enumerate((((78, 6, 20), (0, 3, 0), 38), ((-40, -62, 24), (0, 6, 0), 36), ((30, 84, 14), (0, 14, 0), 36), ((-11, -46, 15), (4, 40, 2), 24)), 1):
        view([(o, 0, 0, 0, 0)], s % i, eye, look, tint=T, lens=lens)
