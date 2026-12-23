# GDD §21.11 · Chapter 4 above the clouds: fountain, rose arches, flower beds, urns, topiary, hanging vines, petals on the floor, far marble isles with
# waterfalls; and the cards that a material moves by itself (butterflies, leaves, doves, cloud puffs, light shafts: every card sits in the origin,
# vertex colour = four random numbers of the card).
# Plants: vertex colour R = how far the wind moves it, G = heart -> rim of a petal, B = random per blossom or leaf.
# blender --background --factory-startup --python build_heaven.py -- <out folder or -> [preview.png]
import bpy, bmesh, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Marble", "MarbleWall", "Gold", "Leaf", "RoseWhite", "RosePink", "RoseGold", "Lilac", "Water", "Soil", "Bark", "Warm"]; pi, sin, cos = math.pi, math.sin, math.cos; OBJ = {}
lerp = lambda a, b, t: a + (b - a) * t


def V3(*a): return Vector(a)


def frame(n):
    n = Vector(n).normalized(); u = n.cross(V3(0, 0, 1) if abs(n.z) < .9 else V3(1, 0, 0)).normalized(); return u, n.cross(u), n


def lathe(p, prof, mat, n=48, at=(0, 0, 0), pick=None, flute=0):
    """prof = [(radius, z)] from bottom to top"""
    rows = [[p.vert((at[0] + (r - (flute * (1 - abs(cos(k * pi * 12 / n))) if flute and 0 < i < len(prof) - 1 else 0)) * cos(2 * pi * k / n), at[1] + (r - 0) * sin(2 * pi * k / n), at[2] + z)) for k in range(n)] for i, (r, z) in enumerate(prof)]
    for i in range(len(rows) - 1):
        m = pick(i) if pick else mat
        for k in range(n): p.face((rows[i][k], rows[i][(k + 1) % n], rows[i + 1][(k + 1) % n], rows[i + 1][k]), m)


def blossom(p, c, n, r, mat, w, rnd, rings=((5, .55, .85), (6, 1.0, .38)), cup=1.0):
    """petals round a heart; n = where it looks, rings = (petals, radius, how far they stand up)"""
    u, v, n = frame(n); b = rnd.random(); c = Vector(c); a0 = rnd.uniform(0, 6.3)
    for j, (k, s, up) in enumerate(rings):
        for i in range(k):
            a = a0 + 2 * pi * i / k + j * .5 + rnd.uniform(-.12, .12); d = u * cos(a) + v * sin(a); t = u * -sin(a) + v * cos(a); R = r * s * rnd.uniform(.9, 1.1); h = R * up * cup
            q = [c + n * h * .05, c + d * R * .55 + t * R * .42 + n * h * .75, c + d * R + n * h * .85, c + d * R * .55 - t * R * .42 + n * h * .75]
            vs = [p.vert(tuple(x), (w, g, b, 1)) for x, g in zip(q, (0, .6, 1, .6))]; p.face(vs, mat)


def leaf(p, c, d, s, w, rnd, n=None):
    d = Vector(d).normalized(); t = d.cross(Vector(n) if n else V3(rnd.uniform(-.4, .4), rnd.uniform(-.4, .4), 1)).normalized(); up = t.cross(d); c = Vector(c); b = rnd.random()
    q = [c, c + d * s * .5 + t * s * .24 + up * s * .06, c + d * s - up * s * .06, c + d * s * .5 - t * s * .24 + up * s * .06]
    p.face([p.vert(tuple(x), (w, g, b, 1)) for x, g in zip(q, (.1, .5, .9, .5))], "Leaf")


def put(p, name=None, bevel=0.0, angle=35, flip=False):
    o = p.done(bevel=bevel, angle=angle, uv=2.0, flip=flip); OBJ[o.name] = o; return o


