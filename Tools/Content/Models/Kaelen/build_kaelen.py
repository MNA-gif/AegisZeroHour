# GDD §21.5 (Karahan 23.12.2026) · Kaelen's Valkyrie armour as real geometry: about 200 solid plates over an undersuit, on the skeleton of the old model
# (all animations stay), arms and hands from Models/Arms (the same as in first person).
# blender -b --factory-startup --python build_kaelen.py -- <old model fbx> <arms blend> <out fbx or -> [png] [views]
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suit_lib import *

ARGS = sys.argv[sys.argv.index("--") + 1:]
MATS = ["Shell", "Panel", "Steel", "Dark", "Rubber", "Accent", "Glow", "Visor"]
LOOK["Shell"] = ((0.034, 0.038, 0.046), 0.35, 0.40, (0.36, 0.37, 0.40), 0); LOOK["Panel"] = ((0.135, 0.150, 0.172), 0.35, 0.40, (0.46, 0.47, 0.50), 0)
LOOK["Visor"] = ((0.004, 0.10, 0.42), 0.0, 0.05, (0.02, 0.3, 0.8), .55)
reset(); REF = Reference(ARGS[0]); B = REF.bone; PARTS = []                                    # [(object, bone or [(bone, z)...])]
f = lambda *n: (lambda s: any(s.startswith(x) for x in n))


def out(k, bone, ao=2.2, both=None):
    """finishes a kit; both = (bone head, bone tail) names: the left copy is made too"""
    o = k.done(ao=ao, rays=14, segments=1); PARTS.append((o, bone))
    if both:
        l = lambda n: n[:-2] + "_l"
        PARTS.append((mirror_to(o, (B[both[0]], B[both[1]]), (B[l(both[0])], B[l(both[1])])), l(bone) if isinstance(bone, str) else [(l(b), z) for b, z in bone]))


def sym(k, fn):
    """draws right and left"""
    n = len(k.solids); fn(); k.mirrored(k.solids[n:], 1)


# ------------------------------------------------------------------------------------------------ torso
Z0, Z1 = 96.0, 162.0; zt = lambda z: (z - Z0) / (Z1 - Z0); zz = lambda L: [(a, zt(z)) for a, z in L]
T = Surf((-1.0, 0, Z0), (-1.0, 0, Z1), REF.bvh(f("spine", "pelvis", "clavicle")), lim=26, sa=1.8, st=1.2)


def torso(a, t, r):
    """a heavier trunk than the old model: flat breast armour, broad waist"""
    z = Z0 + (Z1 - Z0) * t; c, s = abs(math.cos(a * D2R)), abs(math.sin(a * D2R)); front = math.cos(a * D2R) > 0
    if z < 134: q = min(1, (134 - z) / 8) * min(1, max(0, (z - 104) / 6)); r = r * (1 - q) + max(r, ((c / 13.2) ** 2.6 + (s / 17.0) ** 2.6) ** (-1 / 2.6)) * q
    if z > 130:
        q = min(1, (z - 130) / 5) * (.80 if front else .35) * min(1, max(0, (158 - z) / 5)); d, w = (14.6 - .05 * max(0, z - 146) ** 1.6, 19.5) if front else (15.5, 19.0)
        r = r * (1 - q) + ((c / d) ** 3.0 + (s / w) ** 3.0) ** (-1 / 3.0) * q
    return r


T.shape(torso)
CHEST, WAIST, HIP = "spine_05", [("pelvis", 110), ("spine_01", 119), ("spine_03", 126), ("spine_05", 134)], "pelvis"

k = Kit("body_suit", MATS, .1, 1); skin(k, T, zt(98), zt(136), -1.7, "Rubber", ribs=15, rib=.45, na=32); out(k, WAIST)
k = Kit("chest_core", MATS, .1, 2); skin(k, T, zt(131), zt(160), -2.4, "Dark", nt=18); out(k, CHEST)

