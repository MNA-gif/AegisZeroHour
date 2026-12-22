# GDD §7.1 / §19.7 · the Aegis evac helicopter "Kestrel" (own design, no third-party parts): faceted stealth transport with a
# shrouded tail fan. Parts share the pivot under the skids; nose = +X, open door on the left (-Y in Unreal).
# blender --background --factory-startup --python build_kestrel.py -- <out folder> [preview.png]
# Unreal y = -Blender y (axis -Z / Y export), so the model is written in Unreal coordinates through U().
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {}
for n, c, m, r in (("Paint", (0.035, 0.040, 0.047), 0.4, 0.42), ("Dark", (0.012, 0.012, 0.013), 0.1, 0.7), ("Metal", (0.30, 0.31, 0.33), 1.0, 0.35),
                   ("Glass", (0.010, 0.016, 0.020), 0.0, 0.05), ("Trim", (0.55, 0.22, 0.03), 0.2, 0.5), ("Cabin", (0.10, 0.11, 0.12), 0.1, 0.8), ("Glow", (0.25, 0.75, 1.0), 0.0, 0.4)):
    x = bpy.data.materials.new(n); x.use_nodes = True
    b = next(k for k in x.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = m; b.inputs["Roughness"].default_value = r
    if n == "Glow":
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = 4
    MATS[n] = x
NAMES = list(MATS)


def U(x, y, z):
    return Vector((x / 100.0, -y / 100.0, z / 100.0))


class Part:
    def __init__(self, name):
        self.name, self.bm = name, bmesh.new()

    def faces(self, fs, mat):
        for f in fs:
            f.material_index = NAMES.index(mat)

    def hull(self, pts, mat):
        """Convex solid round the points."""
        vs = [self.bm.verts.new(U(*p)) for p in pts]
        g = bmesh.ops.convex_hull(self.bm, input=vs)
        fs = [e for e in g["geom"] if isinstance(e, bmesh.types.BMFace)]
        bmesh.ops.delete(self.bm, geom=[v for v in g["geom_interior"] if isinstance(v, bmesh.types.BMVert)] + [v for v in g["geom_unused"] if isinstance(v, bmesh.types.BMVert)], context="VERTS")
        self.faces([f for f in fs if f.is_valid], mat)

    def box(self, c, s, mat, taper=1.0):
        self.hull([(c[0] + a * s[0] / 2, c[1] + b * s[1] / 2 * (taper if h > 0 else 1), c[2] + h * s[2] / 2) for a in (-1, 1) for b in (-1, 1) for h in (-1, 1)], mat)

    def tube(self, a, b, r, mat, n=12, r2=None):
        a, b = Vector(a), Vector(b); d = (b - a).normalized()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized(); v = d.cross(u)
        r2 = r if r2 is None else r2
        self.hull([tuple(p + (u * math.cos(t) + v * math.sin(t)) * q) for p, q in ((a, r), (b, max(r2, 0.1))) for t in [k * 2 * math.pi / n for k in range(n)]], mat)

    def ring(self, c, r0, r1, half, mat, n=40, axis="y"):
        """Duct: a tube with a hole, turned round Y."""
        vs = []
        for k in range(n):
            t = k * 2 * math.pi / n
            vs.append([self.bm.verts.new(U(c[0] + math.cos(t) * r, c[1] + s, c[2] + math.sin(t) * r)) for r, s in ((r0, -half * 0.8), (r1, -half), (r1, half), (r0, half * 0.8))])
        fs = []
        for k in range(n):
            a, b = vs[k], vs[(k + 1) % n]
            for q in range(4):
                fs.append(self.bm.faces.new((a[q], a[(q + 1) % 4], b[(q + 1) % 4], b[q])))
        self.faces(fs, mat)

    def loft(self, stations, mat, pick=None, caps=True):
        """Skin over cross sections: [(x, [(y, z), ...]), ...]; pick(i, k) may give another material per quad."""
        rows = [[self.bm.verts.new(U(x, y, z)) for y, z in ring] for x, ring in stations]
        n = len(rows[0]); fs = []
        for i in range(len(rows) - 1):
            for k in range(n):
                f = self.bm.faces.new((rows[i][k], rows[i][(k + 1) % n], rows[i + 1][(k + 1) % n], rows[i + 1][k]))
                m = pick(i, k) if pick else mat
                if m is None:
                    fs.append((f, None)); continue
                f.material_index = NAMES.index(m); fs.append((f, m))
        if caps:
            for r in (rows[0], rows[-1]):
                self.bm.faces.new(r).material_index = NAMES.index(mat)
        dead = [f for f, m in fs if m is None]
        bmesh.ops.delete(self.bm, geom=dead, context="FACES_ONLY")
        return fs

    def done(self, bevel=1.2):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        m = bpy.data.meshes.new(self.name); bm.to_mesh(m)
        for x in MATS.values():
            m.materials.append(x)
        o = bpy.data.objects.new(self.name, m); bpy.context.scene.collection.objects.link(o)
        if bevel:
            b = o.modifiers.new("b", "BEVEL"); b.width = bevel / 100.0; b.segments = 2; b.limit_method = "ANGLE"; b.angle_limit = math.radians(24); b.harden_normals = True
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        for md in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
        for p in m.polygons:
            p.use_smooth = True
        m.set_sharp_from_angle(angle=math.radians(32))
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.cube_project(cube_size=2.0); bpy.ops.object.mode_set(mode="OBJECT")
        o.select_set(False)
        return o


def section(w, zb, zt, wb=0.62, wt=0.52, mid=0.46):
    """Faceted ring (right side up, then left): belly, chine, side, shoulder, roof. 10 points."""
    h = zt - zb; zm = zb + h * mid
    half = [(w * wb, zb), (w, zb + h * 0.24), (w, zm + h * 0.12), (w * 0.90, zb + h * 0.80), (w * wt, zt)]
    return half + [(-y, z) for y, z in reversed(half)]


# ---------------------------------------------------------------- fuselage
B = Part("SM_Kestrel_Body")
st = [(392, section(12, 92, 118)), (372, section(38, 78, 134)), (318, section(74, 62, 172)), (250, section(98, 54, 222)), (176, section(112, 50, 250)), (128, section(116, 50, 256)),
      (16, section(116, 50, 258)), (-104, section(116, 52, 258)), (-150, section(114, 58, 256)), (-230, section(88, 92, 250)), (-330, section(48, 142, 240)), (-470, section(27, 172, 226)), (-596, section(17, 186, 220))]
# k: 0 lower side right, 1 side, 2 upper side, 3 shoulder, 4 roof, 5 shoulder left, 6 upper side left, 7 side left, 8 lower side left, 9 belly


def skin(i, k):
    if i in (1, 2, 3) and k in (2, 3, 4, 5, 6):
        return "Glass"                                       # canopy
    if i == 3 and k in (1, 7):
        return "Glass"                                       # front door window
    if i in (5, 6) and k in (6, 7):
        return None                                          # open cabin door on the left
    if i in (5, 6) and k == 2:
        return "Glass"                                       # cabin windows on the right
    return "Paint"


B.loft(st, "Paint", skin)
# Cabin inside: floor, ceiling, back wall, front wall with a gap, benches, straps, handle bars.
B.box((12, 0, 72), (226, 206, 8), "Cabin"); B.box((12, 6, 246), (226, 160, 6), "Cabin"); B.box((-100, 0, 158), (6, 196, 176), "Cabin"); B.box((124, 40, 158), (6, 116, 176), "Cabin")
B.box((12, 108, 120), (226, 4, 88), "Cabin")
B.box((-78, 4, 112), (40, 176, 10), "Dark"); B.box((-94, 4, 158), (9, 176, 84), "Dark"); B.box((10, 84, 112), (110, 38, 10), "Dark"); B.box((10, 101, 158), (110, 8, 84), "Dark")
for y in (-70, -24, 24, 70):
    B.box((-88, y, 160), (4, 7, 80), "Trim")
B.tube((-96, -86, 236), (118, -86, 236), 2.2, "Metal"); B.box((10, 0, 241), (60, 22, 4), "Glow")
# Door frame, slid-back door and its rail, step.
for a, b in (((128, -117, 74), (128, -106, 214)), ((-104, -117, 74), (-104, -106, 214))):
    B.tube(a, b, 4.5, "Dark", 8)
B.tube((128, -106, 215), (-250, -100, 215), 3.2, "Dark", 8); B.tube((130, -118, 72), (-106, -118, 72), 4.5, "Dark", 8)
B.hull([(x, y, z) for x, y, z in ((-112, -121, 84), (-226, -112, 104), (-226, -108, 206), (-112, -112, 210), (-112, -127, 84), (-226, -118, 104), (-226, -114, 206), (-112, -118, 210))], "Paint")
B.hull([(x, y, z) for x, y, z in ((-128, -124, 142), (-206, -117, 146), (-206, -112, 196), (-128, -117, 199), (-128, -128, 142), (-206, -121, 146), (-206, -116, 196), (-128, -121, 199))], "Glass")
# Canopy frames.
for x, w, zb, zt in ((318, 74, 62, 172), (250, 98, 54, 222), (176, 112, 50, 250)):
    s = section(w + 1.0, zb, zt + 1.0)
    for k in (2, 3, 4, 5, 6):
        a, b = s[k], s[(k + 1) % 10]
        B.tube((x, a[0], a[1]), (x, b[0], b[1]), 3.4, "Dark", 6)
for k in (3, 4, 5, 6):
    pts = [(x, *section(w + 0.8, zb, zt + 0.8)[k]) for x, w, zb, zt in ((372, 38, 78, 134), (318, 74, 62, 172), (250, 98, 54, 222), (176, 112, 50, 250))]
    for a, b in zip(pts, pts[1:]):
        B.tube(a, b, 2.6, "Dark", 6)
B.tube((330, 0, 176), (252, 0, 226), 2.6, "Dark", 6)
# Engine housings, intakes, exhausts, mast fairing.
for s in (1, -1):
    B.loft([(150, [(s * y, z) for y, z in ((30, 252), (86, 246), (92, 268), (78, 296), (36, 300))]), (20, [(s * y, z) for y, z in ((26, 252), (90, 246), (98, 270), (82, 306), (30, 312))]),
            (-130, [(s * y, z) for y, z in ((24, 250), (80, 244), (86, 264), (72, 296), (28, 302))]), (-236, [(s * y, z) for y, z in ((26, 244), (52, 242), (56, 254), (48, 272), (28, 276))])], "Paint")
    B.box((151, s * 60, 272), (6, 50, 38), "Dark"); [B.box((155, s * 60, 258 + q * 9), (5, 48, 2.4), "Metal") for q in range(4)]
    B.tube((-226, s * 40, 259), (-262, s * 50, 264), 15, "Metal", 14, 12); B.tube((-258, s * 49, 263), (-264, s * 51, 264), 9.5, "Dark", 14)
    for q in range(6):
        B.box((-30 - q * 13, s * 88, 284), (6, 14, 3), "Dark")
B.loft([(96, [(-24, 296), (24, 296), (16, 316), (-16, 316)]), (0, [(-34, 298), (34, 298), (20, 330), (-20, 330)]), (-110, [(-28, 294), (28, 294), (14, 318), (-14, 318)]), (-226, [(-12, 252), (12, 252), (6, 276), (-6, 276)])], "Paint")
B.tube((0, 0, 322), (0, 0, 352), 9, "Metal", 16); B.tube((0, 0, 330), (0, 0, 337), 17, "Dark", 16)
# Stub wings with pods, belly sensor, nose sensor ball, antennas, lights.
for s in (1, -1):
    B.hull([(x, s * y, z) for x, y, z in ((-60, 112, 96), (-150, 112, 96), (-60, 112, 106), (-150, 112, 104), (-86, 204, 88), (-140, 204, 88), (-86, 204, 94), (-140, 204, 94))], "Paint")
    B.tube((-40, s * 186, 74), (-172, s * 186, 74), 15, "Paint", 14); B.tube((-40, s * 186, 74), (-22, s * 186, 74), 15, "Dark", 14, 7); B.tube((-172, s * 186, 74), (-184, s * 186, 74), 12, "Dark", 14, 9)
    B.box((-112, s * 206, 92), (30, 4, 5), "Glow" if s > 0 else "Trim")
    # Skids.
    pts = [(214, 122, 34), (176, 124, 8), (150, 124, 5), (-190, 124, 5), (-206, 124, 9)]
    for a, b in zip(pts, pts[1:]):
        B.tube((a[0], s * a[1], a[2]), (b[0], s * b[1], b[2]), 5.2, "Dark", 10)
    for x in (112, -92):
        B.tube((x, s * 60, 60), (x, s * 124, 8), 4.6, "Dark", 10)
    B.box((14, s * 132, 22), (190, 14, 3), "Metal"); B.tube((100, s * 118, 40), (100, s * 134, 22), 2, "Dark", 6); B.tube((-70, s * 118, 40), (-70, s * 134, 22), 2, "Dark", 6)
B.tube((352, 0, 74), (352, 0, 58), 14, "Dark", 16, 17); B.tube((352, 0, 58), (352, 0, 46), 17, "Dark", 16, 9); B.box((368, 0, 58), (6, 12, 9), "Glass")
B.tube((196, 0, 48), (196, 0, 36), 13, "Metal", 16); B.tube((190, 0, 38), (206, 0, 34), 9, "Glow", 14)
for x, z, h in ((-300, 246, 34), (-392, 233, 26)):
    B.hull([(x, 1, z), (x, -1, z), (x - 14, 1, z), (x - 14, -1, z), (x - 12, 0.5, z + h), (x - 20, 0.5, z + h), (x - 12, -0.5, z + h), (x - 20, -0.5, z + h)], "Dark")
# Panel seams and hatches so that the flanks are not empty.
for x in (-190, -280, -400, -520):
    pass
for s in (1, -1):
    B.box((-186, s * 104, 170), (44, 5, 40), "Paint"); B.box((60, s * 117.5, 62), (60, 2, 5), "Trim"); B.box((-440, s * 30, 200), (60, 3, 14), "Trim")
    for q in range(5):
        B.box((206, s * (111 - q * 0.2), 96 + q * 7), (34, 3, 2.2), "Dark")
# Tail: shrouded fan, fin, planes.
B.ring((-662, 0, 214), 58, 76, 17, "Paint"); B.ring((-662, 0, 214), 56.5, 59, 13, "Metal")
B.hull([(-588, y * 13, z) for y in (-1, 1) for z in (176, 236)] + [(-612, y * 15, z) for y in (-1, 1) for z in (164, 262)], "Paint")
B.hull([(x, y * w, z) for x, z, w in ((-620, 272, 9), (-716, 262, 7), (-690, 372, 3), (-746, 372, 3)) for y in (-1, 1)], "Paint")
B.hull([(x, y * w, z) for x, z, w in ((-636, 152, 8), (-704, 158, 6), (-668, 112, 3), (-700, 112, 3)) for y in (-1, 1)], "Paint")
B.hull([(x, y, z) for x, y, z in ((-690, 92, 368), (-740, 92, 368), (-690, -92, 368), (-740, -92, 368), (-694, 92, 374), (-738, 92, 374), (-694, -92, 374), (-738, -92, 374))], "Paint")
for q in range(4):
    t = q * math.pi / 2 + 0.6
    B.tube((-662, 9, 214), (-662 + math.cos(t) * 58, 9, 214 + math.sin(t) * 58), 3, "Dark", 6)
B.tube((-662, -4, 214), (-662, 14, 214), 14, "Metal", 14); B.box((-746, 0, 382), (8, 6, 9), "Trim")
body = B.done()

# ---------------------------------------------------------------- rotors (their hub is at the pivots given in the data asset)
R = Part("SM_Kestrel_MainRotor")
for q in range(5):
    t = q * 2 * math.pi / 5
    rot = lambda x, y, z: (x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t), z)
    R.hull([rot(*p) for p in ((14, -6, 350), (14, 6, 350), (70, -7, 351), (70, 7, 351), (14, -6, 356), (14, 6, 356), (70, -7, 355), (70, 7, 355))], "Metal")
    R.hull([rot(*p) for p in ((62, -13, 351), (62, 12, 353), (500, -13, 357), (500, 12, 359), (62, -13, 353.5), (62, 12, 354.5), (500, -13, 358.5), (500, 12, 360))], "Dark")
    R.hull([rot(*p) for p in ((500, -13, 357), (500, 12, 359), (536, -26, 353), (536, -8, 354), (500, -13, 358.5), (500, 12, 360), (536, -26, 354), (536, -8, 355))], "Trim")
    R.tube(rot(26, -9, 340), rot(58, -9, 351), 1.7, "Metal", 6)
