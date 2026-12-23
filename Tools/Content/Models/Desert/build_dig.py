# GDD §7.3 · what Helios brought to the dig (own models): the walking drill rig with its turning bit, mortar scaffolds, concrete server
# towers sunk into the sand, floodlight masts, pipes, the storeys of the pit scaffold and their wreck, the coolers of the Drill
# Colossus, the prototype vault crate, and the fast attack boat of the last scene.
# Vertex colour: R = soot / grease, G = sand, B = random per part.
# blender --background --factory-startup --python build_dig.py -- <out folder> [preview.png]
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Paint", "Steel", "Concrete", "Glow", "Wood", "Rubber"]
OBJ = {}
lerp = lambda a, b, t: a + (b - a) * t
pi = math.pi


def keep(p, **kw):
    OBJ[p.name] = p.done(**kw)


def frame(p, x0, x1, y0, y1, z0, z1, r, mat="Paint", braces=True):
    """Lattice box of tubes."""
    for x in (x0, x1):
        for y in (y0, y1):
            p.tube((x, y, z0), (x, y, z1), r, mat, 8)
    n = max(1, round((z1 - z0) / max(120, abs(x1 - x0))))
    for k in range(n + 1):
        z = lerp(z0, z1, k / n)
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            p.tube((*a, z), (*b, z), r * 0.6, mat, 6)
            if braces and k < n:
                z2 = lerp(z0, z1, (k + 1) / n); p.tube((*(a if k % 2 else b), z), (*(b if k % 2 else a), z2), r * 0.5, mat, 6)


def rail(p, a, b, z, n=None):
    L = math.dist(a, b); n = n or max(1, round(L / 160))
    for k in range(n + 1):
        t = k / n; x, y = lerp(a[0], b[0], t), lerp(a[1], b[1], t); p.tube((x, y, z), (x, y, z + 100), 2.4, "Paint", 6)
    for h in (52, 100):
        p.tube((*a, z + h), (*b, z + h), 2.6, "Paint", 6)
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); p.box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 8), (L, 3, 16), "Steel", ang)


def deck(p, x0, x1, y0, y1, z, rnd, t=8, hole=None):
    """Planks on steel beams."""
    y = y0
    while y < y1 - 2:
        w = min(rnd.uniform(24, 34), y1 - y)
        for a, b in (((x0, hole[0]), (hole[1], x1)) if hole and y + w > hole[2] and y < hole[3] else ((x0, x1),)):
            if b - a > 4:
                p.box(((a + b) / 2, y + w / 2, z - t / 2 + rnd.uniform(-0.8, 0.8)), (b - a - rnd.uniform(0, 6), w - 1.4, t), "Wood")
        y += w
    for k in range(4):
        x = lerp(x0 + 20, x1 - 20, k / 3); p.box((x, (y0 + y1) / 2, z - t - 7), (12, y1 - y0, 14), "Steel")


def stairs(p, x0, x1, y0, y1, z0, z1):
    """Solid flight of steps that rises along +x (closed wedge below: nothing gets stuck under it)."""
    n = max(2, round((z1 - z0) / 21)); d = (x1 - x0) / n
    for k in range(n):
        top = lerp(z0, z1, (k + 1) / n); p.box((x0 + d * (k + .5), (y0 + y1) / 2, top - 5), (abs(d) + 3, y1 - y0, 10), "Steel")
    p.hull([(x0, y, z0 - 4) for y in (y0 + 6, y1 - 6)] + [(x1, y, z0 - 4) for y in (y0 + 6, y1 - 6)] + [(x1, y, z1 - 12) for y in (y0 + 6, y1 - 6)], "Paint")
    for y in (y0 + 3, y1 - 3):
        p.tube((x0, y, z0 + 95), (x1, y, z1 + 95), 2.6, "Paint", 6)
        for k in range(4):
            t = k / 3; x, z = lerp(x0, x1, t), lerp(z0, z1, t); p.tube((x, y, z), (x, y, z + 95), 2.2, "Paint", 6)


