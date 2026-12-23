# GDD §21.8 · what the bosses fight with (own models): the gantry crane over Malik's pier with trolley and container frame, his chain, Frost's ice,
# the arc hammer of Kastor, the arc cannon of Polluks, the Wolf's knife.
# blender -b --factory-startup --python build_boss_props.py -- <out folder or -> <png prefix or -> <part> [part ...]
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hs_lib import *
ARGS = sys.argv[sys.argv.index("--") + 1:]; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
ALL = ["Shell", "Panel", "Steel", "Dark", "Rubber", "Accent", "Glow", "Brass", "Mark"]


def beam(k, a, b, w, h, mat, web=True):
    """an I-beam from a to b (level or upright)"""
    a, b = Vector(a), Vector(b); d = (b - a); n = d.length; m = (a + b) / 2; u = d.normalized(); ax = max(range(3), key=lambda i: abs(u[i]))
    def bx(c, l, s, t):
        size = [0, 0, 0]; o = [(ax + 1) % 3, (ax + 2) % 3]
        if ax != 2: o = [1 - ax, 2]
        size[ax] = l; size[o[0]] = s; size[o[1]] = t; p = list(m); p[o[0]] += c[0]; p[o[1]] += c[1]; k.box(p, size, mat, 0)
    bx((0, h / 2 - 2), n, w, 4); bx((0, -h / 2 + 2), n, w, 4)
    if web: bx((0, 0), n, 5, h - 8)


def rails():
    """two runways on trestle legs, x along the pier; origin on the floor, rail head at z 1500"""
    k = Kit("SM_Crane_Rails", ALL, 1.2, 5); H, S, L = 1500, 1345, 1450   # the pier of Chapter 1 is 28 m wide
    for s in (-1, 1):
        y = s * S; beam(k, (-L, y, H - 60), (L, y, H - 60), 46, 92, "Accent"); k.box((0, y, H - 7), (2 * L, 9, 14), "Steel", 1)
        k.box((-L - 6, y, H + 14), (16, 40, 46), "Dark", 3); k.box((L + 6, y, H + 14), (16, 40, 46), "Dark", 3)
        for x in (-L + 60, -600, 600, L - 60):
            for d in (-1, 1): k.sweep([(x + d * 14, y, H - 108), (x + d * 120, y, 24)], 15, "Accent", 10)
            k.box((x, y, H - 112), (92, 60, 22), "Accent", 4)
            for z in (330, 720, 1090):
                w = 14 + 106 * (H - 108 - z) / (H - 132); k.cyl((x - w, y, z), (x + w, y, z), 7, "Steel", 8)
            for (z0, z1) in ((40, 330), (330, 720), (720, 1090)):
                w0, w1 = (14 + 106 * (H - 108 - z) / (H - 132) for z in (z0, z1)); k.cyl((x - w0, y, z0), (x + w1, y, z1), 5, "Steel", 8)
            for d in (-1, 1):
                k.box((x + d * 120, y, 12), (74, 64, 24), "Dark", 4)
                for e in (-1, 1): k.bolt((x + d * 120 + e * 26, y + 22, 24), Z, 4, 5); k.bolt((x + d * 120 + e * 26, y - 22, 24), Z, 4, 5)
        for x in range(-1250, 1251, 500): k.box((x, y + s * 24, H - 60), (10, 3, 80), "Steel", 0)
        k.box((-600, y - s * 25, H - 60), (420, 2, 52), "Mark", 0)
    return k.done(ao=60, rays=10)


