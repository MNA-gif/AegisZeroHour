# GDD §7.3 · small models of the story scenes: the neural map (light picture), the night sea (rings of water, waves in the shader), a bottle.
# blender --background --factory-startup --python build_story.py -- <out folder> [preview.png]
import bpy, sys, os, math, random
from mathutils import Vector, noise as mn
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Glow", "Glass", "Water", "Paint", "Steel", "Rock"]
rnd = random.Random(14)


def neural_map():
    """A brain made of points and threads, about 110 long; origin 150 above the table top in its middle."""
    p = Part("SM_Neural_Map", M); pts = []
    while len(pts) < 620:
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(); side = 1 if d.y > 0 else -1
        r = 1 + 0.10 * math.sin(9 * d.x + 5 * mn.noise(d * 2.4) * 3) * math.sin(8 * d.z + 2)       # folds
        q = Vector((d.x * 56 * r, side * 3 + d.y * 40 * r, d.z * 40 * r))
        if d.z < -0.45: q.z = q.z * 0.62 + (-9 if d.x < -0.2 else 0)
        if rnd.random() < 0.18: q *= rnd.uniform(0.35, 0.85)
        pts.append(q)
    for k in range(46):                                                                                  # stem
        a = k / 45; pts.append(Vector((-16 - 9 * a + rnd.gauss(0, 3.2), rnd.gauss(0, 3.2), -22 - 40 * a)))
    done = set()
    for i, q in enumerate(pts):
        near = sorted(range(len(pts)), key=lambda j: (pts[j] - q).length_squared)[1:5 if i % 3 else 7]
        for j in near:
            k = (min(i, j), max(i, j))
            if k in done or (pts[j] - q).length > 26: continue
            done.add(k); p.tube(tuple(q), tuple(pts[j]), 0.16, "Glow", 3)
        s = 0.55 if i % 7 else 1.25; p.box(tuple(q), (s * 2, s * 2, s * 2), "Glow", rnd.uniform(0, 90))
    for i in rnd.sample(range(620), 9):                                                                  # marked regions with a leader line
        q = pts[i]; e = q * 1.55; p.tube(tuple(q), tuple(e), 0.22, "Glow", 3); p.box(tuple(e), (7, 0.4, 2.6), "Glow")
    return p.done(uv=0, smooth=False)


def sea():
    p = Part("SM_Night_Sea", M); rings = [0.0]; r = 0.0; w = 42.0
    while r < 42000:
        r += w; w *= 1.034; rings.append(r)
    n = 180; prev = None
    for r in rings[1:]:
        cur = [p.vert((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]
        if prev is None:
            c = p.vert((0, 0, 0))
            for k in range(n): p.face((c, cur[k], cur[(k + 1) % n]), "Water")
        else:
            for k in range(n): p.face((prev[k], cur[k], cur[(k + 1) % n], prev[(k + 1) % n]), "Water")
        prev = cur
    return p.done(uv=0)


def bottle():
    p = Part("SM_Bottle", M)
    st = [(0, 3.2), (0.4, 3.7), (15, 3.8), (18.5, 2.9), (21, 1.45), (27, 1.35), (27.2, 1.75), (28.6, 1.75)]
    for (z0, a), (z1, b) in zip(st, st[1:]): p.tube((0, 0, z0), (0, 0, z1), a, "Glass", 18, b)
    return p.done(uv=0, angle=50)


def drone():
    """Watch drone of a Techno-Priest, 70 across, looks along +x."""
    p = Part("SM_Watch_Drone", M); T = 2 * math.pi
    p.loft([(x, [(r * math.cos(T * k / 14), r * math.sin(T * k / 14) * 0.8) for k in range(14)]) for x, r in ((-19, 4), (-16, 11), (-6, 15), (6, 15), (14, 12), (18, 8.5))], "Paint")
    p.tube((17, 0, 0), (23, 0, 0), 8, "Steel", 16, 9.5); p.tube((22, 0, 0), (23.6, 0, 0), 7.2, "Glow", 16)
    ring = [(1 + 0 * k, 33 * math.cos(T * k / 28), 33 * math.sin(T * k / 28)) for k in range(29)]; p.path(ring, 2.1, "Steel", 7)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); p.tube((0, 12 * c, 10 * s), (1, 33 * c, 33 * s), 1.7, "Steel", 8); p.box((1, 34 * c, 34 * s), (13, 6, 6), "Paint", roll=a); p.box((-6.5, 34 * c, 34 * s), (2.5, 4, 4), "Glow", roll=a)
    p.tube((-12, 0, 11), (-26, 0, 31), 0.7, "Steel", 6, 0.35); p.tube((-10, 5, 10), (-17, 9, 26), 0.6, "Steel", 6, 0.3); p.box((-3, 0, -15), (20, 9, 5), "Steel")
    return p.done(bevel=0.35, uv=0.5)


def cone():
    """Cone of light: 100 long, radius 40; vertex colour R = 1 at the lamp, 0 at the far end."""
    p = Part("SM_Drone_Cone", M); n = 40; rows = []
    for i in range(9):
        t = i / 8; rows.append([p.vert((2 + 98 * t, (0.9 + 39.1 * t) * math.cos(2 * math.pi * k / n), (0.9 + 39.1 * t) * math.sin(2 * math.pi * k / n)), (1 - t, 0, 0, 1)) for k in range(n)])
    for a, b in zip(rows, rows[1:]):
        for k in range(n): p.face((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]), "Glow")
    return p.done(uv=0, angle=180)


def pool_floor():
    """Flat sand of the pool room round the funnel (2500 x 2100, hole r 1040; centre 0, 0)."""
    p = Part("SM_Pool_Floor", M); n = 144; prev = None; hx, hy = 1262, 1062
    for t in (0, 0.25, 0.6, 1.0, 1.02):                                          # the last ring goes down behind the stone edge
        cur = []
        for k in range(n):
            a = 2 * math.pi * k / n; c, s = math.cos(a), math.sin(a); r1 = max(min(hx / max(abs(c), 1e-6), hy / max(abs(s), 1e-6)), 1052); r = 1040 + (r1 - 1040) * min(t, 1) + (14 if t > 1 else 0)
            cur.append(p.vert((r * c, r * s, 3 if 0 < t < 1 else (-2 if t == 0 else 6 if t == 1 else -30)), (0, 1, 0, 1)))
        if prev:
            for k in range(n): p.face((prev[k], cur[k], cur[(k + 1) % n], prev[(k + 1) % n]), "Rock")
        prev = cur
    return p.done(uv=0, angle=180)


def up(o):
    facing_up(o); return o                                                      # it was built upside down: not drawn, no collision


O = [neural_map(), sea(), bottle(), drone(), cone(), up(pool_floor())]
if args[0] != "-":
    for o in O: export(o, args[0])
if len(args) > 1:
    T = {"Glow": ((0.3, 0.7, 1), (0.3, 0.7, 1)), "Glass": ((0.1, 0.3, 0.12), (0.2, 0.4, 0.2)), "Water": ((0.02, 0.04, 0.06), (0.05, 0.07, 0.09))}
    s = args[1].replace(".png", "_%d.png")
    view([(O[0], 0, 0, 0, 0)], s % 1, (20, -165, 30), (0, 0, -5), tint=T, lens=35)
    view([(O[3], 0, 0, 0, 25)], s % 3, (95, -75, 35), (0, 0, 0), tint=T, lens=35)
    view([(O[2], 0, 0, 0, 0)], s % 2, (0, -70, 25), (0, 0, 14), tint=T, lens=35)
