# GDD §21.10 (Karahan 23.12.2026) · SERAPHIM: a faceless knight of white enamel and gold over dark mail, on Kaelen's skeleton (all clips and body moves fit).
# Halo, skirt plates, sword and wings are separate (build_seraphim_props.py), Unreal moves them.
# blender -b --factory-startup --python build_seraphim.py -- <reference fbx> <arms blend> <out fbx or -> [png] [views]
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Kaelen"))
from suit_lib import *

ARGS = sys.argv[sys.argv.index("--") + 1:]
MATS = ["Shell", "Panel", "Steel", "Dark", "Rubber", "Accent", "Brass", "Glow"]
GOLD = (.92, .62, .22)
LOOK["Shell"] = ((.74, .72, .68), .05, .24, GOLD, 0); LOOK["Panel"] = ((.60, .59, .58), .15, .30, GOLD, 0); LOOK["Brass"] = ((.80, .47, .13), 1.0, .22, (1, .80, .45), 0); LOOK["Accent"] = LOOK["Brass"]
LOOK["Steel"] = ((.55, .55, .57), 1.0, .22, (.9, .9, .92), 0); LOOK["Dark"] = ((.10, .075, .035), 1.0, .34, (.7, .48, .2), 0); LOOK["Rubber"] = ((.030, .034, .050), .6, .46, (.10, .11, .14), 0); LOOK["Glow"] = ((.10, .45, 1.0), 0, .4, (.1, .45, 1), 14)
reset(); REF = Reference(ARGS[0]); B = REF.bone; PARTS = []
f = lambda *n: (lambda s: any(s.startswith(x) for x in n))


def out(k, bone, ao=2.2, both=None):
    o = k.done(ao=ao, rays=14, segments=1); PARTS.append((o, bone))
    if both:
        l = lambda n: n[:-2] + "_l"
        PARTS.append((mirror_to(o, (B[both[0]], B[both[1]]), (B[l(both[0])], B[l(both[1])])), l(bone)))


def sym(k, fn):
    n = len(k.solids); fn(); k.mirrored(k.solids[n:], 1)


class Tube(Surf):
    """a limb with given radii: r = fn(angle, t); angle 0 = front"""
    def __init__(self, A, B_, fn, front=(1, 0, 0)):
        self.A, self.B = Vector(A), Vector(B_); d = self.B - self.A; self.L = d.length; self.d = d = d.normalized(); q = Vector(front); self.f = (q - d * q.dot(d)).normalized(); self.s = d.cross(self.f); self.fn = fn
    def r(self, a, t): return self.fn(a, t)


class Dome(Ball):
    """a ball with its own radius function"""
    def __init__(self, C, fn, axis="y"): self.C = Vector(C); self.ax = axis; self.fix = None; self.fn = fn
    def r(self, a, t): return self.fn(a, t)


def rim(k, S, pts, off, r=.42, mat="Brass", close=False):
    """gold bead that follows a line on a surface"""
    P = [tuple(S.p(a, t, off)) for a, t in pts]
    if close: P.append(P[0])
    return k.sweep(P, r, mat, 8, steps=3)


def edge(lo, hi, n=5, a=0, t=0):
    """outline of a plate as a closed line, drawn in by a (degrees) and t"""
    lo = [(x, y + t) for x, y in lo]; hi = [(x, y - t) for x, y in hi]; q = lambda P: [(P[0][0] + (P[-1][0] - P[0][0]) * i / n, lerp(P, P[0][0] + (P[-1][0] - P[0][0]) * i / n)) for i in range(n + 1)]
    l, h = q(lo), q(hi); l[0], l[-1], h[0], h[-1] = [(p[0] + (a if i % 2 == 0 else -a), p[1]) for i, p in enumerate((l[0], l[-1], h[0], h[-1]))]; return l + h[::-1]


def knight(k, S, lo, hi, off=.3, th=1.6, mat="Shell", bead=.40, n=6, nt=6, step=8, lift=None, ch=.35):
    """white plate with a gold rim"""
    plate(k, S, lo, hi, off, th, mat, ch, step, nt, lift=lift)
    if bead: rim(k, S, edge(lo, hi, n), off - .12, bead, close=True)


# ------------------------------------------------------------------------------------------------ torso: broad breast, narrow waist
Z0, Z1 = 96.0, 162.0; zt = lambda z: (z - Z0) / (Z1 - Z0); zz = lambda L: [(a, zt(z)) for a, z in L]
PROF = [(96, 13.0, 16.4), (104, 12.8, 16.2), (112, 11.6, 14.0), (119, 11.6, 14.2), (127, 12.6, 15.6), (136, 14.6, 18.2), (145, 15.3, 20.4), (152, 14.4, 20.4), (158, 11.8, 17.6), (162, 9.0, 13.0)]


def trunk(a, t):
    z = Z0 + (Z1 - Z0) * t; c, s = abs(math.cos(a * D2R)), abs(math.sin(a * D2R)); d, w = lerp([(p[0], p[1]) for p in PROF], z), lerp([(p[0], p[2]) for p in PROF], z); front = math.cos(a * D2R) > 0
    if not front: d *= .93
    r = ((c / d) ** 2.35 + (s / w) ** 2.35) ** (-1 / 2.35)
    if front and 122 < z < 158: r += 1.5 * max(0, 1 - abs((a + 180) % 360 - 180) / 26) ** 1.5 * math.sin((z - 122) / 36 * math.pi)          # keel of the breast
    return r


