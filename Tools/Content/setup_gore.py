import unreal, os
# GDD §4.8 Gore rule · builds DA_Gore (UAegisGoreSettings) and its content, and puts it on every enemy data.
# Not in GDD (Karahan 13.12.2026): realistic but optimized blood + cybernetic (hydraulic) fluid + sparks.
#  - SM_GoreDroplet: 48-triangle sphere (100 cm) drawn as instances (one draw per kind).
#  - M_GoreDroplet (wet, glossy; MI blood = dark red, MI fluid = milky white-blue hydraulic fluid),
#    M_GoreSpark (additive, hot), M_GoreMist (soft translucent puff, fade = per-instance custom data 0).
#  - M_GoreDecal: deferred decal, mask from T_Splat_* / T_Pool (Tools/Content/make_splat_textures.py), wet + dark,
#    fades with the decal lifetime. MI per mask x kind.
#  - Stump / neck caps, meat and machine chunks: the Blender props (/Game/Aegis/Meshes/Props).
#  - Limb-off / head-off sounds: SFX_Glory_Rip / SFX_Glory_HeadPop.
# Karahan 21.12.2026 (heavy gore pass, "blood looked like paint"): bigger, denser bursts; decals get a wet bump from the
# mask (normal from its slope), a near-black thick core and a redder thin rim; exit-wound spatter on the wall behind
# (T_Spatter_*, Tools/Content/make_spatter_textures.py); a wet blood layer on the enemy model (M_GoreBodyBlood overlay,
# soaks round each wound and runs down).
# Safe to run again (PIE stopped).

AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MAT = "/Game/Aegis/Materials/Gore"
TEX = "/Game/Aegis/Textures/Gore"
MESH = "/Game/Aegis/Meshes/Gore"
PROPS = "/Game/Aegis/Meshes/Props"
DATA = "/Game/Aegis/Data/DA_Gore"
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Content", "Textures")
DROPS = ["T_Blood_Drop_%d" % i for i in range(4)]          # Tools/Content/make_blood_textures.py
SPLATS = ["T_Blood_Splat_%d" % i for i in range(6)]
SPATTERS = ["T_Blood_Exit_%d" % i for i in range(4)]
POOLS = ["T_Blood_Pool_%d" % i for i in range(2)]

BLOOD = (0.040, 0.0014, 0.001)    # fresh blood is near black-red except where light catches it
MEAT = (0.075, 0.006, 0.005)

# Droplet / burst tuning (DA_Gore; see AegisGoreSettings.h for what each does).
TUNING = {
    "max_droplets": 2600,
    "droplet_size_min": 0.35, "droplet_size_max": 2.4, "stretch_per_speed": 0.0032,
    "burst_droplets": 95, "burst_speed_min": 180.0, "burst_speed_max": 880.0, "burst_cone": 34.0,
    "back_spray_share": 0.22, "spark_share": 0.3, "mist_puffs": 5, "mist_size": 30.0, "mist_life": 0.42,
    "splat_chance": 0.85, "splat_per_droplet_size": 26.0, "splat_size_min": 8.0, "splat_size_max": 92.0, "max_splats": 420, "drop_stain_size": 34.0, "run_time": 5.0, "wall_stretch": 1.25,
    "stream_droplets": 6, "stream_speed": 320.0, "pool_size": 185.0, "pool_grow_time": 4.0,
    "hit_burst_strength": 0.75, "min_hit_burst_strength": 0.6, "weak_point_burst_scale": 2.5, "corpse_burst_scale": 0.7,
    "exit_splatter_range": 400.0, "exit_splatter_size": 135.0, "exit_splatter_size_max": 230.0, "exit_splatter_chance": 0.85,
    "exit_splatter_cone": 16.0, "exit_splatter_rays": 2,
    "body_blood_per_hit": 0.05, "body_blood_on_death": 0.2, "body_blood_on_glory_kill": 0.5, "body_blood_max": 0.75,
    "body_blood_spread_time": 0.7, "body_wound_radius": 12.0,
}


def load(path):
    try:
        a = unreal.load_asset(path)
        if a:
            return a
    except Exception:
        pass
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


def vparam(m, name, val, x, y):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", unreal.LinearColor(val[0], val[1], val[2], 1.0))
    return n


def sparam(m, name, val, x, y):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", val)
    return n


def mul(m, a, b, x, y, a_out="", b_out=""):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, x, y)
    MEL.connect_material_expressions(a, a_out, n, "A")
    MEL.connect_material_expressions(b, b_out, n, "B")
    return n


