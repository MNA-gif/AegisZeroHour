# GDD §18.11 Chapter 1 buildings · the far skyline: eight towers, a ship-to-shore crane, two ships (Not in GDD, Karahan 22.12.2026).
# Run: blender --background --factory-startup --python Tools/Content/Models/Buildings/b_city.py -- <this file> [preview png]
import sys
ARGS = sys.argv[sys.argv.index("--") + 1:]
exec(open(ARGS[0].replace("b_city.py", "bld_lib.py"), encoding="utf-8").read())
start()
rnd = random.Random(2212)
OBS = []


def roof_kit(m, x0, x1, y0, y1, z, tank=True, mast=0.0, n=5):
    """Parapet, lift house, air-con boxes, water tank, antenna: what makes a roof line read as a building."""
    t = 0.35
    for a in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
        m.box(*a, z, z + 1.1, "Trim", bottom=False)
    w, d = x1 - x0, y1 - y0
    cx, cy = x0 + w * 0.36, y0 + d * 0.55
    m.box(cx - w * 0.14, cx + w * 0.14, cy - d * 0.17, cy + d * 0.17, z, z + 4.2, "Trim", "Dark", bottom=False)
    for _ in range(n):
        ax, ay = rnd.uniform(x0 + 2, x1 - 3), rnd.uniform(y0 + 2, y1 - 3)
        s = rnd.uniform(1.0, 2.2)
        m.box(ax, ax + s, ay, ay + s * 0.8, z, z + rnd.uniform(1.0, 1.8), "Dark", bottom=False)
    if tank:
        tx, ty = x0 + w * 0.76, y0 + d * 0.32
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box(tx + sx * 1.1 - 0.12, tx + sx * 1.1 + 0.12, ty + sy * 1.1 - 0.12, ty + sy * 1.1 + 0.12, z, z + 2.6, "Dark", bottom=False)
        m.cyl(tx, ty, z + 2.6, z + 5.6, 1.7, "Dark", 10)
        m.cyl(tx, ty, z + 5.6, z + 6.8, 1.8, "Dark", 10, r1=0.1)
    if mast:
        m.bar((cx, cy, z + 4.2), (cx, cy, z + 4.2 + mast), 0.5, "Dark")
        m.bar((cx - 1.6, cy, z + 4.2 + mast * 0.55), (cx + 1.6, cy, z + 4.2 + mast * 0.55), 0.18, "Dark")
        m.bar((cx, cy - 1.2, z + 4.2 + mast * 0.75), (cx, cy + 1.2, z + 4.2 + mast * 0.75), 0.18, "Dark")
        m.cyl(cx, cy, z + 4.2 + mast, z + 5.2 + mast, 0.5, "Beacon", 6)


def ribs(m, x0, x1, y0, y1, z0, z1, step, w=0.7, d=0.5, mat="Trim"):
    """Vertical pilasters on all four sides."""
    k = max(1, round((x1 - x0) / step))
    for i in range(k + 1):
        x = x0 + (x1 - x0) * i / k
        m.box(x - w / 2, x + w / 2, y0 - d, y0, z0, z1, mat, bottom=False)
        m.box(x - w / 2, x + w / 2, y1, y1 + d, z0, z1, mat, bottom=False)
    k = max(1, round((y1 - y0) / step))
    for i in range(k + 1):
        y = y0 + (y1 - y0) * i / k
        m.box(x0 - d, x0, y - w / 2, y + w / 2, z0, z1, mat, bottom=False)
        m.box(x1, x1 + d, y - w / 2, y + w / 2, z0, z1, mat, bottom=False)


def cornice(m, x0, x1, y0, y1, z, out=0.8, h=1.0, mat="Trim"):
    m.box(x0 - out, x1 + out, y0 - out, y1 + out, z - h, z, mat, "Dark")


def done(m, x):
    o = m.build()
    o.location.x = x
    OBS.append(o)


# 1. Residential slab: balconies on both long sides, blank stair cores.
m = Mesh("SM_City_Slab")
H, F = 72.0, 3.0
m.prism(rect(-18, 18, -8, 8), 0, H, "Facade")
for k in range(1, 24):
    z = k * F
    for x0, x1 in ((-17, -9.5), (-6.5, 1), (4, 11.5)):
        for sy in (-1, 1):
            y0, y1 = (-9.5, -8) if sy < 0 else (8, 9.5)
            m.box(x0, x1, y0, y1, z - 0.18, z, "Trim")
            m.box(x0, x1, y0 if sy < 0 else y1 - 0.12, y0 + 0.12 if sy < 0 else y1, z, z + 0.95, "Trim", bottom=False)