# ------------------------------------------------------------------------------------------------------------------------------------ garden
def fountain():
    p = Part("SM_Hv_Fountain", M)
    lathe(p, [(232, 0), (232, 14), (222, 18), (214, 40), (222, 52), (226, 60), (226, 68), (204, 68), (200, 60), (196, 20), (0.5, 18)], "Marble", 64, pick=lambda i: "Gold" if i in (5, 6) else "Marble")
    lathe(p, [(62, 18), (62, 30), (40, 40), (30, 70), (36, 98), (28, 118), (34, 126), (60, 132), (112, 158), (118, 168), (118, 174), (104, 174), (60, 152), (0.5, 148)], "Marble", 56, pick=lambda i: "Gold" if i in (8, 9, 10) else "Marble")
    lathe(p, [(34, 148), (24, 164), (18, 190), (24, 214), (18, 226), (36, 232), (62, 248), (66, 256), (66, 260), (56, 260), (30, 246), (0.5, 244)], "Marble", 48, pick=lambda i: "Gold" if i in (6, 7, 8) else "Marble")
    lathe(p, [(16, 244), (9, 262), (12, 276), (17, 288), (12, 300), (5, 312), (1, 330)], "Gold", 24)
    for k in range(8):                                                                                       # shell ornaments on the outer wall
        a = 2 * pi * k / 8; p.tube((228 * cos(a), 228 * sin(a), 34), (238 * cos(a), 238 * sin(a), 34), 15, "Gold", 12, 9)
    for r, z in ((199, 56), (106, 168), (57, 256)): lathe(p, [(r, z), (r * .5, z + .6), (.5, z + 1)], "Water", 48)
    for r0, z0, r1, z1, n in ((118, 173, 150, 58, 56), (66, 259, 90, 169, 48)):                                # sheets that fall over the rims
        lathe(p, [(lerp(r0, r1, (k / 7) ** .55), lerp(z0, z1, (k / 7) ** 1.7)) for k in range(8)][::-1], "Water", n)
    for k in range(10): a = 2 * pi * k / 10; pts = [(lerp(10, 48, t), lerp(300, 257, t * t) + 34 * t * (1 - t)) for t in [q / 6 for q in range(7)]]; p.path([(r * cos(a), r * sin(a), z) for r, z in pts], 1.3, "Water", 5)
    return put(p, bevel=0, flip=True)


def arch():
    rnd = random.Random(3); p = Part("SM_Hv_RoseArch", M); W, H, D = 262, 330, 62; pts = []
    N = 40
    for k in range(N + 1): t = k / N; pts.append((-W, lerp(0, H, t / .3)) if t < .3 else (W, lerp(H, 0, (t - .7) / .3)) if t > .7 else (-W * cos((t - .3) / .4 * pi), H + 190 * sin((t - .3) / .4 * pi)))
    for x in (-D, D): p.path([(x, y, z) for y, z in pts], 3.4, "Gold", 8)
    for k in range(0, N + 1, 2): y, z = pts[k]; p.tube((-D, y, z), (D, y, z), 2.0, "Gold", 6)
    for k in range(0, N, 2): (y, z), (y2, z2) = pts[k], pts[k + 2]; p.tube((-D, y, z), (D, y2, z2), 1.3, "Gold", 5); p.tube((D, y, z), (-D, y2, z2), 1.3, "Gold", 5)
    for s in (-1, 1): p.box((0, s * W, 10), (170, 52, 20), "Marble"); p.box((0, s * W, 23), (156, 40, 6), "Gold")
    for i in range(1500):                                                                                   # climbing roses, thicker at the top
        t = rnd.random(); t = t if rnd.random() < .55 else rnd.gauss(.5, .17); t = min(.995, max(.02, t)); k = t * N; j = int(k); (y, z), (y2, z2) = pts[j], pts[j + 1]; f = k - j; y, z = lerp(y, y2, f), lerp(z, z2, f)
        o = V3(0, y, 0) if z < H else V3(0, y, z - H); o = o.normalized() if o.length else V3(0, 0, 1); x = rnd.uniform(-D - 16, D + 16); thick = 13 + 20 * math.exp(-((t - .5) / .2) ** 2); c = V3(x, y, z) + o * rnd.gauss(3, thick * .5) + V3(0, 0, -abs(rnd.gauss(0, 5)))
        leaf(p, c, o + V3(rnd.gauss(0, .7), rnd.gauss(0, .7), rnd.gauss(-.2, .5)), rnd.uniform(11, 21), .35, rnd)
        if i % 4 == 0: blossom(p, c + o * 8, o + V3(rnd.gauss(0, .5), rnd.gauss(0, .3), rnd.gauss(0, .3)), rnd.uniform(7, 12.5), rnd.choice(("RoseWhite", "RoseWhite", "RosePink", "RoseGold")), .3, rnd, ((3, .4, 1.3), (5, .75, .8), (6, 1.05, .35)))
    for i in range(26):                                                                                     # shoots that hang into the gate
        t = rnd.uniform(.36, .64); k = t * N; j = int(k); y, z = pts[j]; x = rnd.uniform(-D, D); L = rnd.uniform(30, 95)
        for q in range(int(L / 8)): w = .4 + q * 8 / 120; c = (x + rnd.gauss(0, 2), y + rnd.gauss(0, 2), z - 10 - q * 8); leaf(p, c, (rnd.gauss(0, 1), rnd.gauss(0, 1), -.5), rnd.uniform(7, 13), min(1, w), rnd); (q % 3 == 2) and blossom(p, c, (rnd.gauss(0, 1), rnd.gauss(0, 1), -.2), rnd.uniform(5, 8), "RoseWhite", min(1, w), rnd)
    return put(p, angle=35, flip=True)


