"""GDD §21.11 Chapter 1 is a working freight harbour: rail yard, warehouses, cranes, quays, the broken railway bridge.
Built with the mesh builder of the ocean kit (Models/Ocean/geo_lib.py) inside the editor; run through Tools/Content/build_port.py.
Origin of every piece: on the ground, in the middle of its footprint, unless its docstring says something else. cm, z up."""
PARTS = {}
PAINTS = ("PaintRed", "PaintBlue", "PaintGreen", "PaintOrange", "PaintGrey", "PaintWhite", "PaintRed", "PaintBlue")


def part(f): PARTS[f.__name__] = f; return f


def prism(k, prof, y0, y1, mat, axis="y", shade=0.0):
    """Convex outline (a, z) counter-clockwise seen from -y, pulled from y0 to y1 (axis "x": the outline is (y, z), pulled along x)."""
    P = (lambda a, z, y: (a, y, z)) if axis == "y" else (lambda a, z, y: (y, a, z)); col = (shade, 0.0, k.rnd.random(), 1.0); n = len(prof); fl = axis != "y"
    k.poly([P(a, z, y0) for a, z in prof], [P(0, 0, -1)] * n, mat, col, flip=fl); k.poly([P(a, z, y1) for a, z in prof], [P(0, 0, 1)] * n, mat, col, flip=not fl)
    for (a, z), (b, w) in zip(prof, prof[1:] + prof[:1]):
        l = math.hypot(b - a, w - z) or 1.0; m = P((w - z) / l, -(b - a) / l, 0); k.poly([P(a, z, y0), P(a, z, y1), P(b, w, y1), P(b, w, y0)], [m] * 4, mat, col, flip=not fl)


def ribs(k, a0, a1, z0, z1, at, out, mat, axis="x", period=28.0, deep=3.6):
    """Corrugated steel sheet: runs along axis from a0 to a1, outer face at 'at', looks to out (+1 / -1) on the other axis."""
    n = max(1, round((a1 - a0) / period)); p = (a1 - a0) / n; col = (0.0, 0.0, k.rnd.random(), 1.0); pts = []
    for i in range(n): s = a0 + p * i; pts += [(s, 0), (s + p * .36, 0), (s + p * .5, -deep), (s + p * .86, -deep)]
    pts.append((a1, 0)); W = (lambda a, d, z: (a, at + out * d, z)) if axis == "x" else (lambda a, d, z: (at + out * d, a, z)); fl = (out > 0) == (axis == "x")
    for (a, d), (b, e) in zip(pts, pts[1:]):
        l = math.hypot(b - a, e - d); m = W(-(e - d) / l, (b - a) / l, 0); m = (m[0], m[1] - at, 0) if axis == "x" else (m[0] - at, m[1], 0)
        k.poly([W(a, d, z0), W(b, e, z0), W(b, e, z1), W(a, d, z1)], [m] * 4, mat, col, flip=fl)


def container(k, x, y, z, mat, L=1219.0, period=42.0, ends=True, open_end=False):
    """ISO box 40 ft along x (20 ft: L = 606): frame, corrugated sides, doors with bars at +x."""
    h, w = 259.0, 122.0; e = L / 2
    for s in (-1, 1):
        ribs(k, x - e + 9, x + e - 9, z + 14, z + h - 8, y + s * (w - 2), s, mat, "x", period)
        k.box(x - e, x + e, y + s * w - s * 9, y + s * w, z, z + 15, mat, bevel=1.2); k.box(x - e, x + e, y + s * w - s * 7, y + s * w, z + h - 9, z + h, mat, bevel=1.2)
        for q in (-1, 1): k.box(x + q * e - q * 12, x + q * e, y + s * w - s * 12, y + s * w, z, z + h, mat, bevel=1.5)
        for q in (-1, 1):
            for v in (0, h - 12): k.box(x + q * e - q * 18, x + q * e + q * .8, y + s * w - s * 16, y + s * w + s * .8, z + v, z + v + 12, "Steel", bevel=1.0)
    k.box(x - e + 4, x + e - 4, y - w + 4, y + w - 4, z + h - 7, z + h - 3, mat, bevel=0); k.box(x - e + 4, x + e - 4, y - w + 4, y + w - 4, z + 8, z + 12, "Dark", bevel=0)
    ribs(k, y - w + 11, y + w - 11, z + 14, z + h - 8, x - e + 2, -1, mat, "y", period)
    if not open_end:
        k.box(x + e - 8, x + e - 3, y - w + 11, y + w - 11, z + 14, z + h - 8, mat, bevel=0); k.box(x + e - 4, x + e - 1, y - 1.2, y + 1.2, z + 14, z + h - 8, "Dark", bevel=0)
        for q in (-80, -36, 36, 80): k.tube((x + e + 1, y + q, z + 16), (x + e + 1, y + q, z + h - 8), 2.0, "Steel", 6); k.box(x + e, x + e + 5, y + q - 16, y + q + 4, z + 96, z + 101, "Steel", bevel=.5)


@part
def Cont40(): k = Kit("SM_PW_Cont40"); container(k, 0, 0, 0, "PaintRed", period=28); return k


@part
def Cont20(): k = Kit("SM_PW_Cont20"); container(k, 0, 0, 0, "PaintRed", L=606, period=28); return k


def stack(name, seed, cols, rows):
    """Block of the container field: cols side by side (y), up to rows high; some gaps on top."""
    k = Kit(name, seed)
    for c in range(cols):
        n = max(2, rows - k.rnd.choice((0, 0, 0, 1, 1, 2)))
        for r in range(n):
            y = (c - (cols - 1) / 2) * 262 + k.rnd.uniform(-3, 3)
            if k.rnd.random() < .72: container(k, k.rnd.uniform(-5, 5), y, r * 259.5, k.rnd.choice(PAINTS))
            else:
                for q in (-1, 1): container(k, q * 306, y, r * 259.5, k.rnd.choice(PAINTS), L=606)
    return k


@part
def Stack_A(): return stack("SM_PW_Stack_A", 11, 4, 5)
@part
def Stack_B(): return stack("SM_PW_Stack_B", 23, 4, 4)
@part
def Stack_C(): return stack("SM_PW_Stack_C", 37, 2, 4)
@part
def Stack_D(): return stack("SM_PW_Stack_D", 41, 6, 5)


@part
def Track():
    """20 m of track in the ground of the yard, along x."""
    k = Kit("SM_PW_Track", 3); k.box(-1000, 1000, -170, 170, -12, 3, "Ballast", bevel=2.5)
    for i in range(32): x = -1000 + 62.5 * (i + .5); k.obox((x + k.rnd.uniform(-2, 2), 0, 2), (24, 258, 12), "Timber", yaw=k.rnd.uniform(-1, 1), bevel=1.5)
    for s in (-72, 72):
        k.box(-1000, 1000, s - 7, s + 7, 7, 9.5, "Rust", bevel=.5); k.box(-1000, 1000, s - 1.4, s + 1.4, 9, 17, "Rust", bevel=0); k.box(-1000, 1000, s - 3.6, s + 3.6, 16, 20, "RailTop", bevel=1.0)
        for i in range(32): x = -1000 + 62.5 * (i + .5); k.box(x - 6, x + 6, s - 11, s + 11, 8, 10.5, "Rust", bevel=.5)
        for x in (-1000, 0): k.box(x - 32, x + 32, s - 4.5, s + 4.5, 10, 15, "Rust", bevel=.6)
    return k


@part
def BufferStop():
    k = Kit("SM_PW_BufferStop", 4)
    for s in (-72, 72): k.obox((40, s, 55), (170, 16, 14), "Rust", pitch=-32); k.box(-40, -24, s - 9, s + 9, 0, 125, "Rust")
    k.box(-62, -30, -140, 140, 92, 126, "Hazard", bevel=3); k.tube((-62, 88, 106), (-88, 88, 106), 15, "Rubber", 14); k.tube((-62, -88, 106), (-88, -88, 106), 15, "Rubber", 14); k.box(-60, -52, -12, 12, 126, 150, "Dark"); k.tube((-62, 0, 140), (-66, 0, 140), 8, "RedGlow", 12)
    return k


