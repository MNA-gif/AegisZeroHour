"""GDD §19.4 (Karahan 22.12.2026) - M_BulletHole (ray-marched decal), MI_Hole_<Surface>_0..2, DA_BulletHoles, DA_WeaponRules.
The decal carries a height map; the pixel shader follows the view ray into it, so the hole shows its far wall and hides its
near one like a modelled hole. Textures: Tools/Content/make_bullet_hole_textures.py. Safe to run again (PIE stopped)."""
import os
import unreal

AT, EAL, MEL = unreal.AssetToolsHelpers.get_asset_tools(), unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
MAT, TEX, DATA = "/Game/Aegis/Materials/Impacts", "/Game/Aegis/Textures/Impacts", "/Game/Aegis/Data/DA_BulletHoles"
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Content", "Textures")
REIMPORT = bool(getattr(__import__("builtins"), "aegis_reimport_holes", False))
PS = unreal.PhysicalSurface

# fresh = colour of the broken material, dust = colour round it, depth in widths of the mark.
LOOKS = {
    "Concrete": dict(fresh=(0.33, 0.315, 0.29), dust=(0.27, 0.258, 0.24), hole=(0.012, 0.011, 0.010), depth=0.30, rough=0.92, metal=0.0, heat=0.0),
    "Metal": dict(fresh=(0.52, 0.51, 0.49), dust=(0.020, 0.018, 0.016), hole=(0.002, 0.002, 0.002), depth=0.42, rough=0.33, metal=1.0, heat=7.0),
    "Wood": dict(fresh=(0.42, 0.27, 0.14), dust=(0.045, 0.030, 0.020), hole=(0.012, 0.007, 0.004), depth=0.26, rough=0.85, metal=0.0, heat=0.0),
    "Ice": dict(fresh=(0.74, 0.83, 0.90), dust=(0.66, 0.77, 0.86), hole=(0.05, 0.10, 0.14), depth=0.30, rough=0.38, metal=0.0, heat=0.0),
    "Snow": dict(fresh=(0.50, 0.56, 0.64), dust=(0.72, 0.76, 0.82), hole=(0.20, 0.25, 0.32), depth=0.34, rough=0.95, metal=0.0, heat=0.0, tex="Soft"),
    "Sand": dict(fresh=(0.23, 0.155, 0.085), dust=(0.40, 0.29, 0.17), hole=(0.09, 0.058, 0.032), depth=0.32, rough=0.97, metal=0.0, heat=0.0, tex="Soft"),
}
# name, physical surfaces, words in material / mesh names, width min / max, glow s, sparks, along the grain
SETS = [
    ("Concrete", [PS.SURFACE_TYPE2, PS.SURFACE_TYPE6], ["Concrete", "Asphalt", "Brick", "Stone"], 15, 23, 0.0, 0.0, False),
    ("Ice", [], ["Ice", "Glacier", "Icicle", "Frozen"], 19, 30, 0.0, 0.0, False),
    ("Snow", [PS.SURFACE_TYPE7], ["Snow"], 16, 24, 0.0, 0.0, False),
    ("Sand", [PS.SURFACE_TYPE8], ["Sand", "Dune", "Dirt", "Desert"], 16, 25, 0.0, 0.0, False),
    ("Metal", [PS.SURFACE_TYPE1], ["Metal", "Steel", "Rust", "Iron", "Container", "Pipe", "Tank", "Lab", "Server", "Drill", "Machine", "Walkway", "Rail", "Door", "Crane"], 8.5, 12, 1.3, 0.22, False),
    ("Wood", [PS.SURFACE_TYPE3], ["Wood", "Plank", "Crate", "Pallet"], 13, 19, 0.0, 0.0, True),
    ("Water", [PS.SURFACE_TYPE4, PS.SURFACE_TYPE5], ["Water", "Sea", "Glass"], 10, 10, 0.0, 0.0, False),
]

