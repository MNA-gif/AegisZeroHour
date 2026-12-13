# Not in GDD (Karahan 13.12.2026) · imports the low-poly Blender props (Tools/Content/Models/*.fbx: armor fragments,
# gore / cyber chunks, stump + neck caps, 7 loot pickups, wrist blade) to /Game/Aegis/Meshes/Props and gives every
# material slot (M_Armor, M_ArmorCore, M_Metal, M_Glow, M_Gore, M_Bone, M_Cable, M_Blade, M_Polymer) an instance of one
# master material. The wrist blade is split into SM_WristBlade_Housing + SM_WristBlade_Blade (the blade slides out).
# Run in the editor (PIE stopped):  exec(open(r"<project>/Tools/Content/import_props.py", encoding="utf-8").read())

import os, unreal

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(PROJECT, "Tools", "Content", "Models")
DEST = "/Game/Aegis/Meshes/Props"
MAT_DIR = "/Game/Aegis/Materials/Props"
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

# slot -> base colour, metallic, roughness, emissive colour, emissive strength
SLOTS = {
    "M_Armor":     ((0.20, 0.22, 0.24), 0.85, 0.38, (0, 0, 0), 0.0),
    "M_ArmorCore": ((0.05, 0.05, 0.06), 0.30, 0.65, (0, 0, 0), 0.0),
    "M_Metal":     ((0.48, 0.49, 0.52), 1.00, 0.28, (0, 0, 0), 0.0),
    "M_Glow":      ((0.02, 0.10, 0.14), 0.00, 0.40, (0.15, 0.75, 1.0), 18.0),
    "M_Gore":      ((0.20, 0.010, 0.010), 0.00, 0.22, (0, 0, 0), 0.0),
    "M_Bone":      ((0.70, 0.64, 0.52), 0.00, 0.55, (0, 0, 0), 0.0),
    "M_Cable":     ((0.03, 0.03, 0.035), 0.20, 0.50, (0, 0, 0), 0.0),
    "M_Blade":     ((0.80, 0.82, 0.86), 1.00, 0.12, (0, 0, 0), 0.0),
    "M_Polymer":   ((0.10, 0.11, 0.12), 0.00, 0.55, (0, 0, 0), 0.0),
}


def master():
    path = MAT_DIR + "/M_AegisProp"
    m = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
    if m:
        return m
    m = AT.create_asset("M_AegisProp", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    def vparam(name, val, x, y):
        n = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
        n.set_editor_property("parameter_name", name)
        n.set_editor_property("default_value", unreal.LinearColor(val[0], val[1], val[2], 1.0))
        return n
    def sparam(name, val, x, y):
        n = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
        n.set_editor_property("parameter_name", name)
        n.set_editor_property("default_value", val)
        return n
    bc = vparam("BaseColor", (0.5, 0.5, 0.5), -600, -200)
    me = sparam("Metallic", 0.0, -600, 0)
    ro = sparam("Roughness", 0.5, -600, 100)
    ec = vparam("EmissiveColor", (0, 0, 0), -800, 250)
    es = sparam("EmissiveStrength", 0.0, -800, 400)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 300)
    MEL.connect_material_expressions(ec, "", mul, "A")
    MEL.connect_material_expressions(es, "", mul, "B")
    MEL.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(me, "", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    m.set_editor_property("used_with_skeletal_mesh", True)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    print("CREATED:", path)
    return m


def instances(parent):
    out = {}
    for slot, (bc, me, ro, ec, es) in SLOTS.items():
        name = "MI_Prop_" + slot[2:]
        path = MAT_DIR + "/" + name
        mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
        if not mi:
            mi = AT.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            print("CREATED:", path)
        MEL.set_material_instance_parent(mi, parent)
        MEL.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(*bc, 1.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "Metallic", me)
        MEL.set_material_instance_scalar_parameter_value(mi, "Roughness", ro)
        MEL.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(*ec, 1.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "EmissiveStrength", es)
        EAL.save_loaded_asset(mi)
        out[slot] = mi
    return out


def import_fbx(fbx):
    name = os.path.splitext(os.path.basename(fbx))[0]
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fbx)
    t.set_editor_property("destination_path", DEST)
    t.set_editor_property("destination_name", name)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    opt = unreal.FbxImportUI()
    opt.set_editor_property("import_mesh", True)
    opt.set_editor_property("import_as_skeletal", False)
    opt.set_editor_property("import_materials", False)
    opt.set_editor_property("import_textures", False)
    opt.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    sm = opt.get_editor_property("static_mesh_import_data")
    sm.set_editor_property("combine_meshes", True)
    sm.set_editor_property("auto_generate_collision", True)
    sm.set_editor_property("generate_lightmap_u_vs", False)
    t.set_editor_property("options", opt)
    AT.import_asset_tasks([t])
    return unreal.load_asset(DEST + "/" + name)