k = Kit("chest", MATS, .16, 3)
def chest():
    plate(k, T, zz([(5, 138.5), (16, 134.5), (50, 133), (74, 137.5)]), zz([(5, 149.5), (20, 154), (52, 155), (74, 149)]), .4, 2.2, "Shell", .45, 7)
    plate(k, T, zz([(9, 141.5), (20, 137.5), (47, 136), (66, 140)]), zz([(9, 147.5), (24, 151.5), (48, 152.2), (66, 147.6)]), 1.35, 1.3, "Panel", .40, 7)
    plate(k, T, zz([(20, 139.0), (52, 137.6)]), zz([(20, 140.0), (52, 138.6)]), 1.62, .6, "Dark", .08, 8, nt=2); plate(k, T, zz([(24, 139.3), (46, 138.2)]), zz([(24, 139.75), (46, 138.65)]), 1.72, .4, "Glow", 0, 8, nt=1, bevel=0)
    # ribs under the arm
    for i in range(3): plate(k, T, zz([(77, 135 + i * 5.0), (104, 134 + i * 5.0)]), zz([(77, 139 + i * 4.6), (104, 138 + i * 4.8)]), .1 - .1 * i, 1.6, "Panel" if i == 1 else "Shell", .3, 8, nt=3)
    # collar
    plate(k, T, zz([(4, 151), (20, 155.4), (40, 157)]), zz([(4, 156.2), (20, 159.2), (40, 160)]), .3, 1.8, "Panel", .3, 8, nt=3)
    # back: shoulder-blade plate, inner plate, vents
    plate(k, T, zz([(108, 137), (128, 131), (158, 129), (168, 132)]), zz([(108, 151), (124, 156.5), (158, 158), (168, 156)]), .4, 2.2, "Shell", .45, 7)
    plate(k, T, zz([(116, 141), (130, 136), (142, 135)]), zz([(116, 149), (128, 153), (142, 154)]), 1.3, 1.2, "Panel", .35, 7)
    for i in range(4): plate(k, T, zz([(120, 141.6 + i * 2.3), (138, 140.4 + i * 2.6)]), zz([(120, 142.6 + i * 2.3), (138, 141.5 + i * 2.6)]), 1.65, .8, "Dark", .08, 9, nt=1)
    # thruster rib with its light
    pts = [T.p(153, zt(z), o) for z, o in ((131.5, 1.2), (138, 2.9), (148, 3.2), (155.5, 2.2), (159, .4))]
    R = []
    for i, q in enumerate(pts):
        d = (pts[min(i + 1, 4)] - pts[max(i - 1, 0)]).normalized(); n = T.normal(153, zt(145)); y = d.cross(n).normalized(); n = y.cross(d); w = (1.7, 2.3, 2.5, 2.3, 1.7)[i]
        R.append([tuple(q + y * a * w + n * b) for a, b in ((-1, -2.4), (-1, -.5), (-.62, .35), (.62, .35), (1, -.5), (1, -2.4))])
    k.rings(R, "Shell", .22)
    with frame_at(k, T, 153, zt(146), 3.2): k.box((.25, 0, 0), (.5, 2.0, 7.2), "Dark", .12); [k.box((.55, 0, -2.4 + i * 2.4), (.25, 1.3, 1.5), "Glow" if i == 1 else "Steel", .05, bevel=.03) for i in range(3)]
    for a, z in ((12, 143.6), (62, 143.6), (30, 150.2)):
        with frame_at(k, T, a, zt(z), 1.35): k.bolt((0, 0, 0), (1, 0, 0), .42, .2)
    for a, z in ((112, 145), (160, 133.5), (160, 154.5)):
        with frame_at(k, T, a, zt(z), .4): k.bolt((0, 0, 0), (1, 0, 0), .5, .22)
sym(k, chest)
# reactor in the breastbone
with frame_at(k, T, 0, zt(145.2), .2):
    hexa = lambda r, s=1.18: [(r * math.sin(TAU * (i + .5) / 6), r * s * math.cos(TAU * (i + .5) / 6)) for i in range(6)]
    k.prism(hexa(3.7), -2.0, 1.2, "Shell", .4); c = k.prism(hexa(2.75), .8, 1.9, "Steel", .25); k.cut(c, k.prism(hexa(1.75), 1.2, 3, "Dark", keep=False)); k.prism(hexa(1.72), .9, 1.35, "Glow", bevel=0)
    k.prism(hexa(.95), 1.1, 1.75, "Dark", .15); [k.box((1.75, 0, 1.45 * s), (.5, 3.2, .3), "Dark", .05) for s in (-1, 1)]
with frame_at(k, T, 0, zt(153.6), .3): k.box((-.2, 0, 0), (1.4, 3.6, 4.6), "Dark", .3); [k.box((.6, 0, -1.4 + i * .95), (.4, 2.5, .45), "Steel", .08) for i in range(4)]
# spine: vertebrae
for i in range(6):
    with frame_at(k, T, 180, zt(134 + i * 4.3), 1.0): k.prism(rnd([(-1.7, -1.9), (-2.1, 0), (-1.5, 1.7), (1.5, 1.7), (2.1, 0), (1.7, -1.9)], .35), -2.2, .7 + .12 * i, "Steel" if i % 2 else "Dark", .35); k.box((.75 + .12 * i, 0, 0), (.3, .9, 1.9), "Panel", .08)
out(k, CHEST, 3.0)

# straps over the shoulders
k = Kit("straps", MATS, .14, 4)
def straps():
    P = [Vector(p) for p in ((T.p(27, zt(152.5), 1.6)), (6.0, 11.4, 159.0), (0.5, 11.8, 162.6), (-6.0, 11.8, 162.0), (T.p(150, zt(157.5), 1.4)))]
    R = []
    for i, q in enumerate(P):
        d = (P[min(i + 1, 4)] - P[max(i - 1, 0)]).normalized(); y = Vector((0, 1, 0)); y = (y - d * y.dot(d)).normalized(); n = y.cross(d); n = n if n.z > -.2 and (n.z > 0 or (n.x > 0) == (q.x > 0)) else -n; w = (2.2, 2.7, 3.0, 3.0, 2.5)[i]
        R.append([tuple(q + y * a * w + n * b) for a, b in ((-1, -1.3), (-1, .3), (-.7, .9), (.7, .9), (1, .3), (1, -1.3))])
    k.rings(R, "Shell", .2)
    for i in range(3): c = P[1].lerp(P[2], .1 + i * .42); k.box((c.x + .4, c.y, c.z + .75), (1.1, 3.4, .5), "Dark", .1)
sym(k, straps); out(k, CHEST)

