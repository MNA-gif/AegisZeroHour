# GDD §21.0 (Karahan 23.12.2026) · hard-surface helpers for our own weapons, arms and machines (Blender 5.3, run headless).
# Unreal coordinates in cm (x, y, z) like kit_lib; U() mirrors y for Blender, the FBX export mirrors it back.
# Every solid stays its own object until done(): boolean cuts, then a two-step bevel. Vertex colour "Col": R = edge (paint worn off), G = cavity
# (dirt, 1 = deep), B = a random grey per solid. The Unreal material M_HardSurface reads them.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

TAU = 2 * math.pi


def U(p): return Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0))
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)


def arc(c, r, a0, a1, n):
    """points on an arc in a 2D plane (degrees)"""
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def rnd(poly, r, seg=3, only=None):
    """rounds the corners of a closed 2D outline; r = radius or {index: radius}"""
    out, n = [], len(poly)
    for i, p in enumerate(poly):
        q = r.get(i, 0) if isinstance(r, dict) else r
        a, b, c = Vector(poly[i - 1]), Vector(p), Vector(poly[(i + 1) % n]); u, v = a - b, c - b
        q = min(q, u.length * 0.48, v.length * 0.48)
        if q <= 0.001: out.append(tuple(b)); continue
        s, e = b + u.normalized() * q, b + v.normalized() * q
        out += [tuple(s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t) for t in [k / seg for k in range(seg + 1)]]
    return out


def inset(poly, d):
    """moves a closed 2D outline inwards"""
    n = len(poly); area = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(n)); s = 1 if area > 0 else -1; out = []
    for i in range(n):
        a, b, c = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n]); u, v = (b - a), (c - b)
        u = u.normalized() if u.length > 1e-6 else v.normalized(); v = v.normalized() if v.length > 1e-6 else u
        n1, n2 = Vector((-u.y, u.x)) * s, Vector((-v.y, v.x)) * s; m = n1 + n2; m = m.normalized() if m.length > 1e-6 else n1
        out.append(tuple(b + m * (d / max(m.dot(n1), 0.35))))
    return out


