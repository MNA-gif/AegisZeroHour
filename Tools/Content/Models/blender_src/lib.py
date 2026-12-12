# Shared helpers for AEGIS prop generation. exec()'d at the top of every batch script.
import bpy, bmesh, math, random, os
from math import radians, sin, cos, pi, sqrt
from mathutils import Vector, Matrix, noise

OUT = "C:/Users/Karahan/Desktop/aegis/AegisZeroHour/Tools/Content/Models"
SHOTS = "C:/Users/Karahan/AppData/Local/Temp/claude/s/591260538610/scratchpad/shots"
TAG = "aegis_prop"
SCN = "AegisProps"

PALETTE = {  # name: (base rgba, metallic, roughness, emission rgb or None)
    "M_Metal":     ((0.34, 0.35, 0.37, 1), 1.0, 0.38, None),
    "M_Armor":     ((0.66, 0.68, 0.70, 1), 0.0, 0.45, None),
    "M_ArmorCore": ((0.09, 0.09, 0.10, 1), 0.2, 0.75, None),
    "M_Glow":      ((0.10, 0.85, 1.00, 1), 0.0, 0.30, (0.10, 0.85, 1.00)),
    "M_Gore":      ((0.38, 0.03, 0.04, 1), 0.0, 0.30, None),
    "M_Bone":      ((0.86, 0.81, 0.68, 1), 0.0, 0.60, None),
    "M_Cable":     ((0.06, 0.06, 0.065, 1), 0.0, 0.50, None),
    "M_Blade":     ((0.72, 0.74, 0.78, 1), 1.0, 0.18, None),
    "M_Polymer":   ((0.45, 0.70, 0.15, 1), 0.0, 0.25, None),
}


def scene():
    sc = bpy.data.scenes.get(SCN)
    if sc is None:
        sc = bpy.data.scenes.new(SCN)
        sc[TAG] = 1
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    bpy.context.window.scene = sc
    return sc


def mat(name):
    m = bpy.data.materials.get(name)
    if m is not None and not m.get(TAG):
        raise RuntimeError("material name clash: " + name)
    if m is None:
        m = bpy.data.materials.new(name)
        m[TAG] = 1
    if True:
        col, met, rough, emi = PALETTE[name]
        m.diffuse_color = col
        m.metallic = met
        m.roughness = rough
        try:
            m.use_nodes = True
        except Exception:
            pass
        nt = m.node_tree
        if nt:
            p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if p:
                p.inputs["Base Color"].default_value = col
                p.inputs["Metallic"].default_value = met
                p.inputs["Roughness"].default_value = rough
                if emi:
                    p.inputs["Emission Color"].default_value = (*emi, 1)
                    p.inputs["Emission Strength"].default_value = 4.0
    return m


