"""Chapter 4, lower half: the storm platform, the laboratory, the operating theatre and the lift tower. Built in place
(level coordinates, z = 0 is the deck) with geo_lib.py inside the editor. Run through Tools/Content/build_ocean.py."""
PARTS = {}


def part(f): PARTS[f.__name__] = f; return f


def shell(name, x0, x1, y0, y1, z0, z1, mat, holes=None, out="HullWhite", share="", off=None, **kw):
    """Four clad walls; holes: side letter -> [(from, to, z0, z1)] in level coordinates. share: sides with a room behind them
    (thin, 14 cm inside the line, so both rooms keep their own cladding). off: side -> how far the wall stands inside its line."""
    holes = holes or {}; k = Kit(name); d = dict({s: 14 for s in share}, **(off or {})); D = lambda s: d.get(s, 0)
    for side, a, b, s, o in (("S", (x0, y0 + D("S")), (x1, y0 + D("S")), 1, x0), ("N", (x0, y1 - D("N")), (x1, y1 - D("N")), -1, x0), ("W", (x0 + D("W"), y0), (x0 + D("W"), y1), -1, y0), ("E", (x1 - D("E"), y0), (x1 - D("E"), y1), 1, y0)):
        if holes.get(side) == "open": continue
        q = dict(kw, deep=13) if D(side) else kw
        k.wall(a, b, z0, z1, s, mat, holes=[(h[0] - o, h[1] - o, h[2], h[3]) for h in holes.get(side, ())], out=out, **q)
    return k


def window(k, axis, at, u0, u1, z0, z1, n=3, frame="Steel", glass="Glass", t=6):
    """Glass pane with mullions in an opening. axis 'x': the pane lies in a wall x = at (u along y)."""
    B = (lambda u, v, a, b, m, d, **q: k.box(at - d, at + d, u, v, a, b, m, **q)) if axis == "x" else (lambda u, v, a, b, m, d, **q: k.box(u, v, at - d, at + d, a, b, m, **q))
    B(u0, u1, z0, z1, glass, 1.5, bevel=0)
    for i in range(1, n): u = u0 + (u1 - u0) * i / n; B(u - 5, u + 5, z0, z1, frame, t)
    for z in (z0 + 4, z1 - 4): B(u0, u1, z - 6, z + 6, frame, t)


def tank(k, x, y, z, r=85, h=300, liquid="GlassGreen", cap="Steel", lamp="Toxic"):
    k.tube((x, y, z), (x, y, z + 34), r + 16, cap, 20); k.tube((x, y, z + 34), (x, y, z + 42), r + 8, lamp, 20); k.tube((x, y, z + 42), (x, y, z + 42 + h), r, liquid, 20, caps=False)
    k.tube((x, y, z + 42 + h), (x, y, z + 76 + h), r + 14, cap, 20); k.tube((x, y, z + 76 + h), (x, y, z + 100 + h), r * 0.6, cap, 14)
    for a in (0.6, 2.7, 4.8): k.tube((x + (r + 6) * math.cos(a), y + (r + 6) * math.sin(a), z + 30), (x + (r + 6) * math.cos(a), y + (r + 6) * math.sin(a), z + 46 + h), 4, cap, 6)


def truss(k, a, b, h, w, mat="SteelWet", n=6):
    """Girder between two points, square section."""
    dx, dy, dz = (b[i] - a[i] for i in range(3)); L = math.hypot(dx, dy) or 1; s = (-dy / L * w / 2, dx / L * w / 2)
    for q in (-1, 1):
        for zz in (0, h): k.tube((a[0] + s[0] * q, a[1] + s[1] * q, a[2] + zz), (b[0] + s[0] * q, b[1] + s[1] * q, b[2] + zz), 7, mat, 8)
        for i in range(n):
            p, r = i / n, (i + 1) / n; P = lambda t, zz: (a[0] + dx * t + s[0] * q, a[1] + dy * t + s[1] * q, a[2] + dz * t + zz); k.tube(P(p, h if i % 2 else 0), P(r, 0 if i % 2 else h), 4.5, mat, 6)


# ------------------------------------------------------------------------------------------------ platform
@part
def deck():
    k = Kit("SM_Ocean_Deck", 3); pool = (-3900, -2700, -650, 650)
    k.tiles(-6000, 2000, -2200, 2200, 0, "SteelWet", 400, 44, 1.5, 2.5, "Dark", holes=[pool])
    for x in range(-6000, 2001, 1000): k.box(x - 22, x + 22, -2200, 2200, -190, -60, "SteelWet", bevel=3) if not pool[0] < x < pool[1] else (k.box(x - 22, x + 22, -2200, -650, -190, -60, "SteelWet", bevel=3), k.box(x - 22, x + 22, 650, 2200, -190, -60, "SteelWet", bevel=3))
    for y in (-2200, -1100, 1100, 2200): k.box(-6000, 2000, y - 26, y + 26, -230, -60, "SteelWet", bevel=3)
    for x in (-5600, -1000, 1500):
        for y in (-1900, 1900):
            k.tube((x, y, -3200), (x, y, -190), 170, "HullWhite", 24, caps=False); k.tube((x, y, -1500), (x, y, -1440), 186, "Hazard", 24); k.tube((x, y, -260), (x, y, -190), 240, "SteelWet", 24)
        k.tube((x, -1900, -1700), (x, 1900, -500), 45, "SteelWet", 12); k.tube((x, 1900, -1700), (x, -1900, -500), 45, "SteelWet", 12)
    for a, b in (((-5600, -1000)), ((-1000, 1500))):
        for y in (-1900, 1900): k.tube((a, y, -1650), (b, y, -480), 40, "SteelWet", 12)
    # edges: rails, open to the boat stairs; hazard band round the moon pool
    k.rail([(-6000, -300, 0), (-6000, -2200, 0), (2000, -2200, 0)]); k.rail([(-6000, 300, 0), (-6000, 2200, 0), (2000, 2200, 0)])
    k.rail([(pool[0], pool[2], 0), (pool[1], pool[2], 0)]); k.rail([(pool[1], pool[3], 0), (pool[0], pool[3], 0)])
    for a, b, c, d in ((pool[0] - 40, pool[0], pool[2], pool[3]), (pool[1], pool[1] + 40, pool[2], pool[3])): k.box(a, b, c, d, -20, 2.5, "Hazard", bevel=1)
    return k


