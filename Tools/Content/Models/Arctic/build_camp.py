# GDD §7.2 T1, §19.8 · what people left on the glacier (own models): the cargo plane round the hold of Chapter 2, the winch tower over the
# elevator shaft, a frozen tracked carrier, a storm-torn camp, a radio mast, guide poles, cargo.
# blender --background --factory-startup --python build_camp.py -- <out folder> [preview.png]
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Paint", "Dark", "Metal", "Glass", "Trim", "Cloth", "Glow"]
OBJ = []


def oval(w, zb, zt, e=4.0, n=28):
    c, h = (zb + zt) / 2, (zt - zb) / 2; r = []
    for k in range(n):
        a = 2 * math.pi * k / n; ca, sa = math.cos(a), math.sin(a)
        r.append((w * math.copysign(abs(ca) ** (2 / e), ca), c + h * math.copysign(abs(sa) ** (2 / e), sa)))
    return r


def plane():
    """Level coordinates: put the actor at 0, 0, 0. The hold of the grey box is x -6000..-3200, y -900..900, z 0..500, its door looks east."""
    p = Part("SM_Camp_CargoPlane", M)
    st = [(-8560, oval(70, 190, 300, 2.2)), (-8460, oval(260, 90, 420, 2.3)), (-8240, oval(480, -10, 540, 2.5)), (-7900, oval(690, -80, 640, 2.8)), (-7400, oval(860, -130, 730, 3.2)),
          (-6800, oval(970, -155, 775, 3.7)), (-6100, oval(1010, -160, 790)), (-5150, oval(1010, -160, 790)), (-4150, oval(1010, -160, 790)), (-3150, oval(1010, -160, 790))]

    def skin(i, k):
        a = 360 * (k + .5) / 28
        if i == 3 and (18 < a < 78 or 102 < a < 162):
            return "Glass"                                                     # flight deck
        return "Trim" if i == 7 and (a < 12 or a > 348 or 168 < a < 192) else "Paint"
    p.loft(st, "Paint", skin, caps=False)
    for i in (2, 4, 5, 6, 7, 8):                                               # frames and seams
        x, r = st[i]
        q = [(x, y * 1.004, z) for y, z in r]
        p.path(q[:15], 5, "Dark", 5)
    p.path([(x, 0, r[7][1] + 4) for x, r in st[4:]], 12, "Dark", 6)
    for x, r in ((-7900, st[3][1]), (-7400, st[4][1])):
        p.path([(x, y, z) for y, z in r[1:14]], 9, "Dark", 6)
    for s in (1, -1):                                                          # windshield posts
        for k in (3, 5):
            p.path([(st[i][0], s * st[i][1][k][0], st[i][1][k][1]) for i in (3, 4)], 9, "Dark", 6)
    # Tail: sweeps up over the ramp door, T-tail.
    p.loft([(-3160, oval(1008, 505, 788, 4)), (-2700, oval(850, 560, 800, 3.6)), (-2250, oval(620, 640, 830, 3)), (-1800, oval(360, 725, 860, 2.6)), (-1450, oval(110, 790, 880, 2.2))], "Paint")
    for s in (1, -1):
        p.box((-3150, s * 965, 220), (60, 110, 760), "Paint"); p.box((-3120, s * 905, 250), (30, 26, 500), "Trim")
        p.hull([(-3140, s * 930, 30), (-3140, s * 1000, 30), (-3140, s * 930, 520), (-3140, s * 1000, 520), (-2620, s * 1150, 250), (-2620, s * 1185, 250), (-2560, s * 1080, 560), (-2560, s * 1110, 560)], "Paint")
        p.tube((-3100, s * 880, 470), (-2700, s * 1105, 330), 9, "Metal", 8)
    p.box((-3130, 0, 520), (60, 1840, 50), "Dark"); p.box((-3096, 0, 506), (14, 1500, 10), "Glow")
    p.hull([(x, y, z) for x, z, w in ((-2500, 800, 34), (-1560, 850, 14), (-1720, 1900, 20), (-1260, 1920, 8)) for y in (w, -w)], "Paint")
    p.hull([(x, y, z) for x, y, z in ((-1780, 0, 1900), (-1200, 0, 1900), (-1500, 1500, 1880), (-1180, 1500, 1880), (-1500, -1500, 1880), (-1180, -1500, 1880), (-1780, 0, 1950), (-1200, 0, 1940), (-1500, 1500, 1896), (-1180, 1500, 1892), (-1500, -1500, 1896), (-1180, -1500, 1892))], "Paint")
    p.box((-1240, 0, 1965), (40, 14, 22), "Glow"); p.box((-2120, 36, 1300), (420, 8, 150), "Trim"); p.box((-2120, -36, 1300), (420, 8, 150), "Trim")
    # Wings, engines with bent, iced propellers, gear pods on skis.
    for s in (1, -1):
        p.hull([(x, s * y, z) for x, y, z in ((-5550, 500, 770), (-4150, 500, 770), (-5550, 500, 880), (-4250, 500, 850), (-4980, 5600, 850), (-4420, 5600, 850), (-4960, 5600, 885), (-4440, 5600, 878))], "Paint")
        p.box((-4300, s * 3200, 838), (190, 3400, 14), "Dark"); p.box((-4700, s * 5608, 868), (420, 16, 60), "Trim")
        for y in (1900, 3650):
            z = 760; x0 = -5900 if y < 2500 else -5760
            p.tube((x0, s * y, z), (x0 + 500, s * y, z), 104, "Paint", 18, 122); p.tube((x0 + 500, s * y, z), (x0 + 1300, s * y, z + 40), 122, "Paint", 18, 44)
            p.tube((x0 - 14, s * y, z), (x0, s * y, z), 92, "Dark", 18); p.tube((x0 - 130, s * y, z), (x0 - 14, s * y, z), 12, "Metal", 14, 44); p.box((x0 + 130, s * y, z - 112), (190, 90, 40), "Dark")
            for q in range(6):
                a = q * math.pi / 3 + y; c, d = math.cos(a), math.sin(a)
                p.hull([(x0 - 60 + dx, s * y + c * r - d * w, z + d * r + c * w) for r, w, dx in ((38, 13, -9), (38, -13, 9), (170, 26, -10), (170, -26, 14), (236, 16, -26), (236, -16, -14))], "Dark")
        p.box((-5000, s * 1040, 40), (1500, 210, 190), "Paint", taper=0.82); p.box((-5000, s * 1120, -30), (1900, 90, 22), "Dark")
        for q in range(5):                                                     # round windows
            p.tube((-6700 + q * 0 + 260 * q - 0, s * 965 if q < 1 else s * 1004, 470), (-6700 + 260 * q, s * 985 if q < 1 else s * 1013, 470), 26, "Glass", 14)
    OBJ.append(p.done(angle=30, uv=2.0))


