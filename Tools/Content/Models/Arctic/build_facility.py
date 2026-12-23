# GDD §21.11 · what stands inside the glacier facility of Chapter 2 (own models, SM_FW_*): chillers, pumps, dewars and cabinets of the cooling
# tunnels; the laboratory of the pod hall; spare blades and housings of the turbine gallery; trucks and masts of the yard; the control room.
# Front = +x, on the floor (z 0) unless the comment says "hangs". Materials: MI_FW_* (Tools/Content/setup_facility_kit.py).
# blender --background --factory-startup --python build_facility.py -- <out folder or -> [preview.png] [function names]
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]; ONLY = args[2] if len(args) > 2 else ""
bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Paint", "White", "Dark", "Metal", "Glass", "Trim", "Cloth", "Glow", "Cold", "Ice"]
OBJ = {}; pi = math.pi
lerp = lambda a, b, t: a + (b - a) * t


def part(n): return Part("SM_FW_" + n, M)
def keep(p, bevel=.8, angle=35, uv=1.2): OBJ[p.name] = p.done(bevel=bevel, angle=angle, uv=uv)


def fan(p, x, y, z, r, d=8):
    """grille on a wall that looks to +x"""
    p.tube((x - 2, y, z), (x + 1, y, z), r + 9, "Metal", 28); p.tube((x + 1, y, z), (x + 1.8, y, z), r, "Dark", 28)
    for k in range(5): a = k * 2 * pi / 5 + .3; p.box((x + 2.6, y + math.cos(a) * r * .5, z + math.sin(a) * r * .5), (1.2, r * .86, r * .3), "Metal", 0, 0, a)
    for q in (.36, .62, .88):
        n = 24; pts = [(x + d, y + math.cos(2 * pi * i / n) * r * q, z + math.sin(2 * pi * i / n) * r * q) for i in range(n + 1)]; p.path(pts, .9, "Metal", 4)
    for k in range(4): a = k * pi / 4; p.tube((x + d, y + math.cos(a) * r, z + math.sin(a) * r), (x + d, y - math.cos(a) * r, z - math.sin(a) * r), 1.1, "Metal", 5)
    p.tube((x + 2, y, z), (x + d + 2, y, z), r * .14, "Trim", 14)


def wheel(p, c, r, axis=(1, 0, 0), mat="Trim"):
    a = Vector(axis).normalized(); u = a.cross(Vector((0, 0, 1)) if abs(a.z) < .9 else Vector((1, 0, 0))).normalized(); v = a.cross(u); c = Vector(c); n = 16
    ring = [tuple(c + (u * math.cos(2 * pi * i / n) + v * math.sin(2 * pi * i / n)) * r) for i in range(n + 1)]; p.path(ring, r * .1, mat, 6)
    for k in range(3): t = k * pi / 3; p.tube(tuple(c + (u * math.cos(t) + v * math.sin(t)) * r), tuple(c - (u * math.cos(t) + v * math.sin(t)) * r), r * .07, mat, 5)
    p.tube(tuple(c - a * r * .7), tuple(c + a * r * .15), r * .16, "Metal", 8)


def flange(p, c, axis, r, mat="Metal"):
    a = Vector(axis).normalized(); c = Vector(c); p.tube(tuple(c - a * 3), tuple(c + a * 3), r * 1.45, mat, 16)
    u = a.cross(Vector((0, 0, 1)) if abs(a.z) < .9 else Vector((1, 0, 0))).normalized(); v = a.cross(u)
    for k in range(8): t = 2 * pi * k / 8; q = c + (u * math.cos(t) + v * math.sin(t)) * r * 1.24; p.tube(tuple(q - a * 4.6), tuple(q + a * 4.6), r * .09, "Dark", 6)


def pipe(p, pts, r, mat="Paint", ends=True, n=16):
    """pipe with elbows (balls) and flanges"""
    p.path(pts, r, mat, n)
    for q in pts[1:-1]: p.hull([tuple(Vector(q) + Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))) * r * 1.04) for a in [pi * i / 7 for i in range(8)] for b in [2 * pi * j / 12 for j in range(12)]], mat)
    if ends:
        for a, b in ((pts[0], pts[1]), (pts[-1], pts[-2])): flange(p, a, Vector(b) - Vector(a), r)


def lights(p, x, y, z, n, dy=5, mat="Cold", dz=0):
    for k in range(n): p.box((x, y + k * dy, z + k * dz), (1.4, 2.4, 2.4), mat)


def louvre(p, x, y0, y1, z0, z1, n, mat="Metal"):
    p.box((x - .6, (y0 + y1) / 2, (z0 + z1) / 2), (1.2, y1 - y0, z1 - z0), "Dark")
    for k in range(n): p.box((x + 1.4, (y0 + y1) / 2, z0 + (k + .5) * (z1 - z0) / n), (4, y1 - y0, 1.2), mat, 0, .6)


def screen(p, c, w, h, yaw=0.0, pitch=0.0, mat="Cold", rows=5, seed=1):
    """display that looks to +x (yaw turns it): frame, dark glass, lines of light"""
    rnd = random.Random(seed); cy, sy = math.cos(yaw), math.sin(yaw); p.box(c, (4, w, h), "Dark", yaw, pitch)
    f = lambda dx, dy, dz: (c[0] + dx * cy - dy * sy, c[1] + dx * sy + dy * cy, c[2] + dz)
    p.box(f(2.2, 0, 0), (.8, w - 4, h - 4), "Glass", yaw, pitch)
    for k in range(rows):
        l = rnd.uniform(.25, .8) * (w - 10); z = (h - 10) * (.5 - (k + .5) / rows); p.box(f(2.9 + math.sin(-pitch) * z * 0, -(w - 10) / 2 + l / 2, z), (.5, l, min(3, h / rows * .3)), mat, yaw, pitch)