@part
def landing():
    k = Kit("SM_Ocean_Landing", 4)
    k.tiles(-8700, -7800, -600, 600, -1300, "SteelWet", 300, 40, 1.5, 2.5); k.tiles(-7000, -6800, -300, 300, -650, "SteelWet", 200, 30)
    k.stairs((-7800, 0, -1300), (-7000, 0, -650), 520, "SteelWet"); k.stairs((-6800, 0, -650), (-6000, 0, 0), 520, "SteelWet")
    for x, y, z in ((-8600, -500, -1300), (-8600, 500, -1300), (-7850, -500, -1300), (-7850, 500, -1300), (-6900, -260, -650), (-6900, 260, -650)): k.tube((x, y, -3200), (x, y, z - 20), 38 if z < -1000 else 28, "HullWhite", 16)
    k.rail([(-7800, -300, -1300), (-7800, -600, -1300), (-8700, -600, -1300)]); k.rail([(-7800, 300, -1300), (-7800, 600, -1300), (-8700, 600, -1300)])
    for y in (-420, 0, 420): k.tube((-8690, y, -1380), (-8690, y, -1290), 34, "Rubber", 14); k.tube((-8640, y + 90, -1300), (-8640, y + 90, -1262), 12, "Steel", 10)
    for y in (-300, 300): k.rail([(-7000, y, -650), (-6800, y, -650)])
    return k


