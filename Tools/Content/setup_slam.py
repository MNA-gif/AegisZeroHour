import unreal, os, random, math
# GDD §4.2 Movement system · content for the landing shock wave and breakable props (Not in GDD where noted:
# "ground slam by height with destruction", Karahan 13.12.2026). Builds, all procedurally (no downloads):
#  - textures T_SlamCrack_M / T_SlamCrack_N / T_SlamNoise (Tools/Content/make_slam_textures.py),
#  - M_SlamCrack (deferred decal: dark cracks, shattered crater, dust halo, normal map) + MI,
#  - M_ShockDust (lit translucent, two-sided; ring = flat disc, wall = open cylinder; shape from local position,
#    noise from T_SlamNoise, fade from the actor) + dust / water MIs,
#  - SM_ShockRing, SM_ShockWall, SM_SlamDebris_A..C (concrete bits cut from a box),
#  - M_BreakProp (procedural wood / concrete / painted metal in the prop's local space, so the pieces match the whole)
#    + MIs, breakable meshes SM_Break_Crate / Barrier / Cabinet and their Voronoi pieces (plane cuts, inner faces get
#    the "inner" material), convex collision per piece,
#  - SFX from Tools/Content/make_slam_sfx.py, DA_SlamFX (on DA_FeelTuning), DA_Break_Crate / Barrier / Cabinet,
#  - the slam test area on L_Test_Movement (props tagged SlamTest + a water pad tagged Water).
# Safe to run again (PIE stopped; the level is saved).

AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
G = unreal.GeometryScript_Primitives
MAT = "/Game/Aegis/Materials/Slam"
TEX = "/Game/Aegis/Textures/Slam"
MESH = "/Game/Aegis/Meshes/Slam"
DATA = "/Game/Aegis/Data"
SFX = "/Game/Aegis/Audio/SFX"
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC_TEX = os.path.join(ROOT, "Tools", "Content", "Textures")
SRC_SFX = os.path.join(ROOT, "Tools", "Content", "Audio")
REIMPORT = False         # True after changing the generator scripts (an import opens the content drawer over PIE)
SLAM_AREA = unreal.Vector(-600, -2300, 0)
SOUNDS = ["SFX_Slam_Hydraulic", "SFX_Land_Metal", "SFX_Break_Wood", "SFX_Break_Concrete", "SFX_Break_Metal"]


def load(path):
    try:
        return unreal.load_asset(path)
    except Exception:
        return None


# ------------------------------------------------------------------ import

def import_files(names, src, ext, dest):
    tasks = []
    for name in names:
        if load(dest + "/" + name) and not REIMPORT:
            continue
        t = unreal.AssetImportTask()
        t.filename = os.path.join(src, name + ext)
        t.destination_path = dest
        t.replace_existing = True
        t.automated = True
        t.save = False
        tasks.append(t)
    if tasks:
        AT.import_asset_tasks(tasks)
    return {n: load(dest + "/" + n) for n in names}


def textures():
    tex = import_files(["T_SlamCrack_M", "T_SlamCrack_N", "T_SlamNoise"], SRC_TEX, ".png", TEX)
    for name, t in tex.items():
        if name.endswith("_N"):
            t.set_editor_property("srgb", False)
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        else:
            t.set_editor_property("srgb", False)
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
        EAL.save_loaded_asset(t)
    return tex


def sounds():
    snd = import_files(SOUNDS, SRC_SFX, ".wav", SFX)
    sc = load("/Game/Aegis/Audio/Mix/SC_Player")
    for name, s in snd.items():
        if sc:
            s.set_editor_property("sound_class_object", sc)
        EAL.save_loaded_asset(s)
    return snd


# ------------------------------------------------------------------ material helpers

def fresh_material(name):
    path = MAT + "/" + name
    m = load(path)
    if m:
        MEL.delete_all_material_expressions(m)
        return m
    m = AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
    print("CREATED:", path)
    return m


def node(m, cls, x, y, **props):
    n = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def vparam(m, name, val, x, y):
    return node(m, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=unreal.LinearColor(val[0], val[1], val[2], 1.0))


def sparam(m, name, val, x, y):
    return node(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=val)


def tparam(m, name, tex, x, y, sampler):
    return node(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y, parameter_name=name, texture=tex, sampler_type=sampler)