def tower():
    """Winch tower over the elevator (its platform is 1000 x 800 at -1250, 0). Put the actor at 0, 0, 0."""
    p = Part("SM_Camp_WinchTower", M)
    top = 1180
    for y in (-640, 640):
        for a, b in (((-2250, y, 0), (-1420, y * 0.62, top)), ((-1700, y, -60), (-1080, y * 0.62, top))):
            p.tube(a, b, 24, "Trim", 4)
            p.box((a[0], a[1], 6), (150, 150, 34), "Metal")
        for t in (0.25, 0.5, 0.75):
            q = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
            A = ((-2250, y, 0), (-1420, y * 0.62, top)); Bb = ((-1700, y, -60), (-1080, y * 0.62, top))
            p.tube(q(*A, t), q(*Bb, t), 10, "Trim", 4); p.tube(q(*A, t - 0.25), q(*Bb, t), 7, "Metal", 4); p.tube(q(*Bb, t - 0.25), q(*A, t), 7, "Metal", 4)
    p.box((-1250, 0, top + 20), (520, 960, 40), "Metal"); p.box((-1250, 0, top + 62), (120, 1120, 60), "Trim")
    for y in (-432, 432):                                                      # the cables run beside the platform, not through it
        p.tube((-1250, y - 26, top + 150), (-1250, y + 26, top + 150), 118, "Dark", 26); p.tube((-1250, y - 34, top + 150), (-1250, y + 34, top + 150), 22, "Metal", 12); p.box((-1250, y, top + 90), (70, 90, 110), "Trim")
        for dx in (-112, 112):
            p.tube((-1250 + dx, y, top + 150), (-1250 + dx, y, -2380), 3.2, "Dark", 6)
    p.box((-1560, 0, top + 110), (300, 360, 190), "Paint"); p.tube((-1500, -240, top + 110), (-1500, 240, top + 110), 60, "Metal", 16)
    for y in (-432, 432):                                                      # guide rails down the shaft
        for x in (-1500, -1000):
            p.box((x, y, -1200), (18, 22, 2380), "Metal")
        for z in range(-2300, 0, 300):
            p.box((-1250, y + math.copysign(16, y), z), (520, 12, 26), "Dark")
    for x, y in ((-1420, -397), (-1420, 397), (-1080, -397), (-1080, 397)):
        p.box((x, y, top + 60), (26, 26, 40), "Glow")
    p.box((-2010, 640, 150), (16, 260, 150), "Trim")
    OBJ.append(p.done(bevel=1.0, angle=30))