@part
def facade():
    """Front of the lab: white hull, three rows of dark windows, the big door, ribs; its own weather roof over the entrance."""
    k = Kit("SM_Ocean_Facade", 5)
    k.wall((2000, -2600), (2000, 2600), 0, 2400, 1, "HullWhite", holes=[(2380, 2820, 0, 340)] + [(u, u + 520, z, z + 210) for u in (180, 840, 1500, 3180, 3840, 4500) for z in (620, 1450)], out="HullWhite", trim="SteelWet", wide=325, rows=(0.2, 0.2, 0.2, 0.2, 0.2), deep=60)
    for u in (180, 840, 1500, 3180, 3840, 4500):
        for i, z in enumerate((620, 1450)): window(k, "x", 1998, -2600 + u, -2080 + u, z, z + 210, 4, "SteelWet", "GlassFloor"); k.box(2030, 2036, -2600 + u, -2080 + u, z, z + 210, "Purple" if (u // 60 + i) % 3 == 0 else "PanelDark", bevel=0)
    for y in (-2560, -1700, -1040, -360, 360, 1040, 1700, 2560):
        k.box(1900, 1990, y - 34, y + 34, 0 if abs(y) != 360 else 0, 2400, "SteelWet", bevel=6)
    k.box(1500, 2000, -520, 520, 420, 452, "SteelWet", bevel=5); k.box(1500, 1510, -500, 500, 426, 446, "White", bevel=0)
    for y in (-500, 500): k.tube((1530, y, 0), (1530, y, 420), 16, "SteelWet", 12); k.tube((1530, y, 420), (1960, y, 900), 8, "SteelWet", 8)
    k.box(1860, 2010, -2640, 2640, 2400, 2470, "SteelWet", bevel=6)
    k.box(1880, 1902, -1500, 1500, 1020, 1330, "PanelDark", bevel=4)                    # board of the sign
    for z in (1016, 1326): k.box(1868, 1884, -1500, 1500, z, z + 8, "Purple", bevel=0)
    return k


@part
def crane():
    """Deck crane: slewing tower, cabin, long jib over the moon pool with a hanging container frame."""
    k = Kit("SM_Ocean_Crane", 6)
    k.tube((0, 0, 0), (0, 0, 700), 120, "Hazard", 20); k.tube((0, 0, 0), (0, 0, 40), 190, "SteelWet", 20); k.tube((0, 0, 700), (0, 0, 760), 170, "SteelWet", 20)
    k.box(-220, 160, -130, 130, 760, 1010, "HullWhite", bevel=8); k.box(150, 164, -110, 110, 830, 980, "PanelDark", bevel=1); k.box(-420, -220, -110, 110, 780, 960, "SteelWet", bevel=8)
    truss(k, (120, 0, 900), (2500, 0, 1500), 110, 130, "Hazard", 16); k.tube((-120, 0, 1010), (-60, 0, 1500), 14, "SteelWet", 10)
    k.path([(-60, 0, 1500), (1300, 0, 1310)], 4, "Steel", 6); k.path([(-60, 0, 1500), (2450, 0, 1605)], 4, "Steel", 6)
    k.path([(2400, 0, 1490), (2400, 0, 620)], 4, "Steel", 6); k.box(2360, 2440, -40, 40, 560, 640, "Hazard", bevel=6); k.tube((2400, 0, 500), (2400, 0, 560), 10, "Steel", 8)
    k.box(2460, 2500, -20, 20, 1590, 1620, "RedGlow", bevel=0)
    for z in range(60, 700, 40): k.tube((-134, -28, z), (-134, 28, z), 2.5, "SteelWet", 6)
    return k


@part
def deck_props():
    """Cover for the deck, one mesh per piece."""
    out = []
    k = Kit("SM_Ocean_Cargo", 7); k.box(-150, 150, -110, 110, 14, 210, "HullWhite", bevel=6)
    for x in (-150, -50, 50, 150): k.box(x - 6, x + 6, -116, 116, 8, 216, "SteelWet", bevel=2)
    k.box(-154, 154, -114, 114, 0, 16, "SteelWet", bevel=2); k.box(-90, 90, -113, -108, 90, 130, "Hazard", bevel=0.5); k.box(110, 126, -114, -108, 150, 170, "Purple", bevel=0); out.append(k)
    k = Kit("SM_Ocean_Barrier", 8); k.box(-140, 140, -26, 26, 0, 30, "SteelWet", bevel=4); k.box(-136, 136, -14, 14, 28, 112, "HullWhite", bevel=6); k.box(-120, 120, -16, 16, 84, 96, "Hazard", bevel=1); k.box(-60, 60, -17, -13, 48, 54, "White", bevel=0); out.append(k)
    k = Kit("SM_Ocean_Vent", 9); k.box(-90, 90, -90, 90, 0, 90, "SteelWet", bevel=6); k.tube((0, 0, 90), (0, 0, 190), 70, "HullWhite", 20); k.ball((0, 0, 190), 84, "HullWhite", 20, 10, 0.5, z0=0.0); k.tube((0, 0, 176), (0, 0, 190), 86, "SteelWet", 20); out.append(k)
    k = Kit("SM_Ocean_Pipes", 10)
    for i, (y, r) in enumerate(((-60, 22), (0, 30), (62, 18))): k.tube((-500, y, 60 + i * 6), (500, y, 60 + i * 6), r, "HullWhite" if i % 2 else "SteelWet", 16)
    for x in (-400, 0, 400): k.box(x - 14, x + 14, -100, 100, 0, 30, "SteelWet", bevel=3); k.box(x - 10, x + 10, -100, -88, 0, 120, "SteelWet", bevel=3); k.box(x - 10, x + 10, 88, 100, 0, 120, "SteelWet", bevel=3)
    for x in (-200, 210): k.tube((x - 8, 0, 66), (x + 8, 0, 66), 42, "Hazard", 16)
    out.append(k)
    k = Kit("SM_Ocean_LampPost", 11); k.tube((0, 0, 0), (0, 0, 24), 26, "SteelWet", 14); k.tube((0, 0, 0), (0, 0, 520), 9, "SteelWet", 10); k.obox((40, 0, 520), (110, 34, 16), "SteelWet", 0, -12); k.obox((44, 0, 510), (90, 24, 6), "White", 0, -12, bevel=0); out.append(k)
    return out


# ------------------------------------------------------------------------------------------------ laboratory
DOOR = lambda c, w=440, h=340: (c - w / 2, c + w / 2, 0, h)


@part
def reception():
    k = Kit("SM_Ocean_Reception_Floor"); k.tiles(2000, 3400, -800, 800, 0, "Tile", 200); k.box(2020, 3380, -225, -215, -2, 1, "Purple", bevel=0); k.box(2020, 3380, 215, 225, -2, 1, "Purple", bevel=0)
    w = shell("SM_Ocean_Reception_Walls", 2000, 3400, -800, 800, 0, 460, "Panel", dict(W=[DOOR(0)], E=[DOOR(0)], N=[(2300, 3100, 110, 330)], S=[(2300, 3100, 110, 330)]), glow="Purple", share="E", off=dict(W=66))
    window(w, "y", 806, 2300, 3100, 110, 330, 4); window(w, "y", -806, 2300, 3100, 110, 330, 4)
    w.box(2560, 2640, 350, 700, 0, 105, "PanelDark", bevel=6); w.box(2540, 2660, 340, 710, 105, 114, "Tile", bevel=3); w.box(2556, 2560, 370, 680, 40, 48, "Purple", bevel=0)
    for y in (-690, -560): w.box(2500, 2940, y - 40, y + 40, 0, 45, "PanelDark", bevel=8)
    c = Kit("SM_Ocean_Reception_Ceiling"); c.ceiling(2000, 3400, -800, 800, 460, "Panel", every=460)
    return [k, w, c]


@part
def bridge_floor():
    """Pads and glass bridges over the open sea. Rails leave gaps: that is where the enemies go over."""
    k = Kit("SM_Ocean_Bridge_Floor", 12)
    for x0, x1, y0, y1 in ((3400, 4000, -2000, 2000), (5400, 6200, -1400, 1400), (7400, 8000, -2000, 2000)):
        k.tiles(x0, x1, y0, y1, 0, "TileDark", 200, 30); k.box(x0, x1, y0, y1, -110, -50, "Steel", bevel=6)
        for y in (y0 + 200, (y0 + y1) / 2, y1 - 200): k.tube(((x0 + x1) / 2, y, -3200), ((x0 + x1) / 2, y, -110), 60, "HullWhite", 18)
        for x in (x0 + 8, x1 - 8): k.box(x - 10, x + 10, y0, y1, -30, 3, "Hazard", bevel=1)
    for x0, x1, ys in ((4000, 5400, ((-1000, -560), (560, 1000))), (6200, 7400, ((-280, 280), (1000, 1320)))):
        for y0, y1 in ys:
            n = round((x1 - x0) / 233)
            for i in range(n): a = x0 + (x1 - x0) * i / n; b = x0 + (x1 - x0) * (i + 1) / n; k.box(a + 5, b - 5, y0 + 14, y1 - 14, -14, -1, "GlassFloor", bevel=0); k.box(b - 7, b + 7, y0, y1, -44, 0, "Steel", bevel=2)
            for y in (y0, y1): k.box(x0, x1, y - 13, y + 13, -46, 2, "Steel", bevel=3); k.box(x0, x1, y - 3, y + 3, 1, 3.5, "Purple", bevel=0)
            for y in (y0, y1): k.rail([(x0, y, 0), (x0 + 330, y, 0)]); k.rail([(x1 - 330, y, 0), (x1, y, 0)])
    for a, b in (((5400, -1400), (6200, -1400)), ((6200, 1400), (5400, 1400))): k.rail([(a[0], a[1], 0), (a[0] + (b[0] - a[0]) * 0.36, a[1], 0)]); k.rail([(b[0] - (b[0] - a[0]) * 0.36, b[1], 0), (b[0], b[1], 0)])
    for ys in ((-2000, -1040), (-520, 520), (1040, 2000)): k.rail([(4000, ys[0], 0), (4000, ys[1], 0)])
    for ys in ((-2000, -320), (320, 960), (1360, 2000)): k.rail([(7400, ys[0], 0), (7400, ys[1], 0)])
    return k


@part
def bridge_walls():
    H = [(x, x + 560, 180, 760) for x in range(3560, 7600, 860)]
    w = shell("SM_Ocean_Bridge_Walls", 3400, 8000, -2000, 2000, -500, 1300, "PanelDark", dict(W=[DOOR(0)], E=[DOOR(0)], N=H, S=H), share="WE", wide=290, rows=(0.27, 0.36, 0.37), glow="Purple", deep=60)
    for y in (-2010, 2010):
        for h in H: window(w, "y", y, h[0], h[1], h[2], h[3], 3)
    for x in range(3400, 8001, 860):                                                       # ribs that carry the roof
        for y, s in ((-1990, 1), (1990, -1)): w.box(x - 26, x + 26, y, y + s * 60, -500, 1300, "Steel", bevel=5); w.box(x - 8, x + 8, y + s * 58, y + s * 63, 20, 900, "Purple", bevel=0)
    return w


@part
def bridge_roof():
    c = Kit("SM_Ocean_Bridge_Ceiling", 13); c.ceiling(3400, 8000, -2000, 2000, 1300, "PanelDark", every=580, lamp=(260, 22))
    for x in range(3830, 7900, 860): truss(c, (x, -1980, 1080), (x, 1980, 1080), 150, 120, "Steel", 20)
    for y, r in ((-1500, 34), (-1400, 20), (1450, 40), (1560, 22)): c.tube((3400, y, 1010), (8000, y, 1010), r, "Hazard" if r == 20 else "Steel", 16)
    t = Kit("SM_Ocean_Tank_Big", 14); tank(t, 0, 0, 0, 125, 380); s = Kit("SM_Ocean_Tank_Dark", 15); tank(s, 0, 0, 0, 125, 380, "Glass", "Steel", "RedGlow")
    b = Kit("SM_Ocean_Tank_Bracket", 16); b.box(-170, 170, -20, 330, -40, 0, "Steel", bevel=6); b.obox((0, 60, -130), (40, 300, 30), "Steel", 0, 0, -42); b.box(-170, 170, -24, -18, -34, -8, "Hazard", bevel=0.5)
    return [c, t, s, b]


@part
def plant():
    """The one big arena: a line that makes soldiers. Floor, conveyor with pods, mezzanine on the north side."""
    f = Kit("SM_Ocean_Plant_Floor", 17); f.tiles(8000, 12400, -2200, 2200, 0, "TileDark", 220)
    for y in (-760, 760): f.box(8300, 12100, y - 6, y + 6, -2, 1.2, "Hazard", bevel=0)
    for x in range(8400, 12300, 600): f.box(x - 60, x + 60, -1500, -1300, -6, 1.5, "Steel", bevel=1); f.box(x - 50, x + 50, -1490, -1310, -4, 2, "Dark", bevel=0)
    w = shell("SM_Ocean_Plant_Walls", 8000, 12400, -2200, 2200, 0, 1300, "PanelDark", dict(W=[DOOR(0)], E=[DOOR(0)], S=[(x, x + 620, 260, 760) for x in range(8300, 12000, 960)]), share="WE", glow="Toxic", wide=275, rows=(0.3, 0.35, 0.35), deep=60)
    for x in range(8300, 12000, 960): window(w, "y", -2210, x, x + 620, 260, 760, 3)
    for x in range(8000, 12401, 880):
        for y, s in ((-2190, 1), (2190, -1)): w.box(x - 30, x + 30, y, y + s * 70, 0, 1300, "Steel", bevel=6)
    c = Kit("SM_Ocean_Plant_Ceiling", 18); c.ceiling(8000, 12400, -2200, 2200, 1300, "PanelDark", every=628, lamp=(300, 30))
    for x in range(8440, 12400, 880): truss(c, (x, -2180, 1060), (x, 2180, 1060), 170, 130, "Steel", 22)
    for y in (-330, 330): c.box(8200, 12200, y - 16, y + 16, 980, 1030, "Hazard", bevel=4)                # rails of the pod line
    m = Kit("SM_Ocean_Plant_Mezzanine", 19); m.tiles(8700, 11700, 1500, 2200, 400, "Steel", 300, 26); m.box(8700, 11700, 1490, 1502, 352, 402, "Hazard", bevel=2)
    for x in range(8800, 11700, 700): m.box(x - 22, x + 22, 1510, 1554, 0, 372, "Steel", bevel=5); m.obox((x, 1640, 300), (26, 220, 24), "Steel", 0, 0, 36)
    m.stairs((8000 + 130, 1850, 0), (8700, 1850, 400), 420, "Steel"); m.stairs((12270, 1850, 0), (11700, 1850, 400), 420, "Steel")
    m.rail([(8700, 1500, 400), (9700, 1500, 400)]); m.rail([(10100, 1500, 400), (11700, 1500, 400)]); m.box(8900, 11500, 1498, 1501, 360, 366, "Toxic", bevel=0)
    v = Kit("SM_Ocean_Plant_Line", 20)                                                    # conveyor: low cover with gaps to cross
    for x0, x1 in ((8800, 9700), (10000, 10700), (11000, 11700)):
        v.box(x0, x1, -210, 210, 0, 72, "Steel", bevel=5); v.box(x0 + 6, x1 - 6, -170, 170, 70, 84, "Rubber", bevel=2)
        for y in (-196, 196): v.box(x0, x1, y - 16, y + 16, 70, 104, "HullWhite", bevel=4); v.box(x0 + 20, x1 - 20, y - 18, y + 18, 40, 46, "Toxic", bevel=0)
        for x in range(int(x0) + 60, int(x1), 120): v.tube((x, -168, 80), (x, 168, 80), 10, "Steel", 10)
    p = Kit("SM_Ocean_Pod", 21); p.box(-60, 60, -45, 45, 215, 262, "Hazard", bevel=6); p.tube((0, 0, 262), (0, 0, 420), 6, "Steel", 8); p.tube((0, 0, 0), (0, 0, 22), 62, "Steel", 18); p.tube((0, 0, 22), (0, 0, 200), 54, "GlassGreen", 18, caps=False); p.tube((0, 0, 200), (0, 0, 220), 62, "Steel", 18); p.tube((0, 0, 22), (0, 0, 27), 50, "Toxic", 18)
    a = Kit("SM_Ocean_RobotArm", 22); a.tube((0, 0, 0), (0, 0, 40), 70, "Steel", 20); a.tube((0, 0, 40), (0, 0, 110), 48, "Hazard", 20); a.ball((0, 0, 130), 50, "Hazard"); a.obox((60, 0, 250), (300, 54, 60), "HullWhite", 0, 62); a.ball((128, 0, 382), 40, "Steel"); a.obox((250, 0, 350), (270, 40, 44), "HullWhite", 0, -16); a.ball((376, 0, 312), 28, "Hazard"); a.tube((376, 0, 312), (376, 0, 232), 16, "Steel", 12); a.tube((376, 0, 232), (376, 0, 196), 6, "Purple", 10, 1)
    return [f, w, c, m, v, p, a]


@part
def corridor():
    f = Kit("SM_Ocean_Corridor_Floor", 23); f.tiles(12400, 13400, -320, 320, 0, "Tile", 160); f.box(12420, 13380, -4, 4, -2, 1, "Purple", bevel=0)
    w = shell("SM_Ocean_Corridor_Walls", 12400, 13400, -320, 320, 0, 400, "Panel", dict(W=[DOOR(0)], E=[DOOR(0)], S=[(12600, 13200, 100, 290)]), share="WE", glow="Purple", wide=160); window(w, "y", -326, 12600, 13200, 100, 290, 4)
    c = Kit("SM_Ocean_Corridor_Ceiling", 24); c.ceiling(12400, 13400, -320, 320, 400, "Panel", every=330)
    return [f, w, c]


@part
def theatre():
    """Operating theatre: a white round stage, the ring of lamps over the empty chair, dark galleries of glass around it."""
    X0, X1, Y0, Y1, CX = 13400, 16000, -1300, 1300, 14700
    f = Kit("SM_Ocean_Theatre_Floor", 25); f.tiles(X0, X1, Y0, Y1, 0, "Tile", 200)
    f.tube((CX, 0, -10), (CX, 0, 15), 520, "Steel", 48); f.tube((CX, 0, -10), (CX, 0, 17), 500, "Tile", 48); f.tube((CX, 0, -10), (CX, 0, 32), 400, "Steel", 48); f.tube((CX, 0, -10), (CX, 0, 34), 385, "Tile", 48); f.tube((CX, 0, 15), (CX, 0, 21), 404, "White", 48, caps=False)
    for a in range(8):                                                                     # drains that run to the middle
        t = math.radians(a * 45 + 22.5); f.obox((CX + 880 * math.cos(t), 880 * math.sin(t), 0), (640, 16, 2.5), "Dark", a * 45 + 22.5, bevel=0.3)
    G = [(x, x + 480, 430, 700) for x in (13560, 14200, 14840, 15400)]; sg = [(y, y + 460, 430, 700) for y in (-1100, -230, 640)]
    w = shell("SM_Ocean_Theatre_Walls", X0, X1, Y0, Y1, 0, 860, "Panel", dict(W=[DOOR(0)] + sg, E=[DOOR(0)], N=[(14600, 14920, 0, 320)] + G, S=G), share="WE", glow="Purple", wide=216, rows=(0.44, 0.38, 0.18))
    for h in G:
        for y in (-1306, 1306): window(w, "y", y, h[0], h[1], h[2], h[3], 2, glass="GlassFloor"); w.box(h[0], h[1], y + (-50 if y < 0 else 46), y + (-46 if y < 0 else 50), h[2], h[3], "PanelDark", bevel=0)
    for h in sg:
        for x in (X0 + 8,): window(w, "x", x, h[0], h[1], h[2], h[3], 2, glass="GlassFloor"); w.box(x - 6, x - 3, h[0], h[1], h[2], h[3], "PanelDark", bevel=0)
    c = Kit("SM_Ocean_Theatre_Ceiling", 26); c.ceiling(X0, X1, Y0, Y1, 860, "Panel", every=520, glow=None)
    r = Kit("SM_Ocean_LampRing", 27); n = 40
    for R0, z, m, q in ((330, 0, "Steel", 16), (330, -14, "White", 9), (180, -40, "Steel", 12), (180, -50, "White", 7)):
        for i in range(n): a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1.08) / n; r.tube((R0 * math.cos(a), R0 * math.sin(a), z), (R0 * math.cos(b), R0 * math.sin(b), z), q, m, 8, caps=False)
    for a in (0.5, 2.6, 4.7): r.tube((330 * math.cos(a), 330 * math.sin(a), 0), (60 * math.cos(a), 60 * math.sin(a), 330), 6, "Steel", 8); r.tube((180 * math.cos(a), 180 * math.sin(a), -40), (60 * math.cos(a), 60 * math.sin(a), 330), 5, "Steel", 8)
    r.tube((0, 0, 300), (0, 0, 360), 90, "Steel", 20)
    s = Kit("SM_Ocean_SurgeryArm", 28); s.tube((0, 0, 0), (0, 0, 20), 46, "Steel", 18); s.tube((0, 0, 20), (0, 0, 190), 14, "HullWhite", 12); s.ball((0, 0, 196), 22, "Steel"); s.obox((70, 0, 226), (170, 16, 20), "HullWhite", 0, 20); s.ball((146, 0, 254), 16, "Steel"); s.obox((196, 0, 214), (130, 12, 14), "HullWhite", 0, -40); s.tube((240, 0, 172), (252, 0, 130), 5, "Steel", 8, 1); s.box(-60, 60, 24, 34, 96, 170, "Dark", bevel=3); s.box(-54, 54, 22.5, 24, 102, 164, "Purple", bevel=0)
    d = Kit("SM_Ocean_DripStand", 29); d.tube((0, 0, 6), (0, 0, 190), 2.2, "Steel", 8); d.tube((-24, 0, 188), (24, 0, 188), 1.6, "Steel", 6); d.box(-28, -14, -4, 4, 150, 184, "Flesh", bevel=3); d.box(14, 26, -3, 3, 152, 184, "Glass", bevel=0)
    for a in range(5): t = a * 1.2566; d.tube((0, 0, 8), (28 * math.cos(t), 28 * math.sin(t), 4), 1.8, "Steel", 6)
    d.path([(-21, 0, 150), (-24, 6, 110), (-40, 14, 80), (-70, 18, 74)], 0.9, "Flesh", 6)
    return [f, w, c, r, s, d]


@part
def office():
    X0, X1, Y0, Y1 = 14000, 15500, 1336, 2300
    f = Kit("SM_Ocean_Office_Floor", 30); f.tiles(X0, X1, Y0, Y1, 0, "PanelDark", 240); f.box(14600, 14920, 1290, 1345, -20, 0, "Steel", bevel=0)
    w = shell("SM_Ocean_Office_Walls", X0, X1, Y0, Y1, 0, 360, "PanelDark", dict(S=[(14600, 14920, 0, 320)], N=[(14250, 15250, 90, 300)]), share="S", glow="Warm", wide=190); window(w, "y", 2306, 14250, 15250, 90, 300, 5)
    c = Kit("SM_Ocean_Office_Ceiling", 31); c.ceiling(X0, X1, Y0, Y1, 360, "PanelDark", every=480, glow="Warm", lamp=(120, 14))
    s = Kit("SM_Ocean_Shelf", 32); s.box(-150, 150, -22, 22, 0, 8, "Dark", bevel=1); s.box(-150, 150, 14, 22, 0, 250, "Dark", bevel=1)
    for x in (-150, 0, 150): s.box(x - 5, x + 5, -22, 22, 0, 250, "Steel", bevel=1)
    for z in (60, 120, 180, 240): s.box(-150, 150, -22, 18, z, z + 6, "Steel", bevel=1)
    for z in (8, 66, 126, 186):
        x = -140.0
        while x < 132:
            t = s.rnd.uniform(4, 11)
            if s.rnd.random() < 0.82 and abs(x) > 8: s.box(x, x + t - 0.8, -s.rnd.uniform(12, 18), 12, z, z + s.rnd.uniform(30, 46), s.rnd.choice(("PanelDark", "Red", "Panel", "Dark", "Hazard")), bevel=0.6)
            x += t
    return [f, w, c, s]


@part
def lobby():
    """Hall of the twins, foot of the lift: the first gold and marble in all the steel."""
    X0, X1, Y0, Y1 = 16000, 18200, -2000, 2000
    f = Kit("SM_Ocean_Lobby_Floor", 33); f.tiles(X0, X1, Y0, Y1, 0, "MarbleDark", 250, gap=1.2, base="Gold")
    for r0, z in ((620, 1.0), (560, 1.6)): f.tube((17100, 0, -6), (17100, 0, z), r0, "Gold" if r0 > 600 else "MarbleDark", 48)
    w = shell("SM_Ocean_Lobby_Walls", X0, X1, Y0, Y1, 0, 1000, "PanelDark", dict(W=[DOOR(0)], E=[(-260, 260, 0, 420)], N=[(16400, 17000, 200, 760), (17250, 17850, 200, 760)], S=[(16400, 17000, 200, 760), (17250, 17850, 200, 760)]), share="W", trim="Gold", glow="Warm", wide=250, rows=(0.3, 0.45, 0.25))
    for y in (-2010, 2010):
        for x in (16400, 17250): window(w, "y", y, x, x + 600, 200, 760, 3, "Gold")
    for x in (16600, 17600):
        for y in (-1150, 1150): w.tube((x, y, 0), (x, y, 60), 120, "Gold", 24); w.tube((x, y, 60), (x, y, 900), 88, "MarbleDark", 24, caps=False); w.tube((x, y, 900), (x, y, 1000), 96, "Gold", 24, 150)
    c = Kit("SM_Ocean_Lobby_Ceiling", 34); c.ceiling(X0, X1, Y0, Y1, 1000, "PanelDark", beam="Gold", every=500, glow="Warm", lamp=(220, 20))
    p = Kit("SM_Ocean_Pedestal", 35); p.tube((0, 0, 0), (0, 0, 14), 74, "Gold", 24); p.tube((0, 0, 14), (0, 0, 92), 52, "MarbleDark", 24, 46); p.tube((0, 0, 92), (0, 0, 102), 60, "Gold", 24); p.tube((0, 0, 102), (0, 0, 104), 48, "Warm", 24)
    return [f, w, c, p]


# ------------------------------------------------------------------------------------------------ the lift and the outside
@part
def lift():
    """Glass shaft on the west face of the tower, 124 m; the cabin rides in it."""
    k = Kit("SM_Ocean_Shaft", 36); H = 12480
    k.box(18200, 18900, -350, 350, -40, -2, "Steel", bevel=4)
    for x, y in ((18230, -340), (18230, 340), (18870, -340), (18870, 340)): k.box(x - 22, x + 22, y - 22, y + 22, 0, H, "Steel", bevel=3)
    for z in range(1300, H, 420):
        k.box(18215, 18890, -352, -330, z - 16, z + 16, "Steel", bevel=3); k.box(18215, 18890, 330, 352, z - 16, z + 16, "Steel", bevel=3); k.box(18208, 18232, -340, 340, z - 16, z + 16, "Steel", bevel=3); k.box(18890, 18896, -300, 300, z - 5, z + 5, "Warm" if z > 9000 else "Purple", bevel=0)
    for z0 in range(1010, H - 200, 1260):
        z1 = min(z0 + 1250, H); k.box(18218, 18222, -330, 330, z0, z1, "Glass", bevel=0); k.box(18240, 18880, -344, -341, z0, z1, "Glass", bevel=0); k.box(18240, 18880, 341, 344, z0, z1, "Glass", bevel=0)
    for y in (-350, 350): k.box(18200, 18900, y - 6, y + 6, 0, 1010, "PanelDark", bevel=1)
    k.box(18896, 18940, -350, 350, 0, 12000, "PanelDark", bevel=0)                        # back wall: the tower
    c = Kit("SM_Ocean_LiftCabin", 37)                                                      # origin on its floor
    c.box(-300, 300, -300, 300, -24, -2, "Steel", bevel=5); c.box(-285, 285, -285, 285, -4, 0, "MarbleDark", bevel=1); c.tube((0, 0, -3), (0, 0, 0.8), 180, "Gold", 40); c.tube((0, 0, -3), (0, 0, 1.4), 168, "MarbleDark", 40)
    for y in (-296, 296): c.rail([(-292, y, 0), (292, y, 0)], "Gold", 100, 146, False)
    c.rail([(-296, -292, 0), (-296, -262, 0)], "Gold", 100, 30, False); c.rail([(-296, 262, 0), (-296, 292, 0)], "Gold", 100, 30, False)
    for x, y in ((-292, -292), (292, -292), (-292, 292), (292, 292)): c.tube((x, y, 0), (x, y, 360), 9, "Gold", 12)
    c.box(-300, 300, -300, 300, 360, 380, "Steel", bevel=5); c.box(-200, 200, -200, 200, 354, 361, "Warm", bevel=0)
    return [k, c]


@part
def outside():
    """What the lift ride and the deck see: hull of the lab, roof with pipes, and the tower that goes into the clouds."""
    k = Kit("SM_Ocean_Hull", 38)
    for x0, x1, h, y in ((2010, 3500, 1560, 1900), (3500, 8100, 1620, 2160), (8100, 12500, 1700, 2360), (12500, 16100, 1240, 1700), (16100, 18190, 1300, 2160)):
        k.box(x0, x1, -y, y, h - 160, h, "HullWhite", bevel=12); k.box(x0 + 60, x1 - 60, -y + 60, -y + 90, h, h + 50, "Hazard", bevel=3); k.box(x0 + 60, x1 - 60, y - 90, y - 60, h, h + 50, "Hazard", bevel=3)
        for i in range(6):
            x, q = k.rnd.uniform(x0 + 300, x1 - 300), k.rnd.uniform(-y + 400, y - 400); s = k.rnd.uniform(90, 260); k.box(x - s, x + s, q - s * 0.7, q + s * 0.7, h, h + k.rnd.uniform(60, 210), k.rnd.choice(("SteelWet", "HullWhite")), bevel=8)
        for i in range(3): q = k.rnd.uniform(-y + 300, y - 300); k.tube((x0 + 120, q, h + 40), (x1 - 120, q, h + 40), k.rnd.uniform(18, 40), "SteelWet", 12)
        for q in (-y, y):
            for x in range(int(x0) + 200, int(x1) - 100, 700): k.box(x - 40, x + 40, q - 8, q + 8, h - 130, h - 110, "White" if q < 0 else "RedGlow", bevel=0)
    t = Kit("SM_Ocean_Tower", 39); S = ((900, 0, 3600), (820, 3600, 7400), (740, 7400, 11700))
    for r, z0, z1 in S:
        t.box(18940, 18940 + 2 * r, -r, r, z0, z1, "HullWhite", bevel=30); t.box(18930, 18960 + 2 * r, -r - 20, r + 20, z1 - 60, z1, "SteelWet", bevel=8)
        for z in range(z0 + 300, z1 - 200, 420):
            for u in range(-r + 160, r - 60, 230):
                if t.rnd.random() < 0.55:
                    m = t.rnd.choice(("Purple", "White", "White", "PanelDark", "PanelDark", "PanelDark"))
                    for y in (-r - 3, r + 3): t.box(18940 + r + u - 70, 18940 + r + u + 70, y - 3, y + 3, z, z + 110, m, bevel=0)
                    if abs(u) > 420: t.box(18934, 18940, u - 70, u + 70, z, z + 110, m, bevel=0)
    return [k, t]


# ------------------------------------------------------------------------------------------------ neon letters and doors
# Strokes on a grid 4 wide, 6 high.
GLYPH = {"H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]], "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3.2, 3)]], "L": [[(0, 6), (0, 0), (3.8, 0)]], "I": [[(0, 0), (0, 6)]], "İ": [[(0, 0), (0, 5.4)], [(0, 6.6), (0, 7.1)]],
         "O": [[(1, 0), (0, 1.2), (0, 4.8), (1, 6), (3, 6), (4, 4.8), (4, 1.2), (3, 0), (1, 0)]], "S": [[(0, 0.8), (1, 0), (3, 0), (4, 1), (4, 2.2), (3, 3), (1, 3), (0, 3.8), (0, 5), (1, 6), (3, 6), (4, 5.2)]], "N": [[(0, 0), (0, 6), (4, 0), (4, 6)]],
         "A": [[(0, 0), (2, 6), (4, 0)], [(0.75, 2.1), (3.25, 2.1)]], "K": [[(0, 0), (0, 6)], [(3.8, 6), (0, 2.6)], [(1.4, 3.8), (4, 0)]], "Ç": [[(4, 5), (3, 6), (1, 6), (0, 4.8), (0, 1.2), (1, 0), (3, 0), (4, 1)], [(2, 0), (2.4, -0.8), (1.6, -1.3)]],
         "C": [[(4, 5), (3, 6), (1, 6), (0, 4.8), (0, 1.2), (1, 0), (3, 0), (4, 1)]], "G": [[(4, 5), (3, 6), (1, 6), (0, 4.8), (0, 1.2), (1, 0), (3, 0), (4, 1), (4, 2.8), (2.4, 2.8)]], " ": []}


