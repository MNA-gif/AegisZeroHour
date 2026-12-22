# Not in GDD (Emrecan 22.12.2026) · the combat knife on key 3 (own model). Unreal space in cm like the other weapons: +y blade, +z up
# (the back of the blade), the origin is the middle of the fist. Slots: Blade, Edge, Steel, Rubber, Shell, Glow.
# blender --background --factory-startup --python build_knife.py -- <out folder> [preview.png]
import bpy, sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
p = Part("SM_Knife", ["Blade", "Edge", "Steel", "Rubber", "Shell", "Glow"])


def slab(prof, w, mat, taper=0.0):
    zs = [z for _, z in prof]; lo, hi = min(zs), max(zs)
    p.hull([(s * (w / 2) * (1 - taper * (z - lo) / max(hi - lo, 0.1)), y, z) for y, z in prof for s in (-1, 1)], mat)


def both(prof, x0, x1, mat):
    for s in (-1, 1):
        p.hull([(s * x, y, z) for y, z in prof for x in (x0, x1)], mat)


# Blade: stations along y with (spine z, top of the grind z, edge z, half thickness). A clip point that drops to the tip.
ST = [(7.4, 1.75, 0.55, -1.55, 0.24), (9.0, 1.78, 0.55, -1.75, 0.24), (13.0, 1.80, 0.50, -1.95, 0.235), (17.0, 1.78, 0.42, -1.95, 0.225),
      (19.4, 1.70, 0.36, -1.72, 0.21), (21.6, 1.22, 0.28, -1.25, 0.17), (23.6, 0.62, 0.18, -0.55, 0.11), (25.2, 0.10, 0.07, 0.02, 0.03)]
F = []                                                                          # finer stations, so the outline is a curve
for (r0, r1) in zip(ST, ST[1:]):
    F += [tuple(u + (v - u) * k / 4 for u, v in zip(r0, r1)) for k in range(4)]
F.append(ST[-1])
low = lambda g, e: e + (g - e) * 0.24                                            # hollow grind down to a bright bevel, then the edge
strip = lambda pts, mat: p.grid(pts, [[(0, 0, 0, 1)] * len(r) for r in pts], mat)
strip([[(-t, y, a), (t, y, a)] for y, a, g, e, t in F], "Blade")
for s in (-1, 1):
    strip([[(s * t, y, a), (s * t, y, g)] for y, a, g, e, t in F], "Blade")
    strip([[(s * t * (1 - 0.58 * u), y, g + (low(g, e) - g) * u ** 0.85) for u in (0, 0.33, 0.66, 1)] for y, a, g, e, t in F], "Blade")
    strip([[(s * t * 0.42, y, low(g, e)), (0, y, e)] for y, a, g, e, t in F], "Edge")
bmesh.ops.remove_doubles(p.bm, verts=p.bm.verts[:], dist=0.0002)
for k in range(7):                                                              # saw teeth on the back near the guard
    y = 9.0 + k * 1.05
    p.hull([(s * 0.2, yy, z) for s in (-1, 1) for yy, z in ((y, 1.7), (y + 0.9, 1.7), (y + 0.78, 2.12))], "Steel")
both([(9.2, 0.95), (17.6, 0.98), (18.4, 1.18), (17.6, 1.36), (9.2, 1.33)], 0.21, 0.262, "Shell")                                      # fuller, dark
both([(9.8, 1.10), (16.6, 1.13), (16.6, 1.19), (9.8, 1.17)], 0.25, 0.285, "Glow")                                                     # thin line of light
# guard and collar
slab([(6.1, 2.35), (7.3, 2.6), (7.6, 1.9), (7.6, -1.9), (7.2, -2.9), (6.2, -2.5)], 1.75, "Steel", 0.1)
slab([(6.6, 2.9), (7.4, 2.5), (6.4, 2.2)], 1.3, "Steel"); slab([(6.4, -2.4), (7.3, -2.8), (8.1, -3.5), (7.0, -3.4)], 1.3, "Steel")
slab([(5.2, 1.55), (6.3, 1.7), (6.3, -1.75), (5.2, -1.6)], 2.0, "Shell", 0.06)
# grip: an oval that swells in the palm, with finger notches, and rings of rubber
def ring_at(y, h, w, dz=0.0, n=16):
    return (y, [(dz + math.sin(2 * math.pi * k / n) * h, math.cos(2 * math.pi * k / n) * w) for k in range(n)])
rows = []
for k in range(23):
    y = -6.0 + k * 0.52
    notch = 0.16 * math.cos((y + 0.4) * 2 * math.pi / 2.35)
    rows.append(ring_at(y, 1.42 + 0.12 * math.sin((y + 6) / 11.4 * math.pi) + notch * 0.5, 1.02 + 0.10 * math.sin((y + 6) / 11.4 * math.pi), notch * -0.45))
V = [[p.vert((x, y, z)) for z, x in ring] for y, ring in rows]
for i in range(len(V) - 1):
    for k in range(16):
        p.face((V[i][k], V[i][(k + 1) % 16], V[i + 1][(k + 1) % 16], V[i + 1][k]), "Rubber")
p.face(V[0], "Rubber"); p.face(V[-1], "Rubber")
both([(-5.0, -0.42), (4.4, -0.42), (4.9, 0.0), (4.4, 0.42), (-5.0, 0.42), (-5.5, 0.0)], 0.9, 1.21, "Shell")                          # side scales
for y in (-3.9, 3.4):
    for s in (-1, 1):
        p.tube((s * 1.1, y, 0), (s * 1.31, y, 0), 0.34, "Steel", 12)
# pommel with a glass breaker and a lanyard hole look
slab([(-8.1, 1.05), (-7.9, 1.45), (-5.9, 1.6), (-5.9, -1.6), (-7.9, -1.45), (-8.1, -1.05)], 2.1, "Steel", 0.05)
p.tube((0, -8.0, 0), (0, -9.3, 0), 0.62, "Steel", 12, 0.12)
both([(-7.5, -0.5), (-6.5, -0.5), (-6.5, 0.5), (-7.5, 0.5)], 1.0, 1.09, "Shell")
o = p.done(bevel=0.035, angle=30, uv=0.2)
if args[0] != "-":
    export(o, args[0])
if len(args) > 1:
    col = {"Blade": (0.16, 0.165, 0.18), "Edge": (0.75, 0.77, 0.8), "Steel": (0.10, 0.105, 0.115), "Rubber": (0.02, 0.02, 0.022), "Shell": (0.035, 0.038, 0.046), "Glow": (1.0, 0.45, 0.1)}
    T = {k: (c, c) for k, c in col.items()}
    for i, (eye, look, lens) in enumerate((((30, 10, 12), (0, 8, 0), 40), ((-22, -14, 12), (0, 9, 0), 38)), 1):
        view([(o, 0, 0, 0, 0)], args[1].replace(".png", "_%d.png" % i), eye, look, tint=T, lens=lens)