def bridge():
    """box girder pair across the pier (y), end carriages on the rails, walkway, cabin; origin at rail height in the middle"""
    k = Kit("SM_Crane_Bridge", ALL, 1.0, 6); S = 1345
    for x in (-88, 88):
        k.box((x, 0, 62), (34, 2 * S - 60, 96), "Accent", 3); k.box((x, 0, 114), (8, 2 * S - 90, 9), "Steel", 1)
        for i in range(-12, 13):
            k.box((x + (19 if x > 0 else -19), i * 100, 62), (4, 8, 88), "Accent", 0)
    for s in (-1, 1):
        k.box((0, s * S, 46), (300, 40, 56), "Dark", 6)
        for x in (-118, 118): k.cyl((x, s * S - 12, 21), (x, s * S + 12, 21), 22, "Steel", 24); k.ring((x, s * S + s * 13, 21), Y, 6, 13, 4, "Brass", 18)
        k.box((0, s * S, 82), (110, 46, 26), "Panel", 5)
        k.box((-122, s * S, 90), (18, 18, 12), "Glow", 3)
    # walkway with railing
    k.box((132, 0, 20), (52, 2 * S - 130, 4), "Steel", 0)
    for i in range(-8, 9): k.cyl((156, i * 150, 22), (156, i * 150, 122), 2.4, "Steel", 8)
    for z in (72, 122): k.cyl((156, -1200, z), (156, 1200, z), 2.4, "Steel", 8)
    for i in range(-12, 13): k.box((0, i * 98, 18), (150, 7, 7), "Dark", 0) if i % 3 == 0 else None
    k.box((-88, 0, 14), (36, 520, 2), "Mark", 0)
    # cabin
    with k.at((-60, -1000, -96)):
        k.box((0, 0, 0), (170, 190, 176), "Panel", 14); k.box((-10, 0, 20), (158, 168, 88), "Lens" if "Lens" in k.mats else "Dark", 8); k.box((0, 0, 92), (180, 200, 12), "Dark", 5); k.box((0, 0, -92), (150, 170, 12), "Dark", 4)
        for a in (-1, 1): k.box((-84, a * 60, 70), (8, 22, 14), "Glow", 2)
    return k.done(ao=40, rays=10)


def trolley():
    k = Kit("SM_Crane_Trolley", ALL, .8, 7)
    k.box((0, 0, 134), (230, 190, 20), "Dark", 4)
    for x in (-88, 88):
        for y in (-70, 70): k.cyl((x - 9, y, 126), (x + 9, y, 126), 14, "Steel", 20)
    k.cyl((-54, 0, 170), (54, 0, 170), 32, "Steel", 28); [k.ring((x, 0, 170), X, 30, 42, 6, "Accent", 28) for x in (-54, 54)]
    for i in range(12): k.ring((-46 + i * 8.4, 0, 170), X, 31, 34.5, 5.4, "Dark", 24, bevel=0)
    k.box((84, 0, 172), (46, 60, 56), "Panel", 7); k.cyl((84, 34, 172), (84, 78, 172), 21, "Shell", 20); [k.ring((84, 40 + 8 * i, 172), Y, 20, 24, 3, "Shell", 20) for i in range(5)]
    k.box((-92, 0, 164), (34, 86, 40), "Panel", 5); k.box((-92, 44, 164), (20, 2, 20), "Glow", 1)
    # hook block under the bridge, floodlights around it
    k.box((0, 0, 6), (90, 60, 24), "Accent", 5); [k.cyl((x, -26, -4), (x, 26, -4), 17, "Steel", 20) for x in (-28, 28)]
    for x in (-1, 1):
        for y in (-1, 1):
            k.cyl((x * 26, y * 14, 10), (x * 26, y * 14, 142), 1.3, "Steel", 8)
            with k.at((x * 50, y * 78, 0), (0, 0, 0)): k.box((0, 0, 48), (12, 12, 160), "Dark", 2); k.box((0, 0, -30), (38, 30, 20), "Shell", 4); k.box((0, 0, -41), (32, 24, 3), "Glow", 1)
    return k.done(ao=30, rays=12)


def spreader():
    """frame on the corners of a 20 ft container (605 x 244), origin at the container's roof"""
    k = Kit("SM_Crane_Spreader", ALL, .8, 8)
    for y in (-100, 100): beam(k, (-296, y, 26), (296, y, 26), 16, 26, "Accent")
    for x in (-290, 290): k.box((x, 0, 24), (24, 240, 26), "Accent", 4)
    for x in (-110, 110): k.box((x, 0, 26), (18, 190, 20), "Dark", 3)
    k.box((0, 0, 40), (120, 96, 40), "Panel", 7); k.box((0, 49, 42), (60, 2, 14), "Glow", 1)
    for x in (-290, 290):
        for y in (-114, 114): k.box((x, y, 8), (24, 22, 22), "Steel", 4); k.box((x, y, -4), (9, 9, 14), "Dark", 2)
        k.box((x * 1.045, 0, 24), (2, 150, 18), "Mark", 0)
    return k.done(ao=16, rays=12)


