# GDD §21.9 KOLOS (Karahan 23.12.2026) · the colossus of Chapter 3: a pharaoh of forged iron and brass, half buried in red rock.
# Own model. Every moving piece is its own rigid mesh round its own pivot; the game moves them (AAegisKolos). Unreal space in cm: x = the way he
# looks, y = his right, z = up. LAYOUT = where the pivot of a piece sits on its parent when he stands upright (written to kolos_layout.json).
# blender --background --factory-startup --python build_kolos.py -- <out folder> [preview.png|-] [part,part,...]
import bpy, sys, os, math, json, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hs_lib as H
from hs_lib import Kit, Vector, Matrix, TAU
from mathutils import noise

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT, PNG, ONLY = ARGS[0], (ARGS[1] if len(ARGS) > 1 else "-"), (ARGS[2].split(",") if len(ARGS) > 2 else None)
H.reset()
H.LOOK.update({   # colour, metallic, roughness, worn edge, glow
    "Iron": ((0.050, 0.043, 0.038), 0.85, 0.55, (0.30, 0.25, 0.21), 0), "Brass": ((0.42, 0.24, 0.075), 1.0, 0.38, (0.78, 0.55, 0.26), 0),
    "Steel": ((0.30, 0.30, 0.30), 1.0, 0.24, (0.65, 0.64, 0.62), 0), "Dark": ((0.014, 0.012, 0.011), 0.6, 0.6, (0.09, 0.075, 0.06), 0),
    "Stone": ((0.30, 0.115, 0.055), 0.0, 0.92, (0.50, 0.24, 0.13), 0), "Fire": ((1.0, 0.10, 0.015), 0.0, 0.5, (1.0, 0.10, 0.015), 7.0), "Eye": ((1.0, 0.02, 0.008), 0.0, 0.4, (1.0, 0.02, 0.008), 14.0)})
MATS = ["Iron", "Brass", "Steel", "Dark", "Stone", "Fire", "Eye"]
BEV, DONE, rnd = 4.0, {}, random.Random(39)
clamp = lambda v, a=0.0, b=1.0: max(a, min(b, v))
lerp = lambda a, b, t: a + (b - a) * t
S01 = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(clamp((v - a) / (b - a)))


def curve(pts):
    """smooth curve through (z, value, value ...) rows"""
    def f(z):
        if z <= pts[0][0]: return pts[0][1:]
        for i in range(len(pts) - 1):
            if z <= pts[i + 1][0]:
                t = (z - pts[i][0]) / (pts[i + 1][0] - pts[i][0]); p = [pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]]
                return tuple(.5 * (2 * p[1][k] + (p[2][k] - p[0][k]) * t + (2 * p[0][k] - 5 * p[1][k] + 4 * p[2][k] - p[3][k]) * t * t + (3 * p[1][k] - p[0][k] - 3 * p[2][k] + p[3][k]) * t ** 3) for k in range(1, len(p[0])))
        return pts[-1][1:]
    return f


def body(pts, n=2.6):
    """closed body: rows (z, centre x, centre y, half depth x, half width y); the point at angle a (0 = front, 90 = his right) and height z"""
    f = curve(pts)
    def s(a, z):
        cx, cy, rx, ry = f(z); c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        return Vector((cx + rx * math.copysign(abs(c) ** (2 / n), c), cy + ry * math.copysign(abs(q) ** (2 / n), q), z))
    return s


def nrm(s, a, z, da=0.6, dz=4.0):
    u, v = s(a + da, z) - s(a - da, z), s(a, z + dz) - s(a, z - dz); m = u.cross(v); return m.normalized() if m.length > 1e-6 else Vector((0, 0, 1))


def plate(k, s, a0, a1, z0, z1, th, mat, lift=0.0, na=None, nz=None, bevel=None, skew=0.0, bow=0.0, sink=14.0):
    """armour plate over a body: angles a0..a1, heights z0..z1 (skew = the a1 side is higher, bow = the middle is higher)"""
    na = na or max(2, int(abs(a1 - a0) / 7)); nz = nz or max(1, int(abs(z1 - z0) / 110)); R = []
    for j in range(nz + 1):
        o, i = [], []
        for q in range(na + 1):
            t = q / na; a = lerp(a0, a1, t); z = lerp(z0, z1, j / nz) + skew * t + bow * (1 - (2 * t - 1) ** 2); p, n = s(a, z), nrm(s, a, z); o.append(tuple(p + n * (lift + th))); i.append(tuple(p + n * (lift - sink)))
        R.append(o + i[::-1])
    return k.rings(R, mat, bevel)


def rivets(k, s, line, off, r=9.0, mat="Iron", h=6.0):
    for a, z in line: p, n = s(a, z), nrm(s, a, z); k.bolt(p + n * off, n, r, h, mat, False)


def open_skin(k, s, zs, hole, mat="Dark", step=5):
    """inner body as a skin; hole(point) -> no face there"""
    bm = H.bmesh.new(); V = [[bm.verts.new(s(a, z)) for a in range(0, 360, step)] for z in zs]; n = len(V[0])
    for i in range(len(zs) - 1):
        for j in range(n):
            q = [V[i][j], V[i][(j + 1) % n], V[i + 1][(j + 1) % n], V[i + 1][j]]
            if not hole(sum((v.co for v in q), Vector()) / 4): bm.faces.new(q)
    for l in (V[0], V[-1]): bm.faces.new(l)
    return k._obj(bm, mat, 0.0)


def row(a0, a1, z0, z1, n): return [(lerp(a0, a1, i / (n - 1)), lerp(z0, z1, i / (n - 1))) for i in range(n)]


def rim(k, s, a0, a1, z0, z1, off, r=9.0, n=(6, 4), da=2.2, dz=22.0, mat="Iron"):
    """rivets round the edge of a plate"""
    d = da if a1 > a0 else -da; e = dz if z1 > z0 else -dz
    rivets(k, s, row(a0 + d, a1 - d, z0 + e, z0 + e, n[0]) + row(a0 + d, a1 - d, z1 - e, z1 - e, n[0]) + row(a0 + d, a0 + d, z0 + e, z1 - e, n[1])[1:-1] + row(a1 - d, a1 - d, z0 + e, z1 - e, n[1])[1:-1], off, r, mat)


def strip(k, s, line, w, th, off, mat="Brass", sub=5):
    """raised band along (angle, height) points"""
    P = []
    for i in range(len(line) - 1): P += [(lerp(line[i][0], line[i + 1][0], t / sub), lerp(line[i][1], line[i + 1][1], t / sub)) for t in range(sub)]
    P.append(line[-1]); Q = [s(*p) for p in P]; R = []
    for i, p in enumerate(P):
        n = nrm(s, *p); d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); c = n.cross(d); b = Q[i] + n * off
        R.append([tuple(b - c * w / 2 - n * 5), tuple(b - c * w / 2 + n * th), tuple(b + c * w / 2 + n * th), tuple(b + c * w / 2 - n * 5)])
    return k.rings(R, mat, 2.0)


def crust(k, s, a0, a1, z0, z1, th, seed, lift=0.0, na=46, nz=34):
    """red rock that is still stuck to him: broken blocks in layers that run out to nothing at a ragged edge"""
    R = []; q0 = Vector((seed, seed * .37, seed * 1.9))
    for j in range(nz + 1):
        o, i = [], []
        for q in range(na + 1):
            u, v = q / na, j / nz; a, z = lerp(a0, a1, u), lerp(z0, z1, v); p, n = s(a, z), nrm(s, a, z); w = p / 150.0 + q0
            lay = (p.z + 46 * noise.noise(w * .8)) / 74.0; f = lay - math.floor(lay); L = math.floor(lay); d, pts = noise.voronoi(Vector((p.x / 120, p.y / 120, L * 1.37)) + q0); cell = noise.cell(pts[0] * 7.3); crack = S01(0, .11, d[1] - d[0])
            edge = min(u, 1 - u) * 2.6, min(v, 1 - v) * 2.6; e = min(edge) + .9 * noise.noise(w * .9) + .35 * noise.noise(w * 2.7) - .05
            h = -20 if e < .06 else th * (.38 + .75 * cell) * S01(0, .5, e) ** .5 * (.55 + .45 * crack) * (1 - .45 * S01(.80, .93, f) * (1 - S01(.95, 1, f))) + 7 * noise.noise(w * 6)
            o.append(tuple(p + n * (lift + h - 4))); i.append(tuple(p + n * (lift - 40)))
        R.append(o + i[::-1])
    return k.rings(R, "Stone", 0.0)