# neck
k = Kit("neck", MATS, .08, 5); R = []
for i in range(43): z = 155 + i * .36; r = 5.6 - .5 * math.sin((z - 155) / 15 * math.pi) + .38 * abs(math.sin(i * math.pi / 6)); R.append([(-.6 + r * 1.05 * math.cos(TAU * j / 32), r * .95 * math.sin(TAU * j / 32), z) for j in range(32)])
k.rings(R, "Rubber", 0)
sym(k, lambda: [k.sweep([(4.0 - i * 3.2, 5.6 - i * .2, 157), (5.0 - i * 4.0, 7.2 - i * .3, 162), (4.0 - i * 3.6, 6.2, 168.5)], .62, "Dark" if i else "Steel", 10) for i in range(3)])
out(k, [("spine_05", 158), ("neck_01", 163), ("head", 169)])

# abdomen: three rows that slide over each other
for r, (z0, z1, bone) in enumerate(((127.4, 133.0, "spine_04"), (121.2, 127.0, "spine_03"), (115.2, 120.8, "spine_01"))):
    k = Kit("abs%d" % r, MATS, .12, 10 + r)
    def row():
        plate(k, T, zz([(2.5, z0 + .5), (9, z0), (32, z0 + .8)]), zz([(2.5, z1 - .3), (26, z1), (32, z1 - .8)]), -.15 - .1 * r, 1.4, "Panel" if r == 1 else "Shell", .3, 7, nt=3)
        plate(k, T, zz([(37, z0 + .8), (62, z0 + 1.6), (74, z0 + 2.4)]), zz([(37, z1 - .5), (60, z1), (74, z1 - .8)]), -.2 - .1 * r, 1.3, "Shell", .28, 8, nt=3)
        plate(k, T, zz([(106, z0 + 1.4), (124, z0 + .8), (160, z0 + .4)]), zz([(106, z1 - .8), (124, z1), (160, z1)]), -.2, 1.3, "Shell", .28, 8, nt=3)
    sym(k, row)
    with frame_at(k, T, 180, zt((z0 + z1) / 2), .1): k.prism(rnd([(-1.8, -2.2), (-2.2, 0), (-1.6, 2.0), (1.6, 2.0), (2.2, 0), (1.8, -2.2)], .35), -1.8, .7, "Steel", .35)
    out(k, bone)

# belt, buckle, pelvis
k = Kit("belt", MATS, .14, 20)
for i in range(12):
    a = 15 + i * 30; plate(k, T, zz([(a - 13.6, 109.0), (a + 13.6, 109.0)]), zz([(a - 13.6, 114.0), (a + 13.6, 114.0)]), .9, 2.0, "Dark" if i % 2 else "Panel", .3, 9, nt=2)
with frame_at(k, T, 0, zt(111.4), 1.0): k.prism(rnd([(-3.4, -2.2), (-4.2, 0), (-3.4, 2.2), (3.4, 2.2), (4.2, 0), (3.4, -2.2)], .4), -1.4, .9, "Shell", .35); k.prism(rnd([(-1.8, -1.1), (-1.8, 1.1), (1.8, 1.1), (1.8, -1.1)], .3), .7, 1.4, "Steel", .2); k.box((1.4, 0, 0), (.2, 2.4, .5), "Glow", bevel=0)
def hips():
    plate(k, T, zz([(2.0, 98.5), (12, 101.5), (30, 105.5)]), zz([(2.0, 108.2), (12, 108.4), (30, 108.4)]), .5, 1.8, "Shell", .35, 6, nt=4)
    plate(k, T, zz([(148, 104), (164, 100.5), (178, 99)]), zz([(148, 108.4), (164, 108.4), (178, 108.4)]), .5, 1.8, "Shell", .35, 6, nt=4)
    plate(k, T, zz([(50, 103.0), (70, 99.8), (100, 99.2), (122, 103)]), zz([(50, 110), (70, 111), (100, 111), (122, 110)]), 2.9, 1.5, "Shell", .4, 7, nt=4)
    plate(k, T, zz([(64, 103.2), (74, 101.6), (98, 101.2), (108, 102.8)]), zz([(64, 108), (72, 109.2), (100, 109.2), (108, 108)]), 3.5, 1.0, "Panel", .3, 7, nt=3)
    for a in (55, 117):
        with frame_at(k, T, a, zt(107), 2.9): k.bolt((0, 0, 0), (1, 0, 0), .45, .2)
sym(k, hips); out(k, HIP)
for s in (1, -1):          # two pouches at the back of the belt
    k = Kit("pouch", MATS, .12, 24 + s)
    with frame_at(k, T, s * 142, zt(111), 1.2): k.box((1.0, 0, 0), (2.8, 5.6, 6.4), "Rubber", .4); k.box((2.3, 0, 1.6), (.6, 5.8, 3.4), "Dark", .2); k.box((2.65, 0, .5), (.4, 1.6, 1.0), "Steel", .1)
    out(k, HIP)