def bed(name, seed, L=300, B=130, kind="rose"):
    rnd = random.Random(seed); p = Part(name, M); n = {"rose": 74, "lily": 80, "lilac": 120}[kind]
    for i in range(n):
        a, r = rnd.uniform(0, 6.283), rnd.random() ** .5; x, y = r * cos(a) * L / 2, r * sin(a) * B / 2; h = lerp(68, 26, r) * rnd.uniform(.8, 1.2) * (1.15 if kind == "lily" else 1); lean = V3(rnd.gauss(0, 5) + x * .05, rnd.gauss(0, 5) + y * .08, 0); a0, a1 = V3(x, y, 0), V3(x, y, h) + lean; m = a0.lerp(a1, .5) - lean * .3
        for q0, q1, w0, w1 in ((a0, m, 0, .35), (m, a1, .35, 1)):
            s = V3(cos(a), sin(a), 0) * .8; p.face([p.vert(tuple(v), (w, .3, .2, 1)) for v, w in ((q0 - s, w0), (q0 + s, w0), (q1 + s, w1), (q1 - s, w1))], "Leaf")
        for k in range(7 if kind != "lilac" else 4): t = rnd.uniform(.05, .85); c = a0.lerp(a1, t); leaf(p, c, (rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.uniform(0, .9)), rnd.uniform(11, 22) * (1.5 if kind == "lily" else 1), t * .8, rnd)
        look = V3(rnd.gauss(0, .5), rnd.gauss(0, .5), 1)
        if kind == "rose": blossom(p, a1, look, rnd.uniform(8, 13), rnd.choice(("RoseWhite", "RosePink", "RosePink", "RoseGold")), 1, rnd, ((3, .35, 1.5), (5, .7, 1.0), (6, 1.05, .45)))
        elif kind == "lily": blossom(p, a1, look, rnd.uniform(15, 21), rnd.choice(("RoseWhite", "RoseWhite", "RoseGold")), 1, rnd, ((3, .95, .75), (3, 1.05, .6)))
        else:
            for q in range(9): blossom(p, a1 + V3(rnd.gauss(0, 1.5), rnd.gauss(0, 1.5), -q * 3.1), (cos(q * 2.4), sin(q * 2.4), .5), 4.2, "Lilac", 1 - q * .05, rnd, ((4, 1, .5),))
    for i in range(260): a, r = rnd.uniform(0, 6.283), rnd.random() ** .5; leaf(p, (r * cos(a) * L * .53, r * sin(a) * B * .53, rnd.uniform(0, 14)), (rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.uniform(.1, 1.2)), rnd.uniform(12, 26), .15, rnd)
    return put(p, angle=180)


