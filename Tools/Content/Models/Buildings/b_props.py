# GDD §18.9 / §18.11 · furniture at real size for the port offices and the customs hall (Not in GDD, Karahan 22.12.2026).
# Before: the office "chairs" were 18 cm high crates and the warehouse "shelves" plain concrete slabs.
# Run: blender --background --factory-startup --python b_props.py -- <this file> [preview png]
import sys
ARGS = sys.argv[sys.argv.index("--") + 1:]
exec(open(ARGS[0].replace("b_props.py", "bld_lib.py"), encoding="utf-8").read())
VIEW.update({"Blue": (0.12, 0.24, 0.45), "Orange": (0.6, 0.3, 0.06)})
start()
rnd = random.Random(99)
OBS = []


def done(m, x, y=0):
    o = m.build()
    o.location = (x, y, 0)
    OBS.append(o)


def rounded(m, x0, x1, y0, y1, z0, z1, r, mat, top=None):
    """Box with rounded upright edges."""
    P = []
    for cx, cy, a in ((x1 - r, y0 + r, -pi / 2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, pi / 2), (x0 + r, y0 + r, pi)):
        P += [(cx + r * cos(a + k * pi / 6), cy + r * sin(a + k * pi / 6)) for k in range(4)]
    m.prism(P, z0, z1, mat, top or mat, top or mat)


# Metal visitor chair: front = +x, seat 46 cm, back 88 cm.
m = Mesh("SM_Prop_ChairMetal")
for y in (-0.21, 0.21):
    m.pipe((0.21, y, 0), (0.19, y, 0.45), 0.013, "Dark")
    m.pipe((-0.24, y, 0), (-0.20, y, 0.45), 0.013, "Dark")
    m.pipe((-0.20, y, 0.45), (-0.27, y, 0.88), 0.013, "Dark")
    m.pipe((0.19, y, 0.44), (-0.20, y, 0.44), 0.013, "Dark")
m.pipe((0.205, -0.21, 0.2), (0.205, 0.21, 0.2), 0.010, "Dark")
rounded(m, -0.21, 0.23, -0.225, 0.225, 0.45, 0.485, 0.05, "Wood")
for i in range(4):
    z = 0.62 + i * 0.066
    m.box(-0.265 - i * 0.008, -0.240 - i * 0.008, -0.225, 0.225, z, z + 0.052, "Wood")
done(m, 0)

# Office swivel chair.
m = Mesh("SM_Prop_ChairOffice")
for k in range(5):
    a = k * 2 * pi / 5
    m.bar((0, 0, 0.11), (0.29 * cos(a), 0.29 * sin(a), 0.075), 0.045, "Dark", 0.03)
    m.cyl(0.29 * cos(a), 0.29 * sin(a), 0, 0.06, 0.03, "Dark", 8)
m.cyl(0, 0, 0.09, 0.42, 0.028, "Dark", 10)
rounded(m, -0.24, 0.25, -0.25, 0.25, 0.42, 0.50, 0.08, "Clad")
m.bar((-0.20, 0, 0.44), (-0.30, 0, 0.62), 0.06, "Dark", 0.02)
rounded(m, -0.33, -0.27, -0.23, 0.23, 0.58, 1.06, 0.025, "Clad")
for y in (-0.29, 0.29):
    m.bar((0.02, y, 0.45), (0.02, y, 0.67), 0.03, "Dark")
    m.box(-0.12, 0.14, y - 0.03, y + 0.03, 0.67, 0.70, "Dark")
done(m, 1.3)

# Steel desk 160 x 78, top at 76 cm, with a drawer block, an old monitor, a keyboard, papers and a lamp. Front (user side) = -x.
m = Mesh("SM_Prop_Desk")
rounded(m, -0.39, 0.39, -0.80, 0.80, 0.725, 0.76, 0.03, "Wood")
for y in (-0.76, 0.72):
    m.box(-0.35, 0.35, y, y + 0.04, 0, 0.725, "Clad")