# ------------------------------------------------------------------------------------------------ helmet
HC = Vector((1.6, 0, 179.0)); E = Ball(HC, REF.bvh(f("head", "neck_02")))
k = Kit("helmet", MATS, .10, 30)
R = [[tuple(E.p(a, 360 * i / 48, -.9)) for i in range(48)] for a in range(-84, 85, 8)]; k.rings(R, "Dark", 0)
def helm():
    plate(k, E, [(15, 40), (30, 37), (52, 34), (62, 42)], [(15, 196), (40, 192), (56, 176), (62, 160)], .15, 1.2, "Shell", .22, 6, nt=22)                        # skull
    plate(k, E, [(20, 72), (34, 60), (48, 62)], [(20, 150), (36, 150), (48, 138)], .60, .8, "Panel", .2, 6, nt=12)
    plate(k, E, [(1, 27), (20, 25), (44, 21), (62, 15)], [(1, 38), (18, 38), (46, 32), (62, 26)], 1.0, 1.5, "Shell", .28, 6, nt=3)                                # brow
    plate(k, E, [(26, -50), (40, -47), (64, -34)], [(26, -14), (44, -9), (64, 4)], .35, 1.3, "Shell", .24, 6, nt=6)                                               # cheek
    plate(k, E, [(34, -39), (58, -29)], [(34, -20), (58, -9)], .85, .8, "Panel", .18, 6, nt=4)
    plate(k, E, [(14, 200), (36, 197), (54, 186)], [(14, 236), (34, 232), (50, 214)], .1, 1.2, "Panel", .22, 7, nt=6)                                              # nape
    plate(k, E, [(28, -80), (46, -74), (66, -58)], [(28, -53), (46, -50), (66, -38)], .2, 1.2, "Panel", .22, 7, nt=4)                                               # jaw
    for i in range(3): plate(k, E, [(17, 206 + i * 8), (42, 203 + i * 7)], [(17, 209.5 + i * 8), (42, 206 + i * 7)], .35, .7, "Dark", .06, 8, nt=1)
    # ear unit
    y0 = 11.6; c = Vector((.6, 0, 179.6)); L = lambda pr, m, **kw: k.lathe(pr, m, (c.x, 0, c.z), (0, 1, 0), 40, **kw)
    L([(6.5, 5.0), (y0 - 1.4, 5.0), (y0 - .5, 4.4), (y0, 4.0), (y0, 3.1), (y0 - .5, 3.0), (y0 - .5, 0)], "Shell", bevel=.1); L([(y0 - .9, 2.75), (y0 + .1, 2.75), (y0 + .45, 2.35), (y0 + .45, 1.5), (y0 + .1, 1.4), (y0 + .1, 0)], "Steel", bevel=.06)
    L([(y0, 1.25), (y0 + .28, 1.25), (y0 + .28, 0)], "Glow", bevel=0)
    for i in range(6): t = TAU * (i + .5) / 6; k.bolt((c.x + 3.55 * math.cos(t), y0, c.z + 3.55 * math.sin(t)), (0, 1, 0), .28, .14)
    k.prism(rnd([(-3.0, 184.4), (-2.2, 191.5), (-1.2, 191.8), (1.6, 184.4)], .3), y0 - 1.6, y0 - .5, "Dark", .2, plane="xz"); k.cyl((-1.8, y0 - 1.05, 190.5), (-2.4, y0 - 1.05, 196.0), .22, "Steel", 10, bevel=0)      # antenna fin
sym(k, helm)
plate(k, E, [(-11, 34), (0, 31), (11, 34)], [(-11, 200), (0, 204), (11, 200)], .75, 1.6, "Shell", .3, 5.5, nt=24); plate(k, E, [(-5, 40), (5, 40)], [(-5, 120), (5, 120)], 1.05, .8, "Dark", .15, 5, nt=12)          # crest
for i in range(5): plate(k, E, [(-4, 46 + i * 14), (4, 46 + i * 14)], [(-4, 55 + i * 14), (4, 55 + i * 14)], 1.3, .7, "Steel", .12, 4, nt=2)
plate(k, E, [(-66, 4), (-46, -9), (-26, -15), (-9, -9), (9, -9), (26, -15), (46, -9), (66, 4)], [(-66, 18), (-46, 24), (0, 28), (46, 24), (66, 18)], -.05, 1.0, "Visor", .15, 4, nt=10, bevel=.05)      # visor
plate(k, E, [(-23, -58), (-10, -64), (10, -64), (23, -58)], [(-23, -17), (-9, -12), (9, -12), (23, -17)], .9, 1.8, "Shell", .3, 5, nt=8)                         # muzzle
plate(k, E, [(-13, -50), (13, -50)], [(-13, -24), (13, -24)], 1.35, .9, "Dark", .2, 5, nt=5)
for s in (-1, 1):
    for i in range(4): plate(k, E, [(s * 7 - 4.2, -47 + i * 6), (s * 7 + 4.2, -47 + i * 6)], [(s * 7 - 4.2, -44 + i * 6), (s * 7 + 4.2, -44 + i * 6)], 1.65, .6, "Steel", .08, 4, nt=1)
out(k, "head", 1.6)