def bit(name, r, h, turns=3.2):
    """Drill: a core with a screw and carbide teeth, tip down at z 0, shaft up."""
    p = Part(name, M); n = 90; prof = lambda z: r * min(1.0, 0.10 + (z / (h * 0.62)) ** 0.8)
    ring = [(0, 6), (h * .15, r * .18), (h * .5, r * .34), (h * .72, r * .36), (h, r * .30)]
    for (z0, r0), (z1, r1) in zip(ring, ring[1:]):
        p.tube((0, 0, z0), (0, 0, z1), r0, "Steel", 20, r1)
    P = []
    for i in range(n + 1):                                                      # the screw blade
        t = i / n; a = t * turns * 2 * pi; z = 14 + t * h * 0.78; R = prof(z); q = r * 0.05
        P.append([(math.cos(a) * rr, math.sin(a) * rr, zz) for rr, zz in ((R * .25, z - q * 1.4), (R, z - q * 0.4), (R, z + q * 0.4), (R * .25, z + q * 1.4))])
        if i % 3 == 0 and i:
            c = (math.cos(a) * R * 1.02, math.sin(a) * R * 1.02, z); p.box(c, (r * .14, r * .06, r * .11), "Paint", a, -0.5)
    V_ = [[p.vert(v, (0.3, 0, 0.5, 1)) for v in row] for row in P]
    for i in range(n):
        for k in range(4):
            p.face((V_[i][k], V_[i][(k + 1) % 4], V_[i + 1][(k + 1) % 4], V_[i + 1][k]), "Steel")
    p.face(V_[0], "Steel"); p.face(V_[-1], "Steel"); keep(p, bevel=0.0, angle=35, uv=2.0)


def rig():
    """Landmark: a drill rig on tracks, 1500 long, mast 3200 high. The bit turns under it (own mesh, at (0, 0, 0))."""
    p = Part("SM_Dig_DrillRig", M); rnd = random.Random(2)
    for s in (-1, 1):                                                           # tracks
        y = s * 560; p.hull([(x, y + d, z) for x, z in ((-720, 60), (-640, 8), (640, 8), (720, 60), (640, 190), (-640, 190)) for d in (-95, 95)], "Steel")
        for k in range(26):
            x = -620 + k * 49.6; p.box((x, y, 4), (40, 214, 12), "Rubber"); p.box((x, y, 194), (40, 214, 12), "Rubber")
        for k in range(7):
            p.tube((-540 + k * 180, y - s * 0 - 100, 84), (-540 + k * 180, y + 100, 84), 62, "Steel", 18)
        p.box((0, y, 250), (1300, 170, 90), "Paint")
        for x in (-520, 520):
            p.box((x, s * 330, 280), (150, 520, 110), "Paint")
    p.box((-420, 0, 330), (520, 1240, 90), "Paint"); p.box((520, 0, 330), (260, 1240, 90), "Paint"); p.box((0, 480, 330), (700, 280, 90), "Paint"); p.box((0, -480, 330), (700, 280, 90), "Paint")
    p.box((-480, 330, 520), (420, 420, 290), "Paint"); p.box((-480, 330, 678), (440, 440, 26), "Steel")        # engine house
    for k in range(7):
        p.box((-692, 180 + k * 50, 520), (8, 30, 200), "Steel")
    for k in range(3):
        p.tube((-600 + k * 90, 420, 680), (-600 + k * 90, 420, 900 + 30 * k), 20, "Steel", 12)
    p.box((-460, -340, 500), (300, 300, 250), "Paint"); p.box((-304, -340, 545), (12, 250, 120), "Glow"); p.box((-460, -492, 545), (220, 10, 110), "Glow")   # cab
    frame(p, -190, 190, -190, 190, 375, 3000, 22)                               # mast
    frame(p, -120, 120, -120, 120, 3000, 3260, 14); p.box((0, 0, 3010), (520, 520, 40), "Steel")
    for s in (-1, 1):
        p.tube((-420, s * 420, 375), (-130, s * 170, 2100), 26, "Paint", 10); p.tube((420, s * 420, 375), (130, s * 170, 2100), 26, "Paint", 10)
    p.tube((0, 0, 700), (0, 0, 2960), 62, "Steel", 18); p.box((0, 0, 1650), (330, 330, 260), "Paint"); p.box((0, 0, 1650), (350, 350, 40), "Steel")
    for k in range(4):
        a = k * pi / 2 + .4; p.path([(math.cos(a) * 60, math.sin(a) * 60, 2960), (math.cos(a) * 300, math.sin(a) * 300, 2500), (math.cos(a) * 260 - 200, math.sin(a) * 300, 700)], 9, "Rubber", 7)
    for x, y, z in ((210, 210, 2940), (-210, 210, 2940), (210, -210, 2940), (-210, -210, 2940), (0, 250, 1500), (0, -250, 1500)):
        p.box((x, y, z), (34, 34, 22), "Glow")
    rail(p, (640, -600), (640, 600), 375); rail(p, (-660, -610), (640, -610), 375)
    p.hull([(x, y, z) for x, z in ((640, 340), (640, 375), (1180, 0), (1100, 0)) for y in (-110, 110)], "Steel")
    keep(p, bevel=1.6, angle=35, uv=2.0)