def gear(k, c, d, r, teeth, w, mat, hub=.26, spokes=5, tooth=None, axes=None):
    """spoked gear round axis d"""
    d = Vector(d).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); v = d.cross(u); t = tooth or r * .13
    pt = lambda q, a, h: tuple(Vector(c) + (u * math.cos(a) + v * math.sin(a)) * q + d * h); P = []
    for i in range(teeth):
        for f, q in ((-.27, r - t), (-.15, r), (.15, r), (.27, r - t)): P.append((q, (i + f) / teeth * TAU))
    k.rings([[pt(q, a, -w / 2) for q, a in P], [pt(q, a, w / 2) for q, a in P], [pt(r * .74, a, w / 2) for q, a in P], [pt(r * .74, a, -w / 2) for q, a in P]], mat, 2.0, loop=True)
    k.ring(c, d, r * .70, r * .76, w * 1.25, "Brass", 48); k.lathe([(-w * .8, 0), (-w * .8, r * hub * .8), (-w * .55, r * hub), (w * .55, r * hub), (w * .8, r * hub * .8), (w * .8, 0)], mat, c, d, 28)
    k.lathe([(w * .7, 0), (w * .7, r * hub * .5), (w * 1.1, r * hub * .42), (w * 1.1, 0)], "Steel", c, d, 24)
    for i in range(spokes):
        a = i / spokes * TAU; x = u * math.cos(a) + v * math.sin(a); y = d.cross(x)
        with k.at(tuple(c), axes=(tuple(x), tuple(y), tuple(d))): k.rings([[(r * hub * .7, -r * .10, -w * .32), (r * hub * .7, r * .10, -w * .32), (r * hub * .7, r * .10, w * .32), (r * hub * .7, -r * .10, w * .32)], [(r * .73, -r * .055, -w * .25), (r * .73, r * .055, -w * .25), (r * .73, r * .055, w * .25), (r * .73, -r * .055, w * .25)]], mat, 3.0)
    for i in range(10): k.bolt(pt(r * hub * .78, i / 10 * TAU, w * .55), d, r * .022, r * .02, "Steel")


def pipe(k, pts, r, mat="Dark", rings=0):
    k.sweep(pts, r, mat, 14, steps=8); P = [Vector(p) for p in pts]
    for i in range(rings):
        t = (i + .5) / rings * (len(P) - 1); j = int(t); a, b = P[j], P[min(j + 1, len(P) - 1)]
        if (b - a).length > 1: k.ring(tuple(a.lerp(b, t - j)), tuple(b - a), r * .8, r * 1.28, r * .7, "Brass", 20)


def finish(k, o_ao=130.0): o = k.done(ao=o_ao, rays=16, smooth=38); DONE[k.name] = o; H.export(o, OUT); return o
def kit(n, seed=1): return Kit("SM_Kolos_" + n, MATS, BEV, seed)


# ============================================================================================================================ head
HEAD = [(-10, 20, 0, 250, 170), (90, 40, 0, 330, 215), (260, 40, 0, 385, 292), (430, 30, 0, 400, 330), (590, 15, 0, 415, 335), (740, 0, 0, 385, 322), (850, -20, 0, 300, 262), (930, -30, 0, 150, 140)]