def link():
    """one link, 11 cm pitch, lies along x"""
    k = Kit("SM_Chain_Link", ALL, .1, 9); r, a = 1.05, 5.6; p = [(-a, 0, 0)] + [(x, y, 0) for x, y in arc((-a, 0), 3.0, 180, 90, 5)] + [(x, y, 0) for x, y in arc((a, 0), 3.0, 90, -90, 10)] + [(x, y, 0) for x, y in arc((-a, 0), 3.0, 270, 180, 5)]
    k.sweep([(x, y, z) for x, y, z in p[1:]], r, "Steel", 8, steps=1); return k.done(ao=1.5, rays=10)


def hook():
    """Malik's cargo hook: eye and swivel at the origin, the J along +x, 46 cm, sharpened point"""
    k = Kit("SM_Chain_Hook", ALL, .16, 12); k.ring((0, 0, 0), Y, 2.6, 4.6, 2.2, "Steel", 24)
    k.cyl((4, 0, 0), (7, 0, 0), 2.6, "Dark", 20); k.cyl((7, 0, 0), (12, 0, 0), 3.7, "Accent", 24); k.ring((9.5, 0, 0), X, 3.6, 4.2, 1.2, "Steel", 24); k.cyl((12, 0, 0), (14, 0, 0), 2.9, "Steel", 20)
    # shank, bowl, point: (x, z, half width in the plane, half thickness)
    c, q = (31.0, 0.0), 11.0; path = [(13.5, 2.0, 2.0, 1.9), (17, 3.6, 2.3, 2.1)]
    for i in range(15):
        a = math.radians(140 - i * 19.0); s = i / 14; path.append((c[0] + q * math.cos(a), c[1] + q * math.sin(a), 2.5 + 1.3 * math.sin(min(1, s * 1.5) * math.pi) - 1.9 * max(0, s - .62) / .38, 2.2 + .7 * math.sin(min(1, s * 1.4) * math.pi) - 1.7 * max(0, s - .62) / .38))
    path.append((c[0] - 9.9, c[1] - 5.2, .12, .12)); rings = []
    for i, (x, z, w, h) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]; d = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized(); n = Vector((-d.z, 0, d.x))
        rings.append([tuple(Vector((x, 0, z)) + n * (w * math.cos(TAU * j / 14)) + Vector((0, 1, 0)) * (h * math.sin(TAU * j / 14))) for j in range(14)])
    k.rings(rings, "Steel")
    # pin of the safety latch, the latch itself broke off long ago
    k.cyl((17.6, -2.9, 3.2), (17.6, 2.9, 3.2), 1.0, "Brass", 14)
    return k.done(ao=3, rays=14)


def ice(name, seed):
    """a crystal of ice: six-sided columns with cut tips around a big one; foot at the origin, 100 cm"""
    k = Kit("SM_Ice_Crystal_" + name, ["Ice"], .5, seed); R = random.Random(seed)
    def col(foot, tip, r, n=6):
        f, t = Vector(foot), Vector(tip); d = (t - f); u = d.normalized(); s = u.cross(Vector((0.3, 1, 0.1))).normalized(); v = u.cross(s); L = d.length; sh = R.uniform(.62, .8); off = (s * R.uniform(-.55, .55) + v * R.uniform(-.55, .55)) * r
        rings = []
        for q, w, o in ((0, 1.06, 0), (sh * .5, 1.0, 0), (sh, .86, 0), (1, .05, 1)):
            c = f + d * q + off * o; rings.append([tuple(c + (s * math.cos(TAU * i / n + .2) + v * math.sin(TAU * i / n + .2)) * r * w * (R.uniform(.9, 1.1) if q else 1) + u * (R.uniform(-.05, .05) * L if .2 < q < 1 else 0)) for i in range(n)])
        k.rings(rings, "Ice")
    col((0, 0, -8), (R.uniform(-8, 8), R.uniform(-8, 8), 100), 17)
    for i in range(6 + seed % 3):
        a = TAU * (i + R.uniform(-.3, .3)) / (6 + seed % 3); h = R.uniform(26, 68); w = R.uniform(.35, .75); col((math.cos(a) * 10, math.sin(a) * 10, -8), (math.cos(a) * (12 + h * w), math.sin(a) * (12 + h * w), h), R.uniform(6, 11.5), R.choice((5, 6)))
    return k.done(ao=22, rays=16, smooth=20)


