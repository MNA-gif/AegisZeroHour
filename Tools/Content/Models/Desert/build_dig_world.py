# GDD §21.11 · the world of the dig (own models, SM_DW_*): what fills the canyon and the temple of Chapter 3. Old things: the head and the hand of a
# giant that lie in the sand, guardians on thrones, obelisks, walls of excavated rooms, urns. New things of Helios: bucket-wheel excavator, conveyor,
# dump truck, site cabin, marquee, gantry with a stone on the hook, crates, finds, sieves, reels, generator, lamps.
# Vertex colour: R = soot / grease, G = sand, B = random per part.
# blender --background --factory-startup --python build_dig_world.py -- <out folder> [preview.png] [name part]
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]; ONLY = args[2] if len(args) > 2 else ""
bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Paint", "Steel", "Concrete", "Glow", "Wood", "Rubber", "Stone", "Gold", "Canvas", "Rock"]
OBJ = {}; pi = math.pi
lerp = lambda a, b, t: a + (b - a) * t
bump = lambda q, c, w: math.exp(-((q - c) / w) ** 2)


def keep(p, **kw):
    OBJ[p.name] = p.done(**kw)


def rock(p, c, s, rnd, yaw=0.0, mat="Stone", j=0.05, sand=0.0):
    """A cut stone: a box whose corners are not quite true."""
    cy, sy = math.cos(yaw), math.sin(yaw); pts = []
    for a in (-.5, .5):
        for b in (-.5, .5):
            for h in (-.5, .5):
                x, y, z = (a + rnd.uniform(-j, j)) * s[0], (b + rnd.uniform(-j, j)) * s[1], (h + rnd.uniform(-j, j) * .6) * s[2]; pts.append((c[0] + x * cy - y * sy, c[1] + x * sy + y * cy, c[2] + z))
    p.hull(pts, mat, (0, sand, rnd.random(), 1))


# ------------------------------------------------------------------------------------------------------------ old things
def wall(p, a, b, rnd, h0, h1, t=46, row=42):
    """A wall in courses of stones between two points; the top is broken along a curve from h0 to h1."""
    L = math.dist(a, b); ang = math.atan2(b[1] - a[1], b[0] - a[0]); ph = rnd.uniform(0, 9); z = 0; k = 0
    while z < max(h0, h1) + 30:
        x = -rnd.uniform(0, 60) if k % 2 else 0.0
        while x < L:
            w = rnd.uniform(62, 120); x0, x1 = max(x, 0), min(x + w, L); m = (x0 + x1) / 2; top = lerp(h0, h1, m / L) + 26 * math.sin(m / 71 + ph) + 16 * math.sin(m / 29 + ph * 2)
            if x1 - x0 > 14 and z + row * .55 < top:
                rock(p, (a[0] + math.cos(ang) * m, a[1] + math.sin(ang) * m, z + row / 2), (x1 - x0 - 1.6, t + rnd.uniform(-5, 5), row - 1.4), rnd, ang, j=.022)
            x += w
        z += row; k += 1


def paving(p, x0, x1, y0, y1, rnd, gone=.18):
    y = y0
    while y < y1 - 5:
        d = min(rnd.uniform(70, 110), y1 - y); x = x0
        while x < x1 - 5:
            w = min(rnd.uniform(80, 150), x1 - x)
            if rnd.random() > gone: rock(p, (x + w / 2, y + d / 2, 1), (w - 2, d - 2, 12), rnd, 0, j=.012)
            x += w
        y += d


def loose(p, rnd, n, box, size=(24, 74)):
    for _ in range(n):
        s = rnd.uniform(*size); rock(p, (rnd.uniform(box[0], box[1]), rnd.uniform(box[2], box[3]), s * .28), (s * rnd.uniform(.9, 1.7), s, s * .8), rnd, rnd.uniform(0, 3), j=.12)


def ruins():
    p = Part("SM_DW_Ruin_A", M); rnd = random.Random(11); paving(p, -540, 540, -380, 380, rnd)      # two rooms with doors, 1100 x 800
    for a, b, h0, h1 in (((-560, -400), (-180, -400), 150, 60), ((-40, -400), (560, -400), 100, 230), ((560, -400), (560, 90), 240, 130), ((560, 250), (560, 400), 90, 150), ((560, 400), (60, 400), 160, 60),
                         ((-100, 400), (-560, 400), 70, 170), ((-560, 400), (-560, 60), 190, 100), ((-560, -110), (-560, -400), 90, 160), ((60, -378), (60, -130), 180, 110), ((60, 30), (60, 378), 90, 120)): wall(p, a, b, rnd, h0, h1)
    loose(p, rnd, 26, (-620, 620, -470, 470)); keep(p, bevel=2.0, angle=40, uv=1.6)
    p = Part("SM_DW_Ruin_B", M); rnd = random.Random(12); paving(p, -330, 330, -280, 280, rnd, .3)
    for a, b, h0, h1 in (((-350, -300), (350, -300), 120, 200), ((350, -300), (350, 40), 210, 90), ((-350, -300), (-350, 300), 110, 60), ((-350, 300), (-60, 300), 70, 110)): wall(p, a, b, rnd, h0, h1)
    for x, y, h in ((180, 180, 210), (-180, 60, 90), (180, -120, 130)):                          # stumps of columns
        z = 6
        while z < h: dh = rnd.uniform(45, 70); p.tube((x, y, z), (x + rnd.uniform(-3, 3), y, z + dh - 1.5), 44, "Stone", 14); z += dh
    loose(p, rnd, 16, (-420, 420, -360, 380)); keep(p, bevel=2.0, angle=40, uv=1.6)
    p = Part("SM_DW_Ruin_Arch", M); rnd = random.Random(13)                                          # a gate that still stands, 760 wide
    for s in (-1, 1):
        for k in range(8): rock(p, (0, s * 260, 28 + k * 56), (150 - k * 3, 170 - k * 3, 54.5), rnd, 0, j=.018)
    n = 11
    for k in range(n):
        a0, a1 = pi * k / n + .012, pi * (k + 1) / n - .012; p.hull([(x, math.cos(a) * r, 448 + math.sin(a) * r) for x in (-66, 66) for a in (a0, a1) for r in (178, 322 + (24 if k == 5 else 0))], "Stone", (0, 0, rnd.random(), 1))
    for y in range(-3, 3): rock(p, (0, y * 118 + 59, 800), (150, 116, 60), rnd, 0, j=.02)
    p.hull([(x, math.cos(a) * r, 640 + math.sin(a) * r) for x in (-76, 76) for a in [k * pi / 8 for k in range(16)] for r in (52,)], "Gold")
    loose(p, rnd, 9, (-240, 240, -420, 420), (40, 90)); keep(p, bevel=2.5, angle=40, uv=1.6)