T = Tube((-1, 0, Z0), (-1, 0, Z1), trunk); T.s = Vector((0, 1, 0))
CHEST, WAIST, HIP = "spine_05", [("pelvis", 110), ("spine_01", 119), ("spine_03", 126), ("spine_05", 134)], "pelvis"
k = Kit("suit", MATS, .1, 1); skin(k, T, zt(98), zt(137), -1.6, "Rubber", ribs=22, rib=.35, na=40); out(k, WAIST)
k = Kit("core", MATS, .1, 2); skin(k, T, zt(131), zt(160.5), -1.9, "Rubber", nt=18); out(k, CHEST)

k = Kit("chest", MATS, .16, 3); flute = lambda a, t: .55 * math.cos(a * D2R * 9) ** 2 * math.sin(math.pi * min(1, max(0, t))) ** .6
def chest():
    knight(k, T, zz([(1.2, 137.0), (12, 134.4), (34, 132.0), (58, 132.0), (80, 134)]), zz([(1.2, 152.4), (14, 155.2), (34, 157.0), (58, 155), (80, 147.5)]), .5, 2.4, bead=.5, n=9, nt=8, ch=.5)          # breast
    # feathers of gold that open from the sun to the shoulder
    for q0, q1, q2, rr in (((15, 146.6), (38, 149.6), (70, 147.4), .34), ((15, 144.8), (38, 146.2), (70, 142.6), .30), ((14.5, 143.0), (36, 142.6), (64, 138.4), .26), ((13, 141.4), (30, 139.4), (50, 135.4), .22)):
        rim(k, T, zz([((1 - u) ** 2 * q0[0] + 2 * u * (1 - u) * q1[0] + u * u * q2[0], (1 - u) ** 2 * q0[1] + 2 * u * (1 - u) * q1[1] + u * u * q2[1]) for u in [i / 6 for i in range(7)]]), .62, rr)
    knight(k, T, zz([(84, 135), (104, 133)]), zz([(84, 146), (104, 146)]), .1, 1.6, "Panel", .3, nt=5)
    knight(k, T, zz([(108, 134.5), (128, 130.5), (150, 128.5), (174, 131)]), zz([(108, 148), (124, 155.5), (150, 158), (174, 157)]), .4, 2.2, bead=.45, n=8, nt=8)                                                    # back
    # collar: two standing plates that open towards the throat
    knight(k, T, zz([(1.5, 150.6), (18, 154.4), (40, 156.8), (62, 156.0), (92, 154)]), zz([(1.5, 159.6), (30, 161.4), (62, 162.2), (92, 162)]), 1.1, 1.5, bead=.4, n=9, nt=5); rim(k, T, zz([(6, 154.4), (24, 157.8), (50, 159.4), (80, 158.4)]), 1.25, .22)
    # wing root: a tall gold almond with the light in it
    with frame_at(k, T, 152, zt(146.5), .3):
        al = lambda w, h: [(w * math.sin(TAU * i / 24), h * math.cos(TAU * i / 24) * (1 + .22 * abs(math.cos(TAU * i / 24)) ** 6)) for i in range(24)]
        o = k.prism(al(3.5, 8.6), -1.6, 1.9, "Brass", .5); k.cut(o, k.prism(al(2.0, 6.7), .7, 4, "Dark", keep=False)); k.prism(al(1.95, 6.6), .3, .95, "Glow", bevel=0); [k.box((1.25, 0, z), (.5, 3.9 - abs(z) * .35, .32), "Brass", .06) for z in (-4.4, -2.2, 0, 2.2, 4.4)]
sym(k, chest)
# gothic plackart over the belly, fluted
knight(k, T, zz([(-50, 122.6), (-24, 119.6), (0, 117.2), (24, 119.6), (50, 122.6)]), zz([(-50, 130.4), (-26, 133.2), (-9, 136.6), (0, 143.0), (9, 136.6), (26, 133.2), (50, 130.4)]), 1.1, 1.9, bead=.42, n=14, nt=8, step=4, lift=flute)
# the sun on the breastbone
with frame_at(k, T, 0, zt(147.6), 1.2):
    for i in range(16):
        a = TAU * i / 16; w, r = (.55, 6.4) if i % 2 == 0 else (.42, 4.9); d, n = Vector((0, math.sin(a), math.cos(a))), Vector((0, math.cos(a), -math.sin(a)))
        k.rings([[tuple(d * q + n * w * s + Vector((x, 0, 0))) for s, x in ((-1, -.9), (-1, .1), (0, .6), (1, .1), (1, -.9))] for q in (2.2, r * .6)] + [[tuple(d * r + n * .05 * s + Vector((x - .5, 0, 0))) for s, x in ((-1, -.9), (-1, 0), (0, .1), (1, 0), (1, -.9))]], "Brass", .05)
    k.lathe([(-1.4, 3.3), (.7, 3.3), (1.2, 2.9), (1.2, 2.2), (.6, 2.0), (.6, 0)], "Brass", (0, 0, 0), (1, 0, 0), 36, bevel=.08); k.ball((.75, 0, 0), 1.9, "Glow", 24, (.55, 1, 1))