def bogie(k, x):
    for s in (-1, 1):
        for q in (-88, 88):
            k.tube((x + q, s * 66, 46), (x + q, s * 80, 46), 46, "RailTop", 22); k.tube((x + q, s * 60, 46), (x + q, s * 66, 46), 50, "Rust", 22); k.tube((x + q, s * 80, 46), (x + q, s * 92, 46), 13, "SteelWet", 10); k.box(x + q - 17, x + q + 17, s * 84, s * 102, 30, 64, "SteelWet", bevel=3)
        k.box(x - 122, x + 122, s * 88, s * 100, 48, 64, "SteelWet", bevel=3); k.box(x - 40, x + 40, s * 86, s * 104, 34, 74, "SteelWet", bevel=3)
        for q in (-14, 0, 14): k.tube((x + q, s * 95, 36), (x + q, s * 95, 74), 6, "Rust", 8)
    k.box(x - 24, x + 24, -100, 100, 62, 92, "SteelWet", bevel=3)
    for q in (-88, 88): k.tube((x + q, -66, 46), (x + q, 66, 46), 8, "Rust", 10)


def gear(k, e):
    """Buffers and coupler at both ends."""
    for q in (-1, 1):
        k.box(q * e - q * 14, q * e, -138, 138, 84, 118, "SteelWet", bevel=2)
        for s in (-88, 88): k.tube((q * e, s, 104), (q * (e + 34), s, 104), 10, "SteelWet", 12); k.tube((q * (e + 34), s, 104), (q * (e + 40), s, 104), 23, "Rust", 18)
        k.obox((q * (e + 20), 0, 98), (44, 14, 18), "Rust"); k.path([(q * e, 40, 96), (q * (e + 16), 42, 66), (q * (e + 34), 40, 74)], 3.0, "Rubber", 6)


@part
def FlatCar():
    """Container wagon, deck at z 118."""
    k = Kit("SM_PW_FlatCar", 5); e = 640; bogie(k, -450); bogie(k, 450); gear(k, e)
    for s in (-1, 1): k.box(-e, e, s * 104, s * 130, 84, 116, "PaintGrey", bevel=2); k.box(-250, 250, s * 108, s * 124, 58, 86, "PaintGrey", bevel=2)
    for i in range(9): x = -600 + 150 * i; k.box(x - 9, x + 9, -106, 106, 88, 114, "PaintGrey", bevel=1.5)
    k.box(-e, e, -26, 26, 78, 112, "PaintGrey", bevel=2)
    for x in (-600, 600):
        for s in (-1, 1): k.box(x - 12, x + 12, s * 96, s * 122, 114, 118, "Hazard", bevel=1)
    k.tube((-e + 8, 112, 118), (-e + 8, 112, 178), 2.5, "Steel", 8); k.tube((-e + 12, 112, 178), (-e + 16, 112, 178), 20, "Steel", 16)
    return k