def hammer():
    """Kastor: grip in the middle of the hand (origin), haft along x, head at +x"""
    k = Kit("SM_Twin_Hammer", ALL, .12, 21)
    k.cyl((-34, 0, 0), (66, 0, 0), 2.1, "Dark", 16); [k.ring((x, 0, 0), X, 1.9, 2.7, 1.6, "Rubber", 16) for x in range(-14, 15, 2)]; k.lathe([(-40, 1.6), (-39, 3.2), (-35, 3.6), (-33, 2.4)], "Steel", (0, 0, 0), X, 16)
    k.lathe([(40, 2.3), (42, 3.8), (52, 3.8), (55, 2.6)], "Brass", (0, 0, 0), X, 16); [k.ring((43.5 + i * 2.4, 0, 0), X, 3.6, 4.4, 1.1, "Glow", 20, bevel=0) for i in range(4)]
    # the head: a drum across the haft with a coil between two striking faces
    with k.at((72, 0, 0)):
        k.box((0, 0, 0), (17, 17, 17), "Panel", 3); k.cyl((0, -9, 0), (0, 9, 0), 10.2, "Shell", 8)
        for s in (-1, 1):
            k.lathe([(9, 7.2), (10, 8.4), (20, 8.4), (22, 10.8), (31, 11.6), (33, 10.8)], "Shell", (0, 0, 0), (0, 0, s), 8)
            for i in range(4): k.ring((0, 0, s * (11.2 + i * 2.3)), Z, 8.2, 9.3, 1.1, "Glow" if i % 2 else "Brass", 24, bevel=0)
            k.lathe([(32.5, 9.4), (34.5, 8.6)], "Steel", (0, 0, 0), (0, 0, s), 8); [k.box((math.cos(TAU * i / 8 + .39) * 6.6, math.sin(TAU * i / 8 + .39) * 6.6, s * 35), (2.2, 2.2, 2.4), "Steel", .4) for i in range(8)]
            [k.bolt((0, y * 8.6, s * 5), (0, y, 0), .7) for y in (-1, 1)]
        k.box((9.4, 0, 0), (3, 9, 9), "Accent", .8); k.box((11, 0, 0), (1.2, 5, 5), "Glow", .3); k.lathe([(9, 5), (14, 3.2), (24, .3)], "Steel", (0, 0, 0), X, 6)
    return k.done(ao=5, rays=16)


