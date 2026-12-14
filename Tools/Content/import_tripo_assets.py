# Art pipeline (Emrecan 14.12.2026) · docs/art/ART_PIPELINE.md §2-3
# Imports the Tripo Studio exports listed in MANIFEST into the GDD §14.5 folders.
#   Characters: Tools/Content/Models/Tripo/Characters/<file>.fbx -> SK_<Name> + Skeleton + PhysicsAsset
#   Drones:      Tools/Content/Models/Tripo/Drones/SM_<Name>.fbx -> static mesh in the enemy folder
#   Environment: Tools/Content/Models/Tripo/Environment/<Chapter>/SM_<Name>.fbx -> SM_<Name> (Nanite for big props, simple collision)
# Embedded textures are imported next to the mesh. Re-runnable: existing assets are re-imported in place.
# Run in the editor (PIE stopped):
#   exec(open(r"<project>/Tools/Content/import_tripo_assets.py", encoding="utf-8").read())

import os
import unreal

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(PROJECT, "Tools", "Content", "Models", "Tripo")
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

# Every FBX under SRC is imported; the destination folder comes from the name (GDD §14.5).
#   Characters/SK_<Name>.fbx           -> skeletal mesh
#   Environment/<Chapter>/SM_<Name>.fbx -> static mesh
# DEST_OVERRIDES pins a name to a folder; otherwise DEST_RULES (first matching prefix) is used.
DEST_OVERRIDES = {
    "SK_Boss_DrillColossus": "/Game/Aegis/Characters/Bosses/Haddad",
    "SK_Boss_Seraphim01":    "/Game/Aegis/Characters/Bosses/Sterling",
    "SK_Lantern":            "/Game/Aegis/Characters/Story/Lantern",
    "SK_Emre":               "/Game/Aegis/Characters/Companions/Emre",
    "SK_Kaelen_Valkyrie":    "/Game/Aegis/Characters/Player/Valkyrie",
    "SM_Aegis_Workbench":    "/Game/Aegis/Environment/Shared",
    "SM_Ch4_NanoRepairDrone": "/Game/Aegis/Characters/Enemies/Ch4_BioOps/NanoRepairDrone",
    "SM_Ch5_KerubimDrone":    "/Game/Aegis/Characters/Enemies/Ch5_Elite/Kerubim",
}
DEST_RULES = [
    ("SK_Boss_", lambda n: "/Game/Aegis/Characters/Bosses/" + n[len("SK_Boss_"):]),
    ("SK_Ch1_",  lambda n: "/Game/Aegis/Characters/Enemies/Ch1_Cartel/" + n[len("SK_Ch1_"):]),
    ("SK_Ch2_",  lambda n: "/Game/Aegis/Characters/Enemies/Ch2_Arctic/" + n[len("SK_Ch2_"):]),
    ("SK_Ch3_",  lambda n: "/Game/Aegis/Characters/Enemies/Ch3_Hazmat/" + n[len("SK_Ch3_"):]),
    ("SK_Ch4_",  lambda n: "/Game/Aegis/Characters/Enemies/Ch4_BioOps/" + n[len("SK_Ch4_"):]),
    ("SK_Ch5_",  lambda n: "/Game/Aegis/Characters/Enemies/Ch5_Elite/" + n[len("SK_Ch5_"):]),
    ("SK_",      lambda n: "/Game/Aegis/Characters/Story/" + n[len("SK_"):]),
]
ENV_DEST = {  # Environment/<Chapter> sub-folder -> content folder
    "Port": "/Game/Aegis/Environment/Port/Tripo",
    "Arctic": "/Game/Aegis/Environment/Arctic",
    "Desert": "/Game/Aegis/Environment/Desert",
    "BioLab": "/Game/Aegis/Environment/BioLab",
    "Tower": "/Game/Aegis/Environment/Tower",
    "Shared": "/Game/Aegis/Environment/Shared",
}
NANITE_MIN_BYTES = 6 * 1024 * 1024  # big FBX files (>= ~20k tris with embedded 2K maps) get Nanite


def _manifest():
    items = []
    for root, _dirs, files in os.walk(SRC):
        for f in sorted(files):
            if not f.lower().endswith(".fbx"):
                continue
            name = os.path.splitext(f)[0]
            rel = os.path.relpath(os.path.join(root, f), SRC).replace("\\", "/")
            if rel.startswith("Characters/"):
                dest = DEST_OVERRIDES.get(name)
                if not dest:
                    dest = next(fn(name) for pre, fn in DEST_RULES if name.startswith(pre))
                items.append((rel, dest, name, "skeletal", False))
            elif rel.startswith("Drones/"):
                items.append((rel, DEST_OVERRIDES.get(name, "/Game/Aegis/Characters/Enemies"), name, "static", False))
            elif rel.startswith("Environment/"):
                sub = rel.split("/")[1]
                dest = DEST_OVERRIDES.get(name) or ENV_DEST.get(sub, "/Game/Aegis/Environment/" + sub)
                big = os.path.getsize(os.path.join(root, f)) >= NANITE_MIN_BYTES
                items.append((rel, dest, name, "static", big))
    return items


MANIFEST = _manifest()


def _options(kind):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_materials", True)
    ui.set_editor_property("import_textures", True)
    ui.set_editor_property("import_animations", False)
    if kind == "skeletal":
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_as_skeletal", True)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        ui.set_editor_property("create_physics_asset", True)
        sk = ui.get_editor_property("skeletal_mesh_import_data")
        sk.set_editor_property("import_morph_targets", False)
        sk.set_editor_property("convert_scene", True)
        sk.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
    else:
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        sm = ui.get_editor_property("static_mesh_import_data")
        sm.set_editor_property("combine_meshes", True)
        sm.set_editor_property("auto_generate_collision", True)
        sm.set_editor_property("generate_lightmap_u_vs", False)
        sm.set_editor_property("convert_scene", True)
    return ui