@part
def BoxCar():
    """Covered wagon, both doors open: one walks through it. Floor at z 112."""
    k = Kit("SM_PW_BoxCar", 6); e, w, z0, z1 = 640, 138, 112, 372; bogie(k, -450); bogie(k, 450); gear(k, e); M = "PaintBrown"; D = 150
    k.box(-e, e, -w, w, 84, 112, M, bevel=2); k.box(-e + 6, e - 6, -w + 8, w - 8, 108, 113, "Timber", bevel=0)
    for s in (-1, 1):
        for a, b in ((-e, -D), (D, e)):
            k.box(a, b, s * w - s * 5, s * w, z0, z1, M, bevel=1); n = 5
            for i in range(n + 1): x = a + (b - a) * i / n; k.box(x - 5, x + 5, s * w, s * (w + 7), 88, z1, M, bevel=1.5)
            k.obox(((a + b) / 2, s * (w + 3), (z0 + z1) / 2), (math.hypot(b - a, z1 - z0) - 30, 5, 9), M, pitch=math.degrees(math.atan2(z1 - z0, b - a)) * (1 if a < 0 else -1), bevel=1)
        q = 1 if s > 0 else -1; k.box(q * D + (0 if q > 0 else -300), q * D + (300 if q > 0 else 0), s * (w + 9), s * (w + 15), z0 + 2, z1 - 12, M, bevel=1.5)
        for u in (40, 150, 260): k.box(q * (D + u) - 4, q * (D + u) + 4, s * (w + 15), s * (w + 19), z0 + 2, z1 - 12, M, bevel=1)
        k.box(-460, 460, s * (w + 4), s * (w + 20), z1 - 12, z1 - 4, "Steel", bevel=1); k.box(-D, D, s * w - s * 5, s * w, z1 - 14, z1, M, bevel=1)
        for t in (0, 1): k.box(-60, 60, s * (w + 6 + 10 * t), s * (w + 30 + 10 * t), 74 - 38 * t, 78 - 38 * t, "Steel", bevel=1)
        for x in (-60, 56): k.box(x, x + 4, s * (w + 4), s * (w + 9), 36, 90, "Steel", bevel=0)
    for q in (-1, 1): k.box(q * e - q * 5, q * e, -w, w, z0, z1, M, bevel=1)
    n = 9; arc = [(math.cos(math.pi * i / n) * (w + 8), z1 + math.sin(math.pi * i / n) * 34) for i in range(n + 1)]
    for a, b in zip(arc, arc[1:]): k.obox((0, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (2 * e + 14, math.dist(a, b) + 2, 6), M, roll=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 180, bevel=0, tint=.4)
    for q in (-1, 1): prism(k, [(a, z) for a, z in arc][::-1], q * e - 3, q * e + 3, M, "x")
    for t in range(9): k.box(e, e + 5, -w + 14, -w + 54, 96 + t * 32, 100 + t * 32, "Steel", bevel=.5)
    for x, h in ((-520, 90), (-400, 120), (420, 100), (540, 140)): k.obox((x, k.rnd.uniform(-60, 60), 112 + h / 2), (90, 80, h), "Timber", yaw=k.rnd.uniform(-20, 20), bevel=2)
    return k


@part
def TankCar():
    k = Kit("SM_PW_TankCar", 7); e = 640; bogie(k, -450); bogie(k, 450); gear(k, e); r, z = 142, 262; M = "PaintBlack"
    k.box(-e, e, -30, 30, 84, 116, "SteelWet", bevel=2); k.tube((-560, 0, z), (560, 0, z), r, M, 40, caps=False)
    for q in (-1, 1): k.tube((q * 560, 0, z), (q * 596, 0, z), r, M, 40, r2=r * .82, caps=False); k.tube((q * 596, 0, z), (q * 614, 0, z), r * .82, M, 40, r2=r * .45)
    for x in (-430, -215, 0, 215, 430): k.tube((x - 5, 0, z), (x + 5, 0, z), r + 2.5, "SteelWet", 40)
    for x in (-430, 430): k.box(x - 50, x + 50, -110, 110, 100, 160, "SteelWet", bevel=3)
    k.tube((-556, 0, z), (-548, 0, z), r + 1.2, "Hazard", 40); k.tube((548, 0, z), (556, 0, z), r + 1.2, "Hazard", 40)
    k.tube((0, 0, z + r - 12), (0, 0, z + r + 42), 46, M, 24); k.tube((0, 0, z + r + 42), (0, 0, z + r + 50), 50, "SteelWet", 24)
    k.box(-300, 300, -44, 44, z + r + 6, z + r + 10, "Steel", bevel=1); k.rail([(-300, -44, z + r + 10), (300, -44, z + r + 10)], "Steel", 80, 150, False)
    for s in (-1, 1):
        for u in (60, 96): k.path([(u, s * (r + 14), 100), (u, s * (r + 14), z + 60), (u, s * 60, z + r + 10)], 2.4, "Steel", 6)
        for t in range(9): k.tube((60, s * (r + 14), 120 + t * 26), (96, s * (r + 14), 120 + t * 26), 1.6, "Steel", 6)
    return k


@part
def Loco():
    """Diesel shunter, nose to +x."""
    k = Kit("SM_PW_Loco", 8); e = 760; bogie(k, -500); bogie(k, 500); gear(k, e); M = "PaintOrange"
    k.box(-e, e, -140, 140, 104, 132, "SteelWet", bevel=3); k.box(-250, 250, -120, 120, 44, 104, "SteelWet", bevel=8); k.box(-e + 2, e - 2, -142, 142, 126, 134, "Hazard", bevel=1)
    k.box(-210, 640, -92, 92, 132, 330, M, bevel=14); k.box(-720, -470, -92, 92, 132, 300, M, bevel=14)
    cab = [(-470, 132), (-210, 132), (-210, 300), (-226, 408), (-454, 408), (-470, 300)]; prism(k, cab, -138, 138, M); k.box(-486, -194, -146, 146, 406, 420, "PaintGrey", bevel=5)
    for s in (-1, 1):
        for a, b in ((-448, -352), (-328, -232)): k.box(a, b, s * 137, s * 140, 292, 380, "WinWarm", bevel=0); [k.box(c - 4, c + 4, s * 136, s * 143, 286, 386, "Dark", bevel=1) for c in (a, b)]; [k.box(a, b, s * 136, s * 143, c - 4, c + 4, "Dark", bevel=1) for c in (289, 383)]
        for i in range(9): x = -170 + i * 88; k.box(x, x + 74, s * 91, s * 95, 160, 306, M, bevel=2); [k.obox((x + 37, s * 96, 176 + j * 15), (62, 4, 7), "Dark", roll=s * 30, bevel=0) for j in range(8 if i in (1, 2, 5, 6, 7) else 0)]
        k.box(-210, 640, s * 92, s * 93.5, 142, 154, "PaintWhite", bevel=0); k.box(-470, -210, s * 138, s * 139.5, 220, 246, "PaintWhite", bevel=0)
        k.rail([(-190, s * 132, 134), (735, s * 132, 134)], "Hazard", 100, 185, False); k.rail([(-735, s * 132, 134), (-490, s * 132, 134)], "Hazard", 100, 120, False)
        for q in (-1, 1): [k.box(q * (e - 30) - 34, q * (e - 30) + 34, s * 142, s * 168, 34 + t * 34, 38 + t * 34, "Steel", bevel=1) for t in range(3)]
        for x in (640, -720): q = 1 if x > 0 else -1; k.tube((x, s * 56, 268), (x + q * 7, s * 56, 268), 17, "Dark", 18); k.tube((x + q * 6, s * 56, 268), (x + q * 9, s * 56, 268), 13, "LampWhite" if q > 0 else "RedGlow", 18)
    k.box(638, 643, -50, 50, 170, 230, "Dark", bevel=1); [k.box(641, 645, -48, 48, 174 + j * 9, 178 + j * 9, "Steel", bevel=0) for j in range(6)]
    for x in (60, 330): k.tube((x, 0, 328), (x, 0, 342), 60, "Dark", 24); [k.obox((x, 0, 344), (118, 5, 3), "Steel", yaw=a, bevel=0) for a in (0, 45, 90, 135)]
    k.tube((-120, 0, 326), (-120, 0, 372), 20, "Rust", 16); k.box(-330, -322, -40, 40, 420, 424, "Steel"); k.tube((-326, -30, 430), (-280, -30, 430), 6, "Gold", 10, r2=11); k.tube((-326, 30, 430), (-270, 30, 430), 7, "Gold", 10, r2=13)
    return k


def rolldoor(k, x, z0, w, h, y, up=0.0):
    """Roller door in the front (looks to -y); up = how far it is open (0..1)."""
    k.box(x - w / 2 - 16, x - w / 2, y - 12, y + 10, z0, z0 + h + 40, "Hazard", bevel=2); k.box(x + w / 2, x + w / 2 + 16, y - 12, y + 10, z0, z0 + h + 40, "Hazard", bevel=2); k.box(x - w / 2 - 16, x + w / 2 + 16, y - 30, y + 10, z0 + h, z0 + h + 46, "PaintGrey", bevel=3)
    b = z0 + h * up; n = max(1, int((z0 + h - b) / 14))
    for i in range(n): z = b + (z0 + h - b) * i / n; k.box(x - w / 2, x + w / 2, y - 3, y + 3, z + .6, z + (z0 + h - b) / n - .6, "PaintGrey", bevel=2.2, tint=.5)
    if n > 1: k.box(x - w / 2, x + w / 2, y - 5, y + 5, b, b + 12, "Dark", bevel=1)


def dock_house(name, seed, number, opens, W=4800.0, D=1500.0, H=1080.0):
    """Goods shed: front on y = 0 looking to -y, body behind it, loading platform (z 120, 300 deep) in front, canopy, saw-tooth roof."""
    k = Kit(name, seed); w2 = W / 2; P = 120.0; n = 8; step = W / n; dw, dh = 380.0, 400.0
    # platform with rubber blocks, yellow edge, stairs at the ends
    k.box(-w2 + 260, w2 - 260, -300, 0, 0, P - 6, "Concrete", bevel=2); k.box(-w2 + 260, w2 - 260, -300, 0, P - 8, P, "ConcreteFloor", bevel=1.5); k.box(-w2 + 260, w2 - 260, -302, -290, P - 16, P + .6, "Hazard", bevel=1)
    for q in (-1, 1): k.stairs((q * (w2 - 60), -150, 0), (q * (w2 - 262), -150, P), 240, "Concrete", "Hazard", solid=True)
    xs = [-w2 + step * (i + .5) for i in range(n)]; holes = []
    for i, x in enumerate(xs):
        up = opens.get(i, 0.0); rolldoor(k, x, P, dw, dh, -4, up)
        for s in (-1, 1): k.box(x + s * 130 - 16, x + s * 130 + 16, -316, -300, 40, 104, "Rubber", bevel=4)
        if up > 0: holes.append((x - dw / 2, x + dw / 2, P, P + dh * up + 4))
        k.box(x - 60, x + 60, -8, -4, P + dh + 58, P + dh + 62, "Steel"); k.box(x - 26, x + 26, -26, -2, P + dh + 64, P + dh + 84, "Dark", bevel=2); k.box(x - 22, x + 22, -27, -22, P + dh + 62, P + dh + 80, "LampSodium", bevel=0)
    # front: brick up to 180, steel sheet above it, steel columns, window band
    for r in _cut(-w2, w2, 0, 180, [(x - dw / 2, x + dw / 2, P, 999) for x in xs]): k.box(r[0], r[1], 0, 30, r[2], r[3], "Brick", bevel=0, tint=.5)
    for r in _cut(-w2, w2, 180, 760, [(x - dw / 2 - 16, x + dw / 2 + 16, 0, P + dh + 40) for x in xs]):
        if r[1] - r[0] > 20: ribs(k, r[0], r[1], r[2], r[3], 6, -1, "SheetGreen", "x", 34, 4.5)
    for r in _cut(-w2, w2, P, 760, [(x - dw / 2, x + dw / 2, P, P + dh) for x in xs]): k.box(r[0], r[1], 14, 26, r[2], r[3], "Dark", bevel=0)
    for i in range(n + 1): x = -w2 + step * i; k.box(x - 15, x + 15, -14, 12, 0, H, "SteelWet", bevel=2.5); k.tube((x + 26, -6, 0), (x + 26, -6, H - 10), 6, "Rust", 10)
    for i in range(n):
        x0, x1 = -w2 + step * i + 24, -w2 + step * (i + 1) - 24; lit = k.rnd.random() < .7; k.box(x0, x1, 6, 9, 770, 920, "WinWarm" if lit else "WinDark", bevel=0)
        for j in range(8): u = x0 + (x1 - x0) * j / 7; k.box(u - 2.5, u + 2.5, -3, 7, 766, 924, "Dark", bevel=0)
        for z in (770, 845, 920): k.box(x0, x1, -3, 7, z - 3, z + 3, "Dark", bevel=0)
    ribs(k, -w2, w2, 930, H, 6, -1, "SheetGreen", "x", 34, 4.5); k.box(-w2 - 20, w2 + 20, -26, 14, H - 8, H + 14, "Rust", bevel=3)
    # ends, back, floor, inside of the open bays
    for q in (-1, 1): ribs(k, 0, D, 180, H, q * w2, q, "SheetGreen", "y", 34, 4.5); k.box(q * w2 - 14, q * w2 + (6 if q > 0 else -6), 0, D, 0, 184, "Brick", bevel=0)
    ribs(k, -w2, w2, 0, H, D, 1, "SheetGreen", "x", 34, 4.5)
    for i, up in opens.items():
        x = xs[i]; a, b = x - step / 2 + 16, x + step / 2 - 16; k.box(a, b, 0, D - 40, P - 8, P, "ConcreteFloor", bevel=0); k.box(a, b, D - 60, D - 40, P, 700, "Concrete", bevel=0); k.box(a, b, 26, D - 40, 640, 660, "Dark", bevel=0)
        for q in (a, b): k.box(q - 8, q + 8, 26, D - 40, P, 650, "Concrete", bevel=0)
        for y in (420, 900): k.box(x - 90, x + 90, y - 14, y + 14, 610, 634, "Dark"); k.box(x - 86, x + 86, y - 11, y + 11, 606, 612, "LampWhite", bevel=0)
        for s in (-1, 1):                                                                # racks with goods along both walls
            q = x + s * (step / 2 - 78)
            for y in range(200, int(D) - 100, 260): [k.box(q - 50 + t * 96, q - 46 + t * 96, y - 4, y + 4, P, P + 430, "PaintBlue", bevel=0) for t in (0, 1)]
            for z in (P + 130, P + 270, P + 410): k.box(q - 50, q + 50, 200, D - 140, z - 9, z, "Hazard", bevel=0)
            for y in range(270, int(D) - 160, 130):
                for z in (P, P + 130, P + 270):
                    if k.rnd.random() < .7: h = k.rnd.uniform(50, 105); k.obox((q, y, z + h / 2), (84, 96, h), k.rnd.choice(("Timber", "Timber", "PaintBlue", "PaintGrey")), yaw=k.rnd.uniform(-6, 6), bevel=2)
    # canopy over the platform
    k.box(-w2 + 200, w2 - 200, -360, 0, 690, 702, "Rust", bevel=2); ribs(k, -w2 + 200, w2 - 200, 668, 704, -362, -1, "SheetGreen", "x", 34, 3)
    for i in range(n + 1):
        x = min(max(-w2 + step * i, -w2 + 220), w2 - 220); k.box(x - 7, x + 7, -350, 0, 668, 690, "SteelWet", bevel=2); k.tube((x, -330, 680), (x, -4, 860), 4, "SteelWet", 8)
    for i in range(n): x = xs[i]; k.box(x - 70, x + 70, -190, -166, 672, 688, "Dark"); k.box(x - 64, x + 64, -187, -169, 668, 673, "LampSodium", bevel=0)
    # saw-tooth roof with lit north lights
    m = 10; t = W / m
    for i in range(m):
        x = -w2 + t * i; prism(k, [(x, H), (x + t, H), (x, H + 250)], 0, D, "Rust"); lit = k.rnd.random() < .6; k.box(x - 4, x - 1, 60, D - 60, H + 40, H + 215, "WinWarm" if lit else "WinDark", bevel=0)
        for j in range(9): y = 60 + (D - 120) * j / 8; k.box(x - 7, x, y - 3, y + 3, H + 34, H + 220, "Dark", bevel=0)
    for x in (-w2 * .6, w2 * .1, w2 * .7): k.tube((x, D * .5, H + 60), (x, D * .5, H + 330), 46, "Rust", 18); k.tube((x, D * .5, H + 330), (x, D * .5, H + 372), 74, "Rust", 18, r2=20)
    # number board
    k.box(-200, 200, -24, -8, 946, 1046, "PaintWhite", bevel=3); k.box(-190, 190, -26, -23, 956, 1036, "Dark", bevel=0)
    return k


@part
def ShedA(): return dock_house("SM_PW_ShedA", 51, 4, {1: 1.0, 5: .55, 6: 1.0})
@part
def ShedB(): return dock_house("SM_PW_ShedB", 63, 5, {2: 1.0, 4: .3})


@part
def Rtg():
    """Yard gantry on rubber tyres: spans 24 m along y, rolls along x, a box hangs from its trolley."""
    k = Kit("SM_PW_Rtg", 9); Y = "PaintYellow"; h = 1850
    for s in (-1, 1):
        y = s * 1200
        for x in (-330, 330): k.obox((x, y, h / 2 + 60), (62, 74, h - 150), Y, bevel=4)
        k.box(-420, 420, y - 40, y + 40, 130, 200, Y, bevel=5); k.box(-350, 350, y - 34, y + 34, h - 120, h - 40, Y, bevel=5)
        for a, b in (((-330, 230), (330, h - 200)),): k.tube((a[0], y, a[1]), (b[0], y, b[1]), 11, Y, 10)
        for x in (-360, -250, 250, 360): k.tube((x, y - 46, 62), (x, y + 46, 62), 62, "Rubber", 26); k.tube((x, y - 48, 62), (x, y + 48, 62), 30, "PaintGrey", 16)
        k.box(-150, 190, y + s * 44, y + s * 190, 150, 330, "PaintGrey", bevel=6); k.box(-420, 420, y - 41, y + 41, 130, 146, "Hazard", bevel=1)
    for x in (-330, 330): k.box(x - 38, x + 38, -1290, 1290, h - 40, h + 110, Y, bevel=6); k.box(x - 6, x + 6, -1290, 1290, h + 110, h + 122, "RailTop", bevel=1); k.rail([(x + (60 if x > 0 else -60), -1290, h + 70), (x + (60 if x > 0 else -60), 1290, h + 70)], "Steel", 100, 260, False)
    ty = 420; k.box(-390, 390, ty - 170, ty + 170, h + 122, h + 170, "SteelWet", bevel=4); k.box(-240, 200, ty - 130, ty + 130, h + 170, h + 320, Y, bevel=8); k.box(-360, -230, ty + 190, ty + 340, h - 180, h + 20, "PaintWhite", bevel=6); k.box(-364, -226, ty + 186, ty + 344, h - 150, h - 60, "WinCold", bevel=2)
    for x in (-240, 240):
        for y in (-70, 70): k.tube((x, ty + y, h + 120), (x, ty + y, 1010), 2.2, "Dark", 6)
    k.box(-600, 600, ty - 30, ty + 30, 980, 1010, "Hazard", bevel=3); [k.box(x - 20, x + 20, ty - 118, ty + 118, 962, 990, "Hazard", bevel=3) for x in (-590, 590)]; container(k, 0, ty, 702, "PaintBlue")
    for x in (-330, 330):
        for y in (-1100, -300, 1100): k.box(x - 26, x + 26, y - 18, y + 18, h - 62, h - 42, "Dark"); k.box(x - 22, x + 22, y - 14, y + 14, h - 66, h - 60, "LampWhite", bevel=0)
    for y in (-1290, 1290): k.tube((330, y, h + 110), (330, y, h + 150), 7, "RedGlow", 10)
    return k


@part
def Mast():
    """High mast, 26 m: ring of flood lights."""
    k = Kit("SM_PW_Mast", 10); k.box(-70, 70, -70, 70, 0, 70, "Concrete", bevel=5); k.tube((0, 0, 60), (0, 0, 2560), 21, "PaintGrey", 16, r2=11); k.box(-20, 20, -28, -16, 90, 190, "PaintGrey"); k.tube((0, 0, 2520), (0, 0, 2532), 128, "Steel", 24); k.rail([(118 * math.cos(a), 118 * math.sin(a), 2532) for a in [math.pi * 2 * i / 10 for i in range(11)]], "Steel", 60, 400, False)
    for i in range(8):
        a = 45 * i; c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); k.obox((c * 150, s * 150, 2500), (26, 58, 44), "Dark", yaw=a, pitch=-52, bevel=3); k.obox((c * 159, s * 159, 2489), (4, 50, 36), "LampSodium", yaw=a, pitch=-52, bevel=0)
    for t in range(60): k.tube((-11, 24, 210 + t * 38), (11, 24, 210 + t * 38), 1.3, "Steel", 5)
    k.tube((0, 0, 2560), (0, 0, 2620), 4, "RedGlow", 8)
    return k


