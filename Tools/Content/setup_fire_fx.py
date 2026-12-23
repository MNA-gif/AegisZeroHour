import unreal
# GDD §11 Visual direction (§7.1 burning port) · fire look for AAegisFireFX (Not in GDD, Karahan 21.12.2026).
# The chapter fires were bare point lights (too bright, no flame). This builds:
#  - M_FireFlame: additive, unlit flame card. The flame is drawn in the shader (no textures): a teardrop shape eaten by
#    two octaves of upward-scrolling noise, white-yellow core -> orange -> deep red tips. "Seed" varies each card,
#    "Intensity" scales the brightness (keep it near the level's exposure).
#  - M_FireSmoke: translucent soft smoke puff scrolling up, faint orange underlight from the fire.
#  - M_FireEmber: additive hot spark for the instanced embers.
#  - DA_Fire_Barrel (burning barrel / camp fire), DA_Fire_Fuel (fuel burning on water: wide, low, smoky).
# Safe to run again (PIE stopped).

AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MAT = "/Game/Aegis/Materials/FX"
DATA = "/Game/Aegis/Data/Environment"


def load(path):
    try:
        return unreal.load_asset(path)
    except Exception:
        return None


def fresh_material(name):
    path = MAT + "/" + name
    m = load(path)
    if m:
        MEL.delete_all_material_expressions(m)
        return m
    m = AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
    print("CREATED:", path)
    return m


def sparam(m, name, val, x, y):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", val)
    return n


def custom(m, code, out_type, inputs, x, y, desc):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
    n.set_editor_property("code", code)
    n.set_editor_property("output_type", out_type)
    n.set_editor_property("description", desc)
    ins = []
    for name in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", name)
        ins.append(ci)
    n.set_editor_property("inputs", ins)
    return n


NOISE = r"""
struct FN { float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
  float vn(float2 p) { float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + float2(1, 1)), f.x), f.y); }
  float fbm(float2 p) { float s = 0.0; float a = 0.5; for (int k = 0; k < 5; k++) { s += a * vn(p); p = p * 2.03 + float2(17.1, 9.2); a *= 0.5; } return s; } };
FN fn;
"""

FLAME_HLSL = r"""
// 23.12.2026: tongues torn out of one body by three layers of T_PuffNoise that rush up at different speeds (it was a row of cones before).
float y = 1.0 - UV.y; float x = (UV.x - 0.5) * 2.0; float t = Time + Seed * 7.13; float2 o = float2(Seed * 0.137, Seed * 0.071);
float a = Texture2DSample(T, TSampler, float2(x * 0.16, y * 0.15 - t * 0.30) + o).r - 0.5;
float b = Texture2DSample(T, TSampler, float2(x * 0.38, y * 0.30 - t * 0.62) + o * 3.0).g - 0.5;
float c = Texture2DSample(T, TSampler, float2(x * 0.95, y * 0.70 - t * 1.15) + o * 5.0).r - 0.5;
float xs = x + (a * 2.1 + b * 0.8) * y * (0.6 + 0.6 * y);
float w = 0.66 * pow(saturate(y * 3.5 + 0.12), 0.45) * (1.0 - 0.55 * y);
float d = 1.0 - abs(xs) / max(w, 0.02);
float heat = saturate(d) * 1.05 - y * 0.62 + b * 2.0 * (0.25 + y) + c * 1.15 * (0.3 + y);
float f = smoothstep(0.04, 0.80, heat) * saturate(y * 9.0) * saturate((1.0 - y) * 3.5) * saturate((1.0 - abs(x)) * 5.0);
// Dark red licks -> orange body -> yellow heart near the fuel.
float3 col = lerp(float3(0.42, 0.028, 0.002), float3(1.0, 0.22, 0.016), saturate(f * 2.2));
col = lerp(col, float3(1.0, 0.50, 0.10), saturate(f * 2.0 - 0.9));
col = lerp(col, float3(1.0, 0.80, 0.42), saturate((f - 0.78) * 5.0) * saturate(1.15 - y * 2.4));
return col * f * Intensity;
"""

SMOKE_HLSL = NOISE + r"""
float2 p = UV - 0.5;
float r = length(p) * 2.0;
float t = Time * 0.35 + Seed * 3.1;
float n = fn.fbm(float2(UV.x * 2.2 + Seed, UV.y * 2.2 + t));
float n2 = fn.fbm(float2(UV.x * 4.5 - Seed, UV.y * 4.5 + t * 1.6));
float puff = saturate(1.0 - r) ;
float d = saturate((puff * 1.4 + (n - 0.5) * 1.3 + (n2 - 0.5) * 0.5 - 0.35) * 1.6);
return d * d * Intensity;
"""


