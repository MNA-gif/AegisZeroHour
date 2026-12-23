# GDD §21.11 · the attack boat of the night scene, made new: a 20 m patrol boat with spray rails, fender, non-skid deck, wheelhouse with a real
# inside (helm, screens, windscreen frames), radar arch, raft canisters, weapon station, engine casing and water jets.
# Bow +x, origin on the water line, deck z 136 (the scene's shots, lights and Emre's place: DA_BoatScene_Ch3).
# blender --background --factory-startup --python build_boat.py -- <out folder or -> [preview.png]
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Hull", "Boot", "Bottom", "Deck", "White", "Steel", "Rubber", "Orange", "Cloth", "Glass", "Cold", "Glow", "Red", "Green"]; pi = math.pi; OBJ = []
lerp = lambda a, b, t: a + (b - a) * t
# x, sheer half width, sheer z, chine half width, chine z, keel z
ST = [(-1000, 232, 130, 218, -14, -62), (-800, 244, 131, 230, -16, -78), (-500, 251, 132, 238, -17, -88), (-150, 252, 134, 238, -14, -94), (150, 247, 139, 226, -6, -96), (400, 230, 148, 192, 8, -94), (600, 200, 160, 146, 24, -88), (760, 158, 173, 98, 42, -74), (890, 104, 187, 52, 64, -46), (970, 54, 198, 20, 88, -6), (1012, 12, 206, 5, 120, 52)]


def sheer(x):
    for a, b in zip(ST, ST[1:]):
        if a[0] <= x <= b[0]: t = (x - a[0]) / (b[0] - a[0]); return lerp(a[1], b[1], t), lerp(a[2], b[2], t)
    return (ST[0][1], ST[0][2]) if x < 0 else (ST[-1][1], ST[-1][2])


def finish(p, bevel=.8, angle=32): OBJ.append(p.done(bevel=bevel, angle=angle, uv=2.0))


def text(p, s, at, size, mat, side):
    """stencil letters on the ship's side (side +1 looks to +y, -1 to -y), painted on"""
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = size / 100; c.resolution_u = 3; o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    from mathutils.bvhtree import BVHTree
    b = bmesh.new(); b.from_mesh(m); bmesh.ops.triangulate(b, faces=b.faces[:]); b.to_mesh(m); b.free()
    tree = BVHTree.FromBMesh(p.bm); vs = []

    def skin(X, Z):                                                                         # the ship's side at this place
        a, b = U(X, side * 420, Z), U(X, 0, Z); hit = tree.ray_cast(a, (b - a).normalized())
        return 420 * (1 - (hit[0] - a).length / (b - a).length)
    for v in m.vertices:
        x, y, z = v.co.x * 100, v.co.y * 100, v.co.z * 100; X = at[0] + side * x; vs.append((X, side * (skin(X, at[1] + y) + 1.8 + z), at[1] + y))
    vs = [p.vert(q) for q in vs]
    for f in m.polygons:
        try: p.face([vs[i] for i in f.vertices], mat)
        except ValueError: pass
    bpy.data.objects.remove(o)


