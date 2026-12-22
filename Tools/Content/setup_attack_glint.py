import unreal
# GDD §19.2 (Karahan 22.12.2026) - M_AttackGlint: small yellow lens flare (core, two thin streaks, faint ring) for
# UAegisAttackGlintComponent. Set on every AegisCombatTuning asset. Safe to run again.
PATH = "/Game/Aegis/VFX/Enemies/M_AttackGlint"
MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary

HLSL = """
float2 p = UV * 2 - 1;
float s, c; sincos(Spin, s, c);
p = float2(p.x * c - p.y * s, p.x * s + p.y * c);
float r = length(p);
float core = exp(-r * r * 60.0) * 1.6;
float halo = exp(-r * 5.0) * 0.28;
float h = exp(-abs(p.y) * 42.0) * pow(saturate(1 - abs(p.x)), 2.2) * 1.1;
float v = exp(-abs(p.x) * 55.0) * pow(saturate(1 - abs(p.y) * 1.7), 2.2) * 0.6;
float ring = exp(-pow((r - 0.42) * 26.0, 2)) * 0.05;
float edge = saturate((1 - r) * 5.0);
float white = saturate(core * 0.7);
return (lerp(Tint, float3(1, 0.96, 0.85), white) * (core + halo + h + v + ring)) * edge * Intensity * Gain;
"""


def run():
    m = unreal.load_asset(PATH) if EAL.does_asset_exist(PATH) else None
    if not m:
        folder, name = PATH.rsplit("/", 1)
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
        print("CREATED:", PATH)
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -700, 0)
    col = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 120)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(1, 0.72, 0.18, 1))

    def scalar(n, d, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, y)
        e.set_editor_property("parameter_name", n)
        e.set_editor_property("default_value", d)
        return e
    ins = [("UV", uv), ("Tint", col), ("Spin", scalar("Spin", 0.0, 300)), ("Intensity", scalar("Intensity", 1.0, 400)), ("Gain", scalar("Gain", 9.0, 500))]
    c = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 100)
    c.set_editor_property("code", HLSL)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    pins = []
    for n, _ in ins:
        i = unreal.CustomInput(); i.set_editor_property("input_name", n); pins.append(i)
    c.set_editor_property("inputs", pins)
    for n, e in ins:
        MEL.connect_material_expressions(e, "", c, n)
    # In front of the hand it sits in, not inside it.
    off = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 420)
    off.set_editor_property("const_b", 14.0)
    # (CameraVectorWS does not exist in the vertex shader: the whole material then falls back to the grey default.)
    sub = MEL.create_material_expression(m, unreal.MaterialExpressionSubtract, -650, 420)
    MEL.connect_material_expressions(MEL.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, -850, 420), "", sub, "A")
    MEL.connect_material_expressions(MEL.create_material_expression(m, unreal.MaterialExpressionObjectPositionWS, -850, 520), "", sub, "B")
    to = MEL.create_material_expression(m, unreal.MaterialExpressionNormalize, -500, 420)
    MEL.connect_material_expressions(sub, "", to, "")
    MEL.connect_material_expressions(to, "", off, "A")
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(off, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    print("INSTRUCTIONS:", MEL.get_statistics(m).num_pixel_shader_instructions)
    for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_class(unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisCombatTuning"), True):
        d = a.get_asset()
        d.set_editor_property("attack_glint_material", m)
        print("MODIFIED:", a.package_name, EAL.save_loaded_asset(d))


run()
