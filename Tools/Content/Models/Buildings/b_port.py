# GDD §18.11 Chapter 1 buildings · the three buildings the player walks through: customs hall, port office, pier gatehouse
# (Not in GDD, Karahan 22.12.2026). The grey-box walls stay as they are (collision, cover, navmesh); these meshes dress them:
# cladding, windows, frames, cornices, a second storey for the office, roofs, signs.
# All coordinates below are UNREAL LEVEL centimetres (L_Ch1_RustyRain); Mesh "origin" is where the actor is placed.
# Run: blender --background --factory-startup --python b_port.py -- <this file> [preview png]
import sys
ARGS = sys.argv[sys.argv.index("--") + 1:]
exec(open(ARGS[0].replace("b_port.py", "bld_lib.py"), encoding="utf-8").read())
VIEW.update({"Blue": (0.12, 0.24, 0.45), "RedLamp": (0.9, 0.05, 0.03), "PaneWarm": (1.0, 0.72, 0.38), "PaneCold": (0.35, 0.5, 0.7), "PaneDark": (0.05, 0.07, 0.10), "Plaster": (0.55, 0.52, 0.45), "Teal": (0.10, 0.24, 0.24), "Rail": (0.2, 0.2, 0.2)})
start()
rnd = random.Random(1812)
OBS = []


class U(Mesh):
    """Mesh written in Unreal level centimetres (y is mirrored: Unreal is left handed)."""
    def __init__(s, name, origin):
        super().__init__(name)
        s.o = origin

    def p(s, x, y, z):
        return ((x - s.o[0]) / 100.0, -(y - s.o[1]) / 100.0, (z - s.o[2]) / 100.0)

    def b(s, x0, x1, y0, y1, z0, z1, mat, top=None, bottom=True):
        a, c = s.p(min(x0, x1), max(y0, y1), min(z0, z1)), s.p(max(x0, x1), min(y0, y1), max(z0, z1))
        s.box(a[0], c[0], a[1], c[1], a[2], c[2], mat, top, bottom)

    def rod(s, a, b_, r, mat, n=8):
        s.pipe(s.p(*a), s.p(*b_), r / 100.0, mat, n)

    def text(s, txt, at, normal, size, mat, depth=3.0):
        """Raised letters centred at `at` (Unreal cm), readable from the side `normal` (Unreal axis) points to."""
        cu = bpy.data.curves.new("t", 'FONT')
        cu.body, cu.size, cu.extrude = txt, size / 100.0 * 1.35, depth / 200.0
        cu.align_x, cu.align_y, cu.resolution_u = 'CENTER', 'CENTER', 3
        ob = bpy.data.objects.new("t", cu)
        bpy.context.scene.collection.objects.link(ob)
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        n = Vector((normal[0], -normal[1], 0)).normalized()
        up = Vector((0, 0, 1))
        r = (-n).cross(up)
        c = Vector(s.p(*at))
        for poly in me.polygons:
            pts = [me.vertices[i].co for i in poly.vertices]
            s.face([c + r * q.x + up * q.y + n * q.z for q in pts], [(q.x, q.y) for q in pts], mat)
        bpy.data.objects.remove(ob)


def wall(m, axis, c, side):
    """f(a0, a1, d0, d1, z0, z1, mat): a box on a wall face. axis = the direction the wall runs, c = the face, d = distance off it."""
    def f(a0, a1, d0, d1, z0, z1, mat, bottom=True):
        q0, q1 = c + side * d0, c + side * d1
        if axis == "x":
            m.b(a0, a1, q0, q1, z0, z1, mat, bottom=bottom)
        else:
            m.b(q0, q1, a0, a1, z0, z1, mat, bottom=bottom)
    return f


def segs(a0, a1, gaps):
    out, a = [], a0
    for g0, g1 in sorted(gaps):
        if g0 > a:
            out.append((a, g0))
        a = max(a, g1)
    if a < a1:
        out.append((a, a1))
    return out