def head():
    k = kit("Head", 3); s = body(HEAD, 2.35); core = body([(z, x, y, a * .86, b * .86) for z, x, y, a, b in HEAD], 2.3); half = []
    N = lambda f: half.append((len(k.solids), f(), len(k.solids)))[0] if False else f()
    # skull behind the mask
    k.rings([[tuple(core(a, z)) for a in range(0, 360, 10)] for z in range(-5, 921, 60)], "Dark", 0.0)
    b = len(k.solids)
    # forehead, in two leaves with the split between them; the split runs down over the nose
    plate(k, s, 2.2, 40, 610, 800, 34, "Iron", 6, 7, 3, skew=-6); plate(k, s, 41.5, 84, 604, 790, 26, "Iron", 2, 6, 3)
    rim(k, s, 41.5, 84, 604, 790, 27, 8, (6, 3)); rivets(k, s, row(5, 37, 786, 780, 5), 38, 8)
    # brow: a heavy ledge that falls to the middle, the look comes from under it
    k.rings([[(418, 14, 566), (478, 14, 560), (486, 14, 604), (430, 14, 650)], [(410, 110, 572), (468, 118, 578), (472, 118, 628), (412, 110, 668)], [(330, 232, 604), (384, 262, 618), (380, 262, 668), (322, 232, 694)], [(180, 318, 600), (206, 362, 612), (204, 360, 668), (176, 318, 690)], [(40, 334, 580), (44, 384, 588), (44, 382, 648), (40, 334, 672)]], "Iron", 5)
    k.rings([[(470, 16, 604), (492, 16, 606), (488, 16, 626), (468, 16, 628)], [(462, 120, 628), (482, 122, 632), (478, 122, 650), (458, 120, 650)], [(374, 262, 664), (392, 270, 668), (388, 270, 686), (370, 262, 686)], [(196, 358, 664), (206, 372, 668), (204, 372, 686), (194, 358, 686)]], "Brass", 2)
    # nose: one half of a wedge
    k.rings([[(440, 5, 556), (446, 34, 552), (392, 58, 556), (370, 5, 556)], [(470, 5, 470), (470, 40, 462), (396, 70, 470), (370, 5, 470)], [(506, 5, 372), (500, 52, 366), (402, 88, 374), (370, 5, 372)], [(470, 5, 338), (464, 46, 334), (398, 76, 344), (370, 5, 338)]], "Iron", 4)
    # cheek: the big plate under the eye, folded along the cheekbone
    k.rings([[(408, 74, 452), (424, 82, 418), (404, 92, 330), (396, 104, 262), (356, 96, 262), (350, 74, 452)], [(376, 196, 470), (404, 206, 432), (388, 196, 330), (366, 182, 236), (320, 170, 240), (320, 190, 470)], [(268, 300, 498), (290, 324, 462), (276, 306, 340), (262, 268, 214), (214, 244, 220), (214, 280, 498)], [(110, 344, 520), (112, 370, 486), (110, 350, 350), (106, 296, 200), (70, 270, 208), (70, 316, 520)]], "Iron", 5)
    k.rings([[(426, 78, 426), (438, 82, 414), (432, 86, 392), (414, 86, 392)], [(406, 206, 444), (420, 212, 430), (412, 208, 400), (394, 200, 402)], [(294, 324, 474), (306, 332, 458), (300, 326, 424), (282, 316, 428)], [(116, 370, 498), (122, 378, 482), (120, 372, 448), (108, 362, 452)]], "Brass", 2)
    for i in range(5): t = i / 4; k.bolt((lerp(392, 262, t), lerp(112, 292, t), lerp(292, 250, t)), (1, .5 + t * .6, 0), 8, 6, "Iron", False)
    # upper lip with the seats of the grille bars
    k.rings([[(372, 4, 262), (424, 4, 254), (424, 4, 222), (372, 4, 218)], [(352, 112, 262), (404, 122, 252), (402, 122, 220), (350, 112, 216)], [(270, 206, 226), (312, 226, 214), (308, 226, 184), (266, 206, 180)]], "Brass", 3)
    # eye: a slanted slit between two heavy lids, dark behind it
    k.rings([[(330 - 70 * u, lerp(40, 290, u), lerp(440, 480, u)) for u in (0, .33, .66, 1)] + [(330 - 70 * u, lerp(40, 290, u), lerp(600, 640, u)) for u in (1, .66, .33, 0)], [(300 - 70 * u, lerp(40, 290, u), lerp(440, 480, u)) for u in (0, .33, .66, 1)] + [(300 - 70 * u, lerp(40, 290, u), lerp(600, 640, u)) for u in (1, .66, .33, 0)]], "Dark", 0)
    k.rings([[(436 - 20 * u * u - 112 * u ** 3, lerp(34, 276, u), z0 + 0), (412 - 20 * u * u - 112 * u ** 3, lerp(34, 276, u), z1), (360 - 90 * u, lerp(34, 276, u), z1 + 6), (360 - 90 * u, lerp(34, 276, u), z0)] for u, z0, z1 in ((0, 436, 482), (.25, 446, 496), (.5, 456, 506), (.75, 474, 524), (1, 490, 550))], "Iron", 4)
    k.rings([[(424 - 20 * u * u - 112 * u ** 3, lerp(34, 276, u), z0), (440 - 20 * u * u - 112 * u ** 3, lerp(34, 276, u), z1), (350 - 90 * u, lerp(34, 276, u), z1), (360 - 90 * u, lerp(34, 276, u), z0 + 8)] for u, z0, z1 in ((0, 502, 580), (.25, 528, 590), (.5, 548, 606), (.75, 562, 624), (1, 566, 636))], "Iron", 4)
    k.sweep([(418, 36, 484), (408, 94, 498), (398, 156, 508), (356, 216, 526), (296, 276, 552)], 5, "Brass", 8)
    # headdress: iron and brass lamellas from the brow over the skull, wide at the jaw, down to the chest
    F = curve([(-150, 285, 330, -60), (-40, 318, 392, -80), (90, 340, 470, -100), (240, 352, 548, -130), (400, 356, 556, -150), (560, 352, 500, -150), (680, 344, 430, -120), (800, 318, 352, -90)])   # z: y inside, y outside, x of the outer edge
    n = 17
    for i in range(n):
        z0 = -150 + i * 56; z1 = z0 + 48; mat = "Brass" if i % 3 == 1 else "Iron"; R = []
        for t in (0, .25, .5, .75, 1):
            q = []
            for z, push in ((z0, 0), (z0 + 5, 13), (z1 - 9, 7), (z1, -6)):
                a, b2, x = F(z); y = lerp(a, b2, t); fx = lerp(148, x + 40, t ** 1.5) + push + 34 * math.sin(math.pi * t); q.append((fx, y, z - 26 * t ** 2))
            q += [(q[-1][0] - 46 - 40 * t, q[-1][1], q[-1][2]), (q[0][0] - 46 - 40 * t, q[0][1], q[0][2])]; R.append(q)
        k.rings(R, mat, 3)
        R = []                                                                              # the same lamella round the back
        for t in (0, .2, .4, .6, .8, 1):
            a = lerp(math.radians(18), math.radians(90), t); q = []; yi, yo, x = F(z0); yi2, yo2, x2 = F(z1)
            for z, yy, xx, push in ((z0, yo, x, 0), (z0 + 5, yo, x, 13), (z1 - 9, yo2, x2, 7), (z1, yo2, x2, -6)):
                ry, rx = yy + push, 330 + .25 * (yy - 330) + push; q.append((-30 + xx * .4 * math.cos(a) - rx * math.sin(a), ry * math.cos(a), z - 26 * math.cos(a) ** 2 - 12))
            q += [(q[-1][0] * .84, q[-1][1] * .84, q[-1][2]), (q[0][0] * .84, q[0][1] * .84, q[0][2])]; R.append(q)
        k.rings(R, mat, 3)
    # rail along the front of the headdress and the headband
    k.sweep([(196, 318, 690), (212, 354, 560), (206, 366, 400), (196, 360, 240), (180, 346, 90), (164, 326, -40), (150, 300, -160)], 17, "Brass", 12, steps=6)
    k.rings([[(s(a, z)[0] * f, s(a, z)[1] * f, s(a, z)[2]) for z, f in ((792, 1.10), (800, 1.17), (842, 1.17), (850, 1.08), (850, .9), (792, .9))] for a in range(2, 92, 9)], "Brass", 3)
    for a in range(8, 90, 11): p, n = s(a, 822), nrm(s, a, 700); n.z = 0; k.bolt((p[0] * 1.17, p[1] * 1.17, 822), n, 9, 6, "Steel", False)
    # dome of the crown: long leaves that meet on top
    for a in range(0, 180, 20):
        a0, a1 = a + 1.4, a + 18.6; R = []
        for z, f in ((846, 1.10), (890, 1.06), (930, .88), (962, .60), (978, .28)): p, q = s(a0, 846), s(a1, 846); R.append([((p[0] + 20) * f - 20, p[1] * f, z), ((q[0] + 20) * f - 20, q[1] * f, z), ((q[0] + 20) * (f - .12) - 20, q[1] * (f - .12), z - 22), ((p[0] + 20) * (f - .12) - 20, p[1] * (f - .12), z - 22)])
        k.rings(R, "Iron" if a % 40 else "Brass", 3)
    # ear: the axle the jaw hangs on, with its drive
    k.lathe([(-30, 0), (-30, 92), (10, 92), (26, 78), (26, 52), (40, 46), (40, 0)], "Iron", (60, 352, 250), (.12, 1, 0), 26); k.ring((62, 384, 250), (.12, 1, 0), 40, 64, 18, "Brass", 26)
    k.mirrored(k.solids[b:], axis=1)
    # the snake on the crown: a hood of brass that rises over the split and leans over the brow
    C = curve([(640, 424, 26, 60), (720, 452, 52, 60), (800, 474, 92, 52), (880, 484, 118, 46), (960, 492, 108, 42), (1030, 512, 66, 44), (1080, 548, 44, 56), (1112, 590, 30, 44), (1124, 640, 14, 22)])
    for y in (-1, 1):
        k.rings([[(x - w * w * .0045 * f + dx, y * (5 + w * f), z) for f, dx in ((0, 16), (.5, 8), (1, 0), (1, -d * .7), (.4, -d), (0, -d))] for z in range(640, 1125, 22) for x, w, d in [C(z)]], "Brass", 3)
        for i in range(9): z = 730 + i * 32; x, w, d = C(z); k.rings([[(x + 12 - w * w * .0045 * f, y * (18 + w * f), z - f * 12 + q) for q in (0, 20)] + [(x + 24 - w * w * .0045 * f, y * (18 + w * f), z - f * 12 + q) for q in (20, 0)] for f in (.0, .35, .72)], "Iron", 2)
        k.lathe([(-6, 0), (-6, 9), (10, 6), (12, 0)], "Eye", (556, y * 36, 1090), (.5, y, .2), 12, 0)
    k.box((360, 0, 560), (40, 9, 380), "Fire", 0, 0); k.box((430, 0, 800), (60, 8, 330), "Fire", 0, 0)
    crust(k, s, 100, 172, 560, 900, 70, 4.0, 74); crust(k, s, 24, 62, 700, 880, 44, 9.0, 34)
    k.cyl((0, 0, -120), (0, 0, 40), 215, "Dark", 36); [k.ring((0, 0, z), (0, 0, 1), 200, 236, 22, "Steel", 36) for z in (-110, -64, -18)]
    return finish(k)


def eyes():
    k = kit("Eyes", 5)
    for y in (-1, 1): k.rings([[(396 - 20 * u * u - 105 * u ** 3 + dx, y * lerp(30, 280, u), lerp(z0, z1, q)) for q, dx in ((-.15, -30), (0, 0), (.5, 12), (1, 0), (1.15, -30))] for u, z0, z1 in ((0, 476, 508), (.25, 490, 532), (.5, 500, 552), (.75, 518, 566), (1, 544, 570))], "Eye", 0)
    return finish(k, 0)


