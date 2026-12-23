# GDD §21.11 · what the ascent scene of Chapter 4 looks at: the tower of Helios in the storm (dark, fins, hundreds of lit windows, pipes, beacons), and above
# the clouds the palace front with columns, golden domes and sunburst, the open golden lift shaft, and the marble base the halls stand on.
# All in level coordinates (x, y as in the level); z = 0 is the sea deck for SM_Hv_Tower and the garden floor (12000) for the others.
# blender --background --factory-startup --python build_heaven_out.py -- <out folder or -> [preview.png]
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Marble", "MarbleWall", "Gold", "Warm", "SteelWet", "PanelDark", "Purple", "White", "Red", "Steel"]; pi, sin, cos = math.pi, math.sin, math.cos; OBJ = {}


def lathe(p, prof, mat, n, at, pick=None):
    rows = [[p.vert((at[0] + r * cos(2 * pi * k / n), at[1] + r * sin(2 * pi * k / n), at[2] + z)) for k in range(n)] for r, z in prof]
    for i in range(len(rows) - 1):
        for k in range(n): p.face((rows[i][k], rows[i][(k + 1) % n], rows[i + 1][(k + 1) % n], rows[i + 1][k]), pick(i) if pick else mat)


def box(p, x0, x1, y0, y1, z0, z1, m): p.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), m)


def put(p, **k): o = p.done(uv=2.0, **k); OBJ[o.name] = o; return o


def dome(p, x, y, z, r, h, n=40, ribs=12):
    c = [(r * 1.10, 0), (r * 1.10, h * .05), (r * 1.02, h * .08)] + [(r * cos(a * .1) , h * .08 + h * .66 * sin(a * .1)) for a in range(1, 15)] + [(r * .09, h * .76), (r * .12, h * .80), (r * .05, h * .86), (.5, h * 1.15)]
    lathe(p, c, "Gold", n, (x, y, z), lambda i: "Marble" if i < 2 else "Gold")
    for k in range(ribs): b = 2 * pi * k / ribs; p.path([(x + (r * cos(a * .1) + 3) * cos(b), y + (r * cos(a * .1) + 3) * sin(b), z + h * .08 + h * .66 * sin(a * .1)) for a in range(0, 15)], r * .018, "Gold", 6)


def column(p, x, y, z0, z1, r):
    box(p, x - r * 1.5, x + r * 1.5, y - r * 1.5, y + r * 1.5, z0, z0 + r * .5, "Marble"); H = z1 - z0; F = 20; rows = []
    prof = [(1.35, r * .5), (1.35, r * .8), (1.12, r * .95), (1.2, r * 1.15), (1.0, r * 1.4), (.98, H * .4), (.86, H - r * 2.4), (.95, H - r * 2.3), (.88, H - r * 2.1)]
    for t, z in prof: fl = t in (1.0, .98, .86); rows.append([p.vert((x + r * t * (1 - (.09 if fl and k % 2 else 0)) * cos(pi * k / F), y + r * t * (1 - (.09 if fl and k % 2 else 0)) * sin(pi * k / F), z0 + z)) for k in range(2 * F)])
    for i in range(len(rows) - 1):
        for k in range(2 * F): p.face((rows[i][k], rows[i][(k + 1) % (2 * F)], rows[i + 1][(k + 1) % (2 * F)], rows[i + 1][k]), "Gold" if i in (6, 7) else "Marble")
    lathe(p, [(r * .9, H - r * 2.1), (r * 1.0, H - r * 1.4), (r * 1.45, H - r * .55), (r * 1.5, H - r * .45)], "Gold", 24, (x, y, z0)); box(p, x - r * 1.6, x + r * 1.6, y - r * 1.6, y + r * 1.6, z1 - r * .45, z1, "Marble")
    for k in range(8): a = pi * k / 4; p.path([(x + r * (1.0 + .5 * sin(t * .5)) * cos(a), y + r * (1.0 + .5 * sin(t * .5)) * sin(a), z1 - r * 2.0 + r * .5 * t * .62) for t in range(5)], r * .09, "Gold", 6)


