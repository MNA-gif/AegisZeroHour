"""GDD §19.9 - the player's own right leg for kicks and stomps (executions on the floor): thigh and shin + boot cut out of the
suit the first-person arms come from (Belica heavy armour). Joint at the origin, +X along the bone, +Z to the front, so
UAegisFPRigComponent::UpdateLeg can place them with a two-bone solve. Sets the Leg fields of DA_FPRig. Safe to run again (PIE stopped)."""
import unreal
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
g = {}
exec(open(ROOT + "Tools/Content/make_gibs.py", encoding="utf-8").read().split("\nargs = getattr")[0], g)
GS, BW, Q, load_mesh = g["GS"], g["BW"], g["Q"], g["load_mesh"]
SUIT = "/Game/ParagonLtBelica/Characters/Heroes/Belica/Skins/HeavyArmor/Meshes/Belica_HeavyArmor"
OUT = "/Game/Aegis/Characters/Player/Leg"


def run():
    sk = unreal.load_asset(SUIT)
    src, bones = BW.get_all_bones_info(load_mesh(sk))
    by = {str(b.name): b for b in bones}
    kids = {}
    for b in bones:
        kids.setdefault(b.parent_index, []).append(b.index)
    main = {}
    for v in range(Q.get_vertex_count(src)):
        src, w, ok = BW.get_largest_vertex_bone_weight(src, v)
        main[v] = w.bone_index if ok else -1

    def tree(root, stop=()):
        out, stack = set(), [by[root].index]
        while stack:
            i = stack.pop()
            if i in stop:
                continue
            out.add(i); stack.extend(kids.get(i, []))
        return out

    at = lambda n: by[n].world_transform.translation
    hip, knee, ankle, toe = at("thigh_r"), at("calf_r"), at("foot_r"), at("ball_r")
    front = unreal.Vector(toe.x - ankle.x, toe.y - ankle.y, 0).normal()
    shin_bones = tree("calf_r")
    mats, _, _, _ = GS.get_lod_material_list_from_skeletal_mesh(sk, unreal.GeometryScriptMeshReadLOD())
    made = {}
    for name, a, b, keep in (("SM_FP_Thigh", hip, knee, tree("thigh_r", {by["calf_r"].index})), ("SM_FP_Shin", knee, ankle, shin_bones)):
        dm = load_mesh(sk); drop = []
        for t in range(Q.get_num_triangle_i_ds(dm)):
            idx, valid = Q.get_triangle_indices(dm, t)
            if valid and sum(1 for v in (idx.x, idx.y, idx.z) if main.get(v, -1) in keep) < 1:      # one shared ring more than a gib: the joint stays closed
                drop.append(t)
        dm, _ = unreal.GeometryScript_MeshEdits.delete_triangles_from_mesh(dm, unreal.GeometryScript_List.convert_array_to_index_list(drop, unreal.GeometryScriptIndexType.TRIANGLE))
        dm = unreal.GeometryScript_MeshRepair.compact_mesh(unreal.GeometryScript_MeshRepair.remove_unused_vertices(dm))
        dm = BW.discard_bones_from_mesh(dm)
        rot = unreal.MathLibrary.make_rot_from_xz((b - a).normal(), front)
        dm = unreal.GeometryScript_MeshTransforms.inverse_transform_mesh(dm, unreal.Transform(location=a, rotation=rot))
        path = OUT + "/" + name
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            sm = unreal.load_asset(path); o = unreal.GeometryScriptCopyMeshToAssetOptions(); o.enable_recompute_normals = False; o.enable_recompute_tangents = False
            dm, res = GS.copy_mesh_to_static_mesh(dm, sm, o, unreal.GeometryScriptMeshWriteLOD())
        else:
            o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions(); o.enable_recompute_normals = False; o.enable_recompute_tangents = False; o.enable_nanite = False; o.enable_collision = False
            sm, res = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, o)
        assert res == unreal.GeometryScriptOutcomePins.SUCCESS, (name, res)
        for i, m in enumerate(mats):
            if i < len(sm.static_materials):
                sm.set_material(i, m)
        unreal.EditorAssetLibrary.save_asset(path, False)
        box = Q.get_mesh_bounding_box(dm)
        print("LEG:", path, "length %.1f, box %s .. %s" % ((b - a).length(), box.min, box.max))
        made[name] = (sm, (b - a).length(), box)
    rig = unreal.load_asset("/Game/Aegis/Data/DA_FPRig")
    rig.set_editor_property("thigh_mesh", made["SM_FP_Thigh"][0]); rig.set_editor_property("shin_mesh", made["SM_FP_Shin"][0])
    rig.set_editor_property("thigh_length", made["SM_FP_Thigh"][1]); rig.set_editor_property("shin_length", made["SM_FP_Shin"][1])
    unreal.EditorAssetLibrary.save_loaded_asset(rig)


run()
