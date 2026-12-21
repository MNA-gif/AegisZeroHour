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
SPLATS = ["T_Splat_%d" % i for i in range(6)]
SPATTERS = ["T_Spatter_%d" % i for i in range(4)]

BLOOD = (0.055, 0.0015, 0.001)    # fresh blood is near black-red except where light catches it
FLUID = (0.01, 0.09, 0.16)        # hydraulic fluid of the cybernetics: deep blue ...
FLUID_GLOW = (0.0, 0.16, 0.34)    # ... with a faint inner glow so it reads in the dark
BLOOD_DECAL = (0.028, 0.0005, 0.0004)
FLUID_DECAL = (0.02, 0.16, 0.30)
MEAT = (0.075, 0.006, 0.005)

# Droplet / burst tuning (DA_Gore; see AegisGoreSettings.h for what each does).
TUNING = {
    "max_droplets": 2600,
    "droplet_size_min": 0.35, "droplet_size_max": 2.4, "stretch_per_speed": 0.0032,
    "burst_droplets": 95, "burst_speed_min": 180.0, "burst_speed_max": 880.0, "burst_cone": 34.0,
    "back_spray_share": 0.22, "spark_share": 0.3, "mist_puffs": 5, "mist_size": 30.0, "mist_life": 0.42,
    "splat_chance": 0.9, "splat_per_droplet_size": 19.0, "splat_size_min": 9.0, "splat_size_max": 75.0, "max_splats": 420,
    "stream_droplets": 6, "stream_speed": 320.0, "pool_size": 150.0, "pool_grow_time": 4.0,
    "hit_burst_strength": 0.75, "min_hit_burst_strength": 0.6, "weak_point_burst_scale": 2.5, "corpse_burst_scale": 0.7,
    "exit_splatter_range": 400.0, "exit_splatter_size": 95.0, "exit_splatter_size_max": 170.0, "exit_splatter_chance": 0.85,
    "exit_splatter_cone": 16.0, "exit_splatter_rays": 2,
    "body_blood_per_hit": 0.08, "body_blood_on_death": 0.35, "body_blood_on_glory_kill": 0.6, "body_blood_max": 0.9,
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
    c = vparam(m, "Color", (0.09, 0.012, 0.01), -700, -150)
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


WET_DECAL_HLSL = r"""
float2 o = float2(Texel, 0);
float h  = Texture2DSample(Tex, TexSampler, UV).r;
float hx = Texture2DSample(Tex, TexSampler, UV + o.xy).r;
float hy = Texture2DSample(Tex, TexSampler, UV + o.yx).r;
float hx2 = Texture2DSample(Tex, TexSampler, UV - o.xy).r;
float hy2 = Texture2DSample(Tex, TexSampler, UV - o.yx).r;
float3 n = normalize(float3((hx2 - hx) * Bump, (hy2 - hy) * Bump, 1.0));
return n;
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
    """Wet blood decal: the mask is the liquid's thickness. Thick = near black and glossy; the thin rim is a redder film;
    the slope of the mask makes a normal (meniscus bump) so light catches the edges like a real puddle, not paint."""
    m = fresh_material("M_GoreDecal")
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    tob = MEL.create_material_expression(m, unreal.MaterialExpressionTextureObjectParameter, -1300, 300)
    tob.set_editor_property("parameter_name", "Mask")
    tob.set_editor_property("texture", load(TEX + "/T_Splat_0"))
    tob.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    uv = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -1300, 500)
    tex = custom(m, "return Texture2DSample(Tex, TexSampler, UV).r;", unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["Tex", "UV"], -1000, 0, "Height")
    MEL.connect_material_expressions(tob, "", tex, "Tex")
    MEL.connect_material_expressions(uv, "", tex, "UV")
    texel = sparam(m, "Texel", 1.0 / 256.0, -1300, 600)
    bump = sparam(m, "Bump", 7.0, -1300, 700)
    nrm = custom(m, WET_DECAL_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["Tex", "UV", "Texel", "Bump"], -800, 500, "WetNormal")
    MEL.connect_material_expressions(tob, "", nrm, "Tex")
    MEL.connect_material_expressions(uv, "", nrm, "UV")
    MEL.connect_material_expressions(texel, "", nrm, "Texel")
    MEL.connect_material_expressions(bump, "", nrm, "Bump")
    # Colour: rim (thin film) -> core (thick) by smoothstep(0.1, 0.75, h).
    core = vparam(m, "Color", BLOOD_DECAL, -700, -350)
    rim = vparam(m, "RimColor", (0.16, 0.006, 0.004), -700, -250)
    ss = MEL.create_material_expression(m, unreal.MaterialExpressionSmoothStep, -700, -100)
    ss.set_editor_property("const_min", 0.1)
    ss.set_editor_property("const_max", 0.75)
    MEL.connect_material_expressions(tex, "", ss, "Value")
    lc = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -450, -250)
    MEL.connect_material_expressions(rim, "", lc, "A")
    MEL.connect_material_expressions(core, "", lc, "B")
    MEL.connect_material_expressions(ss, "", lc, "Alpha")
    # Roughness: the thin rim dries first (rougher), the thick core stays glossy.
    ro = sparam(m, "Roughness", 0.06, -700, 150)
    lr = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -450, 150)
    lr.set_editor_property("const_a", 0.38)
    MEL.connect_material_expressions(ro, "", lr, "B")
    MEL.connect_material_expressions(ss, "", lr, "Alpha")
    sp = sparam(m, "Specular", 0.8, -450, 250)
    # Opacity: crisp liquid edge (not a soft spray-paint fade) x lifetime fade.
    edge = MEL.create_material_expression(m, unreal.MaterialExpressionSmoothStep, -700, 350)
    edge.set_editor_property("const_min", 0.03)
    edge.set_editor_property("const_max", 0.12)
    MEL.connect_material_expressions(tex, "", edge, "Value")
    life = MEL.create_material_expression(m, unreal.MaterialExpressionDecalLifetimeOpacity, -700, 450)
    op = sparam(m, "Opacity", 0.98, -700, 550)
    o = mul(m, mul(m, edge, life, -450, 400), op, -250, 450)
    MEL.connect_material_property(lc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(lr, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.connect_material_property(nrm, "", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(o, "", unreal.MaterialProperty.MP_OPACITY)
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
float m = saturate(max(soak - 0.32, allOver) * 9.0);
return m;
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
    bc = vparam(m, "Color", (0.045, 0.0012, 0.0008), -600, -200)
    ro = sparam(m, "Roughness", 0.12, -600, -50)
    sp = sparam(m, "Specular", 0.8, -600, 40)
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


REIMPORT_TEXTURES = False   # True after changing make_splat_textures.py (an import opens the content drawer over PIE)
ALL_TEXTURES = SPLATS + SPATTERS + ["T_Pool"]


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
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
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
    mi_fluid = instance(drop, "MI_GoreDroplet_Fluid", {"Color": FLUID, "Glow": FLUID_GLOW}, {"Roughness": 0.1})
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
    blood_splats = [instance(decal, "MI_Splat_Blood_%d" % i, {"Color": BLOOD_DECAL}, None, {"Mask": tex[n]}) for i, n in enumerate(SPLATS)]
    fluid_splats = [instance(decal, "MI_Splat_Fluid_%d" % i, {"Color": FLUID_DECAL}, {"Roughness": 0.18}, {"Mask": tex[n]}) for i, n in enumerate(SPLATS)]
    spatters = [instance(decal, "MI_Spatter_Blood_%d" % i, {"Color": BLOOD_DECAL}, {"Texel": 1.0 / 512.0, "Bump": 9.0}, {"Mask": tex[n]})
                for i, n in enumerate(SPATTERS)]
    body = body_blood_material()
    blood_pool = instance(decal, "MI_Pool_Blood", {"Color": BLOOD_DECAL}, {"Roughness": 0.14}, {"Mask": tex["T_Pool"]})
    fluid_pool = instance(decal, "MI_Pool_Fluid", {"Color": FLUID_DECAL}, {"Roughness": 0.12}, {"Mask": tex["T_Pool"]})
    mesh = droplet_mesh()

    da = load(DATA)
    if not da:
        da = AT.create_asset("DA_Gore", "/Game/Aegis/Data", unreal.AegisGoreSettings, unreal.DataAssetFactory())
        print("CREATED:", DATA)
    da.set_editor_property("droplet_mesh", mesh)
    da.set_editor_property("blood_material", mi_blood)
    da.set_editor_property("fluid_material", mi_fluid)
    da.set_editor_property("spark_material", spark)
    da.set_editor_property("mist_material", mist)
    da.set_editor_property("blood_splats", blood_splats)
    da.set_editor_property("fluid_splats", fluid_splats)
    da.set_editor_property("blood_pool", blood_pool)
    da.set_editor_property("exit_splats", spatters)
    da.set_editor_property("body_blood_overlay", body)
    da.set_editor_property("fluid_pool", fluid_pool)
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
        ed.set_editor_property("gore", da)
        EAL.save_loaded_asset(ed)
        n += 1
    print("enemy data with gore:", n)


run()