def tunnels():
    p = part("Chiller"); p.box((0, 0, 172), (210, 430, 300), "Paint"); p.box((0, 0, 11), (190, 410, 22), "Dark"); p.box((0, 0, 326), (222, 442, 12), "Metal")
    for y in (-108, 108): fan(p, 106, y, 208, 82)
    louvre(p, 106, -200, -20, 40, 100, 7); p.box((107, 92, 70), (4, 170, 66), "White"); screen(p, (110, 60, 78), 46, 30, rows=4); lights(p, 110, 100, 88, 6, 8); lights(p, 110, 100, 72, 4, 8, "Glow")
    [p.box((0, y, 172), (214, 6, 304), "Metal") for y in (-212, 0, 212)]; pipe(p, [(-40, -150, 332), (-40, -150, 384), (-40, 260, 384), (-40, 260, 6)], 15, "White"); pipe(p, [(30, -150, 332), (30, -150, 362), (30, 292, 362), (30, 292, 6)], 11, "Trim")
    p.box((108, 0, 316), (2, 400, 8), "Trim"); keep(p, 1.4)
    p = part("Pump"); p.box((0, 0, 9), (150, 380, 18), "Metal"); [p.box((x, y, 30), (30, 60, 26), "Dark") for x in (-30, 30) for y in (-120, 60)]                             # motor, coupling, volute
    p.tube((0, -160, 86), (0, -20, 86), 46, "Trim", 24); [p.tube((0, -150 + k * 13, 86), (0, -145 + k * 13, 86), 51, "Trim", 24) for k in range(10)]; p.tube((0, -176, 86), (0, -160, 86), 40, "Dark", 24); p.box((0, -90, 142), (50, 44, 24), "Metal")
    p.tube((0, -20, 86), (0, 34, 86), 12, "Metal", 14); p.box((0, 8, 104), (50, 44, 8), "Trim"); p.tube((0, 34, 86), (0, 104, 86), 62, "Paint", 28); p.tube((0, 104, 86), (0, 118, 86), 40, "Metal", 24)
    pipe(p, [(0, 118, 86), (0, 190, 86), (0, 190, 300)], 24, "White"); pipe(p, [(0, 70, 140), (0, 70, 300)], 20, "White"); wheel(p, (34, 190, 180), 26); wheel(p, (30, 70, 210), 22)
    for y, z in ((70, 176), (150, 86)): p.tube((26 if y == 70 else 0, y, z if y == 70 else 114), (36 if y == 70 else 0, y, z if y == 70 else 126), 11, "White", 16)
    pipe(p, [(-60, -170, 26), (-60, 170, 26)], 6, "Metal", False); keep(p, 1.0)
    p = part("Dewar"); p.tube((0, 0, 70), (0, 0, 420), 105, "White", 36); p.hull([(math.cos(a) * r, math.sin(a) * r, z) for r, z in ((105, 420), (92, 446), (60, 466), (20, 474)) for a in [2 * pi * k / 32 for k in range(32)]], "White")
    p.hull([(math.cos(a) * r, math.sin(a) * r, z) for r, z in ((105, 72), (90, 48), (50, 32)) for a in [2 * pi * k / 32 for k in range(32)]], "White"); [p.box((math.cos(a) * 92, math.sin(a) * 92, 45), (22, 16, 90), "Metal", a) for a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)]
    for z in (110, 260, 400): p.tube((0, 0, z), (0, 0, z + 9), 107.5, "Metal", 36)
    p.box((104, 0, 330), (6, 90, 34), "Trim"); p.tube((103, 0, 200), (112, 0, 200), 20, "Metal", 20); p.tube((112, 0, 200), (113, 0, 200), 16, "White", 20); p.box((114, 4, 204), (1, 14, 2), "Trim", 0, 0, .7)
    pipe(p, [(0, 0, 474), (0, 0, 520), (150, 0, 520), (150, 0, 6)], 9, "Metal"); wheel(p, (150, -14, 128), 17, (0, -1, 0)); [p.tube((128 + k * 3, 60, 40 + k * 0), (128 + k * 3, 60, 41), 1, "Metal", 4) for k in range(1)]
    [p.tube((-112, y, 60), (-112, y, 470), 3, "Metal", 6) for y in (-22, 22)]; [p.tube((-112, -22, 80 + k * 32), (-112, 22, 80 + k * 32), 2, "Metal", 5) for k in range(12)]
    rnd = random.Random(5); [p.tube((math.cos(a) * 106, math.sin(a) * 106, 112 - rnd.uniform(0, 4)), (math.cos(a) * 107, math.sin(a) * 107, 112 - rnd.uniform(14, 52)), rnd.uniform(2, 4.5), "Ice", 6, .3) for a in [rnd.uniform(0, 2 * pi) for _ in range(44)]]; keep(p, .8)
    p = part("Cabinets"); rnd = random.Random(6)                                                 # four cabinets, one door open
    for k in range(4):
        y = -141 + k * 94; p.box((0, y, 112), (62, 92, 212), "Paint"); p.box((0, y, 4), (56, 88, 8), "Dark")
        if k == 2:
            p.box((31.4, y, 112), (1, 82, 196), "Dark"); p.box((68, y - 45, 112), (74, 3, 200), "Paint", .12); [p.box((34, y - 26 + j * 13, 60 + i * 34), (6, 10, 24), rnd.choice(["Metal", "White", "Trim"])) for i in range(5) for j in range(5)]
            [p.path([(35, y - 30 + j * 11, 40), (44 + rnd.uniform(0, 10), y - 30 + j * 11, 60), (38, y - 26 + j * 10, 190)], 1.1, rnd.choice(["Trim", "Dark", "Metal"]), 5) for j in range(6)]
        else:
            p.box((32, y, 112), (3, 84, 200), "White" if k == 1 else "Paint"); p.box((35, y + 34, 116), (4, 4, 22), "Metal"); louvre(p, 34, y - 30, y + 30, 26, 52, 5); p.box((34, y - 4, 176), (2, 56, 28), "Dark"); lights(p, 35.6, y - 26, 180, 5, 9); lights(p, 35.6, y - 26, 168, 3, 9, "Glow")
    p.box((0, 0, 221), (66, 380, 8), "Metal"); [pipe(p, [(-8, y, 222), (-8, y, 330)], 5, "Metal", False, 10) for y in (-150, -130, -20, 60, 140)]; keep(p, .8)
    p = part("Manifold")                                                                         # valves on a frame along a wall, 520 long (y)
    [p.box((-20, y, 130), (10, 12, 260), "Metal") for y in (-250, 0, 250)]; [p.box((-20, 0, z), (10, 512, 10), "Metal") for z in (60, 250)]
    pipe(p, [(14, -262, 74), (14, 262, 74)], 20, "White", True, 20); pipe(p, [(14, -262, 216), (14, 262, 216)], 17, "Trim", True, 20)
    for k in range(5): y = -200 + k * 100; pipe(p, [(14, y, 92), (14, y, 200)], 10, "Metal", False); flange(p, (14, y, 104), (0, 0, 1), 10); flange(p, (14, y, 188), (0, 0, 1), 10); p.box((14, y, 146), (30, 26, 34), "Paint"); wheel(p, (46, y, 146), 21)
    for k in range(4): y = -150 + k * 100; p.tube((14, y, 232), (14, y, 250), 3, "Metal", 6); p.tube((10, y, 260), (18, y, 260), 13, "Metal", 16); p.tube((18, y, 260), (19, y, 260), 10.5, "White", 16)
    keep(p, .6)
    p = part("Forklift"); p.box((-30, 0, 62), (190, 104, 60), "Trim"); p.box((-104, 0, 84), (50, 108, 92), "Dark"); p.box((-26, 0, 98), (70, 90, 18), "Dark"); p.box((-62, 0, 128), (14, 60, 62), "Cloth", 0, -.12); p.box((-34, 0, 112), (54, 58, 12), "Cloth")
    [p.tube((x, s * 40, 32), (x, s * 60, 32), 32, "Dark", 22) for x in (40, -90) for s in (-1, 1)]; [p.tube((x, s * 59, 32), (x, s * 62, 32), 15, "Metal", 14) for x in (40, -90) for s in (-1, 1)]
    for s in (-1, 1): p.tube((44, s * 48, 90), (20, s * 46, 214), 4, "Metal", 8); p.tube((-100, s * 48, 128), (-92, s * 46, 214), 4, "Metal", 8); p.box((78, s * 30, 130), (12, 12, 250), "Metal"); p.box((112, s * 28, 14), (112, 14, 5), "Metal"); p.box((62, s * 40, 96), (4, 16, 16), "Glow")
    p.box((-36, 0, 217), (134, 104, 6), "Dark"); [p.box((-86 + k * 20, 0, 222), (5, 96, 5), "Metal") for k in range(6)]; [p.box((78, 0, z), (10, 72, 12), "Metal") for z in (30, 130, 250)]; p.box((90, 0, 44), (6, 92, 10), "Metal"); p.box((90, 0, 88), (6, 92, 8), "Metal"); [p.box((90, y, 66), (4, 5, 50), "Metal") for y in (-40, -14, 14, 40)]
    p.tube((14, 0, 100), (4, 0, 134), 3, "Dark", 8); wheel(p, (2, 0, 138), 17, (-.3, 0, 1), "Dark"); p.tube((-60, 30, 220), (-60, 30, 234), 7, "Glow", 12); keep(p, 1.4)
    p = part("Crates"); rnd = random.Random(8); p.box((0, 0, 7), (190, 250, 14), "Dark")            # insulated transport crates on a pallet
    for x, y, z, sx, sy, sz, a in ((-40, -60, 60, 100, 118, 92, .02), (-38, 62, 60, 100, 116, 92, -.03), (52, -58, 44, 76, 110, 60, .05), (50, 58, 44, 76, 112, 60, 0), (-40, -10, 142, 96, 124, 70, .12)):
        p.box((x, y, z), (sx, sy, sz), "White", a); [p.box((x, y, z + s * sz * .32), (sx + 3, sy + 3, 5), "Metal", a) for s in (-1, 1)]; p.box((x + sx / 2 + .5, y, z), (2, sy * .5, sz * .24), "Trim", a); [p.box((x + sx / 2 + 1.5, y + s * sy * .36, z + sz * .18), (3, 8, 14), "Dark", a) for s in (-1, 1)]; lights(p, x + sx / 2 + 1.6, y - 6, z + sz * .02, 3, 6)
    keep(p, 2.0)
    p = part("Barrier"); p.hull([(x, y, z) for y in (-150, 150) for x, z in ((-36, 0), (36, 0), (36, 14), (18, 40), (12, 112), (-12, 112), (-18, 40), (-36, 14))], "Paint")   # cover, 300 long (y)
    [p.box((14.5, y, 82), (2, 34, 20), "Trim", 0, .1) for y in (-104, -34, 36, 106)]; p.box((0, 0, 114), (20, 296, 5), "Metal"); keep(p, 2.0)
    p = part("Lockers"); rnd = random.Random(9)
    for k in range(6):
        y = -150 + k * 60; o = k in (1, 4); p.box((-26, y, 105), (4, 58, 206), "Metal"); [p.box((0, y + s * 29, 105), (54, 2, 206), "Metal") for s in (-1, 1)]; [p.box((0, y, z), (54, 58, 3), "Metal") for z in (3, 176, 207)]
        if o:
            p.box((26 + 26 * math.sin(1.2), y - 28 + 28 * .28, 105), (2, 54, 200), "White", -1.2); p.tube((0, y - 26, 168), (0, y + 26, 168), 1.5, "Metal", 6)
            p.hull([(dx, y + dy, z) for z, w, d in ((160, 14, 8), (146, 21, 11), (90, 20, 12), (62, 22, 12)) for dx in (-d, d) for dy in (-w, w)], "Cloth"); [p.box((6, y + s * 11, 14), (34, 13, 20), "Dark") for s in (-1, 1)]; p.hull([(dx * 15, y + dy * 13, 192 + dz * 13) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, .6)], "Trim")
        else: p.box((27, y, 105), (2, 55, 201), "White"); p.box((29, y + 20, 108), (3, 3, 16), "Dark"); louvre(p, 28.6, y - 16, y + 16, 170, 190, 4, "White"); p.box((28.6, y - 6, 158), (1, 24, 8), "Dark")
    keep(p, .5)
    p = part("Fallen"); rnd = random.Random(10)                                                    # a duct that came down with ceiling plates
    for k in range(4): a = .16 + .05 * k; p.box((-190 + k * 118, 10 * math.sin(k * 2.1), 60 + (3 - k) * 26), (114, 92, 66), "Metal", .06 * math.sin(k * 3), a * (1 if k < 3 else .3), .1 * math.sin(k)); p.box((-134 + k * 118, 10 * math.sin(k * 2.1), 46 + (3 - k) * 26), (6, 102, 76), "Paint", 0, a)
    for _ in range(16): s = rnd.uniform(26, 84); p.box((rnd.uniform(-260, 260), rnd.uniform(-150, 150), rnd.uniform(3, 12)), (s, s * rnd.uniform(.5, 1), 5), rnd.choice(["White", "Paint", "Metal"]), rnd.uniform(0, 3), rnd.uniform(-.25, .25), rnd.uniform(-.25, .25))
    for _ in range(9): x, y = rnd.uniform(-220, 200), rnd.uniform(-90, 90); p.path([(x, y, 6), (x + rnd.uniform(-50, 50), y + rnd.uniform(-40, 40), rnd.uniform(20, 60)), (x + rnd.uniform(-90, 90), y + rnd.uniform(-70, 70), 5)], 2, "Dark", 5)
    keep(p, .8)
    p = part("Cables"); rnd = random.Random(12)
    for j in range(5): ph = rnd.uniform(0, 6); p.path([(-400 + k * 40, -16 + j * 8 + 9 * math.sin(k * .55 + ph), 4 + (3 if (k + j) % 5 == 0 else 0)) for k in range(21)], 3.6, ["Dark", "Dark", "Trim", "Metal", "Dark"][j], 6)
    p.box((60, 44, 24), (78, 50, 48), "Paint"); lights(p, 60, 70, 34, 1); [p.box((36 + k * 16, 69.6, 34), (6, 2, 6), "Cold") for k in range(4)]; [p.hull([(x + dx, dy, z) for dx, z in ((-24, 0), (24, 0), (10, 11), (-10, 11)) for dy in (-36, 36)], "Trim") for x in (-300, 300)]; keep(p, .4)
    p = part("Icicles"); rnd = random.Random(13)                                                   # hangs from z 0, 600 long (y)
    for _ in range(95): y = rnd.uniform(-300, 300); x = rnd.gauss(0, 16); L = rnd.uniform(18, 60) + 150 * rnd.random() ** 4; r = 2.5 + L * .055; p.tube((x, y, 4), (x + rnd.uniform(-2, 2), y + rnd.uniform(-2, 2), -L), r, "Ice", 7, .3)
    for k in range(26): y = -300 + k * 24; p.hull([(rnd.gauss(0, 1) * 9 + dx * 22, y + dy * 20, 5 - (dz * rnd.uniform(6, 15))) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (0, 1)], "Ice")
    keep(p, 0, 60)