# ------------------------------------------------------------------------------------------------ shoulder guard (sits on the collar bone), arm guard (on the arm)
SH = B["upperarm_r"]
k = Kit("pauldron_r", MATS, .16, 40); O = Ball(SH + Vector((0, 1.0, -1.5)), None, axis="x", scale=(11.6, 12.4, 12.0))
plate(k, O, [(-52, 66), (-40, 34), (0, 27), (40, 34), (52, 66)], [(-52, 104), (-36, 132), (0, 138), (36, 132), (52, 104)], .2, 1.6, "Shell", .45, 9, nt=12)
plate(k, O, [(-36, 60), (-26, 44), (26, 44), (36, 60)], [(-36, 94), (-24, 112), (24, 112), (36, 94)], 1.1, 1.2, "Panel", .4, 8, nt=8)
plate(k, O, [(-42, 38), (0, 31), (42, 38)], [(-42, 43), (0, 36), (42, 43)], .75, 1.0, "Accent", .15, 8, nt=2)
plate(k, O, [(-14, 62), (14, 62)], [(-14, 92), (14, 92)], 1.5, .8, "Dark", .2, 7, nt=5); [plate(k, O, [(-10, 66 + i * 8), (10, 66 + i * 8)], [(-10, 70 + i * 8), (10, 70 + i * 8)], 1.85, .7, "Glow" if i == 1 else "Steel", .08, 6, nt=1) for i in range(3)]
for a, t in ((-42, 78), (42, 78), (-30, 122), (30, 122)):
    n = O.normal(a, t); k.bolt(tuple(O.p(a, t, .2)), tuple(n), .5, .24)
out(k, "clavicle_r", 3.0, both=("clavicle_r", "upperarm_r"))

# ------------------------------------------------------------------------------------------------ legs (right side, mirrored to the left)
LEG = REF.bvh(f("thigh", "calf")); TH = Surf(B["thigh_r"], B["calf_r"], REF.bvh(f("thigh_r", "thigh_twist_01_r", "thigh_twist_02_r")), lim=14, sa=2.2, st=1.4); SK = Surf(B["calf_r"], B["foot_r"], REF.bvh(f("calf_r", "calf_twist_01_r", "calf_twist_02_r")), lim=13, sa=2.2, st=1.4)
k = Kit("thigh_r", MATS, .16, 50)
skin(k, TH, -.10, .97, lambda t: -1.5 - max(0, .10 - t) * 26, "Rubber", ribs=18, rib=.35, na=28)
plate(k, TH, [(-48, .22), (-30, .14), (4, .11), (14, .13)], [(-48, .74), (-30, .84), (4, .90), (14, .89)], .1, 1.7, "Shell", .4, 8, nt=8)
plate(k, TH, [(20, .10), (60, .04), (104, .06), (128, .16)], [(20, .88), (60, .84), (104, .76), (128, .62)], .5, 1.9, "Shell", .45, 8, nt=8)
plate(k, TH, [(34, .16), (62, .12), (98, .14), (112, .22)], [(34, .60), (62, .60), (98, .55), (112, .46)], 1.3, 1.2, "Panel", .4, 8, nt=6)
plate(k, TH, [(-36, .26), (-26, .21), (0, .19)], [(-36, .58), (-26, .64), (0, .66)], .8, 1.1, "Panel", .3, 8, nt=6)
plate(k, TH, [(-20, .30), (-10, .29)], [(-20, .52), (-10, .54)], 1.05, .6, "Dark", .1, 5, nt=4); plate(k, TH, [(-17, .33), (-13, .33)], [(-17, .49), (-13, .49)], 1.15, .4, "Glow", 0, 4, nt=2, bevel=0)
plate(k, TH, [(146, .16), (180, .18), (214, .24)], [(146, .58), (180, .64), (214, .60)], .1, 1.5, "Shell", .35, 8, nt=6)
for t in (.30, .55):                                                          # leg straps
    plate(k, TH, [(128, t), (180, t + .005), (312, t)], [(128, t + .045), (180, t + .05), (312, t + .045)], -.35, 1.0, "Dark", .1, 9, nt=1)
    with frame_at(k, TH, 236, t + .022, -.2): k.box((.1, 0, 0), (.6, 2.2, 2.6), "Steel", .15)
for a, t in ((26, .14), (26, .82), (112, .68), (-40, .70)):
    with frame_at(k, TH, a, t, .3): k.bolt((0, 0, 0), (1, 0, 0), .5, .25)
out(k, "thigh_r", 2.6, both=("thigh_r", "calf_r"))
# holster on the right thigh only
k = Kit("holster", MATS, .14, 55)
with frame_at(k, TH, 84, .40, 1.4): k.box((1.6, 0, 0), (3.2, 7.2, 15.5), "Dark", .5); k.box((3.3, 0, 1.2), (.9, 5.8, 11.4), "Shell", .3); k.box((3.8, 0, 2.6), (.5, 4.2, 5.6), "Panel", .2); [k.box((3.9, 0, -2.6 - i * 1.1), (.5, 3.6, .5), "Steel", .08) for i in range(3)]; k.box((2.0, 0, 8.2), (2.2, 3.4, 2.4), "Rubber", .3); [k.bolt((3.3, y, z), (1, 0, 0), .45, .6) for y in (-2.3, 2.3) for z in (-5.4, 6.0)]
out(k, "thigh_r")