def obelisks():
    def shaft(p, z0, z1, H, rnd, M4=None):
        n = max(1, round((z1 - z0) / 190)); w = lambda z: lerp(84, 54, z / H)
        for k in range(n):
            a, b = lerp(z0, z1, k / n), lerp(z0, z1, (k + 1) / n); p.hull([(sx * w(z), sy * w(z), z) for z in (a + .8, b - .8) for sx in (-1, 1) for sy in (-1, 1)], "Stone", (0, 0, rnd.random(), 1))
            for face in range(4):                                                # sunk signs: gold bars, discs, eyes
                ca, sa = [(1, 0), (0, 1), (-1, 0), (0, -1)][face]; z = a + 28
                while z < b - 30:
                    d = w(z) + .6; t = rnd.randrange(4); q = lambda x, y: (ca * x - sa * y, sa * x + ca * y)
                    if t == 0: p.box((*q(d, 0), z), (3, 46, 7) if ca else (46, 3, 7), "Gold")
                    elif t == 1: p.tube((*q(d - 1, 0), z), (*q(d + 1.5, 0), z), 13, "Gold", 14)
                    elif t == 2: [p.box((*q(d, y), z), (3, 7, 24) if ca else (7, 3, 24), "Gold") for y in (-18, 0, 18)]
                    else: p.box((*q(d, -12), z), (3, 22, 6) if ca else (22, 3, 6), "Gold"); p.box((*q(d, 14), z - 6), (3, 6, 22) if ca else (6, 3, 22), "Gold")
                    z += rnd.uniform(38, 52)
    p = Part("SM_DW_Obelisk", M); rnd = random.Random(21); p.box((0, 0, 24), (270, 270, 48), "Stone"); p.box((0, 0, 70), (220, 220, 46), "Stone"); q = Part("t", M); q.bm.free()
    shaft(p, 92, 1320, 1320, rnd); p.hull([(sx * 55, sy * 55, 1320) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, 1440)], "Gold"); keep(p, bevel=2.2, angle=35, uv=1.6)
    p = Part("SM_DW_Obelisk_Broken", M); rnd = random.Random(22); p.box((0, 0, 24), (270, 270, 48), "Stone"); p.box((0, 0, 70), (220, 220, 46), "Stone"); shaft(p, 92, 420, 1320, rnd)
    p.hull([(sx * 77, sy * 77, 420) for sx in (-1, 1) for sy in (-1, 1)] + [(-60, 50, 520), (20, -30, 455), (-70, -60, 470)], "Stone")
    for k in range(4):                                                           # the rest lies in the sand
        x0 = 230 + k * 175; a = 64 - k * 4; rock(p, (x0 + 84, 30 + k * 26, a * .62), (170, a * 2, a * 2), rnd, .15 + rnd.uniform(-.05, .05), j=.03)
        for y in (-26, 0, 26): p.box((x0 + 84, 30 + k * 26 + y, a * 1.62), (90, 6, 4), "Gold", .15)
    loose(p, rnd, 12, (120, 900, -180, 260)); keep(p, bevel=2.2, angle=35, uv=1.6)


def colossus():
    """The head of a giant king, sunk to the chin and leaning back: 1500 high. Looks along +x."""
    p = Part("SM_DW_Colossus_Head", M); W, H, n, m = 400, 1050, 130, 84; P, C = [], []
    for i in range(n + 1):
        v = i / n; z = v * H; row, cr = [], []                                   # v 0 = chin, 1 = brow band
        hw = W * (.62 + .38 * min(1, v * 2.4) ** .7)                             # half width of the face
        for j in range(m + 1):
            u = -1 + 2 * j / m; a = u * pi / 2; y = math.sin(a) * hw; x = math.cos(a) ** .8 * 330 * (.82 + .18 * min(1, v * 3)); U_ = abs(u)
            x += 62 * bump(v, .06, .07) * bump(u, 0, .30)                         # chin
            x += 40 * bump(v, .200, .024) * bump(u, 0, .17) + 36 * bump(v, .247, .020) * bump(u, 0, .19) + 26 * bump(v, .225, .06) * bump(u, 0, .3) - 30 * bump(v, .2235, .0065) * bump(u, 0, .23)       # lips
            x -= 10 * bump(v, .290, .02) * bump(u, 0, .05)
            nose = max(0, 1 - (.355 - v) / .035) if v < .355 else max(0, 1 - (v - .355) / .34); x += 128 * nose ** .75 * bump(u, 0, .07 + .05 * bump(v, .37, .045))
            x += 30 * bump(v, .37, .03) * bump(U_, .13, .045)                     # wings of the nose
            x += 40 * bump(v, .44, .10) * bump(U_, .46, .20)                      # cheeks
            x -= 66 * bump(v, .605, .050) * bump(U_, .33, .19); x += 50 * bump(v, .60, .030) * bump(U_, .33, .15); e = max(0, 1 - ((U_ - .33) / .15) ** 2) ** .5 * .021; x -= 15 * (1 if e and abs(v - .60) < e else 0)        # eyes: socket, ball, slit
            x += 10 * bump(v, .60 + e + .004, .005) * (1 if e else 0) + 9 * bump(v, .60 - e - .004, .005) * (1 if e else 0); x += 40 * bump(v, .690 - .10 * (U_ - .3) ** 2 * 2, .022) * bump(U_, .33, .24) + 20 * bump(v, .74, .06) * bump(u, 0, .2)               # lids, brows
            x += 4 * fbm(y / 110, z / 110, 3.1) + 70 * min(0, fbm(y / 260, z / 260, 8.8) + .42)
            crack = abs(fbm(y / 210 + 5, z / 260, 1.7)); x -= 20 * max(0, 1 - crack / .022)
            row.append((x, y, z)); cr.append((min(1, .55 * max(0, 1 - crack / .03) + .4 * bump(v, .60, .05) * bump(U_, .34, .15)), max(0, min(1, 1.2 - v * 4 + .3 * fbm(y / 120, z / 120))), .5, 1))
        P.append(row); C.append(cr)
    p.grid(P, C, "Stone"); rnd = random.Random(31)
    for s in (-1, 1):                                                             # headcloth: stripes that fall from the band to the shoulders
        for k in range(17):
            z1 = 1110 - k * 72; z0 = z1 - 68; w = 1 if k > 1 else .8 + .1 * k; y0 = 330; y1 = lerp(470, 640, k / 16) * w; dx = -20 - 6 * k
            p.hull([(x, s * y, z) for z in (z0, z1) for x, y in ((-330, y0), (dx + 30, y0 + 22), (dx, y1 - 26), (dx - 90, y1), (-330, y1 - 40))], "Gold" if k % 2 else "Stone", (0, 0, rnd.random(), 1))
        p.hull([(x, s * y, z) for x, y, z in ((-30, 392, 520), (40, 402, 520), (30, 452, 560), (30, 460, 760), (-30, 452, 780), (20, 400, 760), (-40, 392, 740))], "Stone")                    # ear
    for k in range(15):                                                           # band over the brow
        a0, a1 = -pi / 2 + k * pi / 15 + .01, -pi / 2 + (k + 1) * pi / 15 - .01
        if k not in (3, 11): p.hull([(math.cos(a) * r * .86, math.sin(a) * r * 1.03, z) for a in (a0, a1) for r in (350, 432) for z in (1015, 1130)], "Gold", (0, 0, rnd.random(), 1))
    rows = [(1130, 1.0), (1290, .95), (1420, .78), (1500, .5)]                   # crown of the head, broken open at the back
    for (z0, k0), (z1, k1) in zip(rows, rows[1:]):
        for k in range(18):
            a0, a1 = k * pi / 9 + .008, (k + 1) * pi / 9 - .008
            if z0 > 1280 and 7 <= k <= 11: continue
            p.hull([(-40 + math.cos(a) * r * 350, math.sin(a) * r * 420, z) for a in (a0, a1) for r, z in ((k0, z0), (k0 - .2, z0), (k1, z1 - 4), (max(.05, k1 - .2), z1 - 4))], "Stone", (0, 0, rnd.random(), 1))
    p.hull([(x, y, z) for x, y, z in ((330, -34, 1040), (330, 34, 1040), (420, -30, 1090), (420, 30, 1090), (440, -44, 1230), (440, 44, 1230), (380, -20, 1330), (380, 20, 1330), (330, -30, 1200), (330, 30, 1200))], "Gold")   # the cobra on the brow
    for z in range(-60, 1100, 116): rock(p, (-250, 0, z), (260, 780, 112), rnd, 0, j=.02)      # what is behind the face
    for k in range(16): rock(p, (rnd.uniform(60, 620), rnd.uniform(-700, 700), 20), (rnd.uniform(60, 190), rnd.uniform(60, 150), rnd.uniform(50, 120)), rnd, rnd.random() * 3, j=.12)
    keep(p, bevel=0, angle=50, uv=2.0)


