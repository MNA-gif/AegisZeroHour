# Not in GDD (Emrecan 22.12.2026) · the plasma greatsword on key 3 (own model). Unreal space in cm like the other weapons: +y blade, z across
# the blade (two edges, +z and -z), the origin is the middle of the right fist, the left fist sits at y = -17. Meshes with the same origin:
# SM_Knife (horned guard, jaws, floating black spine, long handle: slots Frame, Steel, Rubber, Shell, Glow) and SM_Knife_Beam (the burning
# blade: slots Beam, Halo, Spine; vertex colour R = along 0..1, G = middle 0 .. edge 1; Halo: G = across 0..1).
# blender --background --factory-startup --python build_knife.py -- <out folder> [preview.png]
import bpy, sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
p = Part("SM_Knife", ["Frame", "Steel", "Rubber", "Shell", "Glow"])
HOT = (0.5, 0.9, 0, 1)
Y0, Y1 = 17.0, 116.0                                        # the burning blade
at = lambda u: Y0 + (Y1 - Y0) * u
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))


def half(u):
    """Half width of the blade: narrow between the jaws, a wide belly, waist, a leaf shaped point."""
    w = 5.0 + 3.6 * sm(0.18, 0.34, u) - 1.5 * sm(0.36, 0.60, u) + 1.7 * sm(0.60, 0.77, u)
    return w * (1 - max(0, (u - 0.77) / 0.23) ** 1.55)


def slab(prof, w, mat, taper=0.0, c=(0, 0, 0, 1)):
    """A plate from its (y, z) outline, w thick; mirrored below by the caller."""
    zs = [abs(z) for _, z in prof]; lo, hi = min(zs), max(zs)
    p.hull([(s * (w / 2) * (1 - taper * (abs(z) - lo) / max(hi - lo, 0.1)), y, z) for y, z in prof for s in (-1, 1)], mat, c)


def pair(prof, w, mat, taper=0.0, c=(0, 0, 0, 1)):
    for m in (-1, 1):
        slab([(y, z * m) for y, z in prof], w, mat, taper, c)


def faces(prof, x0, x1, mat, c=(0, 0, 0, 1)):
    """The same small plate on both flat sides."""
    for s in (-1, 1):
        p.hull([(s * x, y, z) for y, z in prof for x in (x0, x1)], mat, c)


# ---- handle for two hands: an oval with finger notches, steel rings between the fists
def handle(y0, y1):
    rows = []; n = int((y1 - y0) / 0.55)
    for k in range(n + 1):
        y = y0 + (y1 - y0) * k / n; notch = 0.16 * math.cos((y + 0.4) * 2 * math.pi / 2.35)
        rows.append([(math.cos(2 * math.pi * j / 16) * 1.12, y, notch * -0.45 + math.sin(2 * math.pi * j / 16) * (1.52 + notch * 0.5)) for j in range(16)])
    V = [[p.vert(q) for q in r] for r in rows]
    for i in range(len(V) - 1):
        for k in range(16):
            p.face((V[i][k], V[i][(k + 1) % 16], V[i + 1][(k + 1) % 16], V[i + 1][k]), "Rubber")
    p.face(V[0], "Rubber"); p.face(V[-1], "Rubber")


handle(-6.2, 6.2); handle(-23.6, -11.0)
p.tube((0, -11.4, 0), (0, -5.9, 0), 1.35, "Frame", 12)
for y in (-10.7, -8.65, -6.6):
    p.tube((0, y - 0.45, 0), (0, y + 0.45, 0), 1.85, "Steel", 12)
for y in (-9.7, -7.6):
    p.tube((0, y - 0.35, 0), (0, y + 0.35, 0), 1.55, "Glow", 12)
# ---- pommel: a burning heart in four claws and a spike
p.tube((0, -23.4, 0), (0, -25.2, 0), 2.0, "Frame", 10, 2.5)
p.tube((0, -25.2, 0), (0, -29.4, 0), 1.35, "Glow", 14, 1.0)
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4; c, s = math.cos(a), math.sin(a)
    p.hull([(c * r + d * s * 0.42, y, s * r - d * c * 0.42) for r, y in ((1.7, -24.8), (2.9, -25.4), (3.1, -27.4), (2.0, -27.2), (1.2, -31.2)) for d in (-1, 1)], "Frame")
p.tube((0, -29.0, 0), (0, -35.5, 0), 1.0, "Steel", 6, 0.06)
# ---- guard: a black heart with a burning eye, two long horns that sweep to the blade, two shorter ones to the hand
slab([(5.8, 2.4), (8.0, 5.2), (14.0, 6.2), (19.0, 4.4), (19.0, -4.4), (14.0, -6.2), (8.0, -5.2), (5.8, -2.4)], 4.6, "Frame", 0.35)
faces([(12.3 + 3.6 * math.cos(a), 3.1 * math.sin(a)) for a in [k * math.pi / 4 + math.pi / 8 for k in range(8)]], 2.0, 2.75, "Steel")
for s in (-1, 1):
    p.tube((s * 2.3, 12.3, 0), (s * 3.05, 12.3, 0), 1.9, "Glow", 16, 1.5)
    p.hull([(s * 3.15, 9.6, 0), (s * 3.15, 15.0, 0), (s * 3.0, 12.3, 0.34), (s * 3.0, 12.3, -0.34), (s * 2.6, 9.6, 0.2), (s * 2.6, 15.0, -0.2)], "Frame")     # slit pupil