def purge(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        if not o.get(TAG):
            raise RuntimeError("object name clash: " + name)
        me = o.data
        bpy.data.objects.remove(o)
        if me is not None and me.get(TAG) and me.users == 0:
            bpy.data.meshes.remove(me)
    me = bpy.data.meshes.get(name)
    if me is not None and me.get(TAG) and me.users == 0:
        bpy.data.meshes.remove(me)


class B:
    def __init__(s, mats):
        s.bm = bmesh.new()
        s.mats = list(mats)

    def mi(s, name):
        return s.mats.index(name)

    def setmat(s, faces, name):
        i = s.mi(name)
        for f in faces:
            f.material_index = i


def faces_of(verts):
    fs = set()
    for v in verts:
        fs.update(v.link_faces)
    return list(fs)


def rot_to(d):
    return Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()


def box(b, c, s, m, rot=None):
    R = rot.to_4x4() if rot is not None else Matrix.Identity(4)
    M = Matrix.Translation(Vector(c)) @ R @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    r = bmesh.ops.create_cube(b.bm, size=1.0, matrix=M)
    fs = faces_of(r['verts'])
    b.setmat(fs, m)
    return r['verts'], fs


def cyl(b, p0, p1, r1, r2=None, sides=12, m="M_Metal", cap=True, spin=0.0):
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0
    M = Matrix.Translation((p0 + p1) / 2) @ rot_to(d) @ Matrix.Rotation(spin, 4, 'Z')
    r = bmesh.ops.create_cone(b.bm, cap_ends=cap, cap_tris=False, segments=sides, radius1=r1,
                              radius2=r1 if r2 is None else r2, depth=d.length, matrix=M)
    fs = faces_of(r['verts'])
    b.setmat(fs, m)
    return r['verts'], fs


def lathe(b, prof, sides, mats, rot=0.0, M=None):
    """prof: [(r, z)] traversed along the outer surface bottom->top. mats: one per segment (or one name)."""
    if isinstance(mats, str):
        mats = [mats] * (len(prof) - 1)
    rings = []
    for (r, z) in prof:
        if r < 1e-7:
            rings.append([b.bm.verts.new((0, 0, z))])
        else:
            rings.append([b.bm.verts.new((r * cos(rot + 2 * pi * k / sides), r * sin(rot + 2 * pi * k / sides), z))
                          for k in range(sides)])
    faces = []
    for i in range(len(rings) - 1):
        A, C = rings[i], rings[i + 1]
        if len(A) == 1 and len(C) == 1:
            continue
        for k in range(sides):
            k2 = (k + 1) % sides
            if len(A) == 1:
                vs = (A[0], C[k2], C[k])
            elif len(C) == 1:
                vs = (A[k], A[k2], C[0])
            else:
                vs = (A[k], A[k2], C[k2], C[k])
            f = b.bm.faces.new(vs)
            f.material_index = b.mi(mats[i])
            faces.append(f)
    allv = [v for rg in rings for v in rg]
    if M is not None:
        bmesh.ops.transform(b.bm, matrix=M, verts=allv)
    return rings, faces


def tube(b, pts, r, sides, m, cap0=True, cap1=True, rfunc=None, torn=0.0, seed=0, core=None):
    """Swept tube along a polyline. torn>0 makes a ragged open-ish end at pts[-1]."""
    rnd = random.Random(seed)
    pts = [Vector(p) for p in pts]
    T = []
    for i in range(len(pts)):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        T.append(t.normalized())
    n = T[0].orthogonal().normalized()
    rings = []
    for i, p in enumerate(pts):
        if i > 0:
            n = T[i - 1].rotation_difference(T[i]) @ n
            n = (n - n.dot(T[i]) * T[i]).normalized()
        bn = T[i].cross(n)
        rr = rfunc(i) if rfunc else r
        ring = []
        for k in range(sides):
            a = 2 * pi * k / sides
            q = p + (n * cos(a) + bn * sin(a)) * rr
            if torn and i == len(pts) - 1:
                q = q + T[i] * rnd.uniform(-torn, torn) + (n * cos(a) + bn * sin(a)) * rr * rnd.uniform(0.0, 0.5)
            ring.append(b.bm.verts.new(q))
        rings.append(ring)
    faces = []
    for i in range(len(rings) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append(b.bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k])))
    if cap0:
        faces.append(b.bm.faces.new(list(reversed(rings[0]))))
    if cap1:
        if torn:
            # recessed ragged end: poke the cap and push the centre in (frayed sheath look)
            c = b.bm.verts.new(pts[-1] - T[-1] * r * 0.8)
            for k in range(sides):
                faces.append(b.bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], c)))
        else:
            faces.append(b.bm.faces.new(rings[-1]))
    for f in faces:
        f.material_index = b.mi(m)
    if core and torn:
        # exposed conductor sticking out of the torn end
        cyl(b, pts[-1] - T[-1] * r, pts[-1] + T[-1] * r * 2.2, r * 0.38, r * 0.25, sides=5, m=core)
    return rings, faces