def carrier():
    """Tracked snow carrier, 760 long, nose +x."""
    p = Part("SM_Camp_Carrier", M)
    p.hull([(x, s * y, z) for s in (1, -1) for x, y, z in ((330, 118, 96), (380, 100, 150), (300, 118, 196), (-360, 118, 96), (-372, 118, 210))], "Trim")
    p.hull([(x, s * y, z) for s in (1, -1) for x, y, z in ((150, 116, 196), (112, 104, 336), (-60, 104, 344), (-60, 116, 196))], "Trim")
    p.hull([(x, s * y, z) for s in (1, -1) for x, y, z in ((-84, 122, 200), (-84, 110, 360), (-366, 110, 352), (-372, 122, 200))], "Paint")
    for s in (1, -1):
        p.hull([(x, s * y, z) for x, y, z in ((128, 117, 226), (104, 108, 318), (-36, 108, 322), (-36, 117, 226), (128, 113, 226), (104, 104, 318), (-36, 104, 322), (-36, 113, 226))], "Glass")
        for x0, x1 in ((30, 356), (-366, -40)):                                # four tracks
            c = [(x0 + 46, 44), (x1 - 46, 44), (x1 - 8, 92), (x0 + 8, 92)]
            p.hull([(x, s * y, z) for x, z in ((x0 + 40, 2), (x1 - 40, 2), (x1, 56), (x1 - 22, 100), (x0 + 22, 100), (x0, 56)) for y in (92, 168)], "Dark")
            for q in range(3):
                x = x0 + 62 + q * (x1 - x0 - 124) / 2; p.tube((x, s * 164, 44), (x, s * 174, 44), 34, "Metal", 14, 30)
            for q in range(11):
                x = x0 + 34 + q * (x1 - x0 - 68) / 10; p.box((x, s * 130, 3), (9, 82, 12), "Dark")
        p.tube((372, s * 74, 160), (384, s * 74, 160), 17, "Glass", 14); p.box((60, s * 124, 330), (8, 30, 8), "Dark")
    p.hull([(x, y, z) for x, y, z in ((132, 98, 232), (132, -98, 232), (108, 90, 322), (108, -90, 322), (154, 98, 228), (154, -98, 228), (118, 90, 326), (118, -90, 326))], "Glass")
    p.box((430, 0, 90), (18, 330, 120), "Metal", pitch=-0.18); p.tube((380, 60, 90), (424, 60, 90), 8, "Metal"); p.tube((380, -60, 90), (424, -60, 90), 8, "Metal")
    p.box((40, 0, 356), (170, 176, 10), "Dark"); [p.tube((x, -84, 366), (x, 84, 366), 4, "Metal", 6) for x in (-30, 20, 70, 116)]
    for y in (-60, -20, 20, 60):
        p.box((104, y, 372), (18, 28, 20), "Glow")
    p.box((-220, 0, 372), (240, 150, 34), "Cloth"); p.tube((-340, 90, 350), (-340, 90, 620), 2.4, "Dark", 5); p.tube((-300, 118, 230), (-300, 118, 300), 14, "Metal", 10)
    p.box((-378, 0, 280), (8, 170, 130), "Dark")
    OBJ.append(p.done(bevel=1.6, angle=30))