def scaffold():
    """Mortar post: 700 x 700, floors at 330 and 660, two flights of steps, sandbags on top. The first flight climbs
    to +x along the south side, the second one turns the corner and climbs to +y along the east side: before 23.12.2026 it went back over
    the first one and left 66 cm of headroom, nobody could get up."""
    p = Part("SM_Dig_Scaffold", M); rnd = random.Random(3); H = 330
    for x in (-340, 0, 340):
        for y in (-340, 340):
            p.tube((x, y, 0), (x, y, 660), 5.5, "Paint", 8); p.box((x, y, 4), (34, 34, 8), "Steel")
    for z in (0, H):
        for y in (-340, 340):
            for x in (-340, 0):
                if not (y < 0):                                                 # no braces over the stairs
                    p.tube((x, y, z + 20), (x + 340, y, z + H - 20), 3.4, "Steel", 6)
            p.tube((-340, y, z + H - 16), (340, y, z + H - 16), 4.4, "Paint", 6)
        for x in (-340, 340):
            p.tube((x, -340, z + H - 16), (x, 340, z + H - 16), 4.4, "Paint", 6)
        p.tube((340, -340, z + 20), (340, 340, z + H - 20), 3.4, "Steel", 6)
    deck(p, -350, 350, -160, 350, H, rnd); deck(p, 226, 350, -350, -160, H, rnd); deck(p, -350, 166, -160, 350, 2 * H, rnd); deck(p, 166, 350, 226, 350, 2 * H, rnd)
    stairs(p, -420, 230, -345, -165, 0, H); q = Part("t", M)
    n = 16; y0, y1, x0, x1 = -170, 230, 172, 346                                 # second flight: along +y, solid wedge on the lower floor
    for k in range(n):
        top = lerp(H, 2 * H, (k + 1) / n); p.box(((x0 + x1) / 2, y0 + (k + .5) * (y1 - y0) / n, top - 5), (x1 - x0, (y1 - y0) / n + 3, 10), "Steel")
    p.hull([(x, y0, H - 2) for x in (x0 + 5, x1 - 5)] + [(x, y1, H - 2) for x in (x0 + 5, x1 - 5)] + [(x, y1, 2 * H - 12) for x in (x0 + 5, x1 - 5)], "Paint")
    p.tube((x0 - 3, y0, H + 95), (x0 - 3, y1, 2 * H + 95), 2.6, "Paint", 6)
    for k in range(4):
        t = k / 3; y, z = lerp(y0, y1, t), lerp(H, 2 * H, t); p.tube((x0 - 3, y, z), (x0 - 3, y, z + 95), 2.2, "Paint", 6)
    q.bm.free()
    for z in (H, 2 * H):
        rail(p, (-345, 345), (345, 345), z); rail(p, (345, -345), (345, 345), z); rail(p, (-345, -160), (-345, 345), z)
    rail(p, (-345, -156), (160, -156), 2 * H); rail(p, (226, -345), (345, -345), H); rail(p, (-345, -156), (-345, 345), H) if False else None
    for k in range(3):                                                          # sandbags towards the field (-x)
        for j in range(5 - k):
            p.box((-300 + rnd.uniform(-4, 4), -20 + (j + k * .5) * 62, 2 * H + 13 + k * 24), (42, 60, 26), "Rubber", rnd.uniform(-.08, .08), 0, 0, 0.86)
    p.tube((300, 300, 2 * H), (300, 300, 2 * H + 330), 6, "Paint", 8); p.box((286, 300, 2 * H + 330), (30, 90, 46), "Steel"); p.box((269, 300, 2 * H + 330), (6, 80, 36), "Glow")
    keep(p, bevel=0.8, angle=35, uv=1.4)