def flame_material():
    m = fresh_material("M_FireFlame")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, -100)
    tm = MEL.create_material_expression(m, unreal.MaterialExpressionTime, -900, 0)
    seed = sparam(m, "Seed", 0.0, -900, 100)
    inten = sparam(m, "Intensity", 6.0, -900, 200)
    c = custom(m, FLAME_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["UV", "Time", "Seed", "Intensity", "T"], -500, 0, "Flame")
    tex = MEL.create_material_expression(m, unreal.MaterialExpressionTextureObjectParameter, -900, 300)
    for k, v in (("parameter_name", "Noise"), ("texture", load("/Game/Aegis/Effects/Puffs/T_PuffNoise")), ("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)):
        tex.set_editor_property(k, v)
    for src, pin in ((tex, "T"), (uv, "UV"), (tm, "Time"), (seed, "Seed"), (inten, "Intensity")):
        MEL.connect_material_expressions(src, "", c, pin)
    # Soft where a card cuts into a wall or the barrel (no hard straight edges).
    df = MEL.create_material_expression(m, unreal.MaterialExpressionDepthFade, -500, 250)
    df.set_editor_property("fade_distance_default", 30.0)
    e = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 100)
    MEL.connect_material_expressions(c, "", e, "A")
    MEL.connect_material_expressions(df, "", e, "B")
    MEL.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    print("flame pixel instructions:", MEL.get_statistics(m).num_pixel_shader_instructions)
    return m


def smoke_material():
    m = fresh_material("M_FireSmoke")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, -100)
    tm = MEL.create_material_expression(m, unreal.MaterialExpressionTime, -900, 0)
    seed = sparam(m, "Seed", 0.0, -900, 100)
    inten = sparam(m, "Intensity", 1.0, -900, 200)     # opacity share (lower cards are denser)
    c = custom(m, SMOKE_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["UV", "Time", "Seed", "Intensity"], -500, 0, "Smoke")
    for src, pin in ((uv, "UV"), (tm, "Time"), (seed, "Seed"), (inten, "Intensity")):
        MEL.connect_material_expressions(src, "", c, pin)
    op = sparam(m, "Opacity", 0.65, -500, 200)
    o = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 100)
    MEL.connect_material_expressions(c, "", o, "A")
    MEL.connect_material_expressions(op, "", o, "B")
    # Smoke colour: near the level's exposure (gotcha: unlit translucent must stay ~0.05 or it burns white), warm at
    # the bottom where the fire lights it.
    col = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, -250)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(0.05, 0.042, 0.036, 1.0))
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    df = MEL.create_material_expression(m, unreal.MaterialExpressionDepthFade, -300, 300)
    df.set_editor_property("fade_distance_default", 60.0)
    MEL.connect_material_expressions(o, "", df, "Opacity")
    MEL.connect_material_property(df, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    print("smoke pixel instructions:", MEL.get_statistics(m).num_pixel_shader_instructions)
    return m


def ember_material():
    m = fresh_material("M_FireEmber")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    col = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, 0)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(30.0, 8.0, 1.2, 1.0))
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def fire_data(name, values):
    path = DATA + "/" + name
    da = load(path)
    if not da:
        da = AT.create_asset(name, DATA, unreal.AegisFireData, unreal.DataAssetFactory())
        print("CREATED:", path)
    for k, v in values.items():
        da.set_editor_property(k, v)
    EAL.save_loaded_asset(da)
    print("MODIFIED:", path)
    return da


def run():
    if getattr(__import__("builtins"), "fire_flame_only", False):
        flame_material()
        return
    flame, smoke, ember = flame_material(), smoke_material(), ember_material()
    sphere = load("/Engine/BasicShapes/Sphere")
    common = {"flame_material": flame, "smoke_material": smoke, "ember_mesh": sphere, "ember_material": ember}
    fire_data("DA_Fire_Barrel", dict(common, flame_count=5, flames_per_metre=2.5, flame_width=70.0, flame_height=170.0,
                                     flame_intensity=1.5, smoke_cards=3, smoke_size=240.0, smoke_base=170.0, smoke_step=170.0,
                                     ember_count=16, light_intensity=28.0, flicker_amount=0.35, flicker_speed=9.0,
                                     light_radius=900.0, light_height=80.0, volumetric_scattering=0.25))
    fire_data("DA_Fire_Fuel", dict(common, flame_count=4, flames_per_metre=3.0, flame_width=150.0, flame_height=320.0,
                                   flame_intensity=1.5, smoke_cards=4, smoke_size=420.0, smoke_base=220.0, smoke_step=260.0,
                                   ember_count=22, light_intensity=40.0, flicker_amount=0.3, flicker_speed=6.0,
                                   light_radius=1400.0, light_height=110.0, volumetric_scattering=0.3))


run()
