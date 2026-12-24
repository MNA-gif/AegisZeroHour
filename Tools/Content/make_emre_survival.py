# GDD §18.1 (Nebil 24.12.2026) Emre's body: the Fab pack "Survival Character" (Content/Survival_Character, not in the repository) put on the skeleton of
# SK_Emre, so every clip, montage and cutscene that is made for him keeps working. The A pose of the pack is turned into the T pose of SK_Emre limb by limb.
# Output: /Game/Aegis/Characters/Companions/Emre/Survival/SK_Emre_Survival (git-ignored; Content/Python/init_unreal.py runs this where the pack is
# installed) and DA_CompanionTuning (OldBody, BodyMesh). Without the pack SK_Emre stays in the game (AAegisCompanion::UpgradeBody).
# Re-runnable. Works over several frames; the last line in the log is "EMRE BODY: done".
import builtins, math, unreal

EAL = unreal.EditorAssetLibrary
SRC = "/Game/Survival_Character/Meshes/SK_Survival_Character"
OLD = "/Game/Aegis/Characters/Companions/Emre/SK_Emre"
FOLDER, NAME = "/Game/Aegis/Characters/Companions/Emre/Survival", "SK_Emre_Survival"
TEXTURE_SIZE = 2048        # the pack has 8K textures; only the size in the game changes, not the source
DROP = globals().get("EMRE_DROP", ())        # material slots that are left out


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    n = math.sqrt(dot(a, a)); return mul(a, 1.0 / n) if n > 1e-8 else (0.0, 0.0, 0.0)
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
def qconj(q): return (-q[0], -q[1], -q[2], q[3])
def qrot(q, v): return qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qconj(q))[:3]
def qbetween(a, b):
    a = norm(a); b = norm(b); c = cross(a, b); w = 1.0 + dot(a, b); n = math.sqrt(dot(c, c) + w * w) or 1.0
    return (c[0] / n, c[1] / n, c[2] / n, w / n)
def nlerp(a, b, t):
    if sum(x * y for x, y in zip(a, b)) < 0: b = tuple(-x for x in b)
    q = tuple(x * (1 - t) + y * t for x, y in zip(a, b)); n = math.sqrt(sum(x * x for x in q)); return tuple(x / n for x in q)


def skeleton(path):
    mod = unreal.SkeletonModifier(); mod.set_skeletal_mesh(unreal.load_asset(path)); names = [str(n) for n in mod.get_all_bone_names()]
    pos, rot, parent = {}, {}, {}
    for n in names:
        t = mod.get_bone_transform(n, True); pos[n] = t.translation.to_tuple(); rot[n] = (t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w); parent[n] = str(mod.get_parent_name(n))
    return names, pos, rot, parent


