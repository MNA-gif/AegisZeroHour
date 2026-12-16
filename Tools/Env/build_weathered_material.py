# GDD §7.1 Chapter 1 look · M_PortWeathered: world-space walls and ground with dirt, rust runs, chipped paint and puddles.
# World-projected, so every grey-box piece keeps its size and collision and neighbouring pieces line up without seams.
# Reads Wetness / RainIntensity from MPC_Weather like M_PortSurface.
# Run in the editor: exec(open(r"<project>/Tools/Env/build_weathered_material.py", encoding="utf-8").read())
import unreal

L = unreal.MaterialEditingLibrary
MAT = "/Game/Aegis/Environment/Port/Materials/"
TEX = "/Game/Aegis/Environment/Port/Textures/"
MPC = "/Game/Aegis/Environment/Weather/MPC_Weather"

UV_CODE = """
float3 a = abs(N);
float2 w = a.z > 0.7 ? P.xy : (a.x > a.y ? float2(-P.y * sign(N.x), -P.z) : float2(P.x * sign(N.y), -P.z));
UVStreak = float2(w.x / 420.0, w.y / 5200.0);
UVGrunge = w / 1150.0 + 0.37;
UVRust = w / 260.0;
return w / max(TileCm, 1.0);
"""

MAIN_CODE = """
struct F {
  float h(float2 p) { p = frac(p * float2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return frac((p.x + p.y) * p.x); }
  float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + float2(1, 1)), f.x), f.y); }
  float fbm(float2 p) { return n(p) * 0.6 + n(p * 2.13 + 7.1) * 0.27 + n(p * 5.3 + 3.7) * 0.13; }
} f;
float3 a = abs(N);
bool flatUp = a.z > 0.7;
float3 T = flatUp ? float3(1, 0, 0) : (a.x > a.y ? float3(0, -sign(N.x), 0) : float3(sign(N.y), 0, 0));
float3 B = flatUp ? float3(0, 1, 0) : float3(0, 0, -1);
float2 w = flatUp ? P.xy : float2(dot(P, T), -P.z);
float lum = dot(Grunge, 0.333), st = dot(Streak, 0.333);
float big = f.fbm(w / 700.0);
float3 c = BC * Tint * lerp(0.72, 1.18, big);
float r = R;
float3 nt = NT;
float up = saturate(N.z);

if (!flatUp) {
  // Painted lower band, chipped by the grunge map.
  float edge = BandTop + (f.n(w / 35.0) - 0.5) * 5.0;
  float chip = smoothstep(0.42, 0.56, f.fbm(w / 42.0) + lum * 0.35);
  float band = step(P.z, edge) * (1 - chip * 0.85) * BandAmount;
  c = lerp(c, BandColor * (0.6 + dot(BC, 0.333)), band);
  r = lerp(r, 0.45, band);
  // Dirt rising from the ground, rain runs from the top edge.
  float dirt = saturate(1 - (P.z - GroundZ) / DirtHeight + (big - 0.5) * 1.1);
  c *= lerp(1.0, float3(0.28, 0.24, 0.20), saturate(dirt * dirt) * DirtAmount);
  float run = smoothstep(0.50, 0.78, f.fbm(float2(w.x / 46.0, w.y / 900.0)) + (st - 0.25) * 0.5);
  float fromTop = saturate(1 - (TopZ - P.z) / RunLength);
  c *= lerp(1.0, 0.42, run * lerp(0.35, 1.0, fromTop) * DirtAmount);
  float rustRun = smoothstep(0.58, 0.74, f.fbm(float2(w.x / 70.0 + 31.0, w.y / 1400.0))) * lerp(0.15, 1.0, fromTop);
  float rk = saturate(rustRun * RustAmount * (0.5 + f.n(w / 18.0)));
  c = lerp(c, RustTex * float3(1.0, 0.62, 0.42), rk);
  r = lerp(r, 0.8, rk);
}
float wet = Wet * WetResponse;
c *= lerp(1.0, flatUp ? 0.42 : 0.66, wet);
r = lerp(r, r * (flatUp ? 0.42 : 0.62), wet);
if (flatUp && up > 0.5) {
  // Large dark stains, then puddles with rain rings.
  c *= lerp(1.0, 0.5, smoothstep(0.55, 0.72, f.fbm(w / 310.0 + 19.0)) * DirtAmount);
  float pm = f.fbm(w / PuddleSize + 4.2) + (lum - 0.3) * 0.12;
  float p = smoothstep(1 - PuddleAmount, 1 - PuddleAmount + 0.07, pm) * wet;
  float2 ring = 0;
  for (int k = 0; k < 2; k++) {
    float2 q = w / (34.0 + 17.0 * k) + k * 9.7, id = floor(q), d = frac(q) - 0.5;
    float ph = frac(Time * 1.3 + f.h(id + k * 41.0)); float2 o = (float2(f.h(id + 5.0), f.h(id + 11.0)) - 0.5) * 0.4;
    d -= o; float len = length(d) + 1e-4;
    ring += d / len * sin((len - ph * 0.45) * 60.0) * smoothstep(0.06, 0.0, abs(len - ph * 0.45)) * (1 - ph);
  }
  float far = saturate(1 - Dist / 2500.0);
  nt = normalize(lerp(nt, float3(ring * 0.35 * Rain * far, 1), p));
  c = lerp(c, c * lerp(0.8, 0.35, saturate(1 - Dist / 6000.0)), p);
  r = lerp(r, 0.04, p);
}
nt.xy *= NormalStrength;
Rough = clamp(r * RoughMul, 0.03, 1.0);
NormalW = normalize(T * nt.x + B * nt.y + N * max(nt.z, 0.05));
return saturate(c);
"""