def tower():
    """Brutalist server tower: 1000 x 800, 4600 high, blind concrete with a slit of white light; stands in the sand (origin = sand level)."""
    p = Part("SM_Dig_HeliosTower", M); rnd = random.Random(5); B = lambda x0, x1, y0, y1, z0, z1, m="Concrete": p.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), m)
    B(-420, 420, -320, 320, -300, 4300); B(-520, -340, -400, 400, -300, 4600); B(340, 520, -400, 400, -300, 3900)
    for z in range(420, 4200, 540):
        B(-470, 470, -366, 366, z, z + 70)
    for s in (-1, 1):
        for x in (-250, -120, 120, 250):
            y0, y1 = sorted((s * 318, s * 352)); B(x - 26, x + 26, y0, y1, -300, 4300)
        y0, y1 = sorted((s * 318, s * 330)); B(-16, 16, y0, y1, 300, 4100, "Glow")
        for z in range(700, 4000, 540):
            y0, y1 = sorted((s * 320, s * 334)); B(-214, -156, y0, y1, z, z + 240, "Steel"); B(156, 214, y0, y1, z, z + 240, "Steel")
    for k in range(5):
        x = -440 + k * 20; p.tube((x, -300 + k * 150, 4580), (x, -300 + k * 150, 5000 + 160 * (k % 3)), 9 - k, "Steel", 8)
    p.tube((400, 0, 3900), (400, 0, 4150), 30, "Steel", 12); p.tube((400, 0, 4150), (330, 0, 4230), 20, "Steel", 20, 190)
    keep(p, bevel=5.0, angle=35, uv=4.0)


def mast():
    p = Part("SM_Dig_FloodMast", M); p.box((0, 0, 20), (130, 130, 40), "Concrete"); frame(p, -26, 26, -26, 26, 40, 780, 4.0, "Steel"); p.box((0, 0, 800), (40, 260, 14), "Steel")   # lamps look to +x
    for k in range(4):
        y = -96 + k * 64; p.box((20, y, 832), (26, 54, 44), "Steel", 0, 0.35); p.box((33, y, 827), (5, 46, 36), "Glow", 0, 0.35)
    keep(p, bevel=0.8, angle=35, uv=1.0)
    p = Part("SM_Dig_Pipes", M)                                                  # 1000 long along x, on supports
    for k, r in enumerate((26, 18, 18)):
        y = -50 + k * 52; p.tube((-500, y, 70), (500, y, 70), r, "Paint" if k == 0 else "Steel", 14)
        for x in (-498, 0, 498):
            p.tube((x - 6, y, 70), (x + 6, y, 70), r + 7, "Steel", 14)
    for x in (-330, 330):
        p.box((x, 0, 20), (40, 190, 44), "Concrete")
    keep(p, bevel=0.8, angle=35, uv=1.2)
    p = Part("SM_Dig_Barrier", M); p.hull([(x, y, z) for x in (-150, 150) for y, z in ((-34, 0), (34, 0), (-34, 18), (34, 18), (-13, 52), (13, 52), (-10, 104), (10, 104))], "Concrete")
    for k in range(4):
        p.box((-112 + k * 74, 0, 80), (34, 25, 16), "Paint", 0, 0, 0)
    keep(p, bevel=1.5, angle=35, uv=1.2)


