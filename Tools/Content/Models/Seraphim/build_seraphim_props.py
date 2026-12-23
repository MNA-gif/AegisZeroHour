# GDD §21.10 (Karahan 23.12.2026) · what belongs to SERAPHIM and moves by itself: halo, skirt plates, the sword (hilt + blade of light), one feather of the energy
# wings, his throne, the ring in the floor, the curtains and petals of the hall.
# blender -b --factory-startup --python build_seraphim_props.py -- <out folder or -> [png] [names]
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Kaelen"))
from suit_lib import *

ARGS = sys.argv[sys.argv.index("--") + 1:]; OUT = ARGS[0]; PNG = ARGS[1] if len(ARGS) > 1 else ""; ONLY = ARGS[2].split(",") if len(ARGS) > 2 else None
GOLD = (.92, .62, .22); reset()
LOOK["Shell"] = ((.74, .72, .68), .05, .24, GOLD, 0); LOOK["Panel"] = ((.60, .59, .58), .15, .30, GOLD, 0); LOOK["Brass"] = ((.80, .47, .13), 1.0, .22, (1, .80, .45), 0); LOOK["Steel"] = ((.55, .55, .57), 1.0, .22, (.9, .9, .92), 0)
LOOK["Dark"] = ((.10, .075, .035), 1.0, .34, (.7, .48, .2), 0); LOOK["Rubber"] = ((.16, .015, .02), 0, .6, (.3, .05, .05), 0); LOOK["Glow"] = ((.10, .45, 1.0), 0, .4, (.1, .45, 1), 10)
M = ["Shell", "Panel", "Steel", "Dark", "Rubber", "Brass", "Glow"]; want = lambda n: ONLY is None or n in ONLY
VIEW = {}


def finish(k, eye, look, lens=50, ao=2.5, seg=2):
    o = k.done(ao=ao, rays=16, segments=seg)
    if OUT != "-": export(o, OUT)
    if PNG:
        for x in bpy.data.objects: x.hide_render = x is not o and x.type == "MESH"
        shoot(PNG.replace(".png", "_%s.png" % k.name), [(eye, look, lens)], (900, 900), 20, .5)


def sheet(name, fn, nu, nv, close=False):
    """a thin surface with clean UVs: fn(u, v) -> (x, y, z); u along x"""
    bm = bmesh.new(); V = [[bm.verts.new(U(fn(i / nu, j / nv))) for j in range(nv + 1)] for i in range(nu + 1)]; uv = bm.loops.layers.uv.new("UVMap"); col = bm.loops.layers.float_color.new("Col")
    for i in range(nu):
        for j in range(nv):
            q = bm.faces.new([V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]]); q.smooth = True
            for l, (a, b) in zip(q.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / nu, 1 - b / nv); l[col] = (a / nu, b / nv, 0, 1)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); m.materials.append(material("Glow"))
    if OUT != "-": export(o, OUT)
    return o


def blade_ray(k, D_, n, r0, r1, w, th, mat="Brass", bevel=.06, wm=.45, C=Vector((0, 0, 0))):
    """a pointed ray from the centre: D_ direction, n flat normal"""
    s = D_.cross(n).normalized(); k.rings([[tuple(C + D_ * q + s * w * wq * a + n * th * b * (.4 + .6 * min(1, wq * 1.5))) for a, b in ((-1, 0), (0, 1), (1, 0), (0, -1))] for q, wq in ((r0, .55), (r0 + (r1 - r0) * wm, 1.0), (r1, .05))], mat, bevel)


