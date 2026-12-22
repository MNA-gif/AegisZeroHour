# Not in GDD (Emrecan 22.12.2026) · the plasma blade on key 3 (own model). Unreal space in cm like the other weapons: +y blade, +z back of the
# blade, the origin is the middle of the fist. Two meshes with the same origin: SM_Knife (black frame: a barbed spine with claws, slots Frame,
# Steel, Rubber, Shell, Glow) and SM_Knife_Beam (the burning edge between them, slots Beam, Halo; vertex colour R = along 0..1, G = rail 0 .. edge 1).
# blender --background --factory-startup --python build_knife.py -- <out folder> [preview.png]
import bpy, sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
p = Part("SM_Knife", ["Frame", "Steel", "Rubber", "Shell", "Glow"])
Y0, Y1 = 9.0, 46.0
at = lambda u: Y0 + (Y1 - Y0) * u
rail = lambda u: 2.0 + 1.5 * math.sin(math.pi * min(1, u * 0.95)) - 5.4 * max(0, u - 0.42) ** 2.0 * 2.2      # underside of the spine: rises, then hooks down
high = lambda u: (2.7 - 0.9 * u) * (1 - max(0, (u - 0.80) / 0.20) ** 1.6 * 0.93)                             # height of the spine
wide = lambda u: 0.62 * (1 - 0.45 * u) * (1 - max(0, (u - 0.85) / 0.15) ** 2 * 0.8)                           # half thickness
belly = lambda u: (3.3 + 2.5 * math.sin(math.pi * min(1, max(0, u)) ** 1.35)) * (1 - max(0, (u - 0.74) / 0.26) ** 2.2)
N = 36


def slab(prof, w, mat, taper=0.0):
    zs = [z for _, z in prof]; lo, hi = min(zs), max(zs)
    p.hull([(s * (w / 2) * (1 - taper * (z - lo) / max(hi - lo, 0.1)), y, z) for y, z in prof for s in (-1, 1)], mat)


def both(prof, x0, x1, mat):
    for s in (-1, 1):
        p.hull([(s * x, y, z) for y, z in prof for x in (x0, x1)], mat)


# ---- spine: a faceted black rail, sharp on its back, split into plates by thin gaps
for k in range(6):
    a, b = k / 6 + (0.012 if k else 0), (k + 1) / 6 - 0.012 * (k < 5)
    us = [a + (b - a) * j / 5 for j in range(6)]
    ring = lambda u: [(0, rail(u) + high(u)), (wide(u) * 0.75, rail(u) + high(u) * 0.72), (wide(u), rail(u) + high(u) * 0.30), (wide(u) * 0.55, rail(u) - 0.10),
                      (-wide(u) * 0.55, rail(u) - 0.10), (-wide(u), rail(u) + high(u) * 0.30), (-wide(u) * 0.75, rail(u) + high(u) * 0.72)]
    V = [[p.vert((x, at(u), z)) for x, z in ring(u)] for u in us]
    for i in range(5):
        for j in range(7):
            p.face((V[i][j], V[i][(j + 1) % 7], V[i + 1][(j + 1) % 7], V[i + 1][j]), "Frame")
    p.face(V[0], "Frame"); p.face(V[-1], "Frame")
us = [j / 24 for j in range(23)]                                               # the glowing gap core that shows between the plates
for u0, u1 in zip(us, us[1:]):
    p.hull([(s * wide(u) * 0.45, at(u), rail(u) + high(u) * h) for u in (u0, u1) for s in (-1, 1) for h in (0.12, 0.62)], "Glow")
# barbs on the back, swept to the hand and growing to the tip
for k, (u, L) in enumerate(((0.10, 1.9), (0.25, 2.5), (0.40, 3.2), (0.55, 3.8), (0.70, 3.4))):
    y, z = at(u), rail(u) + high(u) * 0.62
    p.hull([(s * wide(u) * 0.62, y + d, z) for s in (-1, 1) for d in (-1.0, 2.0)] + [(0, y - 0.55 * L, z + 0.62 * high(u) + L * 0.72)], "Frame")
# claws over the beam, both sides
for u, L, lean in ((0.13, 0.80, 2.2), (0.30, 0.66, 2.8), (0.47, 0.58, 3.0), (0.64, 0.50, 2.8)):
    y, z = at(u), rail(u) + 0.55; tip = (y + lean, rail(u) - belly(u) * L)
    for s in (-1, 1):
        x = s * (wide(u) * 0.72)
        p.hull([(x, y - 0.95, z), (x, y + 0.75, z), (x + s * 0.34, y - 0.1, z - 0.1), (x * 0.9 + s * 0.2, (y * 2 + tip[0]) / 3 + 0.2, (z * 2 + tip[1]) / 3), (s * 0.2, *tip)], "Steel")