k = Kit("calf_r", MATS, .16, 60); KN = B["calf_r"]
skin(k, SK, -.03, .98, -1.5, "Rubber", ribs=18, rib=.3, na=28); k.ball(tuple(KN + Vector((-.3, 0, 0))), 5.3, "Rubber", 24)
plate(k, SK, [(-66, .20), (-40, .12), (0, .09), (40, .12), (66, .20)], [(-66, .72), (-40, .84), (0, .88), (40, .84), (66, .72)], .2, 1.8, "Shell", .4, 8, nt=10, lift=lambda a, t: max(0, 1 - abs(a) / 24) * .9)
plate(k, SK, [(-34, .20), (-20, .16), (-12, .16)], [(-34, .66), (-20, .74), (-12, .76)], .85, .9, "Panel", .25, 8, nt=8); plate(k, SK, [(12, .16), (20, .16), (34, .20)], [(12, .76), (20, .74), (34, .66)], .85, .9, "Panel", .25, 8, nt=8)
plate(k, SK, [(48, .30), (54, .30)], [(48, .58), (54, .58)], .32, .5, "Glow", 0, 5, nt=4, bevel=0)
plate(k, SK, [(74, .12), (110, .05), (172, .05)], [(74, .62), (110, .62), (172, .56)], .2, 1.7, "Shell", .4, 8, nt=8); plate(k, SK, [(188, .05), (250, .05), (286, .12)], [(188, .56), (250, .62), (286, .62)], .2, 1.7, "Shell", .4, 8, nt=8)
for i in range(4): plate(k, SK, [(98, .18 + i * .075), (150, .16 + i * .075)], [(98, .215 + i * .075), (150, .195 + i * .075)], .55, .9, "Dark", .1, 9, nt=1)
for t, w, m, o in ((.66, .05, "Dark", -.1), (.885, .07, "Panel", .1)): plate(k, SK, [(76 if t < .8 else 0, t), (284 if t < .8 else 354, t)], [(76 if t < .8 else 0, t + w), (284 if t < .8 else 354, t + w)], o, 1.4, m, .2, 9, nt=1)
# knee: cap, side hinges, piston behind
c = KN + Vector((max(SK.r(0, 0), 5.2) + .6, 0, .8))
k.rings([[(c.x + x, c.y + y * q, c.z + z * q) for x, z in rnd([(-3.4, 7.4), (.4, 6.6), (2.6, 1.6), (2.2, -3.6), (.2, -6.8), (-4.0, -5.4)], .7)] for y, q in ((-4.6, .74), (-3.6, .96), (-1.4, 1.06), (1.4, 1.06), (3.6, .96), (4.6, .74))], "Shell", .2)
with k.at((c.x + 2.35, c.y, c.z)): k.prism(rnd([(-1.7, -2.6), (-2.3, .6), (-1.5, 3.2), (1.5, 3.2), (2.3, .6), (1.7, -2.6)], .4), -.6, .7, "Panel", .35); k.box((.7, 0, .5), (.4, .7, 3.0), "Accent", .1)
for s in (-1, 1): k.lathe([(0, 3.5), (.9, 3.5), (1.3, 3.0), (1.3, 1.9), (.9, 1.8), (.9, .9), (1.4, .8), (1.4, 0)], "Steel", (KN.x - .6, KN.y + s * 4.9, KN.z), (0, s, 0), 32, bevel=.07)
for s in (-1, 1): p, q = SK.p(180 + s * 14, .26, -.9), KN + Vector((-6.6, s * 1.7, 1.0)); k.cyl(tuple(p), tuple(p.lerp(q, .6)), .85, "Dark", 16, bevel=.08); k.cyl(tuple(p.lerp(q, .55)), tuple(q), .48, "Steel", 14, bevel=0)
plate(k, SK, [(92, .72), (180, .70), (268, .72)], [(92, .86), (180, .87), (268, .86)], .1, 1.4, "Shell", .3, 9, nt=3)
out(k, "calf_r", 2.6, both=("calf_r", "foot_r"))

# boot
FT, BL = B["foot_r"], B["ball_r"]; yaw = math.degrees(math.atan2(BL.y - FT.y, BL.x - FT.x)); L = math.hypot(BL.y - FT.y, BL.x - FT.x)          # x = toes
def sec(x, w, z0, z1, p=3.4, n=28, cy=0): return [(x, cy + w * math.copysign(abs(math.cos(t)) ** (2 / p), math.cos(t)), (z0 + z1) / 2 + (z1 - z0) / 2 * math.copysign(abs(math.sin(t)) ** (2 / p), math.sin(t))) for t in [TAU * i / n for i in range(n)]]
k = Kit("foot_r", MATS, .15, 70)
with k.at((FT.x, FT.y, 0), (0, 0, yaw)):
    k.rings([sec(x, w, 1.6, z) for x, w, z in ((-7.6, 3.2, 8.0), (-6.4, 4.3, 12.0), (-2, 4.6, 15.5), (3.2, 4.6, 14.4), (7, 4.7, 10.6), (L + 1.5, 4.9, 8.0))], "Rubber", .2)
    k.prism(rnd([(-8.6, 3.0), (-8.2, 4.6), (L, 5.4), (L + .4, 0), (L + .4, -5.0), (0, -4.4), (-8.2, -4.4), (-8.8, -3.0)], .8), 0, 2.4, "Dark", .4, plane="xy"); [k.box((-7.0 + i * 2.2, 0, .3), (1.1, 9.4, .7), "Rubber", .1) for i in range(int(L / 2.2) + 3)]
    k.rings([[(x, y, z) for x, z in rnd([(-8.9, 2.3), (-9.2, 6.0), (-7.4, 11.4), (-5.0, 11.4), (-4.4, 2.3)], .7)] for y in (-4.9, -4.2, 4.2, 4.9)], "Shell", .22)                                              # heel
    for s in (-1, 1): k.prism(rnd([(-3.6, 2.6), (-3.2, 9.4), (.8, 11.4), (4.6, 9.4), (L, 6.2), (L, 2.6)], .8), s * 4.4, s * 5.5, "Shell", .35, plane="xz"); k.prism(rnd([(-2.2, 4.0), (-1.8, 8.0), (.8, 9.4), (3.8, 7.8), (5.6, 4.2)], .6), s * 5.3, s * 6.0, "Panel", .25, plane="xz"); k.lathe([(0, 1.7), (.7, 1.7), (.9, 1.3), (.9, .7), (.5, .6), (.5, 0)], "Steel", (0, s * 5.0, 12.4), (0, s, 0), 24, bevel=.06)
    for i in range(3): x, z = 3.4 + i * 3.0, 14.4 - i * 2.35; k.rings([[(x + a, y, z + b - abs(y) * .16) for a, b in rnd([(-1.5, .6), (.9, -1.2), (1.6, -.3), (-.8, 1.6)], .25)] for y in (-4.4, -3.4, 0, 3.4, 4.4)], "Shell" if i % 2 else "Panel", .15)