for x in (13.6,):
    m.box(x - 1.8, x + 1.8, -10, 10, 0, H + 5, "Trim", "Dark", bottom=False)
m.box(-19, 19, -11, 11, 0, 4.5, "Trim", "Dark", bottom=False)
roof_kit(m, -18, 11.5, -8, 8, H, mast=9)
done(m, 0)

# 2. Art deco tower: three setbacks, pilasters, a lit crown and a spire.
m = Mesh("SM_City_Deco")
for (a, z0, z1) in ((16, 0, 42), (12.5, 42, 86), (8.5, 86, 116), (5, 116, 127)):
    m.prism(rect(-a, a, -a, a, a * 0.12), z0, z1, "Facade" if a > 5 else "Lit")
    ribs(m, -a + a * 0.12, a - a * 0.12, -a, a, z0, z1 + 1.5, a * 0.42, 0.9, 0.6)
    if a > 5:
        cornice(m, -a, a, -a, a, z1 + 0.4, 0.5, 0.9)
m.prism(rect(-5.4, 5.4, -5.4, 5.4), 127, 135, "Dark", None, "Dark", rect(-0.6, 0.6, -0.6, 0.6))
m.bar((0, 0, 135), (0, 0, 152), 0.7, "Dark")
m.cyl(0, 0, 152, 153.2, 0.6, "Beacon", 6)
done(m, 60)

# 3. Glass office: chamfered curtain wall, fins, mechanical floors, a slanted lit crown.
m = Mesh("SM_City_Glass")
P = rect(-14, 14, -14, 14, 4)
m.prism(P, 0, 6, "Dark")
m.prism(P, 6, 62, "Glass", None)
m.prism(rect(-13.4, 13.4, -13.4, 13.4, 3.8), 62, 66, "Dark", None)
m.prism(P, 66, 118, "Glass", "Dark", "Dark")
for x in range(-9, 10, 3):
    for sy in (-1, 1):
        m.box(x - 0.12, x + 0.12, sy * 14 if sy > 0 else -14.5, 14.5 if sy > 0 else -14, 6, 121, "Trim", bottom=False)
        m.box(sy * 14 if sy > 0 else -14.5, 14.5 if sy > 0 else -14, x - 0.12, x + 0.12, 6, 121, "Trim", bottom=False)
c = [(-10, -10), (10, -10), (10, 10), (-10, 10)]
m.face([(-10, -10, 118), (10, -10, 118), (10, -10, 124), (-10, -10, 124)], [(0, 0), (20, 0), (20, 6), (0, 6)], "Lit")
m.face([(10, 10, 118), (-10, 10, 118), (-10, 10, 133), (10, 10, 133)], [(0, 0), (20, 0), (20, 15), (0, 15)], "Glass")
m.face([(10, -10, 118), (10, 10, 118), (10, 10, 133), (10, -10, 124)], [(0, 0), (20, 0), (20, 15), (0, 6)], "Glass")
m.face([(-10, 10, 118), (-10, -10, 118), (-10, -10, 124), (-10, 10, 133)], [(0, 0), (20, 0), (20, 6), (0, 15)], "Glass")
m.face([(-10, -10, 124), (10, -10, 124), (10, 10, 133), (-10, 10, 133)], [(0, 0), (20, 0), (20, 22), (0, 22)], "Dark")
m.bar((8, 8, 131), (8, 8, 146), 0.4, "Dark")
m.cyl(8, 8, 146, 147, 0.5, "Beacon", 6)
done(m, 110)

# 4. Twin towers on a podium with a sky bridge.
m = Mesh("SM_City_Twin")
m.prism(rect(-24, 24, -13, 13), 0, 12, "Glass")
cornice(m, -24, 24, -13, 13, 12.8, 0.6, 1.0)
for x0, x1, h in ((-21, -5, 98), (5, 21, 82)):
    m.prism(rect(x0, x1, -10, 10, 1.5), 12, h, "Facade")
    for z in range(24, int(h), 12):
        m.box(x0 - 0.35, x1 + 0.35, -10.35, 10.35, z - 0.35, z + 0.35, "Trim")
    roof_kit(m, x0 + 1.5, x1 - 1.5, -8.5, 8.5, h, tank=h < 90, mast=14 if h > 90 else 0, n=3)
m.prism(rect(-5, 5, -4, 4), 58, 65, "Glass", "Dark", "Dark")
done(m, 170)