def pit():
    """Storey of the pit scaffold: 900 x 900 x 340 (floor on top at 340), posts, crates to climb; three on top of each other."""
    p = Part("SM_Pit_Storey", M); rnd = random.Random(7)
    for x in (-430, 0, 430):
        for y in (-430, 0, 430):
            if x or y:
                p.tube((x, y, 0), (x, y, 334), 8, "Paint", 8); p.box((x, y, 5), (40, 40, 10), "Steel")
    for y in (-430, 430):
        p.tube((-430, y, 20), (0, y, 320), 4, "Steel", 6); p.tube((430, y, 20), (0, y, 320), 4, "Steel", 6)
    deck(p, -450, 450, -450, 450, 340, rnd, 10, (150, 440, -160, 160))
    for a, b in (((150, -160), (440, -160)), ((150, 160), (440, 160))):
        p.box(((a[0] + b[0]) / 2, a[1], 330), (290, 8, 20), "Steel")
    p.box((330, 0, 60), (150, 150, 120), "Paint"); p.box((330, 0, 122), (156, 156, 6), "Steel"); p.box((235, 0, 28), (60, 130, 56), "Wood")      # step up through the opening
    keep(p, bevel=0.9, angle=35, uv=1.4)
    p = Part("SM_Pit_Wreck", M)
    for k in range(46):
        a, r = rnd.random() * 6.28, rnd.random() ** 0.6 * 470; x, y = math.cos(a) * r, math.sin(a) * r; z = 10 + rnd.random() * 90 * (1 - r / 520); L = rnd.uniform(140, 430); t, u = rnd.random() * 6.28, rnd.uniform(-.25, .25)
        if k % 2:
            p.box((x, y, z), (L, rnd.uniform(24, 34), 8), "Wood", t, u, rnd.uniform(-.3, .3))
        else:
            d = (math.cos(t) * L / 2, math.sin(t) * L / 2, math.sin(u) * L / 2); p.tube((x - d[0], y - d[1], max(4, z - d[2])), (x + d[0], y + d[1], max(4, z + d[2])), 7, "Paint", 7)
    keep(p, bevel=0.0, angle=35, uv=1.4)
    p = Part("SM_Pit_Cooler", M)                                                 # looks along +x
    p.box((0, 0, 0), (34, 74, 104), "Steel"); p.box((14, 0, 0), (20, 60, 90), "Glow")
    for k in range(7):
        p.box((26, 0, -39 + k * 13), (8, 66, 4), "Paint", 0, 0.5)
    for s in (-1, 1):
        p.tube((0, s * 40, -46), (0, s * 40, 46), 7, "Steel", 10); p.box((26, s * 34, 0), (10, 6, 100), "Paint")
    keep(p, bevel=0.9, angle=35, uv=0.6)


def boat():
    """Fast attack boat, 2000 long (bow +x), origin at the water line."""
    p = Part("SM_Boat_Attack", M); rnd = random.Random(9); st = []
    for x, w, z0, z1 in ((-1000, 210, -70, 120), (-900, 235, -85, 122), (-400, 250, -95, 128), (200, 238, -95, 146), (600, 176, -80, 176), (850, 96, -40, 204), (985, 14, 60, 224)):
        st.append((x, [(-w, z1), (-w * 0.93, z1 - 74), (-w * 0.62, z0 + 34), (0, z0), (w * 0.62, z0 + 34), (w * 0.93, z1 - 74), (w, z1)]))
    p.loft(st, "Paint", caps=True)
    for (x0, w0, z0), (x1, w1, z1) in zip([(a, r[-1][0], r[-1][1]) for a, r in st], [(a, r[-1][0], r[-1][1]) for a, r in st][1:]):
        for s in (-1, 1):
            p.tube((x0, s * w0, z0 + 4), (x1, s * w1, z1 + 4), 9, "Rubber", 8)
    p.box((-240, 0, 132), (1420, 400, 8), "Steel")                               # deck
    p.hull([(x, y, z) for x, z, w in ((-60, 134, 170), (-60, 370, 140), (190, 370, 132), (330, 250, 150), (420, 146, 160)) for y in (-w, w)], "Paint")   # cabin
    p.hull([(x, y, z) for x, z, w in ((196, 362, 124), (326, 252, 140), (202, 368, 124), (336, 256, 140)) for y in (-w, w)], "Glow")
    for s in (-1, 1):
        for x in (-10, 90):
            p.box((x, s * 156, 300), (80, 40, 70), "Glow")
    p.box((60, 0, 380), (300, 300, 18), "Steel"); frame(p, 10, 60, -25, 25, 388, 620, 4, "Steel"); p.box((36, 0, 628), (24, 150, 16), "Steel"); p.tube((36, 0, 620), (36, 0, 760), 2, "Steel", 6)
    p.tube((560, 0, 176), (560, 0, 214), 46, "Steel", 14); p.box((566, 0, 240), (90, 60, 50), "Steel"); p.tube((600, 0, 246), (770, 0, 252), 6, "Steel", 10)            # deck gun
    for s in (-1, 1):
        a, b = (-930, s * 200), (-90, s * 236); rail(p, a, b, 136, 6); p.box((-560, s * 150, 164), (260, 60, 56), "Wood")
    p.box((-860, 0, 190), (150, 300, 110), "Steel"); p.box((-300, 40, 168), (120, 90, 64), "Paint"); p.box((-700, -60, 160), (90, 60, 50), "Paint")
    keep(p, bevel=1.4, angle=35, uv=2.0)