def custom_data(m, x, y):
    n = MEL.create_material_expression(m, unreal.MaterialExpressionPerInstanceCustomData, x, y)
    n.set_editor_property("data_index", 0)
    n.set_editor_property("const_default_value", 1.0)
    return n


def finish(m):
    m.set_editor_property("used_with_instanced_static_meshes", True)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)


def droplet_material():
    m = fresh_material("M_GoreDroplet")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    bc = vparam(m, "Color", BLOOD, -500, -200)
    ro = sparam(m, "Roughness", 0.08, -500, 0)
    sp = sparam(m, "Specular", 0.9, -500, 100)
    ec = vparam(m, "Glow", (0, 0, 0), -500, 200)
    MEL.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.connect_material_property(ec, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish(m)
    return m


def spark_material():
    m = fresh_material("M_GoreSpark")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    c = vparam(m, "Color", (14.0, 4.5, 0.9), -600, 0)
    f = custom_data(m, -600, 200)
    MEL.connect_material_property(mul(m, c, f, -300, 0), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish(m)
    return m


def mist_material():
    m = fresh_material("M_GoreMist")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    c = vparam(m, "Color", (0.05, 0.004, 0.003), -700, -150)
    # Soft edge: 1 - fresnel, so the sphere reads as a puff, not a ball.
    fr = MEL.create_material_expression(m, unreal.MaterialExpressionFresnel, -900, 150)
    fr.set_editor_property("exponent", 1.2)
    om = MEL.create_material_expression(m, unreal.MaterialExpressionOneMinus, -700, 150)
    MEL.connect_material_expressions(fr, "", om, "")
    pw = MEL.create_material_expression(m, unreal.MaterialExpressionPower, -550, 150)
    MEL.connect_material_expressions(om, "", pw, "Base")
    pw.set_editor_property("const_exponent", 2.0)
    f = custom_data(m, -700, 320)
    a = sparam(m, "Opacity", 0.5, -700, 420)
    o = mul(m, mul(m, pw, f, -400, 200), a, -250, 250)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(o, "", unreal.MaterialProperty.MP_OPACITY)
    finish(m)
    return m


# GDD §19.4 (22.12.2026). Texture: R thickness, G coverage, B arrival time. DecalColor: r spread, g = 1 - dryness, b shade.
# The frame is rebuilt from the world position, and the normal goes out in world space: a decal has no tangent basis, so
# the old tangent normal lit every wall stain as if it lay on the floor.
STAIN_COMMON = r"""
struct FStain { float2 At(Texture2D T, SamplerState S, float2 uv, float grow) {
  float3 t = Texture2DSample(T, S, uv).rgb;
  float front = smoothstep(0.0, 0.05, grow * 1.06 - t.b);
  return float2(t.r * lerp(0.35, 1.0, smoothstep(0.0, 0.22, grow * 1.06 - t.b)) * front, t.g * front); } };
FStain F;
float2 s = F.At(Tex, TexSampler, UV, Look.r);
"""
# 0 where the surface stands square to the projection (a floor stain would smear up the wall behind it): there one of
# the UV gradients vanishes.
FACE = r"""
float3 dpx = ddx(WP), dpy = ddy(WP); float2 dux = ddx(UV), duy = ddy(UV);
float3 fn = cross(dpx, dpy); float3 e1 = cross(dpy, fn), e2 = cross(fn, dpx);
float lu = length(e1 * dux.x + e2 * duy.x), lv = length(e1 * dux.y + e2 * duy.y);
float facing = smoothstep(0.22, 0.42, min(lu, lv) / max(max(lu, lv), 1e-9));
"""
STAIN_COLOR = STAIN_COMMON + FACE + r"""
float dry = 1.0 - Look.g;
float thick = saturate(s.x);
// Blood swallows light: a film is red, a millimetre is nearly black.
float3 absorb = float3(2.6, 9.0, 10.0);
float3 film = float3(0.26, 0.016, 0.006);
float3 c = film * exp(-absorb * (0.35 + thick * 1.25)) ;
c = lerp(c, float3(0.020, 0.0042, 0.0022) * (0.6 + 0.8 * (1.0 - thick)), dry * 0.75) * Look.b;
float a = smoothstep(0.12, 0.6, s.y) * lerp(0.62, 0.985, smoothstep(0.02, 0.35, thick));
return float4(c, a * facing);
"""
STAIN_ROUGH = STAIN_COMMON + r"""
float dry = 1.0 - Look.g;
return lerp(lerp(0.46, 0.11, smoothstep(0.1, 0.5, s.x)), 0.62, dry);
"""
STAIN_NORMAL = r"""
struct FStain { float H(Texture2D T, SamplerState S, float2 uv, float grow) {
  float3 t = Texture2DSampleLevel(T, S, uv, 1.0).rgb;
  return sqrt(saturate(t.r + 0.001)) * smoothstep(0.0, 0.10, grow * 1.06 - t.b); } };
FStain F;
float e = 1.6 / 512.0;
float hu = F.H(Tex, TexSampler, UV + float2(e, 0), Look.r) - F.H(Tex, TexSampler, UV - float2(e, 0), Look.r);
float hv = F.H(Tex, TexSampler, UV + float2(0, e), Look.r) - F.H(Tex, TexSampler, UV - float2(0, e), Look.r);
float3 px = ddx(WP), py = ddy(WP);
float3 n = normalize(cross(py, px) + float3(0, 0, 1e-6));
n = dot(n, V) < 0 ? -n : n;
float2 ux = ddx(UV), uy = ddy(UV);
float3 ex = cross(py, n), ey = cross(n, px);
float3 gu = ex * ux.x + ey * uy.x, gv = ex * ux.y + ey * uy.y;     // directions in which u and v grow
gu = dot(gu, px) * ux.x + dot(gu, py) * uy.x < 0 ? -gu : gu;
gv = dot(gv, px) * ux.y + dot(gv, py) * uy.y < 0 ? -gv : gv;
return normalize(n - (normalize(gu + 1e-6) * hu + normalize(gv + 1e-6) * hv) * Bump);
"""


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


def decal_material():
    """Blood on a floor or wall: thin film you can see the ground through, dark pools with a wet skin, some of it dry."""
    m = fresh_material("M_GoreDecal")
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("tangent_space_normal", False)
    tob = MEL.create_material_expression(m, unreal.MaterialExpressionTextureObjectParameter, -1300, 300)
    tob.set_editor_property("parameter_name", "Mask")
    tob.set_editor_property("texture", load(TEX + "/T_Blood_Splat_0"))
    tob.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -1300, 500)
    look = MEL.create_material_expression(m, unreal.MaterialExpressionDecalColor, -1300, 600)
    wp = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -1300, 700)
    wp.set_editor_property("world_position_shader_offset", unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
    cam = MEL.create_material_expression(m, unreal.MaterialExpressionCameraVectorWS, -1300, 800)
    bump = sparam(m, "Bump", 1.1, -1300, 900)
    src = {"Tex": tob, "UV": uv, "Look": look, "WP": wp, "V": cam, "Bump": bump}

    def node(code, out, ins, y, desc):
        n = custom(m, code, out, ins, -800, y, desc)
        for k in ins:
            MEL.connect_material_expressions(src[k], "", n, k)
        return n
    col = node(STAIN_COLOR, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ["Tex", "UV", "Look", "WP"], 0, "StainColour")
    rough = node(STAIN_ROUGH, unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["Tex", "UV", "Look"], 250, "StainRoughness")
    nrm = node(STAIN_NORMAL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["Tex", "UV", "Look", "WP", "V", "Bump"], 500, "StainNormal")

    def mask(chan, y):
        c = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -500, y)
        for k in "rgba":
            c.set_editor_property(k, k in chan)
        MEL.connect_material_expressions(col, "", c, "")
        return c
    life = MEL.create_material_expression(m, unreal.MaterialExpressionDecalLifetimeOpacity, -500, 350)
    MEL.connect_material_property(mask("rgb", 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(mul(m, mask("a", 150), life, -250, 250), "", unreal.MaterialProperty.MP_OPACITY)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(sparam(m, "Specular", 0.28, -500, 450), "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.connect_material_property(nrm, "", unreal.MaterialProperty.MP_NORMAL)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    print("decal material pixel instructions:", MEL.get_statistics(m).num_pixel_shader_instructions)
    return m


BODY_BLOOD_HLSL = r"""
struct FN { float h(float3 p) { return frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453); }
  float vn(float3 p) { float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
  float fbm(float3 p) { float s = 0.0; float a = 0.5; for (int k = 0; k < 4; k++) { s += a * vn(p); p *= 2.07; a *= 0.5; } return s; }
  float wound(float3 p, float4 w) { if (w.w <= 0.0) return 0.0; float3 d = p - w.xyz; d.z = d.z > 0.0 ? d.z * 1.8 : d.z * 0.38;
    return saturate(1.0 - length(d) / w.w); } };
FN fn;
float3 q = P * 0.05 + Seed;
q.z *= 0.5;
float noise = fn.fbm(q);
float fine = fn.fbm(P * 0.21 + Seed * 3.0);
float w = max(max(max(fn.wound(P, W0), fn.wound(P, W1)), max(fn.wound(P, W2), fn.wound(P, W3))),
              max(max(fn.wound(P, W4), fn.wound(P, W5)), max(fn.wound(P, W6), fn.wound(P, W7))));
float soak = w * 1.6 + (noise - 0.47) * 0.9 + (fine - 0.47) * 0.35;
float allOver = (noise + (fine - 0.47) * 0.4) - (1.0 - Amount * 1.05);
float m = max(soak - 0.32, allOver);
float runs = fn.vn(float3(P.xy * 0.55, P.z * 0.035) + Seed * 5.0);     // streaks that ran down
float cover = saturate(m * 5.0 + (runs - 0.55) * 1.2 * saturate(m * 6.0 + 0.6));
return cover * lerp(0.45, 1.0, saturate(m * 2.4 + (fine - 0.45)));
"""


def body_blood_material():
    """Wet blood on the enemy model (drawn by a shell copy of the model, AAegisEnemyBase::BloodShell): soaks round each wound (Wound0..7, set by AAegisEnemyBase) and runs
    down; BloodAmount adds blood all over (death, glory kill)."""
    m = fresh_material("M_GoreBodyBlood")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    m.set_editor_property("used_with_skeletal_mesh", True)
    pos = MEL.create_material_expression(m, unreal.MaterialExpressionPreSkinnedPosition, -1400, 0)
    amount = sparam(m, "BloodAmount", 0.0, -1400, 100)
    seed = sparam(m, "BloodSeed", 0.0, -1400, 200)
    ins = ["P", "Amount", "Seed"] + ["W%d" % i for i in range(8)]
    c = custom(m, BODY_BLOOD_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT1, ins, -900, 200, "BodyBlood")
    vi = MEL.create_material_expression(m, unreal.MaterialExpressionVertexInterpolator, -1200, 0)   # pre-skinned position is per vertex
    MEL.connect_material_expressions(pos, "", vi, "")
    MEL.connect_material_expressions(vi, "", c, "P")
    MEL.connect_material_expressions(amount, "", c, "Amount")
    MEL.connect_material_expressions(seed, "", c, "Seed")
    for i in range(8):
        w = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -1400, 320 + i * 90)
        w.set_editor_property("parameter_name", "Wound%d" % i)
        w.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 0))
        ap = MEL.create_material_expression(m, unreal.MaterialExpressionAppendVector, -1150, 320 + i * 90)
        MEL.connect_material_expressions(w, "", ap, "A")
        MEL.connect_material_expressions(w, "A", ap, "B")
        MEL.connect_material_expressions(ap, "", c, "W%d" % i)
    bc = vparam(m, "Color", (0.026, 0.0011, 0.0008), -600, -200)
    ro = sparam(m, "Roughness", 0.24, -600, -50)
    sp = sparam(m, "Specular", 0.4, -600, 40)
    op = sparam(m, "Opacity", 0.96, -600, 330)
    o = mul(m, c, op, -400, 300)
    MEL.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.connect_material_property(o, "", unreal.MaterialProperty.MP_OPACITY)
    # A hair off the skin (the layer is a copy of the model drawn over it: no z-fighting).
    nrm = MEL.create_material_expression(m, unreal.MaterialExpressionVertexNormalWS, -600, 450)
    push = sparam(m, "Push", 0.25, -600, 540)
    MEL.connect_material_property(mul(m, nrm, push, -400, 480), "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    print("body blood pixel instructions:", MEL.get_statistics(m).num_pixel_shader_instructions)
    return m


def instance(parent, name, vectors=None, scalars=None, textures=None):
    path = MAT + "/" + name
    mi = load(path)
    if not mi:
        mi = AT.create_asset(name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        print("CREATED:", path)
    mi.set_editor_property("parent", parent)
    for k, v in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
    for k, v in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (textures or {}).items():
        MEL.set_material_instance_texture_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


REIMPORT_TEXTURES = False   # True after changing make_blood_textures.py (an import opens the content drawer over PIE)
ALL_TEXTURES = DROPS + SPLATS + SPATTERS + POOLS


def import_textures():
    tasks = []
    for name in ALL_TEXTURES:
        if load(TEX + "/" + name) and not REIMPORT_TEXTURES:
            continue
        t = unreal.AssetImportTask()
        t.filename = os.path.join(SRC, name + ".png")
        t.destination_path = TEX
        t.replace_existing = True
        t.automated = True
        t.save = False
        tasks.append(t)
    if tasks:
        AT.import_asset_tasks(tasks)
    out = {}
    for name in ALL_TEXTURES:
        tx = load(TEX + "/" + name)
        tx.set_editor_property("srgb", False)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
        tx.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
        EAL.save_loaded_asset(tx)
        out[name] = tx
    print("IMPORTED: splat textures", len(out))
    return out


def droplet_mesh():
    path = MESH + "/SM_GoreDroplet"
    if not load(path):
        EAL.duplicate_asset(PROPS + "/SM_Gore_Chunk_A", path)
        print("CREATED:", path)
    sm = load(path)
    dm = unreal.DynamicMesh()
    r = unreal.GeometryScript_Primitives.append_sphere_lat_long(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(),
                                                                50.0, 5, 8, unreal.GeometryScriptPrimitiveOriginMode.CENTER)
    dm = r[0] if isinstance(r, tuple) else r
    unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    body = sm.get_editor_property("body_setup")
    if body:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    unreal.StaticMeshEditorSubsystem and unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(sm)
    EAL.save_loaded_asset(sm)
    print("droplet tris", sm.get_num_triangles(0))
    return sm


def run():
    tex = import_textures()
    drop = droplet_material()
    mi_blood = instance(drop, "MI_GoreDroplet_Blood", {"Color": BLOOD}, {"Roughness": 0.08})
    # Meat chunks / stump caps (Blender props): wet, dark.
    meat = load("/Game/Aegis/Materials/Props/MI_Prop_Gore")
    if meat:
        MEL.set_material_instance_vector_parameter_value(meat, "BaseColor", unreal.LinearColor(MEAT[0], MEAT[1], MEAT[2], 1.0))
        MEL.set_material_instance_scalar_parameter_value(meat, "Roughness", 0.18)
        MEL.update_material_instance(meat)
        EAL.save_loaded_asset(meat)
    spark = spark_material()
    mist = mist_material()
    decal = decal_material()
    def stains(prefix, names, bump):
        return [instance(decal, "MI_%s_%d" % (prefix, i), None, {"Bump": bump}, {"Mask": tex[n]}) for i, n in enumerate(names)]
    drops = stains("Blood_Drop", DROPS, 1.0)
    blood_splats = stains("Blood_Splat", SPLATS, 1.1)
    spatters = stains("Blood_Exit", SPATTERS, 1.1)
    pools = stains("Blood_Pool", POOLS, 0.8)
    body = body_blood_material()
    mesh = droplet_mesh()

    da = load(DATA)
    if not da:
        da = AT.create_asset("DA_Gore", "/Game/Aegis/Data", unreal.AegisGoreSettings, unreal.DataAssetFactory())
        print("CREATED:", DATA)
    da.set_editor_property("droplet_mesh", mesh)
    da.set_editor_property("blood_material", mi_blood)
    da.set_editor_property("spark_material", spark)
    da.set_editor_property("mist_material", mist)
    da.set_editor_property("blood_splats", blood_splats)
    da.set_editor_property("drop_stains", drops)
    da.set_editor_property("blood_pools", pools)
    da.set_editor_property("exit_splats", spatters)
    da.set_editor_property("body_blood_overlay", body)
    da.set_editor_property("stump_cap", load(PROPS + "/SM_Gore_Stump_Cap"))
    da.set_editor_property("neck_cap", load(PROPS + "/SM_Gore_NeckCap"))
    da.set_editor_property("flesh_chunks", [load(PROPS + "/SM_Gore_Chunk_%s" % c) for c in "ABC"])
    da.set_editor_property("cyber_chunks", [load(PROPS + "/SM_Cyber_Chunk_%s" % c) for c in "AB"])
    da.set_editor_property("limb_off_sound", load("/Game/Aegis/Audio/SFX/SFX_Gore_LimbTear"))    # all gore sounds: setup_gore_sounds.py
    da.set_editor_property("head_off_sound", load("/Game/Aegis/Audio/SFX/SFX_Gore_HeadPop"))
    for k, v in TUNING.items():
        da.set_editor_property(k, v)
    EAL.save_loaded_asset(da)
    print("MODIFIED:", DATA)

    n = 0
    for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_class(unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisEnemyData"), True):
        ed = a.get_asset()
        if ed.get_editor_property("gore") == da:
            continue
        ed.set_editor_property("gore", da)
        EAL.save_loaded_asset(ed)
        n += 1
    print("enemy data with gore:", n)


run()