def arcade(p, axis, at, out, u0, u1, z0, z1, step):
    """a wall with pilasters, round arches and golden bands; axis = "x": it runs along x at y = at and looks to out (-1 / 1)"""
    P = (lambda u, d, z: (u, at + out * d, z)) if axis == "x" else (lambda u, d, z: (at + out * d, u, z))
    def b(ua, ub, da, db, za, zb, m): a, c = P(ua, da, za), P(ub, db, zb); p.box(tuple((a[i] + c[i]) / 2 for i in range(3)), tuple(abs(a[i] - c[i]) for i in range(3)), m)
    n = max(1, round((u1 - u0) / step)); w = (u1 - u0) / n; b(u0, u1, -60, 0, z0, z1, "MarbleWall"); b(u0, u1, -10, 46, z1 - 40, z1, "Marble"); b(u0, u1, -10, 36, z1 - 62, z1 - 40, "Gold"); b(u0, u1, -10, 60, z0 + (z1 - z0) * .30, z0 + (z1 - z0) * .30 + 26, "Gold")
    for i in range(n + 1):
        u = u0 + w * i; b(u - 34, u + 34, 0, 40, z0, z1 - 62, "Marble"); b(u - 44, u + 44, 0, 50, z1 - 130, z1 - 62, "Gold")
        if i == n: break
        c, r = u + w / 2, w / 2 - 78; s = z1 - 190 - r
        p.path([P(c - r, 8, z0 + (z1 - z0) * .32)] + [P(c - r * cos(pi * k / 14), 8, s + r * sin(pi * k / 14)) for k in range(15)] + [P(c + r, 8, z0 + (z1 - z0) * .32)], 13, "Gold", 8)
        q = [p.vert(P(c - r, 3, z0 + (z1 - z0) * .32))] + [p.vert(P(c - r * cos(pi * k / 14), 3, s + r * sin(pi * k / 14))) for k in range(15)] + [p.vert(P(c + r, 3, z0 + (z1 - z0) * .32))]; p.face(q if (axis == "x") == (out > 0) else q[::-1], "Marble")
        b(c - 7, c + 7, 3, 9, s - 170, s + r * .45, "Warm")