def tex(name):
    return unreal.load_asset(TEX + name)


def master():
    path = MAT + "M_PortWeathered"
    m = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else \
        unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_PortWeathered", MAT[:-1], unreal.Material, unreal.MaterialFactoryNew())
    L.delete_all_material_expressions(m)
    m.set_editor_property("tangent_space_normal", False)

    def ex(cls, x, y, **kw):
        e = L.create_material_expression(m, cls, x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    def custom(code, inputs, outs, otype, x, y):
        e = ex(unreal.MaterialExpressionCustom, x, y, code=code, output_type=otype)
        ins = []
        for n in inputs:
            i = unreal.CustomInput(); i.set_editor_property("input_name", n); ins.append(i)
        e.set_editor_property("inputs", ins)
        ol = []
        for n, t in outs:
            o = unreal.CustomOutput(); o.set_editor_property("output_name", n); o.set_editor_property("output_type", t); ol.append(o)
        e.set_editor_property("additional_outputs", ol)
        for n, (src, pin) in inputs.items():
            assert L.connect_material_expressions(src, pin, e, n), (n, pin)
        return e

    T = unreal.CustomMaterialOutputType
    y = [-900]

    def sc(n, v):
        y[0] += 70
        return (ex(unreal.MaterialExpressionScalarParameter, -1500, y[0], parameter_name=n, default_value=v), "")

    def vec(n, v):
        y[0] += 130
        return (ex(unreal.MaterialExpressionVectorParameter, -1500, y[0], parameter_name=n, default_value=unreal.LinearColor(*v)), "")

    P = (ex(unreal.MaterialExpressionWorldPosition, -2400, -300), "")
    N = (ex(unreal.MaterialExpressionVertexNormalWS, -2400, -150), "")
    uv = custom(UV_CODE, {"P": P, "N": N, "TileCm": sc("TileCm", 300.0)},
                [("UVStreak", T.CMOT_FLOAT2), ("UVGrunge", T.CMOT_FLOAT2), ("UVRust", T.CMOT_FLOAT2)], T.CMOT_FLOAT2, -2000, -200)
    S = unreal.MaterialSamplerType

    def samp(param, default, st, pin, yy):
        e = ex(unreal.MaterialExpressionTextureSampleParameter2D, -1000, yy, parameter_name=param, texture=tex(default), sampler_type=st,
               sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        assert L.connect_material_expressions(uv, pin, e, "UVs"), pin
        return (e, "RGB")

    bc = samp("BaseColor", "T_Concrete034_BaseColor", S.SAMPLERTYPE_COLOR, "return", -900)
    nt = samp("Normal", "T_Concrete034_Normal", S.SAMPLERTYPE_NORMAL, "return", -650)
    ro = samp("Roughness", "T_Concrete034_Roughness", S.SAMPLERTYPE_MASKS, "return", -400)
    ao = samp("AO", "T_Asphalt031_AO", S.SAMPLERTYPE_MASKS, "return", -150)
    gr = samp("Grunge", "T_Rust009_BaseColor", S.SAMPLERTYPE_COLOR, "UVGrunge", 100)
    sk = samp("Streak", "T_Rust009_BaseColor", S.SAMPLERTYPE_COLOR, "UVStreak", 350)
    ru = samp("RustTex", "T_Rust009_BaseColor", S.SAMPLERTYPE_COLOR, "UVRust", 600)

    def mpc(n, yy):
        e = ex(unreal.MaterialExpressionCollectionParameter, -1000, yy, collection=unreal.load_asset(MPC))
        e.set_editor_property("parameter_name", n)
        return (e, "")

    main = custom(MAIN_CODE, {
        "P": P, "N": N, "BC": bc, "NT": nt, "R": (ro[0], "R"), "Grunge": gr, "Streak": sk, "RustTex": ru,
        "Wet": mpc("Wetness", 850), "Rain": mpc("RainIntensity", 950),
        "Time": (ex(unreal.MaterialExpressionTime, -1000, 1050), ""), "Dist": (ex(unreal.MaterialExpressionPixelDepth, -1000, 1150), ""),
        "Tint": vec("Tint", (1, 1, 1, 1)), "BandColor": vec("BandColor", (0.05, 0.08, 0.09, 1)),
        "BandTop": sc("BandTop", 120.0), "BandAmount": sc("BandAmount", 0.0), "GroundZ": sc("GroundZ", 0.0), "TopZ": sc("TopZ", 600.0),
        "DirtHeight": sc("DirtHeight", 170.0), "RunLength": sc("RunLength", 450.0), "DirtAmount": sc("DirtAmount", 0.9),
        "RustAmount": sc("RustAmount", 0.5), "WetResponse": sc("WetResponse", 1.0), "PuddleAmount": sc("PuddleAmount", 0.45),
        "PuddleSize": sc("PuddleSize", 420.0), "NormalStrength": sc("NormalStrength", 1.0), "RoughMul": sc("RoughMul", 1.0)},
        [("Rough", T.CMOT_FLOAT1), ("NormalW", T.CMOT_FLOAT3)], T.CMOT_FLOAT3, -300, 0)
    M = unreal.MaterialProperty
    assert L.connect_material_property(main, "return", M.MP_BASE_COLOR)
    assert L.connect_material_property(main, "Rough", M.MP_ROUGHNESS)
    assert L.connect_material_property(main, "NormalW", M.MP_NORMAL)
    assert L.connect_material_property(ao[0], "R", M.MP_AMBIENT_OCCLUSION)
    assert L.connect_material_property(sc("Metallic", 0.0)[0], "", M.MP_METALLIC)
    m.set_editor_property("used_with_nanite", True)
    L.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, False)
    print("BUILT:", path, L.get_statistics(m))
    return m


def instance(name, textures, scalars, vectors=None):
    path = MAT + name
    mi = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else \
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    L.set_material_instance_parent(mi, unreal.load_asset(MAT + "M_PortWeathered"))
    for k, v in textures.items():
        t = tex(v); assert t, v
        L.set_material_instance_texture_parameter_value(mi, k, t)
    for k, v in scalars.items():
        L.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (vectors or {}).items():
        L.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    L.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
    print("INSTANCE:", path)
    return mi


def ph(n):
    return {"BaseColor": "T_%s_BaseColor" % n, "Normal": "T_%s_Normal" % n, "Roughness": "T_%s_Roughness" % n, "AO": "T_%s_AO" % n}


def instances():
    """Yard (B1) set; later zones add their own instances here."""
    instance("MI_PortW_YardWall", ph("concrete_wall_004"), {"TileCm": 400, "BandAmount": 1.0, "BandTop": 130, "RustAmount": 0.7, "DirtAmount": 0.75},
             {"Tint": (1.35, 1.3, 1.25, 1), "BandColor": (0.42, 0.075, 0.035, 1)})
    instance("MI_PortW_DockConcrete", {"BaseColor": "T_Concrete034_BaseColor", "Normal": "T_Concrete034_Normal", "Roughness": "T_Concrete034_Roughness"}, {"TileCm": 220, "TopZ": 250, "RunLength": 200, "RustAmount": 0.6, "PuddleAmount": 0.4},
             {"Tint": (0.8, 0.78, 0.75, 1)})
    instance("MI_PortW_Corrugated", ph("rusty_corrugated_iron"), {"TileCm": 250, "RustAmount": 0.35, "Metallic": 0.35, "DirtAmount": 0.7},
             {"Tint": (2.6, 2.1, 1.8, 1)})
    instance("MI_PortW_Tunnel", ph("worn_plaster_wall"), {"TileCm": 280, "TopZ": 400, "RunLength": 320, "RustAmount": 0.7, "DirtHeight": 110, "PuddleAmount": 0.55},
             {"Tint": (1.6, 1.65, 1.7, 1)})
    instance("MI_PortW_RampPlate", ph("DiamondPlate008A"), {"TileCm": 100, "RustAmount": 0.5, "Metallic": 0.25, "TopZ": 250, "PuddleAmount": 0.0},
             {"Tint": (0.75, 0.6, 0.45, 1)})
    instance("MI_PortW_YardGround", ph("asphalt_02"), {"TileCm": 420, "PuddleAmount": 0.47, "PuddleSize": 520},
             {"Tint": (1.15, 1.18, 1.25, 1)})


def zone_instances():
    """Surfaces of the other Chapter 1 zones (A, C, D, E, T, F)."""
    conc = {"BaseColor": "T_Concrete034_BaseColor", "Normal": "T_Concrete034_Normal", "Roughness": "T_Concrete034_Roughness"}
    planks = {k: "T_Planks037A_" + k for k in ("BaseColor", "Normal", "Roughness", "AO")}
    # A bridge and descent: cold concrete, faded blue-green band.
    instance("MI_PortW_LaneWall", ph("concrete_wall_004"), {"TileCm": 400, "BandAmount": 1.0, "BandTop": 110, "RustAmount": 0.8, "DirtAmount": 0.85},
             {"Tint": (1.2, 1.22, 1.22, 1), "BandColor": (0.05, 0.16, 0.17, 1)})
    instance("MI_PortW_BridgePillar", conc, {"TileCm": 240, "TopZ": 1180, "RunLength": 900, "RustAmount": 0.8}, {"Tint": (0.9, 0.9, 0.88, 1)})
    instance("MI_PortW_BridgeDeck", ph("DiamondPlate008A"), {"TileCm": 120, "Metallic": 0.25, "PuddleAmount": 0.42, "PuddleSize": 260}, {"Tint": (0.7, 0.6, 0.5, 1)})
    # C maze: ochre band.
    instance("MI_PortW_MazeWall", ph("concrete_wall_004"), {"TileCm": 400, "BandAmount": 1.0, "BandTop": 150, "RustAmount": 0.75, "DirtAmount": 0.8},
             {"Tint": (1.3, 1.22, 1.12, 1), "BandColor": (0.42, 0.22, 0.04, 1)})
    # D customs hall (dry inside, floor at -250): old plaster, office green band.
    instance("MI_PortW_Customs", ph("worn_plaster_wall"), {"TileCm": 320, "BandAmount": 1.0, "BandTop": -100, "GroundZ": -250, "TopZ": 550, "RustAmount": 0.35,
             "DirtAmount": 0.7, "WetResponse": 0.1}, {"Tint": (1.2, 1.18, 1.08, 1), "BandColor": (0.06, 0.17, 0.10, 1)})
    instance("MI_PortW_CustomsFloor", conc, {"TileCm": 260, "WetResponse": 0.55, "PuddleAmount": 0.28, "PuddleSize": 600}, {"Tint": (0.6, 0.6, 0.58, 1)})
    # E1 dry dock pit (floor at -600): algae up to the old water line.
    instance("MI_PortW_DockPit", ph("concrete_wall_004"), {"TileCm": 400, "BandAmount": 0.85, "BandTop": -360, "GroundZ": -600, "TopZ": 0, "RunLength": 420,
             "RustAmount": 1.0, "DirtHeight": 260}, {"Tint": (1.15, 1.15, 1.1, 1), "BandColor": (0.07, 0.12, 0.035, 1)})
    instance("MI_PortW_PitFloor", conc, {"TileCm": 300, "PuddleAmount": 0.56, "PuddleSize": 650}, {"Tint": (0.62, 0.66, 0.6, 1)})
    # E2 office block: peeling paint, dry.
    instance("MI_PortW_Office", ph("peeling_painted_wall"), {"TileCm": 260, "BandAmount": 1.0, "BandTop": 115, "TopZ": 400, "RunLength": 250, "RustAmount": 0.25,
             "DirtAmount": 0.7, "DirtHeight": 70, "WetResponse": 0.1}, {"Tint": (0.75, 1.15, 1.05, 1), "BandColor": (0.10, 0.14, 0.13, 1)})
    instance("MI_PortW_OfficeCeiling", ph("worn_plaster_wall"), {"TileCm": 300, "WetResponse": 0.1, "PuddleAmount": 0.0}, {"Tint": (0.9, 0.9, 0.86, 1)})
    # F pier, helipad and sea.
    instance("MI_PortW_Planks", planks, {"TileCm": 200, "PuddleAmount": 0.40, "PuddleSize": 330, "DirtAmount": 0.8}, {"Tint": (1.1, 1.0, 0.9, 1)})
    instance("MI_PortW_Helipad", conc, {"TileCm": 260, "PuddleAmount": 0.45}, {"Tint": (0.55, 0.57, 0.6, 1)})
    instance("MI_PortW_Sea", conc, {"TileCm": 900, "PuddleAmount": 1.2, "DirtAmount": 0.0}, {"Tint": (0.05, 0.09, 0.11, 1)})


if __name__ != "aegis_weathered_lib":
    master()
    instances()
    zone_instances()