# ---- emitter: jaws that hold the root of the beam
slab([(5.6, 2.5), (7.0, 4.3), (10.6, 4.6), (10.9, 1.8), (9.4, 1.0), (9.4, -2.2), (7.2, -3.2), (5.6, -2.0)], 2.5, "Frame", 0.12)
slab([(7.0, 4.0), (4.0, 6.4), (8.4, 4.7)], 1.3, "Steel")                        # horn over the thumb
slab([(6.6, -2.4), (9.6, -2.0), (17.5, -4.1), (11.0, -4.6), (7.4, -4.2)], 1.15, "Frame", -0.1)     # lower jaw
slab([(8.4, -3.6), (6.0, -6.2), (10.4, -4.2)], 0.9, "Steel")                     # guard spike under the fingers
both([(6.6, -1.4), (8.9, -1.4), (8.9, 0.6), (9.9, 1.6), (9.9, 3.2), (7.4, 3.2), (6.6, 2.0)], 1.05, 1.42, "Shell")
both([(7.1, -0.9), (8.4, -0.9), (8.4, 0.9), (7.1, 0.9)], 1.38, 1.52, "Glow")
for k in range(3):
    both([(7.6 + k * 0.75, 1.75), (8.0 + k * 0.75, 1.75), (8.4 + k * 0.75, 2.8), (8.0 + k * 0.75, 2.8)], 1.38, 1.5, "Glow")
# ---- grip: an oval that swells in the palm, with finger notches
rows = []
for k in range(23):
    y = -6.0 + k * 0.54; notch = 0.16 * math.cos((y + 0.4) * 2 * math.pi / 2.35); sw = math.sin((y + 6) / 11.9 * math.pi)
    rows.append([(math.cos(2 * math.pi * j / 16) * (1.02 + 0.10 * sw), y, notch * -0.45 + math.sin(2 * math.pi * j / 16) * (1.42 + 0.12 * sw + notch * 0.5)) for j in range(16)])
V = [[p.vert(q) for q in r] for r in rows]
for i in range(len(V) - 1):
    for k in range(16):
        p.face((V[i][k], V[i][(k + 1) % 16], V[i + 1][(k + 1) % 16], V[i + 1][k]), "Rubber")
p.face(V[0], "Rubber"); p.face(V[-1], "Rubber")
both([(-5.0, -0.42), (4.4, -0.42), (4.9, 0.0), (4.4, 0.42), (-5.0, 0.42), (-5.5, 0.0)], 0.9, 1.21, "Shell")
# ---- pommel: the reactor in a cage, a spike behind it
slab([(-6.9, 1.7), (-5.8, 1.75), (-5.8, -1.75), (-6.9, -1.7)], 2.4, "Frame")
p.tube((0, -6.8, 0), (0, -9.0, 0), 0.95, "Glow", 14)
for k in range(5):
    a = k * 2 * math.pi / 5 + 0.3; c, s = math.cos(a), math.sin(a)
    p.hull([(c * r + d * s * 0.28, y, s * r * 1.15 - d * c * 0.28) for r, y in ((1.0, -6.7), (1.45, -7.0), (1.35, -9.0), (0.9, -9.2)) for d in (-1, 1)], "Frame")
p.tube((0, -9.0, 0), (0, -9.7, 0), 1.35, "Frame", 10, 1.0); p.tube((0, -9.7, 0), (0, -11.8, 0), 0.75, "Steel", 6, 0.1)
o = p.done(bevel=0.045, angle=28, uv=0.2)

# ---- the beam: a thin hot body and two halo cards around it (a card is wider than the body and fades out)
q = Part("SM_Knife_Beam", ["Beam", "Halo"]); M = 8
teeth = lambda u: 0.30 * abs(((u * 13) % 1) - 0.5) * (1 - u) * 2                  # the edge is torn, not a clean curve
def across(u, v): return rail(u) + 0.3 - (belly(u) + 0.3 + teeth(u)) * v
for s in (-1, 1):
    P = [[(s * 0.20 * wide(u) / 0.62 * (1 - v ** 2.2) , at(u), across(u, v)) for v in [j / M for j in range(M + 1)]] for u in [i / N * 0.995 for i in range(N + 1)]]
    C = [[(i / N, j / M, 0, 1) for j in range(M + 1)] for i in range(N + 1)]
    q.grid(P, C, "Beam")
def shell(x, grow):
    P, C = [], []
    for i in range(N + 1):
        u = i / N; r = []; c = []
        for j in range(M + 1):
            v = j / M; r.append((x * (1 - abs(v * 2 - 1) ** 2) * wide(u) / 0.62, at(u) + grow * 0.8 * u, rail(u) + 0.6 * high(u) + grow * 0.35 - (belly(u) + 0.6 * high(u) + grow * 1.35) * v)); c.append((u, v, 1, 1))
        P.append(r); C.append(c)
    q.grid(P, C, "Halo")
shell(0.85, 2.6); shell(-0.85, 2.6)
b = q.done(bevel=0, angle=180, uv=0.2, flip=False)
if args[0] != "-":
    export(o, args[0]); export(b, args[0])
if len(args) > 1:
    col = {"Frame": (0.03, 0.03, 0.036), "Steel": (0.16, 0.165, 0.18), "Rubber": (0.02, 0.02, 0.022), "Shell": (0.06, 0.062, 0.07), "Glow": (1.0, 0.08, 0.03), "Beam": (1.0, 0.12, 0.05)}
    b.data.polygons.foreach_set("hide", [f.material_index == 1 for f in b.data.polygons])
    bm = bmesh.new(); bm.from_mesh(b.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context="FACES"); bm.to_mesh(b.data); bm.free()
    T = {k: (c, c) for k, c in col.items()}
    for i, (eye, look, lens) in enumerate((((62, 18, 14), (0, 18, 0), 40), ((-34, -16, 20), (0, 16, 0), 34)), 1):
        view([(o, 0, 0, 0, 0), (b, 0, 0, 0, 0)], args[1].replace(".png", "_%d.png" % i), eye, look, tint=T, lens=lens)