def urn():
    rnd = random.Random(8); p = Part("SM_Hv_Urn", M); p.box((0, 0, 9), (74, 74, 18), "Marble"); p.box((0, 0, 21), (62, 62, 6), "Gold")
    lathe(p, [(24, 24), (24, 30), (13, 38), (11, 50), (17, 56), (17, 60), (30, 68), (44, 88), (47, 104), (40, 118), (38, 124), (50, 132), (52, 137), (46, 137), (36, 128), (.5, 126)], "Marble", 44, pick=lambda i: "Gold" if i in (4, 5, 9, 10, 12) else "Marble")
    for s in (-1, 1): p.path([(0, s * (40 + 17 * sin(t * pi / 8)), 92 + t * 4.2) for t in range(9)], 2.6, "Gold", 7)
    for i in range(46):
        a, r = rnd.uniform(0, 6.283), rnd.random() ** .5 * 34; h = rnd.uniform(18, 58) * (1.15 - r / 60); c = V3(r * cos(a) * 1.35, r * sin(a) * 1.35, 128 + h); blossom(p, c, (cos(a) * r / 34, sin(a) * r / 34, 1), rnd.uniform(9, 14), rnd.choice(("RoseWhite", "RosePink", "RoseGold")), .6, rnd, ((3, .35, 1.5), (5, .7, 1.0), (6, 1.05, .45)))
        for k in range(6): leaf(p, (r * cos(a), r * sin(a), 128 + h * rnd.random()), (cos(a) + rnd.gauss(0, .6), sin(a) + rnd.gauss(0, .6), rnd.uniform(-.4, .8)), rnd.uniform(15, 27), .4, rnd)
    for i in range(12):                                                                                     # ivy over the rim
        a = 2 * pi * i / 12 + rnd.uniform(-.2, .2)
        for q in range(rnd.randint(4, 10)): leaf(p, ((47 + q * .7) * cos(a), (47 + q * .7) * sin(a), 134 - q * 7), (cos(a) + rnd.gauss(0, .7), sin(a) + rnd.gauss(0, .7), -.6), rnd.uniform(9, 14), .15 + q * .05, rnd)
    return put(p, angle=35, flip=True)


def topiary():
    rnd = random.Random(9); p = Part("SM_Hv_Topiary", M); p.box((0, 0, 24), (84, 84, 48), "MarbleWall"); p.box((0, 0, 51), (92, 92, 6), "Gold"); p.tube((0, 0, 50), (0, 0, 110), 4.5, "Bark", 9)
    for i in range(3000):                                                                                   # a spiral cone of box tree
        t = rnd.random() ** 1.25; z = lerp(92, 330, t); R = lerp(48, 5, t); a = rnd.uniform(0, 6.283); groove = .5 + .5 * cos(a - t * 6.283 * 3.2); R *= lerp(.56, 1.0, groove ** .5); n = V3(cos(a), sin(a), .25)
        leaf(p, (R * cos(a), R * sin(a), z), n + V3(rnd.gauss(0, .5), rnd.gauss(0, .5), rnd.gauss(0, .5)), rnd.uniform(6, 10), .08 + .2 * t, rnd)
    return put(p, angle=35, flip=True)


def vines(name, seed, n=26, L=(120, 420), width=360):
    rnd = random.Random(seed); p = Part(name, M)
    for i in range(n):
        x, y, ln = rnd.uniform(-width / 2, width / 2), rnd.gauss(0, 22), rnd.uniform(*L); sx = rnd.uniform(-.05, .05)
        for q in range(int(ln / 9)):
            z = -q * 9; w = min(1, q * 9 / 420); c = (x + z * sx + 3 * sin(q * .5 + i), y + 3 * cos(q * .4 + i), z)
            for _ in range(2): leaf(p, c, (rnd.gauss(0, 1), rnd.gauss(0, 1), -.7), rnd.uniform(8, 16), w, rnd)
            if rnd.random() < .22: blossom(p, c, (rnd.gauss(0, 1), rnd.gauss(0, 1), -.3), rnd.uniform(5, 9), rnd.choice(("RoseWhite", "RoseWhite", "Lilac")), w, rnd)
    for i in range(240): leaf(p, (rnd.uniform(-width * .54, width * .54), rnd.gauss(0, 30), rnd.uniform(-30, 14)), (rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)), rnd.uniform(12, 24), .03, rnd)
    return put(p, angle=180)