# ---------------------------------------------------------------- halo: axis x (towards the front), centre at the origin
if want("SM_Seraphim_Halo"):
    k = Kit("SM_Seraphim_Halo", M, .08, 1); X = Vector((1, 0, 0))
    k.lathe([(-.55, 17.4), (0, 16.8), (.55, 17.4), (.75, 18.4), (.35, 19.2), (-.35, 19.2), (-.75, 18.4), (-.55, 17.4)], "Brass", d=(1, 0, 0), n=72); k.lathe([(-.3, 15.2), (.3, 15.2), (.3, 15.75), (-.3, 15.75), (-.3, 15.2)], "Glow", d=(1, 0, 0), n=72, bevel=0)
    for i in range(12): a = TAU * i / 12; k.box((0, 16.3 * math.sin(a), 16.3 * math.cos(a)), (.5, .7, .7), "Brass", .1)
    for i in range(36):
        a = TAU * i / 36
        if abs(math.sin(a / 2)) > .93: continue          # open below, where the neck is
        q = i % 3; blade_ray(k, Vector((0, math.sin(a), math.cos(a))), X, 18.9, (30.5 if i % 6 == 0 else 27.0) if q == 0 else 23.4 if q == 1 else 24.6, .95 if q == 0 else .6, .45, "Brass", .05, .4)
    finish(k, (60, 34, 14), (0, 0, 0), 38)

# ---------------------------------------------------------------- skirt plates: hinge at the origin, hanging along -z, front = +x
def skirt(name, h, w0, w1, tip, seed, gem=False):
    k = Kit(name, M, .12, seed); cur = lambda y, w: -.030 * y * y; n = 12; R = []
    def outline(z):          # half width at depth z
        q = z / h
        if tip and q > .52: t = (q - .52) / .48; return (w0 + (w1 - w0) * .52) * (1 - t ** 1.7) + .25
        return w0 + (w1 - w0) * q
    for j in range(15):
        z = h * j / 14; w = outline(z); swell = 1.1 * math.sin(math.pi * min(1, z / h) ** .8); rib = lambda y: .8 * max(0, 1 - abs(y) / 1.6)
        R.append([(cur(y, w) + swell + rib(y), y, -z) for y in [w * (-1 + 2 * i / n) for i in range(n + 1)]] + [(cur(y, w) + swell - 1.0, y, -z) for y in [w * (1 - 2 * i / n) for i in range(n + 1)]])
    k.rings(R, "Shell", .1)
    rimp = [(cur(outline(z), 0) + 1.1 * math.sin(math.pi * min(1, z / h) ** .8) - .4, s * outline(z), -z) for s, zs in ((-1, [h * i / 12 for i in range(13)]), (1, [h * (12 - i) / 12 for i in range(13)])) for z in zs]; k.sweep(rimp + [rimp[0]], .5, "Brass", 8, steps=2)
    for s in (-1, 1): k.sweep([(1.2 + 1.1 * math.sin(math.pi * q) - .03 * (y * y), s * y, -h * q) for y, q in ((w0 * .75, .10), (w0 * .62, .35), (w0 * .34, .62), (.8, .86 if tip else .92))], .26, "Brass", 6, steps=4)
    k.cyl((-.3, -w0 * .86, .2), (-.3, w0 * .86, .2), .9, "Brass", 16)
    if gem: k.prism([(3.0 * math.sin(TAU * i / 8) * (1 if i % 2 == 0 else .5), -h * .34 + 4.0 * math.cos(TAU * i / 8) * (1 if i % 2 == 0 else .5)) for i in range(8)], 1.4, 2.9, "Brass", .25); k.ball((2.9, 0, -h * .34), .9, "Glow", 16, (.6, 1, 1))
    finish(k, (70, 40, -h * .3), (0, 0, -h * .5), 42)
if want("SM_Seraphim_SkirtA"): skirt("SM_Seraphim_SkirtA", 24, 6.6, 7.4, False, 2, True)
if want("SM_Seraphim_SkirtB"): skirt("SM_Seraphim_SkirtB", 34, 7.2, 7.6, True, 3)