def laboratory():
    p = part("RobotArm")                                                                         # on a plinth, reaches 420 up and 330 forward
    p.box((0, 0, 14), (210, 210, 28), "Metal"); p.tube((0, 0, 28), (0, 0, 70), 78, "Dark", 28); p.tube((0, 0, 70), (0, 0, 128), 64, "White", 28); [p.box((0, s * 48, 168), (90, 20, 120), "White") for s in (-1, 1)]; p.tube((0, -66, 190), (0, 66, 190), 42, "Trim", 26)
    a, b, c = Vector((0, 0, 190)), Vector((-70, 0, 430)), Vector((190, 0, 520))
    d = (b - a).normalized(); q = Vector((d.z, 0, -d.x)); p.hull([tuple(o + q * u * w + Vector((0, v * 24, 0))) for o, w in ((a, 32), (b, 25)) for u in (-1, 1) for v in (-1, 1)], "White"); p.box(tuple((a + b) / 2 + q * 31), (5, 26, 170), "Trim", 0, math.atan2(d.x, d.z)); p.tube(tuple(b - Vector((0, 46, 0))), tuple(b + Vector((0, 46, 0))), 34, "Dark", 24)
    p.tube(tuple(a + Vector((-54, 0, 0))), tuple(lerp(a, b, .7) - q * 34), 8, "Metal", 10); d = (c - b).normalized(); p.tube(tuple(b), tuple(c), 27, "White", 22, 19); p.tube(tuple(lerp(b, c, .35)), tuple(lerp(b, c, .42)), 30, "Trim", 22); p.tube(tuple(c - Vector((0, 26, 0))), tuple(c + Vector((0, 26, 0))), 22, "Dark", 20)
    e = c + Vector((44, 0, -76)); p.tube(tuple(c), tuple(e), 15, "White", 16); p.tube(tuple(e), tuple(e + Vector((0, 0, -14))), 26, "Metal", 20)
    for k in range(3): t = 2 * pi * k / 3; w = Vector((math.cos(t), math.sin(t), 0)); p.path([tuple(e + w * 20 + Vector((0, 0, -14))), tuple(e + w * 36 + Vector((0, 0, -48))), tuple(e + w * 22 + Vector((0, 0, -86)))], 5, "Metal", 8)
    p.path([(-40, 30, 120), (-74, 36, 230), (-104, 32, 380), (-70, 34, 470), (40, 30, 500), (170, 26, 520)], 5, "Dark", 8); [p.tube((math.cos(t) * 84, math.sin(t) * 84, 28), (math.cos(t) * 84, math.sin(t) * 84, 33), 5, "Metal", 6) for t in [2 * pi * k / 8 for k in range(8)]]; lights(p, 62, -10, 110, 5, 5); keep(p, 1.4)
    p = part("Console")                                                                         # island with desks on both long sides, 320 long (y)
    p.box((0, 0, 44), (130, 310, 88), "White"); p.box((0, 0, 4), (120, 300, 8), "Dark"); p.box((0, 0, 91), (156, 326, 6), "Metal"); p.box((0, 0, 118), (24, 300, 50), "Dark")
    for s in (-1, 1):
        for k in range(3): y = -104 + k * 104; screen(p, (s * 18, y, 146), 88, 54, 0 if s > 0 else pi, 0, "Cold" if k != 1 else "Glow", 7, k * 3 + s); p.box((s * 54, y, 95), (24, 58, 3), "Dark"); [p.box((s * 54, y - 24 + j * 8, 97), (18, 6, 1.4), "Metal") for j in range(7)]
        p.box((s * 65.6, 0, 40), (2, 290, 4), "Cold")
    for y, x in ((-60, 52), (70, -50)): p.tube((x, y, 94), (x, y, 104), 4, "White", 12); p.box((x + 8, y + 22, 95), (20, 15, 1), "White", .3)
    keep(p, 1.0)
    p = part("Gurney")                                                                          # a covered body
    [p.tube((x, y, 10), (x, y, 74), 2, "Metal", 8) for x in (-80, 80) for y in (-26, 26)]; [p.tube((x, y - 2, 7), (x, y + 2, 7), 7, "Dark", 12) for x in (-80, 80) for y in (-26, 26)]; [p.tube((-90, y, 74), (90, y, 74), 2.4, "Metal", 8) for y in (-32, 32)]; p.box((0, 0, 79), (196, 66, 10), "Dark"); [p.tube((-90, y, 92), (40, y, 92), 1.8, "Metal", 6) for y in (-35, 35)]; [p.tube((x, y, 74), (x, y, 92), 1.6, "Metal", 6) for x in (-90, -25, 40) for y in (-35, 35)]
    n, m = 40, 22; rnd = random.Random(20)
    def body(u, v):
        x = -98 + 196 * u; y = -46 + 92 * v; h = 0
        for cx, cy, rx, ry, hh in ((-78, 0, 14, 11, 25), (-44, 0, 30, 24, 23), (-4, 0, 34, 19, 19), (40, -9, 40, 9, 15), (40, 9, 40, 9, 15), (80, -8, 9, 8, 25), (80, 9, 9, 8, 24), (-24, 25, 30, 7, 12), (-24, -25, 30, 7, 12)): h = max(h, hh * max(0, 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2) ** .5)
        e = abs(y) - 34; z = 86 + h + 1.2 * math.sin(x * .16 + y * .1); return (x, y * (1 if e < 0 else .86 + .02 * math.sin(x * .3)), z if e < 0 else 84 - e * 2.6 + 2 * math.sin(x * .25))
    P = [[body(i / n, j / m) for j in range(m + 1)] for i in range(n + 1)]; p.grid(P, [[(0, 0, .5, 1)] * (m + 1) for _ in range(n + 1)], "White"); p.box((76, 40, 66), (1, 14, 10), "Trim"); keep(p, 0, 60)
    p = part("Bench"); p.box((0, 0, 42), (70, 380, 84), "White"); p.box((0, 0, 4), (60, 370, 8), "Dark"); p.box((4, 0, 87), (86, 392, 6), "Metal"); [p.box((36, -142 + k * 95, 46), (2, 86, 66), "White") for k in range(4)]; [p.box((38, -142 + k * 95, 72), (3, 26, 3), "Metal") for k in range(4)]     # against a wall
    p.box((-32, 0, 130), (8, 380, 80), "White"); [p.box((-18, 0, z), (30, 376, 3), "Glass") for z in (128, 168)]; rnd = random.Random(21)
    for z in (130, 170):
        for k in range(20): y = -176 + k * 18.4; r = rnd.uniform(3, 6.4); h = rnd.uniform(10, 26); p.tube((-18, y, z), (-18, y, z + h), r, rnd.choice(["White", "Glass", "Cold", "Glass", "Metal"]), 10); p.tube((-18, y, z + h), (-18, y, z + h + 3), r * .7, "Dark", 8)
    p.box((10, -120, 93), (30, 24, 5), "Dark"); p.box((2, -120, 112), (9, 12, 40), "White", 0, -.1); p.tube((8, -120, 118), (22, -120, 98), 5, "Metal", 12); p.tube((0, -120, 126), (-14, -120, 142), 4, "Dark", 10); p.box((14, -120, 99), (22, 22, 2), "Metal")                    # microscope
    p.box((4, -20, 108), (46, 64, 36), "White"); p.tube((4, -20, 126), (4, -20, 131), 20, "Dark", 22); screen(p, (27.5, -20, 104), 30, 16, rows=2); screen(p, (0, 80, 116), 70, 44, .1, 0, "Cold", 6, 9); p.box((24, 80, 91), (20, 46, 3), "Dark"); [p.box((14, 146 + k * 12, 100), (30, 3, 20), "Metal") for k in range(3)]; [p.tube((4 + j * 9, 152 + k * 12, 92), (4 + j * 9, 152 + k * 12, 112), 2.4, "Cold" if (j + k) % 3 else "Glass", 8) for j in range(3) for k in range(2)]; keep(p, .6)
    p = part("Fridge"); p.box((-6, 0, 108), (70, 270, 212), "White"); p.box((24, 0, 118), (14, 254, 170), "Dark"); rnd = random.Random(22)                            # samples behind three doors
    for z in range(5):
        p.box((30, 0, 44 + z * 32), (16, 250, 2), "Metal")
        for k in range(22): y = -118 + k * 11.2; h = rnd.uniform(12, 20); p.tube((32, y, 45 + z * 32), (32, y, 45 + z * 32 + h), 3.4, "Cold" if rnd.random() < .5 else "Glass", 8)
    [p.box((40, y, 118), (3, 4, 172), "Metal") for y in (-126, -42, 42, 126)]; [p.box((40, 0, z), (3, 256, 5), "Metal") for z in (32, 204)]; [p.box((43, -50 + k * 84, 118), (3, 3, 40), "Metal") for k in range(3)]; p.box((30, 0, 16), (4, 250, 20), "Metal"); p.box((30.4, 0, 209), (2, 240, 3), "Cold"); keep(p, .8)
    p = part("Monitor"); p.tube((0, 0, 6), (0, 0, 150), 3, "Metal", 10); [p.tube((0, 0, 10), (math.cos(a) * 34, math.sin(a) * 34, 6), 2.6, "Metal", 6) for a in [2 * pi * k / 5 for k in range(5)]]; [p.tube((math.cos(a) * 34, math.sin(a) * 34 - 2, 5), (math.cos(a) * 34, math.sin(a) * 34 + 2, 5), 5, "Dark", 10) for a in [2 * pi * k / 5 for k in range(5)]]
    screen(p, (6, 0, 150), 52, 38, 0, -.1, "Cold", 5, 31); p.box((4, 0, 100), (36, 44, 4), "White"); p.box((0, 0, 112), (30, 38, 20), "White"); lights(p, 15.6, -12, 112, 5, 6, "Glow"); p.tube((-4, 26, 100), (-4, 26, 196), 1.6, "Metal", 6); p.tube((-4, 14, 196), (-4, 38, 196), 1.4, "Metal", 6); [p.hull([(-4 + dx * 3, y + dy * 8, z) for dx in (-1, 1) for dy in (-1, 1) for z in (164, 190)], "Glass") for y in (15, 37)]; p.path([(-4, 15, 164), (6, 20, 120), (40, 34, 60), (60, 30, 40)], .9, "White", 5); keep(p, .4)
    p = part("SurgeonLamp")                                                                     # hangs from z 0
    p.tube((0, 0, 0), (0, 0, -8), 26, "Metal", 20); p.tube((0, 0, -8), (0, 0, -120), 6, "White", 12); p.tube((0, 0, -112), (110, 0, -130), 5, "White", 10); p.tube((110, 0, -122), (110, 0, -210), 4.5, "White", 10)
    for c, r in (((110, 0, -222), 46), ((-80, 40, -190), 32)): p.tube(c, (c[0], c[1], c[2] - 12), r * .8, "White", 26, r); p.tube((c[0], c[1], c[2] - 12), (c[0], c[1], c[2] - 14), r * .9, "Dark", 26); [p.tube((c[0] + math.cos(a) * r * .55, c[1] + math.sin(a) * r * .55, c[2] - 13), (c[0] + math.cos(a) * r * .55, c[1] + math.sin(a) * r * .55, c[2] - 16), r * .22, "Cold", 12) for a in [2 * pi * k / 6 for k in range(6)]]
    p.tube((0, 0, -100), (-80, 40, -120), 4.5, "White", 10); p.tube((-80, 40, -114), (-80, 40, -188), 4, "White", 10); keep(p, .4)
    p = part("PodCrane")                                                                       # hangs from z 0: rail 1200 (y), trolley, hoist with a pod cradle 380 below
    [p.box((x, 0, -20), (14, 1200, 30), "Trim") for x in (-70, 70)]; [p.box((x, 0, z), (30, 1200, 4), "Trim") for x in (-70, 70) for z in (-4, -36)]; [p.box((0, y, -10), (170, 16, 16), "Metal") for y in (-590, -200, 200, 590)]; p.box((0, 60, -58), (190, 150, 34), "Dark"); p.tube((0, 0, -62), (0, 120, -62), 26, "Metal", 20)
    [p.tube((x, y, -76), (x, y, -330), 1.6, "Metal", 6) for x in (-40, 40) for y in (30, 90)]; p.box((0, 60, -336), (110, 90, 14), "Trim"); [p.path([(s * 50, 60, -340), (s * 78, 60, -380), (s * 60, 60, -430)], 6, "Metal", 8) for s in (-1, 1)]; p.tube((0, -60, -350), (0, 190, -350), 7, "Metal", 10); lights(p, 96, 30, -58, 6, 8, "Glow"); keep(p, 1.0)