class Kit:
    """collects solids for one mesh"""

    def __init__(self, name, mats, bevel=0.07, seed=1, flipx=False):
        self.name, self.mats, self.bevel, self.solids, self.rng = name, list(mats), bevel, [], random.Random(seed)
        self.xf = Matrix.Diagonal((-1, 1, 1, 1)) if flipx else Matrix.Identity(4)      # transform (Unreal cm) of the next solids; flipx: drawn for the other side

    # --- transforms: with kit.at(...): ...
    def at(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), axes=None):
        """rot = degrees about x, y, z (applied x first); axes = (X, Y, Z) direction vectors instead"""
        kit = self
        if axes: M = Matrix([list(a) for a in axes]).transposed().to_4x4()
        else: M = Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X")
        M = Matrix.Translation(Vector(loc)) @ M @ Matrix.Diagonal((*scale, 1))

        class _At:
            def __enter__(s): s.old = kit.xf; kit.xf = kit.xf @ M
            def __exit__(s, *a): kit.xf = s.old
        return _At()

    def _obj(self, bm, mat, bevel, keep=True):
        for v in bm.verts: v.co = U(self.xf @ v.co)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        m = bpy.data.meshes.new("s"); bm.to_mesh(m); bm.free(); o = bpy.data.objects.new("s", m); bpy.context.scene.collection.objects.link(o)
        for n in self.mats: m.materials.append(material(n))
        for p in m.polygons: p.material_index = self.mats.index(mat)
        o["bevel"] = self.bevel if bevel is None else bevel
        if keep: self.solids.append(o)
        return o

    # --- solids
    def rings(self, rings, mat, bevel=None, close=True, caps=True, keep=True, loop=False):
        """skin over rings of 3D points (every ring has the same count)"""
        bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in rings]; n = len(rings[0]); m = n if close else n - 1
        for i in range(len(V) if loop else len(V) - 1):
            a, b = V[i], V[(i + 1) % len(V)]
            for k in range(m):
                q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
                try: bm.faces.new(q)
                except ValueError: pass
        if caps and not loop: bm.faces.new(V[0]); bm.faces.new(V[-1])
        return self._obj(bm, mat, bevel, keep)

    def prism(self, prof, x0, x1, mat, ch=0.0, bevel=None, keep=True, plane="yz"):
        """closed outline pulled from x0 to x1 (plane yz: outline (y, z)); ch = chamfer of both ends"""
        P = {"yz": lambda x, a, b: (x, a, b), "xz": lambda x, a, b: (a, x, b), "xy": lambda x, a, b: (a, b, x)}[plane]
        if ch > 0:
            i = inset(prof, ch); s = 1 if x1 > x0 else -1
            R = [[P(x0, *q) for q in i], [P(x0 + s * ch, *q) for q in prof], [P(x1 - s * ch, *q) for q in prof], [P(x1, *q) for q in i]]
        else: R = [[P(x0, *q) for q in prof], [P(x1, *q) for q in prof]]
        return self.rings(R, mat, bevel, keep=keep)

    def both(self, prof, x0, x1, mat, **kw): return [self.prism(prof, x0, x1, mat, **kw), self.prism(prof, -x0, -x1, mat, **kw)]
    def slab(self, prof, w, mat, ch=0.0, **kw): return self.prism(prof, -w / 2, w / 2, mat, ch, **kw)

    def box(self, c, s, mat, ch=0.0, bevel=None, keep=True):
        x, y, z = c; a, b, h = s[0] / 2, s[1] / 2, s[2] / 2
        return self.prism([(y - b, z - h), (y + b, z - h), (y + b, z + h), (y - b, z + h)], x - a, x + a, mat, ch, bevel, keep)

    def lathe(self, prof, mat, o=(0, 0, 0), d=(0, 1, 0), n=32, bevel=None, keep=True, a0=0.0):
        """profile [(distance along d, radius)]; radius 0 closes an end. A profile that ends where it starts is a ring."""
        d = Vector(d).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized(); v = d.cross(u); o = Vector(o); R = []
        loop = len(prof) > 2 and prof[0] == prof[-1]
        for t, r in (prof[:-1] if loop else prof): R.append([tuple(o + d * t + (u * math.cos(a0 + TAU * k / n) + v * math.sin(a0 + TAU * k / n)) * max(r, 0.002)) for k in range(n)])
        return self.rings(R, mat, bevel, keep=keep, loop=loop)

    def cyl(self, a, b, r, mat, n=24, r2=None, **kw):
        a, b = Vector(a), Vector(b); return self.lathe([(0, r), ((b - a).length, r if r2 is None else r2)], mat, a, b - a, n, **kw)

    def ring(self, c, d, r0, r1, w, mat, n=32, **kw):
        """flat ring round axis d, inner radius r0, outer r1, width w"""
        return self.lathe([(-w / 2, r0), (-w / 2, r1), (w / 2, r1), (w / 2, r0), (-w / 2, r0)], mat, c, d, n, **kw)

    def ball(self, c, r, mat, n=20, squash=(1, 1, 1), **kw):
        R = [[(c[0] + r * squash[0] * math.cos(TAU * k / n) * math.sin(math.pi * i / (n // 2)), c[1] + r * squash[1] * math.sin(TAU * k / n) * math.sin(math.pi * i / (n // 2)), c[2] + r * squash[2] * math.cos(math.pi * i / (n // 2)))
              for k in range(n)] for i in range(1, n // 2)]
        return self.rings(R, mat, 0.0, **kw)

    def sweep(self, pts, r, mat, n=10, bevel=0.0, steps=6):
        """round cable through points (Catmull-Rom)"""
        P = [Vector(p) for p in pts]; Q = []
        for i in range(len(P) - 1):
            a, b, c, e = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            for k in range(steps): t = k / steps; Q.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
        Q.append(P[-1]); R = []; up = Vector((0.13, 0.21, 0.97))
        for i, q in enumerate(Q):
            d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); u = d.cross(up).normalized(); v = d.cross(u)
            rr = r(i / (len(Q) - 1)) if callable(r) else r
            R.append([tuple(q + (u * math.cos(TAU * k / n) + v * math.sin(TAU * k / n)) * rr) for k in range(n)])
        return self.rings(R, mat, bevel)

    def bolt(self, c, d, r=0.32, h=0.16, mat="Steel", hexa=True):
        """screw head with a socket"""
        d = Vector(d).normalized(); o = self.lathe([(-0.1, r), (h * 0.7, r), (h, r * 0.8), (h, r * 0.5), (h * 0.35, r * 0.46), (h * 0.35, 0)], mat, c, d, 6 if hexa else 14, bevel=0.0)
        return o

    def text(self, s, c, d, up, size, mat, depth=0.03):
        """raised lettering: c = left end of the base line, d = reading direction, up = letter direction"""
        cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = size; cu.extrude = depth; cu.resolution_u = 2; t = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(t)
        m = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); bm = bmesh.new(); bm.from_mesh(m)
        d, up = Vector(d).normalized(), Vector(up).normalized(); nrm = d.cross(up)
        for v in bm.verts: v.co = Vector(c) + d * v.co.x + up * v.co.y + nrm * v.co.z
        old, self.xf = self.xf, Matrix.Identity(4)          # lettering is never mirrored: real Unreal coordinates
        o = self._obj(bm, mat, 0.0); self.xf = old
        return o

    # --- boolean
    def cut(self, targets, cutters, join=False):
        targets = targets if isinstance(targets, (list, tuple)) else [targets]; cutters = cutters if isinstance(cutters, (list, tuple)) else [cutters]
        for t in targets:
            for c in cutters:
                b = t.modifiers.new("c", "BOOLEAN"); b.operation = "UNION" if join else "DIFFERENCE"; b.object = c; b.solver = "MANIFOLD"      # EXACT lost whole solids with rounded outlines
            v = volume(t); apply(t)
            if not join and volume(t) < v * 0.02: raise RuntimeError("boolean ate a solid of %.1f cm3" % v)
        for c in cutters:
            if c in self.solids: self.solids.remove(c)
            bpy.data.objects.remove(c)
        return targets[0]

    def mirrored(self, objs, axis=0):
        """copies solids to the other side of the yz plane (Unreal x)"""
        out = []
        for o in objs if isinstance(objs, (list, tuple)) else [objs]:
            c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
            bm = bmesh.new(); bm.from_mesh(c.data)
            for v in bm.verts: v.co[axis] = -v.co[axis]
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(c.data); bm.free(); self.solids.append(c); out.append(c)
        return out

    # --- finish
    def done(self, ao=2.0, rays=20, smooth=40.0, segments=2):
        edge = material("EDGE"); meshes = []
        for o in self.solids:
            w = o["bevel"]; m = o.data
            if w > 0:
                m.materials.append(edge); clean(m); keep = m.copy(); size = area(m)
                for width, seg, miter in ((w, segments, "MITER_ARC"), (w, segments, "MITER_SHARP"), (w * .6, 1, "MITER_SHARP"), (w * .3, 1, "MITER_SHARP"), (0, 0, "")):
                    if width == 0: print("  no bevel on a solid of", self.name); break
                    b = o.modifiers.new("b", "BEVEL"); b.width = width / 100.0; b.segments = seg; b.limit_method = "ANGLE"; b.angle_limit = math.radians(30); b.material = len(m.materials) - 1
                    b.use_clamp_overlap = True; b.miter_outer = miter; apply(o); m = o.data
                    if sound(m, keep, size): break
                    o.data = keep.copy(); m = o.data
            bm = bmesh.new(); bm.from_mesh(m); col = bm.loops.layers.float_color.new("Col"); e = len(self.mats); g = self.rng.random()
            new = [f for f in bm.faces if f.material_index >= e]
            for f in bm.faces:
                q = 1.0 if f.material_index >= e else 0.0
                for l in f.loops: l[col] = (q, 0.0, g, 1.0)
            todo = set(new)
            while todo:
                done = {f: n for f in todo for n in [next((x.material_index for ed in f.edges for x in ed.link_faces if x not in todo), None)] if n is not None}
                if not done:
                    for f in todo: f.material_index = 0
                    break
                for f, n in done.items(): f.material_index = n
                todo -= set(done)
            bm.to_mesh(m); bm.free()
            while len(m.materials) > e: m.materials.pop()
            meshes.append(o)
        bpy.ops.object.select_all(action="DESELECT")
        for o in meshes: o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = self.name
        m = o.data
        for p in m.polygons: p.use_smooth = True
        m.set_sharp_from_angle(angle=math.radians(smooth))
        n = o.modifiers.new("n", "WEIGHTED_NORMAL"); n.keep_sharp = True; n.weight = 60; apply(o); m = o.data
        if ao: self._ao(o, ao / 100.0, rays)
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.cube_project(cube_size=0.1); bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False)
        self.solids = []
        return o

    def _ao(self, o, dist, rays):
        m = o.data; bm = bmesh.new(); bm.from_mesh(m); bvh = BVHTree.FromBMesh(bm); bm.normal_update(); rng = random.Random(3); dirs = []
        while len(dirs) < rays:
            v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
            if 0.05 < v.length < 1: dirs.append(v.normalized())
        ao = []
        for v in bm.verts:
            p = v.co + v.normal * 2e-4; h = 0.0
            for d in dirs:
                q = d if d.dot(v.normal) > 0 else -d; r = bvh.ray_cast(p, q, dist)
                if r[0] is not None: h += (1 - r[3] / dist) * q.dot(v.normal)
            ao.append(min(1.0, 2.0 * h / rays))
        bm.free(); c = m.color_attributes["Col"]
        for l in m.loops:
            q = c.data[l.index].color; c.data[l.index].color = (q[0], ao[l.vertex_index], q[2], 1.0)


def area(m): return sum(p.area for p in m.polygons)


def clean(m):
    """booleans leave slivers that make the bevel shoot spikes"""
    bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.dissolve_degenerate(bm, dist=2e-5, edges=bm.edges)
    big = [f for f in bm.faces if len(f.verts) > 8]
    if big: bmesh.ops.triangulate(bm, faces=big, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.join_triangles(bm, faces=[f for f in bm.faces if len(f.verts) == 3], angle_face_threshold=0.01, angle_shape_threshold=3.14)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(m); bm.free()


def sound(m, old, size):
    """a good bevel stays inside the solid's box and never adds much surface"""
    for i in range(3):
        a = [v.co[i] for v in m.vertices]; b = [v.co[i] for v in old.vertices]
        if min(a) < min(b) - 2e-5 or max(a) > max(b) + 2e-5: return False
    return area(m) < size * 1.03


def volume(o):
    bm = bmesh.new(); bm.from_mesh(o.data); v = abs(bm.calc_volume()) * 1e6; bm.free(); return v


def apply(o):
    dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); old = o.data; o.modifiers.clear(); o.data = m; bpy.data.meshes.remove(old)


# --- look: the same numbers go to Unreal (setup scripts import LOOK)
LOOK = {   # colour, metallic, roughness, worn-edge colour, glow
    "Shell": ((0.030, 0.034, 0.040), 0.25, 0.42, (0.33, 0.34, 0.36), 0), "Panel": ((0.20, 0.215, 0.235), 0.15, 0.45, (0.45, 0.46, 0.48), 0),
    "Steel": ((0.23, 0.235, 0.25), 1.0, 0.34, (0.62, 0.63, 0.65), 0), "Dark": ((0.035, 0.037, 0.042), 0.9, 0.38, (0.36, 0.37, 0.39), 0),
    "Rubber": ((0.013, 0.013, 0.015), 0.0, 0.72, (0.035, 0.035, 0.038), 0), "Accent": ((0.62, 0.17, 0.02), 0.1, 0.42, (0.55, 0.50, 0.45), 0),
    "Brass": ((0.62, 0.40, 0.14), 1.0, 0.28, (0.85, 0.66, 0.36), 0), "Glow": ((0.05, 0.55, 1.0), 0.0, 0.4, (0.05, 0.55, 1.0), 9.0), "Lens": ((0.004, 0.005, 0.008), 0.0, 0.06, (0.01, 0.01, 0.012), 0),
    "Mark": ((0.62, 0.64, 0.66), 0.0, 0.55, (0.62, 0.64, 0.66), 0)}


def material(n):
    m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True
    if n == "EDGE": return m
    c, me, ro, ec, gl = LOOK.get(n, LOOK["Shell"]); t = m.node_tree; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); N = t.nodes.new
    at = N("ShaderNodeVertexColor"); at.layer_name = "Col"; sp = N("ShaderNodeSeparateColor"); t.links.new(at.outputs[0], sp.inputs[0])
    tc = N("ShaderNodeTexCoord"); no = N("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 60; no.inputs["Detail"].default_value = 6; t.links.new(tc.outputs["Object"], no.inputs["Vector"])
    ma = N("ShaderNodeMath"); ma.operation = "MULTIPLY"; t.links.new(sp.outputs[0], ma.inputs[0]); st = N("ShaderNodeMapRange"); st.inputs[1].default_value = 0.42; st.inputs[2].default_value = 0.58; t.links.new(no.outputs[0], st.inputs[0]); t.links.new(st.outputs[0], ma.inputs[1])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*c, 1); mx.inputs[7].default_value = (*ec, 1); t.links.new(ma.outputs[0], mx.inputs[0])
    dk = N("ShaderNodeMix"); dk.data_type = "RGBA"; dk.inputs[7].default_value = (c[0] * .15, c[1] * .15, c[2] * .15, 1); t.links.new(sp.outputs[1], dk.inputs[0]); t.links.new(mx.outputs[2], dk.inputs[6]); t.links.new(dk.outputs[2], b.inputs["Base Color"])
    rm = N("ShaderNodeMapRange"); rm.inputs[3].default_value = max(0.03, ro - 0.1); rm.inputs[4].default_value = min(1, ro + 0.12); t.links.new(no.outputs[0], rm.inputs[0]); t.links.new(rm.outputs[0], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = me
    if gl: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = gl
    return m


def export(o, folder):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; os.makedirs(folder, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath="%s/%s.fbx" % (folder, o.name), use_selection=True, axis_forward="-Z", axis_up="Y", bake_space_transform=True, mesh_smooth_type="FACE", colors_type="LINEAR")
    print("OK", o.name, len(o.data.polygons), "faces")


def shoot(png, views, size=(1280, 720), samples=20, world=0.35):
    """views = [(eye, look, lens)] in Unreal cm; writes png with _1, _2 ... and prints their names"""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"
    try:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
        for d in p.devices: d.use = True
        sc.cycles.device = "GPU"
    except Exception as e: print("CPU render", e)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (world, world * 1.06, world * 1.16, 1)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.005; sc.render.resolution_x, sc.render.resolution_y = size
    L = []
    for i, (eye, look, lens) in enumerate(views, 1):
        for l in L: bpy.data.objects.remove(l)
        L = []; e, k = U(eye), U(look); D = (e - k).length; f = (k - e).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f)
        for off, en, sz, c in ((-f * 0.6 - r * 1.0 + u * 0.9, 26, 0.9, (1, .96, .9)), (-f * 0.2 + r * 1.2 + u * 0.3, 14, 0.5, (.75, .87, 1)), (f * 0.9 + u * 0.8 + r * .3, 30, 0.6, (.8, .9, 1))):
            a = bpy.data.lights.new("a", "AREA"); a.energy = en * D * D; a.size = sz * D; a.color = c; lo = bpy.data.objects.new("a", a); sc.collection.objects.link(lo); lo.location = k + off * D; lo.rotation_euler = (-off).to_track_quat("-Z", "Y").to_euler(); L.append(lo)
        cam.location = e; cam.data.lens = lens; cam.rotation_euler = (k - e).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = png.replace(".png", "_%d.png" % i); bpy.ops.render.render(write_still=True)
    print("SHOT", png)
