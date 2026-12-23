"""GDD §21.10 (Karahan 23.12.2026) - SERAPHIM: the knight (Tools/Content/Models/Seraphim/*.py -> Saved/Models/Seraphim/*.fbx), everything made of light on him,
sounds (make_seraphim_sfx.py), body moves (boss_body_moves.py sterling()), DA_Moves_Seraphim and his fight in DA_Boss_Sterling / DA_Enemy_Sterling.
STEPS = mat, body, mesh, sound, loco, data. On the test map, PIE stopped."""
import unreal, os, glob
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
SD = "/Game/Aegis/Characters/Bosses/Sterling"; SP_ = SD + "/Seraphim"; SM_ = SP_ + "/Materials"; SSND = "/Game/Aegis/Audio/SFX/Bosses/Seraphim"; FBX = ROOT + "Saved/Models/Seraphim/"; WC = SP_ + "/MPC_Seraphim"
STEPS = globals().get("STEPS", ("mat", "body", "mesh", "sound", "loco", "data")); L = unreal.load_asset; B, S, D = unreal.BlendMode, unreal.MaterialShadingModel, unreal.MaterialDomain; E = P.MP_EMISSIVE_COLOR
FN = """
struct FN { float H(float3 p) { p = frac(p * 0.3183099 + float3(.71, .113, .419)); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
 float N(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
  return lerp(lerp(lerp(H(i), H(i + float3(1,0,0)), f.x), lerp(H(i + float3(0,1,0)), H(i + float3(1,1,0)), f.x), f.y), lerp(lerp(H(i + float3(0,0,1)), H(i + float3(1,0,1)), f.x), lerp(H(i + float3(0,1,1)), H(i + float3(1,1,1)), f.x), f.y), f.z); }
 float F(float3 p) { return N(p) * .5 + N(p * 2.03 + 7.1) * .25 + N(p * 4.1 + 3.3) * .125 + N(p * 8.3 + 1.7) * .125; } } n;
"""
BLUE, PALE = (.06, .26, 1, 1), (.62, .86, 1, 1)


def light(name, code, extra=lambda m: {}, two=False, blend=None, floats=0, **props):
    """a thing of light: alpha composite (covers a little, glows on top), unlit. Code returns the light, A = how much it covers."""
    props.setdefault("used_with_instanced_static_meshes", floats > 0); m = Mat(SM_, name, blend=blend or B.BLEND_ALPHA_COMPOSITE, shading=S.MSM_UNLIT, two_sided=two, **props)
    ins = dict(UV=m.node(unreal.MaterialExpressionTextureCoordinate), T=m.node(unreal.MaterialExpressionTime), N=m.node(unreal.MaterialExpressionVertexNormalWS), V=m.node(unreal.MaterialExpressionCameraVectorWS), W=m.node(unreal.MaterialExpressionWorldPosition), Depth=m.node(unreal.MaterialExpressionPixelDepth),
               Deep=m.vector("Deep", BLUE, "RGBA"), Hot=m.vector("Hot", PALE, "RGBA"), Glow=m.scalar("Glow", 6), Power=m.scalar("Power", 1))
    for i in range(floats): ins["D%d" % i] = m.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=(1, 1, .3, 0)[i])
    ins.update(extra(m)); c = m.code(FN + code, F3, ins, A=F1); m.out(c, E); m.out(c, P.MP_OPACITY, "A"); m.done(); return m.m