def slab(b, W, H, T, cols=6, rows=4, top="M_Armor", side="M_Armor", broken="M_ArmorCore", bottom="M_ArmorCore",
         round_k=0.0, jag=None, seed=1, us=None, vs=None, shape=None, zjit=0.0, ledge=0.0, step=0.0,
         ledge_mat="M_ArmorCore", thick_fn=None):
    """Deformed-grid plate centred on origin, z in [-T/2, T/2] (+ layered step on top). Returns dict."""
    rnd = random.Random(seed)
    us = us or [-1 + 2 * i / cols for i in range(cols + 1)]
    vs = vs or [-1 + 2 * j / rows for j in range(rows + 1)]
    cols = len(us) - 1
    rows = len(vs) - 1
    P = {}
    for i, u in enumerate(us):
        for j, v in enumerate(vs):
            x = u * (1 - round_k + round_k * sqrt(max(0.0, 1 - v * v / 2)))
            y = v * (1 - round_k + round_k * sqrt(max(0.0, 1 - u * u / 2)))
            if shape:
                x, y = shape(x, y)
            P[i, j] = [x * W / 2, y * H / 2]
    jag = jag or {}
    jz = {}
    for sd, amp in jag.items():
        horiz = sd in ('top', 'bottom')
        n = (cols if horiz else rows) + 1
        offs = []
        for k in range(n):
            big = rnd.random() < 0.5 if k == 0 else (not offs[-1][1] if rnd.random() < 0.7 else offs[-1][1])
            offs.append(((rnd.uniform(0.45, 1.0) if big else rnd.uniform(0.0, 0.3)) * amp, big))
        offs = [o for o, _ in offs]
        offs[0] *= 0.3
        offs[-1] *= 0.3
        for k in range(n):
            for m_ in range((rows if horiz else cols) + 1):
                i, j = (k, m_) if horiz else (m_, k)
                t = (vs[j] if horiz else us[i])
                w = ((t + 1) / 2) if sd in ('top', 'right') else ((1 - t) / 2)
                w = w ** 2
                if horiz:
                    P[i, j][1] += (-1 if sd == 'top' else 1) * offs[k] * w
                else:
                    P[i, j][0] += (-1 if sd == 'right' else 1) * offs[k] * w
            bi = (k, rows if sd == 'top' else 0) if horiz else (cols if sd == 'right' else 0, k)
            if 0 < k < n - 1:
                sp = (W / cols if horiz else H / rows) * 0.25
                if horiz:
                    P[bi][0] += rnd.uniform(-sp, sp)
                else:
                    P[bi][1] += rnd.uniform(-sp, sp)
            jz[bi] = (rnd.uniform(-1, 1) * T * 0.25, rnd.uniform(-1, 1) * T * 0.25)
    bm = b.bm
    TV, BV = {}, {}
    for (i, j), (x, y) in P.items():
        th = thick_fn(x, y) if thick_fn else T
        zt, zb = jz.get((i, j), (0, 0))
        zr = rnd.uniform(-zjit, zjit) if zjit else 0.0
        TV[i, j] = bm.verts.new((x, y, th / 2 + zt + zr))
        BV[i, j] = bm.verts.new((x, y, -th / 2 + zb + zr * 0.5))
    topf, botf = [], []
    for i in range(cols):
        for j in range(rows):
            topf.append(bm.faces.new((TV[i, j], TV[i + 1, j], TV[i + 1, j + 1], TV[i, j + 1])))
            botf.append(bm.faces.new((BV[i, j + 1], BV[i + 1, j + 1], BV[i + 1, j], BV[i, j])))
    loop = [(i, 0, 'bottom') for i in range(cols)] + [(cols, j, 'right') for j in range(rows)] + \
           [(i, rows, 'top') for i in range(cols, 0, -1)] + [(0, j, 'left') for j in range(rows, 0, -1)]
    nxt = {'bottom': (1, 0), 'right': (0, 1), 'top': (-1, 0), 'left': (0, -1)}
    sidef = []
    for (i, j, sd) in loop:
        di, dj = nxt[sd]
        a, c = (i, j), (i + di, j + dj)
        f = bm.faces.new((BV[a], BV[c], TV[c], TV[a]))
        f.material_index = b.mi(broken if sd in jag else side)
        sidef.append(f)
    b.setmat(topf, top)
    b.setmat(botf, bottom)
    res = {'top': topf, 'bottom': botf, 'side': sidef, 'TV': TV, 'BV': BV, 'P': P, 'cols': cols, 'rows': rows}
    if ledge > 0:
        r1 = bmesh.ops.inset_region(bm, faces=topf, thickness=ledge, depth=0.0, use_even_offset=True)
        b.setmat(r1['faces'], ledge_mat)
        r2 = bmesh.ops.inset_region(bm, faces=topf, thickness=min(0.0008, ledge * 0.3), depth=step,
                                    use_even_offset=True)
        b.setmat(r2['faces'], top)
        res['ledge'] = r1['faces']
        res['stepf'] = r2['faces']
    return res