def custom(m, x, y, code, inputs, out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1):
    c = node(m, unreal.MaterialExpressionCustom, x, y, code=code, output_type=out_type)
    ins = []
    for n, _ in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    for i, (_, src) in enumerate(inputs):
        expr, out = src if isinstance(src, tuple) else (src, "")
        MEL.connect_material_expressions(expr, out, c, inputs[i][0])
    return c


def link(a, b, pin, a_out=""):
    MEL.connect_material_expressions(a, a_out, b, pin)


def to_prop(m, expr, prop, out=""):
    MEL.connect_material_property(expr, out, prop)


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


def save_material(m):
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)


# ------------------------------------------------------------------ materials

def crack_material(tex):
    m = fresh_material("M_SlamCrack")
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mask = tparam(m, "Mask", tex["T_SlamCrack_M"], -1100, 0, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    nrm = tparam(m, "Normal", tex["T_SlamCrack_N"], -1100, 400, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    dust = vparam(m, "DustColor", (0.15, 0.14, 0.12), -800, -350)
    crater = vparam(m, "CraterColor", (0.07, 0.064, 0.058), -800, -250)
    crack = vparam(m, "CrackColor", (0.012, 0.011, 0.01), -800, -150)
    life = node(m, unreal.MaterialExpressionDecalLifetimeOpacity, -800, 250)
    op = sparam(m, "Opacity", 1.0, -800, 330)
    col = custom(m, -500, -200, "float3 c = lerp(Dust, Crater, saturate(M.g * 1.2)); return lerp(c, Crack, saturate(M.r * 1.3));",
                 [("M", mask), ("Dust", dust), ("Crater", crater), ("Crack", crack)], unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    opa = custom(m, -500, 150, "return saturate(saturate(M.r * 1.8 + M.g * 0.95 + M.b * 0.35) * Life * Op);",
                 [("M", mask), ("Life", life), ("Op", op)])
    rough = sparam(m, "Roughness", 0.92, -500, 300)
    to_prop(m, col, unreal.MaterialProperty.MP_BASE_COLOR)
    to_prop(m, opa, unreal.MaterialProperty.MP_OPACITY)
    to_prop(m, rough, unreal.MaterialProperty.MP_ROUGHNESS)
    to_prop(m, nrm, unreal.MaterialProperty.MP_NORMAL)
    save_material(m)
    return instance(m, "MI_SlamCrack")


def dust_material(tex):
    m = fresh_material("M_ShockDust")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    lp = node(m, unreal.MaterialExpressionLocalPosition, -1400, -100)
    wp = node(m, unreal.MaterialExpressionWorldPosition, -1400, 50)
    tm = node(m, unreal.MaterialExpressionTime, -1400, 180)
    wall = sparam(m, "IsWall", 0.0, -1400, 280)
    uv = custom(m, -1150, 50,
                "return Wall > 0.5 ? float2((W.x + W.y) * 0.0035, W.z * 0.006 - T * 0.12) : W.xy * 0.0032 + float2(T * 0.02, T * 0.013);",
                [("W", wp), ("T", tm), ("Wall", wall)], unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    nz = node(m, unreal.MaterialExpressionTextureSample, -900, 50, texture=tex["T_SlamNoise"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(uv, nz, "UVs")
    fade = sparam(m, "Fade", 1.0, -900, 250)
    prog = sparam(m, "Progress", 0.0, -900, 330)
    opac = sparam(m, "Opacity", 0.55, -900, 410)
    code = """
float n = N;
float o;
if (Wall > 0.5) {
  float h = saturate(L.z / 100.0);
  o = pow(1.0 - h, 1.7) * smoothstep(0.0, 0.07, h) * saturate(n * 1.7 - 0.2);
} else {
  float r = length(L.xy) / 100.0;
  float front = smoothstep(0.5, 0.92, r) * (1.0 - smoothstep(0.92, 1.0, r));
  float fill = 0.22 * (1.0 - r) * (1.0 - P);
  o = (front + fill) * saturate(n * 1.6 - 0.12);
}
return saturate(o * F * Op);
"""
    o = custom(m, -600, 150, code, [("L", lp), ("N", (nz, "R")), ("F", fade), ("P", prog), ("Op", opac), ("Wall", wall)])
    df = node(m, unreal.MaterialExpressionDepthFade, -350, 250)
    link(o, df, "Opacity")
    link(sparam(m, "DepthFade", 25.0, -600, 450), df, "FadeDistance")
    col = vparam(m, "Color", (0.36, 0.33, 0.29), -600, -150)
    shade = custom(m, -350, -100, "return C * (0.7 + 0.6 * n);", [("C", col), ("n", (nz, "R"))], unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    to_prop(m, shade, unreal.MaterialProperty.MP_BASE_COLOR)
    to_prop(m, df, unreal.MaterialProperty.MP_OPACITY)
    to_prop(m, sparam(m, "Roughness", 1.0, -350, 400), unreal.MaterialProperty.MP_ROUGHNESS)
    save_material(m)
    return {
        "dust_ring": instance(m, "MI_ShockDust_Ring", {"Color": (0.3, 0.27, 0.23)}, {"IsWall": 0.0, "Opacity": 1.0, "DepthFade": 0.5}),
        "dust_wall": instance(m, "MI_ShockDust_Wall", {"Color": (0.27, 0.245, 0.21)}, {"IsWall": 1.0, "Opacity": 0.85}),
        "water_ring": instance(m, "MI_ShockWater_Ring", {"Color": (0.62, 0.70, 0.74)}, {"IsWall": 0.0, "Opacity": 0.85, "DepthFade": 0.5}),
        "water_wall": instance(m, "MI_ShockWater_Wall", {"Color": (0.70, 0.78, 0.82)}, {"IsWall": 1.0, "Opacity": 0.6}),
    }


def prop_material(tex):
    """Procedural surface in the prop's local space (pieces share the pivot, so a piece shows the same grain)."""
    m = fresh_material("M_BreakProp")
    lp = node(m, unreal.MaterialExpressionLocalPosition, -1600, -100)
    nws = node(m, unreal.MaterialExpressionVertexNormalWS, -1600, 50)
    tr = node(m, unreal.MaterialExpressionTransform, -1400, 50)
    tr.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    tr.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    link(nws, tr, "")
    grain = vparam(m, "GrainScale", (0.6, 5.0, 0.0), -1400, 200)
    uv = custom(m, -1150, 0,
                "float3 a = abs(Nl); float2 p = a.z > max(a.x, a.y) ? L.xy : (a.x > a.y ? L.yz : L.xz); return p / 100.0 * G.xy;",
                [("L", lp), ("Nl", tr), ("G", grain)], unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    detail = sparam(m, "DetailScale", 3.0, -1400, 320)
    uv2 = custom(m, -1150, 150,
                 "float3 a = abs(Nl); float2 p = a.z > max(a.x, a.y) ? L.xy : (a.x > a.y ? L.yz : L.xz); return p / 100.0 * D + 0.37;",
                 [("L", lp), ("Nl", tr), ("D", detail)], unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    n1 = node(m, unreal.MaterialExpressionTextureSample, -900, 0, texture=tex["T_SlamNoise"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    n2 = node(m, unreal.MaterialExpressionTextureSample, -900, 200, texture=tex["T_SlamNoise"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(uv, n1, "UVs")
    link(uv2, n2, "UVs")
    ca = vparam(m, "ColorA", (0.3, 0.17, 0.08), -900, -300)
    cb = vparam(m, "ColorB", (0.16, 0.085, 0.04), -900, -200)
    planks = sparam(m, "PlankFreq", 0.0, -900, 380)
    code = """
float3 a = abs(Nl);
float2 p = a.z > max(a.x, a.y) ? L.xy : (a.x > a.y ? L.yz : L.xz);
float g = saturate(n1 * 0.75 + n2 * 0.5 - 0.1);
float3 c = lerp(B, A, g);
if (PF > 0.0) {
  float f = frac(p.y * PF);
  float gap = smoothstep(0.0, 0.035, f) * smoothstep(1.0, 0.965, f);
  c *= lerp(0.35, 1.0, gap);
}
return c;
"""
    col = custom(m, -550, -150, code, [("L", lp), ("Nl", tr), ("n1", (n1, "R")), ("n2", (n2, "R")), ("A", ca), ("B", cb), ("PF", planks)],
                 unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    m.set_editor_property("used_with_instanced_static_meshes", True)   # debris bits are instances
    rough = sparam(m, "Roughness", 0.8, -550, 150)
    rvar = custom(m, -350, 150, "return saturate(R + (n2 - 0.5) * 0.25);", [("R", rough), ("n2", (n2, "R"))])
    to_prop(m, col, unreal.MaterialProperty.MP_BASE_COLOR)
    to_prop(m, rvar, unreal.MaterialProperty.MP_ROUGHNESS)
    to_prop(m, sparam(m, "Metallic", 0.0, -350, 300), unreal.MaterialProperty.MP_METALLIC)
    save_material(m)
    return {
        "wood": instance(m, "MI_Break_Wood", {"ColorA": (0.34, 0.2, 0.095), "ColorB": (0.17, 0.09, 0.04), "GrainScale": (0.6, 6.0, 0)},
                         {"PlankFreq": 0.065, "Roughness": 0.78}),
        "wood_in": instance(m, "MI_Break_WoodInner", {"ColorA": (0.62, 0.44, 0.24), "ColorB": (0.44, 0.29, 0.14), "GrainScale": (0.5, 8.0, 0)},
                            {"PlankFreq": 0.0, "Roughness": 0.9}),
        "concrete": instance(m, "MI_Break_Concrete", {"ColorA": (0.3, 0.29, 0.27), "ColorB": (0.17, 0.165, 0.155), "GrainScale": (5.0, 5.0, 0)},
                             {"PlankFreq": 0.0, "Roughness": 0.93, "DetailScale": 16.0}),
        "concrete_in": instance(m, "MI_Break_ConcreteInner", {"ColorA": (0.42, 0.4, 0.37), "ColorB": (0.24, 0.23, 0.21), "GrainScale": (8.0, 8.0, 0)},
                                {"PlankFreq": 0.0, "Roughness": 0.97, "DetailScale": 22.0}),
        "metal": instance(m, "MI_Break_Metal", {"ColorA": (0.15, 0.18, 0.115), "ColorB": (0.09, 0.11, 0.07), "GrainScale": (2.0, 2.0, 0)},
                          {"PlankFreq": 0.0, "Roughness": 0.5, "Metallic": 0.55, "DetailScale": 6.0}),
        "metal_in": instance(m, "MI_Break_MetalInner", {"ColorA": (0.6, 0.6, 0.62), "ColorB": (0.42, 0.42, 0.44), "GrainScale": (1.0, 12.0, 0)},
                             {"PlankFreq": 0.0, "Roughness": 0.32, "Metallic": 1.0, "DetailScale": 10.0}),
    }


# ------------------------------------------------------------------ meshes

def split_normals(dm):
    so = unreal.GeometryScriptSplitNormalsOptions()
    so.set_editor_property("split_by_opening_angle", True)
    so.set_editor_property("opening_angle_deg", 35.0)
    return unreal.GeometryScript_Normals.compute_split_normals(dm, so, unreal.GeometryScriptCalculateNormalsOptions())


def write_mesh(dm, path, materials, slot_names, collision=None):
    sm = load(path)
    if not sm:
        opts = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.set_editor_property("enable_nanite", False)
        opts.set_editor_property("enable_collision", False)
        r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
        sm = r[0] if isinstance(r, tuple) else r
        print("CREATED:", path)
    co = unreal.GeometryScriptCopyMeshToAssetOptions()
    co.set_editor_property("replace_materials", True)
    co.set_editor_property("new_materials", materials)
    co.set_editor_property("new_material_slot_names", slot_names)
    co.set_editor_property("enable_recompute_normals", False)
    co.set_editor_property("enable_recompute_tangents", True)
    unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, co, unreal.GeometryScriptMeshWriteLOD())
    if collision:
        c = unreal.GeometryScriptCollisionFromMeshOptions()
        c.set_editor_property("method", collision)
        c.set_editor_property("max_convex_hulls_per_mesh", 1)
        unreal.GeometryScript_Collision.set_static_mesh_collision_from_mesh(dm, sm, c)
    else:
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(sm)
    EAL.save_loaded_asset(sm)
    return sm


def fx_meshes(mats):
    po = unreal.GeometryScriptPrimitiveOptions()
    dm = G.append_disc(unreal.DynamicMesh(), po, unreal.Transform(), 100.0, 72, 6, 0.0, 360.0, 0.0)
    ring = write_mesh(dm, MESH + "/SM_ShockRing", [mats["dust_ring"]], ["Dust"])
    dm = G.append_cylinder(unreal.DynamicMesh(), po, unreal.Transform(), 100.0, 100.0, 64, 6, False, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    wall = write_mesh(dm, MESH + "/SM_ShockWall", [mats["dust_wall"]], ["Dust"])
    return ring, wall


def chunk(dm, rnd, cuts, reach):
    """Cuts random slices off a mesh: an angular chunk."""
    o = unreal.GeometryScriptMeshPlaneCutOptions()
    o.set_editor_property("fill_holes", True)
    o.set_editor_property("hole_fill_material_id", 0)
    for _ in range(cuts):
        nrm = unreal.Vector(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))
        nrm.normalize()
        rot = unreal.MathLibrary.make_rot_from_z(nrm)
        dm = unreal.GeometryScript_MeshBooleans.apply_mesh_plane_cut(dm, unreal.Transform(nrm * rnd.uniform(*reach), rot, unreal.Vector(1, 1, 1)), o)
    return dm


def debris_meshes(mat):
    out = []
    rnd = random.Random(42)
    for i, size in enumerate(((12, 10, 8), (9, 9, 7), (14, 8, 6))):
        dm = G.append_box(unreal.DynamicMesh(), unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), size[0], size[1], size[2], 0, 0, 0,
                          unreal.GeometryScriptPrimitiveOriginMode.CENTER)
        dm = split_normals(chunk(dm, rnd, 6, (1.5, 3.5)))
        out.append(write_mesh(dm, MESH + "/SM_SlamDebris_%s" % "ABC"[i], [mat], ["Concrete"]))
    return out


# Breakable props: builders for the intact shape (material id 0 = outer surface) and Voronoi fracture.

def crate_mesh():
    po = unreal.GeometryScriptPrimitiveOptions()
    dm = G.append_box(unreal.DynamicMesh(), po, unreal.Transform(unreal.Vector(0, 0, 1)), 96, 96, 96, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    # Edge boards (8 cm) around the faces: they stand out 2 cm and make it read as a crate.
    t = 8.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            dm = G.append_box(dm, po, unreal.Transform(unreal.Vector(sx * (50 - t / 2), sy * (50 - t / 2), 0)), t, t, 100, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    for z in (0, 100 - t):
        for s in (-1, 1):
            dm = G.append_box(dm, po, unreal.Transform(unreal.Vector(0, s * (50 - t / 2), z)), 100, t, t, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
            dm = G.append_box(dm, po, unreal.Transform(unreal.Vector(s * (50 - t / 2), 0, z)), t, 100, t, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    # Diagonal brace on two sides.
    for s in (-1, 1):
        rot = unreal.Rotator(45.0, 0.0, 0.0)  # roll 45: brace across the Y face
        dm = G.append_box(dm, po, unreal.Transform(unreal.Vector(s * 49.5, 0, 50), rot, unreal.Vector(1, 1, 1)), 3, 120, 9, 0, 0, 0,
                          unreal.GeometryScriptPrimitiveOriginMode.CENTER)
    return dm


def barrier_mesh():
    profile = [unreal.Vector2D(x, y) for x, y in ((-30, 0), (30, 0), (30, 8), (22, 25), (9, 81), (-9, 81), (-22, 25), (-30, 8))]
    rot = unreal.MathLibrary.make_rot_from_xz(unreal.Vector(0, 1, 0), unreal.Vector(1, 0, 0))
    return G.append_simple_extrude_polygon(unreal.DynamicMesh(), unreal.GeometryScriptPrimitiveOptions(),
                                           unreal.Transform(unreal.Vector(-100, 0, 0), rot, unreal.Vector(1, 1, 1)), profile, 200.0, 0, True,
                                           unreal.GeometryScriptPrimitiveOriginMode.BASE)


def cabinet_mesh():
    po = unreal.GeometryScriptPrimitiveOptions()
    dm = G.append_box(unreal.DynamicMesh(), po, unreal.Transform(), 45, 70, 190, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    # Door seam + handle + top lip.
    dm = G.append_box(dm, po, unreal.Transform(unreal.Vector(23, 0, 10)), 1.5, 1.0, 170, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    dm = G.append_box(dm, po, unreal.Transform(unreal.Vector(24, 6, 95)), 3, 2, 18, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    dm = G.append_box(dm, po, unreal.Transform(unreal.Vector(0, 0, 188)), 47, 72, 3, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    for z in (40, 80, 120, 160):   # vent slots
        dm = G.append_box(dm, po, unreal.Transform(unreal.Vector(23, -20, z)), 1.2, 18, 2, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    return dm


def fracture(builder, seeds):
    """Voronoi cells by plane cuts: cell i keeps the side of every bisector plane that faces seed i."""
    o = unreal.GeometryScriptMeshPlaneCutOptions()
    o.set_editor_property("fill_holes", True)
    o.set_editor_property("hole_fill_material_id", 1)
    pieces = []
    for i, si in enumerate(seeds):
        dm = builder()
        for j, sj in enumerate(seeds):
            if i == j:
                continue
            nrm = sj - si
            nrm.normalize()
            mid = (si + sj) * 0.5
            dm = unreal.GeometryScript_MeshBooleans.apply_mesh_plane_cut(dm, unreal.Transform(mid, unreal.MathLibrary.make_rot_from_z(nrm), unreal.Vector(1, 1, 1)), o)
        box = unreal.GeometryScript_MeshQueries.get_mesh_bounding_box(dm)
        if box.is_valid and min(box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z) > 1.0:
            pieces.append(split_normals(dm))
    return pieces


def seeds_in(box_min, box_max, count, rnd):
    return [unreal.Vector(rnd.uniform(box_min[0], box_max[0]), rnd.uniform(box_min[1], box_max[1]), rnd.uniform(box_min[2], box_max[2])) for _ in range(count)]


def breakable(name, builder, outer, inner, seeds, hull):
    intact = write_mesh(split_normals(builder()), MESH + "/SM_Break_%s" % name, [outer, inner], ["Outer", "Inner"], hull)
    pieces = []
    for k, dm in enumerate(fracture(builder, seeds)):
        pieces.append(write_mesh(dm, MESH + "/SM_Break_%s_Piece_%02d" % (name, k), [outer, inner], ["Outer", "Inner"],
                                 unreal.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS))
    print("breakable", name, "pieces", len(pieces))
    return intact, pieces


def data_asset(name, cls, values):
    path = DATA + "/" + name
    da = load(path)
    if not da:
        f = unreal.DataAssetFactory()
        f.set_editor_property("data_asset_class", cls)
        da = AT.create_asset(name, DATA, cls, f)
        print("CREATED:", path)
    for k, v in values.items():
        da.set_editor_property(k, v)
    EAL.save_loaded_asset(da)
    return da


# ------------------------------------------------------------------ level

def place_test_area(crate, barrier, cabinet):
    """Slam test area on L_Test_Movement: crates at 250 cm, barriers at 200 cm, a cabinet at 250 cm and a water pad."""
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not w.get_path_name().startswith("/Game/Aegis/Levels/Test/L_Test_Movement"):
        les.load_level("/Game/Aegis/Levels/Test/L_Test_Movement")
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.actor_has_tag("SlamTest"):
            eas.destroy_actor(a)
    c = SLAM_AREA
    layout = [("Crate", crate, a, 250.0) for a in (20, 110, 200, 290)] + [("Barrier", barrier, a, 200.0) for a in (65, 245)] + [("Cabinet", cabinet, 155, 250.0)]
    for i, (kind, da, ang, r) in enumerate(layout):
        p = c + unreal.Vector(math.cos(math.radians(ang)) * r, math.sin(math.radians(ang)) * r, 0)
        yaw = ang + 90 if kind == "Barrier" else ang + 180
        a = eas.spawn_actor_from_class(unreal.AegisBreakableProp, p, unreal.Rotator(0, 0, yaw))
        a.set_editor_property("data", da)
        a.set_actor_label("SlamTest_%s_%d" % (kind, i))
        a.tags = ["SlamTest", "Breakable"]
        a.get_editor_property("mesh").set_static_mesh(da.get_editor_property("intact_mesh"))
    pad = eas.spawn_actor_from_class(unreal.StaticMeshActor, c + unreal.Vector(0, 900, 0), unreal.Rotator(0, 0, 0))
    pad.static_mesh_component.set_static_mesh(load("/Engine/BasicShapes/Plane"))
    pad.set_actor_scale3d(unreal.Vector(4, 4, 1))
    pad.set_actor_location(c + unreal.Vector(0, 900, 0.5), False, False)
    pad.static_mesh_component.set_material(0, load(MAT + "/MI_ShockWater_PadLook") or load("/Game/Aegis/Materials/Gore/MI_GoreDroplet_Fluid"))
    pad.set_actor_label("SlamTest_WaterPad")
    pad.tags = ["SlamTest", "Water"]
    les.save_current_level()
    print("placed slam test area:", len(layout), "props + water pad")


def run():
    tex = textures()
    snd = sounds()
    crack = crack_material(tex)
    dust = dust_material(tex)
    props = prop_material(tex)
    ring, wall = fx_meshes(dust)
    debris_mat = props["concrete_in"]
    debris = debris_meshes(debris_mat)
    water_drop = instance(load("/Game/Aegis/Materials/Gore/M_GoreDroplet"), "MI_Slam_WaterDrop", {"Color": (0.5, 0.58, 0.62), "Glow": (0, 0, 0)}, {"Roughness": 0.04})
    pad_look = instance(load("/Game/Aegis/Materials/Gore/M_GoreDroplet"), "MI_ShockWater_PadLook", {"Color": (0.02, 0.06, 0.08), "Glow": (0, 0, 0)}, {"Roughness": 0.03})

    rnd = random.Random(1307)
    hull = unreal.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS
    crate, crate_pieces = breakable("Crate", crate_mesh, props["wood"], props["wood_in"], seeds_in((-45, -45, 5), (45, 45, 95), 10, rnd), hull)
    barrier, barrier_pieces = breakable("Barrier", barrier_mesh, props["concrete"], props["concrete_in"], seeds_in((-95, -25, 2), (95, 25, 78), 12, rnd), hull)
    cabinet, cabinet_pieces = breakable("Cabinet", cabinet_mesh, props["metal"], props["metal_in"], seeds_in((-20, -33, 5), (20, 33, 185), 9, rnd), hull)

    fx = data_asset("DA_SlamFX", unreal.AegisSlamFXSettings, {
        "ring_mesh": ring, "wall_mesh": wall, "wall_height_min": 100.0, "wall_height_max": 280.0,
        "dust_ring_material": dust["dust_ring"], "dust_wall_material": dust["dust_wall"],
        "water_ring_material": dust["water_ring"], "water_wall_material": dust["water_wall"],
        "debris_meshes": debris, "debris_material": debris_mat,
        "water_drop_mesh": load("/Game/Aegis/Meshes/Gore/SM_GoreDroplet"), "water_drop_material": water_drop,
        "crack_decal": crack, "shock_sound": snd["SFX_Slam_Hydraulic"],
    })
    feel = load(DATA + "/DA_FeelTuning")
    feel.set_editor_property("slam_fx_settings", fx)
    feel.set_editor_property("land_sound", snd["SFX_Land_Metal"])
    EAL.save_loaded_asset(feel)
    print("MODIFIED: DA_FeelTuning (slam fx, metal landing)")

    concrete_fx = load("/Game/Effects/Particles/Impacts/NS_ImpactConcrete")
    da_crate = data_asset("DA_Break_Crate", unreal.AegisBreakableData, {
        "intact_mesh": crate, "pieces": crate_pieces, "health": 40.0, "shockwave_damage_scale": 3.0, "bullet_damage_scale": 1.0,
        "piece_speed": 380.0, "piece_up_speed": 280.0, "piece_spin": 420.0, "break_sound": snd["SFX_Break_Wood"],
        "break_fx": concrete_fx, "hit_fx": concrete_fx})
    da_barrier = data_asset("DA_Break_Barrier", unreal.AegisBreakableData, {
        "intact_mesh": barrier, "pieces": barrier_pieces, "health": 180.0, "shockwave_damage_scale": 3.0, "bullet_damage_scale": 0.15,
        "piece_speed": 300.0, "piece_up_speed": 240.0, "piece_spin": 260.0, "break_sound": snd["SFX_Break_Concrete"],
        "break_fx": concrete_fx, "hit_fx": concrete_fx})
    da_cabinet = data_asset("DA_Break_Cabinet", unreal.AegisBreakableData, {
        "intact_mesh": cabinet, "pieces": cabinet_pieces, "health": 140.0, "shockwave_damage_scale": 3.0, "bullet_damage_scale": 0.5,
        "piece_speed": 340.0, "piece_up_speed": 260.0, "piece_spin": 380.0, "break_sound": snd["SFX_Break_Metal"],
        "break_fx": concrete_fx, "hit_fx": concrete_fx})
    place_test_area(da_crate, da_barrier, da_cabinet)


run()