# ---------------------------------------------------------------- the sword, real cm: +x to the point, origin in the middle of the grip, +z = edge
if want("SM_Seraphim_Hilt"):
    k = Kit("SM_Seraphim_Hilt", M, .12, 4)
    P = [(-19 + 38 * i / 12, 1.75 + .30 * math.sin(math.pi * i / 12)) for i in range(13)]; k.lathe([(-19.2, 0)] + P + [(19.2, 0)], "Rubber", d=(1, 0, 0), n=20, bevel=0)
    for i in range(13): x = -17.6 + i * 2.95; k.lathe([(-.35, 1.7), (0, 2.38), (.35, 1.7), (-.35, 1.7)], "Brass", (x, 0, 0), (1, .0, .32), 20, bevel=0)
    # pommel: a small sun
    k.lathe([(-20.6, 1.2), (-20.0, 2.4), (-19, 2.7), (-18.4, 2.2), (-18.4, 0)], "Brass", d=(1, 0, 0), n=24); k.ball((-24.2, 0, 0), 2.6, "Glow", 22); k.ring((-24.2, 0, 0), (0, 1, 0), 2.7, 3.7, 1.5, "Brass", 28)
    for i in range(12): a = TAU * i / 12; (abs(a - 0) > .3 and abs(a - TAU) > .3) and blade_ray(k, Vector((math.cos(a), 0, math.sin(a))), Vector((0, 1, 0)), 3.5, 6.4 if i % 2 == 0 else 5.0, .65, .45, C=Vector((-24.2, 0, 0)))
    # cross-guard: two wings of three feathers each
    k.lathe([(18.2, 2.2), (19.4, 3.4), (23, 3.9), (26.4, 3.2), (27.6, 2.2)], "Brass", d=(1, 0, 0), n=28); [k.ball((23, s * 3.2, 0), 1.9, "Glow", 20, (1, .5, 1)) for s in (-1, 1)]; [k.ring((23, s * 3.4, 0), (0, 1, 0), 1.9, 2.7, .9, "Brass", 24) for s in (-1, 1)]
    for s in (-1, 1):
        for i, (ang, ln, w) in enumerate(((84, 27, 2.7), (62, 21, 2.4), (40, 15, 2.1))):
            R = []
            for j in range(10):
                q = j / 9; b = math.radians(ang - 42 * q * q); r = 2.6 + ln * q; p = Vector((23 + math.cos(b) * r - 1.2, 0, s * math.sin(b) * r)); n = Vector((-math.sin(b), 0, s * math.cos(b))); wd = w * (.75 + .5 * math.sin(q * 2.4)) * (1 - q) ** .5 + .08; th = .95 * (1 - .6 * q) - i * .12
                R.append([tuple(p + n * wd * u + Vector((0, th * v, 0))) for u, v in ((-1, 0), (-.25, 1), (1, .1), (1, -.1), (-.25, -1))])
            k.rings(R, "Brass" if i != 1 else "Shell", .06)
    # the throat that holds the light: two gold prongs
    for s in (-1, 1): k.rings([[(x, y, s * z) for y, z in ((-1.1, z0), (1.1, z0), (.8, z1), (-.8, z1))] for x, z0, z1 in ((26, 1.6, 4.6), (32, 3.6, 6.0), (40, 4.9, 6.4), (48, 5.2, 5.4))], "Brass", .12)
    k.box((29, 0, 0), (5, 1.6, 5.4), "Dark", .4)
    finish(k, (30, -75, 28), (4, 0, 0), 46)
if want("SM_Seraphim_Blade"):          # 100 cm long from x = 0, scaled in play; UV u along it
    def sec(u, v):
        w = 5.0 * (1 - .28 * u) if u < .84 else 5.0 * (1 - .28 * u) * max(0, (1 - u) / .16) ** .7; a = TAU * v; c, s = math.cos(a), math.sin(a); return (u * 100, .85 * (w / 5 + .02) * math.copysign(abs(s) ** 1.3, s), w * math.copysign(abs(c) ** .9, c))
    sheet("SM_Seraphim_Blade", sec, 40, 16)

# ---------------------------------------------------------------- one feather: root at the origin, 100 cm along +x, flat in xy, edge forward = +y
if want("SM_Seraphim_Feather"):
    def fe(u, v):
        q = v * 2 - 1; w = (10.5 * min(1, (u / .16)) ** .7) * (1 - .10 * u) * (1 if u < .72 else max(0, (1 - (u - .72) / .28)) ** .62); y = q * w * (.62 if q > 0 else 1.0) - 5.5 * u * u; return (u * 100 + (-4.5 * abs(q) * u), y, 3.4 * math.sin(u * 2.2) - 1.7 * q * q * (w / 10))
    sheet("SM_Seraphim_Feather", fe, 22, 6)