def turbine():
    p = part("BladeCradle")                                                                    # spare blade 760 long (y) on a transport cradle
    for y in (-250, 210): p.box((0, y, 14), (190, 26, 28), "Trim"); [p.box((s * 62, y, 66), (18, 22, 90), "Trim", 0, s * .22) for s in (-1, 1)]; p.box((0, y, 46), (96, 24, 10), "Dark")
    [p.box((s * 80, -20, 20), (14, 470, 14), "Metal") for s in (-1, 1)]; P = []; n, m = 30, 18
    for i in range(n + 1):
        u = i / n; y = -390 + 780 * u; w = lerp(86, 40, u); t = lerp(24, 7, u); tw = lerp(.1, .85, u); r = []
        for j in range(m): a = 2 * pi * j / m; xx = math.cos(a) * w; zz = math.sin(a) * t * (1 + .5 * math.cos(a)) + .0016 * (w * w - xx * xx); r.append((y, (xx * math.cos(tw) - zz * math.sin(tw), 96 + xx * math.sin(tw) * .6 + zz * math.cos(tw))))
        P.append(r)
    V_ = [[p.vert((x, y, z)) for y, (x, z) in r] for r in P]
    for i in range(n):
        for j in range(m): p.face((V_[i][j], V_[i][(j + 1) % m], V_[i + 1][(j + 1) % m], V_[i + 1][j]), "Metal")
    p.face(V_[0], "Metal"); p.face(V_[-1], "Metal"); p.box((0, -404, 98), (120, 40, 54), "Dark"); [p.box((0, y, 128), (150, 9, 3), "Trim") for y in (-250, 210)]; keep(p, .6, 40)
    p = part("Housing")                                                                       # ring of a turbine, 800 across, stands on feet; look through along x
    n = 40; R0, R1 = 330, 400
    ring = lambda x, r: [p.vert((x, math.cos(2 * pi * k / n) * r, 420 + math.sin(2 * pi * k / n) * r)) for k in range(n)]
    rows = [ring(-130, R0), ring(-130, R1), ring(-96, R1 + 16), ring(96, R1 + 16), ring(130, R1), ring(130, R0)]
    for a, b, mt in zip(rows, rows[1:] + rows[:1], ["Metal", "Paint", "Paint", "Paint", "Metal", "Dark"]): [p.face((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]), mt) for k in range(n)]
    for k in range(20): t = 2 * pi * k / 20; [p.tube((s * 128, math.cos(t) * 365, 420 + math.sin(t) * 365), (s * 138, math.cos(t) * 365, 420 + math.sin(t) * 365), 9, "Metal", 6) for s in (-1, 1)]
    for k in range(3): t = 2 * pi * k / 3 + .5; p.hull([(x, math.cos(t) * r - math.sin(t) * w, 420 + math.sin(t) * r + math.cos(t) * w) for x in (-26, 26) for r in (60, 335) for w in (-14, 14)], "Metal")
    p.tube((-150, 0, 420), (110, 0, 420), 84, "Paint", 30); p.tube((110, 0, 420), (170, 0, 420), 84, "Trim", 30, 20)
    for k in range(9): t = 2 * pi * k / 9; p.hull([(44 + s * 5 + w * .28 * (1 - (r - 80) / 420), math.cos(t) * r - math.sin(t) * w, 420 + math.sin(t) * r + math.cos(t) * w) for s in (-1, 1) for r, ww in ((80, 34), (318, 52)) for w in (-ww, ww)], "Metal")
    for s in (-1, 1): p.hull([(x, s * y, z) for x in (-100, 100) for y, z in ((150, 90), (330, 230), (380, 0), (170, 0))], "Paint"); p.box((0, s * 280, 8), (300, 260, 16), "Metal")
    keep(p, 1.6)
    p = part("Panel")                                                                        # control stand, 220 wide
    p.hull([(x, y, z) for y in (-110, 110) for x, z in ((-30, 0), (30, 0), (30, 70), (50, 88), (-6, 118), (-30, 118))], "Paint"); p.box((22, 0, 105), (60, 206, 3), "Dark", 0, .5); rnd = random.Random(40)
    for i in range(3):
        for j in range(12): x = 40 - i * 17; p.tube((x, -92 + j * 16.6, 94 + i * 9), (x + 3, -92 + j * 16.6, 100 + i * 9), rnd.choice((3, 4, 5)), rnd.choice(["Glow", "Cold", "Metal", "Trim", "White", "Metal"]), 10)
    p.box((-22, 0, 160), (10, 200, 84), "Dark"); [screen(p, (-15, y, 160), 92, 66, 0, 0, "Glow" if y > 0 else "Cold", 6, 41 + y) for y in (-49, 49)]; p.box((32, 0, 34), (2, 180, 44), "White"); keep(p, .8)