def hull():
    p = Part("SM_Boat_Hull", M); st = []
    n = 34
    for i in range(n + 1):                                                                  # smooth stations between the given ones
        x = lerp(-1000, 1012, (i / n) ** .86); k = max(j for j in range(len(ST) - 1) if ST[j][0] <= x + .01); a, b = ST[k], ST[k + 1]; t = (x - a[0]) / (b[0] - a[0]); w, zs, c, zc, zk = [lerp(a[j], b[j], t) for j in range(1, 6)]
        half = [(w, zs), (w + 7 * min(1, w / 60), zs - 6), (w + 7 * min(1, w / 60), zs - 24), (w - 1, zs - 30), (lerp(c, w, .72), lerp(zc, zs, .62)), (lerp(c, w, .40), lerp(zc, zs, .34)), (lerp(c, w, .18), lerp(zc, zs, .13)), (c + 6 * min(1, c / 60), zc), (c - 8 * min(1, c / 60), zc - 5), (c * .62, lerp(zc, zk, .42)), (c * .60, lerp(zc, zk, .42) - 5), (c * .30, lerp(zc, zk, .74)), (2, zk)]
        st.append((x, [(-y, z) for y, z in half] + [(y, z) for y, z in reversed(half)]))
    seg = ["Hull", "Rubber", "Hull", "Hull", "Hull", "Boot", "Bottom", "Bottom", "Bottom", "Bottom", "Bottom", "Bottom"]; seg = seg + ["Bottom"] + seg[::-1] + ["Deck"]
    p.loft(st, "Hull", pick=lambda i, k: seg[k], caps=True)
    for s in (-1, 1): text(p, "P-714", (500 if s > 0 else 760, 92), 62, "White", s); text(p, "AEGIS", (-900 if s > 0 else -490, 74), 40, "White", s)
    for s in (-1, 1):                                                                       # toe rail, stanchions with three wires, cleats
        xs = [-985 + k * 62 for k in range(32)]; q = [(x, s * (sheer(x)[0] - 8), sheer(x)[1] + 5) for x in xs if x < 985]; p.path(q, 5, "Hull", 6)
        r = [(x, s * (sheer(x)[0] - 13), sheer(x)[1] + 6) for x in [-960 + k * 128 for k in range(15)] if not -60 < x < 330]
        for a, b in zip(r, r[1:]):
            p.tube(a, (a[0], a[1], a[2] + 88), 2.2, "Steel", 6)
            if b[0] - a[0] < 200: [p.tube((a[0], a[1], a[2] + h), (b[0], b[1], b[2] + h), 1.0 if h < 80 else 2.0, "Steel", 5) for h in (30, 58, 88)]
        p.tube(r[-1], (r[-1][0], r[-1][1], r[-1][2] + 88), 2.2, "Steel", 6)
        for x in (-900, -300, 380, 820): w, z = sheer(x); [p.tube((x + d, s * (w - 30), z + 2), (x + d, s * (w - 30), z + 13), 3, "Steel", 8) for d in (-9, 9)]; p.tube((x - 24, s * (w - 30), z + 14), (x + 24, s * (w - 30), z + 14), 3.4, "Steel", 8)
        for x in (-700, -420, -140): z = sheer(x)[1]; w = sheer(x)[0]; p.tube((x, s * (w + 13), z - 88), (x, s * (w + 13), z - 12), 13, "Rubber", 14); p.tube((x, s * (w + 8), z - 12), (x, s * (w - 8), z + 8), 1.4, "Cloth", 5)
        for x in (-470, 60, 420): w, z = sheer(x); p.box((x, s * (w - 4), z - 58), (34, 3, 9), "Steel") if x == 60 else None; p.tube((x, s * (w - 11), z - 52), (x, s * (w - 1), z - 52), 8, "Steel", 14); p.tube((x, s * (w - 2), z - 52), (x, s * (w - .4), z - 52), 5, "Boot", 12)
        p.box((-1012, s * 120, -26), (40, 92, 70), "Steel"); p.tube((-1030, s * 120, -30), (-1078, s * 120, -30), 34, "Steel", 24, 29); p.tube((-1077, s * 120, -30), (-1079, s * 120, -30), 24, "Boot", 20)     # water jets
        p.box((-1004, s * 196, 92), (6, 26, 14), "Red" if s < 0 else "Green")
    p.box((-1003, 0, 74), (4, 150, 70), "Hull"); p.box((-1006, 0, 42), (6, 420, 8), "Rubber"); p.tube((-1012, 190, 30), (-1012, 190, 128), 2.4, "Steel", 6); p.tube((-1012, 160, 30), (-1012, 160, 128), 2.4, "Steel", 6); [p.tube((-1012, 160, 34 + k * 22), (-1012, 190, 34 + k * 22), 1.8, "Steel", 6) for k in range(5)]
    for x0, x1, y0, y1 in ((-960, -690, -190, 190), (-640, -350, -205, 205), (-350, -70, -205, 205), (440, 700, -120, 120)):               # non-skid mats, two hatches
        z = max(sheer(x0)[1], sheer(x1)[1]) if x0 > 300 else 134; p.box(((x0 + x1) / 2, (y0 + y1) / 2, z + 1), (x1 - x0 - 12, y1 - y0, 3), "Deck", 0, 0 if x0 < 300 else -.047)
    p.box((-560, -90, 140), (100, 100, 10), "Hull"); p.tube((-560, -90, 145), (-560, -90, 149), 14, "Steel", 16); p.box((-540, -128, 147), (30, 6, 5), "Steel"); p.box((520, 0, 163), (76, 76, 12), "Hull", 0, -.05); p.tube((520, 0, 168), (520, 0, 173), 12, "Steel", 16)
    finish(p, .7)
    m = OBJ[-1].data; w = M.index("White")                                                  # a letter has one side: it must look away from the ship
    for f in m.polygons:
        if f.material_index == w and f.normal.y * f.center.y < 0: f.flip()