R.tube((0, 0, 344), (0, 0, 362), 17, "Metal", 20, 13); R.tube((0, 0, 362), (0, 0, 369), 13, "Dark", 20, 6)
rotor = R.done(0.5)
T = Part("SM_Kestrel_TailFan")
for q in range(9):
    t = q * 2 * math.pi / 9
    c, s = math.cos(t), math.sin(t)
    T.hull([(-662 + c * r - s * w, y, 214 + s * r + c * w) for r, w, y in ((9, -5, -6), (9, 5, 2), (55, -7, -4), (55, 7, 1), (9, -5, -4), (9, 5, 4), (55, -7, -2.6), (55, 7, 2.4))], "Dark")
T.tube((-662, -12, 214), (-662, 4, 214), 11, "Metal", 16)
fan = T.done(0.3)

for o in (body, rotor, fan):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath="%s/%s.fbx" % (args[0], o.name), use_selection=True, axis_forward="-Z", axis_up="Y", bake_space_transform=True, mesh_smooth_type="FACE")
    print("OK", o.name, len(o.data.polygons))

if len(args) > 1:
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    next(k for k in w.node_tree.nodes if k.type == "BACKGROUND").inputs[0].default_value = (0.32, 0.36, 0.42, 1)
    for loc, e in (((4, 9, 9), 1800), ((-8, 6, 4), 900), ((6, -8, 5), 900)):
        l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = 5; lo = bpy.data.objects.new("l", l); lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 1.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(lo)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 40
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = 1100, 640
    for i, loc in enumerate(((8.5, 8.5, 3.2), (-11, 7, 4.5), (0.2, 7.5, 1.9), (9, -7, 1.4))):
        cam.location = loc; cam.rotation_euler = (Vector((-0.9 if i != 2 else 0, 0, 1.7)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = args[1].replace(".png", "_%d.png" % i); bpy.ops.render.render(write_still=True)