def front():
    p = Part("SM_Hv_Front", M); X = 18940
    for s in (-1, 1):
        arcade(p, "y", X, -1, *sorted((s * 380, s * 1760)), -1500, -40, 345); box(p, 18560, X, s * 400, s * 2050, -110, -20, "Marble"); box(p, 18540, X, s * 390, s * 2060, -20, 0, "Gold")
        for y in (470, 830, 1190, 1550): column(p, 18770, s * y, 0, 1180, 58)
        for y in (650, 1010, 1370):                                                                    # tall windows of light between the columns
            box(p, X - 16, X - 4, s * (y - 95), s * (y + 95), 120, 900, "Warm"); box(p, X - 30, X - 2, s * (y - 118), s * (y - 95), 90, 930, "Gold"); box(p, X - 30, X - 2, s * (y + 95), s * (y + 118), 90, 930, "Gold"); box(p, X - 34, X - 2, s * (y - 130), s * (y + 130), 900, 935, "Gold")
            for z in (310, 510, 710): box(p, X - 28, X - 2, s * (y - 96), s * (y + 96), z - 5, z + 5, "Gold")
            box(p, X - 26, X - 2, s * y - 5, s * y + 5, 120, 900, "Gold")
        for y in range(420, 1660, 62): box(p, 18554, 18566, s * y - 6, s * y + 6, 0, 88, "Marble")       # balustrade
        box(p, 18540, 18580, s * 400, s * 1680, 88, 104, "Gold")
        # corner tower with its dome
        lathe(p, [(330, -1500), (330, -60), (352, -60), (352, 0), (300, 14), (290, 1500), (330, 1520), (340, 1580), (300, 1590), (300, 1660)], "Marble", 48, (18930, s * 2080, 0), lambda i: "Gold" if i in (2, 6) else "MarbleWall" if i in (0, 4) else "Marble")
        for k in range(12): a = 2 * pi * k / 12; column(p, 18930 + 250 * cos(a), s * 2080 + 250 * sin(a), 1660, 2080, 20)
        lathe(p, [(170, 1660), (170, 2080)], "Warm", 24, (18930, s * 2080, 0)); lathe(p, [(290, 2080), (300, 2120), (290, 2150), (.5, 2150)], "Marble", 40, (18930, s * 2080, 0), lambda i: "Gold" if i == 1 else "Marble"); dome(p, 18930, s * 2080, 2150, 262, 560)
        for k in range(7): a = pi * (.62 + .76 * k / 6); [box(p, 18930 + 292 * cos(a) - 10, 18930 + 292 * cos(a) + 10, s * 2080 + 292 * sin(a) - 10, s * 2080 + 292 * sin(a) + 10, z, z + 300, "Warm") for z in (180, 760)]
    # entablature and gable with the golden sun
    box(p, 18660, X, -1700, 1700, 1180, 1250, "Marble"); box(p, 18650, X, -1712, 1712, 1250, 1290, "Gold"); box(p, 18670, X, -1690, 1690, 1290, 1420, "MarbleWall"); box(p, 18630, X, -1730, 1730, 1420, 1470, "Marble"); box(p, 18622, X, -1738, 1738, 1470, 1486, "Gold")
    for y in range(-1650, 1651, 110): box(p, 18655, 18672, y - 26, y + 26, 1310, 1400, "Gold")
    a, b = [], []
    for x, L in ((18680, a), (18940, b)): L += [p.vert((x, -1690, 1486)), p.vert((x, 1690, 1486)), p.vert((x, 0, 2180))]
    p.face(a, "MarbleWall"); p.face(b[::-1], "MarbleWall")
    for s in (-1, 1): p.hull([(18630, s * 1740, 1486), (18630, s * 1740, 1540), (18630, 0, 2180), (18630, 0, 2240), (18950, s * 1740, 1486), (18950, s * 1740, 1540), (18950, 0, 2180), (18950, 0, 2240)], "Gold")
    lathe(p, [(.5, 0), (120, 0), (140, 14), (120, 30), (.5, 36)], "Gold", 40, (0, 0, 0)) if False else None
    p.tube((18676, 0, 1760), (18640, 0, 1760), 130, "Gold", 48); p.tube((18642, 0, 1760), (18632, 0, 1760), 96, "Warm", 48)
    for k in range(28): a = 2 * pi * k / 28; L = 330 if k % 2 == 0 else 235; L = min(L, 250 if -.2 > sin(a) else 400); p.tube((18658, 150 * cos(a), 1760 + 150 * sin(a)), (18658, L * cos(a), 1760 + L * sin(a)), 9, "Gold", 7, 2.5)
    # great dome over the hall behind the gable, and two statues of light on the gable's ends
    lathe(p, [(900, 1400), (900, 1980), (950, 1990), (950, 2050), (900, 2060)], "MarbleWall", 72, (20700, 0, 0), lambda i: "Gold" if i == 2 else "MarbleWall") if False else None
    for s in (-1, 1): p.tube((18700, s * 1690, 1540), (18700, s * 1690, 1640), 34, "Marble", 16); p.ball((18700, s * 1690, 1690), 58, "Gold") if hasattr(p, "ball") else p.tube((18700, s * 1690, 1640), (18700, s * 1690, 1740), 50, "Gold", 16, 8)
    return put(p, angle=35)