def yard():
    p = part("Mast"); p.box((0, 0, 26), (150, 150, 52), "Paint"); [p.tube((x * 60, y * 60, 20), (x * 150, y * 150, 4), 6, "Trim", 8) for x in (-1, 1) for y in (-1, 1)]; [p.tube((x * 150, y * 150, 0), (x * 150, y * 150, 6), 18, "Dark", 14) for x in (-1, 1) for y in (-1, 1)]       # flood light mast 760
    for k in range(4): p.tube((0, 0, 52 + k * 170), (0, 0, 240 + k * 170), 17 - k * 3.4, "Metal", 14); p.tube((0, 0, 220 + k * 170), (0, 0, 236 + k * 170), 20 - k * 3.4, "Trim", 14)
    p.box((0, 0, 742), (12, 250, 12), "Metal")
    for y in (-96, -32, 32, 96): p.box((14, y, 742), (22, 54, 50), "Dark", 0, .35); p.box((25.4, y, 738), (2, 46, 42), "Cold", 0, .35)
    p.path([(20, 0, 60), (26, 4, 300), (18, 0, 720)], 2.4, "Dark", 6); p.box((60, 0, 72), (40, 60, 40), "Dark"); lights(p, 80.6, -14, 78, 4, 8, "Glow"); keep(p, .8)
    p = part("PodTruck"); p.box((40, 0, 74), (620, 200, 22), "Dark"); [p.box((40, s * 70, 52), (610, 14, 30), "Metal") for s in (-1, 1)]                                   # flat bed with two empty cradles, 900 long, cab at +x
    for x in (-210, -110, 260, 400): [p.tube((x, s * 76, 46), (x, s * 116, 46), 46, "Dark", 24) for s in (-1, 1)]; [p.tube((x, s * 114, 46), (x, s * 119, 46), 20, "Metal", 16) for s in (-1, 1)]
    p.hull([(x, y, z) for y in (-108, 108) for x, z in ((250, 72), (430, 72), (446, 130), (400, 236), (262, 246), (250, 230))], "White"); p.hull([(x, y, z) for y in (-96, 96) for x, z in ((438, 146), (406, 224), (410, 226), (443, 148))], "Glass"); [p.hull([(x, s * y, z) for y in (108.5, 107) for x, z in ((290, 140), (414, 140), (390, 222), (290, 226))], "Glass") for s in (-1, 1)]
    p.box((444, 0, 88), (16, 224, 34), "Dark"); [p.box((453, s * 84, 96), (4, 36, 14), "Glow") for s in (-1, 1)]; p.box((330, 0, 250), (30, 150, 8), "Trim"); [p.box((330, y, 258), (14, 30, 9), "Glow") for y in (-50, 50)]
    for x in (-150, 90): [p.box((x + dx, 0, 98), (16, 170, 28), "Trim") for dx in (-70, 70)]; [p.hull([(x + dx + e, s * y, z) for e in (-8, 8) for y, z in ((84, 110), (84, 176), (74, 176), (52, 110))], "Trim") for dx in (-70, 70) for s in (-1, 1)]; p.box((x, 0, 90), (200, 60, 10), "Metal")
    [p.tube((-272, s * 98, 84), (-272, s * 98, 150), 4, "Metal", 8) for s in (-1, 1)]; p.box((-272, 0, 88), (8, 200, 18), "Trim"); keep(p, 1.8)
    p = part("PodRack")                                                                       # frame with four stacked empty capsules, 420 long (y), 250 high
    [p.box((x, y, 130), (12, 12, 260), "Metal") for x in (-70, 70) for y in (-210, 210)]; [p.box((x, 0, z), (10, 420, 12), "Metal") for x in (-70, 70) for z in (14, 136, 256)]; [p.box((0, y, z), (150, 10, 10), "Metal") for y in (-210, 210) for z in (14, 136, 256)]
    for y in (-104, 104):
        for z in (72, 194): p.tube((-66, y, z), (66, y, z), 46, "White", 26); p.tube((-78, y, z), (-66, y, z), 32, "Dark", 24); p.tube((66, y, z), (72, y, z), 48, "Metal", 26); p.tube((72, y, z), (74, y, z), 36, "Glass", 24); p.box((0, y, z + 46), (90, 26, 5), "Trim"); [p.tube((x, y, z), (x + 5, y, z), 48, "Metal", 26) for x in (-40, 30)]; lights(p, 74.6, y - 6, z - 42, 3, 6)
    keep(p, .8)