m.box(0.30, 0.33, -0.72, 0.72, 0.25, 0.70, "Clad")
m.box(-0.34, 0.30, 0.30, 0.72, 0.08, 0.72, "Clad")
for k in range(3):
    m.box(-0.36, -0.34, 0.32, 0.70, 0.10 + k * 0.205, 0.29 + k * 0.205, "Paint")
    m.box(-0.38, -0.36, 0.45, 0.57, 0.19 + k * 0.205, 0.205 + k * 0.205, "Dark")
m.box(-0.02, 0.24, -0.36, 0.02, 0.80, 1.13, "Paint")
m.box(-0.035, -0.02, -0.33, -0.01, 0.84, 1.10, "Glass")
m.box(0.24, 0.34, -0.29, -0.05, 0.86, 1.07, "Paint")
m.box(0.02, 0.2, -0.27, -0.07, 0.76, 0.80, "Paint")
m.box(-0.27, -0.11, -0.40, 0.04, 0.76, 0.785, "Dark")
for (px, py) in ((-0.15, 0.28), (-0.1, 0.42), (0.1, 0.36)):
    m.box(px - 0.105, px + 0.105, py - 0.075, py + 0.075, 0.76, 0.765 + rnd.random() * 0.02, "White")
m.cyl(0.2, 0.62, 0.76, 0.785, 0.08, "Dark", 12)
m.bar((0.2, 0.62, 0.78), (0.16, 0.60, 1.06), 0.018, "Dark")
m.bar((0.16, 0.60, 1.06), (0.0, 0.52, 1.16), 0.018, "Dark")
m.cyl(-0.02, 0.51, 1.08, 1.17, 0.09, "Dark", 12, r1=0.035)
m.cyl(-0.02, 0.51, 1.078, 1.08, 0.075, "Lit", 12)
done(m, 3.0)

# Filing cabinet 47 x 62 x 133, front = +x.
m = Mesh("SM_Prop_FilingCabinet")
m.box(-0.31, 0.29, -0.235, 0.235, 0, 1.33, "Clad")
for k in range(4):
    z = 0.04 + k * 0.322
    m.box(0.29, 0.31, -0.215, 0.215, z, z + 0.30, "Clad")
    m.box(0.31, 0.335, -0.07, 0.07, z + 0.20, z + 0.215, "Dark")
    m.box(0.31, 0.314, -0.045, 0.045, z + 0.235, z + 0.275, "White")
done(m, 4.6)

# Three-door locker 95 x 50 x 187, front = +x.
m = Mesh("SM_Prop_Locker")
m.box(-0.25, 0.23, -0.475, 0.475, 0.10, 1.87, "Blue")
for x in (-0.2, 0.18):
    for y in (-0.43, 0.43):
        m.box(x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0, 0.10, "Dark")
for k in range(3):
    y = -0.465 + k * 0.313
    m.box(0.23, 0.25, y, y + 0.303, 0.12, 1.85, "Blue")
    m.box(0.25, 0.265, y + 0.25, y + 0.27, 0.93, 1.05, "Dark")
    for j in range(5):
        for z in (0.24, 1.60):
            m.box(0.25, 0.254, y + 0.06, y + 0.24, z + j * 0.032, z + j * 0.032 + 0.012, "Dark")
done(m, 6.0)

# Steel shelf unit with binders and boxes 100 x 40 x 195, front = +x.
m = Mesh("SM_Prop_ShelfUnit")
for x in (-0.19, 0.19):
    for y in (-0.49, 0.49):
        m.box(x - 0.015, x + 0.015, y - 0.015, y + 0.015, 0, 1.95, "Clad")
m.box(-0.2, -0.195, -0.49, 0.49, 0.1, 1.95, "Clad")
for k in range(5):
    z = 0.10 + k * 0.45
    m.box(-0.2, 0.2, -0.5, 0.5, z, z + 0.03, "Clad")
    if k == 4:
        break
    y = -0.46
    while y < 0.40:
        if rnd.random() < 0.72:
            w = rnd.uniform(0.045, 0.08)
            m.box(-0.12, 0.16, y, y + w - 0.004, z + 0.03, z + 0.03 + rnd.uniform(0.29, 0.325), rnd.choice(("Red", "Blue", "Dark", "Paint", "Green", "White")))
        else:
            w = min(rnd.uniform(0.22, 0.34), 0.47 - y)
            m.box(-0.15, 0.15, y + 0.01, y + w - 0.01, z + 0.03, z + 0.03 + rnd.uniform(0.16, 0.28), "Wood")
        y += w