@part
def Quay():
    """20 m of quay edge along x: the ground is at y < 0, the water at y > 0; top z 0."""
    k = Kit("SM_PW_Quay", 12); k.box(-1000, 1000, -90, 40, -90, 18, "Concrete", bevel=4); k.box(-1000, 1000, -60, 20, -900, -80, "Concrete", bevel=0); k.box(-1000, 1000, 20, 41, 6, 19, "Hazard", bevel=2)
    for x in (-500, 500):
        k.tube((x, -30, 16), (x, -30, 52), 26, "PaintBlack", 18, r2=22); k.tube((x, -30, 50), (x, -30, 66), 38, "PaintBlack", 18, r2=34); k.tube((x + 250, 40, -60), (x + 250, 74, -60), 62, "Rubber", 22); k.tube((x + 250, 40, -240), (x + 250, 74, -240), 62, "Rubber", 22)
    for q in (-22, 22): k.box(q - 3, q + 3, 42, 50, -600, 60, "Rust", bevel=1)
    for t in range(20): k.box(-22, 22, 43, 48, -560 + t * 30, -557 + t * 30, "Rust", bevel=0)
    for y in (-400, -470): k.box(-1000, 1000, y - 4, y + 4, -4, 3, "RailTop", bevel=1)
    k.box(-1000, 1000, -300, -260, -3, 2, "Rust", bevel=.5)
    return k