def neon(name, text, h, r, mat, back="PanelDark"):
    """Neon sign, centred on y = 0, base line z = 0, read by somebody who looks along +x."""
    k = Kit(name); u = h / 6.0; W = lambda c: 0.0 if c in "Iİ" else 2.4 if c == " " else 4.0; x = -(sum(W(c) + 1.7 for c in text) - 1.7) / 2
    for c in text:
        for s in GLYPH[c]:
            p = [(0, (x + a) * u, b * u) for a, b in s]; k.path(p, r, mat, 8); k.path([(16, q[1], q[2]) for q in p], r * 1.5, back, 6)
        x += W(c) + 1.7
    return k


@part
def signs(): return [neon("SM_Ocean_Sign_Helios", "HELIOS", 170, 6.5, "White"), neon("SM_Ocean_Sign_Slogan", "İNSANLIK İÇİN GELECEK", 62, 3.2, "Purple"), neon("SM_Ocean_Sign_Aegis", "AEGIS", 190, 7, "Warm")]


@part
def doors():
    """Panels in a 100 cm cube (AAegisArenaDoor scales them to 50 x 400 x 300)."""
    out = []
    for n, face, edge, lamp in (("Lab", "HullWhite", "Steel", "Purple"), ("Gold", "MarbleDark", "Gold", "Warm")):
        k = Kit("SM_Ocean_Door_" + n); k.box(-30, 30, -50, 50, -50, 50, edge, bevel=0.5)
        for s in (-1, 1):
            a, b = sorted((s * 28, s * 44))
            for y0, y1 in ((-48, -1), (1, 48)):
                for z0, z1 in ((-48, -18), (-16, 14), (16, 48)): k.box(a, b, y0, y1, z0, z1, face, bevel=0.8)
            a, b = sorted((s * 40, s * 48)); k.box(a, b, -47, 47, -2.6, -0.4, lamp, bevel=0); k.box(a, b, -0.5, 0.5, -48, 48, lamp, bevel=0)
            for y in (-36, 36): k.box(a, b, y - 1.2, y + 1.2, -50, 50, edge, bevel=0.3)
        out.append(k)
    return out