def hand():
    """A stone hand that reaches out of the sand, 620 high."""
    p = Part("SM_DW_Colossus_Hand", M); rnd = random.Random(41)
    p.hull([(x, y, z) for z, r in ((-80, 118), (150, 128)) for x, y in [(math.cos(a) * r * .72, math.sin(a) * r) for a in [k * pi / 7 for k in range(14)]]], "Stone", (0, .5, .3, 1))
    for z in (60, 92): p.hull([(math.cos(a) * r * .74, math.sin(a) * r, z + d) for a in [k * pi / 9 for k in range(18)] for r, d in ((134, 0), (134, 22))], "Gold")
    p.hull([(-60, -150, 330), (-60, 150, 320), (66, -140, 330), (66, 140, 320), (-74, -110, 150), (-74, 110, 150), (80, -100, 160), (80, 100, 160), (84, -120, 260), (84, 120, 260)], "Stone", (0, 0, .6, 1))
    def finger(base, dirs, r, lens):
        a = Vector(base)
        for (dx, dy, dz), L in zip(dirs, lens):
            d = Vector((dx, dy, dz)).normalized(); b = a + d * L; p.tube(tuple(a + d * 2), tuple(b - d * 2), r, "Stone", 10, r * .92); p.tube(tuple(b - d * 5), tuple(b + d * 5), r * .86, "Stone", 10); a = b; r *= .9
    for k, (y, L) in enumerate(((-112, .9), (-38, 1.08), (38, 1.0), (110, .78))):
        if k == 2: finger((0, y, 322), [(.12, .02, 1), (.5, .02, 1)], 34, [120, 60]); continue           # this one is broken
        finger((0, y, 322), [(.10, y / 900, 1), (.55, y / 900, 1), (1.1, 0, .8)], 35, [130 * L, 92 * L, 74 * L])
    finger((30, -140, 200), [(.35, -.9, .75), (.6, -.35, 1), (.8, 0, 1)], 38, [110, 92, 70]); loose(p, rnd, 10, (-260, 300, -280, 280), (30, 90)); keep(p, bevel=2.5, angle=42, uv=1.7)


def guardian():
    """A guardian with a jackal's head on his throne, 760 high. Looks along +x."""
    p = Part("SM_DW_Guardian", M); rnd = random.Random(51); S = lambda pts, m="Stone": p.hull(pts, m, (0, 0, rnd.random(), 1))
    B = lambda x0, x1, y0, y1, z0, z1, m="Stone": S([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], m)
    B(-190, 230, -170, 170, 0, 60); B(-176, 216, -156, 156, 61, 92); B(-150, 60, -128, 128, 93, 250); B(-150, -86, -122, 122, 251, 470); B(-140, 52, -132, -128, 110, 236, "Gold"); B(-140, 52, 128, 132, 110, 236, "Gold")
    for s in (-1, 1):
        y = s * 58; b = lambda a, c: sorted((s * a, s * c))
        S([(x, y + d, z) for x, z, w in ((-80, 252, 48), (120, 252, 46), (150, 270, 44), (150, 330, 42), (-80, 344, 50)) for d in (-w, w)])                       # thigh
        S([(x, y + d, z) for x, z, w in ((74, 92, 34), (134, 92, 34), (150, 250, 42), (150, 326, 40), (88, 320, 40), (80, 240, 40)) for d in (-w, w)])                # shin
        B(74, 206, *sorted((y - 36, y + 36)), 93, 124)                                                                                                                # foot
        S([(x, s * v, z) for x, v, z in ((-70, 112, 560), (10, 112, 560), (-60, 160, 545), (4, 160, 545), (-46, 116, 400), (10, 116, 390), (-40, 158, 400), (6, 158, 390))])   # upper arm
        S([(x, s * v, z) for x, v, z in ((-40, 112, 402), (-40, 156, 402), (-36, 112, 352), (-36, 156, 352), (128, 70, 372), (128, 106, 372), (128, 70, 344), (128, 106, 344))])  # forearm on the knee
        B(118, 172, *b(62, 110), 340, 366); S([(x, s * v, z) for x, v, z in ((-64, 110, 470), (6, 110, 470), (-64, 166, 470), (6, 166, 470), (-62, 110, 492), (5, 110, 492), (-62, 166, 492), (5, 166, 492))], "Gold")
        S([(x, s * v, z) for x, v, z in ((-46, 20, 720), (4, 20, 720), (-50, 66, 712), (0, 66, 712), (-26, 52, 850), (-18, 60, 848))])                              # ear
    S([(x, y, z) for x, y, z in ((-84, -92, 345), (-84, 92, 345), (44, -88, 345), (44, 88, 345), (-86, -128, 540), (-86, 128, 540), (46, -120, 540), (46, 120, 540), (-70, -84, 590), (-70, 84, 590), (20, -80, 590), (20, 80, 590))])
    for k in range(5): S([(math.cos(a) * r - 14, math.sin(a) * r * 1.2, 588 - k * 16 + d) for a in (-1.1, -.55, 0, .55, 1.1) for r in (62 + k * 7,) for d in (0, 11)], "Gold" if k % 2 == 0 else "Stone")   # collar
    S([(x, y, z) for x, y, z in ((-60, -46, 586), (-60, 46, 586), (24, -40, 586), (24, 40, 586), (-62, -68, 700), (-62, 68, 700), (30, -56, 700), (30, 56, 700), (-40, -48, 735), (-40, 48, 735), (16, -40, 730), (16, 40, 730))])
    S([(x, y, z) for x, y, z in ((26, -40, 640), (26, 40, 640), (26, -38, 704), (26, 38, 704), (140, -16, 646), (140, 16, 646), (142, -14, 666), (142, 14, 666))]); B(132, 150, -11, 11, 654, 672, "Gold")
    for s in (-1, 1): p.box((40, s * 40, 690), (26, 10, 9), "Gold", s * -.3); [B(-84 + 0, -18, *sorted((s * 62, s * 96)), 560 - k * 30, 584 - k * 30, "Gold" if k % 2 else "Stone") for k in range(5)]
    keep(p, bevel=3.0, angle=40, uv=1.6)


def urns():
    def urn(p, x, y, z, h, r, mat="Stone", tilt=None):
        prof = ((0, .42), (.06, .5), (.34, 1), (.62, .92), (.8, .5), (.88, .36), (.94, .48), (1, .5)); ax = Vector(tilt or (0, 0, 1)).normalized(); o = Vector((x, y, z))
        for (a, ra), (b, rb) in zip(prof, prof[1:]): p.tube(tuple(o + ax * a * h), tuple(o + ax * b * h), ra * r, "Gold" if abs(a - .62) < .01 and mat == "Stone" and h > 70 else mat, 16, rb * r)
    p = Part("SM_DW_Urns", M); rnd = random.Random(61)
    for x, y, h, r in ((0, 0, 118, 40), (78, 22, 86, 32), (-66, 46, 96, 33), (30, 78, 64, 26), (-20, -70, 74, 30), (96, -50, 52, 24)): urn(p, x, y, 0, h, r)
    urn(p, -96, -40, 24, 88, 30, "Stone", (.5, -1, .05)); [rock(p, (rnd.uniform(-140, 130), rnd.uniform(-110, 120), 4), (rnd.uniform(10, 26), rnd.uniform(10, 22), 7), rnd, rnd.random() * 3) for _ in range(12)]; keep(p, bevel=0, angle=40, uv=.8)
    p = Part("SM_DW_Shelf", M); rnd = random.Random(62)                             # stone shelf in a tomb: 420 x 90 x 330
    for z in (0, 100, 200, 300): p.box((0, 0, z + 9), (420, 92, 18), "Stone")
    for x in (-200, 0, 200): p.box((x, 0, 165), (22, 88, 330), "Stone")
    for k in range(3):
        for i in range(9):
            if rnd.random() < .78: h = rnd.uniform(36, 72); urn(p, -168 + i * 42 + (12 if i > 4 else 0), rnd.uniform(-14, 14), 18 + k * 100, h, h * rnd.uniform(.3, .42), rnd.choice(("Stone", "Stone", "Gold")))
    keep(p, bevel=1.4, angle=40, uv=1.0)
    p = Part("SM_DW_Offering", M); rnd = random.Random(63); p.box((0, 0, 20), (240, 130, 40), "Stone"); p.box((0, 0, 60), (190, 92, 42), "Stone"); p.box((0, 0, 94), (256, 146, 26), "Stone"); p.box((0, 0, 107.5), (236, 126, 3), "Gold")
    for x, y, h, r in ((-90, 20, 46, 20), (88, -24, 60, 24), (60, 34, 34, 18)): urn(p, x, y, 108, h, r, "Gold")
    p.tube((-10, 0, 109), (-10, 0, 124), 30, "Gold", 20, 46); [p.tube((rnd.uniform(-60, 40), rnd.uniform(-50, 50), 109), (rnd.uniform(-60, 40), rnd.uniform(-50, 50), 111), 7, "Gold", 10) for _ in range(0)]; keep(p, bevel=1.6, angle=40, uv=1.0)