def vault():
    """Prototype vault: a heavy crate 260 x 140 x 120; the lid is its own mesh (hinge at the origin, on the back edge)."""
    p = Part("SM_Vault_Crate", M); p.box((0, 0, 14), (280, 160, 28), "Steel")
    for a, b in (((0, -66, 70), (260, 10, 100)), ((0, 66, 70), (260, 10, 100)), ((-126, 0, 70), (10, 130, 100)), ((126, 0, 70), (10, 130, 100)), ((0, 0, 34), (250, 130, 8))):
        p.box(a, b, "Paint")
    for s in (-1, 1):
        for x in (-92, 92):
            p.box((x, s * 74, 70), (22, 10, 84), "Steel")
        p.box((0, s * 72.5, 96), (120, 3, 6), "Glow")
    p.box((0, 0, 60), (200, 40, 12), "Rubber"); keep(p, bevel=1.4, angle=35, uv=1.0)
    p = Part("SM_Vault_Lid", M); p.box((0, -70, 9), (266, 146, 18), "Paint"); p.box((0, -70, 21), (180, 90, 8), "Steel"); p.box((0, -70, 26), (70, 30, 3), "Glow")
    for x in (-92, 92):
        p.box((x, -70, 12), (24, 152, 22), "Steel")
    keep(p, bevel=1.2, angle=35, uv=1.0)
    p = Part("SM_Holo_Table", M); p.tube((0, 0, 0), (0, 0, 14), 70, "Steel", 8); p.tube((0, 0, 14), (0, 0, 80), 34, "Paint", 8, 52); p.tube((0, 0, 80), (0, 0, 94), 84, "Steel", 8, 78); p.tube((0, 0, 92), (0, 0, 96), 60, "Glow", 24); keep(p, bevel=1.0, angle=35, uv=1.0)
    p = Part("SM_Beam_Tube", M); p.tube((0, 0, 0), (100, 0, 0), 50, "Glow", 20); keep(p, angle=60, uv=0)


def door(name, W, H, T=70.0):
    """Blast door slab, W wide (y), H high, built at full size and scaled into the 100 cm cube that AAegisArenaDoor stretches again."""
    p = Part(name, M); w, h = W / 2, H / 2; B = lambda y0, y1, z0, z1, x, m, r=0.0: [p.box((s * x / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x, y1 - y0, z1 - z0), m, 0, 0, r) for s in (-1, 1)]
    p.box((0, 0, 0), (30, W, H), "Steel")
    B(-w, -w + 46, -h, h, T / 2, "Steel"); B(w - 46, w, -h, h, T / 2, "Steel"); B(-w, w, h - 44, h, T / 2, "Steel"); B(-w, w, -h, -h + 60, T / 2, "Steel"); B(-13, 13, -h, h, T / 2 - 4, "Steel")
    n = max(2, round(H / 190))
    for k in range(1, n):
        z = lerp(-h, h, k / n); B(-w, w, z - 13, z + 13, T / 2 - 6, "Steel")
    for k in range(n):                                                          # painted plates in the frame, worn, with bolts
        z0, z1 = lerp(-h, h, k / n) + 26, lerp(-h, h, (k + 1) / n) - 26
        if k == 0: z0 += 40
        if k == n - 1: z1 -= 26
        for a, b in ((-w + 62, -26), (26, w - 62)):
            B(a, b, z0, z1, 23, "Paint")
            for y in (a + 14, b - 14):
                for z in (z0 + 14, z1 - 14):
                    for s in (-1, 1): p.tube((s * 22, y, z), (s * 27, y, z), 5, "Steel", 6)
    R = min(W, H) * 0.17
    for s in (-1, 1):                                                           # lock wheel over the seam, light strips beside it
        p.tube((s * 20, 0, 0), (s * (T / 2 - 1), 0, 0), R, "Steel", 28); p.tube((s * (T / 2 - 1), 0, 0), (s * (T / 2), 0, 0), R * 0.30, "Paint", 24)
        for k in range(32):                                                     # a thin ring of light, not a lit disc (it read as a white ball)
            c0, c1 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
            p.hull([(s * x, math.cos(c) * R * r, math.sin(c) * R * r) for x in (T / 2 - 1, T / 2) for c in (c0, c1) for r in (0.44, 0.49)], "Glow")
        for a in range(0, 360, 60):
            y, z = math.cos(math.radians(a)) * R * 0.78, math.sin(math.radians(a)) * R * 0.78; p.tube((s * (T / 2 - 1), y, z), (s * (T / 2), y, z), R * 0.09, "Paint", 8)
        for y in (-w + 23, w - 23): p.box((s * (T / 2 - 0.5), y, 0), (1.0, 9, H * 0.62), "Glow")
    keep(p, bevel=1.2, angle=35, uv=1.4)                                        # bevels and UVs at full size, then into the cube
    for q in OBJ[name].data.vertices: q.co.x /= T / 100; q.co.y /= W / 100; q.co.z /= H / 100


