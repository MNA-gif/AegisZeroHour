# Shared Blender helpers for our own environment kits (Arctic, Desert). Everything is written in Unreal coordinates (cm, x east,
# y north, z up); U() turns them into Blender's (the FBX export mirrors y).
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, noise


def U(x, y, z):
    return Vector((x / 100.0, -y / 100.0, z / 100.0))


def fbm(x, y, z=0.0, o=4, h=1.0):
    return noise.fractal((x, y, z), h, 2.0, o, noise_basis="PERLIN_ORIGINAL")


def ridged(x, y, z=0.0, o=5):
    return noise.ridged_multi_fractal((x, y, z), 0.9, 2.1, o, 1.0, 2.0, noise_basis="PERLIN_ORIGINAL")


def cells(x, y, z=0.0):
    """(distance to the nearest cell border, random 0..1 of the cell)"""
    d, p = noise.voronoi((x, y, z), distance_metric="DISTANCE", exponent=2.5)
    return d[1] - d[0], noise.cell(p[0] * 7.31 + Vector((3.1, 1.7, 0.4)))


class Part:
    def __init__(self, name, mats):
        self.name, self.mats, self.bm = name, mats, bmesh.new()
        self.col = self.bm.verts.layers.float_color.new("Col")

    def vert(self, p, c=(0, 0, 0, 1)):
        v = self.bm.verts.new(U(*p)); v[self.col] = c
        return v

    def face(self, vs, mat):
        f = self.bm.faces.new(vs); f.material_index = self.mats.index(mat)
        return f

    def hull(self, pts, mat, c=(0, 0, 0, 1)):
        g = bmesh.ops.convex_hull(self.bm, input=[self.vert(p, c) for p in pts])
        bmesh.ops.delete(self.bm, geom=list({v for k in ("geom_interior", "geom_unused") for v in g[k] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
        for f in g["geom"]:
            if f.is_valid and isinstance(f, bmesh.types.BMFace):
                f.material_index = self.mats.index(mat)

    def box(self, c, s, mat, yaw=0.0, pitch=0.0, roll=0.0, taper=1.0):
        cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
        pts = []
        for a in (-.5, .5):
            for b in (-.5, .5):
                for h in (-.5, .5):
                    k = taper if h > 0 else 1.0
                    x, y, z = a * s[0] * k, b * s[1] * k, h * s[2]
                    y, z = y * cr - z * sr, y * sr + z * cr
                    x, z = x * cp + z * sp, -x * sp + z * cp
                    pts.append((c[0] + x * cy - y * sy, c[1] + x * sy + y * cy, c[2] + z))
        self.hull(pts, mat)

    def tube(self, a, b, r, mat, n=10, r2=None):
        a, b = Vector(a), Vector(b); d = (b - a).normalized()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized(); v = d.cross(u)
        r2 = r if r2 is None else r2
        self.hull([tuple(p + (u * math.cos(t) + v * math.sin(t)) * q) for p, q in ((a, r), (b, max(r2, 0.1))) for t in [k * 2 * math.pi / n for k in range(n)]], mat)

    def path(self, pts, r, mat, n=8):
        for a, b in zip(pts, pts[1:]):
            self.tube(a, b, r, mat, n)

    def loft(self, stations, mat, pick=None, caps=True):
        rows = [[self.vert((x, y, z)) for y, z in ring] for x, ring in stations]
        n = len(rows[0])
        for i in range(len(rows) - 1):
            for k in range(n):
                m = pick(i, k) if pick else mat
                if m:
                    self.face((rows[i][k], rows[i][(k + 1) % n], rows[i + 1][(k + 1) % n], rows[i + 1][k]), m)
        if caps:
            for r in (rows[0], rows[-1]):
                self.face(r, mat)

    def grid(self, P, C, mat, keep=None):
        """P[i][j] = (x, y, z), C[i][j] = colour; keep(i, j) = False leaves a hole."""
        V_ = [[self.vert(p, c) for p, c in zip(rp, rc)] for rp, rc in zip(P, C)]
        for i in range(len(V_) - 1):
            for j in range(len(V_[0]) - 1):
                if keep is None or keep(i, j):
                    self.face((V_[i][j], V_[i + 1][j], V_[i + 1][j + 1], V_[i][j + 1]), mat)

    def done(self, bevel=0.0, angle=32.0, uv=2.0, smooth=True, flip=True):
        bm = self.bm
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        if flip:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        m = bpy.data.meshes.new(self.name); bm.to_mesh(m); bm.free()
        for n in self.mats:
            m.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
        o = bpy.data.objects.new(self.name, m); bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        if bevel:
            b = o.modifiers.new("b", "BEVEL"); b.width = bevel / 100.0; b.segments = 1; b.limit_method = "ANGLE"; b.angle_limit = math.radians(28)
            bpy.ops.object.modifier_apply(modifier="b")
        for p in m.polygons:
            p.use_smooth = smooth
        if smooth and angle < 180:
            m.set_sharp_from_angle(angle=math.radians(angle))
        if uv:
            bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.cube_project(cube_size=uv); bpy.ops.object.mode_set(mode="OBJECT")
        o.select_set(False)
        return o


def export(o, folder):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath="%s/%s.fbx" % (folder, o.name), use_selection=True, axis_forward="-Z", axis_up="Y", bake_space_transform=True,
                             mesh_smooth_type="FACE", colors_type="LINEAR")
    print("OK", o.name, len(o.data.polygons))


def facing_up(o):
    """Turns a heightfield so that its normals look up."""
    if sum(p.normal.z * p.area for p in o.data.polygons) < 0:
        o.data.flip_normals()


def sheet(objs, png, size=(1500, 900)):
    """Quick look: every object on a turntable grid, clay colours."""
    sc = bpy.context.scene
    x = 0.0
    for o in objs:
        r = max(o.dimensions) or 1.0
        k = 10.0 / r; o.scale = (k, k, k); c = sum((Vector(b) for b in o.bound_box), Vector()) / 8
        i = objs.index(o); o.location = Vector(((i % 5) * 11.5, -(i // 5) * 11.0, 0)) - c * k
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.30, 0.34, 0.40, 1)
    s = bpy.data.lights.new("s", "SUN"); s.energy = 3.5; so = bpy.data.objects.new("s", s); so.rotation_euler = (0.9, 0.2, 0.7); sc.collection.objects.link(so)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
    rows = (len(objs) + 4) // 5; t = Vector((23, -(rows - 1) * 5.5, 0)); cam.location = t + Vector((0, -46, 34 + rows * 4)); cam.data.lens = 34
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = png; bpy.ops.render.render(write_still=True)


def view(objs, png, eye, look, size=(960, 540), lens=24, sun=(0.95, 0.0, 0.6), tint=None):
    """One picture from inside the kit (Unreal coordinates, cm). objs = [(object, x, y, z, yaw degrees)]; vertex colour R darkens, G is sand."""
    sc = bpy.context.scene
    for o in sc.objects:
        o.hide_render = True
    for o, x, y, z, yaw in objs:
        o.hide_render = False; o.scale = (1, 1, 1); o.location = U(x, y, z); o.rotation_euler = (0, 0, -math.radians(yaw))
    if not sc.world:
        w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
        next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.45, 0.42, 0.40, 1)
        s = bpy.data.lights.new("s", "SUN"); s.energy = 4.0; bpy.data.objects.new("s", s); sc.collection.objects.link(bpy.data.objects["s"])
        c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.clip_end = 5000
        for m in bpy.data.materials:
            m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 0.9
            if tint and m.name in tint:
                a, d = tint[m.name]; at = t.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Col"; sep = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(at.outputs[0], sep.inputs[0])
                mx = t.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*a, 1); mx.inputs[7].default_value = (*d, 1); t.links.new(sep.outputs[1], mx.inputs[0])
                dk = t.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.inputs[7].default_value = (a[0] * .25, a[1] * .2, a[2] * .2, 1); t.links.new(sep.outputs[0], dk.inputs[0]); t.links.new(mx.outputs[2], dk.inputs[6])
                t.links.new(dk.outputs[2], b.inputs["Base Color"])
    for n in ("s", "c"):
        bpy.data.objects[n].hide_render = False
    bpy.data.objects["s"].rotation_euler = sun; cam = sc.camera; cam.data.lens = lens; cam.location = U(*eye)
    cam.rotation_euler = (U(*look) - U(*eye)).to_track_quat("-Z", "Y").to_euler()
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.filepath = png; bpy.ops.render.render(write_still=True)