if want("SM_Seraphim_Petal"): sheet("SM_Seraphim_Petal", lambda u, v: (u * 10 - 5, (v * 2 - 1) * 3.4 * math.sin(math.pi * u ** .8) ** .8, 1.8 * (2 * u - 1) ** 2 + 1.0 * (v * 2 - 1) ** 2), 6, 4)

# ---------------------------------------------------------------- curtain: 100 x 100 cm, hangs from z 0 down, folds along y
if want("SM_Seraphim_Curtain"): sheet("SM_Seraphim_Curtain", lambda u, v: (3.2 * math.sin(v * TAU * 5.0) * (.55 + .45 * u) + 1.1 * math.sin(v * TAU * 11 + 1), (v - .5) * 100, -u * 100), 28, 80)

# ---------------------------------------------------------------- the throne, real cm: seat for a knight of 2.7 m, front = +x, z 0 = floor
if want("SM_Seraphim_Throne"):
    k = Kit("SM_Seraphim_Throne", M, .8, 7); Z = 78
    for i, (r, h0, h1) in enumerate(((205, 0, 13), (172, 13, 26))):          # two round steps
        k.lathe([(h0, r), (h1 - 3, r), (h1, r - 3), (h1, 0)], "Shell", d=(0, 0, 1), n=96, bevel=.6); k.lathe([(h1 - 6, r + .2), (h1 - 6, r + 2.2), (h1 - 2.5, r + 2.2), (h1 - 2.5, r + .2), (h1 - 6, r + .2)], "Brass", d=(0, 0, 1), n=96, bevel=.4)
    b = 26; k.box((-8, 0, b + 9), (128, 142, 18), "Shell", 3); k.box((-8, 0, b + 22), (118, 132, 10), "Brass", 3); k.box((-10, 0, b + 39), (104, 116, 26), "Panel", 3); k.box((-8, 0, Z - 8), (112, 124, 8), "Brass", 2.5)
    k.rings([[(x, y, z) for x, z in rnd([(-52, Z - 4), (-52, Z + 6), (44, Z + 7), (50, Z + 2), (48, Z - 5)], 4)] for y in (-54, -50, 50, 54)], "Rubber", 1.2)                                                                            # cushion
    for i in range(7):          # pilasters in front
        y = -48 + i * 16; k.lathe([(b + 27, 3.4), (b + 30, 2.6), (b + 48, 2.6), (b + 51, 3.4), (b + 51, 0)], "Brass", (44, y, 0), (0, 0, 1), 16, bevel=.3)
    # back: a tall pointed leaf, white with a red panel, gold frame
    LEAF = [(-62, Z - 6), (-66, 150), (-60, 235), (-38, 310), (0, 372), (38, 310), (60, 235), (66, 150), (62, Z - 6)]; lf = rnd(LEAF, 26, 6); lean = lambda x, y, z: (x - (z - Z) * .10, y, z)
    def leaf(d, x0, x1, mat, ch, bv=None):
        q = rnd(inset(LEAF, d), max(6, 26 - d * .5), 6) if d else lf; s = 1 if x1 > x0 else -1; i = rnd(inset(LEAF, d + ch), max(6, 26 - d * .5), 6); k.rings([[lean(x0, *p) for p in q], [lean(x1 - s * ch, *p) for p in q], [lean(x1, *p) for p in i]], mat, bv)
    leaf(0, -66, -44, "Brass", 4); leaf(9, -46, -41, "Shell", 2); leaf(20, -43, -39, "Brass", 1.5); leaf(24, -41, -37, "Rubber", 2)
    # sun behind the head
    C0 = Vector(lean(-34, 0, 262)); XX = Vector((1, 0, .10)).normalized(); k.lathe([(-3, 25), (4, 25), (6, 22), (6, 18), (3, 16), (3, 0)], "Brass", tuple(C0), tuple(XX), 48, bevel=.6); k.lathe([(3, 15.5), (5, 13), (5.6, 0)], "Glow", tuple(C0), tuple(XX), 48, bevel=0)
    for i in range(24):
        a = TAU * i / 24; D_ = Vector((0, math.sin(a), math.cos(a))); D_ = (D_ - XX * D_.dot(XX)).normalized(); blade_ray(k, D_, XX, 26, 58 if i % 2 == 0 else 44, 3.2 if i % 2 == 0 else 2.2, 2.0, C=C0, bevel=.3)
    # great rays that stand out behind the back, and three stone wings on each side
    for i in range(15):
        a = math.radians(-84 + 12 * i); D_ = Vector((-.12, math.sin(a), math.cos(a))).normalized(); blade_ray(k, D_, Vector((1, 0, .12)).normalized(), 60, (205 if i % 2 else 250) - 40 * abs(math.sin(a)), 7.5, 3.5, C=Vector((-84, 0, 262)), bevel=.6, wm=.3)
    for s in (-1, 1):
        for i, (ang, ln, w) in enumerate(((66, 190, 15), (50, 168, 14), (34, 146, 13), (18, 122, 12), (2, 98, 10))):
            R = []
            for j in range(12):
                q = j / 11; bb = math.radians(ang + 20 * q * q); r = 10 + ln * q; p = Vector((-58 - i * 3.5 - 26 * q, s * (52 + math.cos(bb) * r), 128 + math.sin(bb) * r)); n = Vector((0, -s * math.sin(bb), math.cos(bb))); wd = w * (.7 + .6 * math.sin(q * 2.3)) * (1 - q) ** .5 + .3; th = 4.6 * (1 - .6 * q)
                R.append([tuple(p + n * wd * u + Vector((th * v, 0, 0))) for u, v in ((-1, 0), (-.3, 1), (1, .15), (1, -.15), (-.3, -1))])
            k.rings(R, "Shell" if i % 2 == 0 else "Brass", .5)
        # arm rests: a column, a bar and a lion-less scroll
        k.box((-8, s * 67, Z + 14), (96, 15, 44), "Shell", 2.5); k.box((-8, s * 75.2, Z + 14), (74, 2, 28), "Brass", .8); k.box((-8, s * 76, Z + 14), (66, 2, 20), "Panel", .8); k.box((-4, s * 67, Z + 39), (110, 20, 8), "Brass", 2.6)
        k.lathe([(-11, 11), (-11, 7), (-9, 6), (-9, 0)], "Brass", (50, s * 67, Z + 34), (0, 1, 0), 36, bevel=.5); k.lathe([(-10, 12.4), (10, 12.4), (11, 11.2), (11, 7), (9, 6), (9, 0)], "Brass", (50, s * 67, Z + 34), (0, 1, 0), 36, bevel=.5); [k.ball((50, s * 67 + q * 9.4, Z + 34), 5.0, "Glow", 20, (1, .5, 1)) for q in (-1, 1)]
    finish(k, (560, -330, 270), (-30, 0, 190), 40, 14)