# 5. Old mid-rise: L shape, cornices, fire stairs, water tanks and a roof sign frame.
m = Mesh("SM_City_MidRise")
L = [(-16, -10), (16, -10), (16, 2), (0, 2), (0, 14), (-16, 14)]
m.prism(L, 0, 33, "Facade")
for z in (5, 27.5, 33.6):
    o = 0.6 if z > 30 else 0.3
    m.prism([(-16 - o, -10 - o), (16 + o, -10 - o), (16 + o, 2 + o), (0 + o, 2 + o), (0 + o, 14 + o), (-16 - o, 14 + o)], z - 0.8, z, "Trim", "Dark", "Trim")
for k in range(9):                                   # fire stairs
    z = 6 + k * 3
    m.box(-4, 4, -11.6, -10, z - 0.12, z, "Dark")
    m.bar((-4 if k % 2 else 4, -11, z), (4 if k % 2 else -4, -11, z + 3), 0.35, "Dark", 0.12)
    m.box(-4, 4, -11.6, -11.52, z, z + 1.0, "Dark", bottom=False)
roof_kit(m, -16, -0.5, -10, 14, 33.6, mast=6)
for x in (3, 7, 11, 15):
    m.bar((x, -7, 33.6), (x, -7, 42), 0.25, "Dark")
    m.bar((x, -7, 41), (x, -3.5, 33.6), 0.2, "Dark")
m.box(2.4, 15.6, -7.3, -7.1, 36.5, 41.5, "Lit")
done(m, 230)

# 6. Round tower with floor rings and a wide top.
m = Mesh("SM_City_Round")
m.prism(ngon(16, 20), 0, 7, "Dark")
m.prism(ngon(13.5, 20), 7, 104, "Glass")
for k in range(3, 35, 2):
    m.prism(ngon(14.1, 20), k * 3 - 0.35, k * 3 + 0.1, "Trim", "Trim", "Trim")
m.prism(ngon(13.5, 20), 104, 107, "Dark", None, None, ngon(17.5, 20))
m.prism(ngon(17.5, 20), 107, 111, "Lit", "Dark")
m.prism(ngon(18.0, 20), 111, 112, "Trim", "Dark", "Trim")
m.cyl(0, 0, 112, 118, 5, "Dark", 12)
m.bar((0, 0, 118), (0, 0, 140), 0.8, "Dark")
m.cyl(0, 0, 140, 141.2, 0.6, "Beacon", 6)
done(m, 290)

# 7. Shifted boxes: modern hotel.
m = Mesh("SM_City_Shift")
z = 0.0
for i, (dx, dy, h) in enumerate(((0, 0, 16), (3, -2, 15), (-2.5, 1.5, 15), (2, 2, 18))):
    m.prism(rect(-13 + dx, 13 + dx, -10 + dy, 10 + dy), z, z + h - 1.2, "Facade" if i % 2 else "Glass", "Dark", "Dark")
    m.box(-12 + dx, 12 + dx, -9 + dy, 9 + dy, z + h - 1.2, z + h, "Lit" if i == 1 else "Dark", "Dark")
    z += h
roof_kit(m, -11, 15, -8, 12, z, tank=False, mast=8)
done(m, 340)

# 8. Harbour mill: low halls with pitched roofs, silos and a chimney.
m = Mesh("SM_City_Mill")
for i in range(3):
    x0, x1 = -27 + i * 14, -14 + i * 14
    m.prism(rect(x0, x1, -11, 11), 0, 13, "Facade", None)
    xm = (x0 + x1) / 2
    m.face([(x0 - 0.5, -11.5, 12.7), (xm, -11.5, 18), (xm, 11.5, 18), (x0 - 0.5, 11.5, 12.7)][::-1], [(0, 0), (8, 0), (8, 23), (0, 23)], "Dark")
    m.face([(xm, -11.5, 18), (x1 + 0.5, -11.5, 12.7), (x1 + 0.5, 11.5, 12.7), (xm, 11.5, 18)][::-1], [(0, 0), (8, 0), (8, 23), (0, 23)], "Dark")
    m.face([(x0, -11, 13), (x1, -11, 13), (xm, -11, 18)], [(0, 13), (13, 13), (6.5, 18)], "Trim")
    m.face([(x1, 11, 13), (x0, 11, 13), (xm, 11, 18)], [(0, 13), (13, 13), (6.5, 18)], "Trim")
for i in range(3):
    m.cyl(19.5, -8 + i * 8, 0, 24, 3.7, "Trim", 14)
    m.cyl(19.5, -8 + i * 8, 24, 27, 3.8, "Dark", 14, r1=0.6)