def step_mat():
    if not EAL.does_asset_exist(WC): AT.create_asset("MPC_Seraphim", SP_, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    mpc = L(WC); w = unreal.CollectionScalarParameter(); w.set_editor_property("parameter_name", "Wind"); w.set_editor_property("default_value", 0.0); v = unreal.CollectionVectorParameter(); v.set_editor_property("parameter_name", "WindFrom")
    if not len(mpc.get_editor_property("scalar_parameters")): mpc.set_editor_property("scalar_parameters", [w]); mpc.set_editor_property("vector_parameters", [v]); EAL.save_loaded_asset(mpc, False)
    # ---- a feather: bright quill, barbs that run off it, light that streams to the tip and frays there. D0 glow, D1 alpha, D2 seed, D3 0 primary 1 covert 2 loose
    light("M_Seraph_Feather", """
float u = UV.x, y = (UV.y - .5) * 2, a = abs(y); float flow = T * 1.1 + D2 * 31; float quill = smoothstep(.11 * (1.1 - u), .0, a) * smoothstep(1.0, .75, u);
float barb = sin((u * 46 + a * 11) + D2 * 20) * .5 + .5; barb = smoothstep(.15, .95, barb) * (.35 + .65 * a); float wave = n.F(float3(u * 3.2 - flow * .55, a * 1.6, D2 * 40)); float run = smoothstep(.52, .78, wave);
float split = smoothstep(.02, .10, abs(frac(u * 2.7 + a * .55 + D2 * 3.7) - .5) + (1 - a) * .25); float rim = smoothstep(.55, .98, a) * .75; float fray = smoothstep(1.02, .62, u + (n.N(float3(y * 9, D2 * 60, T * .8)) - .5) * .34);
float root = smoothstep(0, .06, u); float body = (.13 + barb * .24 + run * .55 + rim * .8) * split; float3 c = Deep.rgb * (body * 1.9 + .12) + lerp(Deep.rgb, Hot.rgb, .7) * (quill * 1.3 + rim * rim * .35 + run * run * .28);
float show = fray * root * D1; A = saturate((.24 + body * .5 + quill * .5) * show * .62); return c * Glow * D0 * show;""", lambda m: {"Glow": m.scalar("FeatherGlow", 2.4), "Deep": m.vector("FeatherDeep", (.018, .15, 1, 1), "RGBA")}, two=True, floats=4)
    # ---- the blade: white core, blue edge, plasma that runs to the point
    light("M_Seraph_Blade", "float f = saturate(dot(normalize(N), normalize(V))); float run = n.F(float3(UV.x * 5 - T * 5, UV.y * 6, T * .7)); float core = smoothstep(.30, .85, f); A = 1; return (lerp(Deep.rgb * 1.2, Hot.rgb, core) + Hot.rgb * core * (.5 + run * .9)) * Glow * Power;", lambda m: {"Glow": m.scalar("BladeGlow", 9)})
    light("M_Seraph_Aura", "float f = saturate(dot(normalize(N), normalize(V))); float s = n.F(float3(UV.x * 7 - T * 3.4, UV.y * 5, T * 1.1)); float ends = smoothstep(0, .05, UV.x) * smoothstep(1, .90, UV.x); A = 0; return Deep.rgb * pow(f, 2.6) * (.25 + 1.2 * s * s) * ends * Glow * Power * .42;")
    # ---- what the blade leaves in the air: u = age, v = 0 at the guard .. 1 at the point
    light("M_Seraph_Trail", """float age = saturate(UV.x), v = UV.y; float edge = smoothstep(.70, .985, v) * smoothstep(1.0, .99, v); float str = n.F(float3(v * 26, age * 2.2 - T * .8, 3)); float body = smoothstep(.12, 1, v) * (.18 + .9 * smoothstep(.40, .75, str));
float cut = smoothstep(0, .18 + .55 * n.N(float3(v * 14, 7, 1)), 1 - age); float k = cut * pow(1 - age, 1.15); A = saturate((body * .55 + edge) * k * .7) * smoothstep(40, 200, Depth); k *= smoothstep(40, 200, Depth); return (Deep.rgb * body * 1.5 + Hot.rgb * (edge * 2.2 + body * body * .8)) * k * Glow * Power;""", two=True)
    # ---- the crescent: v 0 the cutting edge .. 1 the end of the veil, vertex R = shell 0 / .5 / 1
    light("M_Seraph_Wave", """float u = UV.x * 2 - 1, v = UV.y; float ends = smoothstep(1, .72, abs(u)); float s = n.F(float3(u * 7, v * 2.4 - T * 5.5, Kind * 9)), fine = n.F(float3(u * 34, v * 3 - T * 8, Kind * 5)); float lip = smoothstep(.13, .0, v); float veil = pow(saturate(1 - v), 1.7) * smoothstep(.28, .78, s * .65 + fine * .45 + (1 - v) * .16);
float f = 1 - saturate(abs(dot(normalize(N), normalize(V)))); float k = ends * Power * lerp(1, .5, Kind); A = saturate((lip + veil * .75) * k * .85); return (Deep.rgb * veil * 2.0 + Hot.rgb * (lip * 2.4 + veil * veil * 1.0) + Deep.rgb * f * f * (1 - v) * .5) * k * Glow;""", lambda m: {"Kind": (m.ex(unreal.MaterialExpressionVertexColor), "R")}, two=True)
    light("M_Seraph_Orb", "float f = saturate(dot(normalize(N), normalize(V))); float run = n.F(W * .11 + float3(0, 0, -T * 6)); A = 1; return lerp(Deep.rgb * 1.6, Hot.rgb * 1.7, smoothstep(.25, .8, f)) * (.8 + run * .7) * Glow * Power;", lambda m: {"Glow": m.scalar("OrbGlow", 10)})
    light("M_Seraph_OrbAura", "float f = saturate(dot(normalize(N), normalize(V))); float s = n.F(float3(normalize(N) * 2.2) + float3(T * 3, 0, -T * 4)); A = 0; return Deep.rgb * pow(f, 3.2) * (.35 + 1.5 * s * s) * Glow * Power * .8;")
    # ---- the swords from the sky: v 0-.6 blade, .8-1 guard and grip. D0 show, D1 power
    light("M_Seraph_LightSword", "float f = saturate(dot(normalize(N), normalize(V))); float up = smoothstep(.66, .80, UV.y); float run = n.F(float3(UV.x * 4, UV.y * 9 + T * 3, 2)); float k = (.45 + .55 * smoothstep(.2, .8, f)) * (.65 + run * .7); float3 c = lerp(lerp(Deep.rgb * 1.3, Hot.rgb * 1.3, smoothstep(.35, .9, f)), float3(1, .62, .22) * 1.1, up); float gone = smoothstep(0, .25, D0 * 1.25 - n.F(W * .05) * .6) * smoothstep(70, 260, Depth); float edge = pow(1 - f, 2); A = saturate(gone * .55); return (c * k + lerp(Deep.rgb, float3(1, .5, .1), up) * edge * 1.6) * Glow * D1 * gone * .75;", floats=2)
    # ---- the disc of light his throne sinks into
    light("M_Seraph_Disc", """float2 q = (UV - .5) * 2; float r = length(q), an = atan2(q.y, q.x); float w1 = n.F(float3(cos(an) * 2.2, sin(an) * 2.2, r * 5 - T * 1.4)), w2 = n.F(float3(cos(an + T * .3) * 5, sin(an + T * .3) * 5, r * 9 + T)); float rings = smoothstep(.06, 0, abs(frac(r * 5 - T * .35) - .5) - .02) * .5; float rim = smoothstep(.05, 0, abs(r - .93)) * 2; float ray = pow(saturate(cos(an * 12)), 18) * smoothstep(.95, .3, r);
float k = smoothstep(1, .97, r) * Power; A = saturate((.35 + w1 * .5) * k); return (Deep.rgb * (.35 + w1 * 1.5 + rings) + Hot.rgb * (rim + w2 * w2 * .8 + ray * .5)) * k * Glow * .6;""", two=True)
    # ---- petals: white and pale gold, a little light comes through. In the wind they tumble (instances), at rest they lie
    m = Mat(SM_, "M_Seraph_Petal", shading=S.MSM_TWO_SIDED_FOLIAGE, two_sided=True, used_with_instanced_static_meshes=True); D0 = m.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=0, const_default_value=.5)
    c = m.code("float3 c = lerp(float3(.82, .74, .66), float3(.86, .60, .26), step(.72, Ph)); c = lerp(c, float3(.80, .42, .44), step(.88, Ph)); float vein = .85 + .15 * sin(UV.y * 60 + UV.x * 9); sub = c * .55; em = c * .02; return c * vein * lerp(.7, 1, UV.x);", F3, dict(UV=m.node(unreal.MaterialExpressionTextureCoordinate), Ph=D0), sub=F3, em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_SUBSURFACE_COLOR, "sub"); m.out(c, E, "em"); r = m.scalar("Roughness", .55); m.out(r[0], P.MP_ROUGHNESS); m.done()
    # ---- the curtains of the hall: heavy cloth with a gold hem; hangs in folds, bellies out when his wind comes (vertex R along, G down)
    m = Mat(SM_, "M_Seraph_Curtain", shading=S.MSM_TWO_SIDED_FOLIAGE, two_sided=True); vc = m.ex(unreal.MaterialExpressionVertexColor); wd = m.ex(unreal.MaterialExpressionCollectionParameter); wd.set_editor_property("collection", mpc); wd.set_editor_property("parameter_name", "Wind"); wf = m.ex(unreal.MaterialExpressionCollectionParameter); wf.set_editor_property("collection", mpc); wf.set_editor_property("parameter_name", "WindFrom")
    uv_ = m.node(unreal.MaterialExpressionTextureCoordinate); T_ = m.node(unreal.MaterialExpressionTime); W_ = m.node(unreal.MaterialExpressionWorldPosition); O_ = m.node(unreal.MaterialExpressionObjectPositionWS)
    c = m.code("float d = UV.x; float gold = max(smoothstep(.915, .925, d) * smoothstep(.985, .975, d), smoothstep(.885, .888, d) * smoothstep(.90, .897, d)); float weave = .9 + .1 * sin(W.z * 7) * sin((W.x + W.y) * 7); rough = lerp(.82, .32, gold); met = gold; float3 c = lerp(Cloth.rgb * weave, float3(.86, .55, .18), gold); sub = Cloth.rgb * .5 * (1 - gold); em = c * .03; return c;", F3, dict(UV=uv_, W=W_, Cloth=m.vector("Cloth", (.74, .70, .62, 1), "RGBA")), rough=F1, met=F1, sub=F3, em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_ROUGHNESS, "rough"); m.out(c, P.MP_METALLIC, "met"); m.out(c, P.MP_SUBSURFACE_COLOR, "sub"); m.out(c, E, "em")
    o = m.code("float d = UV.x; float2 away = O.xy - From.xy; float len = max(length(away), 1); away /= len; away = normalize(float2(away.x * .55, -away.y - .001)); float near = saturate(3400 / (len + 600)); /* into the hall, not into the wall */ float ph = O.x * .013 + O.y * .017; float gust = .6 + .4 * sin(T * 1.7 + ph) + .25 * sin(T * 4.3 + ph * 3 + d * 5); float air = d * d * (6 * sin(T * .8 + ph + d * 2) + Wind * near * 230 * gust); float rip = Wind * near * d * 16 * sin(T * 9 + d * 9 + UV.y * 7 + ph); return float3(away * (air + rip), Wind * near * d * d * 70 * gust);", F3, dict(UV=uv_, T=T_, O=O_, Wind=(wd, ""), From=(wf, "")))
    m.out(o, P.MP_WORLD_POSITION_OFFSET); m.done()


