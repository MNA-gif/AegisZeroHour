# GDD §18.11 Chapter 1 buildings · helpers for the building models (exec()'d by b_*.py, Blender 5.x in the background).
# Units are metres here, centimetres in Unreal. UV0 is in METRES on every face (u along the wall, v up), so one facade
# material fits every building. Low poly on purpose: the detail is in the silhouette and in the facade material.
import bpy, bmesh, math, os, random, sys
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath or sys.argv[sys.argv.index("--") + 1]))
VIEW = {   # colours for the preview render only
    "Facade": (0.30, 0.31, 0.34), "Glass": (0.10, 0.16, 0.22), "Trim": (0.50, 0.49, 0.46), "Dark": (0.12, 0.12, 0.13),
    "Beacon": (0.9, 0.05, 0.03), "Lit": (1.0, 0.75, 0.4), "Steel": (0.55, 0.22, 0.10), "Clad": (0.33, 0.38, 0.42),
    "Hull": (0.10, 0.12, 0.17), "HullRed": (0.35, 0.06, 0.05), "White": (0.75, 0.75, 0.72), "BoxA": (0.45, 0.10, 0.08),
    "BoxB": (0.10, 0.20, 0.38), "BoxC": (0.12, 0.28, 0.16), "BoxD": (0.50, 0.28, 0.08), "Paint": (0.60, 0.58, 0.50),
    "Wood": (0.30, 0.20, 0.12), "Card": (0.42, 0.29, 0.17), "Roof": (0.16, 0.17, 0.18), "Sign": (0.85, 0.85, 0.80),
}