def control():
    p = part("Desk"); n = 9                                                                 # a bow of desks for three people, 620 wide, opens to -x
    for k in range(n):
        a = lerp(-.62, .62, k / (n - 1)); r = 470; x, y = r * math.cos(a) - 470, r * math.sin(a) * 1.05; p.box((x, y, 38), (64, 74, 76), "White", a); p.box((x - 8, y, 79), (96, 76, 6), "Dark", a); p.box((x + 26, y, 98), (12, 74, 34), "Paint", a)
        q = a + pi; fx, fy = math.cos(q), math.sin(q); p.box((x + fx * 34.5, y + fy * 34.5, 24), (2, 70, 3), "Cold", a)
        if k % 2 == 0: screen(p, (x + 16 * math.cos(a), y + 16 * math.sin(a), 122), 68, 42, q, 0, "Cold" if k % 4 == 0 else "Glow", 6, 50 + k)
        else: screen(p, (x + 24 * math.cos(a), y + 24 * math.sin(a), 150), 74, 44, q, 0, "Cold", 5, 50 + k)
        p.box((x + fx * 22, y + fy * 22, 83), (20, 46, 2.4), "Metal", a); p.box((x + fx * 24, y + fy * 24 + 30 * math.cos(a), 84), (8, 6, 3), "Metal", a)
    keep(p, .8)
    p = part("Chair"); [p.tube((0, 0, 12), (math.cos(a) * 32, math.sin(a) * 32, 7), 3, "Metal", 6) for a in [2 * pi * k / 5 for k in range(5)]]; [p.tube((math.cos(a) * 32 - 2, math.sin(a) * 32, 4), (math.cos(a) * 32 + 2, math.sin(a) * 32, 4), 4.4, "Dark", 10) for a in [2 * pi * k / 5 for k in range(5)]]; p.tube((0, 0, 10), (0, 0, 44), 3.4, "Metal", 10)
    p.box((0, 0, 49), (50, 50, 10), "Cloth"); p.box((-25, 0, 92), (9, 46, 66), "Cloth", 0, -.14); p.box((-32, 0, 134), (8, 26, 16), "Cloth", 0, -.14); p.tube((-22, 0, 48), (-28, 0, 80), 3, "Metal", 8); [p.box((-2, s * 29, 70), (30, 6, 4), "Dark") for s in (-1, 1)]; [p.tube((-4, s * 27, 50), (-4, s * 29, 70), 2, "Metal", 6) for s in (-1, 1)]; keep(p, 1.6)
    p = part("Racks"); rnd = random.Random(61)                                                # five server racks, 330 wide
    for k in range(5):
        y = -132 + k * 66; p.box((0, y, 112), (96, 64, 220), "Dark"); [p.box((49, y + s * 29, 112), (4, 4, 214), "Metal") for s in (-1, 1)]
        for j in range(18): z = 16 + j * 11.4; p.box((49, y, z), (3, 52, 9.6), rnd.choice(["Metal", "Dark", "Dark", "Paint"])); [p.box((51, y - 20 + i * 6, z), (1, 2.2, 2.2), rnd.choice(["Cold", "Cold", "Glow"])) for i in range(rnd.randint(0, 6))]
    p.box((0, 0, 226), (100, 334, 8), "Metal"); [p.path([(20 - 14 * k, -150 + k * 60, 230), (0, -140 + k * 60, 300), (-10, -140 + k * 60, 360)], 5, "Dark", 7) for k in range(6)]; keep(p, .5)
    p = part("ScreenWall")                                                                   # hangs on a wall, centre at z 0, 700 x 300; the picture is a material of its own
    p.box((-6, 0, 0), (12, 720, 320), "Dark"); [screen(p, (4, y, z), 226, 146, 0, 0, "Glow" if (y, z) == (0, -76) else "Cold", 8, 70 + y + z) for y in (-234, 0, 234) for z in (-76, 76)]; [p.box((2, y, 0), (10, 5, 312), "Metal") for y in (-117, 117)]; keep(p, .6)