def cage():
    p = Part("SM_Hv_LiftCage", M); X, W = 18550, 345
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.tube((X + sx * W, sy * W, -2600), (X + sx * W, sy * W, 760), 17, "Gold", 14)
            for z in range(-2400, 700, 420): p.tube((X + sx * W, sy * W, z - 10), (X + sx * W, sy * W, z + 10), 25, "Marble", 14)
    for z in range(-2400, 700, 420):
        for s in (-1, 1): p.tube((X - W, s * W, z), (X + W, s * W, z), 7, "Gold", 8)
        p.tube((X - W, -W, z), (X - W, W, z), 7, "Gold", 8); not 0 < z < 430 and box(p, X + W - 4, X + W + 2, -W, W, z - 4, z + 4, "Warm")
    for s in (-1, 1):                                                                                  # arches on top, small dome
        p.path([(X + W * cos(pi * k / 16), s * W, 700 + 120 * sin(pi * k / 16)) for k in range(17)], 9, "Gold", 8); p.path([(X + s * W, W * cos(pi * k / 16), 700 + 120 * sin(pi * k / 16)) for k in range(17)], 9, "Gold", 8)
    lathe(p, [(500, 820), (510, 850), (500, 880), (.5, 880)], "Marble", 40, (X, 0, 0), lambda i: "Gold" if i == 1 else "Marble"); lathe(p, [(.5, 819), (500, 820)], "Marble", 40, (X, 0, 0)); dome(p, X, 0, 880, 380, 430)
    return put(p, angle=35)


def base():
    p = Part("SM_Hv_Base", M)
    for s in (-1, 1):
        arcade(p, "x", s * 1660, s, 18940, 22400, -1500, -44, 432); arcade(p, "x", s * 1300, s, 22400, 27500, -1500, -44, 425); arcade(p, "x", s * 2790, s, 33900, 39500, -900, 850, 560); arcade(p, "x", s * 2040, s, 39500, 43640, -900, 650, 460)
    arcade(p, "y", 43640, 1, -2040, 2040, -900, 650, 453); arcade(p, "y", 22400, -1, -1660, -1300, -1500, -44, 360); arcade(p, "y", 22400, -1, 1300, 1660, -1500, -44, 360)
    lathe(p, [(2560, -1500), (2560, -60), (2610, -60), (2610, -20), (2480, -18)], "MarbleWall", 96, (29800, 0, 0), lambda i: "Gold" if i == 1 else "Marble" if i == 2 else "MarbleWall")
    for k in range(28): a = 2 * pi * k / 28; x, y = 29800 + 2570 * cos(a), 2570 * sin(a); p.tube((x, y, -1500), (x, y, -90), 62, "Marble", 16); p.tube((x, y, -150), (x, y, -60), 74, "Gold", 16)
    box(p, 31900, 34000, -900, 900, -1500, -60, "MarbleWall")
    return put(p, angle=35)


