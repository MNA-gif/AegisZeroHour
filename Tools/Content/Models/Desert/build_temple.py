# GDD §7.3 · the Crimson Temple (own models, level coordinates of L_Ch3_CrimsonTemple): carved front, the buried stepped pyramid, every
# room from the entrance hall to the prototype vault, and what stands in them. The rooms come from ONE floor plan (PLAN): walls,
# lintels, floors and roofs are laid stone by stone where the plan says "room next to rock".
# Vertex colour: R = soot / shade, G = drifted sand, B = random per stone.
# blender --background --factory-startup --python build_temple.py -- <out folder> [preview.png]
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Stone", "Concrete", "Steel", "Glow", "Gold"]
OBJ = {}
V = Vector
lerp = lambda a, b, t: a + (b - a) * t
clamp = lambda v, a=0.0, b=1.0: max(a, min(b, v))
smooth = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(clamp((v - a) / (b - a)))


def keep(p, **kw):
    OBJ[p.name] = p.done(**kw); return OBJ[p.name]


def block(p, o, u, v, n, a0, a1, b0, b1, d0, d1, mat, c):
    """Box in the frame o + u*a + v*b + n*d (d1 = the side that is seen)."""
    q = [p.vert(tuple(o + u * a + v * b + n * d), c) for d in (d0, d1) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
    turn = u.cross(v).dot(n) * (a1 - a0) * (b1 - b0) * (d1 - d0) > 0                # the export mirrors y: a right-handed frame would come out inside out
    for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        p.face([q[k] for k in (f[::-1] if turn else f)], mat)


def cut(a0, a1, b0, b1, holes):
    """The rectangle without the holes, as rectangles."""
    R = [(a0, a1, b0, b1)]
    for h in holes:
        out = []
        for r in R:
            x0, x1, y0, y1 = max(r[0], h[0]), min(r[1], h[1]), max(r[2], h[2]), min(r[3], h[3])
            if x0 >= x1 or y0 >= y1:
                out.append(r); continue
            for q in ((r[0], x0, r[2], r[3]), (x1, r[1], r[2], r[3]), (x0, x1, r[2], y0), (x0, x1, y1, r[3])):
                if q[1] - q[0] > 1 and q[3] - q[2] > 1:
                    out.append(q)
        R = out
    return R


def stones(p, o, u, v, n, La, Lb, rnd, holes=(), row=(70, 105), wide=(120, 260), deep=34, jit=3.5, mat="Stone", gap=1.2, soot=None, sand=None, chip=0.03, ext=(0, 0, 0, 0)):
    """Courses of stones on a solid backing."""
    # ext = how far the backing goes on past each side (closes the joints between walls, floor and roof against light)
    for r in cut(-ext[0], La + ext[1], -ext[2], Lb + ext[3], holes):
        block(p, o, u, v, n, r[0], r[1], r[2], r[3], -deep - 30, -deep * 0.55, mat, (0.8, 0, 0.5, 1))
    b = 0.0
    while b < Lb - 1:
        h = rnd.uniform(*row); h = Lb - b if Lb - b - h < row[0] * 0.6 else h; a = -rnd.uniform(0, wide[0])
        while a < La - 1:
            w = rnd.uniform(*wide); w = La - a if La - a - w < wide[0] * 0.5 else w
            for r in cut(max(a, 0), min(a + w, La), b, b + h, holes):
                if r[1] - r[0] < 6 or r[3] - r[2] < 6:
                    continue
                d = rnd.uniform(-jit, jit) - (rnd.uniform(6, 16) if rnd.random() < chip else 0)
                k = soot(b) if soot else 0.0; g = sand(b) if sand else 0.0
                block(p, o, u, v, n, r[0] + gap, r[1] - gap, r[2] + gap, r[3] - gap, -deep, d, mat, (k, g, rnd.random(), 1))
            a += w
        b += h


# ---------------------------------------------------------------- floor plan: (zone, x0, x1, y0, y1, height)
PLAN = [
    ("Hall", 15900, 16000, -450, 450, 800), ("Hall", 16000, 18000, -1400, 1400, 900),
    ("Hall", 18000, 18300, 850, 1200, 320), ("Hall", 18000, 18300, -1300, -900, 420),
    ("Catacombs", 18300, 18900, 700, 2200, 420), ("Catacombs", 18900, 20100, 1500, 1850, 330), ("Catacombs", 20100, 21100, 900, 2300, 470),
    ("Catacombs", 18450, 18750, 2200, 3000, 330), ("Catacombs", 18300, 19300, 3000, 3700, 420), ("Catacombs", 19300, 20600, 3250, 3550, 330),
    ("Catacombs", 20600, 21700, 2800, 3700, 470), ("Catacombs", 20800, 21100, 2300, 2800, 330), ("Catacombs", 21100, 22100, 1500, 1850, 330),
    ("Catacombs", 22100, 23000, 1000, 2600, 420), ("Catacombs", 21700, 22700, 3100, 3400, 330), ("Catacombs", 22400, 22700, 2600, 3100, 330),
    ("Catacombs", 23000, 23100, 1050, 1400, 330),
    ("Pool", 18300, 19400, -3700, -800, 1500), ("Pool", 19400, 21900, -3300, -1200, 1500), ("Pool", 21900, 22900, -3700, -800, 1500), ("Pool", 22900, 23100, -1450, -950, 420),
    ("Ante", 23100, 23900, -1600, 1600, 700), ("Ante", 23900, 24000, -250, 250, 450),
    ("Seal", 24000, 27000, -1500, 1500, 1300), ("Seal", 25700, 26000, 1500, 1700, 300), ("Seal", 25500, 26200, 1700, 2150, 340), ("Seal", 27000, 27200, -350, 350, 600),
    ("Server", 27200, 33200, -3000, 3000, 1600), ("Server", 29900, 30500, 3000, 4000, 500), ("Server", 29900, 30500, -4000, -3000, 500), ("Server", 26400, 27200, 2000, 2600, 500),
    ("Records", 33200, 33300, -250, 250, 400), ("Records", 33300, 35200, -900, 900, 500), ("Records", 35200, 35760, -450, 450, 600),
    ("Vault", 44840, 45200, -450, 450, 600), ("Vault", 45200, 47000, -900, 900, 600),
]
OPEN_ENDS = [(15900, 15900, -450, 450), (35800, 35800, -450, 450), (44800, 44800, -450, 450)]   # no wall there
CELL = 50


def rooms():
    H = {}
    for i, (_, x0, x1, y0, y1, h) in enumerate(PLAN):
        for a in range(int(x0 // CELL), int(-(-x1 // CELL))):
            for b in range(int(y0 // CELL), int(-(-y1 // CELL))):
                H[(a, b)] = i
    hgt = lambda c: PLAN[H[c]][5] if c in H else 0
    P = {}; rnd = random.Random(73)
    dark = lambda zone: (lambda b: smooth(260, 60, abs(b - 260)) * 0.25) if zone == "Catacombs" else (lambda b: 0.0)
    low = lambda b: smooth(120, 0, b) * 0.7
    runs = {}
    for (a, b), i in H.items():                                                 # each side of each cell where the neighbour is lower
        for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            h2 = hgt((a + da, b + db)); h1 = PLAN[i][5]
            if h2 >= h1:
                continue
            line = (a + (da > 0)) if da else (b + (db > 0)); along = b if da else a
            x, y = (line * CELL, along * CELL) if da else (along * CELL, line * CELL)
            if h2 == 0 and any(x0 <= x <= x1 and y0 <= y < y1 and da for x0, x1, y0, y1 in OPEN_ENDS):
                continue
            runs.setdefault((i, da, db, line, h2), []).append(along)
    for (i, da, db, line, h2), al in runs.items():
        zone, h1 = PLAN[i][0], PLAN[i][5]; p = P.setdefault(zone, Part("SM_Temple_" + zone, M)); al.sort(); s = 0
        for k in range(1, len(al) + 1):
            if k == len(al) or al[k] != al[k - 1] + 1:
                a0, a1 = al[s] * CELL, (al[k - 1] + 1) * CELL; s = k
                n = V((-da, -db, 0)); u = V((0, 1, 0)) if da else V((1, 0, 0)); o = V((line * CELL, a0, h2)) if da else V((a0, line * CELL, h2))
                small = zone in ("Catacombs",) or h1 < 460
                rock = lambda q: hgt((line - (da < 0) * 0 - (1 if da > 0 else 0), q) if da else (q, line - (1 if db > 0 else 0))) == 0   # is the corner closed?
                e0, e1 = (66 if rock(a0 // CELL - 1) else 0), (66 if rock(a1 // CELL) else 0)
                stones(p, o, u, V((0, 0, 1)), n, a1 - a0, h1 - h2, rnd, row=(46, 70) if small else (72, 108), wide=(80, 170) if small else (130, 270), soot=dark(zone), sand=low if h2 == 0 else None, ext=(e0, e1, 60 if h2 == 0 else 0, 70))
                L = a1 - a0
                if h2 == 0 and L > 500 and not small:                          # plinth, cornice, pilasters
                    block(p, o, u, V((0, 0, 1)), n, 0, L, 0, 46, 0, 22, "Stone", (0.1, 0.5, 0.4, 1)); block(p, o, u, V((0, 0, 1)), n, 0, L, h1 - 60, h1 - 26, 0, 30, "Stone", (0, 0, 0.7, 1)); block(p, o, u, V((0, 0, 1)), n, 0, L, h1 - 26, h1, 0, 46, "Stone", (0, 0, 0.3, 1))
                    m = max(1, round(L / 620)); zf = h1 * 0.62
                    for q in range(m + 1):
                        c = clamp(L * q / m, 45, L - 45); block(p, o, u, V((0, 0, 1)), n, c - 45, c + 45, 46, h1 - 60, 0, 26, "Stone", (0, 0, rnd.random(), 1)); block(p, o, u, V((0, 0, 1)), n, c - 56, c + 56, h1 - 130, h1 - 60, 0, 36, "Stone", (0, 0, rnd.random(), 1))
                    if zone in ("Hall", "Seal", "Server", "Ante", "Pool"):       # carved band: sun, bars, sun
                        c = 70.0; k2 = 0
                        while c < L - 60:
                            if k2 % 4 == 0:
                                for e in (0, 1, 2):
                                    block(p, o, u, V((0, 0, 1)), n, c - 26 + e * 9, c + 26 - e * 9, zf - 26 + e * 9, zf + 26 - e * 9, 0, 6 + e * 5, "Gold" if e == 2 else "Stone", (0.2, 0, 0.2 * e, 1))
                            else:
                                for e in (-1, 0, 1):
                                    block(p, o, u, V((0, 0, 1)), n, c + e * 16 - 5, c + e * 16 + 5, zf - 24 + 8 * abs(e), zf + 24 - 8 * abs(e), 0, 8, "Stone", (0.3, 0, 0.6, 1))
                            c += 74; k2 += 1
                        for z in (zf - 48, zf + 36):
                            block(p, o, u, V((0, 0, 1)), n, 0, L, z, z + 12, 0, 12, "Stone", (0.15, 0, 0.5, 1))
    for i, (zone, x0, x1, y0, y1, h) in enumerate(PLAN):
        p = P[zone]; big = min(x1 - x0, y1 - y0) > 700; hol = []
        if zone == "Pool" and x0 == 19400:
            hol = [(0, 2500, 0, 2100)]                                          # the sand lies here
        stones(p, V((x0, y0, 0)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), x1 - x0, y1 - y0, rnd, hol, row=(110, 170) if big else (80, 120), wide=(140, 250) if big else (90, 170), deep=20, jit=1.0, chip=0.0, sand=lambda b: 0.0 if rnd.random() < 0.7 else 0.35, ext=(60, 60, 60, 60))
        roof = [(1000, 1420, 700, 1050)] if zone == "Pool" and x0 == 19400 else [(1250, 1750, 1250, 1750)] if zone == "Seal" and h == 1300 else [(700, 1150, 1100, 1700)] if zone == "Hall" and h == 900 else [(2650, 3350, 2650, 3350)] if h == 1600 else []
        stones(p, V((x0, y0, h)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, -1)), x1 - x0, y1 - y0, rnd, roof, row=(130, 200), wide=(200, 330), deep=26, jit=4.0)
        for r in roof:                                                          # shaft up to the light, with broken edges
            for k in range(26):
                e = rnd.random(); s = rnd.randrange(4); cx, cy = (lerp(r[0], r[1], e), r[2 + s]) if s < 2 else (r[s - 2], lerp(r[2], r[3], e))
                p.box((x0 + cx, y0 + cy, h + rnd.uniform(0, 30)), (rnd.uniform(50, 130), rnd.uniform(50, 130), rnd.uniform(40, 80)), "Stone", rnd.random() * 3, rnd.uniform(-.3, .3), rnd.uniform(-.3, .3))
            for (o, u, n, L) in ((V((x0 + r[0], y0 + r[2], h)), V((1, 0, 0)), V((0, 1, 0)), r[1] - r[0]), (V((x0 + r[0], y0 + r[3], h)), V((1, 0, 0)), V((0, -1, 0)), r[1] - r[0]),
                                 (V((x0 + r[0], y0 + r[2], h)), V((0, 1, 0)), V((1, 0, 0)), r[3] - r[2]), (V((x0 + r[1], y0 + r[2], h)), V((0, 1, 0)), V((-1, 0, 0)), r[3] - r[2])):
                stones(p, o, u, V((0, 0, 1)), n, L, 700, rnd)
        if big and h >= 600:                                                    # roof beams
            n = max(2, round((x1 - x0) / 700)); up = h
            for k in range(1, n):
                x = x0 + (x1 - x0) * k / n
                if any(x0 + r[0] - 70 < x < x0 + r[1] + 70 for r in roof):
                    continue
                block(p, V((x, y0, up)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, -1)), -55, 55, 0, y1 - y0, 0, 84, "Concrete" if zone in ("Server", "Records", "Vault") else "Stone", (0.1, 0, rnd.random(), 1))
    # Server temple: brutalist concrete poured into the old hall: galleries on both long sides, stairs, piers.
    p = P["Server"]; C = lambda: (0.0, 0.0, rnd.random(), 1)
    for s in (-1, 1):
        def conc(x0, x1, y0, y1, z0, z1, m="Concrete"):
            a, b = sorted((s * y0, s * y1)); block(p, V((x0, a, 0)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), 0, x1 - x0, 0, b - a, z0, z1, m, C())
        for x in range(28200, 32200, 500):
            conc(x + 1, x + 499, 2420, 2990, 460, 500); conc(x + 215, x + 285, 2440, 2990, 400, 460)
        for x in (28300, 29250, 31150, 32100):
            conc(x - 60, x + 60, 2440, 2560, 0, 460); conc(x - 80, x + 80, 2420, 2580, 380, 460)
        conc(28200, 29700, 2400, 2424, 500, 590); conc(30700, 32200, 2400, 2424, 500, 590)
        for x in (28200, 28950, 29700, 30700, 31450, 32200):
            conc(x - 12, x + 12, 2392, 2432, 500, 604)
        for q in range(20):                                                     # stairs from both ends, all steps alike (the last one was 50 cm and stopped the player, 23.12.2026)
            top = 500 * (19.5 - q) / 20.5 + 0.5; conc(28200 - 40 * (q + 1), 28200 - 40 * q, 2560, 2990, 0, top); conc(32200 + 40 * q, 32200 + 40 * (q + 1), 2560, 2990, 0, top)
        for x in (28700, 31700):                                                # cable trunks along the gallery front
            conc(x - 400, x + 400, 2404, 2420, 430, 455, "Steel")
    for x, y in ((28500, -1300), (28500, 1300), (31900, -1300), (31900, 1300)):   # piers to the roof
        block(p, V((x, y, 0)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), -130, 130, -130, 130, 0, 1600, "Concrete", C())
        for z in (0, 500, 1010):
            block(p, V((x, y, 0)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), -165, 165, -165, 165, z, z + (90 if z == 0 else 40), "Concrete", C())
        for a in (-1, 1):
            block(p, V((x, y, 0)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), a * 132 - 3, a * 132 + 3, -8, 8, 130, 480, "Glow", C())
    # Platform of the tower: two steps, lanes to slide in all round.
    for r, z in ((620, 24), (560, 48)):
        block(p, V((30200, 0, 0)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), -r, r, -r, r, 0, z, "Concrete", C())
    for q in P.values():
        keep(q, bevel=2.2, angle=30, uv=2.0, flip=False)


def facade():
    """The front in the canyon wall, looks west (-x). Its front plane is x 15900; 3600 wide, 2300 high."""
    p = Part("SM_Temple_Facade", M); rnd = random.Random(4); X = 15900; u, v, n = V((0, 1, 0)), V((0, 0, 1)), V((-1, 0, 0)); o = V((X, -1800, 0)); c = lambda: (0, 0, rnd.random(), 1)
    B = lambda a0, a1, b0, b1, d0, d1, m="Stone": block(p, o, u, v, n, a0, a1, b0, b1, d0, d1, m, c())
    door = [(1350, 2250, 0, 800)]
    stones(p, o, u, v, n, 3600, 2300, rnd, door, row=(85, 125), wide=(150, 300), jit=5, sand=lambda b: smooth(200, 0, b), chip=0.07)
    for a0, a1, k0, k1 in ((-60, 1330, 40, 0), (2270, 3660, 0, 40)):                # plinth, open at the door
        B(a0, a1, 0, 70, 0, 160); B(a0 + k0, a1 - k1, 70, 120, 0, 120)
    door_steps = [(1200, 2400, 0, 24, 160, 330), (1260, 2340, 24, 48, 160, 260)]
    for s in door_steps[:1]:
        B(*s)
    for k in range(6):                                                          # half columns
        a = 230 + k * 628; w = 105
        if abs(a - 1800) < 420:
            a = 1800 + (470 if a > 1800 else -470) * 1.06
        B(a - 145, a + 145, 70, 160, 60, 210); B(a - 125, a + 125, 160, 200, 60, 190)
        for q in range(5):
            t0, t1 = math.pi * q / 5, math.pi * (q + 1) / 5; z = 200.0
            while z < 1130:
                h = min(rnd.uniform(150, 230), 1130 - z); a0, a1 = sorted((a - w * math.cos(t0), a - w * math.cos(t1))); B(a0 + 1, a1 - 1, z + 1, z + h - 1, 30, 70 + 105 * math.sin((t0 + t1) / 2)); z += h
        for q in range(4):
            B(a - 110 - 14 * q, a + 110 + 14 * q, 1130 + 26 * q, 1156 + 26 * q, 40, 185 + 12 * q)
    for z, h, d in ((1236, 90, 180), (1326, 34, 210), (1360, 110, 160), (1470, 30, 200), (1500, 44, 250)):   # entablature
        B(-40, 3640, z, z + h, 0, d)
    for k in range(30):
        B(60 + k * 118, 118 + k * 118, 1376, 1456, 150, 176, "Gold" if k % 3 == 1 else "Stone")
    for k in range(5):                                                          # upper storey: niches with guardians
        a = 360 + k * 720; B(a - 210, a - 150, 1544, 2020, 0, 120); B(a + 150, a + 210, 1544, 2020, 0, 120); B(a - 240, a + 240, 2020, 2070, 0, 150)
        if k != 2:
            for (w, z0, z1, d) in ((82, 1544, 1600, 110), (62, 1600, 1720, 84), (78, 1720, 1850, 92), (46, 1850, 1880, 66), (40, 1880, 1960, 74), (60, 1950, 1975, 80)):
                B(a - w, a + w, z0, z1, 10, d)
            for s in (-1, 1):
                a0, a1 = sorted((a + s * 78, a + s * 104)); B(a0, a1, 1660, 1840, 20, 78)
        else:
            for r, d in ((150, 60), (122, 84), (92, 104)):
                for q in range(16):
                    t = q * math.pi / 8; p.box((X - d, a - 1800 + math.cos(t) * r, 1790 + math.sin(t) * r), (30, r * 0.44, 34), "Gold" if r == 92 else "Stone", 0, 0, t + math.pi / 2)
    for z, h, d in ((2070, 40, 170), (2110, 80, 130), (2190, 34, 220)):
        B(-40, 3640, z, z + h, 0, d)
    for a0, a1 in ((1240, 1350), (2250, 2360)):                                 # door frame
        B(a0, a1, 24, 840, 0, 150); B(a0 + 20, a1 - 20, 120, 760, 150, 166, "Gold")
    B(1240, 2360, 800, 930, 0, 170); B(1200, 2400, 930, 970, 0, 210)
    for k in range(9):
        B(1290 + 118 * k, 1340 + 118 * k, 836, 896, 170, 184, "Gold")
    for (y, z, r) in ((-1500, 60, 170), (1350, 50, 140), (1620, 40, 110), (-900, 30, 90)):   # fallen stones
        for k in range(5):
            p.box((X - 330 - rnd.random() * 260, y + rnd.uniform(-r, r), z * 0.6), (rnd.uniform(60, 170), rnd.uniform(60, 150), rnd.uniform(50, 110)), "Stone", rnd.random() * 3, rnd.uniform(-.4, .4), rnd.uniform(-.4, .4))
    keep(p, bevel=3.0, angle=30, uv=2.0, flip=False)


def pyramid():
    """What the desert left of the pyramid: steps of stone out of a mound of sand (roof of the whole complex)."""
    p = Part("SM_Temple_Pyramid", ["Stone"]); nx, ny = 210, 210; P, C = [], []
    X0, X1, Y0, Y1 = 15960, 37200, -11000, 11000; cx, half, H = 26800.0, 8200.0, 6400.0
    for i in range(nx + 1):
        rp, rc = [], []
        for j in range(ny + 1):
            x, y = lerp(X0, X1, i / nx), lerp(Y0, Y1, j / ny); d = max(abs(x - cx), abs(y)); k = (half - d) / half
            step = math.floor(k * 15) / 15 + smooth(0.80, 1.0, k * 15 % 1) / 15; broke = 160 * fbm(x / 700, y / 700, 2.0, 4) * (1 if k > 0 else 0)
            sand = 2050 + 950 * fbm(x / 5200, y / 5200, 1.0, 4) * smooth(0, 3000, x - X0) + 700 * smooth(3000, 9000, abs(y)) - 500 * smooth(0.0, 0.5, k) - 900 * smooth(1300, 0, x - X0) * smooth(1800, 600, abs(y))
            pyr = 900 + (H - 900) * step + broke if k > 0 else -1e4; top = H * 0.86 + 220 * fbm(x / 500, y / 500, 7, 3); pyr = min(pyr, top); z = max(sand, pyr)
            rp.append((x, y, z)); rc.append((0.4 * smooth(0.6, 0.8, k * 15 % 1) * (1 - smooth(0.9, 1.0, k * 15 % 1)) if pyr > sand else 0, 1 - smooth(-60, 120, pyr - sand), noise.cell((x / 420, y / 420, step * 15)), 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Stone"); o = p.done(angle=30, uv=2.0); facing_up(o); OBJ[p.name] = o


# ---------------------------------------------------------------- things that stand in the rooms (origin on the floor)
def pillar(name, h, broken=0.0):
    p = Part(name, M); rnd = random.Random(int(h) + int(broken * 10)); c = lambda: (0, 0, rnd.random(), 1); B = lambda r, z0, z1, m="Stone": block(p, V((0, 0, 0)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), -r, r, -r, r, z0, z1, m, c())
    B(95, 0, 40); B(84, 40, 70); z = 70.0; top = h - 120 if not broken else h * broken
    while z < top - 1:
        dh = min(rnd.uniform(70, 110), top - z); r = 62 - 6 * z / h; n = 12; col = c()
        lo = [p.vert((math.cos(t) * r, math.sin(t) * r, z + 1), col) for t in [k * 2 * math.pi / n for k in range(n)]]
        tilt = rnd.uniform(-30, 30) if broken and z + dh >= top - 1 else 0
        hi = [p.vert((math.cos(t) * r, math.sin(t) * r, z + dh - 1 + tilt * math.cos(t)), col) for t in [k * 2 * math.pi / n for k in range(n)]]
        p.face(lo[::-1], "Stone"); p.face(hi, "Stone")
        for k in range(n):
            p.face((lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]), "Stone")
        z += dh
    if not broken:
        B(66, h - 120, h - 96, "Gold"); B(78, h - 96, h - 60); B(92, h - 60, h - 30); B(108, h - 30, h)
    keep(p, bevel=2.5, angle=40, uv=1.6)


def fallen():
    """A column that lies across the way: 180 high, 900 long along x."""
    p = Part("SM_Temple_ColumnFallen", M); rnd = random.Random(9); x = -450.0
    while x < 440:
        L = rnd.uniform(110, 170); L = min(L, 450 - x); r = 88; n = 14; dy, dz = rnd.uniform(-9, 9), rnd.uniform(-6, 4); a = rnd.random(); col = (0, 0, rnd.random(), 1)
        R = [[p.vert((xx, dy + math.cos(t + a) * r, 84 + dz + math.sin(t + a) * r), col) for t in [k * 2 * math.pi / n for k in range(n)]] for xx in (x + 2, x + L - 2)]
        p.face(R[0][::-1], "Stone"); p.face(R[1], "Stone")
        for k in range(n):
            p.face((R[0][k], R[0][(k + 1) % n], R[1][(k + 1) % n], R[1][k]), "Stone")
        x += L
    for k in range(12):
        s = rnd.choice((-1, 1)); p.box((rnd.uniform(-480, 480), s * rnd.uniform(80, 130), 14), (rnd.uniform(30, 80), rnd.uniform(30, 70), rnd.uniform(26, 50)), "Stone", rnd.random() * 3, rnd.uniform(-.5, .5), rnd.uniform(-.5, .5))
    keep(p, bevel=2.5, angle=40, uv=1.6)


def sarcophagus(name, opened):
    p = Part(name, M); rnd = random.Random(3); c = lambda: (0, 0, rnd.random(), 1)
    B = lambda x0, x1, y0, y1, z0, z1, m="Stone": block(p, V((0, 0, 0)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), x0, x1, y0, y1, z0, z1, m, c())
    B(-150, 150, -70, 70, 0, 22); B(-140, 140, -62, 62, 22, 34)
    for a in (B(-134, 134, -56, -40, 34, 96), B(-134, 134, 40, 56, 34, 96), B(-134, -116, -40, 40, 34, 96), B(116, 134, -40, 40, 34, 96), B(-116, 116, -40, 40, 34, 44)):
        pass
    for k in range(7):
        for s in (-1, 1):
            a, b = sorted((s * 56, s * 60)); B(-120 + k * 36, -98 + k * 36, a, b, 46, 86, "Gold" if k % 3 == 0 else "Stone")
    def lid(dx, dy, dz, roll, yaw):
        for (w, l, z, h) in ((66, 144, 96, 14), (56, 132, 110, 12), (40, 118, 122, 12)):
            p.box((dx, dy, z + dz + h / 2), (l * 2, w * 2, h), "Stone", yaw, 0, roll)
        p.box((dx, dy, 140 + dz), (150, 24, 8), "Gold", yaw, 0, roll)
    if opened:
        lid(18, 92, -44, 0.62, 0.08)
    else:
        lid(0, 0, 0, 0, 0)
    keep(p, bevel=2.0, angle=35, uv=1.4)


def small():
    p = Part("SM_Temple_TorchHolder", M)                                         # on a wall, looks along +x
    p.box((3, 0, 0), (6, 26, 44), "Stone"); p.tube((4, 0, -12), (26, 0, 2), 2.4, "Steel"); p.tube((26, 0, -16), (30, 0, 34), 3.4, "Steel", 8, 5.0)
    for t in range(6):
        a = t * math.pi / 3; p.tube((30 + math.cos(a) * 6, math.sin(a) * 6, 24), (30 + math.cos(a) * 11, math.sin(a) * 11, 44), 1.0, "Gold", 5)
    p.tube((30, 0, 30), (30, 0, 40), 8.5, "Gold", 10, 10.5); keep(p, bevel=0.5, uv=0.6)
    p = Part("SM_Temple_Brazier", M)
    for t in range(3):
        a = t * 2.094; p.path([(math.cos(a) * 40, math.sin(a) * 40, 0), (math.cos(a) * 16, math.sin(a) * 16, 50), (math.cos(a) * 34, math.sin(a) * 34, 96)], 3.4, "Steel")
    p.tube((0, 0, 82), (0, 0, 108), 20, "Steel", 14, 46); p.tube((0, 0, 100), (0, 0, 112), 46, "Gold", 14, 48); keep(p, bevel=0.6, uv=0.8)
    p = Part("SM_Temple_MirrorBase", M); rnd = random.Random(8)                  # three round steps and a stone fork
    for r, z0, z1 in ((92, 0, 18), (74, 18, 40), (44, 40, 78)):
        p.tube((0, 0, z0), (0, 0, z1), r, "Stone", 16)
    p.tube((0, 0, 78), (0, 0, 90), 30, "Gold", 16); keep(p, bevel=1.6, uv=1.2)
    p = Part("SM_Temple_MirrorDisc", M)                                          # origin = middle of the disc, looks along +x
    p.tube((-5, 0, 0), (3, 0, 0), 74, "Gold", 40); p.tube((3, 0, 0), (5, 0, 0), 66, "Steel", 40)
    for k in range(16):
        a = k * math.pi / 8; r = 92 if k % 2 == 0 else 84; p.hull([(d, math.cos(a + e) * q, math.sin(a + e) * q) for d in (-4, 2) for e, q in ((-0.13, 72), (0.13, 72), (0, r))], "Gold")
    for s in (-1, 1):
        p.path([(-6, s * 78, 0), (-6, s * 80, -56), (0, s * 24, -86)], 4.5, "Steel"); p.tube((-6, s * 66, 0), (-6, s * 86, 0), 5, "Gold")
    keep(p, bevel=0.5, uv=1.0)
    p = Part("SM_Temple_Eye", M); rnd = random.Random(21)                        # an eye in the wall: origin = middle of the iris, looks along +x
    p.tube((-34, 0, 0), (-6, 0, 0), 104, "Stone", 28)
    for k in range(18):                                                          # collar of stones, deep: light from aside does not reach the iris
        a0, a1 = k * math.pi / 9 + 0.02, (k + 1) * math.pi / 9 - 0.02; d = 44 + rnd.uniform(-5, 5); r1 = 112 + (10 if k % 3 == 0 else rnd.uniform(-4, 3))
        p.hull([(x, math.cos(a) * r, math.sin(a) * r) for x, r0 in ((-20, 66), (d, 72)) for a in (a0, (a0 + a1) / 2, a1) for r in (r0, r1)], "Stone")
        if k % 3 == 0:
            a = (a0 + a1) / 2; p.hull([(x, math.cos(a + e) * r, math.sin(a + e) * r) for x in (d - 4, d + 5) for e, r in ((-0.07, 80), (0.07, 80), (0, 116))], "Gold")
    for k in range(24):
        a0, a1 = k * math.pi / 12, (k + 1) * math.pi / 12; p.hull([(x, math.cos(a) * r, math.sin(a) * r) for x in (-10, 6) for a in (a0, a1) for r in (55, 67)], "Gold")
    keep(p, bevel=1.4, uv=1.2)
    p = Part("SM_Temple_EyeIris", M)
    p.tube((-9, 0, 0), (-5, 0, 0), 55, "Glow", 40); p.tube((-5, 0, 0), (4, 0, 0), 13, "Gold", 20, 8)
    for k in range(12):                                                          # curved blades like an iris
        a = k * math.pi / 6; q = [(math.cos(a + t * 0.75) * lerp(13, 55, t), math.sin(a + t * 0.75) * lerp(13, 55, t)) for t in (0, 0.33, 0.66, 1)]
        for (y0, z0), (y1, z1) in zip(q, q[1:]):
            p.tube((-4, y0, z0), (-4, y1, z1), 2.3, "Gold", 5)
    keep(p, bevel=0.3, uv=0.8)
    for s, nm in ((-1, "L"), (1, "R")):                                          # seal: two halves, 700 x 600, front looks to -x
        p = Part("SM_Temple_Seal_" + nm, M); rnd = random.Random(5); a, b = sorted((0, s * 350)); u, v, n = V((0, 1, 0)), V((0, 0, 1)), V((-1, 0, 0))
        block(p, V((0, 0, 0)), u, v, n, a + 1, b - 1, 0, 600, -30, 14, "Stone", (0.1, 0, 0.5, 1))
        for r0, r1, d, m in ((250, 285, 26, "Stone"), (205, 238, 34, "Gold"), (120, 190, 24, "Stone"), (0, 84, 40, "Gold")):
            for k in range(14):
                t0 = -math.pi / 2 + k * math.pi / 14 + 0.012; t1 = t0 + math.pi / 14 - 0.024; q = []
                for d_ in (10, d):
                    q += [p.vert((-d_, s * math.cos(t) * max(r, 1.5), 300 + math.sin(t) * r), (0, 0, rnd.random(), 1)) for r, t in ((r0, t0), (r1, t0), (r1, t1), (r0, t1))]
                bmesh.ops.convex_hull(p.bm, input=q)
                for f in p.bm.faces:
                    if all(w in q for w in f.verts):
                        f.material_index = M.index(m)
        for k in range(5):
            y0, y1 = sorted((s * 300, s * 336)); block(p, V((0, 0, 0)), u, v, n, y0, y1, 40 + k * 110, 120 + k * 110, 10, 24, "Gold" if k == 2 else "Stone", (0, 0, rnd.random(), 1))
        keep(p, bevel=1.4, uv=1.4)
    p = Part("SM_Temple_Rubble", M); rnd = random.Random(12)
    for k in range(34):
        a, r = rnd.random() * 6.28, rnd.random() ** 0.7 * 150; s = rnd.uniform(26, 78) * (1.2 - r / 200); p.box((math.cos(a) * r, math.sin(a) * r, max(8, 60 - r * 0.42) * rnd.random() + 8), (s * 1.4, s, s * 0.8), "Stone", rnd.random() * 3, rnd.uniform(-.6, .6), rnd.uniform(-.6, .6))
    keep(p, bevel=2.2, angle=35, uv=1.4)
    p = Part("SM_Temple_Urn", M); prof = [(0, 14), (4, 17), (18, 25), (40, 30), (56, 25), (66, 13), (74, 11), (80, 16), (82, 14)]; n = 18
    R = [[p.vert((math.cos(t) * r, math.sin(t) * r, z), (0, 0, 0.6, 1)) for t in [k * 2 * math.pi / n for k in range(n)]] for z, r in prof]; p.face(R[0][::-1], "Stone"); p.face(R[-1], "Stone")
    for i in range(len(R) - 1):
        for k in range(n):
            p.face((R[i][k], R[i][(k + 1) % n], R[i + 1][(k + 1) % n], R[i + 1][k]), "Gold" if i == 4 else "Stone")
    keep(p, angle=60, uv=0.8)


def core():
    """The main server: a concrete monolith with glowing racks, 460 wide, 1250 high; roof cables go up."""
    p = Part("SM_Temple_ServerCore", M); rnd = random.Random(21); u = [(V((1, 0, 0)), V((0, 1, 0))), (V((0, 1, 0)), V((-1, 0, 0))), (V((-1, 0, 0)), V((0, -1, 0))), (V((0, -1, 0)), V((1, 0, 0)))]; v = V((0, 0, 1))
    c = lambda: (0, 0, rnd.random(), 1)
    block(p, V((0, 0, 0)), V((1, 0, 0)), V((0, 1, 0)), v, -170, 170, -170, 170, 0, 1240, "Steel", c())
    for a, n in u:
        o = n * 170; B = lambda a0, a1, b0, b1, d0, d1, m: block(p, o, a, v, n, a0, a1, b0, b1, d0, d1, m, c())
        B(-230, -150, 0, 1250, -40, 60, "Concrete"); B(-230, 230, 0, 70, -10, 60, "Concrete"); B(-150, 150, 1130, 1250, -10, 60, "Concrete")
        for z in (440, 800):
            B(-150, 150, z, z + 60, -10, 50, "Concrete")
        for z0, z1 in ((70, 440), (500, 800), (860, 1130)):
            for k in range(5):
                x = -145 + k * 58; z = z0 + 6
                while z < z1 - 20:
                    h = 26 if rnd.random() < 0.75 else 54; h = min(h, z1 - z - 6); B(x + 3, x + 55, z, z + h - 3, 0, rnd.uniform(14, 22), "Steel")
                    if rnd.random() < 0.62:
                        w = rnd.uniform(6, 38); B(x + 8, x + 8 + w, z + h * 0.4, z + h * 0.4 + 3.2, 14, 23.5, "Glow")
                    z += h
        for s in (-1, 1):
            B(s * 154 - 4, s * 154 + 4, 80, 1120, 56, 62, "Glow")
    for k in range(14):
        a = k * 2 * math.pi / 14; r = 110 + 40 * (k % 3); p.path([(math.cos(a) * r, math.sin(a) * r, 1230), (math.cos(a) * r * 1.2, math.sin(a) * r * 1.2, 1330), (math.cos(a) * r * 2.4, math.sin(a) * r * 2.4, 1420), (math.cos(a) * r * 3.2, math.sin(a) * r * 3.2, 1620)], 9, "Steel", 7)
    keep(p, bevel=1.4, angle=35, uv=2.0)
    p = Part("SM_Temple_Rack", M); block(p, V((0, 0, 0)), V((1, 0, 0)), V((0, 1, 0)), v, -45, 45, -60, 60, 0, 250, "Steel", c())   # front = +x
    for s in (-1, 1):
        block(p, V((0, 0, 0)), V((0, 1, 0)), v, V((1, 0, 0)), s * 58 - 6, s * 58 + 6, 0, 256, -48, 54, "Concrete", c())
    z = 14.0
    while z < 236:
        h = rnd.choice((14, 14, 28)); block(p, V((0, 0, 0)), V((0, 1, 0)), v, V((1, 0, 0)), -50, 50, z, z + h - 2, 40, 50, "Steel", c())
        for k in range(3):
            if rnd.random() < 0.6:
                y = -40 + 28 * k; block(p, V((0, 0, 0)), V((0, 1, 0)), v, V((1, 0, 0)), y, y + rnd.uniform(4, 18), z + 5, z + 7.4, 48, 51.4, "Glow", c())
        z += h
    keep(p, bevel=0.8, angle=35, uv=1.0)


WHAT = os.environ.get("KIT", "rooms,facade,pyramid,props").split(",")
if "rooms" in WHAT: rooms()
if "facade" in WHAT: facade()
if "pyramid" in WHAT: pyramid()
if "props" in WHAT:
    pillar("SM_Temple_Pillar_600", 600); pillar("SM_Temple_Pillar_900", 900); pillar("SM_Temple_Pillar_1300", 1300); pillar("SM_Temple_PillarBroken", 900, 0.42)
    fallen(); sarcophagus("SM_Temple_Sarcophagus", False); sarcophagus("SM_Temple_SarcophagusOpen", True); small(); core()
if args[0] != "-":
    for o in OBJ.values():
        export(o, args[0])
if len(args) > 1:
    T = {"Stone": ((0.45, 0.19, 0.10), (0.62, 0.36, 0.19)), "Concrete": ((0.30, 0.29, 0.28), (0.6, 0.4, 0.2)), "Steel": ((0.06, 0.06, 0.07), (0.1, 0.1, 0.1)), "Glow": ((0.7, 0.9, 1.0), (1, 1, 1)), "Gold": ((0.7, 0.42, 0.10), (0.7, 0.4, 0.1))}
    s = args[1].replace(".png", "_%d.png"); G = lambda n: (OBJ["SM_Temple_" + n], 0, 0, 0, 0)
    view([G("Facade"), G("Pyramid")], s % 1, (12200, -1500, 260), (16500, 100, 1300), tint=T)
    view([G("Seal"), (OBJ["SM_Temple_Seal_L"], 27000, 0, 0, 0), (OBJ["SM_Temple_Seal_R"], 27000, 0, 0, 0), (OBJ["SM_Temple_MirrorBase"], 25200, -900, 0, 0), (OBJ["SM_Temple_MirrorDisc"], 25200, -900, 175, 180)], s % 2, (24200, -1200, 200), (27000, 300, 420), lens=18)
    view([G("Server"), (OBJ["SM_Temple_ServerCore"], 30200, 0, 48, 0)], s % 3, (27500, -1900, 260), (30600, 500, 600), lens=18)
    view([G("Catacombs"), (OBJ["SM_Temple_Sarcophagus"], 20400, 1300, 0, 90), (OBJ["SM_Temple_SarcophagusOpen"], 20800, 1900, 0, 0)], s % 4, (20150, 1000, 170), (20900, 2000, 90), lens=18)
    view([(OBJ[n], x, y, 0, yaw) for n, x, y, yaw in (("SM_Temple_Pillar_600", 0, 0, 0), ("SM_Temple_PillarBroken", 0, 300, 0), ("SM_Temple_ColumnFallen", -300, 700, 60), ("SM_Temple_Sarcophagus", -400, 0, 60), ("SM_Temple_Rubble", -350, -350, 0), ("SM_Temple_Brazier", -600, 250, 0), ("SM_Temple_Urn", -650, 60, 0), ("SM_Temple_Rack", -100, -650, 180))], s % 5, (-1300, -100, 330), (0, 60, 160), lens=22)
    view([G("Seal")], s % 6, (26150, 1300, 180), (26150, 2200, 160), lens=18)
    view([(OBJ["SM_Temple_Eye"], 0, 0, 0, 0), (OBJ["SM_Temple_EyeIris"], 0, 0, 0, 0)], s % 7, (330, 170, 60), (0, 0, 0), lens=35, tint=T)