out(k, "foot_r", 2.2, both=("foot_r", "ball_r"))
k = Kit("ball_r", MATS, .15, 75)
with k.at((BL.x, BL.y, 0), (0, 0, yaw)):
    k.rings([sec(x, w, 1.4, z) for x, w, z in ((-2.4, 4.7, 7.8), (3, 4.6, 6.8), (7.2, 3.9, 5.4), (8.8, 2.8, 4.2))], "Rubber", .2); k.prism(rnd([(-.4, 5.4), (4.6, 5.3), (8.4, 3.8), (9.9, 1.4), (9.9, -1.4), (8.4, -3.6), (4.6, -4.9), (-.4, -5.0)], 1.0), 0, 2.3, "Dark", .4, plane="xy"); [k.box((1.0 + i * 2.2, 0, .3), (1.1, 8.8 - i * .9, .7), "Rubber", .1) for i in range(4)]
    k.rings([sec(x, w, 1.9, z, 3.8) for x, w, z in ((1.6, 5.3, 8.2), (2.2, 5.6, 8.5), (6.0, 5.1, 7.2), (9.0, 3.9, 5.4), (10.2, 2.7, 4.2))], "Shell", .25); k.rings([[(x, y, z) for y in (-2.4, 2.4)] + [(x, 2.0, z + .7), (x, -2.0, z + .7)] for x, z in ((2.8, 8.0), (6.0, 7.0), (8.2, 5.7))], "Panel", .15)
out(k, "ball_r", 2.0, both=("ball_r", "ball_r"))

# ------------------------------------------------------------------------------------------------ arms: the pieces of the first-person view, laid on the bones
with bpy.data.libraries.load(ARGS[1]) as (src, dst): dst.objects = [n for n in src.objects if n.startswith("SM_FPArm_") and "shoulder" not in n]
CHILD = {"upperarm": "lowerarm", "lowerarm": "hand", "lowerarm_twist_01": "hand", "hand": "middle_01"}; LEN = {"upperarm": 26.6, "lowerarm": 24.68, "lowerarm_twist_01": 24.68, "hand": 10.5}
FL = {"index": (4.32, 2.24, 2.15), "middle": (4.18, 2.88, 2.2), "ring": (3.66, 2.86, 2.1), "pinky": (2.58, 2.15, 1.85), "thumb": (4.25, 3.48, 2.35)}
for o in dst.objects:
    name = o.name[9:].split(".")[0]; base = name[:-2]
    for sd in ("_r", "_l"):
        b = base + sd; s = 1 if sd == "_r" else -1; a = B[b]
        if base in CHILD: tip = B[CHILD[base] + sd]; ln = LEN[base]; head = B["hand" + sd] if "twist" in base else a; d = (tip - (B["lowerarm" + sd] if "twist" in base else a))
        else:
            fi, i = base.split("_"); i = int(i); head = a; ln = FL[fi][i - 1]; d = (B["%s_0%d%s" % (fi, i + 1, sd)] - a) if i < 3 else (a - B["%s_0%d%s" % (fi, i - 1, sd)]); d = d * (ln / d.length) if i == 3 else d
        g = min(1.25, max(.85, d.length / ln)); X = -d.normalized(); down = Vector((0, 0, -1)); fwd = Vector((1, 0, 0))
        if base.startswith("thumb"): down = Vector((-.80, -.20 * s, -.55))
        Y = (down - X * down.dot(X)).normalized(); Z = X.cross(Y); Z = Z if s > 0 else -Z          # left: mirrored
        M = Matrix((X * g, Y, Z)).transposed().to_4x4(); M = Matrix.Translation(head) @ M; F = Matrix.Diagonal((1, -1, 1, 1)); CM = Matrix.Scale(100, 4); IM = Matrix.Scale(.01, 4)
        c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); c.data.transform(IM @ F @ M @ F @ CM)
        if M.determinant() < 0: c.data.flip_normals()
        m = c.modifiers.new("d", "DECIMATE"); m.ratio = .42 if base in CHILD else .5; bpy.context.view_layer.objects.active = c; bpy.ops.object.modifier_apply(modifier="d")
        PARTS.append((c, b))