@part
def Silos():
    k = Kit("SM_PW_Silos", 13); r = 390
    for i in range(4):
        for j in (0, 1):
            x, y = (i - 1.5) * 790, (j - .5) * 790; k.tube((x, y, 0), (x, y, 2900), r, "Concrete", 40); k.tube((x, y, 2900), (x, y, 2990), r + 14, "Concrete", 40, r2=90)
            for z in range(300, 2900, 370): k.tube((x, y, z), (x, y, z + 10), r + 3, "Rust", 40, caps=False)
    k.box(-1640, 1640, -330, 330, 2980, 3330, "SheetGreen", bevel=4)
    for i in range(16): x = -1550 + i * 205; [k.box(x - 60, x + 60, s * 331, s * 334, 3110, 3230, "WinWarm" if k.rnd.random() < .35 else "WinDark", bevel=0) for s in (-1, 1)]
    k.box(-2140, -1590, -420, 420, 0, 4150, "Concrete", bevel=6); k.box(-2170, -1560, -450, 450, 4140, 4190, "Concrete", bevel=5)
    for z in range(500, 4000, 420):
        for y in (-240, 0, 240): k.box(-2144, -2140, y - 50, y + 50, z, z + 130, "WinWarm" if k.rnd.random() < .4 else "WinDark", bevel=0)
        for x in (-2000, -1760): [k.box(x - 45, x + 45, s * 421, s * 424, z, z + 130, "WinCold" if k.rnd.random() < .3 else "WinDark", bevel=0) for s in (-1, 1)]
    a, b = (1560, 0, 3120), (3600, 0, 700); L = math.dist(a, b); p = math.degrees(math.atan2(b[2] - a[2], b[0] - a[0])); k.obox(tuple((a[i] + b[i]) / 2 for i in range(3)), (L, 250, 270), "Rust", pitch=p, bevel=4)
    for t in (.35, .7): q = tuple(a[i] + (b[i] - a[i]) * t for i in range(3)); [k.tube((q[0] + d, s, 0), (q[0], s * .6, q[2] - 110), 14, "SteelWet", 8) for d in (-140, 140) for s in (-130, 130)]
    k.box(3440, 3900, -260, 260, 0, 860, "SheetGreen", bevel=5)
    for x, z in ((-1860, 4190), (0, 3330), (1500, 3330)): k.tube((x, 0, z), (x, 0, z + 160), 4, "Steel", 6); k.tube((x, 0, z + 160), (x, 0, z + 185), 9, "RedGlow", 10)
    return k