FRAME = r"""
float3 N = normalize(cross(ddy(WP), ddx(WP)) + float3(0, 0, 1e-6));
N = dot(N, V) < 0 ? -N : N;
float3 T = Axis.rgb * 2.0 - 1.0; T = normalize(T - N * dot(N, T) + float3(1e-5, 0, 0));
float3 B = cross(N, T);
"""
MARCH = FRAME + r"""
float3 v = float3(dot(V, T), dot(V, B), max(dot(V, N), 0.14));
float2 d = -v.xy / v.z * Depth;
float lod = clamp(log2(max(length(ddx(UV)), length(ddy(UV))) * 512.0), 0.0, 6.0);
const int K = 30;
float h = 1.0, was = 1.0, hWas = 1.0; float2 p = UV - d * 0.2;
float t = Texture2DSampleLevel(Tex, TexSampler, p, lod).r;
[loop] for (int i = 1; i <= K && t < h; i++) { hWas = h; was = t; h = 1.0 - i / float(K); p = UV + d * (0.8 - h); t = Texture2DSampleLevel(Tex, TexSampler, p, lod).r; }
float a = saturate((hWas - was) / max((hWas - was) + (t - h), 1e-4));
h = lerp(hWas, h, a); p = UV + d * (0.8 - h);
return float4(p, h, lod);
"""
# 0 where the surface stands square to the projection (a floor stain would smear up the wall behind it): there one of
# the UV gradients vanishes.
FACE = r"""
float3 dpx = ddx(WP), dpy = ddy(WP); float2 dux = ddx(UV), duy = ddy(UV);
float3 fn = cross(dpx, dpy); float3 e1 = cross(dpy, fn), e2 = cross(fn, dpx);
float lu = length(e1 * dux.x + e2 * duy.x), lv = length(e1 * dux.y + e2 * duy.y);
float facing = smoothstep(0.22, 0.42, min(lu, lv) / max(max(lu, lv), 1e-9));
"""
SHADE = FACE + r"""
float2 p = Hit.xy; float lod = Hit.w;
float3 t = Texture2DSampleLevel(Tex, TexSampler, p, lod).rgb;
float2 q = abs(p - 0.5); float inside = step(max(q.x, q.y), 0.498);
float deep = saturate((0.8 - t.r) / 0.8);
float avg = Texture2DSampleLevel(Tex, TexSampler, p, lod + 4.0).r;               // the wide neighbourhood stands higher = in shade
float ao = saturate(1.0 - max(0.0, avg - t.r) * 2.3) * lerp(1.0, 0.16, smoothstep(0.35, 0.95, deep));
float3 c = lerp(Dust, Fresh, saturate(t.g * 1.25));
c = lerp(c, Hole, smoothstep(0.5, 0.85, deep)) * ao;
return float4(c, t.b * inside * facing);
"""
NORMAL = FRAME + r"""
float2 p = Hit.xy; float lod = max(Hit.w, 0.5); float e = 1.5 / 512.0 * exp2(lod);
float du = Texture2DSampleLevel(Tex, TexSampler, p + float2(e, 0), lod).r - Texture2DSampleLevel(Tex, TexSampler, p - float2(e, 0), lod).r;
float dv = Texture2DSampleLevel(Tex, TexSampler, p + float2(0, e), lod).r - Texture2DSampleLevel(Tex, TexSampler, p - float2(0, e), lod).r;
return normalize(N - (T * du + B * dv) * Depth / (2.0 * e));
"""
REST = r"""
float3 t = Texture2DSampleLevel(Tex, TexSampler, Hit.xy, Hit.w).rgb;
float bare = saturate(t.g * 1.3);
float r = length(Hit.xy - 0.5);
float heat = Axis.a * Heat * smoothstep(0.24, 0.10, r) * step(0.15, t.r);
return float3(lerp(0.95, Rough, bare), Metal * bare * step(0.25, t.r), heat);
"""


def load(p):
    return unreal.load_asset(p) if EAL.does_asset_exist(p) else None


def textures():
    names = ["T_Hole_%s_%d" % (n, i) for n in ("Concrete", "Metal", "Wood", "Ice", "Soft") for i in range(3)]
    tasks = []
    for n in names:
        if load(TEX + "/" + n) and not REIMPORT:
            continue
        t = unreal.AssetImportTask()
        t.filename, t.destination_path = os.path.join(SRC, n + ".png"), TEX
        t.replace_existing, t.automated, t.save = True, True, False
        tasks.append(t)
    if tasks:
        AT.import_asset_tasks(tasks)
    out = {}
    for n in names:
        x = load(TEX + "/" + n)
        x.set_editor_property("srgb", False)
        x.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
        x.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
        x.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        EAL.save_loaded_asset(x)
        out[n] = x
    return out