# ------------------------------------------------------------------------------------------------ the player's own leg (GDD 19.9: kicks, stomps): two parts,
# joint at the origin, +X along the bone, +Z to the front (UAegisFPRigComponent::UpdateLeg); python args: ... <views> <out folder>
if len(ARGS) > 5:
    for name, a, b, use, front in (("SM_FP_Thigh", B["thigh_r"], B["calf_r"], ("thigh_r",), Vector((1, 0, 0))), ("SM_FP_Shin", B["calf_r"], B["foot_r"], ("calf_r", "foot_r", "ball_r"), Vector((BL.x - FT.x, BL.y - FT.y, 0)).normalized())):
        C = [o for o, w in PARTS if w in use and not o.name.startswith("holster")]; bpy.ops.object.select_all(action="DESELECT"); L = []
        for o in C:
            c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); c.select_set(True); L.append(c); idx = [MATS.index(c.data.materials[p.material_index].name.split(".")[0]) for p in c.data.polygons]; c.data.materials.clear()
            for n in MATS: c.data.materials.append(material(n))
            c.data.polygons.foreach_set("material_index", idx)
        bpy.context.view_layer.objects.active = L[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = name
        X = (b - a).normalized(); Z = (front - X * front.dot(X)).normalized(); Y = Z.cross(X); IN = Matrix((X, Y, Z)).to_4x4() @ Matrix.Translation(-a)
        F = Matrix.Diagonal((1, -1, 1, 1)); o.data.transform(Matrix.Scale(.01, 4) @ F @ IN @ F @ Matrix.Scale(100, 4)); print("LEG", name, "length %.2f" % (b - a).length); export(o, ARGS[5]); bpy.data.objects.remove(o)

# ------------------------------------------------------------------------------------------------ skin weights, one mesh, old size (1 m tall, scaled 1.9 in the levels)
for o in list(bpy.data.objects):
    if o.type == "MESH" and o not in [p for p, _ in PARTS]: bpy.data.objects.remove(o)
for o, w in PARTS:
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    if isinstance(w, str): o.vertex_groups.new(name=w).add(range(len(o.data.vertices)), 1.0, "REPLACE"); continue
    G = {b: o.vertex_groups.new(name=b) for b, _ in w}
    for v in o.data.vertices:
        z = v.co.z * 100
        if z <= w[0][1]: G[w[0][0]].add([v.index], 1, "REPLACE"); continue
        if z >= w[-1][1]: G[w[-1][0]].add([v.index], 1, "REPLACE"); continue
        for (a, za), (b, zb) in zip(w, w[1:]):
            if za <= z <= zb: q = (z - za) / (zb - za); G[a].add([v.index], 1 - q, "REPLACE"); G[b].add([v.index], q, "REPLACE")
for o, _ in PARTS:          # one order of the material slots
    names = [m.name.split(".")[0] for m in o.data.materials]; idx = [MATS.index(names[p.material_index]) for p in o.data.polygons]; o.data.materials.clear()
    for n in MATS: o.data.materials.append(material(n))
    o.data.polygons.foreach_set("material_index", idx)
print("BIG", sorted(((sum(len(q.vertices) - 2 for q in o.data.polygons), o.name) for o, _ in PARTS), reverse=True)[:14], sum(len(q.vertices) - 2 for o, _ in PARTS for q in o.data.polygons))
bpy.ops.object.select_all(action="DESELECT")
for o, _ in PARTS: o.select_set(True)
bpy.context.view_layer.objects.active = PARTS[0][0]; bpy.ops.object.join(); K = bpy.context.view_layer.objects.active; K.name = K.data.name = "SK_Kaelen"
print("KAELEN", len(K.data.polygons), "faces", K.dimensions[:])

if len(ARGS) > 3:
    V = {"front": ((330, -70, 120), (0, 0, 100), 62), "back": ((-330, 90, 130), (0, 0, 100), 62), "side": ((40, 330, 110), (0, 0, 100), 62), "head": ((62, 34, 186), (0, 0, 178), 62), "headf": ((78, -6, 180), (0, 0, 176), 62), "chest": ((120, 46, 150), (0, 0, 142), 62), "chestb": ((-120, 50, 152), (0, 0, 142), 62), "leg": ((150, 90, 70), (0, 20, 50), 62), "hand": ((70, 95, 175), (5, 76, 149), 62)}
    names = (ARGS[4] if len(ARGS) > 4 else "front,back,side,head,chest,leg").split(","); shoot(ARGS[3], [V[n] for n in names], (900, 1000), 16, .5)
if ARGS[2] != "-":
    K.data.transform(Matrix.Scale(100 / 1.9, 4)); K.parent = REF.arm; m = K.modifiers.new("a", "ARMATURE"); m.object = REF.arm; REF.arm.name = "root"          # the importer makes the root bone from this name
    bpy.ops.object.select_all(action="DESELECT"); K.select_set(True); REF.arm.select_set(True); bpy.context.view_layer.objects.active = REF.arm
    bpy.ops.export_scene.fbx(filepath=ARGS[2], use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", colors_type="LINEAR", axis_forward="-Z", axis_up="Y"); print("OK", ARGS[2])