def house():
    p = Part("SM_Boat_House", M); X0, X1, W, Z0, ZS, ZT = -60, 420, 152, 134, 252, 372; XT = 236                      # wheelhouse: aft wall x -60, sill z 252, roof z 372, windscreen from x 336 up to x 236
    P = lambda x, y, z: (x, y, z)
    for s in (-1, 1):
        o = lambda y, d: s * (y - d)
        p.hull([(x, s * y, z) for y in (W, W - 7) for x, z in ((X0, Z0), (X1 - 40, Z0 + 8), (338, ZS), (X0, ZS))], "Hull"); p.hull([(x, s * y, z) for y in (W - 11, W - 17) for x, z in ((X0, ZT - 22), (252, ZT - 22), (236, ZT), (X0, ZT))], "Hull")
        for x, x2, w in ((-60, -60, 14), (62, 60, 12), (176, 170, 12)): p.hull([(a + d, s * (y - e), z) for a, y, z in ((x, W, ZS), (x2, W - 11, ZT - 20)) for d in (0, w) for e in (0, 7)], "Hull")
        p.hull([(a + d, s * (y - e), z) for a, y, z in ((322, W, ZS), (238, W - 11, ZT - 20)) for d in (0, 16) for e in (0, 9)], "Hull")                                     # corner post
        for x0, x1, t0, t1 in ((-46, 62, -46, 60), (74, 176, 72, 170), (188, 322, 182, 240)): p.hull([(x, s * (y - e), z) for y, z, a, b in ((W - 3, ZS, x0, x1), (W - 13, ZT - 22, t0, t1)) for x in (a, b) for e in (0, 1)], "Glass"); p.path([(x0, s * (W + .5), ZS + 1), (x1, s * (W + .5), ZS + 1)], 1.8, "Rubber", 5)
        p.box((60, s * (W + 1), 196), (250, 3, 5), "Rubber"); p.path([(X0 + 10, s * (W + 6), 296), (60, s * (W + 4), 300), (170, s * (W + 1), 304)], 2, "Steel", 6)
        [p.tube((x, s * (W - 4), 300), (x, s * (W + 6), 300), 1.6, "Steel", 5) for x in (-46, 60)]
    fr = lambda y, z, d: (lerp(338, 236, (z - ZS) / (ZT - ZS)) + d, y, z)                                                # windscreen: three panes, frames, wipers
    for y0, y1 in ((-146, -52), (-46, 46), (52, 146)): k = .93; p.hull([fr(y * (1 if z == ZS else k), z, d) for y in (y0, y1) for z in (ZS, ZT - 20) for d in (-3, -2)], "Glass")
    for y in (-49, 49): p.hull([fr(y * (1 if z < 300 else .93) + e, z, d) for z in (ZS, ZT - 10) for e in (-4, 4) for d in (-7, 3)], "Hull")
    p.hull([fr(y, z, d) for y in (-W + 8, W - 8) for z in (ZS - 6, ZS + 5) for d in (-8, 4)], "Hull"); p.hull([fr(y, z, d) for y in (-W + 14, W - 14) for z in (ZT - 22, ZT) for d in (-8, 4)], "Hull")
    for y in (-100, 4, 104): p.tube(fr(y, ZS + 4, 6), fr(y + 26, ZS + 66, 5), 1.3, "Rubber", 5); p.tube(fr(y + 6, ZS + 34, 5), fr(y + 46, ZS + 96, 4), 1.6, "Rubber", 5)
    p.hull([(x, y, z) for y in (-W, W) for x, z in ((338, ZS), (X1 - 40, Z0 + 8), (330, ZS), (372, Z0 + 8))], "Hull"); p.box((372, 0, 206), (4, 200, 40), "Steel", 0, .33)
    p.box((78, 0, ZT + 5), (366, 318, 10), "Hull"); p.box((78, 0, ZT + 11), (330, 280, 3), "Deck"); p.hull([(x, y, z) for y in (-159, 159) for x, z in ((260, ZT), (290, ZT + 2), (260, ZT + 10))], "Hull")   # roof with a brow
    p.box((X0 + 4, -104, 206), (7, 84, 144), "Hull"); p.box((X0 + 4, 104, 206), (7, 84, 144), "Hull"); [p.box((X0 + 4, s * 104, 322), (7, 84, 100), "Hull") for s in (-1, 1)]; p.box((X0 + 4, 0, 356), (7, 126, 30), "Hull"); p.box((X0 + 50, -66, 240), (100, 5, 206), "Hull"); p.box((X0 + 50, -69.4, 296), (44, 2, 40), "Glass")          # aft wall, door stands open inwards
    p.box((140, 0, 137), (400, 296, 6), "Deck"); p.box((290, 0, 196), (70, 292, 116), "Hull"); p.hull([(x, y, z) for y in (-144, 144) for x, z in ((250, 226), (250, 236), (326, 254), (326, 226))], "Boot")            # floor, dash
    for y, w, h, m in ((-104, 62, 40, "Cold"), (-30, 60, 44, "Cold"), (40, 62, 44, "Green"), (108, 56, 40, "Cold")):       # screens that look aft: bezel, glass, lines
        rnd = random.Random(int(y)); c = (288, y, 262); p.box(c, (7, w, h), "Boot", 0, -.3); p.box((283.6, y, 262.6), (1, w - 6, h - 6), "Glass", 0, -.3)
        for k in range(6): L = rnd.uniform(.2, .8) * (w - 12); dz = (h - 12) * (.5 - (k + .5) / 6); p.box((282.4 - dz * .31, y - (w - 12) / 2 + L / 2, 262.6 + dz), (.8, L, 1.6), m, 0, -.3)
    n = 22; a0 = [(246 - .28 * math.sin(2 * pi * k / n) * 20, -30 + math.cos(2 * pi * k / n) * 20, 244 + math.sin(2 * pi * k / n) * 20) for k in range(n + 1)]; p.path(a0, 1.7, "Rubber", 6); [p.tube((246, -30, 244), a0[k], 1.4, "Steel", 5) for k in (2, 9, 17)]; p.tube((246, -30, 244), (262, -30, 238), 3, "Steel", 8)
    for y in (12, 22): p.box((256, y, 240), (10, 5, 18), "Steel", 0, .25); p.tube((252, y - 3, 250), (252, y + 3, 250), 3, "Red", 8)
    [p.tube((262, -140 + k * 11, 240), (264, -140 + k * 11, 245), 2, random.Random(k).choice(["Red", "Green", "Steel", "Glow", "Steel"]), 6) for k in range(26)]
    for y in (-60, 70): p.tube((150, y, 138), (150, y, 190), 8, "Steel", 12); p.box((150, y, 196), (56, 56, 14), "Cloth"); p.box((122, y, 244), (13, 54, 92), "Cloth", 0, -.1); p.box((117, y, 300), (11, 30, 22), "Cloth", 0, -.1); [p.box((150, y + s * 31, 222), (44, 6, 6), "Rubber") for s in (-1, 1)]
    p.box((230, 0, ZT - 14), (60, 200, 20), "Boot"); [p.box((198, y, ZT - 14), (2, 12, 8), "Glow" if k % 3 else "Green") for k, y in enumerate((-80, -56, -32, 32, 56, 80))]; p.path([(214, 60, ZT - 24), (200, 62, ZT - 50), (212, 64, ZT - 64)], 1, "Rubber", 5); p.box((212, 64, ZT - 70), (6, 8, 14), "Rubber")
    # roof: radar arch, dome, aerials, search light, horns
    for s in (-1, 1): p.hull([(x, s * y, z) for x, y, z in ((-40, 138, ZT + 6), (20, 138, ZT + 6), (-84, 92, 604), (-46, 92, 604), (-40, 124, ZT + 6), (20, 124, ZT + 6), (-84, 80, 604), (-46, 80, 604))], "Hull")
    p.box((-64, 0, 608), (54, 212, 14), "Hull"); p.tube((-64, 0, 614), (-64, 0, 640), 18, "Steel", 18); p.box((-64, 0, 652), (22, 190, 16), "White", .5); p.tube((-64, 74, 614), (-64, 74, 650), 26, "White", 24); p.hull([(-64 + math.cos(a) * 26 * math.cos(b), 74 + math.sin(a) * 26 * math.cos(b), 650 + 26 * math.sin(b)) for a in [2 * pi * k / 20 for k in range(20)] for b in (0, .5, 1.0, 1.5)], "White")
    for x, y, h in ((-70, -88, 260), (-58, 96, 210), (-80, 40, 150)): p.tube((x, y, 612), (x, y, 634), 3, "Rubber", 8); p.tube((x, y, 634), (x - h * .10, y, 612 + h), 1.3, "White", 5, .6)
    p.tube((-30, -40, 616), (-30, -40, 632), 6, "Glow", 12); p.box((-36, 40, 590), (10, 30, 20), "Glow"); p.tube((60, 0, ZT + 10), (60, 0, 408), 7, "Steel", 12); p.tube((42, 0, 426), (84, 0, 420), 22, "Hull", 22); p.tube((84, 0, 420), (86, 0, 419.6), 19, "Glow", 20)     # search light
    [p.tube((170, y, ZT + 18), (216, y, ZT + 18), 4, "Steel", 10, 10) for y in (-30, -12)]; p.box((166, -21, ZT + 14), (16, 34, 12), "Steel")
    for s in (-1, 1): p.tube((90, s * 118, ZT + 30), (190, s * 118, ZT + 30), 26, "White", 22); [p.tube((x, s * 118, ZT + 30), (x + 6, s * 118, ZT + 30), 27.4, "Steel", 22) for x in (108, 164)]; p.box((140, s * 118, ZT + 12), (90, 40, 10), "Steel"); p.box((300, s * 158, ZT - 6), (24, 10, 12), "Red" if s < 0 else "Green")
    n = 24; [p.path([(X0 - 7, s * 104 + math.cos(2 * pi * k / n) * 30, 300 + math.sin(2 * pi * k / n) * 30) for k in range(n + 1)], 6.5, "Orange", 8) for s in (1,)]; p.tube((X0 - 5, -104, 286), (X0 - 22, -104, 286), 9, "Red", 14); p.tube((X0 - 14, -104, 230), (X0 - 14, -104, 280), 9, "Red", 14)       # life ring, extinguisher
    p.box((X0 - 4, 0, 384), (22, 70, 9), "Boot"); p.box((X0 - 9, 0, 379), (12, 60, 3), "Glow"); finish(p, .6)