def _import(rel, dest, name, kind):
    path = os.path.join(SRC, rel)
    if not os.path.isfile(path):
        return None, "missing source " + rel
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", _options(kind))
    AT.import_asset_tasks([task])
    asset_path = dest + "/" + name
    if not EAL.does_asset_exist(asset_path):
        return None, "import failed " + rel
    return unreal.load_asset(asset_path), "ok"


def _finish_static(mesh, nanite):
    if not isinstance(mesh, unreal.StaticMesh):
        return
    ns = mesh.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", bool(nanite))
    mesh.set_editor_property("nanite_settings", ns)
    # Simple collision only: one box when the importer made none (grey box rules: one closed hull per piece).
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if sub.get_simple_collision_count(mesh) == 0:
        sub.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)


MASTER = "/Game/Aegis/Materials/Tripo/M_TripoPBR"
MEL = unreal.MaterialEditingLibrary


def _master():
    """One PBR master for every Tripo mesh: BaseColor / Normal / Metallic / Roughness texture parameters."""
    if EAL.does_asset_exist(MASTER):
        return unreal.load_asset(MASTER)
    folder, name = MASTER.rsplit("/", 1)
    m = AT.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    def tex(param, y, sampler, prop):
        n = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, y)
        n.set_editor_property("parameter_name", param)
        n.set_editor_property("sampler_type", sampler)
        MEL.connect_material_property(n, "R" if prop in (unreal.MaterialProperty.MP_METALLIC, unreal.MaterialProperty.MP_ROUGHNESS) else "RGB", prop)
    tex("BaseColor", -300, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, unreal.MaterialProperty.MP_BASE_COLOR)
    tex("Normal", 0, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, unreal.MaterialProperty.MP_NORMAL)
    tex("Metallic", 300, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, unreal.MaterialProperty.MP_METALLIC)
    tex("Roughness", 600, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, unreal.MaterialProperty.MP_ROUGHNESS)
    m.set_editor_property("used_with_skeletal_mesh", True)
    m.set_editor_property("used_with_nanite", True)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def _own_materials(asset, name, dest):
    """Tripo names every material tripo_mat_<id prefix>, so assets made close together share one material on
    import. Give each mesh its own MI_<Name> of M_TripoPBR, fed with the mesh's own SM_/SK_<Name>_<map> textures."""
    mi_path = "%s/MI_%s" % (dest, name[3:])
    mi = unreal.load_asset(mi_path) if EAL.does_asset_exist(mi_path) else AT.create_asset(
        "MI_" + name[3:], dest, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, _master())
    for param, suffix in (("BaseColor", "basecolor"), ("Normal", "normal"), ("Metallic", "metallic"), ("Roughness", "roughness")):
        tp = "%s/%s_%s" % (dest, name, suffix)
        if EAL.does_asset_exist(tp):
            t = unreal.load_asset(tp)
            if suffix in ("metallic", "roughness"):
                t.set_editor_property("srgb", False)
            MEL.set_material_instance_texture_parameter_value(mi, param, t)
    MEL.update_material_instance(mi)
    if isinstance(asset, unreal.StaticMesh):
        mats = asset.get_editor_property("static_materials")
        for sm in mats:
            sm.set_editor_property("material_interface", mi)
        asset.set_editor_property("static_materials", mats)
    else:
        mats = asset.get_editor_property("materials")
        for sm in mats:
            sm.set_editor_property("material_interface", mi)
        asset.set_editor_property("materials", mats)
    EAL.save_loaded_asset(mi, False)
    EAL.save_loaded_asset(asset, False)
    # Drop the shared importer materials in this folder (they belong to no mesh now).
    for path in EAL.list_assets(dest, recursive=False):
        short = path.split("/")[-1].split(".")[0]
        if short.startswith("tripo_mat") or (short.startswith("M_") and short != "M_TripoPBR"):
            if not unreal.EditorAssetLibrary.find_package_referencers_for_asset(path.split(".")[0]):
                EAL.delete_asset(path.split(".")[0])


def fix_all():
    """Re-assign materials on everything already imported, without importing again."""
    for rel, dest, name, kind, nanite in MANIFEST:
        p = dest + "/" + name
        if EAL.does_asset_exist(p):
            _own_materials(unreal.load_asset(p), name, dest)
            EAL.save_directory(dest, only_if_is_dirty=True, recursive=False)
    print("TRIPO materials fixed")


def run():
    report = []
    with unreal.ScopedSlowTask(len(MANIFEST), "Importing Tripo assets") as slow:
        slow.make_dialog(True)
        for rel, dest, name, kind, nanite in MANIFEST:
            if slow.should_cancel():
                break
            slow.enter_progress_frame(1, name)
            asset, status = _import(rel, dest, name, kind)
            if asset:
                _own_materials(asset, name, dest)
            if asset and kind == "static":
                _finish_static(asset, nanite)
            if asset:
                EAL.save_directory(dest, only_if_is_dirty=True, recursive=False)
            report.append("%-32s %s" % (name, status))
    unreal.log("Tripo import:\n" + "\n".join(report))
    print("\n".join(report))


if globals().get("TRIPO_FIX_ONLY"):
    fix_all()
else:
    run()