for i in range(6):
    with frame_at(k, T, 180, zt(134 + i * 4.2), 1.0): k.prism(rnd([(-1.5, -2.2), (-2.2, .4), (0, 2.4), (2.2, .4), (1.5, -2.2), (0, -1.4)], .2), -2.0, .8 + .1 * i, "Brass", .3)
out(k, CHEST, 3.0)

for r, (z0, z1, bone) in enumerate(((128.0, 133.4, "spine_04"), (122.0, 127.6, "spine_03"), (116.0, 121.6, "spine_01"))):          # waist lames
    k = Kit("lame%d" % r, MATS, .12, 10 + r)
    def row():
        knight(k, T, zz([(38, z0 + .6), (66, z0), (92, z0 + .4)]), zz([(38, z1 - .4), (66, z1), (92, z1 - .4)]), .1 - .1 * r, 1.3, bead=.26, nt=3, n=5, ch=.25); knight(k, T, zz([(97, z0 + .4), (130, z0), (168, z0 - .8)]), zz([(97, z1 - .4), (130, z1), (168, z1 - .8)]), .1 - .1 * r, 1.3, bead=.26, nt=3, n=6, ch=.25)
    sym(k, row)
    with frame_at(k, T, 180, zt((z0 + z1) / 2), .1): k.prism(rnd([(-1.5, -2.2), (-2.1, .4), (0, 2.3), (2.1, .4), (1.5, -2.2), (0, -1.4)], .2), -1.6, .8, "Brass", .3)
    out(k, bone)

k = Kit("belt", MATS, .14, 20)
for i in range(16):          # gold links
    a = 11.25 + i * 22.5; plate(k, T, zz([(a - 10.4, 110.6), (a, 110.0), (a + 10.4, 110.6)]), zz([(a - 10.4, 114.4), (a, 115.0), (a + 10.4, 114.4)]), 1.0, 1.8, "Brass", .3, 7, nt=2); plate(k, T, zz([(a - 5, 111.9), (a + 5, 111.9)]), zz([(a - 5, 113.1), (a + 5, 113.1)]), 1.25, .6, "Shell", .15, 5, nt=1)
with frame_at(k, T, 0, zt(112.2), 1.4):
    k.prism([(5.0 * math.sin(TAU * i / 8) * (1 if i % 2 == 0 else .62), 5.4 * math.cos(TAU * i / 8) * (1 if i % 2 == 0 else .62)) for i in range(8)], -1.6, .9, "Brass", .35); k.ball((.9, 0, 0), 1.7, "Glow", 20, (.6, 1, 1)); k.ring((.9, 0, 0), (1, 0, 0), 1.7, 2.3, .8, "Brass", 24)
def hips():
    for j, (z0, z1, o) in enumerate(((104.2, 110.4, 1.2), (98.8, 105.0, 2.3))): knight(k, T, zz([(9, z0 + .4), (40, z0), (64, z0 + .4)]), zz([(9, z1), (64, z1)]), o, 1.4, bead=.32, nt=3, n=5); knight(k, T, zz([(69, z0 + .4), (96, z0), (122, z0 + .4)]), zz([(69, z1), (122, z1)]), o, 1.4, bead=.32, nt=3, n=5); knight(k, T, zz([(127, z0 + .4), (150, z0), (174, z0 + .4)]), zz([(127, z1), (174, z1)]), o, 1.4, bead=.32, nt=3, n=5)
sym(k, hips); out(k, HIP, 2.6)

k = Kit("neck", MATS, .08, 5); R = []
for i in range(43): z = 155 + i * .38; r = 5.5 - .5 * math.sin((z - 155) / 16 * math.pi) + .3 * abs(math.sin(i * math.pi / 4)); R.append([(-.6 + r * 1.05 * math.cos(TAU * j / 32), r * .95 * math.sin(TAU * j / 32), z) for j in range(32)])
k.rings(R, "Rubber", 0); NK = Tube((-.6, 0, 158), (-.2, 0, 170), lambda a, t: 6.9 - .5 * t)
for j in range(3): knight(k, NK, [(-150, .02 + j * .3), (0, -.06 + j * .3), (150, .02 + j * .3)], [(-150, .30 + j * .3), (0, .28 + j * .3), (150, .30 + j * .3)], .2 + .25 * (2 - j), 1.0, "Shell" if j != 1 else "Panel", .22, 12, 3, 10, ch=.2)
o = k.done(ao=1.6, rays=14, segments=1); PARTS.append((o, [("spine_05", 159), ("neck_01", 163), ("head", 169)]))

# ------------------------------------------------------------------------------------------------ helmet: no face, a keel of gold and a fan of light slits on both sides
def skull(a, t):
    d = Vector((math.cos(a * D2R) * math.cos(t * D2R), math.sin(a * D2R), math.cos(a * D2R) * math.sin(t * D2R))); z = d.z; w = 9.4 - (1.9 * min(1, max(0, -z)) if d.x > 0 else .4 * max(0, -z)); x = 11.6 if d.x > 0 else 11.2; h = 12.6 if z > 0 else 13.6
    r = 1 / math.sqrt((d.x / x) ** 2 + (d.y / w) ** 2 + (z / h) ** 2); return r + (1.5 * max(0, 1 - abs(a) / 22) ** 1.4 * max(0, math.cos((t + 8) * D2R)) if d.x > 0 else 0)