def tent(name, seed, torn):
    """Tunnel tent, 620 long; a torn one has lost its windward half and flaps over bare ribs."""
    p = Part(name, M); rnd = random.Random(seed); n, m = 30, 26; P, C = [], []
    f = lambda i, j: (i / n * 620 - 310, math.pi * j / m)
    for i in range(n + 1):
        rp = []
        for j in range(m + 1):
            x, a = f(i, j); sag = 10 * abs(math.sin(i / n * math.pi * 5)) * math.sin(a) + 7 * noise.noise((x / 60, a * 3, seed)); w = 1.0
            if torn:
                w = 1 - 0.55 * max(0, (i / n - 0.45)) * (1 + 0.6 * noise.noise((x / 40, a * 2, 4 + seed)))
            rp.append((x, math.cos(a) * (190 - sag * 0.6) , max(-4, math.sin(a) * (222 - sag) * w)))
        P.append(rp); C.append([(0, 0, 0, 1)] * (m + 1))
    tornf = lambda i, j: not (torn and i > n * 0.55 + 4 * noise.noise((j * 0.5, 1.0, seed)) and j > m * 0.32 + 3 * noise.noise((i * 0.6, 7.0, seed)))
    p.grid(P, C, "Cloth", tornf)
    for i in range(6):
        x = i * 124 - 310; p.path([(x, math.cos(k * math.pi / 16) * 193, max(0, math.sin(k * math.pi / 16) * 226)) for k in range(17)], 3.4, "Metal", 6)
    p.tube((-310, 0, 226), (310, 0, 226), 3, "Metal", 6)
    if not torn:
        rows = [(-308, math.cos(k * math.pi / 16) * 188, math.sin(k * math.pi / 16) * 218) for k in range(17)]; p.face([p.vert(q) for q in rows], "Cloth")
    for s in (1, -1):
        for x in (-310, -60, 190):
            p.tube((x, s * 140, 170), (x, s * 330, 0), 1.2, "Dark", 4); p.tube((x, s * 330, 22), (x, s * 322, -20), 3, "Trim", 5)
    if torn:                                                                   # what was inside
        p.box((150, 60, 22), (190, 70, 14), "Metal"); p.box((150, 60, 34), (180, 64, 12), "Cloth"); p.box((40, -90, 34), (90, 60, 66), "Trim"); p.box((250, -70, 26), (60, 80, 50), "Dark")
        p.box((120, -30, 80), (120, 70, 5), "Metal"); [p.tube((120 + a * 54, -30 + b * 30, 0), (120 + a * 54, -30 + b * 30, 78), 2.4, "Metal", 5) for a in (-1, 1) for b in (-1, 1)]
        p.box((110, -30, 96), (40, 30, 26), "Dark"); p.box((110, -14.5, 98), (32, 2, 18), "Glow")
    o = p.done(angle=50); OBJ.append(o)


def mast():
    p = Part("SM_Camp_RadioMast", M); H = 1900
    c = [(32 * math.cos(a), 32 * math.sin(a)) for a in (0.5, 2.6, 4.7)]
    for x, y in c:
        p.tube((x, y, -30), (x, y, H), 3.4, "Trim", 6)
    for k in range(38):
        z = k * 50
        for q in range(3):
            a, b = c[q], c[(q + 1) % 3]; p.tube((a[0], a[1], z), (b[0], b[1], z + 50), 1.6, "Metal", 4)
    for z in (820, 1700):
        for a in (0.5, 2.6, 4.7):
            p.tube((32 * math.cos(a), 32 * math.sin(a), z), (760 * math.cos(a), 760 * math.sin(a), -10), 1.5, "Dark", 4)
    for z, a, r in ((1480, 0.4, 62), (1300, 2.4, 78)):
        d = (math.cos(a), math.sin(a)); p.tube((d[0] * 46, d[1] * 46, z), (d[0] * 78, d[1] * 78, z), 12, "Paint", 22, r); p.tube((d[0] * 78, d[1] * 78, z), (d[0] * 118, d[1] * 118, z), 3, "Metal", 6)
    for z, w in ((1760, 130), (1800, 100), (1840, 70)):
        p.tube((-w, 0, z), (w, 0, z), 2.2, "Metal", 5)
    p.tube((0, 0, H), (0, 0, H + 180), 2.4, "Metal", 6); p.box((0, 0, H + 8), (18, 18, 24), "Glow"); p.box((60, 30, 60), (70, 50, 120), "Paint"); p.box((60, 56, 70), (50, 4, 70), "Dark")
    OBJ.append(p.done(angle=30))