def jaw():
    """pivot = the ear axle (60, 0, 250) of the head"""
    k = kit("Jaw", 6); T = lambda x, y, z: (x - 60, y, z - 250); b = len(k.solids)
    k.rings([[T(*p) for p in q] for q in ([(396, 0, 86), (430, 0, 60), (420, 0, -40), (350, 0, -50), (330, 0, 86)], [(380, 104, 92), (412, 110, 64), (398, 96, -34), (330, 86, -40), (314, 96, 92)], [(286, 204, 110), (308, 220, 78), (290, 190, -8), (230, 168, -10), (228, 190, 110)], [(130, 282, 176), (136, 306, 140), (124, 280, 40), (80, 256, 40), (80, 262, 176)], [(56, 312, 270), (56, 338, 250), (50, 326, 170), (20, 300, 170), (20, 292, 270)])], "Iron", 5)
    k.rings([[T(*p) for p in q] for q in ([(400, 0, 112), (438, 0, 104), (436, 0, 76), (396, 0, 80)], [(384, 106, 118), (420, 114, 108), (416, 114, 82), (380, 106, 86)], [(288, 206, 134), (316, 226, 122), (312, 226, 96), (284, 206, 104)])], "Brass", 3)
    for y, x, h in ((26, 402, 1.0), (76, 392, 1.0), (124, 366, .98), (168, 326, .94)):      # grille bars: teeth
        k.rings([[T(x + dx * 20, y + dy * 15, 100) for dx, dy in ((1, 0), (.3, 1), (-1, .8), (-1, -.8), (.3, -1))], [T(x + 8 + dx * 17, y + dy * 13, 190) for dx, dy in ((1, 0), (.3, 1), (-1, .8), (-1, -.8), (.3, -1))], [T(x + 4 + dx * 9, y + dy * 7, 100 + 128 * h) for dx, dy in ((1, 0), (.3, 1), (-1, .8), (-1, -.8), (.3, -1))]], "Steel", 2)
    for i in range(4): t = i / 3; k.bolt(T(lerp(414, 300, t), lerp(40, 206, t), lerp(14, 40, t)), (1, .3 + t * .6, 0), 8, 6, "Iron", False)
    k.mirrored(k.solids[b:], axis=1)
    k.rings([[T(*p) for p in q] for q in ([(120, -240, 70), (330, -150, 40), (330, 150, 40), (120, 240, 70)], [(120, -240, 92), (330, -150, 62), (330, 150, 62), (120, 240, 92)])], "Fire", 0)         # the fire behind the teeth
    for i in range(6): z1 = -46 - i * 62; q = 1 - i * .07; k.rings([[T(x * q + 330 + i * 9, y * q, z) for x, y in ((48, -46), (62, 0), (48, 46), (-34, 54), (-34, -54))] for z in (z1, z1 - 54)], "Brass" if i % 2 else "Iron", 4)      # the beard of a king
    k.rings([[T(x + 384, y, z) for x, y in ((40, -34), (54, 0), (40, 34), (-26, 40), (-26, -40))] for z in (-414, -440)] + [[T(x * .5 + 404, y * .5, -476) for x, y in ((40, -34), (54, 0), (40, 34), (-26, 40), (-26, -40))]], "Brass", 3)
    return finish(k)


def bellows():
    """pivot = its foot; 100 cm high, the game stretches it"""
    k = kit("Bellows", 7); P = []
    for i in range(8): z = i * 50; P += [(z, 262), (z + 25, 318)]
    k.lathe(P + [(400, 262), (400, 200), (0, 200), P[0]], "Dark", (0, 0, 0), (0, 0, 1), 56, 3)
    for i in range(8): k.ring((0, 0, i * 50 + 25), (0, 0, 1), 306, 326, 10, "Brass", 56, bevel=2)
    return finish(k, 60)


# ============================================================================================================================ torso
CHEST = [(-60, 0, 0, 560, 640), (160, 0, 0, 620, 740), (520, 20, 0, 720, 930), (950, 40, 0, 800, 1120), (1350, 30, 0, 820, 1200), (1650, -10, 0, 740, 1150), (1850, -40, 0, 590, 900), (1960, -50, 0, 430, 620)]