def cannon():
    """Polluks: grip in the hand (origin), barrel along x"""
    k = Kit("SM_Twin_Cannon", ALL, .12, 22)
    k.box((-1, 0, -1), (5, 3.6, 12), "Rubber", 1.2); k.box((8, 0, 9.5), (52, 11, 12), "Shell", 2.6); k.box((-22, 0, 8.6), (16, 9, 9), "Panel", 2); k.box((8, 0, 16.6), (40, 5, 3), "Dark", .8)
    k.box((9, 0, -5.5), (3, 1.4, 6), "Steel", .4); k.box((4.5, 0, -8), (11, 1.6, 1.4), "Steel", .4)
    # three rails with coils around an open bore
    for i in range(3):
        a = TAU * i / 3 + math.pi / 2; c, s = math.cos(a), math.sin(a)
        with k.at((0, c * 6.4, 9.5 + s * 6.4), (math.degrees(a) - 90, 0, 0)): k.box((62, 0, 0), (62, 4.4, 3.0), "Panel", .9); k.box((88, 0, -.6), (14, 3.2, 2.6), "Steel", .8); k.box((60, 0, 1.7), (44, 1.2, .6), "Glow", .1)
    for i in range(7): k.ring((38 + i * 7.6, 0, 9.5), X, 4.2, 5.6, 2.4, "Brass" if i % 2 else "Dark", 24); 
    k.cyl((32, 0, 9.5), (90, 0, 9.5), 1.7, "Glow", 14); k.ring((94, 0, 9.5), X, 4.8, 8.8, 4, "Shell", 12)
    for s in (-1, 1): k.lathe([(-4, 2.6), (-3, 3.4), (15, 3.4), (16, 2.6)], "Brass", (0, s * 8, 10.5), X, 16); k.cyl((3, s * 8, 10.5), (9, s * 8, 10.5), 3.5, "Glow", 16)
    k.box((24, 0, -1.5), (10, 5, 11), "Accent", 1.6); k.sweep([(-26, 3, 12), (-20, 9, 18), (-6, 9, 18), (0, 6, 15)], .9, "Rubber", 8); k.sweep([(-26, -3, 12), (-20, -9, 18), (-6, -9, 18), (0, -6, 15)], .9, "Rubber", 8)
    k.box((-32, 0, 7.4), (5, 7, 14), "Rubber", 1.6)
    return k.done(ao=4, rays=16)


def knife():
    """the Wolf: a long fighting knife, grip in the hand (origin), blade along +x"""
    k = Kit("SM_Wolf_Knife", ALL, .05, 23)
    k.prism(rnd([(-7, -1.5), (5.4, -1.7), (6.2, 1.4), (-7, 1.7)], .5), -1.1, 1.1, "Rubber", .35, plane="xz"); [k.box((x, 0, -.1), (.5, 2.5, 3.0), "Dark", .1) for x in (-5, -3, -1, 1, 3)]
    k.box((6.6, 0, -.1), (1.1, 2.6, 6.4), "Steel", .35); k.box((-7.8, 0, 0), (1.7, 2.3, 3.4), "Steel", .4); k.box((-9, 0, 0), (1.2, .9, 1.2), "Brass", .2)
    blade = [(7, -1.7), (24, -1.9), (30.5, .4), (33.5, 2.5), (22, 1.9), (17, 1.7), (7, 1.7)]
    k.prism(blade, -.24, .24, "Steel", .16, plane="xz"); k.prism([(7.4, -1.1), (22, -1.1), (25, .2), (22, .6), (7.4, .6)], -.3, .3, "Dark", .1, plane="xz"); k.prism([(8.4, -.32), (23, -.32), (23.6, 0), (8.4, 0)], -.34, .34, "Glow", 0, plane="xz")
    [k.box((9 + i * 1.3, 0, 1.75), (.55, .5, .7), "Dark", 0) for i in range(6)]
    return k.done(ao=1.2, rays=16)


PARTS = dict(rails=rails, bridge=bridge, trolley=trolley, spreader=spreader, link=link, hook=hook, hammer=hammer, cannon=cannon, knife=knife, **{"ice" + c: (lambda c=c, i=i: ice(c.upper(), 31 + i)) for i, c in enumerate("abc")})
VIEW = dict(rails=((3600, -3900, 1500), (0, 0, 600), 30), bridge=((1500, -2100, 900), (0, -200, 0), 30), trolley=((420, -520, 380), (0, 0, 90), 40), spreader=((620, -760, 480), (0, 0, 10), 40), hook=((34, -62, 26), (20, 0, 0), 45), link=((14, -22, 16), (0, 0, 0), 50), hammer=((60, -150, 70), (28, 0, 0), 45),
            cannon=((90, -130, 70), (35, 0, 6), 45), knife=((26, -46, 16), (12, 0, 0), 45), icea=((130, -190, 110), (0, 0, 42), 45), iceb=((130, -190, 110), (0, 0, 42), 45), icec=((130, -190, 110), (0, 0, 42), 45))
for part in ARGS[2:] or PARTS:
    reset(); o = PARTS[part]()
    if ARGS[0] != "-": export(o, ARGS[0])
    if ARGS[1] != "-": shoot("%s_%s.png" % (ARGS[1], part), [VIEW[part]], (800, 520), 16)