def master(tex):
    m = load(MAT + "/M_BulletHole") or AT.create_asset("M_BulletHole", MAT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("tangent_space_normal", False)
    new = lambda c, y: MEL.create_material_expression(m, c, -1200, y)
    tob = new(unreal.MaterialExpressionTextureObjectParameter, 0)
    tob.set_editor_property("parameter_name", "Map")
    tob.set_editor_property("texture", tex)
    tob.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    wp = new(unreal.MaterialExpressionWorldPosition, 200)
    wp.set_editor_property("world_position_shader_offset", unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
    src = {"Tex": tob, "UV": new(unreal.MaterialExpressionTextureCoordinate, 100), "WP": wp,
           "V": new(unreal.MaterialExpressionCameraVectorWS, 300), "Axis": new(unreal.MaterialExpressionDecalColor, 400)}
    for k, (n, v) in enumerate((("Depth", 0.3), ("Rough", 0.9), ("Metal", 0.0), ("Heat", 0.0))):
        s = new(unreal.MaterialExpressionScalarParameter, 500 + k * 80)
        s.set_editor_property("parameter_name", n); s.set_editor_property("default_value", v); src[n] = s
    for k, n in enumerate(("Fresh", "Dust", "Hole")):
        s = new(unreal.MaterialExpressionVectorParameter, 850 + k * 100)
        s.set_editor_property("parameter_name", n); src[n] = s

    def node(code, out, ins, x, y, desc):
        n = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
        n.set_editor_property("code", code); n.set_editor_property("output_type", out); n.set_editor_property("description", desc)
        pins = []
        for i in ins:
            p = unreal.CustomInput(); p.set_editor_property("input_name", i); pins.append(p)
        n.set_editor_property("inputs", pins)
        for i in ins:
            assert MEL.connect_material_expressions(src[i], "RGBA" if i == "Axis" else "", n, i), (desc, i)
        return n

    def mask(e, chan, y):
        c = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -250, y)
        for k in "rgba":
            c.set_editor_property(k, k in chan)
        MEL.connect_material_expressions(e, "", c, "")
        return c

    def mul(a, b, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, x, y)
        MEL.connect_material_expressions(a, "", e, "A"); MEL.connect_material_expressions(b, "", e, "B")
        return e
    O = unreal.CustomMaterialOutputType
    src["Hit"] = node(MARCH, O.CMOT_FLOAT4, ["Tex", "UV", "WP", "V", "Axis", "Depth"], -800, 0, "March")
    shade = node(SHADE, O.CMOT_FLOAT4, ["Tex", "UV", "WP", "Hit", "Fresh", "Dust", "Hole"], -500, 0, "Shade")
    nrm = node(NORMAL, O.CMOT_FLOAT3, ["Tex", "Hit", "WP", "V", "Axis", "Depth"], -500, 250, "Normal")
    rest = node(REST, O.CMOT_FLOAT3, ["Tex", "Hit", "Axis", "Rough", "Metal", "Heat"], -500, 500, "RoughMetalHeat")
    life = MEL.create_material_expression(m, unreal.MaterialExpressionDecalLifetimeOpacity, -250, 200)
    glow = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -250, 700)
    glow.set_editor_property("constant", unreal.LinearColor(1.0, 0.22, 0.03))
    P = unreal.MaterialProperty
    MEL.connect_material_property(mask(shade, "rgb", 0), "", P.MP_BASE_COLOR)
    MEL.connect_material_property(mul(mask(shade, "a", 100), life, -100, 150), "", P.MP_OPACITY)
    MEL.connect_material_property(nrm, "", P.MP_NORMAL)
    MEL.connect_material_property(mask(rest, "r", 450), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(mask(rest, "g", 550), "", P.MP_METALLIC)
    MEL.connect_material_property(mul(mask(rest, "b", 650), glow, -100, 650), "", P.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    print("M_BulletHole instructions", MEL.get_statistics(m).num_pixel_shader_instructions)
    return m


def run():
    tex = textures()
    m = master(tex["T_Hole_Concrete_0"])
    mats = {}
    for name, L in LOOKS.items():
        for i in range(3):
            p = "MI_Hole_%s_%d" % (name, i)
            mi = load(MAT + "/" + p) or AT.create_asset(p, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            mi.set_editor_property("parent", m)
            MEL.set_material_instance_texture_parameter_value(mi, "Map", tex["T_Hole_%s_%d" % (L.get("tex", name), i)])
            for k, v in (("Fresh", L["fresh"]), ("Dust", L["dust"]), ("Hole", L["hole"])):
                MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
            for k, v in (("Depth", L["depth"]), ("Rough", L["rough"]), ("Metal", L["metal"]), ("Heat", L["heat"])):
                MEL.set_material_instance_scalar_parameter_value(mi, k, v)
            MEL.update_material_instance(mi)
            EAL.save_loaded_asset(mi)
            mats.setdefault(name, []).append(mi)
    da = load(DATA) or AT.create_asset("DA_BulletHoles", "/Game/Aegis/Data", unreal.AegisBulletHoleSettings, unreal.DataAssetFactory())
    sets = []
    for name, surf, words, lo, hi, heat, sparks, grain in SETS:
        s = unreal.AegisBulletHoleSet()
        for k, v in (("name", name), ("surfaces", surf), ("name_words", words), ("materials", mats.get(name, [])), ("size_min", lo), ("size_max", hi),
                     ("heat_time", heat), ("sparks", sparks), ("along_grain", grain)):
            s.set_editor_property(k, v)
        sets.append(s)
    da.set_editor_property("sets", sets)
    da.set_editor_property("gore", unreal.load_asset("/Game/Aegis/Data/DA_Gore"))
    print("SAVED", DATA, EAL.save_loaded_asset(da))
    for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_class(unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisWeaponRules"), True):
        r = a.get_asset()
        r.set_editor_property("bullet_holes", da)
        print("MODIFIED:", a.package_name, EAL.save_loaded_asset(r))


run()
