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

BLOOD = (0.055, 0.0015, 0.001)    # fresh blood is near black-red except where light catches it
FLUID = (0.01, 0.09, 0.16)        # hydraulic fluid of the cybernetics: deep blue ...
FLUID_GLOW = (0.0, 0.16, 0.34)    # ... with a faint inner glow so it reads in the dark
BLOOD_DECAL = (0.028, 0.0005, 0.0004)
FLUID_DECAL = (0.02, 0.16, 0.30)
MEAT = (0.075, 0.006, 0.005)

# Droplet / burst tuning (DA_Gore; see AegisGoreSettings.h for what each does).
TUNING = {
    "droplet_size_min": 0.25, "droplet_size_max": 1.35, "stretch_per_speed": 0.0028,
    "burst_droplets": 70, "burst_speed_min": 160.0, "burst_speed_max": 720.0, "burst_cone": 30.0,
    "back_spray_share": 0.14, "spark_share": 0.3, "mist_puffs": 2, "mist_size": 11.0, "mist_life": 0.24,
    "splat_chance": 0.6, "splat_per_droplet_size": 15.0, "splat_size_min": 6.0, "splat_size_max": 44.0, "max_splats": 320,
    "stream_droplets": 4, "stream_speed": 280.0, "pool_size": 95.0,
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
    a = sparam(m, "Opacity", 0.32, -700, 420)
    o = mul(m, mul(m, pw, f, -400, 200), a, -250, 250)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(o, "", unreal.MaterialProperty.MP_OPACITY)
    finish(m)
    return m


def decal_material():
    m = fresh_material("M_GoreDecal")
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    tex = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -900, 0)
    tex.set_editor_property("parameter_name", "Mask")
    tex.set_editor_property("texture", load(TEX + "/T_Splat_0"))
    tex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    c = vparam(m, "Color", BLOOD_DECAL, -600, -250)
    # Thin film near the rim is lighter, the middle is deep and dark: colour * lerp(1.6, 1, mask^2).
    sq = mul(m, tex, tex, -650, 0, "R", "R")
    lr = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -450, -100)
    lr.set_editor_property("const_a", 1.3)
    lr.set_editor_property("const_b", 1.0)
    MEL.connect_material_expressions(sq, "", lr, "Alpha")
    bc = mul(m, c, lr, -250, -200)
    ro = sparam(m, "Roughness", 0.1, -450, 150)
    sp = sparam(m, "Specular", 0.7, -450, 250)
    life = MEL.create_material_expression(m, unreal.MaterialExpressionDecalLifetimeOpacity, -650, 350)
    op = sparam(m, "Opacity", 0.96, -650, 450)
    o = mul(m, mul(m, tex, life, -400, 350, "R", ""), op, -250, 400)
    MEL.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.connect_material_property(o, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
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


def import_textures():
    tasks = []
    for name in SPLATS + ["T_Pool"]:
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
    for name in SPLATS + ["T_Pool"]:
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
    da.set_editor_property("fluid_pool", fluid_pool)
    da.set_editor_property("stump_cap", load(PROPS + "/SM_Gore_Stump_Cap"))
    da.set_editor_property("neck_cap", load(PROPS + "/SM_Gore_NeckCap"))
    da.set_editor_property("flesh_chunks", [load(PROPS + "/SM_Gore_Chunk_%s" % c) for c in "ABC"])
    da.set_editor_property("cyber_chunks", [load(PROPS + "/SM_Cyber_Chunk_%s" % c) for c in "AB"])
    da.set_editor_property("limb_off_sound", load("/Game/Aegis/Audio/SFX/SFX_Glory_Rip"))
    da.set_editor_property("head_off_sound", load("/Game/Aegis/Audio/SFX/SFX_Glory_HeadPop"))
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