# ------------------------------------------------------------------------------------------------------------ Helios
def excavator():
    """Bucket-wheel excavator: 3900 long, 1900 high. Wheel towards +x."""
    p = Part("SM_DW_Excavator", M); rnd = random.Random(71)
    for s in (-1, 1):
        for x0 in (-420, 260):
            y = s * 420; p.hull([(x0 + x, y + d, z) for x, z in ((-300, 70), (-230, 6), (230, 6), (300, 70), (240, 190), (-240, 190)) for d in (-90, 90)], "Steel")
            for k in range(11): p.box((x0 - 225 + k * 45, y, 3), (36, 204, 12), "Rubber"); p.box((x0 - 225 + k * 45, y, 194), (36, 204, 12), "Rubber")
            for k in range(4): p.tube((x0 - 190 + k * 126, y - 96, 82), (x0 - 190 + k * 126, y + 96, 82), 56, "Steel", 16)
        p.box((-80, s * 300, 230), (900, 130, 90), "Paint")
    p.box((-80, 0, 250), (420, 720, 110), "Paint"); p.tube((-80, 0, 300), (-80, 0, 372), 260, "Steel", 28); p.box((-120, 0, 410), (900, 520, 80), "Paint")
    p.box((-330, 0, 590), (420, 440, 280), "Paint"); p.box((-330, 0, 742), (440, 460, 24), "Steel"); [p.box((-330 + x, s * 222, 600), (46, 8, 170), "Steel") for x in (-140, -70, 0, 70, 140) for s in (-1, 1)]
    p.box((250, -230, 560), (240, 190, 220), "Paint"); p.box((374, -230, 585), (8, 164, 120), "Glow"); p.box((250, -328, 585), (190, 8, 110), "Glow"); p.box((250, -230, 676), (260, 210, 14), "Steel")
    def lattice(a, b, w0, w1, n, r, mat="Paint"):
        a, b = Vector(a), Vector(b); q = [[(a.lerp(b, i / n) + Vector((0, sy * lerp(w0, w1, i / n), sz * lerp(w0, w1, i / n) * .8))) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i in range(n + 1)]
        for i in range(n + 1):
            for k in range(4):
                p.tube(tuple(q[i][k]), tuple(q[i][(k + 1) % 4]), r * .55, mat, 5)
                if i < n: p.tube(tuple(q[i][k]), tuple(q[i + 1][k]), r, mat, 6); p.tube(tuple(q[i][k]), tuple(q[i + 1][(k + 1) % 4]), r * .5, mat, 5)
    hub = (1750, 0, 560); lattice((150, 0, 470), (1620, 0, 560), 120, 78, 11, 15); lattice((-450, 0, 760), (-1750, 0, 980), 110, 80, 9, 14); p.box((-1700, 0, 930), (300, 420, 280), "Concrete"); p.box((-1700, 0, 1078), (320, 440, 20), "Steel")
    top = (-160, 0, 1780)
    for s in (-1, 1):
        p.tube((60, s * 200, 450), (-160, s * 40, 1780), 26, "Paint", 10); p.tube((-420, s * 200, 740), (-160, s * 40, 1780), 22, "Paint", 10); p.tube((-120, s * 120, 1000), (-300, s * 120, 1000), 12, "Paint", 6)
        for x, z in ((1580, 640), (1050, 610), (-1650, 1080), (-1100, 960)): p.tube((-160, s * 40, 1770), (x, s * 74, z), 5.5, "Steel", 6)
    p.box((-160, 0, 1790), (130, 160, 40), "Steel"); p.box((-160, 0, 1822), (26, 26, 26), "Glow")
    R = 330; p.tube((hub[0], -58, hub[2]), (hub[0], 58, hub[2]), 86, "Steel", 24); p.tube((hub[0], -150, hub[2]), (hub[0], 150, hub[2]), 34, "Paint", 14); n = 30       # the wheel
    for k in range(n):
        a0, a1 = 2 * pi * k / n, 2 * pi * (k + 1) / n; c = lambda a, r, y: (hub[0] + math.cos(a) * r, y, hub[2] + math.sin(a) * r)
        for r0, r1 in ((R - 40, R),): p.hull([c(a, r, y) for a in (a0, a1) for r in (r0, r1) for y in (-52, 52)], "Paint")
        if k % 3 == 0: p.hull([c(a0 + d, r, y) for d, r in ((.02, 80), (-.02, 80), (.012, R - 36), (-.012, R - 36)) for y in (-46, 46)], "Paint")
        if k % 3 == 0:                                                           # bucket with teeth
            q = lambda t, r, y: c(a0 + t, r, y); p.hull([q(.0, R, -70), q(.0, R, 70), q(.24, R, -70), q(.24, R, 70), q(.02, R + 104, -78), q(.02, R + 104, 78), q(.20, R + 70, -60), q(.20, R + 70, 60)], "Steel")
            for y in (-60, -20, 20, 60): p.hull([q(.02, R + 98, y - 9), q(.02, R + 98, y + 9), q(.07, R + 96, y - 9), q(.07, R + 96, y + 9), q(-.05, R + 140, y)], "Steel")
    for s in (-1, 1): p.hull([(x, s * y, z) for x, z in ((1560, 500), (1560, 620), (1790, 540), (1790, 590)) for y in (100, 128)], "Paint")
    for x in (420, 760, 1100, 1440): p.box((x, 0, 548 + (x - 420) * .06), (330, 90, 12), "Rubber")                                                                        # belt in the boom
    for x0, y0, x1, y1, z in ((-560, -250, 320, -250, 450), (-560, 250, 320, 250, 450), (-540, -230, -120, -230, 754), (-540, 230, -120, 230, 754)):
        L = math.dist((x0, y0), (x1, y1)); k = int(L / 150)
        for i in range(k + 1): x = lerp(x0, x1, i / k); p.tube((x, y0, z), (x, y0, z + 100), 2.6, "Paint", 6)
        for h in (52, 100): p.tube((x0, y0, z + h), (x1, y1, z + h), 2.6, "Paint", 6)
    for x, y, z in ((1500, 90, 690), (1500, -90, 690), (900, 120, 640), (-560, 230, 740), (-560, -230, 740), (420, 0, 480)): p.box((x, y, z), (30, 30, 22), "Glow")
    for i in range(9): p.box((330 + i * 26, 330, 30 + i * 47), (28, 90, 8), "Steel")
    for y in (286, 374): p.tube((316, y, 0), (560, y, 440), 4, "Paint", 6); p.tube((316, y, 90), (560, y, 530), 2.6, "Paint", 6); [p.tube((316 + t * 244, y, t * 440), (316 + t * 244, y, 90 + t * 440), 2.4, "Paint", 6) for t in (0, .5, 1)]
    p.box((450, 330, 440), (230, 110, 10), "Steel"); p.tube((360, 330, 430), (330, 200, 420), 9, "Paint", 6)                                                                               # ladder steps to the deck
    keep(p, bevel=1.6, angle=35, uv=2.0)


def conveyor():
    p = Part("SM_DW_Conveyor", M); X = 600                                          # 1200 long along x, belt from 150 to 430 high (it climbs)
    z = lambda x: lerp(170, 440, (x + X) / (2 * X))
    for s in (-1, 1):
        for h in (-34, 0): p.tube((-X, s * 62, z(-X) + h), (X, s * 62, z(X) + h), 5.5, "Paint", 8)
        for k in range(16): x = -X + k * 80; p.tube((x, s * 62, z(x) - 34), (x + (40 if k % 2 else -40) * (1 if 0 < k < 15 else 0), s * 62, z(x)), 3, "Paint", 5)
    for k in range(4):
        x = -520 + k * 345
        for s in (-1, 1): p.tube((x - 50, s * 105, 0), (x, s * 62, z(x) - 30), 6, "Paint", 8); p.tube((x + 50, s * 105, 0), (x, s * 62, z(x) - 30), 6, "Paint", 8); p.box((x, s * 105, 5), (150, 40, 10), "Steel")
        p.tube((x, -84, z(x) * .5), (x, 84, z(x) * .5), 4, "Paint", 6)
    n = 24
    for k in range(n):
        x0, x1 = lerp(-X, X, k / n), lerp(-X, X, (k + 1) / n); p.hull([(x, y, z(x) + h + d) for x in (x0, x1) for y, h in ((-50, 20), (-26, 8), (26, 8), (50, 20)) for d in (0, 3)], "Rubber"); p.tube((x0, -46, z(x0) - 6), (x0, 46, z(x0) - 6), 6, "Steel", 8)
        if k % 2: rnd = random.Random(k); p.hull([(x0 + rnd.uniform(-20, 40), rnd.uniform(-26, 26), z(x0) + h) for h in (12, 12, 12, 34, 40, 30)], "Rock", (0, 1, .5, 1))
    for x in (-X, X): p.tube((x, -54, z(x) + 2), (x, 54, z(x) + 2), 17, "Steel", 16)
    p.box((-X + 20, 92, z(-X) - 6), (70, 44, 44), "Paint"); p.box((X - 40, 0, z(X) + 60), (90, 130, 60), "Paint"); keep(p, bevel=.8, angle=35, uv=1.6)


def truck():
    """Mining dump truck, 1080 long, 520 high. Front towards +x."""
    p = Part("SM_DW_Truck", M)
    for x, w in ((330, 1), (-250, 1.6)):
        for s in (-1, 1):
            y0, y1 = sorted((s * (240 - 96 * w), s * 240)); p.tube((x, y0, 130), (x, y1, 130), 130, "Rubber", 26); p.tube((x, y0 - 3, 130), (x, y1 + 3, 130), 66, "Paint", 18); p.tube((x, y0 - 5, 130), (x, y1 + 5, 130), 24, "Steel", 12)
            for k in range(26): a = k * pi / 13; p.box((x + math.cos(a) * 130, (y0 + y1) / 2, 130 + math.sin(a) * 130), (14, abs(y1 - y0) - 8, 20), "Rubber", 0, -a)
    p.box((40, 0, 170), (860, 150, 70), "Steel"); p.box((420, 0, 230), (210, 400, 150), "Paint"); p.box((528, 0, 220), (8, 250, 120), "Steel"); [p.box((534, 0, 176 + k * 18), (6, 240, 7), "Paint") for k in range(6)]
    [p.box((530, s * 160, 250), (10, 50, 32), "Glow") for s in (-1, 1)]; p.box((400, 0, 314), (270, 440, 16), "Steel"); p.hull([(x, y, z) for x, z in ((330, 322), (500, 322), (470, 450), (330, 450)) for y in (30, 200)], "Paint")
    p.hull([(x, y, z) for x, z in ((487, 372), (489, 372), (472, 440), (470, 440)) for y in (44, 186)], "Glow"); p.box((415, 201.5, 400), (110, 4, 66), "Glow"); p.box((400, 115, 456), (170, 190, 12), "Steel")
    prof = ((-520, 300), (-420, 190), (200, 262), (250, 300)); w = 230                                                                                             # bed
    p.hull([(x, y, z) for x, z in ((-500, 282), (-420, 200), (220, 268), (220, 290), (-430, 222)) for y in (-w, w)], "Paint")
    for s in (-1, 1): p.hull([(x, s * y, z) for x, z in ((-520, 296), (-420, 196), (230, 264), (240, 470), (-500, 430)) for y in (w - 14, w)], "Paint"); [p.box((-400 + k * 120, s * (w + 8), 340), (18, 18, 170), "Paint") for k in range(6)]
    p.hull([(x, y, z) for x, z in ((224, 264), (244, 264), (248, 490), (228, 490)) for y in (-w, w)], "Paint"); p.box((330, 0, 498), (230, 440, 14), "Paint")
    n = 14; rnd = random.Random(5); P = [[(-440 + 640 * i / n, -212 + 424 * j / n, 290 + 210 * max(0, 1 - ((i / n - .55) / .55) ** 2) ** .6 * max(0, 1 - (j / n * 2 - 1) ** 2) ** .5 + 14 * fbm(i * .4, j * .4)) for j in range(n + 1)] for i in range(n + 1)]
    p.grid(P, [[(0, 1, .5, 1)] * (n + 1)] * (n + 1), "Rock"); [p.tube((530, s * 215, 330), (530, s * 215, 420), 3, "Paint", 6) for s in (-1, 1)]; [p.box((470 + k * 14, -222, 40 + k * 0 + 46 * (5 - k)), (30, 40, 6), "Steel") for k in range(6)]; [p.tube((468, y, 30), (552, y, 290), 3, "Steel", 6) for y in (-204, -240)]; p.tube((548, -222, 280), (500, -190, 310), 4, "Steel", 6)
    p.tube((300, -170, 322), (300, -170, 520), 11, "Steel", 10); keep(p, bevel=1.2, angle=35, uv=1.8)


def cabin():
    p = Part("SM_DW_Cabin", M); L, W, H = 605, 244, 262                             # site office, door towards +y
    p.box((0, 0, 30 + H / 2), (L, W, H), "Paint"); [p.box((x, y, 15), (44, 44, 30), "Concrete") for x in (-270, 0, 270) for y in (-100, 100)]; p.box((0, 0, 30 + H + 6), (L + 24, W + 24, 12), "Steel")
    [p.box((-290 + k * 20, s * (W / 2 + 1.5), 160), (9, 4, H - 30), "Paint") for k in range(30) for s in (-1, 1) if not (s > 0 and (-130 < -290 + k * 20 < -10 or 40 < -290 + k * 20 < 270))]
    for x in (-L / 2, L / 2):
        for y in (-W / 2, W / 2): p.box((x, y, 30 + H / 2), (16, 16, H + 4), "Steel")
    p.box((-70, W / 2 + 2, 134), (96, 6, 204), "Steel"); p.box((-70, W / 2 + 6, 186), (56, 3, 60), "Glow"); p.box((-34, W / 2 + 8, 128), (5, 9, 20), "Rubber")
    p.box((155, W / 2 + 2, 190), (212, 7, 96), "Steel"); p.box((155, W / 2 + 5, 190), (196, 4, 80), "Glow"); [p.box((155 + x, W / 2 + 8, 190), (5, 3, 82), "Steel") for x in (-50, 0, 50)]
    [p.box((-70, W / 2 + 22 + k * 28, 24 - k * 9 + 0), (120, 28, 6), "Steel") for k in range(3)]; p.box((200, -W / 2 - 26, 210), (92, 46, 70), "Case" if "Case" in M else "Concrete"); p.tube((200, -W / 2 - 50, 210), (200, -W / 2 - 48, 210), 27, "Rubber", 18)
    p.tube((-240, 60, 298), (-240, 60, 560), 4, "Steel", 6); p.tube((-240, 60, 470), (-205, 60, 490), 38, "Concrete", 18, 4); p.box((-20, W / 2 + 30, 288), (180, 60, 6), "Paint"); p.box((-70, W / 2 + 12, 268), (40, 12, 12), "Glow")
    keep(p, bevel=1.2, angle=35, uv=1.6)


def tents():
    def cloth(p, F, nu, nv, t=2.0):
        A = [[F(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]; C = [[(0, .25 + .5 * max(0, fbm(i * .3, j * .3, 2)), .5, 1)] * 1 + [] for i in range(1) for j in range(1)]
        c = [[(0, max(0, min(1, .3 + .8 * fbm(i * .35, j * .35, 2))), .5, 1) for j in range(nv + 1)] for i in range(nu + 1)]
        p.grid(A, c, "Canvas"); p.grid([[(x, y, z - t) for x, y, z in r] for r in A], c, "Canvas")
    p = Part("SM_DW_Marquee", M); X, Y, E, R_ = 520, 330, 250, 400                 # 1040 x 660, open at the ends and on the south side
    sag = lambda u: 1 - .10 * math.sin(u * 3 * pi) ** 2
    for s in (-1, 1): cloth(p, lambda u, v, s=s: (lerp(-X - 20, X + 20, u), s * lerp(0, Y + 34, v), lerp(R_, E - 8, v) - 26 * math.sin(v * pi) * sag(u) - 9 * math.sin(u * 3 * pi) ** 2 * (1 - v * .4) + 2 * math.sin(u * 40) * v), 48, 12)
    cloth(p, lambda u, v: (lerp(-X, X, u), Y + 4 + 9 * math.sin(u * 44) * v + 20 * v * v, lerp(E, 4, v)), 90, 8)
    for x in (-X, -X / 3, X / 3, X):
        p.tube((x, 0, 0), (x, 0, R_ - 4), 5.5, "Wood", 8)
        for s in (-1, 1): p.tube((x, s * Y, 0), (x, s * Y, E), 4.5, "Wood", 8); p.tube((x, 0, R_ - 8), (x, s * Y, E - 4), 3.4, "Wood", 6); p.tube((x, s * Y, E - 4), (x, s * (Y + 170), 4), 1.0, "Rubber", 4); p.tube((x, s * (Y + 165), 26), (x, s * (Y + 174), -20), 3, "Steel", 6)
    for x in (-X * .66, 0, X * .66): p.tube((x, 0, R_ - 30), (x, 0, R_ - 80), 1, "Rubber", 4); p.tube((x, 0, R_ - 80), (x, 0, R_ - 96), 9, "Steel", 12, 24); p.tube((x, 0, R_ - 98), (x, 0, R_ - 106), 10, "Glow", 12)
    keep(p, bevel=0, angle=60, uv=1.6)
    p = Part("SM_DW_Tent", M)                                                      # ridge tent for two, 340 x 260
    for s in (-1, 1): cloth(p, lambda u, v, s=s: (lerp(-170, 170, u), s * lerp(0, 132, v), lerp(204, 0, v) - 14 * math.sin(v * pi) - 7 * math.sin(u * pi) * (1 - v)), 20, 10)
    cloth(p, lambda u, v: (-168 + 3 * math.sin(v * 20), lerp(-1, 1, v) * 130 * u, 200 * (1 - u) + 1), 8, 14)
    for s in (-1, 1): cloth(p, lambda u, v, s=s: (168 + 40 * u * v, s * lerp(18, 130, v) * u, 200 * (1 - u) + 1), 8, 8)
    for x in (-172, 172): p.tube((x, 0, 0), (x, 0, 212), 3.5, "Wood", 8); p.tube((x, 0, 208), (x * 1.9, 0, 0), .9, "Rubber", 4)
    p.box((-20, 50, 14), (190, 62, 18), "Canvas"); p.box((-20, -50, 14), (190, 62, 18), "Canvas"); p.box((-96, 50, 28), (34, 50, 14), "Canvas"); keep(p, bevel=0, angle=60, uv=1.2)


def gantry():
    """Tripod crane that lifts a carved stone out of a pit frame: 900 high."""
    p = Part("SM_DW_Gantry", M); rnd = random.Random(81)
    for s in (-1, 1):
        for x in (-1, 1): p.tube((x * 260, s * 340, 0), (x * 40, s * 300, 860), 17, "Paint", 10); p.box((x * 260, s * 340, 8), (90, 90, 16), "Steel")
        p.tube((-165, s * 322, 380), (165, s * 322, 380), 9, "Paint", 8); p.tube((-100, s * 311, 620), (100, s * 311, 620), 8, "Paint", 8); p.tube((-250, s * 339, 40), (100, s * 311, 620), 7, "Paint", 6)
    p.box((0, 0, 880), (64, 720, 70), "Paint"); p.box((0, 0, 920), (110, 760, 14), "Steel"); p.box((0, 40, 826), (90, 120, 60), "Steel"); p.box((0, 130, 830), (60, 70, 40), "Paint")
    for x in (-14, 14): p.tube((x, 40, 800), (x, 40, 520), 2, "Rubber", 5)
    p.box((0, 40, 510), (50, 40, 50), "Paint"); p.tube((0, 40, 490), (0, 40, 460), 9, "Steel", 8)
    c = [(sx * 90, 40 + sy * 130, 330) for sx in (-1, 1) for sy in (-1, 1)]; [p.tube((0, 40, 462), q, 2.2, "Rubber", 5) for q in c]
    rock(p, (0, 40, 250), (190, 270, 160), rnd, 0, j=.02); p.tube((94, 40, 250), (99, 40, 250), 52, "Gold", 22); [p.box((98, 40 + y, 250), (4, 12, 120), "Gold") for y in (-100, 100)]
    for z in (180, 322): p.box((0, 40, z), (200, 16, 6), "Rubber"); 
    for a, b in (((-160, -230), (160, -230)), ((160, -230), (160, 300)), ((160, 300), (-160, 300)), ((-160, 300), (-160, -230))): p.box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 14), (abs(a[0] - b[0]) + 24, abs(a[1] - b[1]) + 24, 28), "Wood")
    keep(p, bevel=1.4, angle=36, uv=1.6)


def small():
    rnd = random.Random(91)
    def crate(p, x, y, z, w, d, h, yaw=0.0, lid=True):
        c, s = math.cos(yaw), math.sin(yaw); q = lambda a, b: (x + a * c - b * s, y + a * s + b * c); p.box((x, y, z + h / 2), (w - 6, d - 6, h - 4), "Wood", yaw) if lid else [p.box((*q(a, b), z + h / 2), (wx, dy, h), "Wood", yaw) for a, b, wx, dy in ((0, d / 2 - 3, w, 5), (0, -d / 2 + 3, w, 5), (w / 2 - 3, 0, 5, d), (-w / 2 + 3, 0, 5, d))]
        for a in (-1, 1):
            for b in (-1, 1): p.box((*q(a * (w / 2 - 5), b * (d / 2 - 1)), z + h / 2), (11, 5, h), "Wood", yaw)
        for zz in (z + 6, z + h - 6): [p.box((*q(0, b * d / 2), zz), (w, 4, 11), "Wood", yaw) for b in (-1, 1)]; [p.box((*q(a * w / 2, 0), zz), (4, d, 11), "Wood", yaw) for a in (-1, 1)]
    p = Part("SM_DW_Crates", M)
    for x, y, z, w, d, h, a in ((0, 0, 0, 140, 110, 95, .05), (150, 14, 0, 120, 110, 95, -.08), (10, 0, 95, 110, 95, 75, .2), (-20, 125, 0, 160, 100, 70, 0), (130, 128, 0, 90, 90, 80, .3), (-20, 122, 70, 100, 80, 60, -.15)): crate(p, x, y, z, w, d, h, a)
    keep(p, bevel=.8, angle=35, uv=1.0)
    p = Part("SM_DW_CrateOpen", M); crate(p, 0, 0, 0, 190, 110, 80, 0, False); p.box((0, 0, 24), (178, 98, 44), "Canvas"); p.box((-20, 100, 40), (190, 8, 108), "Wood", .06, 0, .5)                    # a find in straw, the lid leans
    p.hull([(x, y, z) for x, y, z in ((-60, -26, 48), (60, -26, 48), (-60, 26, 48), (60, 26, 48), (-40, -14, 92), (46, -12, 92), (-40, 14, 92), (46, 12, 92))], "Stone"); p.tube((-20, 0, 90), (-20, 0, 97), 16, "Gold", 16); keep(p, bevel=.8, angle=35, uv=1.0)
    p = Part("SM_DW_FindsTable", M); [p.box((x, y, 42), (7, 7, 84), "Wood") for x in (-125, 0, 125) for y in (-42, 42)]; [p.box((0, -40 + k * 20, 87), (280, 18, 5), "Wood") for k in range(5)]                # pottery, a lamp, a tablet
    for x, y, h, r in ((-100, 10, 34, 13), (-62, -16, 26, 11), (-28, 16, 40, 14)): p.tube((x, y, 90), (x, y, 90 + h * .6), r * .7, "Stone", 14, r); p.tube((x, y, 90 + h * .6), (x, y, 90 + h), r, "Stone", 14, r * .5)
    p.box((40, -8, 92), (44, 30, 4), "Rubber", .2); p.box((40, -8, 94.5), (38, 25, 1.5), "Glow", .2); p.box((92, 14, 93), (36, 24, 7), "Gold", -.3); [rock(p, (rnd.uniform(0, 130), rnd.uniform(-36, 36), 92), (rnd.uniform(6, 14), rnd.uniform(5, 10), 5), rnd, rnd.random() * 3) for _ in range(12)]
    p.tube((118, -30, 90), (118, -30, 140), 1.6, "Steel", 6); p.tube((118, -30, 140), (90, -20, 150), 1.6, "Steel", 6); p.tube((90, -20, 152), (86, -18, 140), 5, "Steel", 10, 11); p.tube((86, -18, 139.5), (85.8, -18, 138), 8, "Glow", 10); keep(p, bevel=.5, angle=35, uv=.9)
    p = Part("SM_DW_Sieve", M)
    for x in (-70, 70): p.tube((x, -40, 0), (x, 0, 130), 3.5, "Wood", 6); p.tube((x, 40, 0), (x, 0, 130), 3.5, "Wood", 6); p.tube((x * .8, 0, 128), (x * .8, 0, 98), 1, "Rubber", 4)
    p.tube((-76, 0, 130), (76, 0, 130), 4, "Wood", 8); [p.box((0, y, 90), (130, 4, 18), "Wood") for y in (-45, 45)]; [p.box((x, 0, 90), (4, 90, 18), "Wood") for x in (-65, 65)]
    [p.box((0, -40 + k * 8, 83), (126, 1.2, 1.2), "Steel") for k in range(11)]; [p.box((-60 + k * 8, 0, 83), (1.2, 86, 1.2), "Steel") for k in range(16)]
    n = 12; P = [[(-75 + 150 * i / n, -65 + 130 * j / n, -6 + 48 * max(0, 1 - math.hypot(i / n * 2 - 1, j / n * 2 - 1)) + 4 * fbm(i * .5, j * .5)) for j in range(n + 1)] for i in range(n + 1)]; p.grid(P, [[(0, 1, .5, 1)] * (n + 1)] * (n + 1), "Rock")
    p.tube((120, 20, 0), (120, 20, 32), 14, "Paint", 14, 18); p.tube((128, -40, 4), (60, -78, 10), 2.4, "Wood", 6); p.hull([(128, -40, 2), (150, -44, 1), (146, -20, 1), (166, -30, 3), (130, -38, 8)], "Steel"); keep(p, bevel=.4, angle=35, uv=.9)
    p = Part("SM_DW_Reel", M); [p.tube((0, s * 46, 88), (0, s * 53, 88), 88, "Wood", 26) for s in (-1, 1)]; p.tube((0, -45, 88), (0, 45, 88), 30, "Wood", 16); [p.tube((0, -40 + k * 11.5, 88), (0, -29.5 + k * 11.5, 88), 62 + 2 * (k % 2), "Rubber", 22) for k in range(7)]
    p.path([(60, 10, 70), (90, 14, 10), (150, 40, 4), (210, 20, 4), (290, 50, 4)], 4.5, "Rubber", 7); keep(p, bevel=.8, angle=35, uv=1.0)
    p = Part("SM_DW_Generator", M); p.box((0, 0, 102), (250, 120, 110), "Paint"); p.box((0, 0, 160), (260, 130, 8), "Steel"); p.box((0, 0, 42), (270, 90, 12), "Steel"); [p.tube((x, s * 58, 32), (x, s * 74, 32), 32, "Rubber", 18) for x in (-60, 60) for s in (-1, 1)]
    [p.box((-60 + k * 12, s * 61, 108), (6, 4, 70), "Steel") for k in range(8) for s in (-1, 1)]; p.box((90, 61.5, 118), (50, 4, 50), "Steel"); p.box((90, 64, 128), (34, 2, 16), "Glow"); p.tube((-90, 30, 160), (-90, 30, 215), 7, "Steel", 10); p.tube((-90, 30, 215), (-112, 30, 226), 7, "Steel", 10)
    p.tube((130, 0, 42), (230, 0, 36), 5, "Steel", 8); p.path([(60, 66, 60), (80, 110, 5), (180, 150, 4), (320, 130, 4)], 5, "Rubber", 7); keep(p, bevel=1.4, angle=35, uv=1.2)
    p = Part("SM_DW_Tank", M); [p.box((x, y, 90), (12, 12, 180), "Steel") for x in (-110, 110) for y in (-70, 70)]; p.box((0, 0, 182), (250, 170, 10), "Steel"); p.tube((-140, 0, 262), (140, 0, 262), 76, "Paint", 26); [p.tube((x - 6, 0, 262), (x + 6, 0, 262), 79, "Steel", 26) for x in (-80, 0, 80)]
    [p.tube((-110, y, 20), (110, y, 170), 4, "Steel", 6) for y in (-70, 70)]; p.path([(100, 0, 190), (150, 0, 180), (150, 0, 60)], 5, "Rubber", 8); keep(p, bevel=1.2, angle=35, uv=1.2)
    p = Part("SM_DW_Sandbags", M); z = 0                                             # 420 long, 105 high: cover
    for k in range(4):
        n = 7 - (k > 2); [p.hull([(-210 + 30 + i * 60 + (30 if k % 2 else 0) * (n == 7) * .5 + dx * 31 + rnd.uniform(-2, 2), dy * (24 - k * 2) + rnd.uniform(-2, 2), 14 + k * 25 + dz * 13) for dx, dy, dz in ((-1, 0, 0), (1, 0, 0), (-.7, -1, -.2), (.7, -1, -.2), (-.7, 1, -.2), (.7, 1, -.2), (-.7, -.7, 1), (.7, -.7, 1), (-.7, .7, 1), (.7, .7, 1), (-.8, -.8, -1), (.8, -.8, -1), (-.8, .8, -1), (.8, .8, -1))], "Canvas", (0, rnd.uniform(.2, .7), rnd.random(), 1)) for i in range(n)]
    keep(p, bevel=3.0, angle=50, uv=.8)
    p = Part("SM_DW_Fence", M); [p.tube((x, 0, 0), (x, 0, 210), 3, "Steel", 8) for x in (-198, 0, 198)]; [p.tube((-200, 0, z), (200, 0, z), 2.2, "Steel", 6) for z in (14, 206)]; [p.box((x, 0, 6), (24, 70, 12), "Concrete") for x in (-198, 198)]
    for k in range(-13, 27): a = -200 + k * 15.4; x0, x1 = a, a + 190; [p.tube((max(-200, min(200, u0)), .5 * s, 16 + (max(-200, min(200, u0)) - u0) * (190 / (u1 - u0)) if u1 != u0 else 16, ), (max(-200, min(200, u1)), .5 * s, 206 + (max(-200, min(200, u1)) - u1) * (190 / (u1 - u0))), .55, "Steel", 3) for u0, u1, s in ((x0, x1, 1), (x1, x0, -1)) if abs(max(-200, min(200, u0)) - max(-200, min(200, u1))) > 8]
    p.box((-90, 3, 150), (90, 2, 60), "Paint"); keep(p, bevel=0, angle=35, uv=1.0)
    p = Part("SM_DW_Lamps", M)                                                       # two poles 800 apart with a string of lamps along x
    for x in (-400, 400): p.tube((x, 0, -20), (x, 0, 380), 6, "Wood", 8); p.tube((x, 0, 376), (x, 0, 386), 9, "Steel", 8); p.tube((x, 0, 360), (x * 1.3, 0, 0), .9, "Rubber", 4)
    c = [(lerp(-400, 400, k / 20), 0, 372 - 74 * math.sin(pi * k / 20)) for k in range(21)]; p.path(c, 1.4, "Rubber", 5)
    for k in range(2, 19, 3): x, y, z = c[k]; p.tube((x, y, z), (x, y, z - 14), 1, "Rubber", 4); p.tube((x, y, z - 12), (x, y, z - 20), 4, "Steel", 8); p.tube((x, y, z - 20), (x, y, z - 33), 7, "Glow", 10, 4)
    keep(p, bevel=0, angle=40, uv=1.0)
    p = Part("SM_DW_Cables", M)                                                      # a bundle on the floor, 800 long, with a box
    for j in range(5): ph = rnd.uniform(0, 6); p.path([(-400 + k * 40, -16 + j * 8 + 9 * math.sin(k * .55 + ph), 4 + (3 if (k + j) % 5 == 0 else 0)) for k in range(21)], 3.6, "Rubber", 6)
    p.box((60, 40, 22), (70, 46, 44), "Paint"); [p.box((40 + k * 20, 64, 30), (8, 3, 8), "Glow") for k in range(3)]; [p.box((x, 0, 5), (34, 66, 10), "Paint") for x in (-300, 300)]; keep(p, bevel=.4, angle=40, uv=1.0)
    p = Part("SM_DW_Drums", M)
    for x, y, a in ((0, 0, 0), (64, 10, 1), (30, 62, 2)): p.tube((x, y, 0), (x, y, 88), 29, "Paint", 20); [p.tube((x, y, z), (x, y, z + 4), 30.5, "Paint", 20) for z in (0, 28, 56, 84)]; p.tube((x + 14, y, 88), (x + 14, y, 91), 4, "Steel", 8)
    p.tube((-90, 20, 30), (-60, 104, 30), 29, "Paint", 20); keep(p, bevel=.4, angle=35, uv=1.0)
    p = Part("SM_DW_Cart", M); p.box((0, 0, 62), (170, 90, 8), "Steel"); [p.tube((x, s * 40, 24), (x, s * 48, 24), 22, "Rubber", 16) for x in (-60, 60) for s in (-1, 1)]; p.box((-30, 0, 112), (80, 74, 92), "Concrete"); p.box((11, 0, 116), (3, 60, 76), "Glow"); [p.box((13, 0, 88 + k * 14), (3, 66, 6), "Rubber") for k in range(6)]
    p.box((52, 0, 84), (56, 60, 36), "Paint"); p.tube((-84, -36, 62), (-104, -36, 140), 2.6, "Steel", 6); p.tube((-84, 36, 62), (-104, 36, 140), 2.6, "Steel", 6); p.tube((-104, -38, 140), (-104, 38, 140), 2.6, "Steel", 6); keep(p, bevel=.8, angle=35, uv=1.0)
    p = Part("SM_DW_Banner", M); n = 26                                              # torn cloth on a wall, 150 x 520, hangs from z 0 down, front +x
    P = [[(10 + 9 * math.sin(j * .5 + i * .16) * (i / n), -75 + 150 * j / 12 + 5 * math.sin(i * .3), -520 * i / n - (22 * rnd.random() + 60 * abs(math.sin(j * 1.3)) if i == n else 0)) for j in range(13)] for i in range(n + 1)]
    for dx in (0, -1.6): p.grid([[(x + dx, y, z) for x, y, z in r] for r in P], [[(max(0, i / n - .6), 0, .5, 1)] * 13 for i in range(n + 1)], "Canvas")
    p.tube((8, -88, 2), (8, 88, 2), 5, "Gold", 10); [p.box((14, y, -520 * t), (1.5, 6, 60), "Gold") for t, y in ((.2, -30), (.2, 0), (.2, 30))]; p.tube((14, 0, -215), (16, 0, -215), 34, "Gold", 20); keep(p, bevel=0, angle=60, uv=1.2)


def plants():
    p = Part("SM_DW_DeadTree", M); rnd = random.Random(101)
    def grow(a, d, L, r, k):
        n = 3; pts = [Vector(a)]
        for i in range(n): d = (d + Vector((rnd.uniform(-.28, .28), rnd.uniform(-.28, .28), rnd.uniform(-.06, .16)))).normalized(); pts.append(pts[-1] + d * L / n)
        for i in range(n): p.tube(tuple(pts[i]), tuple(pts[i + 1]), r * (1 - .22 * i), "Wood", 7, r * (1 - .22 * (i + 1)))
        if k:
            for _ in range(3 if k > 2 else 2): grow(pts[rnd.choice((2, 3))], (d + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.1, .5)))).normalized(), L * rnd.uniform(.6, .8), r * .55, k - 1)
    grow((0, 0, -10), Vector((.12, .05, 1)), 190, 17, 4); keep(p, bevel=0, angle=60, uv=.8)
    p = Part("SM_DW_Shrub", M); rnd = random.Random(102)
    for k in range(46): a = rnd.uniform(0, 2 * pi); d = Vector((math.cos(a), math.sin(a), rnd.uniform(.5, 1.7))).normalized(); q = Vector((math.cos(a) * 8, math.sin(a) * 8, 0)); L = rnd.uniform(34, 70); m = q + d * L * .6; e = m + (d + Vector((rnd.uniform(-.6, .6), rnd.uniform(-.6, .6), .1))).normalized() * L * .5; p.tube(tuple(q), tuple(m), 1.1, "Wood", 4, .7); p.tube(tuple(m), tuple(e), .7, "Wood", 3, .2)
    keep(p, bevel=0, angle=60, uv=.6)