def chest():
    k = kit("Chest", 11); s = body(CHEST, 2.9); core = body([(z, x, y, a * .90, b * .93) for z, x, y, a, b in CHEST], 2.7)
    open_skin(k, core, range(-50, 1951, 50), lambda q: q.x > 200 and abs(q.y) < 540 and 500 < q.z < 1260 and abs(q.y) + q.z < 1500 and abs(q.y) - q.z < -80, step=3); b = len(k.solids)
    # ribs: belts of plate from the furnace frame round to the back, each over the next
    z = 0
    for i, (h, a0, a1) in enumerate(((190, .12, 60), (190, .12, 62), (200, 27, 64), (210, 28, 66), (210, 28, 68))):
        plate(k, s, a0, a1, z, z + h + (30 if i != 1 else -40), 40, "Iron", 26 - i * 2, 14 if a0 < 1 else 7, 2, skew=70); rim(k, s, a0, a1, z, z + h + 30, 68 - i * 2, 10, (6, 3)) if i % 2 == 0 else None
        plate(k, s, a1 + 1.5, 128, z + 60, z + h + 80, 34, "Iron", 14, 9, 2); rim(k, s, a1 + 1.5, 128, z + 60, z + h + 80, 48, 10, (8, 3)); z += h
    strip(k, s, [(40, 470), (52, 510), (66, 560), (90, 560), (126, 560)], 34, 16, 62)
    # breast: two big slabs with a brass edge, over them the broad collar
    plate(k, s, 27, 74, 960, 1440, 74, "Iron", 34, 9, 5, 7, skew=60, bow=-30); rim(k, s, 27, 74, 1000, 1500, 110, 12, (7, 5), 2.6, 30)
    strip(k, s, [(27.5, 968), (40, 970), (58, 990), (73.5, 1030)], 40, 22, 106); strip(k, s, [(34, 1100), (48, 1110), (66, 1150)], 16, 9, 108); strip(k, s, [(34, 1160), (48, 1172), (66, 1210)], 16, 9, 108)
    plate(k, s, 75.5, 128, 1040, 1560, 40, "Iron", 16, 8, 4)
    for z0, z1, m, th in ((1452, 1560, "Brass", 60), (1568, 1676, "Iron", 72), (1684, 1786, "Brass", 84)):
        A = [math.degrees(math.asin(f ** 1.45)) for f in (.012, .17, .33, .49, .64, .77, .88, .955)] + [90, 105, 119]
        for a, c in zip(A, A[1:]): plate(k, s, a + .1, c - .6, z0, z1, th, m, 34, 3, 2, 4); q = (a + c) / 2; rivets(k, s, [(q, (z0 + z1) / 2)], 34 + th + 1, 12, "Steel" if m == "Iron" else "Iron")
    for f0, f1 in ((.012, .27), (.29, .55)): a, c = (math.degrees(math.asin(f ** 1.45)) for f in (f0, f1)); plate(k, s, a, c, 1335, 1440, 46, "Iron", 22, 6, 2, 5); rivets(k, s, [(a + (c - a) * .5, 1386)], 69, 12)
    k.rings([[(p[0] * f + (1 - f) * -45, p[1] * f, z) for z, f in ((1790, 1.13), (1880, 1.10), (1930, .98), (1900, .86), (1790, .90))] for p in [s(a, 1850) for a in range(0, 181, 10)]], "Iron", 6)
    # furnace: a mouth in the chest, frame of stepped arches, thick bars
    for q, (w, z0, z1, d, m) in enumerate(((660, 440, 1330, 92, "Iron"), (590, 496, 1274, 122, "Brass"), (530, 540, 1230, 100, "Iron"))):
        X = 800 + d - q * 6; A = H.rnd([(0, z0), (w - 90, z0), (w, z0 + 120), (w, z1 - 190), (w - 210, z1), (0, z1)], {1: 40, 2: 60, 3: 90, 4: 80}, 4); I = H.rnd([(0, z0 + 52), (w - 104, z0 + 52), (w - 54, z0 + 140), (w - 54, z1 - 210), (w - 232, z1 - 52), (0, z1 - 52)], {1: 40, 2: 60, 3: 90, 4: 80}, 4)
        k.rings([[(X - 300 * (y / 700) ** 2, y, z), (X + 10 - 300 * (y / 700) ** 2, y, z), (X + 10 - 300 * (y2 / 700) ** 2, y2, z2), (X - 230, y2, z2), (X - 260, y, z)] for (y, z), (y2, z2) in zip(A, I)], m, 4)
    for y in (0, 150, 295, 420): X = 838 - 300 * (y / 700) ** 2; h = 0 if y < 260 else (y - 260) * .8; k.rings([[(X + 22, y - 5 if y else 0, z), (X, y + 20, z), (X - 60, y + 16, z), (X - 60, y - 16 if y else 0, z), (X, y - 20 if y else 0, z)] for z in (570, 880, 1200 - h)], "Iron", 4)
    for z in (770, 1000): k.rings([[(846 - 300 * (y / 700) ** 2 + dx, y, z + dz) for dx, dz in ((0, -13), (14, 0), (0, 13), (-30, 13), (-30, -13))] for y in range(0, 481, 60)], "Iron", 3)
    # flanks: hoses and the ram that carries the shoulder
    pipe(k, [(300, 860, 180), (380, 1010, 520), (260, 1190, 860), (60, 1260, 1160)], 44, "Dark", 5); pipe(k, [(150, 800, 120), (190, 1020, 440), (60, 1210, 760), (-160, 1270, 1080)], 34, "Dark", 6); pipe(k, [(-280, 800, 200), (-340, 1000, 620), (-300, 1170, 1060)], 40, "Dark", 5)
    # shoulder socket
    k.lathe([(-160, 0), (-160, 470), (30, 470), (70, 430), (70, 330), (110, 300), (110, 0)], "Iron", (-20, 1090, 1480), (0, 1, 0), 40, 7); k.ring((-20, 1164, 1480), (0, 1, 0), 330, 420, 40, "Brass", 44)
    for i in range(16): a = i / 16 * TAU; k.bolt((-20 + 450 * math.cos(a), 1124, 1480 + 450 * math.sin(a)), (0, 1, 0), 16, 14, "Steel")
    # back: vertebrae plates and the stacks
    for i, z0 in enumerate(range(40, 1700, 235)): plate(k, s, 131, 168, z0, z0 + 215, 46, "Iron", 20, 6, 2, skew=-30); rim(k, s, 131, 168, z0, z0 + 215, 68, 11, (4, 3), 3, 28) if i % 2 else None
    for x, y, h, r in ((-560, 420, 820, 118), (-470, 760, 620, 100)):
        k.lathe([(0, r * .9), (260, r), (260, r * 1.16), (330, r * 1.16), (330, r * .94), (h, r * .86), (h, r * 1.2), (h + 70, r * 1.26), (h + 70, r * .92), (h - 200, r * .7), (0, r * .7)], "Iron", (x, y, 1560), (-.26, .10, 1), 30, 5); d = Vector((-.26, .10, 1)).normalized(); o = Vector((x, y, 1560))
        for t in (140, 480, h - 90): k.ring(tuple(o + d * t), tuple(d), r * .86, r * 1.13, 34, "Brass", 30)
        k.lathe([(h - 190, 0), (h - 190, r * .72), (h - 170, 0)], "Fire", tuple(o), tuple(d), 24, 0)
    crust(k, s, 76, 126, 1180, 1640, 110, 2.0, 52); crust(k, s, 38, 70, 40, 420, 70, 7.0, 58)
    k.mirrored(k.solids[b:], axis=1)
    crust(k, s, 176, 236, 700, 1300, 90, 5.0, 60)
    # the slot of the spike: a deep hatch between the vertebrae
    k.rings([[(-690, y, z) for y, z in ((-150, 760), (150, 760), (170, 1500), (-170, 1500))], [(-800, y, z) for y, z in ((-150, 760), (150, 760), (170, 1500), (-170, 1500))]], "Dark", 0)
    for y in (-1, 1): k.rings([[(-700, y * 160, z), (-880, y * 170, z), (-890, y * 215, z), (-700, y * 240, z)] for z in (720, 1120, 1540)], "Brass", 6)
    k.box((430, 0, 900), (20, 1000, 740), "Fire", 0, 0); k.box((560, 0, 520), (300, 1060, 20), "Dark", 0, 0)                                      # fire bed behind the grille
    return finish(k)


def turbine():
    """fan behind the grille, spins round x"""
    k = kit("Turbine", 13); k.lathe([(-60, 0), (-60, 90), (0, 96), (60, 60), (84, 0)], "Brass", (0, 0, 0), (1, 0, 0), 30)
    for i in range(14):
        a = i / 14 * TAU; c, q = math.cos(a), math.sin(a); R = []
        for r, w, tw in ((70, 34, .9), (160, 52, .7), (262, 60, .5)): R.append([(math.sin(tw) * x, c * r - q * math.cos(tw) * x, q * r + c * math.cos(tw) * x) for x in (-w, w)] + [(math.sin(tw) * x - 9, c * r - q * math.cos(tw) * x, q * r + c * math.cos(tw) * x) for x in (w, -w)])
        k.rings(R, "Steel", 0)
    k.ring((0, 0, 0), (1, 0, 0), 262, 286, 70, "Iron", 48); [setattr(v, 'co', v.co * 1.32) for o in k.solids for v in o.data.vertices]; return finish(k, 50)


def belly():
    k = kit("Belly", 15); s = body([(-200, 0, 0, 470, 520), (300, 10, 0, 500, 560), (640, 10, 0, 560, 640), (900, 0, 0, 560, 640)], 2.7)
    k.rings([[tuple(s(a, z) * 1.0 - Vector((0, 0, 0))) for a in range(0, 360, 10)] for z in range(-200, 901, 110)], "Dark", 0.0); b = len(k.solids)
    for i in range(6):
        z = -120 + i * 160; plate(k, s, 1.5 if i % 2 else 0.0, 34, z, z + 142, 52, "Iron", 26, 5, 2, bow=0); plate(k, s, 36, 78, z + 14, z + 150, 40, "Iron", 16, 6, 2); plate(k, s, 80, 128, z - 6, z + 130, 34, "Iron", 10, 6, 2); plate(k, s, 131, 177, z, z + 140, 46, "Iron", 18, 6, 2)
        rivets(k, s, row(40, 74, z + 126, z + 126, 5) + row(84, 124, z + 106, z + 106, 5), 54, 10)
    for i in range(3): strip(k, s, [(3, 40 + i * 320 + 4), (18, 40 + i * 320 + 4), (32, 40 + i * 320 + 4)], 26, 14, 78)
    for a in (58, 104): p0, p1 = s(a, -160), s(a, 860); n = nrm(s, a, 300); k.cyl(tuple(p0 + n * 110), tuple(p1 * .55 + p0 * .45 + n * 130), 62, "Iron", 28); k.cyl(tuple(p1 * .5 + p0 * .5 + n * 130), tuple(p1 + n * 150), 40, "Steel", 24); k.ring(tuple(p1 * .55 + p0 * .45 + n * 130), tuple(p1 - p0), 40, 74, 40, "Brass", 28)
    k.mirrored(k.solids[b:], axis=1); return finish(k)


def hips():
    """goes down into the dark"""
    k = kit("Hips", 17); s = body([(-1900, 0, 0, 900, 1050), (-1200, 0, 0, 820, 980), (-600, 0, 0, 760, 900), (-200, 0, 0, 640, 760), (60, 0, 0, 540, 640)], 2.8); b = len(k.solids)
    k.rings([[tuple(s(a, z)) for a in range(0, 360, 10)] for z in range(-1900, 61, 140)], "Dark", 0.0); b = len(k.solids)
    for i, z in enumerate(range(-1800, -100, 290)):
        for a0, a1 in ((1, 44), (46, 88), (92, 134), (136, 179)): plate(k, s, a0, a1, z, z + 266, 60, "Iron", 26, 6, 2); rim(k, s, a0, a1, z, z + 266, 88, 13, (5, 3), 3, 32)
    k.lathe([(-150, 700), (-150, 900), (-60, 930), (30, 860), (30, 620), (-150, 620), (-150, 700)], "Iron", (0, 0, 0), (0, 0, 1), 64, 7); k.ring((0, 0, -60), (0, 0, 1), 880, 960, 50, "Brass", 64)
    crust(k, s, 8, 80, -1300, -300, 150, 3.0, 90, 50, 60); k.mirrored(k.solids[b:-1], axis=1); return finish(k)