HC = Vector((1.8, 0, 178.6)); E = Dome(HC, skull)
k = Kit("helmet", MATS, .10, 30); k.rings([[tuple(E.p(a, 360 * i / 48, -1.3)) for i in range(48)] for a in range(-84, 85, 8)], "Dark", 0)
SL = [(6.0, -34, 16), (11.6, -29, 13), (17.2, -23, 10), (22.8, -16, 7)]          # slits: angle, from, to
def helm():
    # the mask is cut into staves by the slits
    ed = [2.2] + [q for a, _, _ in SL for q in (a - .95, a + .95)] + [44.0]
    for i in range(0, len(ed), 2):
        a0, a1 = ed[i], ed[i + 1]; plate(k, E, [(a0, lerp([(0, -74), (44, -58)], a0)), (a1, lerp([(0, -74), (44, -58)], a1))], [(a0, 33), (a1, lerp([(0, 33), (44, 27)], a1))], .1, 1.5, "Shell", .10, 4, nt=16)
    for a, t0, t1 in SL:
        plate(k, E, [(a - 1.0, t0), (a + 1.0, t0)], [(a - 1.0, t1), (a + 1.0, t1)], -.75, .5, "Glow", 0, 3, nt=8, bevel=0)
        for q0, q1 in ((lerp([(0, -74), (44, -58)], a), t0), (t1, 32.5)): plate(k, E, [(a - .98, q0), (a + .98, q0)], [(a - .98, q1), (a + .98, q1)], -.15, 1.0, "Brass", .05, 3, nt=5, bevel=.04)
        rim(k, E, [(a - 1.5, t0 - 1), (a, t0 - 3.4), (a + 1.5, t0 - 1)], .12, .17); rim(k, E, [(a - 1.5, t1 + 1), (a, t1 + 3.4), (a + 1.5, t1 + 1)], .12, .17)
    knight(k, E, [(47, -56), (64, -40)], [(47, 24), (64, 18)], .0, 1.2, "Panel", .22, nt=8, ch=.2)                                                                                  # cheek
    knight(k, E, [(7, 41), (30, 39), (50, 33), (64, 26)], [(7, 200), (34, 200), (54, 190), (64, 172)], .15, 1.4, bead=.26, n=8, nt=22, step=6)                                             # skull
    rim(k, E, [(16, 48), (26, 70), (22, 100), (12, 124)], .3, .2); rim(k, E, [(30, 46), (42, 74), (40, 108), (26, 140)], .3, .2)
    knight(k, E, [(6, 204), (34, 203), (58, 194)], [(6, 262), (30, 258), (50, 236)], .1, 1.3, "Panel", .24, nt=8)                                                                             # nape
    # a crown of rays over the brow
    for i, (a, h) in enumerate(((9, 9.6), (19, 7.4), (29, 5.6), (39, 4.2))):
        with frame_at(k, E, a, 37, .5): k.rings([[(x, y * w, z) for x, y in ((-.8, -1), (.45, -.55), (.7, 0), (.45, .55), (-.8, 1))] for z, w in ((-1.6, .5), (0, 1.25), (h * .55, .95), (h, .06))], "Brass", .06)
    # ear wing: three gold blades that sweep back and up
    c = Vector((.4, 9.0, 178.6)); k.lathe([(-2.4, 4.3), (.3, 4.3), (.9, 3.7), (.9, 2.7), (.3, 2.5), (.3, 0)], "Brass", tuple(c), (0, 1, 0), 32, bevel=.08); k.ball((c.x, c.y + .4, c.z), 1.7, "Glow", 20, (1, .5, 1))
    for i, (ang, ln, w) in enumerate(((44, 21, 3.4), (22, 18.5, 3.1), (0, 15, 2.8))):
        P = []
        for j in range(8):
            q = j / 7; b = math.radians(ang + 20 * q * q); s = 2.2 + ln * q; P.append((Vector((c.x - math.cos(b) * s, c.y - .3 + 4.6 * q ** 1.3 - i * .5, c.z + math.sin(b) * s)), w * (1 - q) ** .55 * (.75 + .5 * math.sin(q * 2.4)) + .05, Vector((math.sin(b), 0, math.cos(b)))))
        k.rings([[tuple(p + n * wd * u + Vector((0, y, 0)) * min(1, wd)) for u, y in ((-1, 0), (-.2, .55), (1, 0), (-.2, -.4))] for p, wd, n in P], "Brass" if i != 1 else "Shell", .05)
sym(k, helm)
plate(k, E, [(-6.6, 38), (0, 35), (6.6, 38)], [(-6.6, 202), (6.6, 202)], .5, 1.6, "Brass", .3, 3.3, nt=24); plate(k, E, [(-2.6, 60), (2.6, 60)], [(-2.6, 196), (2.6, 196)], 1.5, 1.4, "Shell", .3, 2.6, nt=20)          # comb
plate(k, E, [(-1.7, -76), (0, -78), (1.7, -76)], [(-1.7, 36), (0, 38), (1.7, 36)], .75, 2.0, "Brass", .3, 1.7, nt=20)                                                                    # keel
with frame_at(k, E, 0, 40, .9): k.prism([(0, -3.6), (-2.3, 0), (0, 5.4), (2.3, 0)], -1.2, .9, "Brass", .35); k.prism([(0, -1.9), (-1.1, 0), (0, 2.7), (1.1, 0)], .6, 1.3, "Glow", .2, bevel=0)
out(k, "head", 1.4)