for f in (ruins, obelisks, colossus, hand, guardian, urns, excavator, conveyor, truck, cabin, tents, gantry, small, plants):
    if not ONLY or f.__name__ in ONLY.split(","): f()
if args[0] != "-":
    for o in OBJ.values(): export(o, args[0])
if len(args) > 1:
    T = {"Paint": ((0.62, 0.34, 0.05), (0.6, 0.35, 0.18)), "Steel": ((0.12, 0.12, 0.13), (0.2, 0.2, 0.2)), "Concrete": ((0.35, 0.33, 0.31), (0.6, 0.4, 0.2)), "Glow": ((0.8, 0.95, 1.0), (1, 1, 1)), "Wood": ((0.33, 0.22, 0.13), (0.5, 0.3, 0.2)),
         "Rubber": ((0.03, 0.03, 0.03), (0.2, 0.15, 0.1)), "Stone": ((0.55, 0.30, 0.18), (0.75, 0.5, 0.28)), "Gold": ((0.8, 0.5, 0.12), (0.7, 0.5, 0.3)), "Canvas": ((0.5, 0.43, 0.31), (0.65, 0.47, 0.3)), "Rock": ((0.5, 0.3, 0.2), (0.75, 0.5, 0.28))}
    s = args[1].replace(".png", "_%d.png"); O = lambda *l: [(OBJ["SM_DW_" + n], x, y, 0, yaw) for n, x, y, yaw in l if "SM_DW_" + n in OBJ]
    for i, (l, eye, look, lens) in enumerate([
        (O(("Colossus_Head", 0, 0, 0), ("Colossus_Hand", 500, 1150, -20)), (2100, -900 if not ONLY else -300, 260), (0, 250 if not ONLY else 0, 600), 26 if not ONLY else 36), (O(("Guardian", 0, -500, 0), ("Guardian", 0, 500, 0), ("Obelisk", 500, 0, 0), ("Obelisk_Broken", 300, 1000, 0), ("Ruin_Arch", -500, 0, 0)), (1900, -700, 260), (0, 150, 480), 26),
        (O(("Ruin_A", 0, 0, 0), ("Ruin_B", 1100, 200, 90)), (-600, -1100, 700), (300, 0, 0), 26), (O(("Excavator", 0, 0, 0),), (2200, -2600, 500), (100, 0, 700), 26),
        (O(("Truck", 0, 0, 0), ("Conveyor", -300, 900, 0), ("Cabin", 900, 500, -140), ("Gantry", 900, 1500, 0)), (1100, -900, 380), (250, 400, 220), 24), (O(("Marquee", 0, 0, 0), ("Tent", 900, 200, 60), ("Lamps", 0, -520, 0), ("FindsTable", 0, -60, 0), ("Crates", -260, 120, 0)), (500, -1200, 260), (150, 0, 170), 24),
        (O(("Crates", 0, 0, 0), ("CrateOpen", 330, 0, 0), ("FindsTable", 650, 0, 0), ("Sieve", 1000, 0, 0), ("Reel", 1300, 0, 0), ("Generator", 0, 420, 0), ("Tank", 420, 460, 0), ("Drums", 760, 420, 0), ("Cart", 1040, 420, 0), ("Fence", 1400, 480, 0), ("Sandbags", 1600, 100, 20)), (800, -950, 560), (800, 200, 40), 22),
        (O(("Urns", 0, 0, 0), ("Shelf", 0, 300, 0), ("Offering", 350, 0, 0), ("Shrub", 620, 0, 0), ("DeadTree", 900, 250, 0), ("Banner", 1300, 100, -90), ("Cables", 500, -260, 0)), (450, -900, 330), (500, 100, 110), 24)]):
        if l: view(l, s % i, eye, look, tint=T, lens=lens)