def small():
    p = Part("SM_Camp_GuidePole", M); p.tube((0, 0, -30), (6, 3, 230), 3.4, "Trim", 7); p.tube((5.4, 2.7, 180), (5.8, 2.9, 206), 3.8, "Dark", 7); p.tube((6, 3, 230), (6, 3, 246), 6, "Glow", 8)
    p.hull([(6, 3, 222), (6, 3, 190), (70, 14, 214), (66, 10, 186), (6, 4, 222), (6, 4, 190), (70, 15, 214), (66, 11, 186)], "Cloth"); OBJ.append(p.done(angle=30))
    p = Part("SM_Camp_Sled", M)
    for s in (1, -1):
        p.path([(-150, s * 42, 4), (120, s * 42, 4), (160, s * 42, 22), (176, s * 42, 46)], 4, "Metal", 6); [p.tube((x, s * 42, 4), (x, s * 40, 30), 3, "Metal", 5) for x in (-110, 0, 100)]
    p.box((0, 0, 32), (290, 96, 6), "Dark"); p.box((-70, 0, 62), (110, 84, 54), "Trim"); p.box((54, -14, 56), (96, 60, 42), "Paint"); p.box((56, 32, 48), (90, 22, 26), "Cloth"); [p.tube((x, -46, 90), (x, 46, 90), 1.4, "Dark", 5) for x in (-100, -40)]
    p.path([(176, 0, 46), (260, 10, 20), (330, -20, 4)], 1.6, "Dark", 5); OBJ.append(p.done(bevel=1.0, angle=30))
    p = Part("SM_Camp_CargoStack", M); rnd = random.Random(4)
    for x, y, z, sx, sy, sz, m, w in ((0, 0, 60, 230, 150, 120, "Trim", 0), (-10, 6, 172, 180, 130, 96, "Paint", .12), (190, 40, 44, 110, 120, 88, "Paint", .3), (-190, -30, 40, 120, 90, 80, "Trim", -.2), (150, -150, 34, 150, 90, 68, "Dark", .9)):
        p.box((x, y, z), (sx, sy, sz), m, yaw=w); [p.box((x + math.cos(w) * k * sx * .36, y + math.sin(w) * k * sx * .36, z), (10, sy + 5, sz + 5), "Dark", yaw=w) for k in (-1, 1)]
    for q in range(3):
        a = -100 + q * 64; p.tube((a, 150 + 9 * q, 0), (a, 150 + 9 * q, 88), 29, "Trim", 16); p.tube((a, 150 + 9 * q, 26), (a, 150 + 9 * q, 32), 30.5, "Trim", 16); p.tube((a, 150 + 9 * q, 58), (a, 150 + 9 * q, 64), 30.5, "Trim", 16)
    OBJ.append(p.done(bevel=1.2, angle=30))
    p = Part("SM_Camp_WeatherStation", M)
    for a in (0.4, 2.5, 4.6):
        p.tube((0, 0, 150), (92 * math.cos(a), 92 * math.sin(a), -8), 3, "Metal", 6)
    p.tube((0, 0, 140), (0, 0, 300), 3, "Metal", 6); p.box((0, 0, 178), (46, 34, 52), "Paint"); p.box((24, 0, 182), (3, 24, 16), "Glow"); p.box((40, 0, 220), (70, 60, 3), "Glass", pitch=0.7)
    p.tube((-40, 0, 286), (40, 0, 286), 1.8, "Metal", 5); [p.tube((40 + 12 * math.cos(a), 12 * math.sin(a), 300), (40 + 12 * math.cos(a), 12 * math.sin(a) + 1, 308), 6, "Dark", 8, 2) for a in (0, 2.1, 4.2)]; p.hull([(-40, 0, 292), (-40, 0, 312), (-74, 0, 316), (-74, 0, 292), (-40, 1, 292), (-74, 1, 316)], "Trim")
    OBJ.append(p.done(angle=30))


plane(); tower(); carrier(); tent("SM_Camp_Tent", 2, False); tent("SM_Camp_TentTorn", 5, True); mast(); small()
for o in OBJ:
    export(o, args[0])
if len(args) > 1:
    sheet(OBJ, args[1])