# ------------------------------------------------------------------------------------------------ shoulders: three lames under a high plate
SH = B["upperarm_r"]; SHO = SH + Vector((.4, 1.6, -1.2)); O = Ball(SHO, None, axis="x", scale=(14.6, 15.4, 14.8))
k = Kit("pauldron_r", MATS, .16, 40)
for j, (t0, t1, off, w) in enumerate(((-2, 27, .0, 40), (22, 51, .7, 50), (46, 78, 1.4, 58))): knight(k, O, [(-w, t0 + 14), (-w * .5, t0 + 4), (0, t0), (w * .5, t0 + 4), (w, t0 + 14)], [(-w, t1 + 9), (0, t1), (w, t1 + 9)], off, 1.5, bead=.42, n=10, nt=6, step=9)
knight(k, O, [(-60, 84), (-34, 74), (0, 70), (34, 74), (60, 84)], [(-54, 118), (-34, 142), (0, 150), (34, 142), (54, 118)], 2.1, 1.8, bead=.5, n=12, nt=10, lift=lambda a, t: 1.5 * max(0, t - .55) ** 1.5 * 3)
rim(k, O, [(-40, 92), (-24, 84), (0, 82), (24, 84), (40, 92), (30, 112), (14, 118), (0, 104), (-14, 118), (-30, 112)], 2.35, .26, close=True)
with frame_at(k, O, 0, 92, 2.2): k.prism([(3.0 * math.sin(TAU * i / 8) * (1 if i % 2 == 0 else .5), 3.8 * math.cos(TAU * i / 8) * (1 if i % 2 == 0 else .5)) for i in range(8)], -.6, .8, "Brass", .25); k.ball((.8, 0, 0), .95, "Glow", 16, (.6, 1, 1))
# the wing that guards the neck
P = [(Vector((SHO.x + x, SHO.y - y, SHO.z + z)), h) for x, y, z, h in ((11.5, 7.5, 6.5, 1.0), (8, 9.2, 10.2, 4.6), (2, 10.0, 12.4, 7.2), (-4.5, 9.8, 12.0, 6.2), (-10.5, 8.2, 8.6, 2.6))]
k.rings([[tuple(p + Vector((0, y, z * h))) for y, z in ((.7, -.25), (.75, .5), (-.35, 1.0), (-.9, 1.0), (-.25, .4), (-.6, -.25))] for p, h in P], "Shell", .18); k.sweep([tuple(p + Vector((0, -.6, h * 1.0))) for p, h in P], .42, "Brass", 8, steps=4)
out(k, "clavicle_r", 3.0, both=("clavicle_r", "upperarm_r"))

# ------------------------------------------------------------------------------------------------ arms (straight out to the side): angle 0 = up, 90 = back on the right
EL, HA = B["lowerarm_r"], B["hand_r"]
UA = Tube(SH, EL, lambda a, t: 6.3 - 1.0 * t + .5 * math.sin(math.pi * t), (0, 0, 1)); FA = Tube(EL, HA, lambda a, t: lerp([(0, 5.6), (.22, 6.1), (.6, 5.1), (1, 4.0)], t), (0, 0, 1))
k = Kit("upperarm_r", MATS, .14, 42); skin(k, UA, .02, 1.0, -.7, "Rubber", ribs=16, rib=.3, na=28); k.ball(tuple(EL), 5.0, "Rubber", 24)
knight(k, UA, [(-112, .36), (0, .30), (112, .36)], [(-112, .80), (0, .86), (112, .80)], .3, 1.4, bead=.34, n=9, nt=6, step=14); rim(k, UA, [(-60, .44), (-30, .60), (0, .74), (30, .60), (60, .44)], .45, .24); plate(k, UA, [(122, .42), (238, .42)], [(122, .76), (238, .76)], .0, 1.2, "Panel", .25, 14, nt=4)
out(k, "upperarm_r", 2.2, both=("upperarm_r", "lowerarm_r"))
k = Kit("lowerarm_r", MATS, .14, 44); skin(k, FA, .0, 1.02, -.8, "Rubber", ribs=14, rib=.25, na=28)
OB = Ball(EL, None, axis="x", scale=(7.0, 7.4, 7.0))
# elbow: a cup and a shell of rays on its back
back = Vector((-1, 0, 0)); d = (HA - EL).normalized(); up = Vector((0, 0, 1))
with k.at(tuple(EL), axes=((-1, 0, 0), (0, 1, 0), (0, 0, -1))):          # x = backwards
    CU = Ball((0, 0, 0), None, axis="y", scale=(7.6, 6.6, 7.0)); knight(k, CU, [(-58, -52), (0, -58), (58, -52)], [(-58, 52), (0, 58), (58, 52)], .2, 1.5, bead=.36, n=8, nt=8, step=12)
    for i in range(7):
        a = math.radians(-54 + 18 * i); u = Vector((.35, 0, 1)).normalized() if False else Vector((0, math.sin(a), 0)); D_ = Vector((math.cos(a) * .75, math.sin(a), 0)).normalized(); n = Vector((0, 0, 1)); L_ = 10.8 if i % 2 else 13.2; w = 1.25
        k.rings([[tuple(D_ * q + n * w * wq * s + Vector((-D_.y, D_.x, 0)) * h) for s, h in ((-1, 0), (0, .55), (1, 0), (0, -.55))] for q, wq in ((5.6, .9), (L_ * .7, 1.0), (L_, .08))], "Brass", .05)