def gear():
    p = Part("SM_Boat_Gear", M); rnd = random.Random(4)
    p.box((-830, 0, 184), (230, 300, 96), "Hull"); p.box((-830, 0, 236), (244, 314, 10), "Deck"); [p.box((-713, y, 184), (4, 118, 62), "Boot") for y in (-72, 72)]; [p.box((-711, y, 160 + k * 9), (6, 118, 2.4), "Steel", 0, .6) for y in (-72, 72) for k in range(6)]          # engine casing with grilles
    for s in (-1, 1): p.tube((-900, s * 120, 236), (-900, s * 120, 300), 15, "Steel", 18); p.tube((-900, s * 120, 300), (-934, s * 120, 322), 15, "Steel", 18); [p.box((-830 + k * 50, s * 151, 200), (30, 3, 40), "Boot") for k in (-1, 0, 1)]
    p.box((-300, 40, 168), (120, 90, 58), "Cloth"); p.box((-300, 40, 198), (124, 94, 5), "Steel"); [p.box((-300 + k * 46, -6.4, 178), (10, 3, 16), "Steel") for k in (-1, 1)]; p.box((-300, -5.8, 164), (60, 1, 12), "White")                                   # the bottle's crate (top z 200)
    for x, y, s in ((-600, 150, (110, 56, 46)), (-600, 150, (0, 0, 0)), (-476, 160, (90, 50, 40)), (-590, 148, (90, 46, 34))): (s[0] and p.box((x, y, 136 + s[2] / 2 + (46 if s[2] == 34 else 0)), s, "Cloth", rnd.uniform(-.06, .06)))
    for k in range(3): x = -650 + k * 62; p.tube((x, -168, 136), (x, -168, 222), 27, "Boot" if k != 1 else "Bottom", 22); [p.tube((x, -168, z), (x, -168, z + 3), 28.4, "Steel", 22) for z in (162, 192, 220)]                                             # drums, lashed
    p.path([(-690, -140, 200), (-590, -139, 206), (-492, -140, 200)], 2, "Orange", 6)
    for j in range(5): r = 34 - j * 1.2; p.path([(-200 + math.cos(2 * pi * k / 20) * r, -150 + math.sin(2 * pi * k / 20) * r, 139 + j * 5) for k in range(21)], 3, "Cloth", 6)                                                                       # rope
    p.box((-420, -196, 170), (90, 12, 5), "Cloth"); [p.tube((x, -196, 136), (x, -196, 168), 2, "Steel", 6) for x in (-455, -385)]
    x, z = 610, 166                                                                                                                                                          # remote weapon station
    p.tube((x, 0, z - 6), (x, 0, z + 10), 58, "Hull", 26); p.tube((x, 0, z + 10), (x, 0, z + 34), 34, "Steel", 22); p.box((x, 0, z + 58), (92, 74, 50), "Hull"); [p.box((x + 4, s * 50, z + 62), (74, 22, 40), "Hull") for s in (-1, 1)]; p.box((x + 44, -40, z + 84), (24, 26, 24), "Boot"); p.tube((x + 56, -40, z + 84), (x + 58, -40, z + 84), 8, "Glass", 14)
    p.tube((x + 40, 0, z + 62), (x + 100, 0, z + 66), 9, "Steel", 14); p.tube((x + 100, 0, z + 66), (x + 220, 0, z + 74), 4.6, "Steel", 12); p.tube((x + 214, 0, z + 73.6), (x + 238, 0, z + 75), 7.4, "Boot", 12); [p.tube((x + 60 + k * 7, 0, z + 63.4 + k * .5), (x + 63 + k * 7, 0, z + 63.6 + k * .5), 11, "Boot", 12) for k in range(5)]
    p.box((880, 0, 194), (70, 56, 22), "Steel", 0, -.09); p.tube((872, -34, 212), (872, 34, 212), 13, "Steel", 16); p.path([(890, 0, 214), (960, 0, 210), (1004, 0, 206)], 3.4, "Steel", 6); p.box((1002, 0, 190), (30, 10, 46), "Steel", 0, .3); p.hull([(1012, y, zz) for y, zz in ((-22, 168), (22, 168), (0, 150), (0, 190))] + [(1026, 0, 168)], "Steel")   # windlass, anchor
    p.tube((-985, 0, 134), (-1000, 0, 320), 2.4, "Steel", 8); n, m = 12, 6; P = [[(-1000 - i * 9, math.sin(i * .9) * 7 * (i / n), 316 - j * 10 - i * 1.6) for j in range(m + 1)] for i in range(n + 1)]; p.grid(P, [[(0, 0, .5, 1)] * (m + 1) for _ in range(n + 1)], "Cloth")
    finish(p, .7)