done(m, 7.4)

# Pallet rack 1200 x 100 x 400 (the size of the old slab, whose collision stays): crates, cartons, drums, wrapped pallets.
m = Mesh("SM_Prop_PalletRack")
for i in range(5):
    x = -5.94 + i * 2.97
    for y in (-0.44, 0.44):
        m.box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, 0, 4.0, "Blue")
        m.box(x - 0.08, x + 0.08, y - 0.07, y + 0.07, 0, 0.02, "Dark")
    for k in range(4):
        z = 0.15 + k * 0.95
        m.bar((x, -0.44 if k % 2 else 0.44, z), (x, 0.44 if k % 2 else -0.44, z + 0.95), 0.04, "Blue")
LV = (0.0, 1.32, 2.64)
for k, z in enumerate(LV):
    for y in (-0.45, 0.45):
        if k:
            m.box(-5.94, 5.94, y - 0.03, y + 0.03, z - 0.14, z, "Orange")
    if k:
        m.box(-5.94, 5.94, -0.42, 0.42, z - 0.03, z, "Wood")
    for bay in range(4):
        for half in range(2):
            x0 = -5.94 + bay * 2.97 + 0.12 + half * 1.40
            w, h = 1.30, rnd.uniform(0.75, 1.05) if k < 2 else rnd.uniform(0.7, 1.25)
            for s in range(3):                                    # the pallet
                m.box(x0, x0 + w, -0.44 + s * 0.38, -0.32 + s * 0.38, z, z + 0.10, "Wood")
            m.box(x0, x0 + w, -0.45, 0.45, z + 0.10, z + 0.125, "Wood")
            kind = rnd.choice(("crate", "cartons", "cartons", "wrap", "drums"))
            zb = z + 0.125
            if kind == "crate":
                m.box(x0 + 0.03, x0 + w - 0.03, -0.43, 0.43, zb, zb + h, "Wood")
                for y in (-0.45, 0.43):
                    for q in (0.03, w / 2 - 0.05, w - 0.13):
                        m.box(x0 + q, x0 + q + 0.1, y, y + 0.02, zb, zb + h, "Paint")
                    m.box(x0 + 0.03, x0 + w - 0.03, y, y + 0.02, zb + h - 0.1, zb + h, "Paint")
            elif kind == "wrap":
                rounded(m, x0 + 0.04, x0 + w - 0.04, -0.43, 0.43, zb, zb + h, 0.08, "White")
            elif kind == "drums":
                for q in (0.33, 0.97):
                    m.cyl(x0 + q, -0.1, zb, zb + 0.88, 0.29, rnd.choice(("Blue", "Green", "Dark")), 14)
                    for zz in (0.28, 0.58):
                        m.cyl(x0 + q, -0.1, zb + zz, zb + zz + 0.025, 0.305, "Dark", 14)
                m.box(x0, x0 + w, 0.25, 0.44, zb, zb + 0.9, "Paint")
            else:
                rows = max(2, int(h / 0.32))
                for r in range(rows):
                    q = x0 + 0.03
                    while q < x0 + w - 0.2:
                        cw = min(rnd.uniform(0.3, 0.5), x0 + w - 0.03 - q)
                        if r < rows - 1 or rnd.random() < 0.65:
                            m.box(q + 0.005, q + cw - 0.005, -0.42 + rnd.uniform(0, 0.03), 0.42 - rnd.uniform(0, 0.03), zb + r * 0.32, zb + r * 0.32 + 0.315, "Card" if rnd.random() < 0.85 else "Paint")
                        q += cw
done(m, 0, 4)

for o in OBS:
    export(o)
save("ch1_props")
if len(ARGS) > 1:
    preview(ARGS[1] + "_1.png", (5.2, -5.2, 2.2), (3.7, 0, 0.7), 26)
    preview(ARGS[1] + "_2.png", (-3.5, -3.5, 2.6), (0.5, 4, 1.8), 24)
print("PROPS DONE", len(OBS))