def bendx(co, R, cx=0.0):
    x, y, z = co
    a = (x - cx) / R
    return Vector((cx + (R + z) * sin(a), y, (R + z) * cos(a) - R))


def bendy(co, R, cy=0.0):
    x, y, z = co
    a = (y - cy) / R
    return Vector((x, cy + (R + z) * sin(a), (R + z) * cos(a) - R))


def bend(b, Rx=None, Ry=None, verts=None):
    for v in (verts or b.bm.verts):
        c = v.co.copy()
        if Rx:
            c = bendx(c, Rx)
        if Ry:
            c = bendy(c, Ry)
        v.co = c


def bolt(b, x, y, z, r=0.004, h=0.003, m="M_Metal", sides=6):
    cyl(b, (x, y, z - 0.001), (x, y, z + h), r, r * 0.85, sides=sides, m=m)


def lump(b, c, radius, scale=(1, 1, 1), subdiv=2, seed=0, amp=0.25, freq=18.0, jitter=0.25, m="M_Gore"):
    rnd = random.Random(seed)
    c = Vector(c)
    r = bmesh.ops.create_icosphere(b.bm, subdivisions=subdiv, radius=radius, matrix=Matrix.Translation(c))
    off = Vector((seed * 1.37, seed * 2.11, seed * 0.73))
    edge = radius * 1.1 / (2 ** subdiv)
    for v in r['verts']:
        d = (v.co - c)
        dn = d.normalized()
        t1 = dn.orthogonal().normalized()
        t2 = dn.cross(t1)
        d = d + (t1 * rnd.uniform(-1, 1) + t2 * rnd.uniform(-1, 1)) * edge * jitter
        k = 1 + amp * noise.noise(dn * freq + off) + amp * 0.45 * noise.noise(dn * freq * 2.7 + off * 2)
        v.co = c + Vector((d.x * scale[0], d.y * scale[1], d.z * scale[2])) * k
    fs = faces_of(r['verts'])
    b.setmat(fs, m)
    return r['verts'], fs


def uv_box(bm, scale=5.0):
    uv = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if ax == 0:
                u, v = (c.y if n.x > 0 else -c.y), c.z
            elif ax == 1:
                u, v = (-c.x if n.y > 0 else c.x), c.z
            else:
                u, v = c.x, (c.y if n.z > 0 else -c.y)
            l[uv].uv = (u * scale, v * scale)


def centre_of_mass(bm):
    V = 0.0
    C = Vector()
    for a, b_, c in bm.calc_loop_triangles():
        p0, p1, p2 = a.vert.co, b_.vert.co, c.vert.co
        v = p0.dot(p1.cross(p2)) / 6.0
        V += v
        C += v * (p0 + p1 + p2) / 4.0
    if abs(V) < 1e-10:
        mn = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
        mx = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
        return (mn + mx) / 2
    return C / V


def finalize(b, name, mode='hard', origin='com', bw=0.0015, seg=1, angle=35.0, decimate=None, uvscale=5.0,
             sharp=40.0, recalc=True, minlen=0.0):
    sc = bpy.context.scene
    bm = b.bm
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if origin == 'com':
        o = centre_of_mass(bm)
        bmesh.ops.translate(bm, vec=-o, verts=bm.verts[:])
    elif origin == 'base':
        mn = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
        mx = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
        o = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
        bmesh.ops.translate(bm, vec=-o, verts=bm.verts[:])
    bm.normal_update()
    for f in bm.faces:
        f.smooth = (mode == 'hard' or mode == 'smooth')
    if mode == 'hard':
        for e in bm.edges:
            if len(e.link_faces) != 2 or e.calc_face_angle(0) > radians(sharp):
                e.smooth = False
    if minlen > 0:
        bwl = bm.edges.layers.float.get('bevel_weight_edge') or bm.edges.layers.float.new('bevel_weight_edge')
        for e in bm.edges:
            ok = len(e.link_faces) == 2 and e.calc_face_angle(0) > radians(angle) and e.calc_length() > minlen
            e[bwl] = 1.0 if ok else 0.0
    uv_box(bm, uvscale)
    purge(name)
    me = bpy.data.meshes.new(name)
    me[TAG] = 1
    bm.to_mesh(me)
    bm.free()
    for mn_ in b.mats:
        me.materials.append(mat(mn_))
    ob = bpy.data.objects.new(name, me)
    ob[TAG] = 1
    sc.collection.objects.link(ob)
    if decimate:
        d = ob.modifiers.new("Decimate", 'DECIMATE')
        d.ratio = decimate
    if mode == 'hard' and bw > 0:
        bv = ob.modifiers.new("Bevel", 'BEVEL')
        bv.width = bw
        bv.segments = seg
        bv.limit_method = 'WEIGHT' if minlen > 0 else 'ANGLE'
        bv.angle_limit = radians(angle)
        bv.harden_normals = True
        bv.use_clamp_overlap = True
        bv.miter_outer = 'MITER_SHARP' if minlen > 0 else 'MITER_ARC'
    if mode in ('hard', 'smooth'):
        wn = ob.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
        wn.keep_sharp = True
        wn.weight = 50
    tr = ob.modifiers.new("Triangulate", 'TRIANGULATE')
    tr.quad_method = 'BEAUTY'
    tr.ngon_method = 'BEAUTY'
    tr.keep_custom_normals = True
    return ob