def spray():
    """260 cards in one place; the material throws them (vertex colour = four random numbers of the card, UV = corner)"""
    rnd = random.Random(1); bm = bmesh.new(); col = bm.verts.layers.float_color.new("Col"); uv = bm.loops.layers.uv.new("UVMap")
    for i in range(260):
        c = (rnd.random(), rnd.random(), rnd.random(), rnd.random()); vs = []
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): v = bm.verts.new((a * .01, 0, b * .01)); v[col] = c; vs.append(v)
        f = bm.faces.new(vs)
        for l, q in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = q
    m = bpy.data.meshes.new("SM_Boat_Spray"); bm.to_mesh(m); bm.free(); m.materials.append(bpy.data.materials.get("Spray") or bpy.data.materials.new("Spray")); o = bpy.data.objects.new("SM_Boat_Spray", m); bpy.context.scene.collection.objects.link(o); return o


def sea():
    """rings round the boat, fine near it, 480 m to the end"""
    p = Part("SM_Boat_Sea", ["Water"]); rings = []; r = 0.0; w = 34.0; n = 220
    while r < 48000: r += w; w *= 1.030; rings.append(r)
    prev = None; c = p.vert((0, 0, 0)); T = 2 * pi / n
    for r in rings:
        cur = [p.vert((r * math.cos(T * k), r * math.sin(T * k), 0)) for k in range(n)]
        for k in range(n): p.face((c, cur[k], cur[(k + 1) % n]) if prev is None else (prev[k], cur[k], cur[(k + 1) % n], prev[(k + 1) % n]), "Water")
        prev = cur
    o = p.done(uv=0); facing_up(o); return o


hull(); house(); gear()
if args[0] != "-":
    for f in (spray, sea): s_ = f(); export(s_, args[0]); bpy.data.objects.remove(s_)
    for o in OBJ: export(o, args[0])
if len(args) > 1:
    c = lambda *a: (a, a); T = dict(Hull=c(.20, .24, .28), Boot=c(.03, .03, .035), Bottom=c(.30, .07, .05), Deck=c(.10, .11, .12), White=c(.75, .77, .78), Steel=c(.42, .44, .46), Rubber=c(.03, .03, .03), Orange=c(.85, .27, .05), Cloth=c(.20, .20, .14), Glass=c(.05, .10, .12), Cold=c(.4, .9, 1), Glow=c(1, .7, .35), Red=c(.8, .05, .04), Green=c(.1, .8, .3)); L = [(o, 0, 0, 0, 0) for o in OBJ]; s = args[1].replace(".png", "_%d.png")
    for i, (e, l, f) in enumerate([((1500, -1300, 520), (0, 0, 120), 26), ((-1700, 1000, 560), (-100, 0, 180), 26), ((40, 44, 318), (600, 0, 270), 20), ((-620, -330, 420), (-260, 60, 220), 22)]): view(L, s % i, e, l, lens=f, tint=T)