# ============================================================================================================================ shoulders, arms (his right side, the left one is mirrored in the game)
def pauldron(left):
    """pivot = shoulder joint; the cap stands up and out. Left carries four pistons, right the gear train."""
    k = kit("PauldronL" if left else "PauldronR", 21 if left else 22)
    s = lambda a, t: Vector((math.cos(math.radians(a)) * 600 * math.sin(math.radians(t)) ** .8, 60 + 560 * math.sin(math.radians(a)) * math.sin(math.radians(t)) ** .8, 60 + 640 * math.cos(math.radians(t))))   # dome, a = round it, t = degrees from the top
    n3 = lambda a, t: (s(a, t) - Vector((0, 60, -200))).normalized()
    def leaf(a0, a1, t0, t1, th, mat, lift, na=7, nt=4):
        R = []
        for j in range(nt + 1):
            o, i = [], []
            for q in range(na + 1): a, t = lerp(a0, a1, q / na), lerp(t0, t1, j / nt); p, n = s(a, t), n3(a, t); o.append(tuple(p + n * (lift + th))); i.append(tuple(p + n * (lift - 30)))
            R.append(o + i[::-1])
        k.rings(R, mat, 6)
    k.lathe([(-60, 0), (-60, 380), (40, 420), (330, 360), (400, 200), (400, 0)], "Dark", (0, -160, 40), (0, 1, 0), 40)
    # three tiers of leaves, open on top for the machinery
    for t0, t1, n, th, lift, m in ((70, 98, 6, 46, 40, "Iron"), (46, 72, 5, 46, 70, "Iron")):
        for i in range(n): a0 = -62 + i * 304 / n; leaf(a0 + 1, a0 + 304 / n - 1, t0, t1, th, m, lift); [k.bolt(tuple(s(a, (t0 + t1) / 2 + 9) + n3(a, 0) * 0 + n3(a, (t0 + t1) / 2 + 9) * (lift + th)), tuple(n3(a, (t0 + t1) / 2 + 9)), 12, 8, "Iron", False) for a in (a0 + 5, a0 + 152 / n, a0 + 304 / n - 5)]
    R = []
    for a in range(-64, 245, 14): p, n = s(a, 99), n3(a, 99); R.append([tuple(p + n * x + Vector((0, 0, z))) for x, z in ((-20, -30), (96, -36), (112, 0), (96, 34), (-20, 30))])
    k.rings(R, "Brass", 5)
    k.lathe([(0, 300), (0, 390), (60, 400), (90, 350), (90, 300), (0, 300)], "Brass", (0, 60, 440), (0, 0, 1), 48, 5)
    if left:                                                                                 # sleeves of the pistons: a 2 x 2 engine block
        k.prism(H.rnd([(-250, -200), (250, -200), (250, 320), (-250, 320)], 60, 3), 380, 640, "Iron", 16, 7, plane="xy")
        for x in (-125, 125):
            for y in (-60, 190): k.lathe([(0, 100), (240, 100), (240, 122), (290, 122), (290, 66), (0, 66), (0, 100)], "Iron", (x, y, 600), (0, 0, 1), 30, 5); k.ring((x, y, 860), (0, 0, 1), 62, 112, 24, "Brass", 30); [k.bolt((x + 108 * math.cos(q / 6 * TAU), y + 108 * math.sin(q / 6 * TAU), 890), (0, 0, 1), 10, 12, "Steel") for q in range(6)]
        for x in (-1, 1): pipe(k, [(x * 250, 60, 520), (x * 400, 60, 560), (x * 470, 60, 380), (x * 480, 60, 160)], 40, "Brass", 3)
        pipe(k, [(0, 330, 560), (0, 470, 600), (0, 600, 420), (0, 640, 180)], 46, "Brass", 3)
    else:                                                                                    # frame of the gear train: two cheeks with bearings
        for x in (-215, 215):
            k.prism(H.rnd([(-330, 380), (430, 380), (430, 560), (300, 820), (120, 1010), (-60, 1010), (-330, 700)], 70, 4), x - 26, x + 26, "Iron", 10, 6)
            for y, z, r in ((20, 760, 120), (330, 540, 80)): k.lathe([(-48, 0), (-48, r), (48, r), (48, 0)], "Brass", (x, y, z), (1, 0, 0), 28)
            for y, z in ((-280, 440), (-280, 660), (380, 440), (60, 950), (-20, 950)): k.bolt((x + math.copysign(26, x), y, z), (x, 0, 0), 15, 12, "Steel")
    f = lambda a, z: s(a, clamp(98 - z, 1, 98)); crust(k, f, 100, 200, 4, 48, 90, 8.0 if left else 1.0, 112)
    return finish(k)


def piston():
    """rod with its head; pivot = its foot inside the sleeve"""
    k = kit("Piston", 23); k.cyl((0, 0, -60), (0, 0, 330), 58, "Steel", 30); k.lathe([(320, 0), (320, 92), (350, 104), (400, 104), (420, 84), (420, 0)], "Brass", (0, 0, 0), (0, 0, 1), 30); k.ring((0, 0, 376), (0, 0, 1), 96, 116, 26, "Iron", 30)
    for i in range(6): k.bolt((60 * math.cos(i / 6 * TAU), 60 * math.sin(i / 6 * TAU), 420), (0, 0, 1), 11, 10, "Steel")
    return finish(k, 40)


def gears():
    k = kit("Flywheel", 25); gear(k, (0, 0, 0), (1, 0, 0), 420, 34, 150, "Iron", spokes=6); k.cyl((-280, 0, 0), (280, 0, 0), 46, "Steel", 26)
    for i in range(3): a = (i + .5) / 3 * TAU; k.lathe([(-70, 0), (-70, 62), (70, 62), (70, 0)], "Brass", (0, 235 * math.cos(a), 235 * math.sin(a)), (1, 0, 0), 24)
    finish(k, 70); k = kit("Gear", 26); gear(k, (0, 0, 0), (1, 0, 0), 215, 17, 130, "Brass", spokes=4, tooth=54); k.cyl((-280, 0, 0), (280, 0, 0), 34, "Steel", 22); return finish(k, 50)


UPPER = [(-1700, 0, 0, 250, 250), (-1560, 0, 0, 290, 290), (-1200, 0, 0, 300, 310), (-700, 0, 0, 340, 350), (-250, 0, 10, 360, 370), (60, 0, 0, 300, 310)]
FORE = [(-1800, 0, 0, 290, 330), (-1660, 0, 0, 380, 420), (-1250, 0, 0, 430, 470), (-700, 0, 0, 400, 430), (-250, 0, 0, 310, 320), (60, 0, 0, 240, 250)]