m.box(18.6, 20.4, -11, 11, 27, 29, "Dark")
m.cyl(-31, 5, 0, 42, 1.9, "Trim", 12, r1=1.2)
m.cyl(-31, 5, 40, 41, 1.6, "Beacon", 12)
done(m, 400)

# 9. Ship-to-shore gantry crane (y+ = water side), 52 m under the beam as the old box crane.
m = Mesh("SM_City_Crane")
for u in (-9, 9):
    for v in (-11, 11):
        m.bar((u, v, 1.5), (u, v, 52), 1.5)
        m.cbox((u, v, 0.8), (3.2, 1.4, 1.6), "Dark")
    m.bar((u, -11, 14), (u, 11, 14), 1.4)
    m.bar((u, -11, 51), (u, 11, 51), 1.6)
    m.bar((u, -11, 14), (u, 11, 51), 0.7)
for v in (-11, 11):
    m.bar((-9, v, 14), (9, v, 14), 1.2)
    m.bar((-9, v, 52), (9, v, 52), 1.4)
for u in (-3.2, 3.2):                                 # the boom: a lattice girder
    m.bar((u, -26, 53), (u, 66, 53), 0.9, h=1.2)
    m.bar((u, -26, 57), (u, 66, 57), 0.6)
    for k in range(23):
        y = -26 + k * 4
        m.bar((u, y, 53), (u, y + 4, 57), 0.3) if k % 2 == 0 else m.bar((u, y, 57), (u, y + 4, 53), 0.3)
for k in range(12):
    m.bar((-3.2, -26 + k * 8.36, 53), (3.2, -26 + k * 8.36, 53), 0.4)
for u in (-3.2, 3.2):                                 # A-frame and stays
    m.bar((u, 11, 52), (u * 0.4, 4, 78), 1.0)
    m.bar((u, -11, 52), (u * 0.4, 4, 78), 0.7)
    m.bar((u * 0.4, 4, 78), (u, 38, 57.5), 0.32)
    m.bar((u * 0.4, 4, 78), (u, 62, 57.5), 0.32)
    m.bar((u * 0.4, 4, 78), (u, -25, 57.5), 0.32)
m.bar((-1.4, 4, 78), (1.4, 4, 78), 0.8)
m.cbox((0, -20, 60), (7.5, 11, 6), "Clad")           # machine house
m.cbox((0, 26, 50.2), (3.2, 4.2, 3.4), "Glass")      # driver's cab and trolley
m.cbox((0, 30, 52), (5, 7, 1.0), "Dark")
for u in (-1.2, 1.2):
    m.bar((u, 30, 51.5), (u, 30, 33), 0.12, "Dark")
m.cbox((0, 30, 32.5), (12.2, 2.4, 0.9), "BoxD")
m.cyl(0, 4, 78.4, 79.6, 0.6, "Beacon", 6)
m.cyl(0, 66, 57.4, 58.4, 0.5, "Beacon", 6)
done(m, 470)


# 10-11. Container ship and tanker: real hulls (bow flare, sheer, bridge, funnel).
def hull(m, L, B, depth, sheer=2.5):
    """Hull from stations: bow towards +x. z 0 = water line."""
    st = [(-0.5, 0.62, 0.35), (-0.47, 0.92, 0.7), (-0.40, 1.0, 0.95), (0.30, 1.0, 1.0), (0.40, 0.82, 0.62), (0.46, 0.5, 0.25), (0.5, 0.06, 0.02)]
    ring = []
    for (t, deck, keel) in st:
        x = t * L
        zt = depth + (sheer * ((t - 0.3) / 0.2) ** 2 if t > 0.3 else 0.0)
        bx = x - (0.02 * L if t > 0.45 else 0.0)      # raked stem
        ring.append([(bx, -keel * B / 2, -3), (x, -deck * B / 2 * 0.985, 1.2), (x, -deck * B / 2, zt), (x, deck * B / 2, zt), (x, deck * B / 2 * 0.985, 1.2), (bx, keel * B / 2, -3)])
    for a, b in zip(ring, ring[1:]):
        for i, mat in ((0, "HullRed"), (1, "Hull"), (3, "Hull"), (4, "HullRed")):
            q = [a[i], b[i], b[i + 1], a[i + 1]]
            m.face(q, [(p[0], p[2]) for p in q], mat)
        q = [a[2], b[2], b[3], a[3]]
        m.face(q, [(p[0], p[1]) for p in q], "Dark")
    a = ring[0]
    m.face([a[5], a[4], a[1], a[0]], [(p[1], p[2]) for p in (a[5], a[4], a[1], a[0])], "HullRed")
    m.face([a[4], a[3], a[2], a[1]], [(p[1], p[2]) for p in (a[4], a[3], a[2], a[1])], "Hull")