bit("SM_Dig_DrillBit", 330, 760); bit("SM_Pool_Drill", 250, 900, 3.6)
rig(); scaffold(); tower(); mast(); pit(); boat(); vault(); door("SM_Blast_Door_Big", 960, 760); door("SM_Blast_Door", 520, 420)
if args[0] != "-":
    for o in OBJ.values():
        export(o, args[0])
if len(args) > 1:
    T = {"Paint": ((0.62, 0.34, 0.05), (0.6, 0.35, 0.18)), "Steel": ((0.12, 0.12, 0.13), (0.2, 0.2, 0.2)), "Concrete": ((0.35, 0.33, 0.31), (0.6, 0.4, 0.2)), "Glow": ((0.8, 0.95, 1.0), (1, 1, 1)), "Wood": ((0.33, 0.22, 0.13), (0.3, 0.2, 0.1)), "Rubber": ((0.03, 0.03, 0.03), (0.1, 0.1, 0.1))}
    s = args[1].replace(".png", "_%d.png"); O = OBJ
    view([(O["SM_Dig_DrillRig"], 0, 0, 0, 0), (O["SM_Dig_DrillBit"], 0, 0, 0, 0), (O["SM_Dig_HeliosTower"], 1800, 2600, 0, 0)], s % 1, (2300, -2700, 300), (0, 300, 1250), tint=T, lens=22)
    view([(O["SM_Dig_Scaffold"], 0, 0, 0, 0), (O["SM_Dig_FloodMast"], 600, 500, 0, 200), (O["SM_Dig_Barrier"], -600, -300, 0, 40), (O["SM_Dig_Pipes"], 200, 800, 0, 0)], s % 2, (-1050, -900, 420), (0, 0, 360), lens=22)
    view([(O["SM_Pit_Storey"], 0, 0, 340 * k, 0) for k in range(1)] + [(O["SM_Pit_Wreck"], 1100, 0, 0, 0)], s % 3, (-500, -1100, 420), (450, 100, 120), lens=22)
    view([(O["SM_Boat_Attack"], 0, 0, 0, 0)], s % 4, (900, -1500, 600), (-60, 0, 150), lens=24)
    view([(O["SM_Vault_Crate"], 0, 0, 0, 0), (O["SM_Vault_Lid"], 0, 72, 120, 0), (O["SM_Holo_Table"], 300, 60, 0, 0), (O["SM_Pit_Cooler"], -260, 0, 80, 230)], s % 5, (-100, -420, 260), (20, 0, 60), lens=24)
    view([(O["SM_Pool_Drill"], 0, 0, 0, 0)], s % 6, (-900, -700, 500), (0, 0, 400), lens=24)
    view([(O["SM_Blast_Door_Big"], 0, 0, 0, 0), (O["SM_Blast_Door"], 0, 130, 0, 0)], s % 7, (-230, -30, 30), (0, 65, 0), tint=T, lens=24)