def job():
    GA, GB, GQ, GN = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_BoneWeights, unreal.GeometryScript_MeshQueries, unreal.GeometryScript_Normals
    src = unreal.load_asset(SRC); old = unreal.load_asset(OLD)
    names, tpos, trot, tparent = skeleton(OLD); snames, spos0, _, sparent = skeleton(SRC)
    b = src.get_bounds(); k = 100.0 / (b.origin.z + b.box_extent.z)                     # his height: 100, as SK_Emre
    turn = lambda p: (p[1] * k, -p[0] * k, p[2] * k)                                      # the pack looks along +Y, SK_Emre along +X
    spos = {n: turn(spos0[n]) for n in snames}
    # ---- how every bone turns from the pose of the pack to the pose of SK_Emre
    I = (0.0, 0.0, 0.0, 1.0); R, J = {}, {}
    nxt = {}
    for s in "lr":
        for a, c in (("upperarm", "lowerarm"), ("lowerarm", "hand"), ("thigh", "calf"), ("calf", "foot")): nxt["%s_%s" % (a, s)] = "%s_%s" % (c, s)
        for f in ("index", "middle", "ring", "pinky", "thumb"):
            for i in (1, 2): nxt["%s_0%d_%s" % (f, i, s)] = "%s_0%d_%s" % (f, i + 1, s)
    for n in names:
        p = tparent[n]; Rp = R.get(p, I)
        J[n] = add(J[p], qrot(Rp, sub(spos[n], spos[p]))) if p in J else spos[n]
        base = n[:-2]
        if n in nxt: R[n] = qmul(qbetween(qrot(Rp, sub(spos[nxt[n]], spos[n])), sub(tpos[nxt[n]], tpos[n])), Rp)
        elif base == "hand":
            s = n[-1]
            def frame(P, q):
                along = norm(qrot(q, sub(P["middle_01_" + s], P[n]))); up = norm(cross(along, qrot(q, sub(P["pinky_01_" + s], P["index_01_" + s])))); return along, up
            a0, u0 = frame(spos, Rp); a1, u1 = frame(tpos, I); q = qbetween(a0, a1); R[n] = qmul(qmul(qbetween(qrot(q, u0), u1), q), Rp)
        elif base == "foot":                                                              # the sole stays flat: only the toes turn
            s = n[-1]; f0 = sub(spos["ball_" + s], spos[n]); f1 = sub(tpos["ball_" + s], tpos[n]); R[n] = qbetween((f0[0], f0[1], 0.0), (f1[0], f1[1], 0.0))
        else: R[n] = Rp
    for s in "lr":                                                                        # the forearm turns with the hand little by little
        for t, w in (("lowerarm_twist_01_", 0.7), ("lowerarm_twist_02_", 0.35)):
            if t + s in R: R[t + s] = nlerp(R["lowerarm_" + s], R["hand_" + s], w)
    low = min(J["ball_l"][2], J["ball_r"][2]) - min(spos["ball_l"][2], spos["ball_r"][2])
    J = {n: ((p[0], p[1], p[2] - low) if n != names[0] else p) for n, p in J.items()}      # still on the floor
    yield "skeleton"
    # ---- the mesh
    dm = unreal.DynamicMesh(); o = unreal.GeometryScriptCopyMeshFromAssetOptions(); o.set_editor_property("apply_build_settings", False); lod = unreal.GeometryScriptMeshReadLOD()
    GA.copy_mesh_from_skeletal_mesh(src, dm, o, lod)
    mats, slots = GA.get_material_list_from_skeletal_mesh(src)[:2]
    bone = [str(x.get_editor_property("name")) for x in GB.get_all_bones_info(dm)[-1]]
    into = {}
    for n in snames:
        q = n
        while q not in tpos: q = sparent[q]
        into[n] = q
    conv = unreal.GeometryScript_List
    P = conv.convert_vector_list_to_array(GQ.get_all_vertex_positions(dm, False)[1]); N = len(P)
    yield "%d vertices, %d bones" % (N, len(bone))
    infl = [None] * N
    for v in range(N):
        w = {}
        for x in GB.get_vertex_bone_weights(dm, v)[1]:
            t = into[bone[x.bone_index]]; w[t] = w.get(t, 0.0) + x.weight
        infl[v] = w or {"pelvis": 1.0}
        if v % 6000 == 5999: yield "weights %d" % v
    out = []
    for v in range(N):
        p = turn((P[v].x, P[v].y, P[v].z)); w = infl[v]; total = sum(w.values()); q = (0.0, 0.0, 0.0)
        for n, x in w.items(): q = add(q, mul(add(J[n], qrot(R[n], sub(p, spos[n]))), x / total))
        out.append(unreal.Vector(*q))
        if v % 6000 == 5999: yield "pose %d" % v
    unreal.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(dm, conv.convert_array_to_vector_list(out))
    if DROP:
        for i, s in enumerate(slots):
            if str(s) in DROP: unreal.GeometryScript_Materials.delete_triangles_by_material_id(dm, i)
    od = unreal.DynamicMesh(); GA.copy_mesh_from_skeletal_mesh(old, od, o, lod)
    GB.discard_bones_from_mesh(dm); GB.copy_bones_from_mesh(od, dm)
    index = {str(x.get_editor_property("name")): x.get_editor_property("index") for x in GB.get_all_bones_info(dm)[-1]}
    GB.mesh_create_bone_weights(dm, True)
    for v in range(N):
        l = []
        for n, x in infl[v].items(): e = unreal.GeometryScriptBoneWeight(); e.bone_index = index[n]; e.weight = x; l.append(e)
        GB.set_vertex_bone_weights(dm, v, l)
        if v % 6000 == 5999: yield "bind %d" % v
    GN.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
    # ---- the asset
    path = FOLDER + "/" + NAME
    if EAL.does_asset_exist(path):
        i = 1
        while EAL.does_asset_exist("/Game/Aegis/_to_delete/%s_old%d" % (NAME, i)): i += 1
        EAL.rename_asset(path, "/Game/Aegis/_to_delete/%s_old%d" % (NAME, i))
    c = unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions(); c.set_editor_property("use_mesh_bone_proportions", True); c.set_editor_property("enable_recompute_tangents", True)
    c.set_editor_property("materials", {s: m for s, m in zip(slots, mats)})
    r = unreal.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(dm, old.skeleton, path, c); new = r[0]
    yield "CREATED: %s" % path
    mod = unreal.SkeletonModifier(); mod.set_skeletal_mesh(new); ns, ts = [], []
    for n in names:
        p = tparent[n]
        if p in J: d = qrot(qconj(trot[p]), sub(J[n], J[p])); q = qmul(qconj(trot[p]), trot[n])
        else: d, q = J[n], trot[n]
        ns.append(n); ts.append(unreal.Transform(unreal.Vector(*d), unreal.Quat(*q).rotator(), unreal.Vector(1, 1, 1)))
        ts[-1].rotation = unreal.Quat(*q)
    mod.set_bones_transforms(ns, ts, False); mod.commit_skeleton_to_skeletal_mesh()
    unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(new, 4)
    new.set_editor_property("physics_asset", old.get_editor_property("physics_asset"))
    EAL.save_loaded_asset(new, False)
    yield "MODIFIED: bones moved, 4 LODs"
    for t in EAL.list_assets("/Game/Survival_Character/Textures", True):
        x = unreal.load_asset(t)
        if isinstance(x, unreal.Texture2D) and x.get_editor_property("max_texture_size") != TEXTURE_SIZE: x.set_editor_property("max_texture_size", TEXTURE_SIZE); EAL.save_loaded_asset(x, False); yield None
    da = unreal.load_asset("/Game/Aegis/Data/DA_CompanionTuning")
    if da.get_editor_property("old_body") != old: da.set_editor_property("old_body", old); da.set_editor_property("body_mesh", new); EAL.save_loaded_asset(da, False); yield "MODIFIED: DA_CompanionTuning"
    yield "done"


def run():
    g = job()
    busy = [False]

    def tick(_):
        if busy[0]: return                 # building a mesh runs the editor loop inside our own step
        busy[0] = True
        try:
            m = next(g)
            if m: unreal.log("EMRE BODY: " + m); builtins.emre_body = m
        except StopIteration: unreal.unregister_slate_post_tick_callback(h[0])
        except Exception:
            import traceback
            unreal.unregister_slate_post_tick_callback(h[0]); builtins.emre_body = traceback.format_exc(); unreal.log_error("EMRE BODY: " + builtins.emre_body)
        finally: busy[0] = False
    h = [unreal.register_slate_post_tick_callback(tick)]


run()