def bridge(m, x, B, z, floors):
    for k in range(floors):
        w = B * (0.86 - 0.03 * k)
        m.prism(rect(x - 7 + k * 0.5, x + 7, -w / 2, w / 2), z + k * 2.9, z + k * 2.9 + 2.7, "Facade", "White", "White")
        m.box(x - 7.6 + k * 0.5, x + 7.8, -w / 2 - 0.6, w / 2 + 0.6, z + k * 2.9 + 2.7, z + k * 2.9 + 2.9, "White")
    zt = z + floors * 2.9
    m.prism(rect(x - 3, x + 7.4, -B / 2 - 1, B / 2 + 1), zt, zt + 1.1, "White", None, "White")
    m.prism(rect(x - 3, x + 7.2, -B / 2 - 0.8, B / 2 + 0.8), zt + 1.1, zt + 2.3, "Lit", None)
    m.prism(rect(x - 3.4, x + 7.8, -B / 2 - 1.2, B / 2 + 1.2), zt + 2.3, zt + 2.8, "White", "White", "White")
    m.bar((x + 2, 0, zt + 2.8), (x + 2, 0, zt + 12), 0.5, "White")
    m.bar((x + 2, -3, zt + 7), (x + 2, 3, zt + 7), 0.3, "White")
    m.cyl(x + 2, 0, zt + 12, zt + 12.8, 0.4, "Lit", 6)
    m.box(x - 13.5, x - 8.5, -3, 3, z, zt + 1, "HullRed", "Dark")
    for y in (-1.2, 1.2):
        m.cyl(x - 11, y, zt + 1, zt + 3, 0.7, "Dark", 8)


m = Mesh("SM_City_ShipCargo")
hull(m, 180, 28, 9)
bridge(m, -66, 28, 9, 7)
x = -46.0
while x < 66:
    lv = rnd.choice((3, 4, 5, 5, 6)) if x < 52 else 2
    rows = 11 if x < 50 else 7
    for r in range(0, rows):
        h = max(1, lv - rnd.choice((0, 0, 0, 1, 1, 2)))
        y0 = -rows * 1.25 + r * 2.5
        for k in range(h):
            m.box(x, x + 12.2, y0 + 0.04, y0 + 2.46, 9.6 + k * 2.6, 9.6 + k * 2.6 + 2.54, rnd.choice(("BoxA", "BoxB", "BoxC", "BoxD", "BoxA", "BoxB")), bottom=False)
    for y in (-14, 14):
        m.bar((x - 0.7, y * 0.97, 9), (x - 0.7, y * 0.97, 9.6 + 6 * 2.6), 0.4, "Dark")
    m.bar((x - 0.7, -13.6, 9.6 + 15.4), (x - 0.7, 13.6, 9.6 + 15.4), 0.4, "Dark")
    x += 13.8
m.bar((82, 0, 10), (82, 0, 21), 0.5, "White")
m.cyl(82, 0, 21, 21.8, 0.4, "Lit", 6)
done(m, 620)

m = Mesh("SM_City_ShipTanker")
hull(m, 180, 30, 7)
bridge(m, -68, 30, 7, 6)
for y in (-2.2, -1.2, 0, 1.2, 2.2):
    m.bar((-52, y, 8.6), (74, y, 8.6), 0.55, "Steel")
for x in range(-45, 72, 13):
    m.box(x - 0.3, x + 0.3, -3.4, 3.4, 7, 8.4, "Dark")
    for y in (-9, 9):
        m.cyl(x + 5, y, 7, 8.6, 1.2, "Dark", 10)
        m.box(x - 0.15, x + 0.15, y - 4, y + 4, 7, 7.7, "Dark")
m.bar((-52, 0, 11), (74, 0, 11), 1.4, "Dark", 0.2)
for u in (-6, 6):
    m.bar((8, u, 7), (8, u, 20), 0.9, "White")
    m.bar((8, u, 20), (24, u * 0.6, 17), 0.6, "White")
m.bar((80, 0, 8), (80, 0, 21), 0.5, "White")
m.cyl(80, 0, 21, 21.8, 0.4, "Lit", 6)
done(m, 820)

for o in OBS:
    export(o)
save("ch1_city")
if len(ARGS) > 1:
    preview(ARGS[1] + "_1.png", (200, -330, 120), (200, 0, 58), 28)
    preview(ARGS[1] + "_2.png", (640, -260, 90), (640, 0, 22), 26)
print("CITY DONE", len(OBS))