for f in (tunnels, laboratory, turbine, yard, control):
    if not ONLY or f.__name__ in ONLY.split(","): f()
if args[0] != "-":
    for o in OBJ.values(): export(o, args[0])
if len(args) > 1:
    c = lambda *a: (a, a); T = dict(Paint=c(.20, .23, .26), White=c(.74, .78, .80), Dark=c(.035, .037, .042), Metal=c(.38, .40, .43), Glass=c(.03, .06, .08), Trim=c(.72, .22, .03), Cloth=c(.30, .10, .04), Glow=c(1, .45, .12), Cold=c(.45, .92, 1), Ice=c(.62, .80, .90))
    s = args[1].replace(".png", "_%d.png"); O = lambda *l: [(OBJ["SM_FW_" + n], x, y, 0, yaw) if len(r) < 1 else (OBJ["SM_FW_" + n], x, y, r[0], yaw) for n, x, y, yaw, *r in l if "SM_FW_" + n in OBJ]
    for i, (l, eye, look, lens) in enumerate([
        (O(("Chiller", 0, 0, 0), ("Pump", 60, 560, 0), ("Dewar", 0, 960, 0), ("Manifold", -60, -640, 0)), (1100, -250, 330), (0, 180, 170), 24), (O(("Cabinets", 0, 0, 0), ("Lockers", 0, 460, 0), ("Forklift", 260, -420, -40), ("Crates", 330, 60, 20), ("Barrier", 420, 420, 0)), (900, -200, 260), (100, 60, 90), 24),
        (O(("Fallen", 0, 0, 0), ("Cables", 0, 260, 0), ("Icicles", 0, -300, 90, 300)), (300, -800, 300), (0, 0, 80), 24), (O(("RobotArm", 0, 0, 20), ("Console", 300, 420, 30), ("Gurney", 420, 0, 70), ("Monitor", 480, -120, 40), ("SurgeonLamp", 420, 0, 0, 330)), (1000, -420, 280), (200, 120, 170), 26),
        (O(("Bench", 0, 0, 0), ("Fridge", 0, 380, 0), ("PodCrane", 300, 0, 0, 620)), (760, -80, 210), (0, 160, 160), 22), (O(("Housing", 0, 0, 0), ("BladeCradle", 420, -100, 20), ("Panel", 460, 520, 20)), (1350, 300, 330), (100, 100, 260), 24),
        (O(("PodTruck", 0, 0, -35), ("Mast", -200, 620, 20), ("PodRack", 80, -520, 20)), (900, -900, 420), (0, 60, 220), 24), (O(("Desk", 0, 0, 0), ("Chair", -190, 0, 0), ("Chair", -140, 220, 30), ("Racks", 330, 420, -120), ("ScreenWall", 420, -80, 180, 300)), (-620, -160, 260), (100, 60, 140), 22)]):
        if l: view(l, s % i, eye, look, tint=T, lens=lens)