knight(k, FA, [(-150, .20), (-90, .12), (0, .10), (90, .12), (150, .20)], [(-150, .90), (0, .93), (150, .90)], .2, 1.5, bead=.36, n=12, nt=8, step=14, lift=lambda a, t: .7 * max(0, 1 - abs(a) / 16)); plate(k, FA, [(158, .2), (202, .2)], [(158, .88), (202, .88)], -.1, 1.0, "Panel", .2, 12, nt=5)
rim(k, FA, [(-70, .22), (-50, .44), (-22, .62), (0, .80), (22, .62), (50, .44), (70, .22)], .4, .26); rim(k, FA, [(-40, .20), (-20, .34), (0, .50), (20, .34), (40, .20)], .4, .22)
CF = Tube(FA.at(.84), FA.at(1.06), lambda a, t: 4.8 + 2.0 * t * t, (0, 0, 1)); knight(k, CF, [(-165, 0), (0, 0), (165, 0)], [(-165, .7), (0, 1.0), (165, .7)], .2, 1.0, bead=.38, n=14, nt=4, step=14)          # flared cuff
out(k, "lowerarm_r", 2.2, both=("lowerarm_r", "hand_r"))

# ------------------------------------------------------------------------------------------------ legs
TH = Tube(B["thigh_r"], B["calf_r"], lambda a, t: lerp([(0, 9.3), (.3, 9.0), (.7, 7.4), (1, 6.4)], t) * (1 + .05 * math.cos(a * D2R)))
def calf(a, t): return lerp([(0, 6.0), (.2, 6.5), (.45, 6.3), (.75, 4.9), (1, 4.6)], t) + (1.5 * math.sin(math.pi * min(1, t / .62)) if t < .62 else 0) * max(0, -math.cos(a * D2R))
SK = Tube(B["calf_r"], B["foot_r"], calf); KN = B["calf_r"]
k = Kit("thigh_r", MATS, .16, 50); skin(k, TH, -.10, .99, lambda t: -1.1 - max(0, .10 - t) * 26, "Rubber", ribs=26, rib=.3, na=32)
knight(k, TH, [(-78, .18), (-30, .12), (10, .10), (60, .08), (100, .14)], [(-78, .74), (-30, .84), (0, .88), (30, .84), (100, .72)], .2, 1.6, bead=.4, n=10, nt=10, lift=lambda a, t: .9 * max(0, 1 - abs(a) / 14)); knight(k, TH, [(110, .16), (180, .20), (270, .20)], [(110, .66), (180, .66), (270, .66)], .0, 1.4, "Panel", .3, n=9, nt=7, step=12)
rim(k, TH, [(-52, .24), (-34, .50), (-10, .74), (0, .80), (10, .74), (34, .50), (52, .24)], .4, .28); rim(k, TH, [(-26, .22), (-12, .42), (0, .54), (12, .42), (26, .22)], .45, .24)
out(k, "thigh_r", 2.6, both=("thigh_r", "calf_r"))
k = Kit("calf_r", MATS, .16, 60); skin(k, SK, -.03, .98, -1.1, "Rubber", ribs=20, rib=.25, na=30); k.ball(tuple(KN + Vector((-.3, 0, 0))), 5.6, "Rubber", 24)
knight(k, SK, [(-86, .20), (-36, .12), (0, .10), (36, .12), (86, .20)], [(-86, .84), (0, .92), (86, .84)], .2, 1.7, bead=.4, n=12, nt=12, lift=lambda a, t: 1.5 * max(0, 1 - abs(a) / 15)); knight(k, SK, [(96, .14), (180, .12), (264, .14)], [(96, .82), (180, .80), (264, .82)], .1, 1.5, "Panel", .3, n=10, nt=9, step=12)
rim(k, SK, [(-56, .24), (-40, .46), (-18, .66), (0, .84), (18, .66), (40, .46), (56, .24)], .42, .26); rim(k, SK, [(-28, .20), (-13, .34), (0, .46)], .45, .22); rim(k, SK, [(28, .20), (13, .34), (0, .46)], .45, .22)
KB = Ball(KN + Vector((0, 0, .6)), None, axis="y", scale=(8.6, 7.0, 8.4))          # knee cup with lames and a fan on the outside
knight(k, KB, [(-56, -34), (0, -44), (56, -34)], [(-56, 34), (0, 46), (56, 34)], .3, 1.5, bead=.4, n=10, nt=9, step=11, lift=lambda a, t: 1.2 * max(0, 1 - abs(a) / 16)); knight(k, KB, [(-46, 42), (0, 52), (46, 42)], [(-46, 66), (0, 78), (46, 66)], -.4, 1.2, bead=.28, n=8, nt=4, step=11); knight(k, KB, [(-46, -66), (0, -78), (46, -66)], [(-46, -42), (0, -52), (46, -42)], -.4, 1.2, bead=.28, n=8, nt=4, step=11)
for i in range(6):
    a = math.radians(-50 + 20 * i + 90 * 0); D_ = Vector((-.45 - .5 * math.cos(a), .42, math.sin(a) * 1.0)).normalized(); L_ = 10.4 if i in (2, 3) else 8.6; n = Vector((0, 1, 0)); n = (n - D_ * n.dot(D_)).normalized(); w = D_.cross(n); C0 = KN + Vector((1.6, 5.2, .6))
    k.rings([[tuple(C0 + D_ * q + w * 1.35 * wq * s + n * h) for s, h in ((-1, 0), (0, .5), (1, 0), (0, -.5))] for q, wq in ((1.4, .5), (L_ * .62, 1.0), (L_, .06))], "Brass", .05)