def horn(pts, mat, thick, n=7):
    """A curved horn through (y, z, half width) stations, both sides of the guard: one smooth skin with a sharp ridge, pointed at the end."""
    def cr(k, f):
        q = [pts[max(0, min(len(pts) - 1, k + d))] for d in (-1, 0, 1, 2)]
        return [0.5 * (2 * q[1][i] + (q[2][i] - q[0][i]) * f + (2 * q[0][i] - 5 * q[1][i] + 4 * q[2][i] - q[3][i]) * f * f + (3 * q[1][i] - q[0][i] - 3 * q[2][i] + q[3][i]) * f ** 3) for i in range(3)]
    line = [cr(k, j / n) for k in range(len(pts) - 1) for j in range(n)] + [list(pts[-1])]
    for m in (-1, 1):
        rings = []
        for i, (y, z, w) in enumerate(line):
            a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]; d = math.hypot(b[0] - a[0], b[1] - a[1]); ny, nz = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
            w = max(w, 0.02); x = thick * (0.2 + 0.8 * w / pts[0][2]); e = 0.35
            ring = [(0, y + ny * w * 1.25, z + nz * w * 1.25), (x, y + ny * w * e, z + nz * w * e), (x * 0.8, y - ny * w * 0.7, z - nz * w * 0.7), (0, y - ny * w, z - nz * w),
                    (-x * 0.8, y - ny * w * 0.7, z - nz * w * 0.7), (-x, y + ny * w * e, z + nz * w * e)]
            rings.append([p.vert((q[0], q[1], q[2] * m)) for q in ring])
        for r, s in zip(rings, rings[1:]):
            for k in range(6):
                f = (r[k], r[(k + 1) % 6], s[(k + 1) % 6], s[k]); p.face(f if m > 0 else f[::-1], mat)
        p.face(rings[0], mat); p.face(rings[-1], mat)
horn([(10.5, 3.6, 2.9), (9.6, 9.0, 2.7), (12.0, 14.6, 2.3), (18.0, 18.4, 1.7), (26.0, 19.2, 1.05), (37.0, 16.0, 0.02)], "Frame", 1.9)
horn([(8.4, 3.4, 1.8), (5.4, 7.4, 1.5), (1.0, 9.8, 1.0), (-6.4, 9.6, 0.02)], "Steel", 1.2)
horn([(12.8, 15.0, 1.1), (12.4, 19.4, 0.8), (9.0, 25.0, 0.02)], "Steel", 0.8)
horn([(19.5, 18.6, 0.8), (22.0, 22.0, 0.55), (22.0, 27.0, 0.02)], "Steel", 0.6)
for y, z, r in ((9.75, 8.2, 25), (11.4, 12.9, -20), (15.6, 16.9, -45)):                                      # burning cuts in the horn
    a = math.radians(r)
    for s in (-1, 1):
        for m in (-1, 1):
            p.hull([(s * x, y + math.cos(a) * u - math.sin(a) * v, (z + math.sin(a) * u + math.cos(a) * v) * m) for x in (0.6, 1.95 - 0.02 * z) for u, v in ((-0.28, -1.5), (0.28, -1.5), (0.0, 1.7))], "Glow", HOT)
# ---- jaws: two armoured rails that hold the root of the blade, each a chain of plates with a barb
for k in range(4):
    y = 17.5 + k * 7.4; z = 5.3 + 0.45 * k + 0.10 * k * k; h = 2.5 - 0.35 * k
    pair([(y, z - 0.9), (y, z + h * 0.8), (y + 2.2, z + h), (y + 6.9, z + 0.75 * h + 0.5), (y + 6.9, z - 0.55)], 2.7 - 0.35 * k, "Frame", 0.55)
    pair([(y + 1.2, z + h * 0.7), (y + 5.2, z + h * 0.7), (y + 9.4 + k * 0.9, z + h + 3.0 + k * 0.45)], 1.1 - 0.12 * k, "Steel", 0.7)
    faces([(y + 1.4, z + 0.15), (y + 5.6, z + 0.45), (y + 5.3, z + 0.95), (y + 1.1, z + 0.75)], 0.5, 1.33 - 0.17 * k, "Glow", HOT)
    if k == 3:
        pair([(y + 6.9, z - 0.55), (y + 6.9, z + 0.75 * h + 0.5), (y + 16.5, z + 2.4)], 1.4, "Frame", 0.5)
o = p.done(bevel=0.05, angle=28, uv=0.2)