def petals():
    rnd = random.Random(12); p = Part("SM_Hv_Petals", M)
    for i in range(420):
        r = abs(rnd.gauss(0, 1)) * 150; a = rnd.uniform(0, 6.283); c = V3(r * cos(a) * 1.5, r * sin(a), rnd.uniform(.4, 1.2)); b = rnd.uniform(0, 6.283); d, t = V3(cos(b), sin(b), rnd.uniform(-.1, .25)), V3(-sin(b), cos(b), rnd.uniform(-.15, .15)); s = rnd.uniform(3.2, 6); m = rnd.choice(("RoseWhite", "RosePink", "RosePink", "RoseGold")); q = rnd.random()
        p.face([p.vert(tuple(c + d * s * e + t * s * f + V3(0, 0, abs(f) * 1.2)), (0, g, q, 1)) for e, f, g in ((-1, 0, 0), (0, .62, .6), (1, 0, 1), (0, -.62, .6))], m)
    o = put(p, angle=180); facing_up(o); return o


def grass():
    """a 4 x 4 m tile of lawn: soft ground (repeats), blades in tufts, some clover and daisies"""
    rnd = random.Random(14); p = Part("SM_Hv_Grass", M); ground = lambda x, y: 34 + 7 * sin(2 * pi * x / 400) * cos(2 * pi * y / 400) + 4 * cos(4 * pi * x / 400 + 1) * cos(2 * pi * y / 400)
    v = [[p.vert((-201 + 402 * i / 10, -201 + 402 * j / 10, ground(-200 + 40 * i, -200 + 40 * j)), (0, 0, 0, 1)) for j in range(11)] for i in range(11)]
    for i in range(10):
        for j in range(10): p.face((v[i][j], v[i + 1][j], v[i + 1][j + 1], v[i][j + 1]), "Soil")
    for i in range(640):
        cx, cy = rnd.uniform(-200, 200), rnd.uniform(-200, 200); H = rnd.uniform(9, 19) + 5 * sin(2 * pi * cx / 400 + 1) * sin(2 * pi * cy / 400)
        for k in range(6):
            a = rnd.uniform(0, 6.283); x, y = cx + rnd.gauss(0, 5), cy + rnd.gauss(0, 5); h = H * rnd.uniform(.7, 1.2); d, t = V3(cos(a), sin(a), 0), V3(-sin(a), cos(a), 0) * rnd.uniform(.8, 1.4); b = rnd.random(); q = V3(x, y, ground(x, y) - 1)
            v = [p.vert(tuple(c), (w, g, b, 1)) for c, w, g in ((q - t, 0, .05), (q + t, 0, .05), (q + t * .7 + d * h * .22 + V3(0, 0, h * .6), .15, .5), (q - t * .7 + d * h * .22 + V3(0, 0, h * .6), .15, .5), (q + d * h * .6 + V3(0, 0, h), .35, 1))]; p.face(v[:4], "Leaf"); p.face((v[3], v[2], v[4]), "Leaf")
        if i % 7 == 0: blossom(p, (cx, cy, ground(cx, cy) + H * .8), (rnd.gauss(0, .3), rnd.gauss(0, .3), 1), rnd.uniform(2.4, 4), rnd.choice(("RoseWhite", "RoseWhite", "Lilac")), .25, rnd, ((7, 1, .25),))
    return put(p, angle=180)