k.lathe([(-1.0, 3.0), (.7, 3.0), (1.2, 2.4), (1.2, 1.2), (1.6, 0)], "Brass", (KN.x + 1.6, KN.y + 6.0, KN.z + .6), (0, 1, 0), 28, bevel=.08)
AN = Tube(SK.at(.86), SK.at(1.02), lambda a, t: 5.0 + 1.0 * t); knight(k, AN, [(-170, .0), (0, 0), (170, .0)], [(-170, .7), (0, .95), (170, .7)], .3, 1.1, bead=.32, n=14, nt=4, step=14)
out(k, "calf_r", 2.6, both=("calf_r", "foot_r"))

FT, BL = B["foot_r"], B["ball_r"]; yaw = math.degrees(math.atan2(BL.y - FT.y, BL.x - FT.x)); L = math.hypot(BL.y - FT.y, BL.x - FT.x)
def sec(x, w, z0, z1, p=2.6, n=28, cy=0): return [(x, cy + w * math.copysign(abs(math.cos(t)) ** (2 / p), math.cos(t)), (z0 + z1) / 2 + (z1 - z0) / 2 * math.copysign(abs(math.sin(t)) ** (2 / p), math.sin(t))) for t in [TAU * i / n for i in range(n)]]
def hoop(x, w, z, tl=0.0, n=14): return [(x - tl * abs(math.sin(a)) ** 1.5 * 1.0, w * math.sin(a), .9 + (z - .9) * max(0, math.cos(a)) ** .75) for a in [math.radians(-90 + 180 * i / n) for i in range(n + 1)]]
def lame(k, x0, w0, z0, x1, w1, z1, mat="Shell", th=.55):
    """one hoop of a sabaton: overlaps the next one, gold front edge"""
    A, C_ = hoop(x0, w0, z0, 1.4), hoop(x1, w1, z1, 1.4); ins = lambda H_, q: [(x, y * (1 - q / 5), max(.9, z - q)) for x, y, z in H_]
    k.rings([A, C_, ins(C_, th), ins(A, th)], mat, .08, close=False, caps=False, loop=True) if False else k.rings([a + b[::-1] for a, b in ((A, ins(A, th)), (C_, ins(C_, th)))], mat, .08); k.sweep(C_, .26, "Brass", 6, steps=2)
k = Kit("foot_r", MATS, .15, 70)
with k.at((FT.x, FT.y, 0), (0, 0, yaw)):
    k.rings([sec(x, w, 1.2, z) for x, w, z in ((-7.6, 3.0, 8.0), (-6.4, 4.1, 12.5), (-2, 4.5, 16.0), (3.2, 4.5, 14.6), (7, 4.5, 10.8), (L + 1.5, 4.7, 8.0))], "Rubber", .2); k.prism(rnd([(-8.8, 3.0), (-8.2, 4.8), (L, 5.4), (L + .4, 0), (L + .4, -5.4), (-8.2, -4.8), (-8.8, -3.0)], .8), 0, 1.7, "Dark", .3, plane="xy")
    for x0, w0, z0, x1, w1, z1 in ((-3.0, 5.4, 17.2, 2.6, 5.4, 16.4), (1.8, 5.35, 15.9, 5.8, 5.4, 13.6), (5.0, 5.35, 13.0, 9.0, 5.5, 11.0), (8.2, 5.4, 10.5, L + 1.4, 5.6, 9.4)): lame(k, x0, w0, z0, x1, w1, z1)
    k.rings([[(x, y * w, z) for x, y, z in [(-9.6 + 5.0 * abs(math.sin(a)) ** 2, math.sin(a), 0) for a in [math.radians(-86 + 172 * i / 12) for i in range(13)]] + [(-8.4 + 4.0 * abs(math.sin(a)) ** 2, math.sin(a) * .84, 0) for a in [math.radians(86 - 172 * i / 12) for i in range(13)]]] for z, w in ((1.4, 5.2), (6.5, 5.5), (13.0, 5.0))], "Shell", .15)
    k.rings([[(-9.0 - s * .1 - 5.0 * q, y * (1 - q) * .8, 7.6 + z * (1 - q * .9) + q * 1.2) for y, z in ((-1, 0), (0, 1.4), (1, 0), (0, -1.4))] for q, s in ((0, 0), (.5, 1), (.98, 2))], "Brass", .05)          # spur
