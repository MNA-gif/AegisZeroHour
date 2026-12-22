# GDD §6.1 weapons · the four Tripo weapon models (SM_Wpn_*) as first-person view models (Nebil 22.12.2026: the Wraith and the
# Kodiak were the same rifle in hand, the Breacher and the ARC-9 the same shotgun).
# Steps (WEAPON_STEPS, default all):
#   "bake"  SM_Wpn_<Name> -> SM_<Name>_View: turned, scaled and moved into the project's weapon space (+Y barrel, +Z up, the pistol
#           grip where the Lyra rifle has it), so hands, sights, recoil and upgrade strips work as before. The sources stay as they are.
#   "data"  DA_Weapon_<Name>: model, muzzle, sight and hand grips. Run it after setup_fp_arms.py and tune_weapon_feel.py.
# Safe to run again (PIE stopped).
import unreal, builtins

STEPS = getattr(builtins, "WEAPON_STEPS", ("bake", "data"))
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
EAL = unreal.EditorAssetLibrary
ROOT = "/Game/Aegis/Weapons/"
GRIP = unreal.Vector(0.0, -18.7, -8.8)   # pistol-grip centre of the Lyra rifle

# yaw: turn that puts the barrel on +Y; grip: centre of the pistol grip in the source (x, y, z, cm); scale: the Tripo files are
# all 98 cm long, so the scale makes the grip about 13 cm.
BAKE = {
    "Wraith":   dict(yaw=0.0, scale=0.64, grip=(0.0, -37.0, 21.0),
                     cut=((-1.95, -9.0, 9.7), (1.95, -1.0, 13.0))),   # view space: the glass of the holo sight is solid in the source; open it
    "Breacher": dict(yaw=-90.0, scale=0.68, grip=(42.4, 0.0, 17.2)),
    "Kodiak":   dict(yaw=180.0, scale=0.95, grip=(0.0, 19.7, 14.8)),
    "Vektor":   dict(yaw=0.0, scale=0.82, grip=(0.0, -39.8, 7.4)),
}
# View space (cm, X = model left, Y = barrel, Z = up): muzzle, sight window, support-hand knuckles, magazine, eye distance, first upgrade strip.
VIEW = {
    "Wraith":   dict(strip=(2.75, 2.0, 3.5), muzzle=(0, 36.4, 4.7), sight=(0, -5.0, 11.35), left=(0, 14.0, -1.8), mag=(1, 4.0, -15.0), eye=27.0, offset=(54.0, 14.0, -15.5)),
    "Breacher": dict(strip=(2.0, -1.0, 3.5), muzzle=(0, 42.5, 3.6), sight=(0, -14.0, 9.0), left=(0, 15.0, -4.4), mag=(1, 4.0, -15.0), eye=24.0, offset=(52.0, 14.0, -15.0)),
    "Kodiak":   dict(strip=(2.55, 6.0, 5.0), muzzle=(0, 46.5, 3.0), sight=(0, -6.0, 17.3), left=(0, 16.0, -1.6), mag=(1, 2.0, -16.0), eye=32.0, offset=(56.0, 14.5, -16.0)),
    "Vektor":   dict(strip=(4.2, 8.0, 2.0), muzzle=(0, 54.0, 1.6), sight=(0, -2.0, 9.0), left=(0, 19.0, -8.2), mag=(1, 3.0, -9.0), eye=27.0, offset=(55.0, 14.0, -15.5)),
}


def bake(name, v):
    src, dst = ROOT + "%s/SM_Wpn_%s" % (name, name), ROOT + "%s/SM_%s_View" % (name, name)
    if not EAL.does_asset_exist(dst):
        EAL.duplicate_asset(src, dst)
        print("CREATED:", dst)
    A, T = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshTransforms
    lod = unreal.GeometryScriptMeshReadLOD(unreal.GeometryScriptLODType.SOURCE_MODEL, 0)
    dm, ok = A.copy_mesh_from_static_mesh_v2(unreal.load_asset(src), unreal.DynamicMesh(), unreal.GeometryScriptCopyMeshFromAssetOptions(), lod)
    rot = unreal.Rotator(yaw=v["yaw"])
    g = unreal.MathLibrary.greater_greater_vector_rotator(unreal.Vector(*v["grip"]) * v["scale"], rot)
    T.transform_mesh(dm, unreal.Transform(GRIP - g, rot, unreal.Vector(1, 1, 1) * v["scale"]))
    if "cut" in v:
        box = unreal.Box(unreal.Vector(*v["cut"][0]), unreal.Vector(*v["cut"][1]))
        res = unreal.GeometryScript_MeshSelection.select_mesh_elements_in_box(dm, box, unreal.GeometryScriptMeshSelectionType.TRIANGLES, False, 1)
        sel = next(r for r in (res if isinstance(res, tuple) else (res,)) if isinstance(r, unreal.GeometryScriptMeshSelection))
        print("  sight opened:", unreal.GeometryScript_MeshEdits.delete_selected_triangles_from_mesh(dm, sel))
    o = unreal.GeometryScriptCopyMeshToAssetOptions()
    o.set_editor_property("emit_transaction", False)
    mesh = unreal.load_asset(dst)
    res = A.copy_mesh_to_static_mesh(dm, mesh, o, unreal.GeometryScriptMeshWriteLOD())
    EAL.save_loaded_asset(mesh)
    b = mesh.get_bounding_box()
    print("MODIFIED:", dst, ok, res[1] if isinstance(res, tuple) else res, [round(x, 1) for x in b.min.to_tuple()], [round(x, 1) for x in b.max.to_tuple()])


def data(name, v):
    ns = {"__name__": "lib"}
    code = open(PROJ + "Tools/Content/setup_fp_arms.py", encoding="utf-8").read()
    exec(code[:code.index("def pk(")], ns)          # only its hand helpers, not the whole arms build
    hold = ns["belica_hold"]()
    mesh = "SM_%s_View" % name
    ns["PROFILES"][mesh] = {"grip": v.get("grip", (0.0, -18.0, -7.0)), "left": v["left"], "mag": v["mag"], "pistol": False}
    right, left, mag, _ = ns["grips_for"](mesh, hold)
    d = unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_" + name)
    for k, val in (("view_mesh", unreal.load_asset(ROOT + "%s/%s" % (name, mesh))), ("muzzle_offset", unreal.Vector(*v["muzzle"])),
                   ("upgrade_strip_point", unreal.Vector(*v["strip"])), ("sight_offset", unreal.Vector(*v["sight"])), ("aim_eye_distance", v["eye"]), ("view_offset", unreal.Vector(*v["offset"])),
                   ("right_hand_grip", right), ("left_hand_grip", left), ("left_hand_magazine", mag)):
        d.set_editor_property(k, val)
    EAL.save_loaded_asset(d)
    print("MODIFIED:", d.get_path_name())


if "bake" in STEPS:
    for n, v in BAKE.items():
        bake(n, v)
if "data" in STEPS:
    for n, v in VIEW.items():
        data(n, v)