def upperarm():
    """pivot = shoulder, runs down to the elbow at z -1700"""
    k = kit("UpperArm", 31); s = body(UPPER, 2.5); k.rings([[tuple(s(a, z)) for a in range(0, 360, 12)] for z in range(-1660, 61, 120)], "Dark", 0.0)
    k.ball((0, 0, 0), 372, "Iron", 36); k.ring((0, 0, 0), (0, 1, 0), 372, 392, 90, "Brass", 44)
    for i, (z0, z1) in enumerate(((-560, -230), (-900, -580), (-1240, -920))):
        for a0, a1 in ((-42, 42), (46, 134), (138, 222), (226, 314)): plate(k, s, a0, a1, z0, z1, 46, "Iron", 26 - i * 5, 8, 3, skew=0); rim(k, s, a0, a1, z0, z1, 72 - i * 5, 11, (5, 3), 5, 34)
    for z in (-572, -910): k.rings([[tuple(s(a, z) * 1 + nrm(s, a, z) * r + Vector((0, 0, h))) for r, h in ((-10, -22), (62, -22), (70, 0), (62, 22), (-10, 22))] for a in range(0, 360, 12)], "Brass", 4, loop=True)
    for x in (-1, 1): k.cyl((x * 210, -210, -1280), (x * 210, -210, -760), 60, "Iron", 26); k.cyl((x * 210, -210, -1560), (x * 210, -210, -1260), 40, "Steel", 22); k.ring((x * 210, -210, -1280), (0, 0, 1), 40, 72, 36, "Brass", 24)
    # fork of the elbow
    for y in (-1, 1): k.prism(H.rnd([(-190, -1300), (190, -1300), (250, -1620), (190, -1890), (-190, -1890), (-250, -1620)], 90, 5), y * 250, y * 345, "Iron", 14, 8, plane="xz"); k.lathe([(-30, 0), (-30, 170), (50, 170), (70, 140), (70, 60), (96, 50), (96, 0)], "Brass", (0, y * 330, -1700), (0, y, 0), 36); [k.bolt((130 * math.cos(q / 10 * TAU), y * 382, -1700 + 130 * math.sin(q / 10 * TAU)), (0, y, 0), 13, 12, "Steel") for q in range(10)]
    crust(k, s, 60, 150, -860, -300, 90, 6.0, 70); return finish(k)


def forearm():
    """pivot = elbow, runs down to the wrist at z -1800; a gauntlet as thick as a house"""
    k = kit("ForeArm", 33); s = body(FORE, 3.0); k.rings([[tuple(s(a, z)) for a in range(0, 360, 12)] for z in range(-1790, 61, 115)], "Dark", 0.0)
    k.lathe([(-236, 0), (-236, 230), (236, 230), (236, 0)], "Iron", (0, 0, 0), (0, 1, 0), 40)
    for i, (z0, z1, th) in enumerate(((-620, -240, 40), (-1060, -640, 54), (-1700, -1080, 72))):
        for a0, a1 in ((-40, 40), (45, 135), (140, 220), (225, 315)): plate(k, s, a0, a1, z0, z1, th, "Iron", 16 + i * 5, 8, 4); rim(k, s, a0, a1, z0, z1, th + 16 + i * 5, 12, (5, 4), 5, 38)
    for z, w in ((-630, 24), (-1070, 28), (-1690, 34)): k.rings([[tuple(s(a, z) + nrm(s, a, z) * r + Vector((0, 0, h))) for r, h in ((-20, -w), (92, -w), (104, 0), (92, w), (-20, w))] for a in range(0, 360, 12)], "Brass", 5, loop=True)
    for a in (0, 90, 180, 270): strip(k, s, [(a - 24, -1180), (a - 24, -1580), (a, -1640), (a + 24, -1580), (a + 24, -1180), (a, -1130), (a - 24, -1180)], 22, 12, 96)
    for x in (-1, 1): k.cyl((x * 150, -380, -560), (x * 150, -300, -160), 54, "Iron", 24); k.cyl((x * 150, -320, -260), (x * 150, -230, 40), 34, "Steel", 20)
    # vents that glow when he strikes
    for a in (45, 135, 225, 315): p, n = s(a, -1380), nrm(s, a, -1380); k.rings([[tuple(s(a + d, z) + nrm(s, a + d, z) * h) for d, h in ((-3, 10), (3, 10), (3, 34), (-3, 34))] for z in (-1620, -1380, -1140)], "Fire", 0)
    crust(k, s, 200, 290, -1000, -420, 74, 9.0, 74); return finish(k)


def hand():
    """pivot = wrist, runs down (-z); the back of the hand looks to +y (outside), the thumb is in front (+x)"""
    k = kit("Hand", 35); k.lathe([(-120, 210), (40, 250), (60, 190), (-120, 160), (-120, 210)], "Dark", (0, 0, -20), (0, 0, 1), 36); k.ball((0, 0, -10), 190, "Steel", 28)
    s = body([(-560, 0, 0, 370, 150), (-420, 0, 0, 385, 175), (-220, 0, 0, 350, 185), (-90, 0, 0, 270, 180)], 3.6); k.rings([[tuple(s(a, z)) for a in range(0, 360, 10)] for z in range(-560, -89, 47)], "Dark", 0)
    plate(k, s, 30, 88, -545, -110, 52, "Iron", 14, 8, 4); plate(k, s, 92, 150, -545, -110, 52, "Iron", 14, 8, 4); rim(k, s, 30, 88, -545, -110, 66, 11, (5, 4), 4, 34); rim(k, s, 92, 150, -545, -110, 66, 11, (5, 4), 4, 34)
    plate(k, s, 212, 328, -520, -140, 34, "Iron", 8, 9, 4); plate(k, s, -26, 26, -500, -120, 34, "Iron", 8, 5, 4); plate(k, s, 154, 206, -540, -120, 34, "Iron", 8, 5, 4)
    strip(k, s, [(50, -160), (90, -300), (130, -160)], 30, 16, 66); k.lathe([(0, 0), (0, 74), (26, 74), (40, 50), (40, 0)], "Brass", tuple(s(90, -330) + Vector((0, 60, 0))), (0, 1, 0), 28)
    for x in (-270, -90, 90, 270): k.lathe([(-84, 0), (-84, 92), (84, 92), (84, 0)], "Brass", (x, 0, -560), (1, 0, 0), 26); k.lathe([(-70, 98), (-70, 112), (70, 112), (70, 98), (-70, 98)], "Iron", (x, 0, -560), (1, 0, 0), 26)
    k.lathe([(-90, 0), (-90, 100), (90, 100), (90, 0)], "Brass", (300, -60, -230), (.2, 1, .2), 26); return finish(k, 90)


def finger(name, L, r0, r1, tip):
    """pivot = its joint, runs down (-z); y+ = the back"""
    k = kit(name, 37); P = lambda z, r: H.rnd([(-r, -r * .9), (r, -r * .9), (r, r), (-r, r)], r * .35, 3); R = []
    k.lathe([(-r0 * .98, 0), (-r0 * .98, r0 * .86), (r0 * .98, r0 * .86), (r0 * .98, 0)], "Dark", (0, 0, 0), (1, 0, 0), 24)
    k.rings([[(x, y, -40) for x, y in P(0, r0 * .82)], [(x, y, -L * .6) for x, y in P(0, r1 * .84)], [(x, y, -L + 14) for x, y in P(0, r1 * .78)]], "Dark", 0)
    k.rings([[(x, y, z) for x, y in P(0, r)] for z, r in ((-70, r0 * .92), (-96, r0), (-L * .60, r1 * 1.04), (-L * .66, r1 * .96))], "Iron", 5)
    if tip: k.rings([[(x, y - q, z) for x, y in P(0, r)] for z, r, q in ((-L * .68, r1 * .98, 0), (-L * .74, r1 * 1.05, 0), (-L * .94, r1 * .92, 4), (-L * 1.04, r1 * .55, 14))], "Iron", 6); k.rings([[(x * .5, r1 + 12, z) for x in (-r1, r1)] + [(x * .5, r1 - 10, z) for x in (r1, -r1)] for z in (-L * .74, -L * .93)], "Brass", 3)
    else: k.lathe([(-r1 * .9, 0), (-r1 * .9, r1 * .92), (r1 * .9, r1 * .92), (r1 * .9, 0)], "Brass", (0, 0, -L), (1, 0, 0), 24)
    for z in (-120, -L * .52): [k.bolt((x * r0 * .6, r0 * .99, z), (0, 1, 0), 9, 7, "Steel", False) for x in (-1, 1)]
    return finish(k, 40)