def tree(name, seed, H, flower, share, weep=0):
    """a garden tree in blossom: limbs that fork, crowns of leaves and flowers round every tip; weep = curtains of flowers that hang from it"""
    rnd = random.Random(seed); p = Part(name, M); tips = []

    def limb(a, d, L, r, depth):
        pts = [a]
        for k in range(3): d = (d + V3(rnd.gauss(0, .13), rnd.gauss(0, .13), .04)).normalized(); pts.append(pts[-1] + d * L / 3)
        for k in range(3): p.tube(tuple(pts[k]), tuple(pts[k + 1]), r * (1 - .13 * k), "Bark", 10 if depth > 2 else 6, r * (1 - .13 * (k + 1)))
        if depth < 3: tips.append((pts[2], depth)); tips.append((pts[3], depth))
        if depth == 0: return
        a0 = rnd.uniform(0, 6.283); n = 3 if depth > 1 else 2; u, v, _ = frame(d)
        for i in range(n): b = a0 + 2 * pi * i / n + rnd.uniform(-.3, .3); e = rnd.uniform(.5, .85); limb(pts[-1], (d * cos(e) + (u * cos(b) + v * sin(b)) * sin(e) + V3(0, 0, .10)).normalized(), L * rnd.uniform(.66, .8), r * .6, depth - 1)
    limb(V3(0, 0, -20), V3(rnd.gauss(0, .06), rnd.gauss(0, .06), 1).normalized(), H * .36, H * .036, 4)
    for i in range(5): a = 2 * pi * i / 5 + rnd.random(); p.tube((4 * cos(a), 4 * sin(a), 30), (H * .09 * cos(a), H * .09 * sin(a), -14), H * .02, "Bark", 7, H * .006)
    for c, depth in tips:
        n = 19 if depth else 30
        for k in range(n):
            o = V3(rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(.15, .75)); q = c + o * H * .042; w = min(1, .12 + q.z / H * .16)
            if rnd.random() < share: blossom(p, q, o + V3(0, 0, .4), rnd.uniform(8, 13), flower if rnd.random() < .8 else "RoseWhite", w, rnd, ((5, 1, .4),))
            else: leaf(p, q, o + V3(0, 0, -.25), rnd.uniform(16, 27), w, rnd)
        if weep and rnd.random() < .42:
            L = rnd.uniform(.25, 1) * weep
            for q in range(int(L / 7)): blossom(p, c + V3(rnd.gauss(0, 2.4), rnd.gauss(0, 2.4), -q * 7), (rnd.gauss(0, 1), rnd.gauss(0, 1), .2), 7.5 * (1 - .55 * q * 7 / L), "Lilac", min(1, .15 + q * 7 / 260), rnd, ((4, 1, .4),))
    return put(p, angle=60)



# --------------------------------------------------------------------------------------------------------------------------------- far away
def dome(p, x, y, z, r, h, n=28):
    lathe(p, [(r * 1.06, 0), (r * 1.06, h * .06), (r, h * .08), (r * cos(.4), h * .08 + h * .62 * sin(.4)), (r * cos(.8), h * .08 + h * .62 * sin(.8)), (r * cos(1.2), h * .08 + h * .62 * sin(1.2)), (r * .1, h * .7), (r * .07, h * .8), (.5, h)], "Gold", n, (x, y, z), pick=lambda i: "Marble" if i < 2 else "Gold")


def colonnade(p, x, y, z, r, h, k, col=26):
    for i in range(k): a = 2 * pi * i / k; p.tube((x + r * cos(a), y + r * sin(a), z), (x + r * cos(a), y + r * sin(a), z + h), col, "Marble", 10, col * .85)


