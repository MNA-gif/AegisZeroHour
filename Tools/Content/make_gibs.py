# GDD §4.8 Gore rule · cuts limb pieces (gibs) out of an enemy skeletal mesh, one static mesh per limb.
# Editor tool, run once per character model:
#   import builtins; builtins.gib_args = (skeletal_mesh_path, out_folder, prefix)
#   exec(open(r"<project>/Tools/Content/make_gibs.py", encoding="utf-8").read())
# Each piece keeps the triangles whose vertices are mostly skinned to the limb's bone subtree.
# The pivot is the limb root bone (reference pose), so at runtime the piece is spawned at that bone's world transform.

import unreal, builtins

LIMBS = {            # piece name -> limb root bone
    "ArmL": "upperarm_l",
    "ArmR": "upperarm_r",
    "LegL": "thigh_l",
    "LegR": "thigh_r",
    "Head": "head",
}

# Bones left out of the pieces: long hair / tentacles stand straight out in the reference pose (2 m rods). They vanish with the limb.
PIECE_SKIP = ("tentacle",)

GS = unreal.GeometryScript_AssetUtils
BW = unreal.GeometryScript_BoneWeights
Q = unreal.GeometryScript_MeshQueries


def load_mesh(sk):
    dm = unreal.DynamicMesh()
    dm, outcome = GS.copy_mesh_from_skeletal_mesh(sk, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    assert outcome == unreal.GeometryScriptOutcomePins.SUCCESS, outcome
    return dm


def make_gibs(sk_path, out_folder, prefix):
    sk = unreal.load_asset(sk_path)
    src = load_mesh(sk)
    src, bones = BW.get_all_bones_info(src)
    by_name = {str(b.name): b for b in bones}
    children = {}
    for b in bones:
        children.setdefault(b.parent_index, []).append(b.index)

    # dominant bone per vertex (once)
    nverts = Q.get_vertex_count(src)
    dominant = {}
    for v in range(nverts):
        src, w, ok = BW.get_largest_vertex_bone_weight(src, v)
        dominant[v] = w.bone_index if ok else -1
    mats, _, _, _ = GS.get_lod_material_list_from_skeletal_mesh(sk, unreal.GeometryScriptMeshReadLOD())

    made = []
    for piece, root in LIMBS.items():
        if root not in by_name:
            print("SKIPPED:", piece, "no bone", root)
            continue
        subtree, stack = set(), [by_name[root].index]
        while stack:
            i = stack.pop()
            subtree.add(i)
            stack.extend(children.get(i, []))

        skip = {b.index for b in bones if any(k in str(b.name) for k in PIECE_SKIP)}

        def cut(extra_skip):
            dm = load_mesh(sk)
            n_ids = Q.get_num_triangle_i_ds(dm)
            drop = []
            for t in range(n_ids):
                idx, valid = Q.get_triangle_indices(dm, t)
                if not valid:
                    continue
                inside = sum(1 for v in (idx.x, idx.y, idx.z) if dominant.get(v, -1) in subtree and dominant.get(v, -1) not in extra_skip)
                if inside < 2:
                    drop.append(t)
            lst = unreal.GeometryScript_List.convert_array_to_index_list(drop, unreal.GeometryScriptIndexType.TRIANGLE)
            dm, deleted = unreal.GeometryScript_MeshEdits.delete_triangles_from_mesh(dm, lst)
            dm = unreal.GeometryScript_MeshRepair.remove_unused_vertices(dm)   # deleted triangles leave orphan vertices (they inflate bounds and the hull)
            dm = unreal.GeometryScript_MeshRepair.compact_mesh(dm)
            dm = unreal.GeometryScript_BoneWeights.discard_bones_from_mesh(dm)
            # pivot = limb root bone in the reference pose
            dm = unreal.GeometryScript_MeshTransforms.inverse_transform_mesh(dm, by_name[root].world_transform)
            return dm, n_ids - len(drop)

        dm, kept = cut(skip)
        dm_col, _ = cut(skip)

        path = "%s/SM_%s_Gib_%s" % (out_folder, prefix, piece)
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            # update in place, so data assets that point at it keep working
            sm = unreal.load_asset(path)
            copy_opts = unreal.GeometryScriptCopyMeshToAssetOptions()
            copy_opts.enable_recompute_normals = False
            copy_opts.enable_recompute_tangents = False
            dm, outcome = GS.copy_mesh_to_static_mesh(dm, sm, copy_opts, unreal.GeometryScriptMeshWriteLOD())
            assert outcome == unreal.GeometryScriptOutcomePins.SUCCESS, (piece, outcome)
            verb = "MODIFIED:"
        else:
            opts = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
            opts.enable_recompute_normals = False
            opts.enable_recompute_tangents = False
            opts.enable_nanite = False
            opts.enable_collision = True
            sm, outcome = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
            assert outcome == unreal.GeometryScriptOutcomePins.SUCCESS, (piece, outcome)
            verb = "CREATED:"
        for i, m in enumerate(mats):
            if i < len(sm.static_materials):
                sm.set_material(i, m)
        col = unreal.GeometryScriptCollisionFromMeshOptions()
        col.method = unreal.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS
        col.max_convex_hulls_per_mesh = 1
        unreal.GeometryScript_Collision.set_static_mesh_collision_from_mesh(dm_col, sm, col)
        unreal.EditorAssetLibrary.save_asset(path, False)
        box = Q.get_mesh_bounding_box(dm)
        cbox = Q.get_mesh_bounding_box(dm_col)
        print(verb, path, "kept", kept, "tris, size %.0f x %.0f x %.0f, collision %.0f x %.0f x %.0f" % (
            box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z,
            cbox.max.x - cbox.min.x, cbox.max.y - cbox.min.y, cbox.max.z - cbox.min.z))
        made.append(path)
    return made


args = getattr(builtins, "gib_args", None)
if args:
    make_gibs(*args)