# ============================================================================================================================ the spike with the core
def spike():
    """grows out of the back when he overheats: three telescope stages; pivot = its foot, runs along +z"""
    for i, (L, r0, r1) in enumerate(((620, 200, 168), (640, 144, 118), (640, 98, 68))):
        k = kit("Spike%d" % (i + 1), 41 + i); k.lathe([(0, r0), (L * .8, r1 * 1.05), (L, r1), (L, r1 * .7), (0, r0 * .7), (0, r0)], "Dark", (0, 0, 0), (0, 0, 1), 36)
        for q in range(8):
            a = q / 8 * TAU; c, d = math.cos(a), math.sin(a); k.rings([[(c * r - d * w, d * r + c * w, z) for r, w in ((r0 * .9, -r0 * .22), (r0 * 1.14, -r0 * .16), (r0 * 1.14, r0 * .16), (r0 * .9, r0 * .22))] for z, r0 in ((16, r0), (L * .5, (r0 + r1) / 2), (L - 16, r1))], "Iron", 4)
        for z in (30, L * .5, L - 24): r = lerp(r0, r1, z / L); k.ring((0, 0, z), (0, 0, 1), r * .9, r * 1.2, 26, "Brass", 40)
        for z in (L * .27, L * .75): r = lerp(r0, r1, z / L); k.ring((0, 0, z), (0, 0, 1), r * .8, r * 1.03, 30, "Fire", 40, bevel=0)
        finish(k, 50)
    k = kit("Claw", 45)                                                                      # cage round the core
    for q in range(4): a = q / 4 * TAU + .4; c, d = math.cos(a), math.sin(a); k.rings([[(c * (r + x) - d * w, d * (r + x) + c * w, z) for x, w in ((-13, -b), (13, -b), (13, b), (-13, b))] for z, r, b in ((0, 60, 30), (90, 150, 26), (200, 176, 22), (300, 142, 18), (390, 60, 10), (440, 16, 4))], "Iron", 5); k.bolt((c * 166, d * 166, 90), (c, d, 0), 12, 10, "Brass", False)
    k.lathe([(-10, 0), (-10, 84), (40, 104), (60, 70), (60, 0)], "Brass", (0, 0, 0), (0, 0, 1), 32); finish(k, 60)
    k = kit("Core", 46)                                                                      # the crystal
    R = [[(r * math.cos((j + (i % 2) * .5) / 9 * TAU), r * math.sin((j + (i % 2) * .5) / 9 * TAU), z) for j in range(9)] for i, (z, r) in enumerate(((-130, 14), (-80, 78), (-10, 112), (60, 92), (130, 20)))]; k.rings(R, "Fire", 0); return finish(k, 0)


# where every piece hangs: name -> (mesh, parent, x, y, z of the pivot on the parent). R... pieces are drawn, L... pieces mirrored in y.
LAYOUT = {"Hips": ("Hips", "", 0, 0, -100), "Belly": ("Belly", "Hips", 0, 0, 0), "Chest": ("Chest", "Belly", 0, 0, 860), "Turbine": ("Turbine", "Chest", 610, 0, 890), "Bellows": ("Bellows", "Chest", 60, 0, 1830), "Head": ("Head", "Chest", 170, 0, 2140),
          "Eyes": ("Eyes", "Head", 0, 0, 0), "Jaw": ("Jaw", "Head", 60, 0, 250), "PauldronR": ("PauldronR", "Chest", -20, 1420, 1500), "PauldronL": ("PauldronL", "Chest", -20, -1420, 1500), "Flywheel": ("Flywheel", "PauldronR", 0, 20, 760), "Gear": ("Gear", "PauldronR", 0, 330, 540),
          "Spike1": ("Spike1", "Chest", -640, 0, 1130), "Spike2": ("Spike2", "Spike1", 0, 0, 530), "Spike3": ("Spike3", "Spike2", 0, 0, 560), "Claw": ("Claw", "Spike3", 0, 0, 620), "Core": ("Core", "Claw", 0, 0, 220)}
for i, (x, y) in enumerate(((-125, -60), (125, -60), (-125, 190), (125, 190))): LAYOUT["Piston%d" % (i + 1)] = ("Piston", "PauldronL", x, y, 620)
for c in "RL":
    s = 1 if c == "R" else -1
    LAYOUT["Upper" + c] = ("UpperArm", "Pauldron" + c, 0, 0, 0); LAYOUT["Fore" + c] = ("ForeArm", "Upper" + c, 0, 0, -1700); LAYOUT["Hand" + c] = ("Hand", "Fore" + c, 0, 0, -1800)
    for i, x in enumerate((270, 90, -90, -270)): LAYOUT["F%d%s" % (i + 1, c)] = ("FingerA", "Hand" + c, x, 0, -560); LAYOUT["G%d%s" % (i + 1, c)] = ("FingerB", "F%d%s" % (i + 1, c), 0, 0, -250)
    LAYOUT["T1" + c] = ("ThumbA", "Hand" + c, 320, -60, -230); LAYOUT["T2" + c] = ("ThumbB", "T1" + c, 0, 0, -230)
json.dump({n: dict(mesh="SM_Kolos_" + v[0], parent=v[1], pivot=v[2:]) for n, v in LAYOUT.items()}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kolos_layout.json"), "w"), indent=0)

BUILD = {"Head": head, "Eyes": eyes, "Jaw": jaw, "Bellows": bellows, "Chest": chest, "Turbine": turbine, "Belly": belly, "Hips": hips, "PauldronL": lambda: pauldron(True), "PauldronR": lambda: pauldron(False), "Piston": piston, "Flywheel": gears, "UpperArm": upperarm, "ForeArm": forearm, "Hand": hand,
         "FingerA": lambda: finger("FingerA", 250, 84, 80, False), "FingerB": lambda: finger("FingerB", 240, 80, 66, True), "ThumbA": lambda: finger("ThumbA", 230, 98, 90, False), "ThumbB": lambda: finger("ThumbB", 230, 88, 72, True), "Spike1": spike}
for n, f in BUILD.items():
    if not ONLY or n in ONLY: f()

if PNG != "-":
    # preview: put together with a pose: name -> (pitch about y, roll about x, yaw about z) in degrees
    POSE = {"UpperR": (-38, -30, 0), "ForeR": (-62, 0, 0), "UpperL": (-20, 26, 0), "ForeL": (-50, 0, 0), "PauldronR": (0, -6, 0), "PauldronL": (0, 6, 0), "Jaw": (10, 0, 0)}
    for c in "RL":
        for i in range(1, 5): POSE["F%d%s" % (i, c)] = (0, 42 if c == "L" else -42, 0); POSE["G%d%s" % (i, c)] = (0, 46 if c == "L" else -46, 0)
        POSE["T1" + c] = (-40, 0, 0)
    W, keep = {}, []
    for n, v in LAYOUT.items():
        p, r, y = POSE.get(n, (0, 0, 0)); m = Matrix.Translation(Vector(v[2:])) @ Matrix.Rotation(math.radians(y), 4, "Z") @ Matrix.Rotation(math.radians(p), 4, "Y") @ Matrix.Rotation(math.radians(r), 4, "X"); W[n] = (W[v[1]] if v[1] else Matrix.Identity(4)) @ m
        o = DONE.get("SM_Kolos_" + v[0])
        if not o: continue
        c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); flip = n[-1] == "L" and n not in ("PauldronL",) or n == "PauldronL"
        for q in c.data.vertices:
            u = Vector((q.co.x * 100, -q.co.y * 100 * (-1 if flip else 1), q.co.z * 100)); q.co = H.U(W[n] @ u)
        if flip: c.data.flip_normals()
        keep.append(c)
    for o in DONE.values(): o.hide_render = True
    T = {"all": [((7600, 2600, 700), (0, 0, 1500), 32), ((-6500, 4200, 3600), (0, 0, 1500), 32)], "face": [((2300, 700, 3000), (300, 0, 3250), 45), ((1700, -1500, 3500), (200, 0, 3300), 40)], "chest": [((3600, 900, 2100), (300, 0, 1900), 40)], "arm": [((3600, 4200, 1500), (900, 1500, 1400), 34)]}
    v = T.get(os.environ.get("KVIEW", "all"), T["all"]); H.shoot(PNG, v, (1500, 1000), 32, 0.5)