class Mesh:
    def __init__(s, name):
        s.name, s.v, s.f, s.uv, s.m, s.slots = name, [], [], [], [], []

    def slot(s, name):
        if name not in s.slots:
            s.slots.append(name)
        return s.slots.index(name)

    def face(s, pts, uvs, mat):
        """pts counter-clockwise seen from outside."""
        i = len(s.v)
        s.v += [tuple(p) for p in pts]
        s.f.append(tuple(range(i, i + len(pts))))
        s.uv += [tuple(u) for u in uvs]
        s.m.append(s.slot(mat))

    def prism(s, poly, z0, z1, wall="Facade", top="Dark", bottom=None, top_poly=None, u0=0.0):
        """Extruded polygon (counter-clockwise from above). u runs along the outline, v is the height."""
        tp = top_poly or poly
        u = u0
        n = len(poly)
        for i in range(n):
            a, b, c, d = poly[i], poly[(i + 1) % n], tp[(i + 1) % n], tp[i]
            l = math.dist(a, b)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (c[0], c[1], z1), (d[0], d[1], z1)],
                   [(u, z0), (u + l, z0), (u + l, z1), (u, z1)], wall)
            u += l
        if top:
            s.face([(p[0], p[1], z1) for p in tp], [(p[0], p[1]) for p in tp], top)
        if bottom:
            s.face([(p[0], p[1], z0) for p in reversed(poly)], [(p[0], p[1]) for p in reversed(poly)], bottom)

    def box(s, x0, x1, y0, y1, z0, z1, mat="Trim", top=None, bottom=True):
        s.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, mat, top or mat, (top or mat) if bottom else None)

    def cbox(s, c, size, mat="Trim"):
        s.box(c[0] - size[0] / 2, c[0] + size[0] / 2, c[1] - size[1] / 2, c[1] + size[1] / 2, c[2] - size[2] / 2, c[2] + size[2] / 2, mat)

    def bar(s, a, b, w, mat="Steel", h=None):
        """Square bar between two points (truss members)."""
        a, b = Vector(a), Vector(b)
        d = (b - a)
        L = d.length
        z = d.normalized()
        x = z.cross(Vector((0, 0, 1)))
        if x.length < 1e-3:
            x = Vector((1, 0, 0))
        x.normalize()
        y = x.cross(z).normalized()     # x, y, z: right handed enough for a bar seen from outside
        hw, hh = w / 2, (h or w) / 2
        ring = [x * -hw + y * -hh, x * hw + y * -hh, x * hw + y * hh, x * -hw + y * hh]
        nrm = (ring[1] - ring[0]).cross(ring[2] - ring[1])
        if nrm.dot(z) < 0:
            ring.reverse()
        for i in range(4):
            p, q = ring[i], ring[(i + 1) % 4]
            l = (q - p).length
            s.face([a + p, a + q, b + q, b + p], [(0, 0), (l, 0), (l, L), (0, L)], mat)
        s.face([b + r for r in ring], [(0, 0), (w, 0), (w, w), (0, w)], mat)
        s.face([a + r for r in reversed(ring)], [(0, 0), (w, 0), (w, w), (0, w)], mat)

    def cyl(s, x, y, z0, z1, r, mat="Trim", n=10, r1=None, top=None):
        P = [(x + r * cos(2 * pi * i / n), y + r * sin(2 * pi * i / n)) for i in range(n)]
        r1 = r if r1 is None else r1
        T = [(x + r1 * cos(2 * pi * i / n), y + r1 * sin(2 * pi * i / n)) for i in range(n)]
        s.prism(P, z0, z1, mat, top or mat, top or mat, T)

    def pipe(s, a, b, r, mat="Steel", n=8):
        a, b = Vector(a), Vector(b)
        z = (b - a).normalized()
        x = z.orthogonal().normalized()
        y = z.cross(x)
        L = (b - a).length
        ring = [x * r * cos(2 * pi * i / n) + y * r * sin(2 * pi * i / n) for i in range(n)]
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            u0, u1 = i * 2 * pi * r / n, (i + 1) * 2 * pi * r / n
            s.face([a + p, a + q, b + q, b + p], [(u0, 0), (u1, 0), (u1, L), (u0, L)], mat)
        s.face([b + r_ for r_ in ring], [(r_.x, r_.y) for r_ in ring], mat)
        s.face([a + r_ for r_ in reversed(ring)], [(r_.x, r_.y) for r_ in reversed(ring)], mat)

    def build(s):
        me = bpy.data.meshes.new(s.name)
        me.from_pydata(s.v, [], s.f)
        lay = me.uv_layers.new(name="UVMap")
        for i, u in enumerate(s.uv):
            lay.data[i].uv = u
        for n in s.slots:
            m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
            m.diffuse_color = (*VIEW.get(n, (0.5, 0.5, 0.5)), 1)
            me.materials.append(m)
        for i, p in enumerate(me.polygons):
            p.material_index = s.m[i]
        me.validate()
        bm = bmesh.new()                       # weld, then smooth everything flatter than 32 degrees (round pipes, sharp boxes)
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=radians(32))
        ob = bpy.data.objects.new(s.name, me)
        bpy.context.scene.collection.objects.link(ob)
        tris = sum(len(f) - 2 for f in s.f)
        d = ob.dimensions
        print("BUILT %-24s tris=%5d size=%.1f x %.1f x %.1f m slots=%s" % (s.name, tris, d.x, d.y, d.z, s.slots))
        return ob


def rect(x0, x1, y0, y1, ch=0.0):
    if ch <= 0:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [(x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch), (x1 - ch, y1), (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch)]


def ngon(r, n, x=0.0, y=0.0, a0=0.0):
    return [(x + r * cos(a0 + 2 * pi * i / n), y + r * sin(a0 + 2 * pi * i / n)) for i in range(n)]


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'


def export(ob):
    for o in bpy.context.scene.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    loc = ob.location.copy()
    ob.location = (0, 0, 0)
    bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, ob.name + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_mesh_modifiers=True, add_leaf_bones=False, bake_space_transform=True)
    ob.location = loc


def preview(path, eye, target, lens=35, size=(1600, 900)):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = 'STUDIO', 'MATERIAL', True, False
    sc.view_settings.view_transform, sc.view_settings.exposure = 'Standard', 0.8
    sh.show_backface_culling = True
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    cam.data.lens, cam.data.clip_end = lens, 5000
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, name + ".blend"), compress=True)