def assign(mesh, mis):
    sm = mesh.get_editor_property("static_materials")
    for i, s in enumerate(sm):
        slot = str(s.get_editor_property("material_slot_name"))
        key = next((k for k in mis if slot == k or slot.startswith(k + ".") or slot.startswith(k + "_")), None)
        if key:
            mesh.set_material(i, mis[key])
        else:
            print("  no material for slot", slot, "on", mesh.get_name())


def split_blade(mesh, mis):
    """SM_WristBlade -> housing (all but M_Blade) + blade (M_Blade only), same pivot."""
    GS = unreal.GeometryScript_AssetUtils
    for part, keep_blade in (("SM_WristBlade_Housing", False), ("SM_WristBlade_Blade", True)):
        dm = unreal.DynamicMesh()
        opts = unreal.GeometryScriptCopyMeshFromAssetOptions()
        req = unreal.GeometryScriptMeshReadLOD()
        dm, outcome = GS.copy_mesh_from_static_mesh(mesh, dm, opts, req)
        # material ids follow the static mesh slot order
        slots = [str(s.get_editor_property("material_slot_name")) for s in mesh.get_editor_property("static_materials")]
        blade_id = next(i for i, s in enumerate(slots) if s.startswith("M_Blade"))
        sel = unreal.GeometryScript_MeshSelection.select_mesh_elements_by_material_id(dm, blade_id, unreal.GeometryScriptMeshSelectionType.TRIANGLES) \
            if hasattr(unreal.GeometryScript_MeshSelection, "select_mesh_elements_by_material_id") else None
        if sel is None:
            raise RuntimeError("no material-id selection in GeometryScript")
        sel = sel[1] if isinstance(sel, tuple) else sel
        if keep_blade:
            sel = unreal.GeometryScript_MeshSelection.invert_mesh_selection(dm, sel, False)
            sel = sel[1] if isinstance(sel, tuple) else sel
        r = unreal.GeometryScript_MeshEdits.delete_selected_triangles_from_mesh(dm, sel)
        dm = r[0] if isinstance(r, tuple) else r
        dm = unreal.GeometryScript_MeshRepair.remove_unused_vertices(dm)
        dm = unreal.GeometryScript_MeshRepair.compact_mesh(dm)
        path = DEST + "/" + part
        if not EAL.does_asset_exist(path):
            EAL.duplicate_asset(DEST + "/SM_WristBlade", path)
        target = unreal.load_asset(path)
        GS.copy_mesh_to_static_mesh(dm, target, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
        assign(target, mis)
        EAL.save_loaded_asset(target)
        b = target.get_bounding_box()
        print("CREATED:" if True else "", path, "bounds", b.min, b.max)


SKIP_IMPORT = False


def run():
    parent = master()
    mis = instances(parent)
    names = sorted(f for f in os.listdir(SRC) if f.lower().endswith(".fbx"))
    for f in names:
        if SKIP_IMPORT and EAL.does_asset_exist(DEST + "/" + os.path.splitext(f)[0]):
            continue
        mesh = import_fbx(os.path.join(SRC, f))
        if not mesh:
            print("FAILED:", f)
            continue
        assign(mesh, mis)
        EAL.save_loaded_asset(mesh)
        b = mesh.get_bounding_box()
        print("IMPORTED:", mesh.get_name(), "size %.1f x %.1f x %.1f" % (b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z))
    split_blade(unreal.load_asset(DEST + "/SM_WristBlade"), mis)


run()