def stats(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    mn = Vector([min(v.co[i] for v in me.vertices) for i in range(3)])
    mx = Vector([max(v.co[i] for v in me.vertices) for i in range(3)])
    used = sorted(set(p.material_index for p in me.polygons))
    ev.to_mesh_clear()
    return tris, mn, mx, used


def export(ob):
    vl = bpy.context.view_layer
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.location = (0, 0, 0)
    ob.select_set(True)
    vl.objects.active = ob
    path = os.path.join(OUT, ob.name + ".fbx").replace("\\", "/")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                             mesh_smooth_type='FACE', use_mesh_modifiers=True, add_leaf_bones=False,
                             bake_space_transform=True)
    tris, mn, mx, used = stats(ob)
    slots = [m.name for m in ob.data.materials]
    dims = mx - mn
    print("%-26s tris=%4d dims_cm=(%.1f, %.1f, %.1f) min_cm=(%.1f, %.1f, %.1f) slots=%s used=%s" % (
        ob.name, tris, dims.x * 100, dims.y * 100, dims.z * 100, mn.x * 100, mn.y * 100, mn.z * 100, slots, used))
    return path


def sheet(names, fname, spacing=0.4, elev=62.0, azim=0.0, flip=False, offset=(0, 0, 0)):
    """Contact-sheet render (Workbench) of given objects laid out in a row; restores them to origin after."""
    sc = bpy.context.scene
    obs = [bpy.data.objects[n] for n in names]
    cam = bpy.data.objects.get("AegisCam")
    if cam is None:
        cd = bpy.data.cameras.new("AegisCam")
        cd[TAG] = 1
        cam = bpy.data.objects.new("AegisCam", cd)
        cam[TAG] = 1
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    hidden = []
    for o in sc.objects:
        if o.type == 'MESH' and o not in obs and not o.hide_render:
            o.hide_render = True
            hidden.append(o)
    for o in obs:
        o.location = (0, 0, 0); o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    n = len(obs)
    right = Vector((cos(radians(azim)), sin(radians(azim)), 0))
    for k, o in enumerate(obs):
        dims = max(o.dimensions)
        o.scale = [spacing * 0.8 / max(dims, 1e-4)] * 3
        o.location = right * ((k - (n - 1) / 2) * spacing) + Vector(offset)
        o.rotation_euler = (0, 0, radians(180) if flip else 0)
    cam.data.ortho_scale = n * spacing + 0.05
    dirv = Vector((sin(radians(azim)) * sin(radians(elev)), -cos(radians(azim)) * sin(radians(elev)),
                   cos(radians(elev))))
    cam.location = dirv * 3.0
    cam.rotation_euler = (radians(elev), 0, radians(azim))
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True
    sc.display.shading.show_object_outline = True
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 420
    sc.render.film_transparent = False
    os.makedirs(SHOTS, exist_ok=True)
    sc.render.filepath = os.path.join(SHOTS, fname)
    bpy.ops.render.render(write_still=True)
    for o in hidden:
        o.hide_render = False
    for o in obs:
        o.location = (0, 0, 0)
        o.rotation_euler = (0, 0, 0)
        o.scale = (1, 1, 1)


sc = scene()
