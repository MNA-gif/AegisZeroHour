# GDD §7.1 MH-6 of Chapter 1: closed cabin with black, see-through windows, as in the original model (Nebil 24.12.2026).
# The side walls and windows of the model face inwards: with one-sided materials the near wall was not drawn and the cabin looked open.
# Run in the editor (PIE stopped). Re-runnable. The meshes are not in git: run it once after the import of the Fab pack.
import unreal

EAL, MEL, MP = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
D = "/Game/Aegis/Vehicles/MH6/"
TINT = 0.85                                                                      # 1 = opaque black, 0 = clear
GLASS_SLOT = "14_-_Default"


def hull():
    mi = unreal.load_asset(D + "Materials/MI_MH6_Hull")
    o = mi.get_editor_property("base_property_overrides")
    o.set_editor_property("override_two_sided", True); o.set_editor_property("two_sided", True)
    mi.set_editor_property("base_property_overrides", o)
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi, False); print("MODIFIED:", mi.get_path_name(), "two sided")


def glass():
    path = D + "Materials/M_MH6_Glass"
    m = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_MH6_Glass", D + "Materials", unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("two_sided", True)
    m.set_editor_property("cast_dynamic_shadow_as_masked", True)                 # dark glass keeps the light out: it drew bright patches on the wall
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0); c.set_editor_property("constant", unreal.LinearColor(0.004, 0.005, 0.006, 1)); MEL.connect_material_property(c, "", MP.MP_BASE_COLOR)
    for y, (p, v) in enumerate(((MP.MP_OPACITY, TINT), (MP.MP_ROUGHNESS, 0.3), (MP.MP_SPECULAR, 0.08))):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 150 + 100 * y); e.set_editor_property("r", v); MEL.connect_material_property(e, "", p)
    MEL.recompile_material(m); EAL.save_loaded_asset(m, False); print("SAVED:", path)
    mesh = unreal.load_asset(D + "SM_MH6_Body")
    if mesh:
        i = [str(x.material_slot_name) for x in mesh.static_materials].index(GLASS_SLOT)
        mesh.set_material(i, m); EAL.save_loaded_asset(mesh, False); print("MODIFIED:", mesh.get_path_name(), "slot", i)


hull(); glass()