def tower():
    """the storm side: replaces SM_Ocean_Tower, same outline (x 18940 .. 18940 + 2 r, y -r .. r)"""
    rnd = random.Random(39); p = Part("SM_Hv_Tower", M); S = ((900, 0, 3600), (820, 3600, 7400), (740, 7400, 11900))
    for r, z0, z1 in S:
        x0, x1 = 18940, 18940 + 2 * r; box(p, x0, x1, -r, r, z0, z1, "PanelDark")
        for a, c, m in ((z1 - 150, z1 - 90, "SteelWet"), (z1 - 90, z1 - 80, "Purple"), (z1 - 80, z1, "SteelWet"), ((z0 + z1) / 2 - 40, (z0 + z1) / 2 + 40, "SteelWet")): e = 34 if m == "SteelWet" else 24; box(p, x0 - 4, x1 + e, -r - e, r + e, a, c, m)
        sides = (("x", r), ("x", -r), ("y", x1), ("y", x0))
        for ax, at in sides:
            out = 1 if at in (r, x1) else -1; lo, hi = (x0, x1) if ax == "x" else (-r, r)
            def b(u0, u1, d0, d1, a, c, m): box(p, *((u0, u1, at + out * d0, at + out * d1) if ax == "x" else (at + out * d0, at + out * d1, u0, u1)), a, c, m)
            n = round((hi - lo) / 205); w = (hi - lo) / n
            for i in range(n + 1):
                u = lo + w * i
                if ax == "y" and at == x0 and abs(u) < 400: continue                                    # the lift runs here
                big = i % 3 == 0; b(u - (26 if big else 9), u + (26 if big else 9), 0, 62 if big else 26, z0, z1 - 150, "SteelWet")
                if big: b(u - 4, u + 4, 62, 66, z0 + 200, z1 - 400, "Purple" if rnd.random() < .35 else "Steel")
            for i in range(n):
                u = lo + w * (i + .5)
                if ax == "y" and at == x0 and abs(u) < 420: continue
                for z in range(int(z0) + 150, int(z1) - 260, 118):
                    if abs(z - (z0 + z1) / 2) < 110: continue
                    q = rnd.random(); m = "Warm" if q < .20 else "White" if q < .27 else "Purple" if q < .33 else None; b(u - w * .36, u + w * .36, 0, 5, z + 74, z + 82, "SteelWet")
                    if m:
                        t = rnd.choice((.32, .32, .14)); c = u + rnd.choice((-1, 0, 1)) * (.32 - t) * w; b(c - w * t, c + w * t, 1, 4, z, z + 52, m)
                    elif q > .9: b(u - 40, u + 40, 0, 34, z, z + 60, "Steel")
        for k in range(6):                                                                              # pipes that climb it, gangways
            y = rnd.choice((-1, 1)) * (r + 50); x = rnd.uniform(x0 + 150, x1 - 150); rr = rnd.uniform(10, 24); p.tube((x, y, z0), (x, y, z1 - 160), rr, "SteelWet", 12); [p.tube((x, y, z), (x, y, z + 22), rr * 1.4, "Steel", 12) for z in range(int(z0) + 200, int(z1) - 300, 520)]
        for s in (-1, 1): z = z1 - 700; box(p, x0 + 200, x1 - 100, s * (r + 34), s * (r + 190), z, z + 10, "Steel"); [p.tube((x, s * (r + 186), z), (x, s * (r + 186), z + 105), 3, "Steel", 6) for x in range(x0 + 200, x1 - 90, 130)]; p.tube((x0 + 200, s * (r + 186), z + 105), (x1 - 100, s * (r + 186), z + 105), 4, "Steel", 6); [box(p, x - 12, x + 12, s * (r + 34), s * (r + 180), z - 120, z, "SteelWet") for x in range(x0 + 260, x1 - 90, 420)]
        for sx in (x0 + 60, x1 + 26):
            for s in (-1, 1): p.tube((sx, s * (r + 26), z1), (sx, s * (r + 26), z1 + 320), 7, "Steel", 8, 3); p.tube((sx, s * (r + 26), z1 + 318), (sx, s * (r + 26), z1 + 345), 13, "Red", 10)
    return put(p, angle=35)


front(); cage(); base(); tower()
if args[0] != "-":
    for o in OBJ.values(): export(o, args[0])
if len(args) > 1:
    C = dict(Marble=(.8, .78, .74), MarbleWall=(.7, .67, .62), Gold=(.83, .52, .17), Warm=(1, .7, .4), SteelWet=(.05, .055, .065), PanelDark=(.03, .032, .04), Purple=(.45, .16, 1), White=(.8, .9, 1), Red=(1, .1, .05), Steel=(.12, .13, .14))
    P = [(OBJ["SM_Hv_Front"], 0, 0, 0, 0), (OBJ["SM_Hv_LiftCage"], 0, 0, 0, 0), (OBJ["SM_Hv_Base"], 0, 0, 0, 0)]; view(P, args[1], (12500, -3500, 1500), (18900, 0, 500), (1600, 900), 26)
    for m in bpy.data.materials:
        if m.name in C:
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*C[m.name], 1); b.inputs["Metallic"].default_value = 1.0 if m.name == "Gold" else 0; b.inputs["Roughness"].default_value = .35
            if m.name in ("Warm", "Purple", "White", "Red"): b.inputs["Emission Color"].default_value = (*C[m.name], 1); b.inputs["Emission Strength"].default_value = 2
    view(P, args[1], (12500, -3500, 1500), (18900, 0, 500), (1600, 900), 26); view(P, args[1].replace(".png", "_b.png"), (17600, -1200, 150), (18900, 300, 700), (1600, 900), 20); view(P, args[1].replace(".png", "_c.png"), (14000, -14000, 2500), (31000, 0, 0), (1600, 900), 26)
    view([(OBJ["SM_Hv_Tower"], 0, 0, 0, 0)], args[1].replace(".png", "_d.png"), (13500, -6500, 6500), (19700, 0, 7600), (1600, 900), 26)
