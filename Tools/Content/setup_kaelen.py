"""GDD §21.5 (Karahan 23.12.2026) - imports Kaelen's new armour (Tools/Content/Models/Kaelen/build_kaelen.py -> Saved/Models/Kaelen/SK_Kaelen_Valkyrie.fbx)
over the old mesh: same asset, same skeleton, so every scene and animation uses it. Run on the test map, never in PIE."""
import unreal
HS_ONLY = False
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/setup_hard_surface.py", encoding="utf-8").read())
D = "/Game/Aegis/Characters/Player/Valkyrie"; N = "SK_Kaelen_Valkyrie"
hs = unreal.load_asset(HS + "/M_HardSurface")
if not hs.get_editor_property("used_with_skeletal_mesh"):
    unreal.MaterialEditingLibrary.set_material_usage(hs, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH); unreal.MaterialEditingLibrary.recompile_material(hs); EAL.save_loaded_asset(hs, False)
MATS = hs_set(D, "Kaelen", hs, {"Shell": ((0.034, 0.038, 0.046), .35, .40), "Panel": ((0.135, 0.150, 0.172), .35, .40), "Glow": ((0.05, 0.55, 1.0), 0, .4, (0.05, 0.55, 1.0), 6.0)}, skip=("Brass", "Mark"))
MATS["Visor"] = inst(D, "MI_Kaelen_Visor", hs, dict(Metallic=.0, Roughness=.05, Glow=.5, Fill=0, Wear=0, Dirt=0, Grain=0, Brushed=0), dict(Color=(.004, .10, .42), EdgeColor=(.02, .3, .8)))
o = unreal.FbxImportUI(); s = o.set_editor_property
s("automated_import_should_detect_type", False); s("import_as_skeletal", True); s("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH); s("original_import_type", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
s("import_mesh", True); s("import_animations", False); s("import_materials", False); s("import_textures", False); s("create_physics_asset", False); s("skeleton", unreal.load_asset(D + "/" + N + "_Skeleton"))
k = o.get_editor_property("skeletal_mesh_import_data")
for a, b in (("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ("update_skeleton_reference_pose", False), ("use_t0_as_ref_pose", False), ("convert_scene", True), ("convert_scene_unit", True), ("preserve_smoothing_groups", True)): k.set_editor_property(a, b)
t = unreal.AssetImportTask(); t.filename = ROOT + "Saved/Models/Kaelen/" + N + ".fbx"; t.destination_path = D; t.destination_name = N; t.automated = True; t.replace_existing = True; t.save = False; t.options = o
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
m = unreal.load_asset(D + "/" + N); L = []
for x in m.materials:
    n = str(x.material_slot_name).split(".")[0]; L.append(unreal.SkeletalMaterial(material_interface=MATS.get(n, MATS["Shell"]), material_slot_name=n))
m.set_editor_property("materials", L)
print("KAELEN", [str(x.material_slot_name) for x in m.materials], m.skeleton.get_name(), m.get_bounds().box_extent, EAL.save_loaded_asset(m, False))
# no Nanite: it loses the vertex colours (wear, cavities) of a skeletal mesh; plain LODs instead
n = m.get_editor_property("nanite_settings"); n.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", n)
unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(m, 4, False, False)
print("LODS", unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).get_lod_count(m), [unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).get_num_verts(m, i) for i in range(4)], EAL.save_loaded_asset(m, False))
# the player's own leg for kicks and stomps (GDD 19.9), from the same model
LEG = "/Game/Aegis/Characters/Player/Leg"; rig = unreal.load_asset("/Game/Aegis/Data/DA_FPRig")
for f, l, n, size in (("thigh_mesh", "thigh_length", "SM_FP_Thigh", 44.55), ("shin_mesh", "shin_length", "SM_FP_Shin", 48.33)):
    rig.set_editor_property(f, mesh(LEG, n, ROOT + "Saved/Models/Kaelen/" + n + ".fbx", MATS)); rig.set_editor_property(l, size)
rig.set_editor_property("ankle_from_sole", unreal.Vector(-6, 0, 12.9)); print("LEG", EAL.save_loaded_asset(rig, False))