GOLD = (.92, .62, .22)
LOOK = {"Shell": ((.74, .72, .68), .05, .24, GOLD), "Panel": ((.60, .59, .58), .15, .30, GOLD), "Brass": ((.80, .47, .13), 1, .22, (1, .80, .45)), "Accent": ((.80, .47, .13), 1, .22, (1, .80, .45)), "Steel": ((.55, .55, .57), 1, .22), "Dark": ((.10, .075, .035), 1, .34, (.7, .48, .2)), "Rubber": ((.030, .034, .050), .6, .46), "Glow": ((.10, .45, 1), 0, .4, (.10, .45, 1), 14)}


def slots(props=False):
    ns = {"HS_ONLY": False, "unreal": unreal}; exec(open(ROOT + "Tools/Content/setup_hard_surface.py", encoding="utf-8").read(), ns); look = dict(LOOK)
    if props: look["Rubber"] = ((.16, .015, .02), 0, .72)
    return ns["hs_set"](SM_, "Seraphim" + ("Prop" if props else ""), L(ns["HS"] + "/M_HardSurface"), look)


def step_body():
    MATS = slots(); N = "SK_Boss_Seraphim"; KAE = "/Game/Aegis/Characters/Player/Valkyrie/SK_Kaelen_Valkyrie_Skeleton"
    o = unreal.FbxImportUI(); s = o.set_editor_property
    s("automated_import_should_detect_type", False); s("import_as_skeletal", True); s("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH); s("original_import_type", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    s("import_mesh", True); s("import_animations", False); s("import_materials", False); s("import_textures", False); s("create_physics_asset", False); s("skeleton", L(KAE))
    k = o.get_editor_property("skeletal_mesh_import_data")
    for a, b in (("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ("update_skeleton_reference_pose", False), ("use_t0_as_ref_pose", False), ("convert_scene", True), ("convert_scene_unit", True), ("preserve_smoothing_groups", True)): k.set_editor_property(a, b)
    m = imp(SP_, N, FBX + N + ".fbx", options=o); m.set_editor_property("materials", [unreal.SkeletalMaterial(material_interface=MATS.get(str(x.material_slot_name).split(".")[0], MATS["Shell"]), material_slot_name=str(x.material_slot_name).split(".")[0]) for x in m.materials])
    kae = L("/Game/Aegis/Characters/Player/Valkyrie/SK_Kaelen_Valkyrie"); pa = kae.get_editor_property("physics_asset"); m.set_editor_property("physics_asset", pa)
    n = m.get_editor_property("nanite_settings"); n.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", n)
    print("KNIGHT", [str(x.material_slot_name) for x in m.materials], m.skeleton.get_name(), m.get_bounds().box_extent, "physics", pa and pa.get_name(), EAL.save_loaded_asset(m, False))


def step_lod(): unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(L(SP_ + "/SK_Boss_Seraphim"), 4, False, False); print("LODS", EAL.save_loaded_asset(L(SP_ + "/SK_Boss_Seraphim"), False))


ONLY = globals().get("ONLY", "")


def step_mesh():
    hs = slots(True); LM = lambda n: L(SM_ + "/M_Seraph_" + n)
    for n, sl, col in [("Halo", hs, "none"), ("SkirtA", hs, "none"), ("SkirtB", hs, "none"), ("Hilt", hs, "none"), ("Throne", hs, "complex"), ("Ring", hs, "none"), ("Rod", hs, "none"), ("Blade", LM("Blade"), "none"), ("Feather", LM("Feather"), "none"), ("Petal", LM("Petal"), "none"), ("Curtain", LM("Curtain"), "none"), ("Wave", LM("Wave"), "none"), ("LightSword", LM("LightSword"), "none")]:
        if ONLY not in n: continue
        f = "SM_Seraphim_" + n; sm = mesh(SP_, f, FBX + f + ".fbx", sl if isinstance(sl, dict) else {}, nanite=n in ("Throne", "Ring", "Rod"), collision=col)
        if not isinstance(sl, dict):
            for i in range(len(sm.static_materials)): sm.set_material(i, sl)
        if n == "Curtain": sm.set_editor_property("positive_bounds_extension", unreal.Vector(300, 300, 80)); sm.set_editor_property("negative_bounds_extension", unreal.Vector(300, 300, 0))
        EAL.save_loaded_asset(sm, False); print("MESH", f, sm.get_bounding_box().min, sm.get_bounding_box().max)


def step_sound():
    for f in sorted(glob.glob(ROOT + "Tools/Content/Audio/Seraphim/*.wav")):
        n = os.path.basename(f)[:-4]
        if ONLY not in n: continue
        w = imp(SSND, n, f); w.set_editor_property("sound_class_object", L("/Game/Aegis/Audio/Mix/SC_World")); w.set_editor_property("looping", n.endswith("_Loop")); w.set_editor_property("attenuation_settings", L("/Game/Aegis/Audio/SFX/Explosion/ATT_Explosion")); print("SOUND", n, EAL.save_loaded_asset(w, False))


def step_loco():
    mv = {}; exec(open(ROOT + "Tools/Content/boss_body_moves.py", encoding="utf-8").read(), mv); src = L("/Game/Aegis/Data/DA_Loco_Rifle"); d = asset(SD, "DA_Loco_Sterling", unreal.AegisLocomotionSet, unreal.DataAssetFactory())
    for f in ("idle", "air", "walk", "jog", "sprint", "ready", "run", "aim"): d.set_editor_property(f, src.get_editor_property(f))
    d.set_editor_property("square", 1.0); d.set_editor_property("moves", mv["sterling"]()); print("LOCO", EAL.save_loaded_asset(d, False), sorted(str(k) for k in d.get_editor_property("moves").keys()))


def step_data():
    A = unreal.AegisBossAttackType; W_ = unreal.AegisWingPose; V3 = lambda *a: unreal.Vector(*map(float, a)); MS = lambda n: L(SP_ + "/SM_Seraphim_" + n); LM = lambda n: L(SM_ + "/M_Seraph_" + n); snd = lambda n: L(SSND + "/SFX_Seraph_" + n)
    def put(o, **kw):
        for a, b in kw.items(): o.set_editor_property(a, b)
        if isinstance(o, unreal.Object): print("DATA", o.get_name(), EAL.save_loaded_asset(o, False))
        return o
    sh = lambda o, s, l, f, r, g: put(unreal.AegisWingShape(), open=o, sweep=s, lift=l, flap=f, rate=r, glow=g)
    shapes = {W_.NONE: sh(0, 60, -20, 0, .3, .5), W_.REST: sh(.16, 58, -14, 1.5, .28, .75), W_.READY: sh(.48, 40, 4, 3, .4, .95), W_.HOVER: sh(.90, 26, 14, 17, .95, 1.1), W_.BEAT: sh(1, 16, 12, 36, 2.3, 1.35), W_.DIVE: sh(.30, 74, 6, 2, 3, 1.5), W_.GLORY: sh(1, 8, 26, 4, .45, 1.6)}
    grip = unreal.Transform(location=[-1, -10, -4], rotation=unreal.MathLibrary.make_rot_from_xz(V3(-.766, -.643, 0), V3(.643, -.766, 0)), scale=[1, 1, 1])
    dust = L("/Game/Aegis/Data/DA_PuffFX"); names = ("Ignite", "WingOpen", "WingBeat", "Ascend", "Charge", "Wave", "Orb", "OrbHit", "Swing", "Heavy", "DiveFall", "DiveHit", "Blink", "Rain", "RainFall", "RainHit", "Throne")
    m = put(asset(SP_, "DA_Moves_Seraphim", unreal.AegisSeraphimData, unreal.DataAssetFactory()), puffs=dust, slam_fx=L("/Game/Aegis/Data/DA_SlamFX"), mark_material=L("/Game/Aegis/Materials/FX/M_TelegraphDecal"), feather=MS("Feather"), feather_material=LM("Feather"), shapes=shapes, halo=MS("Halo"), skirt_upper=MS("SkirtA"), skirt_lower=MS("SkirtB"), hilt=MS("Hilt"), blade=MS("Blade"), blade_material=LM("Blade"),
            aura_material=LM("Aura"), trail_material=LM("Trail"), grip=grip, petal=MS("Petal"), petal_material=LM("Petal"), wind_collection=L(WC), disc=L("/Engine/BasicShapes/Plane"), disc_material=LM("Disc"), wave=MS("Wave"), wave_material=LM("Wave"), orb=L("/Engine/BasicShapes/Sphere"), orb_material=LM("Orb"), orb_aura_material=LM("OrbAura"), light_sword=MS("LightSword"), light_sword_material=LM("LightSword"),
            blade_light=32.0, sword_stand=V3(62, 58, 118), sounds={**{n: snd(n) for n in names}, "Hum": snd("Hum_Loop"), "Wind": snd("Wind_Loop")})
    CY = (.25, .6, 1)
    def atk(t, cls, T_, dmg, cd, r=300, n=1, rng=6000, weak=0, sp=1800, col=CY): return put(unreal.AegisBossAttack(), type=getattr(A, t), telegraph=T_, damage=dmg, cooldown=cd, radius=r, count=n, range=rng, weak_window=weak, speed=sp, color=unreal.LinearColor(*col, 1), move_class=cls, move_data=m)
    dive = lambda T_, cd: atk("SERAPH_DIVE", unreal.AegisSeraphDive, T_, 46, cd, r=330, weak=1.7); wave = lambda n, T_, cd: atk("SERAPH_WAVE", unreal.AegisSeraphCharge, T_, 34, cd, n=n, sp=1750, weak=.9); orbs = lambda n, cd: atk("SERAPH_ORBS", unreal.AegisSeraphPalm, .55, 9, cd, n=n, sp=2500)
    combo = lambda cd: atk("SERAPH_COMBO", unreal.AegisSeraphCombo, .6, 24, cd, r=300, rng=1500, weak=1.1); blink = lambda n, T_, cd: atk("SERAPH_BLINK", unreal.AegisSeraphBlink, T_, 32, cd, n=n, weak=.8); rain = lambda n, cd: atk("SERAPH_RAIN", unreal.AegisSeraphRain, 1.1, 30, cd, r=135, n=n, rng=6000, weak=1.2)
    d = L(SD + "/DA_Boss_Sterling"); ph = list(d.get_editor_property("phases")); one, two_ = ph[0].copy(), ph[-1].copy()
    put(one, label=unreal.Text("FAZ 1 - MELEK"), start_fraction=1.0, attack_interval=1.25, adds_on_start=0, attacks=[dive(.78, 9), wave(1, 1.2, 7), orbs(7, 5), combo(4.5), blink(1, .46, 8)])
    put(two_, label=unreal.Text("FAZ 2 - DÜŞÜŞ"), start_fraction=.5, attack_interval=.85, adds_on_start=0, transition_seconds=2.4, attacks=[dive(.64, 7), wave(3, 1.05, 7), orbs(11, 5), combo(4), blink(2, .42, 7), rain(20, 17)])
    put(d, phases=[one, two_], rig_class=unreal.AegisSeraphimRig, rig_data=m, max_adds=0, intro_seconds=0.0, intro_beats=[], boss_name=unreal.Text("VICTOR STERLING"), title=unreal.Text("SERAPHIM-01"),
        # L13: his last look goes past Kaelen to the throne; the word has no voice on purpose.
        death_speaker="Sterling", death_loop_montage=L("/Game/Aegis/Characters/Bosses/Malik/Tripo/AM_Malik_Dying"), death_aim_wait=4.0, death_lines=[put(unreal.AegisBossDeathLine(), text=unreal.Text("Sen…"), delay=1.6, duration=3.0, cam_angle=40.0, cam_orbit=14.0, cam_distance=430.0, cam_height=150.0)])
    s_ = 2.66; half = 133.0; e = L(SD + "/DA_Enemy_Sterling"); put(e, body_blood_limit=.3, body_wound_scale=.42)   # his armour stays white
    put(e, character_mesh=L(SP_ + "/SK_Boss_Seraphim"), mesh_scale=s_, mesh_offset=V3(0, 0, -half), armor_plates=[], gib_pieces=[], run_speed=640.0, walk_speed=300.0, body_radius=30.0, attack_range=300.0, attack_hit_range=380.0, locomotion=L(SD + "/DA_Loco_Sterling")); put(e.get_editor_property("vitals"), max_health=11000.0)
    bp = L(SD + "/BP_Boss_Sterling"); c = unreal.get_default_object(bp.generated_class()).get_component_by_class(unreal.CapsuleComponent); c.set_editor_property("capsule_half_height", half); c.set_editor_property("capsule_radius", 62.0); unreal.BlueprintEditorLibrary.compile_blueprint(bp); print("BP", EAL.save_loaded_asset(bp, False))


for s_ in STEPS: globals()["step_" + s_]()