# ---- the blade: a thin hot body with torn edges and two halo cards around it (wider than the body, they fade out)
q = Part("SM_Knife_Beam", ["Beam", "Halo", "Spine"]); N, M = 96, 14
# ---- spine: black shards that float in the fire, each with a burning rune
for k in range(7):
    y0 = 21.0 + k * 12.2; L = 10.9 - 0.35 * k; w = 3.7 - 0.27 * k; t = 1.35 - 0.08 * k
    ring = [(y0, 0.35 * w), (y0 + L * 0.28, w), (y0 + L * 0.62, w * 0.72), (y0 + L, 0.0)]
    P = [(0, y, z * m) for y, z in ring for m in (-1, 1)] + [(s * t, y0 + L * f, 0) for s in (-1, 1) for f in (0.16, 0.45)] + [(s * t * 0.5, y0 + L * 0.8, 0) for s in (-1, 1)]
    q.hull(P, "Spine", ((y0 + L * 0.5 - Y0) / (Y1 - Y0), 0.5, 0, 1))
    for s in (-1, 1):                                       # rune: a chevron and a bar
        for m in (-1, 1):
            a, b = (y0 + L * 0.50, 0.0), (y0 + L * 0.30, w * 0.62 * m)
            q.hull([(s * (t * f), y, z) for f in (0.70, 1.06) for y, z in (a, (a[0] + 0.75, a[1]))] + [(s * (t * f), y, z) for f in (0.30, 0.60) for y, z in (b, (b[0] + 0.75, b[1]))], "Beam", ((y0 + L * 0.4 - Y0) / (Y1 - Y0), 0.9, 0, 1))
torn = lambda u, m: 0.55 * abs(((u * 17 + 0.31 * (m > 0)) % 1) - 0.5) * sm(0.0, 0.3, u) * (1 - 0.8 * u) + 0.22 * math.sin(u * 61 + m)
width = lambda u, m: max(0.02, half(u) + torn(u, m) * min(1, half(u) / 3))
for s in (-1, 1):
    P, C = [], []
    for i in range(N + 1):
        u = i / N * 0.998; r = []; c = []
        for j in range(M + 1):
            v = j / M * 2 - 1; r.append((s * 0.62 * (1 - abs(v) ** 2.0) * min(1, half(u) / 4), at(u), width(u, v) * v)); c.append((u, abs(v), 0, 1))
        P.append(r); C.append(c)
    q.grid(P, C, "Beam")
for x in (-1.1, 1.1):
    P, C = [], []
    for i in range(N // 2 + 1):
        u = i / (N // 2); r = []; c = []
        for j in range(9):
            v = j / 8; r.append((x * (1 - (v * 2 - 1) ** 2), at(u) + 5.0 * u, (half(min(u, 0.93)) * 1.0 + 4.6 * (1 - 0.5 * u)) * (v * 2 - 1))); c.append((u, v, 1, 1))
        P.append(r); C.append(c)
    q.grid(P, C, "Halo")
b = q.done(bevel=0, angle=180, uv=0.2, flip=False)
# ---- the crescent of the heavy cleave: upright (YZ), it flies along +X; R = along the arc, G = tail 0 .. cutting edge 1
v = Part("SM_Knife_Wave", ["Wave"])
for s in (-1, 1):
    P, C = [], []
    for i in range(41):
        a = (i / 40 - 0.5) * math.radians(150); w = 46.0 * math.cos(a * 1.2) ** 0.8; r = []; c = []
        for j in range(9):
            g = j / 8; R = 100.0 - w * (1 - g); r.append((R * math.cos(a) - 80.0, s * 5.0 * math.sin(g * math.pi) * math.cos(a * 1.2), R * math.sin(a))); c.append((i / 40, g, 0, 1))
        P.append(r); C.append(c)
    v.grid(P, C, "Wave")
w = v.done(bevel=0, angle=180, uv=0.2, flip=False)
if args[0] != "-":
    export(o, args[0]); export(b, args[0]); export(w, args[0])
if len(args) > 1:
    col = {"Frame": (0.03, 0.03, 0.036), "Steel": (0.16, 0.165, 0.18), "Rubber": (0.02, 0.02, 0.022), "Shell": (0.06, 0.062, 0.07), "Glow": (1.0, 0.16, 0.05), "Beam": (1.0, 0.10, 0.04), "Halo": (0, 0, 0), "Spine": (0.03, 0.03, 0.036)}
    bm = bmesh.new(); bm.from_mesh(b.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context="FACES"); bm.to_mesh(b.data); bm.free()
    T = {k: (c, c) for k, c in col.items()}
    for i, (eye, look, lens) in enumerate((((150, 40, 25), (0, 40, 0), 36), ((-52, -22, 34), (0, 14, 0), 34)), 1):
        view([(o, 0, 0, 0, 0), (b, 0, 0, 0, 0)], args[1].replace(".png", "_%d.png" % i), eye, look, tint=T, lens=lens)