def window(f, a, z0, z1, w, pane, d=0.0, bars=False, cols=2, frame="Rail", sill="Trim"):
    h = w / 2.0
    f(a - h, a + h, d, d + 1.5, z0, z1, pane)
    for s0, s1 in ((a - h - 6, a - h), (a + h, a + h + 6)):
        f(s0, s1, d, d + 7, z0 - 6, z1 + 6, frame)
    f(a - h, a + h, d, d + 7, z1, z1 + 6, frame)
    f(a - h, a + h, d, d + 7, z0 - 6, z0, frame)
    for k in range(1, cols):
        x = a - h + w * k / cols
        f(x - 2, x + 2, d, d + 5, z0, z1, frame)
    zm = z0 + (z1 - z0) * 0.62
    f(a - h, a + h, d, d + 5, zm - 2, zm + 2, frame)
    if sill:
        f(a - h - 14, a + h + 14, d, d + 13, z0 - 14, z0 - 6, sill)
    if bars:
        k = int(w // 16)
        for i in range(k + 1):
            x = a - h + w * i / k
            f(x - 1, x + 1, d + 9, d + 11, z0 - 4, z1 + 4, "Rail")
        for z in (z0 + 12, z1 - 12):
            f(a - h - 4, a + h + 4, d + 8.5, d + 11.5, z - 1.5, z + 1.5, "Rail")


def door_frame(m, axis, g0, g1, c0, c1, z0, head, top, mat="Rail", fill=None):
    """Jambs and a header through a wall opening g0..g1; c0..c1 = wall thickness; fill closes the hole above the header."""
    a, b_ = min(c0, c1) - 5, max(c0, c1) + 5
    def f(u0, u1, z0_, z1_, mt, inset=0):
        if axis == "x":
            m.b(u0, u1, a + inset, b_ - inset, z0_, z1_, mt)
        else:
            m.b(a + inset, b_ - inset, u0, u1, z0_, z1_, mt)
    f(g0 - 4, g0 + 8, z0, head + 10, mat)
    f(g1 - 8, g1 + 4, z0, head + 10, mat)
    f(g0 + 8, g1 - 8, head, head + 10, mat)
    if fill and top > head + 10:
        f(g0, g1, head + 10, top, fill, inset=5)


def done(m):
    OBS.append((m.build(), m.o))


# ================================================================================================ customs hall
WG, NG = [(-4000, -3400)], [(9050, 9450)]
m = U("SM_Bld_CustomsOut", (7950, -3800, 0))
for axis, c, side, a0, a1, gaps, gz in (("y", 6450, -1, -4850, -2750, WG, (-250, 350)), ("x", -2750, 1, 6450, 9500, NG, (250, 550)),
                                        ("y", 9500, 1, -4850, -2750, [], None), ("x", -4850, -1, 6450, 9500, [], None)):
    f = wall(m, axis, c, side)
    top = gz[1] if gz else 0
    for g in gaps:                                     # above (and under) the openings
        if top < 540:
            f(g[0], g[1], 0, 6, top + 12, 560, "Clad")
        if gz[0] > 0:
            f(g[0], g[1], 0, 9, -20, 90, "Trim")
            f(g[0], g[1], 0, 6, 90, gz[0] - 24, "Clad")
    for s0, s1 in segs(a0, a1, gaps):
        f(s0, s1, 0, 9, -20, 90, "Trim")
        f(s0, s1, 0, 12, 90, 97, "Rail")
        f(s0, s1, 0, 6, 97, 560, "Clad")
        n = max(1, round((s1 - s0) / 600.0))
        for i in range(n + 1):
            x = min(max(s0 + (s1 - s0) * i / n, s0 + 12), s1 - 12)
            f(x - 12, x + 12, 0, 16, -20, 566, "Blue")
        for i in range(n):
            x = s0 + (s1 - s0) * (i + 0.5) / n
            if s1 - s0 > 500:
                window(f, x, 330, 470, min(330, (s1 - s0) / n - 120), "PaneWarm" if (i + int(c)) % 3 else "PaneDark", 6, cols=5, sill=None)
    f(a0 - 20, a1 + 20, 0, 30, 560, 578, "Rail")       # gutter
    for x in (a0 + 60, a1 - 60):                       # downpipes
        ax = lambda z: (x, c + side * 20, z) if axis == "x" else (c + side * 20, x, z)
        m.rod(ax(-20), ax(562), 6, "Dark")
# roof: parapet, long skylights lit from below, vents, a mast for the beacon
for r in ((6440, 9510, -4860, -4830), (6440, 9510, -2770, -2740), (6440, 6470, -4830, -2770), (9480, 9510, -4830, -2770)):
    m.b(*r, 570, 640, "Trim", "Rail")
for x in (6950, 7750, 8550):
    m.b(x, x + 420, -4560, -4000, 570, 600, "Trim")
    for k in range(4):                                 # a pitched glass lantern
        y0, y1 = -4550 + k * 137, -4550 + k * 137 + 131
        A, B_, C, D_ = m.p(x + 10, y1, 600), m.p(x + 410, y1, 600), m.p(x + 210, y1, 690), None
        a, b_, c_ = m.p(x + 10, y0, 600), m.p(x + 410, y0, 600), m.p(x + 210, y0, 690)
        W = lambda p, q: math.dist(p, q)
        m.face([a, A, C, c_], [(0, 0), (1.3, 0), (1.3, 2.2), (0, 2.2)], "PaneWarm")
        m.face([B_, b_, c_, C], [(0, 0), (1.3, 0), (1.3, 2.2), (0, 2.2)], "PaneWarm")
        m.face([A, B_, C], [(0, 0), (4, 0), (2, 0.9)], "Rail")
        m.face([b_, a, c_], [(0, 0), (4, 0), (2, 0.9)], "Rail")
for x, y in ((7100, -3300), (7800, -3200), (8500, -3300), (9200, -4300)):
    a = m.p(x, y, 570)
    m.cyl(a[0], a[1], a[2], a[2] + 0.5, 0.32, "Steel", 12)
    m.cyl(a[0], a[1], a[2] + 0.5, a[2] + 1.0, 0.46, "Clad", 12, r1=0.40)
    m.cyl(a[0], a[1], a[2] + 1.0, a[2] + 1.18, 0.40, "Clad", 12, r1=0.05)
m.b(8300, 8620, -3650, -3420, 570, 720, "Clad", "Rail")
m.rod((6450, -3700, 560), (6450, -3700, 990), 7, "Rail")
for z in (700, 850):
    m.rod((6450, -3700, z), (6530, -3700, 575), 2.5, "Rail", 6)
m.b(9512, 9520, -4300, -3300, 470, 548, "Blue")
m.text("GÜMRÜK DEPOSU 4", (9521, -3800, 507), (1, 0), 56, "Sign", 4)
m.b(7100, 8300, -2742, -2734, 478, 552, "Blue")
m.text("GÜMRÜK DEPOSU 4", (7700, -2733, 513), (0, 1), 54, "Sign", 4)
done(m)

m = U("SM_Bld_CustomsIn", (7950, -3800, 0))
Z0, ZT = -250, 545
for axis, c, side, a0, a1, gaps, gz, wins in (
        ("x", -4800, 1, 6500, 9450, [], None, (7606, 8343, 9067)), ("x", -2800, -1, 6500, 9450, NG, (250, 550), (6939, 8611)),
        ("y", 6500, 1, -4800, -2800, WG, (-250, 350), (-3100,)), ("y", 9450, -1, -4800, -2800, [], None, (-4400, -3750))):
    f = wall(m, axis, c, side)
    for g in gaps:
        f(g[0], g[1], 0, 2, gz[1], ZT, "Clad") if gz[1] < ZT else None
        if gz[0] > Z0:
            f(g[0], g[1], 0, 2, Z0, gz[0] - 22, "Plaster")
    for s0, s1 in segs(a0, a1, gaps):
        f(s0, s1, 0, 3, Z0 + 14, Z0 + 150, "Teal")
        f(s0, s1, 0, 6, Z0, Z0 + 14, "Rail")
        f(s0, s1, 0, 7, Z0 + 150, Z0 + 158, "Trim")
        f(s0, s1, 0, 2, Z0 + 158, Z0 + 420, "Plaster")
        f(s0, s1, 0, 5, Z0 + 420, Z0 + 432, "Rail")
        f(s0, s1, 0, 2, Z0 + 432, ZT, "Clad")
    for a in wins:
        window(f, a, 205, 385, 330, "PaneCold", 2, cols=5)
door_frame(m, "y", -4000, -3400, 6450, 6500, -250, 335, 350, "Orange")
door_frame(m, "x", 9050, 9450, -2800, -2750, 250, 520, 550, "Orange")
# side office partition: painted panels below, lit windows with blinds above, a capping rail
for axis, c, side, a0, a1, gaps, inside in (("x", -4000, 1, 6500, 7700, [(7050, 7450)], False), ("x", -4050, -1, 6500, 7650, [(7050, 7450)], True),
                                            ("y", 7700, 1, -4800, -4000, [], False), ("y", 7650, -1, -4800, -4050, [], True)):
    f = wall(m, axis, c, side)
    for s0, s1 in segs(a0, a1, gaps):
        f(s0, s1, 0, 3, Z0 + 12, 148, "Plaster")
        f(s0, s1, 0, 6, Z0, Z0 + 12, "Rail")
        f(s0, s1, 0, 5, Z0 + 12, Z0 + 96, "Teal")
        f(s0, s1, 0, 7, Z0 + 96, Z0 + 102, "Trim")
        n = max(1, round((s1 - s0) / 260.0))
        for i in range(n):
            w = (s1 - s0) / n
            if w > 150:
                window(f, s0 + w * (i + 0.5), Z0 + 122, Z0 + 262, w - 60, "PaneCold" if inside else "PaneWarm", 3, cols=2, sill=None)
m.b(6500, 7706, -4056, -3994, 150, 160, "Rail")
m.b(7644, 7706, -4800, -4056, 150, 160, "Rail")
door_frame(m, "x", 7050, 7450, -4050, -4000, -250, 60, 150, "Rail", "Plaster")
m.b(7130, 7370, -3999, -3993, 74, 128, "Blue")
m.text("GÜMRÜK KONTROL", (7250, -3992, 101), (0, 1), 24, "Sign", 2)
# the shot-out glass booth: steel frame above the low walls, teeth of glass left in the frame
def booth(axis, c, a0, a1):
    n = round((a1 - a0) / 175.0)
    def g(u0, u1, d, z0, z1, mat):
        if axis == "x":
            m.b(u0, u1, c - d, c + d, z0, z1, mat)
        else:
            m.b(c - d, c + d, u0, u1, z0, z1, mat)
    g(a0, a1, 29, -152, -144, "Rail")
    g(a0, a1, 5, 36, 46, "Rail")
    for i in range(n + 1):
        x = a0 + (a1 - a0) * i / n
        g(x - 4, x + 4, 4, -146, 40, "Rail")
    for i in range(n):
        x0, x1 = a0 + (a1 - a0) * i / n + 4, a0 + (a1 - a0) * (i + 1) / n - 4
        x = x0
        while x < x1 - 6:
            w = min(rnd.uniform(10, 34), x1 - x)
            for base, s in ((-144, 1), (36, -1)):
                h = rnd.uniform(4, 34) * (1 if rnd.random() < 0.8 else 1.8)
                tip = x + w * rnd.uniform(0.1, 0.9)
                q = [(x, base), (x + w, base), (tip, base + s * h)]
                for d in (0.5, -0.5):
                    P = [m.p(u, c + d, z) if axis == "x" else m.p(c + d, u, z) for u, z in q]
                    nrm = (Vector(P[1]) - Vector(P[0])).cross(Vector(P[2]) - Vector(P[0]))
                    out = Vector((0, -d, 0)) if axis == "x" else Vector((d, 0, 0))
                    m.face(P if nrm.dot(out) > 0 else P[::-1], [(0, 0), (0.2, 0), (0.1, 0.2)], "PaneCold")
            x += w
booth("x", -4100, 8450, 9450)
booth("y", 8425, -4800, -4100)
done(m)

# ================================================================================================ port office
OG = [(-1100, -900)]
SIDES = (("y", 12950, -1, -2050, 50, OG), ("y", 15050, 1, -2050, 50, OG), ("x", 50, 1, 12950, 15050, []), ("x", -2050, -1, 12950, 15050, []))
m = U("SM_Bld_OfficeOut", (14000, -1000, 0))
k = 0
for axis, c, side, a0, a1, gaps in SIDES:
    f = wall(m, axis, c, side)
    for s0, s1 in segs(a0, a1, gaps):
        f(s0, s1, 0, 9, 0, 62, "Trim")
        f(s0, s1, 0, 12, 62, 69, "Rail")
        for x in (s0 + 20, s1 - 20):
            f(x - 20, x + 20, 0, 8, 69, 372, "Trim")
        n = max(1, round((s1 - s0 - 80) / 330.0))
        for i in range(n):
            x = s0 + 40 + (s1 - s0 - 80) * (i + 0.5) / n
            k += 1
            window(f, x, 125, 285, 150, ("PaneWarm", "PaneDark", "PaneDark", "PaneCold")[k % 4], 0, bars=True)
            if k % 5 == 2:                             # air conditioner
                f(x - 42, x + 42, 4, 38, 300, 356, "White")
                f(x - 24, x + 24, 38, 40, 306, 350, "Dark")
    f(a0 - 14, a1 + 14, 0, 14, 372, 392, "Trim")
    f(a0 - 20, a1 + 20, 0, 22, 392, 422, "Trim")
# fire escape on the north wall, all of it above head height (this mesh has no collision): two landings, two flights, a raised ladder
def landing(x0, x1, z):
    for i in range(int((x1 - x0) / 14)):
        m.b(x0 + i * 14, x0 + i * 14 + 9, 74, 188, z - 4, z, "Rail")
    for y in (74, 184):
        m.b(x0, x1, y, y + 6, z - 12, z, "Rail")
    for x in (x0, x1):
        m.rod((x, 186, z - 6), (x, 74, z - 95), 3, "Rail", 6)
        for y in (78, 186):
            m.rod((x, y, z), (x, y, z + 100), 2.5, "Rail", 6)
        for h in (50, 100):
            m.rod((x, 78, z + h), (x, 186, z + h), 2, "Rail", 6)
    for h in (50, 100):
        m.rod((x0, 186, z + h), (x1, 186, z + h), 2, "Rail", 6)
landing(13060, 13260, 440)
landing(13560, 13760, 600)
for (xa, za), (xb, zb), y0 in (((13260, 440), (13560, 600), 84), ((13560, 600), (13320, 776), 136)):
    n = 11
    for i in range(1, n):
        x, z = xa + (xb - xa) * i / n, za + (zb - za) * i / n
        m.b(x - 13, x + 13, y0, y0 + 48, z - 3, z, "Rail")
    for y in (y0, y0 + 48):
        m.rod((xa, y, za - 4), (xb, y, zb - 4), 4, "Rail", 6)
        m.rod((xa, y, za + 92), (xb, y, zb + 92), 2, "Rail", 6)
for y in (120, 160):
    m.rod((13052, y, 262), (13052, y, 545), 2.5, "Rail", 6)
for i in range(9):
    m.rod((13052, 120, 275 + i * 30), (13052, 160, 275 + i * 30), 1.6, "Rail", 6)
door_frame(m, "y", -1100, -900, 15000, 15050, 0, 262, 400, "Rail", "Plaster")
for c, side in ((12950, -1), (15050, 1)):              # canopies over both doors
    m.b(c, c + side * 120, -1130, -870, 285, 295, "Rail")
    m.b(c + side * 116, c + side * 122, -1130, -870, 270, 300, "Blue")
    for y in (-1120, -880):
        m.rod((c, y, 370), (c + side * 112, y, 296), 2, "Rail", 6)
done(m)

m = U("SM_Bld_OfficeTop", (14000, -1000, 0))           # the second storey (solid)
m.b(12950, 15050, -2050, 50, 420, 770, "Plaster", "Roof", bottom=False)
k = 1
for axis, c, side, a0, a1, _ in SIDES:
    f = wall(m, axis, c, side)
    n = 6
    for i in range(n + 1):
        x = min(max(a0 + (a1 - a0) * i / n, a0 + 16), a1 - 16)
        f(x - 16, x + 16, 0, 7, 420, 740, "Trim")
    for i in range(n):
        k += 1
        window(f, a0 + (a1 - a0) * (i + 0.5) / n, 540, 690, 190, ("PaneWarm", "PaneDark", "PaneWarm", "PaneDark", "PaneCold")[k % 5], 0, cols=3)
    f(a0 - 12, a1 + 12, 0, 12, 740, 756, "Trim")
    f(a0 - 24, a1 + 24, 0, 24, 756, 780, "Trim")
for r in ((12950, 15050, -2050, -2020), (12950, 15050, 20, 50), (12950, 12980, -2020, 20), (15020, 15050, -2020, 20)):
    m.b(*r, 770, 850, "Trim", "Rail")
m.b(13300, 13750, -700, -250, 770, 1010, "Plaster", "Roof", bottom=False)
m.b(13290, 13760, -710, -240, 1010, 1026, "Trim")
for x, y in ((14100, -1650), (14350, -1650), (14600, -1640)):
    m.b(x, x + 150, y, y + 110, 770, 880, "White", "Dark", bottom=False)
m.rod((14700, -1000, 770), (14700, -1000, 842), 5, "Rail")
for a, b_ in (((13500, -450, 1026), (13500, -450, 1420)), ((13440, -450, 1300), (13560, -450, 1300)), ((13500, -500, 1220), (13500, -400, 1220))):
    m.rod(a, b_, 3.5, "Rail", 6)
for c, n in ((12930, (-1, 0)), (15070, (1, 0))):
    m.b(c - 8 if n[0] < 0 else c - 20, c + 20 if n[0] < 0 else c + 8, -1720, -280, 432, 520, "Blue")
    m.text("LİMAN BAŞKANLIĞI", (c + n[0] * 9.5, -1000, 473), n, 62, "Sign", 4)
done(m)

m = U("SM_Bld_OfficeIn", (14000, -1000, 0))
for axis, c, side, a0, a1, gaps in (
        ("x", -1100, 1, 13000, 14350, []), ("x", -900, -1, 13000, 14350, [(13600, 13800)]),                       # corridor
        ("x", -850, 1, 13400, 14000, [(13600, 13800)]), ("x", 0, -1, 13400, 14000, []),                            # side room
        ("y", 13400, 1, -850, 0, []), ("y", 14000, -1, -850, 0, []),
        ("y", 14400, 1, -1600, -400, OG), ("y", 15000, -1, -1600, -400, OG),                                       # cell
        ("x", -1600, 1, 14400, 15000, []), ("x", -400, -1, 14400, 15000, [])):
    f = wall(m, axis, c, side)
    for s0, s1 in segs(a0, a1, gaps):
        f(s0, s1, 0, 5, 0, 12, "Rail")
        f(s0, s1, 0, 2.5, 12, 118, "Teal")
        f(s0, s1, 0, 5, 118, 126, "Wood")
        f(s0, s1, 0, 6, 378, 396, "Trim")
door_frame(m, "x", 13600, 13800, -900, -850, 0, 232, 398, "Wood", "Plaster")
door_frame(m, "y", -1100, -900, 14350, 14400, 0, 232, 398, "Rail", "Plaster")
f = wall(m, "x", -1100, 1)                             # corridor: notice boards, a radiator, room signs, an extinguisher
for a, w in ((13250, 130), (13980, 170)):
    f(a - w / 2, a + w / 2, 0, 3, 140, 235, "Wood")
    f(a - w / 2 + 5, a + w / 2 - 5, 3, 3.6, 145, 230, "Card")
    for i in range(int(w / 22)):
        x, z = a - w / 2 + 12 + i * 21, rnd.uniform(150, 186)
        f(x, x + 16, 3.6, 4.2, z, z + 23, "White" if rnd.random() < 0.75 else "Orange")
for i in range(14):
    f(13540 + i * 9, 13546 + i * 9, 3, 13, 20, 88, "White")
f = wall(m, "x", -900, -1)
f(13840, 13880, 2, 4, 168, 188, "Blue")
a = m.p(13500, -912, 60)
m.cyl(a[0], a[1], a[2], a[2] + 0.45, 0.075, "Red", 12)
m.cyl(a[0], a[1], a[2] + 0.45, a[2] + 0.56, 0.05, "Dark", 10, r1=0.02)
m.b(14870, 14985, -1590, -1395, 38, 46, "Rail")        # the cell: a folding cot with a blanket, a bucket
m.b(14872, 14983, -1588, -1397, 46, 58, "Paint")
m.b(14868, 14987, -1500, -1396, 56, 62, "Teal")
m.b(14882, 14972, -1583, -1545, 58, 68, "White")
for x in (14875, 14980):
    for y in (-1585, -1400):
        m.b(x - 2, x + 2, y - 2, y + 2, 0, 38, "Rail")
a = m.p(14440, -1560, 0)
m.cyl(a[0], a[1], 0, 0.32, 0.13, "Clad", 12, r1=0.16, top="Dark")
f = wall(m, "x", -400, -1)
window(f, 14700, 285, 345, 110, "PaneCold", 0, bars=True, sill=None)
done(m)

# ================================================================================================ pier gatehouse
m = U("SM_Bld_Gatehouse", (19600, -200, 0))
f = wall(m, "x", -225, -1)
f(19200, 20050, 0, 6, 0, 16, "Rail")
f(19200, 20050, 0, 4, 16, 92, "Blue")
f(19200, 20050, 0, 8, 92, 100, "White")
for s0, s1 in ((19200, 19400), (19800, 20050)):
    f(s0, s1, 0, 2, 100, 400, "Plaster")
    f(s0, s0 + 9, 0, 6, 100, 400, "Rail")
    f(s1 - 9, s1, 0, 6, 100, 400, "Rail")
g = wall(m, "x", -175, 1)
for s0, s1 in ((19200, 19400), (19800, 20000)):
    g(s0, s1, 0, 2, 0, 110, "Teal")
    g(s0, s1, 0, 5, 110, 116, "Wood")
    g(s0, s1, 0, 2, 116, 400, "Plaster")
e = wall(m, "y", 20000, -1)
e(-175, 185, 0, 2, 0, 110, "Teal")
e(-175, 185, 0, 5, 110, 116, "Wood")
e(-175, 185, 0, 2, 116, 400, "Plaster")
o = wall(m, "y", 20050, 1)
o(-225, 200, 0, 4, 0, 92, "Blue")
o(-225, 200, 0, 2, 92, 400, "Plaster")
window(o, 0, 130, 270, 150, "PaneWarm", 2, bars=True)
m.b(19385, 19815, -262, -140, 100, 107, "Wood")        # the counter
for x in (19403, 19600, 19797):
    m.b(x - 4, x + 4, -208, -192, 107, 310, "Rail")
m.b(19400, 19800, -222, -178, 310, 400, "Clad")
m.b(19400, 19800, -226, -222, 304, 312, "Rail")
for i in range(8):                                     # rolled-up shutter slats
    m.b(19408, 19792, -218 + i, -214 + i, 282 + i * 3.4, 285 + i * 3.4, "White")
m.b(19188, 19212, 173, 197, 105, 400, "Rail")          # open side: a post and a beam
m.b(19200, 20000, 176, 194, 376, 400, "Rail")
m.b(19190, 19210, -200, 185, 376, 400, "Rail")
m.b(19700, 19790, -165, -110, 74, 78, "Wood")
m.b(19715, 19775, -160, -120, 107, 142, "Dark")
m.b(19718, 19772, -119.5, -118.5, 111, 138, "PaneCold")
for i in range(3):
    m.b(19430 + i * 44, 19466 + i * 44, -250 + i * 3, -222 + i * 3, 107, 108 + i, "White")
done(m)

m = U("SM_Bld_GateRoof", (19600, -200, 0))
m.b(19130, 20110, -320, 240, 400, 422, "White", "Roof")
m.b(19120, 20120, -330, -320, 392, 446, "Blue")
m.b(19120, 20120, 240, 250, 392, 446, "Blue")
m.b(19120, 19130, -320, 240, 392, 446, "Blue")
m.b(20110, 20120, -320, 240, 392, 446, "Blue")
m.text("İSKELE 2 · KONTROL", (19600, -331.5, 419), (0, -1), 34, "Sign", 3)
m.b(19750, 19860, -60, 40, 422, 492, "White", "Dark")
m.rod((19300, 60, 422), (19300, 60, 700), 3.5, "Rail")
m.rod((19260, 60, 640), (19340, 60, 640), 2, "Rail", 6)
for i in range(3):
    m.rod((19300, 60, 560 + i * 45), (19300 + 40 - i * 8, 60, 560 + i * 45), 1.5, "Rail", 6)
m.rod((20000, -290, 446), (20000, -290, 500), 3, "Rail", 6)
m.b(19970, 20030, -320, -260, 500, 512, "RedLamp")
done(m)

for o, at in OBS:
    export(o)
save("ch1_port")
if len(ARGS) > 1:
    for o, at in OBS:
        o.location = (at[0] / 100.0, -at[1] / 100.0, 0)
    preview(ARGS[1] + "_1.png", (112, 5, 18), (84, 38, 2), 28)
    preview(ARGS[1] + "_2.png", (116, -14, 11), (140, 10, 4), 26)
    preview(ARGS[1] + "_6.png", (124, -14, 3), (138, 0, 5), 26)
    preview(ARGS[1] + "_3.png", (188, 14, 4.5), (196, 0, 2.3), 24)
    for n in ("SM_Bld_CustomsOut", "SM_Bld_OfficeOut", "SM_Bld_OfficeTop"):
        bpy.data.objects[n].hide_render = True
    preview(ARGS[1] + "_4.png", (62, 24, 14), (82, 40, -1), 24)
    preview(ARGS[1] + "_5.png", (128, -4, 9), (143, 10, 1), 26)
print("PORT DONE", len(OBS))