# ---------------------------------------------------------------- the ring in the floor under it, and one bay rod for a curtain
if want("SM_Seraphim_Ring"):
    k = Kit("SM_Seraphim_Ring", M, .3, 8)
    for r0, r1, m, h in ((214, 220, "Brass", 1.6), (226, 246, "Shell", 1.2), (252, 260, "Brass", 1.8)): k.lathe([(-6, r0), (h, r0), (h, r1), (-6, r1), (-6, r0)], m, d=(0, 0, 1), n=120, bevel=.25)
    k.lathe([(-6, 220.5), (.7, 220.5), (.7, 225.5), (-6, 225.5), (-6, 220.5)], "Glow", d=(0, 0, 1), n=120, bevel=0)
    for i in range(24): a = TAU * i / 24; blade_ray(k, Vector((math.cos(a), math.sin(a), 0)), Vector((0, 0, 1)), 229, 244, 3.0, 1.9, bevel=.2)
    finish(k, (380, 200, 260), (0, 0, 0), 34, 4)
if want("SM_Seraphim_Rod"):
    k = Kit("SM_Seraphim_Rod", M, .3, 9); k.cyl((0, -200, 0), (0, 200, 0), 5, "Brass", 24)
    for s in (-1, 1): k.lathe([(0, 5), (3, 9), (8, 10), (14, 6), (26, 0)], "Brass", (0, s * 200, 0), (0, s, 0), 24)
    for s in (-1, 0, 1): k.box((-9, s * 150, 0), (18, 8, 12), "Brass", 2)
    finish(k, (300, 100, 60), (0, 0, 0), 35, 4)