@part
def SignalBox():
    """Shunting tower one can climb: brick below, glass room at z 420, stair on the -y side."""
    k = Kit("SM_PW_SignalBox", 14); a, b, F = 330, 230, 420
    k.box(-a, a, -b, b, 0, F - 24, "Brick", bevel=2); k.box(-a - 6, a + 6, -b - 6, b + 6, 0, 40, "Concrete", bevel=3)
    for x in (-190, 0, 190): k.box(x - 45, x + 45, b, b + 3, 150, 280, "WinDark", bevel=0); k.box(x - 52, x + 52, b, b + 8, 138, 150, "Concrete", bevel=2)
    k.box(120, 230, -b - 4, -b, 40, 250, "PaintGreen", bevel=2); k.box(-a - 150, a + 150, -b - 170, b + 150, F - 24, F, "Steel", bevel=2)
    for x in (-a - 130, a + 130):
        for y in (-b - 150, b + 130): k.tube((x, y, 0), (x, y, F - 20), 8, "SteelWet", 10)
    X, Y0, Y1 = a + 150, -b - 170, b + 150; k.rail([(-X, Y0, F), (-X, Y1, F), (X, Y1, F), (X, Y0, F), (-X + 170, Y0, F)], "Steel", 105, 170)
    k.stairs((-X + 85 - 0, Y0 - 520, 0), (-X + 85, Y0, F), 150, "Steel", "Hazard")
    for x, y in ((-a, -b), (a, -b), (-a, b), (a, b)): k.box(x - 9 if x > 0 else x, x if x > 0 else x + 9, y - 9 if y > 0 else y, y if y > 0 else y + 9, F, F + 290, "Dark", bevel=1)
    for y in (-b, b):                                                                    # low wall, glass, door gap to the south
        for u0, u1 in (((-a, -60), (60, a)) if y < 0 else ((-a, a),)): k.box(u0, u1, y - 5, y + 5, F, F + 95, "PaintGreen", bevel=1); k.box(u0, u1, y - 1, y + 1, F + 95, F + 270, "Glass", bevel=0); [k.box(u0 + (u1 - u0) * i / 4 - 3, u0 + (u1 - u0) * i / 4 + 3, y - 4, y + 4, F + 95, F + 270, "Dark", bevel=0) for i in range(5)]
    for x in (-a, a): k.box(x - 5, x + 5, -b, b, F, F + 95, "PaintGreen", bevel=1); k.box(x - 1, x + 1, -b, b, F + 95, F + 270, "Glass", bevel=0); [k.box(x - 4, x + 4, -b + 2 * b * i / 3 - 3, -b + 2 * b * i / 3 + 3, F + 95, F + 270, "Dark", bevel=0) for i in range(4)]
    k.box(-a - 60, a + 60, -b - 60, b + 60, F + 270, F + 292, "Rust", bevel=4); k.box(-a - 20, a + 20, -b - 20, b + 20, F + 292, F + 310, "Dark", bevel=2); k.box(-60, 60, -8, 8, F + 262, F + 270, "LampSodium", bevel=0)
    k.box(-a + 20, a - 40, b - 85, b - 12, F, F + 85, "PaintGrey", bevel=4); [k.tube((x, b - 62, F + 85), (x - 12, b - 78, F + 135), 2.5, "Steel", 6) for x in range(-280, 270, 36)]; [k.box(x - 7, x + 7, b - 32, b - 20, F + 86, F + 92, "GreenGlow" if (x // 40) % 3 else "RedGlow", bevel=0) for x in range(-280, 270, 40)]
    k.tube((a - 30, 0, F + 310), (a - 30, 0, F + 640), 5, "Steel", 8); [k.tube((a - 80, 0, F + 480 + i * 50), (a + 20, 0, F + 480 + i * 50), 2, "Steel", 6) for i in range(3)]
    return k


@part
def Signal():
    """Railway signal, looks to -x."""
    k = Kit("SM_PW_Signal", 15); k.box(-30, 30, -30, 30, 0, 30, "Concrete", bevel=3); k.tube((0, 0, 20), (0, 0, 520), 7, "PaintGrey", 12); k.box(-14, 14, -28, 28, 400, 520, "Dark", bevel=4); [k.tube((-14, 0, z), (-26, 0, z), 14, "Dark", 14) for z in (430, 490)]
    k.tube((-15, 0, 490), (-17, 0, 490), 10, "RedGlow", 14); k.tube((-15, 0, 430), (-17, 0, 430), 10, "WinDark", 14); [k.tube((8, -14, 60 + i * 30), (8, 14, 60 + i * 30), 1.5, "Steel", 5) for i in range(12)]; k.box(-10, 10, -22, 22, 330, 370, "PaintWhite", bevel=2)
    return k


@part
def Truck():
    """Lorry with a container trailer, nose to +x. The trailer is empty (deck z 128)."""
    k = Kit("SM_PW_Truck", 16); M = "PaintWhite"
    cab = [(560, 70), (790, 70), (800, 175), (786, 235), (752, 372), (600, 390), (560, 380)]; prism(k, cab, -122, 122, M); k.box(560, 806, -126, 126, 48, 92, "Dark", bevel=8); k.box(802, 812, -90, 90, 96, 166, "Dark", bevel=2); [k.box(810, 815, -86, 86, 102 + i * 13, 108 + i * 13, "Steel", bevel=1) for i in range(5)]
    k.obox((772, 0, 304), (4, 208, 110), "WinDark", pitch=13.5, bevel=0)
    for s in (-1, 1):
        k.box(640, 742, s * 121, s * 124, 236, 340, "WinDark", bevel=0); k.box(800, 812, s * 74, s * 114, 104, 132, "LampWhite", bevel=2); k.box(782, 800, s * 126, s * 150, 250, 330, "Dark", bevel=4)
        for x, d in ((700, 1), (470, 2), (340, 2)): y = s * 104; k.tube((x, y - 22, 52), (x, y + 22, 52), 52, "Rubber", 24); k.tube((x, y - 24, 52), (x, y + 24, 52), 26, "PaintGrey", 14)
        for x in (-420, -290, -160): k.tube((x, s * 104 - 22, 52), (x, s * 104 + 22, 52), 52, "Rubber", 24); k.tube((x, s * 104 - 24, 52), (x, s * 104 + 24, 52), 26, "PaintGrey", 14)
        k.box(-620, 520, s * 44, s * 60, 92, 128, "SteelWet", bevel=2); k.box(180, 200, s * 40, s * 60, 8, 100, "SteelWet"); k.box(-622, -616, s * 70, s * 116, 86, 108, "RedGlow", bevel=1); k.tube((548, s * 96, 90), (548, s * 96, 420), 8, "Steel", 12)
    k.box(300, 560, -50, 50, 70, 100, "SteelWet", bevel=3); [k.box(x - 12, x + 12, -122, 122, 108, 128, "SteelWet", bevel=2) for x in (-600, -300, 0, 300, 505)]; k.box(-624, -608, -122, 122, 60, 76, "Hazard", bevel=2)
    return k


@part
def Stacker():
    """Reach stacker, arm to +x, holds a 20 ft box."""
    k = Kit("SM_PW_Stacker", 17); M = "PaintYellow"; k.box(-420, 300, -120, 120, 110, 200, M, bevel=8); k.box(-470, -300, -150, 150, 90, 260, M, bevel=14); k.box(-300, 60, -146, -60, 200, 250, "SteelWet", bevel=4); k.box(-300, 60, 60, 146, 200, 250, "SteelWet", bevel=4)
    for s in (-1, 1): [(k.tube((x, s * 150 - s * w, r), (x, s * 150 + s * w, r), r, "Rubber", 26), k.tube((x, s * 150 - s * (w + 2), r), (x, s * 150 + s * (w + 2), r), r * .5, "Hazard", 16)) for x, r, w in ((230, 84, 58), (-330, 74, 32))]
    prism(k, [(-60, 250), (90, 250), (120, 320), (90, 430), (-50, 430)], -76, 76, M); [k.box(-40, 84, s * 75, s * 78, 290, 416, "WinDark", bevel=0) for s in (-1, 1)]; k.box(-70, 106, -84, 84, 428, 440, "Dark", bevel=3)
    a, b = (-400, 0, 330), (560, 0, 720); p = math.degrees(math.atan2(b[2] - a[2], b[0] - a[0])); k.obox(((a[0] + b[0]) / 2, 0, (a[2] + b[2]) / 2), (math.dist(a, b), 74, 92), M, pitch=p, bevel=5); k.obox((560, 0, 720), (420, 56, 70), "SteelWet", pitch=p, bevel=4); [k.tube((90, s * 62, 200), (230, s * 50, 560), 14, "RailTop", 14) for s in (-1, 1)]
    k.box(690, 760, -40, 40, 640, 800, "SteelWet", bevel=4); k.box(660, 790, -300, 300, 610, 646, "Hazard", bevel=4); k2 = [(690, -300), (690, 300)]; [k.tube((q[0] + 35, q[1], 560), (q[0] + 35, q[1], 612), 6, "Steel", 8) for q in k2]
    for s in (-1, 1): k.tube((300, s * 92, 170), (306, s * 92, 170), 14, "LampWhite", 14)
    k.tube((-420, 0, 330), (-420, 0, 356), 9, "LampSodium", 12)
    return k


@part
def Forklift():
    k = Kit("SM_PW_Forklift", 18); M = "PaintYellow"; k.box(-110, 70, -56, 56, 26, 78, M, bevel=7); k.box(-128, -60, -56, 56, 30, 112, M, bevel=12); k.box(-58, 6, -28, 28, 78, 96, "Rubber", bevel=5); k.box(-62, -50, -28, 28, 92, 150, "Rubber", bevel=5)
    for s in (-1, 1): k.tube((64, s * 46, 30), (64, s * 64, 30), 30, "Rubber", 18); k.tube((-84, s * 44, 24), (-84, s * 60, 24), 24, "Rubber", 18); k.path([(-88, s * 50, 104), (-70, s * 48, 214), (40, s * 48, 214), (62, s * 50, 78)], 4, "Dark", 8); k.box(92, 104, s * 26, s * 36, 6, 230, "SteelWet", bevel=1.5); k.box(108, 220, s * 14, s * 28, 6, 11, "Steel", bevel=1); k.tube((66, s * 52, 190), (72, s * 52, 190), 7, "LampWhite", 12)
    k.box(104, 110, -50, 50, 8, 96, "SteelWet", bevel=1); [k.tube((-60 + i * 25, -48, 214), (-60 + i * 25, 48, 214), 2, "Dark", 6) for i in range(5)]; k.tube((36, 0, 78), (22, 0, 116), 2.5, "Dark", 6); k.tube((22, 0, 114), (18, 0, 118), 15, "Dark", 14); k.tube((-66, 0, 214), (-66, 0, 226), 6, "LampSodium", 10)
    return k


@part
def Fence():
    """4 m of steel palisade fence along x."""
    k = Kit("SM_PW_Fence", 19); [k.box(x - 5, x + 5, -5, 5, 0, 262, "PaintGrey", bevel=1) for x in (-196, 196)]; [k.box(-200, 200, 3, 8, z, z + 6, "PaintGrey", bevel=.6) for z in (46, 212)]
    for i in range(24): x = -192 + i * 16.7; k.box(x - 3.4, x + 3.4, -1, 2, 6, 246 + (k.rnd.random() < .06) * -70, "PaintGrey", bevel=.4); k.obox((x, .5, 250), (4.6, 3, 4.6), "PaintGrey", pitch=45, bevel=0)
    return k


@part
def PipeBridge():
    """20 m of pipes on a trestle over the road, along x; clear height 6.4 m."""
    k = Kit("SM_PW_PipeBridge", 20)
    for x in (-900, 900):
        for s in (-1, 1): k.box(x - 16, x + 16, s * 150 - 16, s * 150 + 16, 0, 800, "SteelWet", bevel=2); k.box(x - 34, x + 34, s * 150 - 34, s * 150 + 34, 0, 40, "Concrete", bevel=3)
        for z in (650, 780): k.box(x - 12, x + 12, -166, 166, z - 14, z + 14, "SteelWet", bevel=2)
        k.tube((x, -150, 420), (x, 150, 650), 5, "SteelWet", 8); k.tube((x, 150, 420), (x, -150, 650), 5, "SteelWet", 8)
    for s in (-1, 1): k.box(-1000, 1000, s * 160 - 8, s * 160 + 8, 640, 664, "SteelWet", bevel=2)
    for y, r, z, m in ((-96, 34, 698, "PaintGrey"), (-20, 26, 690, "Rust"), (40, 20, 684, "PaintYellow"), (96, 30, 694, "PaintGreen"), (-80, 18, 812, "PaintRed"), (10, 24, 818, "PaintGrey"), (90, 16, 810, "Rust")): k.tube((-1000, y, z), (1000, y, z), r, m, 16); [k.tube((x, y, z), (x + 10, y, z), r + 6, "SteelWet", 16) for x in (-500, 0, 500)]
    return k


@part
def BridgeSpan():
    """20 m of the steel railway bridge along x; z 0 is the top of the deck, 8 m wide between the trusses. Only the outside and the roof bracing."""
    k = Kit("SM_PW_BridgeSpan", 21); M = "BridgeGreen"; H = 760; n = 4; t = 2000 / n
    for s in (-1, 1):
        y = s * 462
        k.box(-1000, 1000, y - 17, y + 17, -60, -14, M, bevel=2.5); k.box(-1000, 1000, y - 20, y + 20, H - 24, H + 18, M, bevel=2.5); k.box(-1000, 1000, s * 420 - 14, s * 420 + 14, -220, -24, M, bevel=2)
        for i in range(n + 1):
            x = -1000 + t * i; k.box(x - 14, x + 14, y - 13, y + 13, -40, H, M, bevel=2) if i < n else None
            if i < n: a, b = ((x, -30), (x + t, H)) if i % 2 == 0 else ((x, H), (x + t, -30)); [k.obox(((a[0] + b[0]) / 2, y + d, (a[1] + b[1]) / 2), (math.dist(a, b), 5, 24), M, pitch=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), bevel=1) for d in (-9, 9)]
            if i < n:
                for z in (-20, H - 6): k.box(x - 62, x + 62, y - 20, y - 16, z - 46, z + 46, M, bevel=1); k.box(x - 62, x + 62, y + 16, y + 20, z - 46, z + 46, M, bevel=1); [k.tube((x + u, y - s * 20, z + v), (x + u, y - s * 23, z + v), 3, M, 6) for u in (-48, -24, 24, 48) for v in (-34, 0, 34)]
    for i in range(n):
        x = -1000 + t * i; k.box(x - 12, x + 12, -450, 450, H - 26, H + 6, M, bevel=2); k.obox((x + t / 2, 0, H - 6), (math.hypot(t, 900), 14, 10), M, yaw=math.degrees(math.atan2(900, t)), bevel=1); k.obox((x + t / 2, 0, H - 8), (math.hypot(t, 900), 14, 10), M, yaw=-math.degrees(math.atan2(900, t)), bevel=1); k.box(x - 14, x + 14, -420, 420, -200, -30, M, bevel=2)
        for s in (-1, 1): k.obox((x, s * 392, H - 90), (20, 180, 16), M, roll=-s * 45, bevel=1.5)
    k.box(-1000, 1000, -400, 400, -26, -2, "Concrete", bevel=0)
    return k


@part
def BridgePier():
    """Concrete pier under the bridge; z 0 is the ground, 11.7 m high."""
    k = Kit("SM_PW_BridgePier", 22); T = 1000
    for s in (-1, 1): prism(k, [(-95, 0), (95, 0), (72, T - 100), (-72, T - 100)], s * 260 - 95, s * 260 + 95, "Concrete"); k.box(-130, 130, s * 260 - 130, s * 260 + 130, 0, 60, "Concrete", bevel=5)
    k.box(-105, 105, -480, 480, T - 110, T + 20, "Concrete", bevel=6); k.box(-60, 60, -250, 250, 420, 520, "Concrete", bevel=5); [k.box(-40, 40, s * 420 - 40, s * 420 + 40, T + 18, T + 60 - 0, "Rust", bevel=3) for s in (-1, 1)]
    k.box(-97, 97, -357, -163, 0 + 62, 150, "Hazard", bevel=2); k.box(-97, 97, 163, 357, 62, 150, "Hazard", bevel=2)
    return k


@part
def BridgeEnd():
    """The torn end of the bridge (joins x 0 = the last span, hangs down to +x)."""
    k = Kit("SM_PW_BridgeEnd", 23); M = "BridgeGreen"; R_ = k.rnd
    def bent(p, seg, m=M, w=24):
        q = p
        for (L, yaw, pit) in seg:
            c = (math.cos(math.radians(yaw)) * math.cos(math.radians(pit)), math.sin(math.radians(yaw)) * math.cos(math.radians(pit)), math.sin(math.radians(pit))); e = tuple(q[i] + c[i] * L for i in range(3))
            k.obox(tuple((q[i] + e[i]) / 2 for i in range(3)), (L + 8, w, w), m, yaw, pit, bevel=2); q = e
        return q
    for s in (-1, 1):
        y = s * 462
        bent((0, y, 0), [(260, s * 3, -7), (240, s * 9, -24), (230, s * 16, -48)], w=36); bent((0, y, 755), [(230, -s * 4, -5), (260, -s * 11, -30), (200, -s * 14, -62)], w=36); bent((0, y, 0), [(330, 0, 58), (190, s * 12, 28)]); bent((250, y, -30), [(210, 0, 84), (170, s * 20, 40)]); bent((0, y, 700), [(240, 0, -48), (130, s * 10, -80)])
    for y in (-300, -130, 60, 240, 350): bent((-6, y, -20), [(R_.uniform(120, 260), R_.uniform(-14, 14), R_.uniform(-18, -4)), (R_.uniform(90, 170), R_.uniform(-24, 24), R_.uniform(-60, -30))], w=16)
    k.obox((190, -190, -70), (430, 330, 24), "Concrete", pitch=-22, roll=4, bevel=3); k.obox((150, 200, -52), (330, 300, 24), "Concrete", pitch=-17, roll=-6, yaw=5, bevel=3)
    for i in range(26): y = R_.uniform(-380, 380); x = R_.uniform(150, 380); k.path([(x, y, -.4 * x + 8), (x + R_.uniform(40, 90), y + R_.uniform(-20, 20), -.45 * x - R_.uniform(0, 50)), (x + R_.uniform(70, 130), y + R_.uniform(-40, 40), -.5 * x - R_.uniform(60, 150))], 1.4, "Rust", 5)
    for s in (-72, 72): bent((-10, s, 6), [(330, 2, -10), (260, -5, -32), (190, -12, -58)], "Rust", 9)
    return k


@part
def Rubble():
    """What fell off the bridge: slabs, beams, ballast. About 11 x 9 m, 2.4 m high, to climb over."""
    k = Kit("SM_PW_Rubble", 24); R_ = k.rnd
    for i in range(60):
        a, d = R_.uniform(0, 6.283), R_.random() ** .6; x, y = math.cos(a) * d * 560, math.sin(a) * d * 430; h = max(0, 1 - d) * 170; s = R_.uniform(40, 170) * (1.2 - .7 * d); k.obox((x, y, h), (s, s * R_.uniform(.6, 1), s * R_.uniform(.25, .6)), R_.choice(("Concrete", "Concrete", "Concrete", "Ballast")), R_.uniform(0, 360), R_.uniform(-28, 28), R_.uniform(-28, 28), bevel=3)
    for x, y, z, yw, p, L in ((-60, 40, 150, 24, 17, 900), (120, -90, 110, -52, 12, 700), (-190, -130, 90, 100, -14, 620)): k.obox((x, y, z), (L, 10, 44), "BridgeGreen", yw, p, bevel=2); k.obox((x, y, z + 22), (L, 34, 6), "BridgeGreen", yw, p, bevel=1); k.obox((x, y, z - 22), (L, 34, 6), "BridgeGreen", yw, p, bevel=1)
    for i in range(20): a = R_.uniform(0, 6.28); d = R_.uniform(100, 420); p = (math.cos(a) * d, math.sin(a) * d * .8, 60); k.path([p, (p[0] + R_.uniform(-40, 40), p[1] + R_.uniform(-40, 40), 130 + R_.uniform(0, 80)), (p[0] + R_.uniform(-90, 90), p[1] + R_.uniform(-90, 90), 160 + R_.uniform(0, 60))], 1.5, "Rust", 5)
    return k


@part
def StoreTank():
    """Oil tank, 9 m radius, with a stair round it."""
    k = Kit("SM_PW_StoreTank", 25); r, h = 880, 1050; k.tube((0, 0, 0), (0, 0, h), r, "PaintWhite", 64, caps=False); k.tube((0, 0, h), (0, 0, h + 90), r, "PaintGrey", 64, r2=40); k.tube((0, 0, -10), (0, 0, 26), r + 40, "Concrete", 64)
    for z in (260, 520, 780, h - 12): k.tube((0, 0, z), (0, 0, z + 9), r + 4, "PaintGrey", 64, caps=False)
    n = 46; P = lambda i, q: (math.cos(1.7 * i / n) * (r + q), math.sin(1.7 * i / n) * (r + q))
    for i in range(n): x, y = P(i + .5, 48); k.obox((x, y, 30 + h * (i + 1) / n), (90, 38, 4), "Steel", yaw=math.degrees(1.7 * (i + .5) / n), bevel=.5)
    k.rail([(*P(i, 92), 30 + h * (i + .5) / n) for i in range(0, n + 1, 5)], "Hazard", 100, 200, False); k.rail([(math.cos(a) * (r - 20), math.sin(a) * (r - 20), h) for a in [2 * math.pi * i / 24 for i in range(25)]], "Steel", 100, 300, False)
    k.tube((-r - 160, 0, 60), (-r + 10, 0, 60), 26, "PaintGrey", 16); k.tube((-r - 90, 0, 60), (-r - 80, 0, 60), 40, "SteelWet", 16); k.tube((-r - 85, 0, 60), (-r - 85, 0, 150), 6, "Steel", 8); k.tube((-r - 85, -1, 150), (-r - 85, 1, 156), 34, "PaintRed", 16)
    return k


@part
def Tug():
    """Harbour tug, bow to +x, water line at z 0."""
    k = Kit("SM_PW_Tug", 26); S = [(-900, 210, 120, 150), (-600, 260, 210, 140), (0, 275, 240, 150), (500, 235, 190, 190), (800, 120, 80, 250), (930, 12, 8, 290)]; col = (0, 0, .5, 1)
    for (x0, w0, k0, z0), (x1, w1, k1, z1) in zip(S, S[1:]):
        for s in (-1, 1):
            k.poly([(x0, s * k0, -150), (x1, s * k1, -150), (x1, s * w1, z1), (x0, s * w0, z0)], [_norm((-(w1 - w0) / (x1 - x0), s, -.3))] * 4, "PaintRed" if False else "HullBlack", col, flip=s > 0)
            for t in (.15, .5): k.obox(((x0 + x1) / 2, s * ((w0 + w1) / 2 + 14), (z0 + z1) / 2 - 20 - t * 90), (math.hypot(x1 - x0, w1 - w0) + 6, 26, 30), "Rubber", yaw=s * math.degrees(math.atan2(w1 - w0, x1 - x0)), pitch=math.degrees(math.atan2(z1 - z0, x1 - x0)), bevel=8)
            k.poly([(x0, s * w0, z0), (x1, s * w1, z1), (x1, s * w1 - s * 8, z1 + 60), (x0, s * w0 - s * 8, z0 + 60)], [(0, s, 0)] * 4, "HullBlack", col, flip=s > 0); k.poly([(x0, s * w0 - s * 8, z0), (x1, s * w1 - s * 8, z1), (x1, s * w1 - s * 8, z1 + 60), (x0, s * w0 - s * 8, z0 + 60)], [(0, -s, 0)] * 4, "PaintGrey", col, flip=s < 0)
        k.poly([(x0, -w0, z0 - 6), (x1, -w1, z1 - 6), (x1, w1, z1 - 6), (x0, w0, z0 - 6)], [(0, 0, 1)] * 4, "Rust", col)
    k.obox((-900, 0, 60), (10, 420, 320), "HullBlack", bevel=2); k.box(-180, 480, -170, 170, 150, 400, "PaintWhite", bevel=12); k.box(40, 400, -140, 140, 400, 640, "PaintWhite", bevel=12); k.box(34, 406, -146, 146, 500, 590, "WinWarm", bevel=2); k.box(10, 430, -160, 160, 636, 654, "PaintRed", bevel=5)
    [k.box(x - 3, x + 3, s * 143, s * 149, 496, 594, "Dark", bevel=0) for x in range(40, 410, 60) for s in (-1, 1)]; k.tube((-90, 0, 390), (-120, 0, 720), 60, "PaintOrange", 20, r2=54); k.tube((-116, 0, 690), (-121, 0, 730), 57, "Dark", 20)
    for x in (-60, 80, 220, 360): [k.tube((x, s * 170, 290), (x, s * 173, 290), 20, "WinWarm", 16) for s in (-1, 1)]
    k.tube((220, 0, 650), (220, 0, 1080), 9, "PaintWhite", 10); k.box(150, 290, -6, 6, 860, 868, "PaintWhite"); k.tube((220, 0, 1080), (220, 0, 1098), 8, "LampWhite", 10); k.box(200, 240, -90, 90, 700, 712, "Steel"); k.box(-480, -360, -60, 60, 145, 230, "SteelWet", bevel=6); k.tube((-420, -80, 200), (-420, 80, 200), 44, "Timber", 18)
    [k.tube((x, s * (q + 16), 120), (x, s * (q + 34), 120), 42, "Rubber", 16) for x, q in ((-300, 262), (150, 262), (560, 225)) for s in (-1, 1)]; k.tube((-880, 0, 200), (-880, 0, 330), 3, "Steel", 6)
    return k


@part
def Goods():
    """A corner of the yard: pallets, cable drums, pipes, gas bottles. 8 x 4 m."""
    k = Kit("SM_PW_Goods", 27); R_ = k.rnd
    def pallet(x, y, z, yw=0): [k.obox((x + math.cos(math.radians(yw)) * u, y + math.sin(math.radians(yw)) * u, z + 12), (14, 80, 2.4), "Timber", yw, bevel=.4) for u in range(-52, 53, 21)]; [k.obox((x - math.sin(math.radians(yw)) * v, y + math.cos(math.radians(yw)) * v, z + 5.5), (120, 9, 10), "Timber", yw, bevel=.6) for v in (-34, 0, 34)]
    for i in range(9): pallet(-330 + R_.uniform(-4, 4), -80 + R_.uniform(-4, 4), i * 14.4, R_.uniform(-3, 3))
    for i in range(5): pallet(-190 + R_.uniform(-4, 4), -90, i * 14.4, 90 + R_.uniform(-4, 4))
    pallet(-330, 70, 0); k.box(-385, -275, 30, 110, 14, 92, "Tarp", bevel=9)
    for x, y, r in ((-60, -50, 84), (110, -60, 70)): [k.tube((x, y + a, r), (x, y + a + 7, r), r, "Timber", 28) for a in (-50, 43)]; k.tube((x, y - 44, r), (x, y + 44, r), r * .66, "Rubber", 24); k.tube((x, y - 51, r), (x, y + 51, r), 9, "Steel", 12)
    for i, (y, z) in enumerate(((60, 16), (92, 16), (124, 16), (156, 16), (76, 44), (108, 44), (140, 44), (92, 72), (124, 72))): k.tube((-190, y, z), (330, y, z), 15.5, "Rust", 14, caps=False); k.tube((-188, y, z), (328, y, z), 13, "Dark", 14, inside=False)
    for x in (-120, 260): k.box(x - 6, x + 6, 36, 44, 0, 100, "SteelWet"); k.box(x - 6, x + 6, 172, 180, 0, 100, "SteelWet")
    for i in range(6): x, y = 250 + (i % 3) * 27, -100 + (i // 3) * 27; k.tube((x, y, 0), (x, y, 118), 11.5, R_.choice(("PaintGrey", "PaintRed", "PaintBlue")), 14); k.tube((x, y, 118), (x, y, 134), 11.5, "PaintGrey", 14, r2=4)
    k.box(232, 324, -118, -58, 0, 3, "Steel"); k.box(232, 324, -120, -117, 70, 76, "Steel")
    return k


@part
def Beams():
    """Stacked steel beams on timber, 9 x 2.6 m, 1.4 m high: cover."""
    k = Kit("SM_PW_Beams", 28); [k.box(x - 9, x + 9, -130, 130, z, z + 14, "Timber", bevel=1.5) for x in (-330, 0, 330) for z in (0, 50, 100)]
    for r in range(3):
        for i in range(6):
            y, z = -108 + i * 43, 14 + r * 50; L = k.rnd.uniform(410, 450); d = k.rnd.uniform(-18, 18); k.box(-L + d, L + d, y - 18, y + 18, z, z + 4, "Rust", bevel=.6); k.box(-L + d, L + d, y - 18, y + 18, z + 32, z + 36, "Rust", bevel=.6); k.box(-L + d, L + d, y - 2, y + 2, z + 3, z + 33, "Rust", bevel=0)
    return k


@part
def Car():
    """Wreck of a car, nose to +x."""
    k = Kit("SM_PW_Car", 29); M = "PaintGrey"; prism(k, [(-225, 34), (225, 34), (232, 66), (222, 86), (110, 100), (-180, 104), (-228, 98), (-234, 62)], -84, 84, M); prism(k, [(-182, 100), (118, 97), (52, 146), (-108, 150)], -76, 76, M); k.box(-238, 238, -88, 88, 28, 46, "Dark", bevel=5)
    k.obox((86.5, 0, 123), (3, 138, 70), "WinDark", pitch=53, bevel=0); k.obox((-146, 0, 127), (3, 134, 74), "WinDark", pitch=-56, bevel=0)
    for s in (-1, 1):
        prism(k, [(-150, 108), (92, 104), (46, 141), (-100, 145)], s * 76 - .8, s * 76 + .8, "WinDark"); k.box(-26, -18, s * 75, s * 78, 98, 148, M, bevel=0)
        for x in (-142, 146): k.tube((x, s * 66, 32), (x, s * 88, 32), 33, "Rubber", 22); k.tube((x, s * 67, 32), (x, s * 90, 32), 19, "Steel", 12); k.tube((x, s * 70, 34), (x, s * 86, 34), 41, "Dark", 22)
        k.box(224, 233, s * 46, s * 80, 66, 82, "WinDark", bevel=2); k.box(-236, -228, s * 44, s * 80, 74, 90, "RedDark", bevel=2); k.box(48, 64, s * 86, s * 102, 100, 114, M, bevel=3)
    return k
