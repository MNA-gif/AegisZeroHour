# GDD §7.3 · small models of the story scenes: the neural map (light picture), the night sea (rings of water, waves in the shader), a bottle.
# blender --background --factory-startup --python build_story.py -- <out folder> [preview.png]
import bpy, sys, os, math, random
from mathutils import Vector, noise as mn
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Glow", "Glass", "Water"]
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


O = [neural_map(), sea(), bottle()]
if args[0] != "-":
    for o in O: export(o, args[0])
if len(args) > 1:
    T = {"Glow": ((0.3, 0.7, 1), (0.3, 0.7, 1)), "Glass": ((0.1, 0.3, 0.12), (0.2, 0.4, 0.2)), "Water": ((0.02, 0.04, 0.06), (0.05, 0.07, 0.09))}
    s = args[1].replace(".png", "_%d.png")
    view([(O[0], 0, 0, 0, 0)], s % 1, (20, -165, 30), (0, 0, -5), tint=T, lens=35)
    view([(O[2], 0, 0, 0, 0)], s % 2, (0, -70, 25), (0, 0, 14), tint=T, lens=35)