def isle(name, seed, R=2600):
    """a round marble terrace in the clouds: colonnade, domed temple, trees on the rim, waterfalls into the cloud"""
    rnd = random.Random(seed); p = Part(name, M)
    lathe(p, [(R * .10, -R * 1.5), (R * .22, -R * .9), (R * .42, -R * .45), (R * .75, -R * .16), (R * .97, -R * .06), (R, -R * .05), (R, 0), (R * .985, 0), (R * .98, -20), (.5, -20)], "MarbleWall", 56, pick=lambda i: "Gold" if i in (4, 5) else "MarbleWall")
    r = R * .40; H = R * .36; lathe(p, [(r * 1.35, -20), (r * 1.35, 40), (r * 1.25, 40), (r * 1.25, 80), (r * 1.15, 80), (r * 1.15, 120), (.5, 120)], "Marble", 48); colonnade(p, 0, 0, 120, r, H, 18, R * .022); lathe(p, [(r * .72, 120), (r * .72, 120 + H)], "MarbleWall", 40)
    lathe(p, [(r * 1.1, 120 + H), (r * 1.1, 120 + H * 1.12), (r * 1.02, 120 + H * 1.16), (r * .9, 120 + H * 1.16), (.5, 120 + H * 1.16)], "Marble", 48, pick=lambda i: "Gold" if i == 1 else "Marble"); dome(p, 0, 0, 120 + H * 1.16, r * .86, r * 1.5)
    for i in range(6):
        a = 2 * pi * i / 6 + .3; x, y = R * .74 * cos(a), R * .74 * sin(a); q = R * rnd.uniform(.075, .11); h = R * rnd.uniform(.3, .75); lathe(p, [(q, -20), (q * .92, h), (q * 1.2, h + q * .2), (q * 1.2, h + q * .4), (q, h + q * .4)], "Marble", 20, (x, y, 0)); dome(p, x, y, h + q * .4, q, q * 3.4, 18)
    for i in range(60):
        a = rnd.uniform(0, 6.283); q = R * rnd.uniform(.84, .95); c = V3(q * cos(a), q * sin(a), R * .05); s = R * rnd.uniform(.03, .055)
        for k in range(46): d = V3(rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(.1, .9)).normalized(); leaf(p, c + d * s * .8 + V3(0, 0, 0), d + V3(0, 0, .3), s * .8, 0, rnd)
    for i in range(5):
        a = 2 * pi * i / 5 + rnd.uniform(-.2, .2); w = rnd.uniform(.05, .11)
        rows = [[p.vert((q * cos(a + e * w), q * sin(a + e * w), z), (0, t, .5 + .5 * e, 1)) for e in (-1, -.33, .33, 1)] for t, q, z in [(k / 12, R * (1.005 + .10 * (k / 12) ** .6), -R * 1.25 * (k / 12) ** 1.7) for k in range(13)]]
        for A, B in zip(rows, rows[1:]): [p.face((A[k], A[k + 1], B[k + 1], B[k]), "Water") for k in range(3)]
    return put(p, angle=40, flip=True)


# --------------------------------------------------------------------------------------------------------------- cards moved by their material
def cards(name, n, shape, mat, seed=1):
    """shape = [(x, y, z, u, v)] quads of one card; all n cards sit in the origin, 1 cm large"""
    rnd = random.Random(seed); bm = bmesh.new(); col = bm.verts.layers.float_color.new("Col"); uv = bm.loops.layers.uv.new("UVMap")
    for i in range(n):
        c = tuple(rnd.random() for _ in range(4))
        for q in shape:
            vs = []
            for x, y, z, u, v in q: a = bm.verts.new(U(x, y, z)); a[col] = c; vs.append(a)
            for l, (_, _, _, u, v) in zip(bm.faces.new(vs).loops, q): l[uv].uv = (u, v)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); m.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat)); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); OBJ[name] = o; return o


