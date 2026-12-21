import unreal, statistics
# Armor plates on the Tripo bodies (Nebil 16.12.2026). The plate layout (Tools/Env/tank_plates.json) was measured on the Tank
# (Kallari skeleton); on the Tripo skeletons (other bone axes, 100 units tall, mesh_scale 1.8) the same numbers put the plates
# in the air, turned and 1.8 times too big. This lays every plate on the surface of its own model: rays against the mesh in the
# reference pose, result written in the bone's space. Health values are kept. Safe to run again; run it after build_upgrade_feel.py.
V, M, X = unreal.Vector, unreal.MathLibrary, unreal.AnimPoseExtensions
W = unreal.AnimPoseSpaces.WORLD
GA, GS = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshSpatial
CHEST, SHOULDER = (6.0, 30.0, 28.0), (17.0, 20.0, 12.0)          # world cm, as on the Tank; the longer side curves round the body / arm
SCALE = {"Rusher": 0.85, "Elite": 0.95, "SandHunter": 0.8}        # smaller plates (build_upgrade_feel.py)
PROUD = {"chest": 4.5, "shoulder": 4.0}                           # how far the outer face stands off the body, world cm


def fit(name, d):
    mesh, s = d.get_editor_property("character_mesh"), d.get_editor_property("mesh_scale")
    ref = X.get_reference_pose(mesh.skeleton)
    bone = lambda b: X.get_bone_pose(ref, b, W)
    # Front of the body in the reference pose, from the hips (right x up). Not from mesh_yaw: since 20.12.2026 the Tripo
    # meshes use MeshYaw -90 (their animations face +Y) while their reference pose still faces +X.
    up = V(0, 0, 1)
    right = bone("thigh_r").translation - bone("thigh_l").translation
    fwd = M.normal(M.cross_vector_vector(V(right.x, right.y, 0.0), up))
    dm = unreal.DynamicMesh()
    GA.copy_mesh_from_skeletal_mesh(mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    r = GS.build_bvh_for_mesh(dm); bvh = r[1] if isinstance(r, tuple) else r

    def surface(at, out, a, b, ha, hb):
        """Distance of the body surface from `at` along `out` (median of a 3 x 3 grid over the plate)."""
        hits = []
        for i in (-0.6, 0, 0.6):
            for j in (-0.6, 0, 0.6):
                start = at + a * (ha * i) + b * (hb * j) + out * 60.0
                h = next(x for x in GS.find_nearest_ray_intersection_with_mesh(dm, bvh, start, out * -1.0, unreal.GeometryScriptSpatialQueryOptions())
                         if isinstance(x, unreal.GeometryScriptRayHitResult))
                if h.get_editor_property("hit"):
                    hits.append(60.0 - h.get_editor_property("ray_parameter"))
        return statistics.median(hits) if hits else None

    k, out_defs = SCALE.get(name, 1.0), []
    spine, ul, ur = bone("spine_03").translation, bone("upperarm_l").translation, bone("upperarm_r").translation
    for p in d.get_editor_property("armor_plates"):
        pid, b = str(p.get_editor_property("id")), str(p.get_editor_property("bone"))
        if pid.startswith("Chest"):
            out = fwd if pid == "ChestFront" else fwd * -1.0
            size = V(CHEST[0], CHEST[1] * k, CHEST[2] * k) / s
            at = V((ul.x + ur.x) / 2, (ul.y + ur.y) / 2, spine.z + (ul.z - spine.z) * 0.45)
            at = at - fwd * M.dot_vector_vector(at - spine, fwd)          # same depth as the spine
            rot = M.make_rot_from_xz(out, up)
            dist, thin, proud = surface(at, out, M.cross_vector_vector(up, out), up, size.y / 2, size.z / 2), size.x, PROUD["chest"] / s
        else:
            arm = bone(b.replace("upperarm", "lowerarm")).translation - bone(b).translation
            ad = M.normal(arm)
            out = M.normal(up - ad * M.dot_vector_vector(up, ad))
            size = V(SHOULDER[0], SHOULDER[1] * k, SHOULDER[2] * k) / s
            at = bone(b).translation + arm * 0.12
            rot = M.make_rot_from_zx(out, ad)
            dist, thin, proud = surface(at, out, ad, M.cross_vector_vector(out, ad), size.x / 2, size.y / 2), size.z, PROUD["shoulder"] / s
        if dist is None:
            print("NO SURFACE", name, pid); return
        centre = at + out * (dist + proud - thin / 2)
        rel = M.make_relative_transform(unreal.Transform(centre, rot, V(1, 1, 1)), bone(b))
        q = p.copy()
        q.set_editor_property("offset", rel.translation); q.set_editor_property("rotation", rel.rotation.rotator()); q.set_editor_property("size", size)
        out_defs.append(q)
        print("  ", name, pid, "surface %.1f cm" % (dist * s))
    d.set_editor_property("armor_plates", out_defs)
    print("MODIFIED:", name, unreal.EditorAssetLibrary.save_loaded_asset(d))


for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path("/Game/Aegis/Characters", True):
    if str(a.asset_class_path.asset_name) != "AegisEnemyData": continue
    d = a.get_asset()
    m = d.get_editor_property("character_mesh")
    if len(d.get_editor_property("armor_plates")) and m and m.get_name().startswith(("SK_Ch", "SK_Boss")):
        fit(str(a.asset_name).replace("DA_Enemy_", ""), d)
    elif len(d.get_editor_property("armor_plates")):
        print("KEPT:", a.asset_name, m.get_name() if m else None)