out(k, "foot_r", 2.2, both=("foot_r", "ball_r"))
k = Kit("ball_r", MATS, .15, 75)
with k.at((BL.x, BL.y, 0), (0, 0, yaw)):
    k.rings([sec(x, w, 1.0, z) for x, w, z in ((-2.4, 4.6, 7.6), (3, 4.4, 6.4), (8, 3.0, 4.6), (11.0, 1.2, 3.0))], "Rubber", .2); k.prism(rnd([(-.4, 5.4), (5, 5.0), (10.0, 2.6), (14.6, 0), (10.0, -2.6), (5, -5.0), (-.4, -5.4)], .8), 0, 1.7, "Dark", .3, plane="xy")
    lame(k, -1.0, 5.5, 9.0, 3.6, 5.2, 7.8); k.rings([hoop(x, w, z, 0) + [(x, y * .85, max(.9, zz_ - .8)) for x, y, zz_ in hoop(x, w * .98, z, 0)][::-1] for x, w, z in ((2.8, 5.0, 7.5), (7.0, 4.0, 6.2), (11.0, 2.2, 4.4), (14.8, .5, 2.4))], "Shell", .08); k.sweep([(3.2, 0, 7.9), (8, 0, 6.2), (12, 0, 4.0), (15.2, 0, 2.2)], .5, "Brass", 8, steps=3)
out(k, "ball_r", 2.0, both=("ball_r", "ball_r"))

# ------------------------------------------------------------------------------------------------ hands: the pieces of the first-person view, laid on the bones
with bpy.data.libraries.load(ARGS[1]) as (src, dst): dst.objects = [n for n in src.objects if n.startswith("SM_FPArm_") and not any(x in n for x in ("shoulder", "arm_r"))]
for o in dst.objects: print("HAND", o.name) if "hand" in o.name else None
FL = {"index": (4.32, 2.24, 2.15), "middle": (4.18, 2.88, 2.2), "ring": (3.66, 2.86, 2.1), "pinky": (2.58, 2.15, 1.85), "thumb": (4.25, 3.48, 2.35)}
for o in dst.objects:
    base = o.name[9:].split(".")[0][:-2]
    if "twist" in base or "arm" in base: continue
    for sd in ("_r", "_l"):
        b = base + sd; s = 1 if sd == "_r" else -1; a = B[b]
        if base == "hand": ln = 10.5; d = B["middle_01" + sd] - a
        else:
            fi, i = base.split("_"); i = int(i); ln = FL[fi][i - 1]; d = (B["%s_0%d%s" % (fi, i + 1, sd)] - a) if i < 3 else (a - B["%s_0%d%s" % (fi, i - 1, sd)]); d = d * (ln / d.length) if i == 3 else d
        g = min(1.25, max(.85, d.length / ln)); X = -d.normalized(); down = Vector((0, 0, -1))
        if base.startswith("thumb"): down = Vector((-.80, -.20 * s, -.55))
        Y = (down - X * down.dot(X)).normalized(); Z = X.cross(Y); Z = Z if s > 0 else -Z
        M = Matrix((X * g, Y, Z)).transposed().to_4x4(); M = Matrix.Translation(a) @ M; F_ = Matrix.Diagonal((1, -1, 1, 1)); CM = Matrix.Scale(100, 4); IM = Matrix.Scale(.01, 4)
        c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); c.data.transform(IM @ F_ @ M @ F_ @ CM)
        if M.determinant() < 0: c.data.flip_normals()
        m = c.modifiers.new("d", "DECIMATE"); m.ratio = .42 if base == "hand" else .5; bpy.context.view_layer.objects.active = c; bpy.ops.object.modifier_apply(modifier="d"); PARTS.append((c, b))

# ------------------------------------------------------------------------------------------------ join, weights, out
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
for o, _ in PARTS:
    names = [m.name.split(".")[0] for m in o.data.materials]; idx = [MATS.index(names[p.material_index]) if names[p.material_index] in MATS else 0 for p in o.data.polygons]; o.data.materials.clear()
    for n in MATS: o.data.materials.append(material(n))
    o.data.polygons.foreach_set("material_index", idx)
bpy.ops.object.select_all(action="DESELECT")
for o, _ in PARTS: o.select_set(True)
bpy.context.view_layer.objects.active = PARTS[0][0]; bpy.ops.object.join(); K = bpy.context.view_layer.objects.active; K.name = K.data.name = "SK_Boss_Seraphim"
print("SERAPHIM", len(K.data.polygons), "faces", len(K.vertex_groups), "bones")
if len(ARGS) > 3:
    V = {"front": ((330, -60, 118), (0, 0, 100), 58), "back": ((-330, 90, 130), (0, 0, 100), 58), "head": ((66, 30, 184), (2, 0, 179), 55), "headf": ((86, 0, 181), (2, 0, 179), 55), "headb": ((-60, 50, 190), (0, 0, 179), 55), "chest": ((120, 34, 150), (0, 0, 138), 55), "leg": ((130, 100, 60), (0, 20, 45), 50), "foot": ((60, 70, 30), (4, 28, 12), 55), "arm": ((70, 70, 190), (0, 50, 150), 50), "backc": ((-110, 60, 160), (0, 0, 138), 50)}
    names = (ARGS[4] if len(ARGS) > 4 else "front,back,head,chest").split(","); shoot(ARGS[3], [V[n] for n in names], (900, 1000), 24, .5)
if ARGS[2] != "-":
    K.data.transform(Matrix.Scale(100 / 1.9, 4)); K.parent = REF.arm; m = K.modifiers.new("a", "ARMATURE"); m.object = REF.arm; REF.arm.name = "root"
    bpy.ops.object.select_all(action="DESELECT"); K.select_set(True); REF.arm.select_set(True); bpy.context.view_layer.objects.active = REF.arm
    bpy.ops.export_scene.fbx(filepath=ARGS[2], use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", colors_type="LINEAR", axis_forward="-Z", axis_up="Y"); print("EXPORT", ARGS[2])