SQUARE = [[(-1, 0, -1, 0, 0), (1, 0, -1, 1, 0), (1, 0, 1, 1, 1), (-1, 0, 1, 0, 1)]]
WINGS = [[(-1, s * .02, 0, 0, .5), (1, s * .02, 0, 1, .5), (1, s * 1, 0, 1, .5 + s * .5), (-1, s * 1, 0, 0, .5 + s * .5)] for s in (-1, 1)]                     # u along the body, v across, 0.5 = body
fountain(); arch(); bed("SM_Hv_Bed_Rose", 21); bed("SM_Hv_Bed_Lily", 22, kind="lily"); bed("SM_Hv_Bed_Lilac", 23, kind="lilac"); urn(); topiary(); vines("SM_Hv_Vines_A", 31); vines("SM_Hv_Vines_B", 32, 18, (60, 240), 260); petals(); grass(); tree("SM_Hv_Tree_White", 61, 620, "RoseWhite", .45); tree("SM_Hv_Tree_Pink", 62, 560, "RosePink", .62); tree("SM_Hv_Tree_Lilac", 63, 600, "Lilac", .30, 170); isle("SM_Hv_Isle_A", 41); isle("SM_Hv_Isle_B", 47, 1700)
cards("SM_Hv_Butterflies", 18, WINGS, "Butterfly", 51); cards("SM_Hv_Doves", 11, WINGS, "Dove", 52); cards("SM_Hv_Leaves", 260, SQUARE, "Drift", 53); cards("SM_Hv_Puffs", 90, SQUARE, "Puff", 54)
b = Part("SM_Hv_Shaft", ["Shaft"])                                                                          # one ray of light: 1 x 1 x 1 m, two crossed sheets each way
for i in range(5): y = -40 + i * 20; b.face([b.vert((x, y, z), (i / 5, 0, 0, 1)) for x, z in ((-50, -100), (50, -100), (50, 0), (-50, 0))], "Shaft")
o = b.done(uv=0, flip=False); u = o.data.uv_layers.new(name="UVMap")
for f in o.data.polygons:
    for l, q in zip(f.loop_indices, ((0, 1), (1, 1), (1, 0), (0, 0))): u.data[l].uv = q
OBJ[o.name] = o
if args[0] != "-":
    for o in OBJ.values(): export(o, args[0])
if len(args) > 1:
    C = dict(Marble=(.8, .78, .74), MarbleWall=(.7, .67, .62), Gold=(.83, .52, .17), Leaf=(.10, .26, .06), RoseWhite=(.9, .87, .8), RosePink=(.86, .42, .46), RoseGold=(.95, .68, .28), Lilac=(.45, .33, .75), Water=(.45, .7, .8), Soil=(.05, .03, .02), Bark=(.13, .085, .05), Warm=(1, .8, .5))
    P = [(OBJ["SM_Hv_Fountain"], 0, 0, 0, 0), (OBJ["SM_Hv_RoseArch"], -500, 0, 0, 0), (OBJ["SM_Hv_Bed_Rose"], -260, 420, 0, 0), (OBJ["SM_Hv_Bed_Lily"], 60, 420, 0, 0), (OBJ["SM_Hv_Bed_Lilac"], 380, 400, 0, 0), (OBJ["SM_Hv_Urn"], -330, -250, 0, 0), (OBJ["SM_Hv_Topiary"], 330, -300, 0, 0), (OBJ["SM_Hv_Vines_A"], 520, 200, 420, 60), (OBJ["SM_Hv_Petals"], -330, 40, 1, 0), (OBJ["SM_Hv_Isle_A"], 9000, 1500, -1500, 0), (OBJ["SM_Hv_Tree_White"], 900, -700, 0, 0), (OBJ["SM_Hv_Tree_Pink"], 900, 0, 0, 0), (OBJ["SM_Hv_Tree_Lilac"], 900, 700, 0, 0), (OBJ["SM_Hv_Grass"], 0, 900, 0, 0)]
    view(P, args[1], (-1150, -520, 230), (100, 60, 130), (1600, 900), 26)
    for m in bpy.data.materials:
        if m.name in C: b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*C[m.name], 1); b.inputs["Metallic"].default_value = 1.0 if m.name == "Gold" else 0; b.inputs["Roughness"].default_value = .3 if m.name in ("Gold", "Marble", "Water") else .8
    bpy.data.lights["s"].angle = .02; view(P, args[1], (-1150, -520, 230), (100, 60, 130), (1600, 900), 26); view(P, args[1].replace(".png", "_b.png"), (-150, 900, 150), (50, 300, 60), (1600, 900), 30); view(P, args[1].replace(".png", "_c.png"), (-500, 0, 260), (900, 0, 300), (1600, 900), 24); view(P, args[1].replace(".png", "_d.png"), (-150, 1150, 150), (0, 900, 40), (1600, 900), 24)