# ---------------------------------------------------------------- light only: the wave of the sword (three shells of one crescent, 100 = half width, +x ahead, UV u along the arc,
# v from the cutting edge to the end of the veil) and the swords that fall from the sky (point at the origin, up along +x, 100 long; v = 0 blade, 1 guard and grip)
if want("SM_Seraphim_Wave"):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); col = bm.loops.layers.float_color.new("Col"); nu, nv = 64, 14
    def shell(lift, tail, kd):
        def at(u, v):
            a = math.radians(-78 + 156 * u); tip = math.cos(math.radians(-90 + 180 * u)) ** .7; r = 100 - tail * v * tip * (1 - .22 * v); x = math.cos(a) * r - 40; y = math.sin(a) * 100 * (1 - .10 * v * tip)
            return (x, y, lift * tip * (v ** .75) + 2.5 * tip * math.sin(v * 9 + u * 7) * v)
        V = [[bm.verts.new(U(at(i / nu, j / nv))) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv):
                q = bm.faces.new([V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]]); q.smooth = True
                for l, (a, b) in zip(q.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / nu, 1 - b / nv); l[col] = (kd, 0, 0, 1)
    for lift, tail, kd in ((0, 78, 0), (15, 62, .5), (-15, 62, .5), (30, 44, 1), (-30, 44, 1)): shell(lift, tail, kd)
    m = bpy.data.meshes.new("SM_Seraphim_Wave"); bm.to_mesh(m); bm.free(); o = bpy.data.objects.new("SM_Seraphim_Wave", m); bpy.context.scene.collection.objects.link(o); m.materials.append(material("Glow"))
    if OUT != "-": export(o, OUT)
if want("SM_Seraphim_LightSword"):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); col = bm.loops.layers.float_color.new("Col")
    def rings(R, v0, v1):
        n = len(R[0]); V = [[bm.verts.new(U(p)) for p in r] for r in R]
        for i in range(len(R) - 1):
            for j in range(n):
                q = bm.faces.new([V[i][j], V[i][(j + 1) % n], V[i + 1][(j + 1) % n], V[i + 1][j]])
                for l, (a, b) in zip(q.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))): l[uv].uv = (b / n, 1 - (v0 + (v1 - v0) * a / (len(R) - 1))); l[col] = (1, 1, 1, 1)
    dia = lambda x, w, t: [(x, 0, w), (x, t, 0), (x, 0, -w), (x, -t, 0)]
    rings([dia(0, .05, .05), dia(9, 2.0, .7), dia(16, 2.5, .9), dia(50, 2.7, 1.0), dia(73, 3.1, 1.1)], 0, .6)
    rings([dia(74, 2.4, 1.6), dia(77, 3.4, 2.4), dia(80, 2.0, 1.6), dia(83, 1.3, 1.3), dia(95, 1.2, 1.2), dia(97, 2.4, 2.0), dia(100, .1, .1)], .8, 1)
    for s in (-1, 1): rings([[(76 + 2.0 * math.cos(b) - q * q * 9, 1.1 * math.sin(b) * (1 - q * .8), s * (2.5 + 13 * q)) for b in (0, math.pi / 2, math.pi, 3 * math.pi / 2)] for q in (0, .3, .6, .85, 1)], .8, 1)
    m = bpy.data.meshes.new("SM_Seraphim_LightSword"); bm.to_mesh(m); bm.free(); o = bpy.data.objects.new("SM_Seraphim_LightSword", m); bpy.context.scene.collection.objects.link(o); m.materials.append(material("Glow"))
    if OUT != "-": export(o, OUT)
