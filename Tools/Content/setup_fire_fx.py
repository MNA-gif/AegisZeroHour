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

FLAME_HLSL = NOISE + r"""
float y = 1.0 - UV.y;                 // 0 bottom .. 1 top
float x = (UV.x - 0.5) * 2.0;         // -1 .. 1
float t = Time + Seed * 7.13;
// Turbulence stretched upward (tongues), rushing up; the top sways more than the base.
float n1 = fn.fbm(float2(x * 2.4 + Seed, y * 1.25 - t * 1.9));
float n2 = fn.fbm(float2(x * 5.0 - Seed * 1.7, y * 2.6 - t * 3.3));
float n = n1 * 0.6 + n2 * 0.4;
float sway = (fn.fbm(float2(Seed, t * 0.6)) - 0.5) * 0.7 * y * y;
float xs = x - sway - (n1 - 0.5) * 0.5 * y;
// Body: widest just above the base, a narrowing tongue to the top.
float width = 0.62 * pow(saturate(y * 5.0), 0.35) * pow(saturate(1.0 - y), 1.1) + 0.04;
float body = saturate(1.0 - abs(xs) / width);
body = body * body * (3.0 - 2.0 * body);
// Heat: the noise tears the body into tongues; the top burns out into loose licks.
float heat = body * 1.25 - y * 0.75 + (n - 0.5) * 1.7;
float f = saturate(heat * 1.9);
f *= saturate(y * 12.0);               // soft base
f *= saturate((1.0 - y) * 5.0);        // never cut at the card top
// Colour by heat: dark red licks -> orange body -> yellow core near the base.
float3 deep = float3(0.5, 0.035, 0.002);
float3 mid  = float3(1.0, 0.26, 0.02);
float3 hot  = float3(1.0, 0.55, 0.12);
float3 core = float3(1.0, 0.8, 0.45);
float3 c = lerp(deep, mid, saturate(f * 2.5));
c = lerp(c, hot, saturate(f * 2.0 - 1.0));
c = lerp(c, core, saturate((f - 0.9) * 8.0) * saturate(1.0 - y * 3.0));
return c * f * Intensity;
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
    c = custom(m, FLAME_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["UV", "Time", "Seed", "Intensity"], -500, 0, "Flame")
    for src, pin in ((uv, "UV"), (tm, "Time"), (seed, "Seed"), (inten, "Intensity")):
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
