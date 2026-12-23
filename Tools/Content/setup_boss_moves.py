"""GDD §21.8 (Karahan 23.12.2026) - the signatures of Malik, Frost, the twins and Vural: materials, meshes, sounds, body moves, DA_Moves_*, DA_PlayerFreeze,
DA_Loco_<Boss> and the attack lists in DA_Boss_*. Meshes: Tools/Content/Models/Bosses/build_boss_props.py (Blender) -> FBX_DIR; sounds: make_boss_sfx.py.
STEPS = mat, mesh, crane, sound, clips, loco, data. PIE stopped."""
import unreal, os, glob, importlib.util
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
BM = "/Game/Aegis/Characters/Bosses/Moves"; MT = BM + "/Materials"; SND = "/Game/Aegis/Audio/SFX/Bosses"; BOSS = "/Game/Aegis/Characters/Bosses/"; LOCO = "/Game/Aegis/Characters/Shared/Loco"
STEPS = globals().get("STEPS", ("mat", "mesh", "crane", "sound", "clips", "loco", "data")); FBX_DIR = globals().get("FBX_DIR", ROOT + "Saved/Models/Bosses/")
L = unreal.load_asset; B, S, D = unreal.BlendMode, unreal.MaterialShadingModel, unreal.MaterialDomain
NOISE = """
struct FN { float H(float3 p) { p = frac(p * 0.3183099 + float3(.71, .113, .419)); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
 float N(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
  return lerp(lerp(lerp(H(i), H(i + float3(1,0,0)), f.x), lerp(H(i + float3(0,1,0)), H(i + float3(1,1,0)), f.x), f.y), lerp(lerp(H(i + float3(0,0,1)), H(i + float3(1,0,1)), f.x), lerp(H(i + float3(0,1,1)), H(i + float3(1,1,1)), f.x), f.y), f.z); }
 float F(float3 p) { return N(p) * .5 + N(p * 2.03 + 7.1) * .25 + N(p * 4.1 + 3.3) * .125 + N(p * 8.3 + 1.7) * .125; }
 float2 V(float2 p) { float2 i = floor(p), f = frac(p); float a = 9, b = 9; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float2 c = float2(x, y); float2 o = float2(H(float3(i + c, 3.1)), H(float3(i + c, 8.7))); float d = length(c + o - f); if (d < a) { b = a; a = d; } else if (d < b) b = d; } return float2(a, b - a); } } n;
"""


def world(m): return m.node(unreal.MaterialExpressionWorldPosition)
def normal(m): return m.node(unreal.MaterialExpressionVertexNormalWS)
def view(m): return m.node(unreal.MaterialExpressionCameraVectorWS)
def time(m): return m.node(unreal.MaterialExpressionTime)
def uv(m): return m.node(unreal.MaterialExpressionTextureCoordinate)


def step_mat():
    F = P.MP_EMISSIVE_COLOR
    # ---- ice: clear dark core, white frost at the foot and on the edges, cracks inside that move against the surface when you walk around it
    m = Mat(MT, "M_BossIce", used_with_instanced_static_meshes=True, used_with_skeletal_mesh=True, tangent_space_normal=False)
    vc = m.ex(unreal.MaterialExpressionVertexColor)
    c = m.code(NOISE + """
float3 N0 = normalize(NW), v = normalize(VW); float f = saturate(dot(N0, v)); float3 q = W * .01; float3 deep = q - v * .22; float3 deeper = q - v * .5;
float frost = saturate(smoothstep(.42, .70, n.F(q * 3.1) + (1 - f) * .22 + Edge * .30)); float2 a = n.V(deep.xy * 2.2 + deep.z * 1.7), b = n.V(deeper.yz * 3.3 + deeper.x * 2.1);
float crack = smoothstep(.06, .0, a.y) * .8 + smoothstep(.05, .0, b.y) * .4; float cloud = n.F(deeper * 1.6);
float3 body = lerp(Deep.rgb, Clear.rgb, saturate(cloud * .9 + crack * .7)); float3 col = lerp(body, Frost.rgb, frost);
float rim = pow(1 - f, 3); em = (Clear.rgb * (crack * .5 + cloud * .20 + rim * .75) + Frost.rgb * frost * .10) * Fill; rough = lerp(.07, .62, frost); spec = .6;
float e = .05; float h = n.N(q * 7); float3 g = float3(n.N(q * 7 + float3(e,0,0)) - h, n.N(q * 7 + float3(0,e,0)) - h, n.N(q * 7 + float3(0,0,e)) - h) / e; nrm = normalize(N0 - (g - N0 * dot(g, N0)) * .10); return col;
""", F3, dict(W=world(m), NW=normal(m), VW=view(m), Edge=(vc, "R"), Deep=m.vector("Deep", (.012, .07, .12, 1), "RGBA"), Clear=m.vector("Clear", (.10, .42, .62, 1), "RGBA"), Frost=m.vector("Frost", (.62, .78, .88, 1), "RGBA"), Fill=m.scalar("Fill", .8)), rough=F1, spec=F1, nrm=F3, em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_ROUGHNESS, "rough"); m.out(c, P.MP_SPECULAR, "spec"); m.out(c, P.MP_NORMAL, "nrm"); m.out(c, F, "em"); m.done()
    # ---- ice over the arms and the gun of a frozen player
    m = Mat(MT, "M_BossIceSkin", blend=B.BLEND_TRANSLUCENT, used_with_skeletal_mesh=True, tangent_space_normal=False, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE)
    vi = m.ex(unreal.MaterialExpressionVertexInterpolator); assert MEL.connect_material_expressions(m.ex(unreal.MaterialExpressionPreSkinnedPosition), "", vi, "")
    c = m.code(NOISE + """
float3 N0 = normalize(NW); float f = saturate(dot(N0, normalize(VW))); float3 q = Pos * .09; float2 a = n.V(q.xy * 1.4 + q.z), b = n.V(q.yz * 3.1 + q.x * 2); float fr = smoothstep(.36, .68, n.F(q * 1.3) + N0.z * .12);
float line_ = smoothstep(.10, 0, a.y) * .8 + smoothstep(.08, 0, b.y) * .4; A = saturate(.30 + fr * .52 + line_ * .35 + pow(1 - f, 2.5) * .5) * Amount; em = float3(.16, .42, .62) * (pow(1 - f, 3) * .55 + line_ * .16) * Amount; rough = lerp(.08, .6, fr); return lerp(float3(.12, .34, .46), float3(.70, .84, .92), saturate(fr + line_ * .5)); 
""", F3, dict(Pos=(vi, ""), NW=normal(m), VW=view(m), Amount=m.scalar("Amount", 1)), A=F1, rough=F1, em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_OPACITY, "A"); m.out(c, P.MP_ROUGHNESS, "rough"); m.out(c, F, "em"); m.done()
    # ---- the view through ice: crystals grow in from the rim, everything behind it bends; each blow leaves a star of cracks
    m = Mat(MT, "M_IceView", shading=S.MSM_UNLIT, domain=D.MD_POST_PROCESS, blendable_location=unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    st = m.ex(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    c = m.code("float4 keep = Scene * 0;\n" + NOISE + """
float2 asp = float2(View.ViewSizeAndInvSize.x / View.ViewSizeAndInvSize.y, 1); float2 q = (UV - .5) * asp; float r = length(q * float2(.78, 1.05));
// needles: thin crystals that point to the middle
float ang = atan2(q.y, q.x); float nd = n.N(float3(ang * 21, r * 2.4, Seed * 9)) * .55 + n.N(float3(ang * 57, r * 5, Seed * 5)) * .45; float cells = n.V(q * 7 + Seed * 11).y; float fine = n.V(q * 23 + Seed * 7).y;
float reach = lerp(1.35, .30, Amount); float k = r + (nd - .5) * .34 + (n.F(float3(q * 3, Seed * 4)) - .5) * .28; float ice = smoothstep(reach, reach + .30, k); float veil = Amount * .16;
float edges = smoothstep(.09, 0, cells) * .75 + smoothstep(.06, 0, fine) * .35;
// the blows: three impact points, rays and rings of broken ice
float crack = 0; float2 bend = 0; float2 C0[3] = { float2(.10, .05), float2(-.26, -.10), float2(.24, -.20) };
for (int i = 0; i < 3; i++) { float on = saturate(Cracks * 3 - i); if (on <= 0) continue; float2 d = q - C0[i]; float R = length(d) + 1e-4; float A2 = atan2(d.y, d.x);
  float spokes = 0; for (int s = 0; s < 9; s++) { float at = s * .698 + n.H(float3(s, i, Seed)) * .55 + (n.N(float3(R * 9, s * 3.1, i * 5)) - .5) * .35; float off = abs(fmod(A2 - at + 9.42478, 6.28318) - 3.14159); spokes = max(spokes, smoothstep(.0042 + R * .004, .0006, off * R) * smoothstep(on * (.35 + .55 * n.H(float3(s, i, 2))), 0, R)); }
  float ring = 0; for (int g = 1; g < 4; g++) { float rr = g * .055 * (1 + .4 * n.N(float3(A2 * 2, g, i))); ring = max(ring, smoothstep(.0035, .0004, abs(R - rr)) * step(.42, n.N(float3(A2 * 3.3, g * 7, i)))); }
  float hit = smoothstep(.045, .0, R + (n.N(float3(d * 60, i)) - .5) * .03); crack = max(crack, max(spokes, max(ring * .8, hit)) * on); bend += (d / R) * (spokes + hit) * .012 * on; }
float2 g2 = float2(n.N(float3(q * 16 + float2(.05, 0), Seed)) - n.N(float3(q * 16, Seed)), n.N(float3(q * 16 + float2(0, .05), Seed)) - n.N(float3(q * 16, Seed)));
float2 s = clamp(UV + (g2 * .22 * (ice * .8 + veil) + bend) / asp, .002, .998); float3 c = SceneTextureLookup(ViewportUVToSceneTextureUV(s, 14), 14, false).rgb; float lum = dot(c, float3(.3, .5, .2));
c = lerp(c, float3(.50, .74, .95) * (lum * .95 + .035), Amount * .55);
float3 white = float3(.62, .82, .96) * (.16 + .62 * lum + .26 * nd); c = lerp(c, white, saturate(ice * (.52 + .5 * nd) + edges * ice * .5) * .94); c += float3(.55, .80, 1) * edges * veil * .5;
c = lerp(c, float3(.86, .95, 1) * (.42 + .5 * lum), saturate(crack * .92) * Amount); c += float3(.55, .8, 1) * Flash * Flash * (.10 + crack * .5 + ice * .12); return c + keep.rgb;
""", F3, dict(UV=uv(m), Scene=(st, "Color"), Amount=m.scalar("Amount", 0), Cracks=m.scalar("Cracks", 0), Flash=m.scalar("Flash", 0), Seed=m.scalar("Seed", .3)))
    m.out(c, F); m.done()
    # ---- crack that runs through the floor (decal x = along it)
    m = Mat(MT, "M_FrostCrack", blend=B.BLEND_TRANSLUCENT, domain=D.MD_DEFERRED_DECAL)
    c = m.code(NOISE + """
float along = 1 - UV.x, y = (UV.y - .5) * 2; float4 o = float4(Pos.xy * .01, 0, 0); float wob = (n.N(float3(along * 26, o.x, 1)) - .5) * .34 + (n.N(float3(along * 90, o.y, 5)) - .5) * .14; float on = smoothstep(Progress * 1.08, Progress * 1.08 - .04, along) * smoothstep(0, .03, along);
float d = abs(y - wob); float core = smoothstep(.10, .015, d), side = 0; for (int i = 0; i < 2; i++) { float b = abs(y - wob - (i ? -1 : 1) * (.10 + .5 * frac(along * 9 + i * .37))); side = max(side, smoothstep(.05, .0, b) * step(.35, n.H(float3(floor(along * 9 + i * .37), i, o.x)))); }
float frost = smoothstep(.95, .1, d + (n.F(float3(along * 30, y * 2, 3)) - .5) * .8); float pulse = .75 + .25 * sin(T * 26); em = Color.rgb * (core * 1.0 + side * .5 + frost * .07 + smoothstep(.05, 0, abs(along - Progress)) * core * 2) * Glow * pulse * on; A = saturate(core + side * .8 + frost * .62) * on; return float3(.55, .74, .86);
""", F3, dict(UV=uv(m), Pos=m.node(unreal.MaterialExpressionActorPositionWS), T=time(m), Color=m.vector("Color", (.35, .75, 1, 1), "RGBA"), Glow=m.scalar("Glow", 6), Progress=m.scalar("Progress", 0), Blink=m.scalar("Blink", 0)), A=F1, em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_OPACITY, "A"); m.out(c, F, "em"); m.done()
    # ---- lightning
    m = Mat(MT, "M_BossArc", blend=B.BLEND_ADDITIVE, shading=S.MSM_UNLIT, used_with_instanced_static_meshes=True)
    c = m.code("float f = saturate(dot(normalize(N), normalize(V))); float core = smoothstep(.62, .95, f); return (Color.rgb * pow(f, 1.4) * .55 + (Color.rgb * .7 + .3) * core) * Glow;", F3, dict(N=normal(m), V=view(m), Color=m.vector("Color", (.35, .7, 1, 1), "RGBA"), Glow=m.scalar("Glow", 14)))
    m.out(c, F); m.done()
    # ---- the false images: a thin shimmer that runs over them
    m = Mat(MT, "M_WolfImage", blend=B.BLEND_TRANSLUCENT, shading=S.MSM_UNLIT, used_with_skeletal_mesh=True)
    c = m.code(NOISE + "float f = pow(1 - saturate(dot(normalize(N), normalize(V))), 2.2); float b = smoothstep(.62, .80, n.F(float3(W.xy * .03, W.z * .05 - T * 1.5))); A = saturate(f * .55 + b * .35); return float3(.05, .055, .07) + float3(.10, .14, .22) * b * f * 3;", F3, dict(N=normal(m), V=view(m), W=world(m), T=time(m)), A=F1)
    m.out(c, F); m.out(c, P.MP_OPACITY, "A"); m.done()


ONLY = globals().get("ONLY", "")


def step_mesh():
    ns = {"HS_ONLY": False, "unreal": unreal}; exec(open(ROOT + "Tools/Content/setup_hard_surface.py", encoding="utf-8").read(), ns); hs, par = ns["hs_set"], L(ns["HS"] + "/M_HardSurface")
    crane = hs(MT, "Crane", par, {"Accent": ((.66, .30, .02), .1, .55, (.20, .10, .05)), "Glow": ((1, .72, .35), 0, .4, (1, .72, .35), 22), "Panel": ((.10, .11, .12), .3, .5)}); hammer = hs(MT, "Hammer", par, {"Shell": ((.42, .43, .45), .5, .38, (.7, .7, .72)), "Panel": ((.10, .105, .115), .6, .4), "Glow": ((.10, .45, 1), 0, .4, (.10, .45, 1), 26)})
    cannon = hs(MT, "Cannon", par, {"Shell": ((.40, .41, .43), .5, .38, (.7, .7, .72)), "Glow": ((.55, .20, 1), 0, .4, (.55, .20, 1), 26)}); knife = hs(MT, "Knife", par, {"Steel": ((.10, .105, .115), 1, .28, (.75, .77, .8)), "Glow": ((1, .06, .02), 0, .4, (1, .06, .02), 12)})
    link = hs(MT, "Chain", par, {"Steel": ((.12, .095, .08), .9, .5, (.42, .40, .38))}, skip=("Accent", "Glow", "Lens", "Mark", "Brass", "Shell", "Panel", "Dark", "Rubber")); ice = {"Ice": L(MT + "/M_BossIce")}
    hookm = hs(MT, "Hook", par, {"Steel": ((.20, .19, .18), 1, .34, (.55, .53, .5)), "Accent": ((.55, .05, .03), .3, .45, (.3, .28, .26)), "Brass": ((.35, .22, .08), .9, .4)})
    par.set_editor_property("used_with_instanced_static_meshes", True); MEL.recompile_material(par); EAL.save_loaded_asset(par)
    for n, s, col in [("SM_Crane_Rails", crane, "complex"), ("SM_Crane_Bridge", crane, "none"), ("SM_Crane_Trolley", crane, "none"), ("SM_Crane_Spreader", crane, "none"), ("SM_Chain_Link", link, "none"), ("SM_Chain_Hook", hookm, "none"), ("SM_Twin_Hammer", hammer, "none"), ("SM_Twin_Cannon", cannon, "none"), ("SM_Wolf_Knife", knife, "none")] + [("SM_Ice_Crystal_" + c, ice, "none") for c in "ABC"]:
        if ONLY in n: mesh(BM, n, FBX_DIR + n + ".fbx", s, nanite=n.startswith("SM_Crane"), collision=col)


def step_crane():
    """BP_PortCrane: rails 0, bridge on the rails, trolley on the bridge"""
    if not EAL.does_asset_exist(BM + "/BP_PortCrane"):
        f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", unreal.AegisPortCrane); unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_PortCrane", BM, unreal.Blueprint, f)
    g = L(BM + "/BP_PortCrane").generated_class(); d = unreal.get_default_object(g)
    for c, n in ((d.rails, "Rails"), (d.bridge, "Bridge"), (d.trolley, "Trolley")): c.set_editor_property("static_mesh", L(BM + "/SM_Crane_" + n))
    print("CRANE", EAL.save_loaded_asset(L(BM + "/BP_PortCrane"), False), d.rails.get_editor_property("static_mesh").get_name())


def step_sound():
    for f in sorted(glob.glob(ROOT + "Tools/Content/Audio/BossMoves/*.wav")):
        n = os.path.basename(f)[:-4]; w = imp(SND, n, f); w.set_editor_property("sound_class_object", L("/Game/Aegis/Audio/Mix/SC_World")); w.set_editor_property("looping", n.endswith("_Loop"))
        if not n.startswith("SFX_Ice_") or n == "SFX_Ice_": w.set_editor_property("attenuation_settings", L("/Game/Aegis/Audio/SFX/Explosion/ATT_Explosion"))
        EAL.save_loaded_asset(w); print("SOUND", n, round(w.get_editor_property("duration"), 2))


KAL = {"walk": ("Jog_Fwd", "Jog_Bwd", "Jog_Left", "Jog_Right"), "jog": ("Run_Fwd", "Run_Bwd", "Run_Left", "Run_Right"), "sprint": ("Sprint", "Run_Bwd", "Run_Left", "Run_Right")}   # the Jog clips hold three strides


def step_clips():
    """Kallari's steps (knives in the hands, low and quick) for bosses without a gun -> Loco/Kallari"""
    OUT = LOCO + "/Kallari"; SRC = "/Game/ParagonKallari/Characters/Heroes/Kallari/Animations/"; AR = unreal.AssetRegistryHelpers.get_asset_registry()
    names = sorted({n for g in KAL.values() for n in g} | {"Idle_Combat_NonAdditive", "Jump_Mid"}); all_ = {a.split(".")[-1]: a for a in EAL.list_assets(SRC, True)}; todo = [n for n in names if not EAL.does_asset_exist(OUT + "/" + n + "_Kal")]
    print("missing in the pack:", [n for n in names if n not in all_]); todo = [n for n in todo if n in all_]
    if not todo: return print("CLIPS: all there")
    i = unreal.IKRetargetBatchOperationInputs(); i.set_editor_property("assets_to_retarget", [AR.get_asset_by_object_path(all_[n]) for n in todo])
    for k_, v in (("source_mesh", L("/Game/ParagonKallari/Characters/Heroes/Kallari/Meshes/Kallari")), ("target_mesh", L("/Game/Aegis/Characters/Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai")), ("ik_retarget_asset", L("/Game/Aegis/Characters/Retarget/RTG_Kallari_To_Tripo")), ("suffix", "_Kal"), ("use_source_path", False), ("export_only_animated_bones", False), ("target_path", OUT)):
        try: i.set_editor_property(k_, v)
        except Exception as e: print("OPTION", k_, str(e)[:90])
    r = unreal.IKRetargetBatchOperation.run_batch_retarget(i); print("CLIPS", len(r), "of", len(todo), [str(a.package_name) for a in r][:3])


def step_loco():
    ns = {"STEPS": (), "unreal": unreal}; exec(open(ROOT + "Tools/Content/setup_locomotion.py", encoding="utf-8").read(), ns); mv = {}; exec(open(ROOT + "Tools/Content/boss_body_moves.py", encoding="utf-8").read(), mv)
    rifle = L("/Game/Aegis/Data/DA_Loco_Rifle"); OUT = LOCO + "/Kallari"; gaits = {}
    for g, names in KAL.items():
        gait = unreal.AegisLocoGait()
        for n, slot, ahead in zip(names, ("forward", "backward", "left", "right"), ((0, 1), (0, -1), (1, 0), (-1, 0))):
            p = OUT + "/" + n + "_Kal"
            if not EAL.does_asset_exist(p): print("NO CLIP", n); continue
            ns["OUT"] = OUT; old = ns["measure"].__globals__["unreal"]; st = 3 if n.startswith("Jog") else 1; sp, land, T_ = measure_at(ns, p, ahead, st); c = unreal.AegisLocoClip()
            for a, b in (("anim", L(p)), ("speed", sp), ("land", land), ("strides", st)): c.set_editor_property(a, b)
            gait.set_editor_property(slot, c); print("CYCLE %-12s %4.0f cm/s lands %.2f of %.2f s" % (n, sp, land, T_))
        gaits[g] = gait
    for name, base in (("Malik", "rifle"), ("Frost", "rifle"), ("Kastor", "kal"), ("Polluks", "rifle"), ("Vural", "kal")):
        d = asset(BOSS + name, "DA_Loco_" + name, unreal.AegisLocomotionSet, unreal.DataAssetFactory()); Q = d.set_editor_property
        for f in ("idle", "air", "walk", "jog", "sprint", "ready", "run", "aim"): Q(f, rifle.get_editor_property(f))
        if base == "kal":
            Q("idle", L(OUT + "/Idle_Combat_NonAdditive_Kal"));
            for g in gaits: Q(g, gaits[g])
        Q("moves", mv[name.lower()]()); print("LOCO", name, EAL.save_loaded_asset(d, False), len(d.get_editor_property("moves")))
    for a in EAL.list_assets(OUT): EAL.save_asset(a, True)


def measure_at(ns, path, ahead, strides):
    """the measure() of setup_locomotion.py on another clip"""
    n = path.split("/")[-1]; g = ns["measure"].__globals__; keep = g["unreal"].load_asset
    class U:                                     # measure() loads OUT/name_Loco: hand it this clip
        def __getattr__(s, a): return (lambda p: keep(path)) if a == "load_asset" else getattr(unreal, a)
    g["unreal"] = U()
    try: return ns["measure"](n, ahead, strides, 1.8)
    finally: g["unreal"] = unreal


def step_data():
    A = unreal.AegisBossAttackType; snd = lambda n: L(SND + "/SFX_" + n); da = lambda folder, n, c: asset(folder, n, c, unreal.DataAssetFactory())
    def put(o, **kw):
        for a, b in kw.items(): o.set_editor_property(a, b)
        if isinstance(o, unreal.Object): print("DATA", o.get_name(), EAL.save_loaded_asset(o, False))
        return o
    V3 = lambda x, y, z: unreal.Vector(float(x), float(y), float(z)); dust = L("/Game/Aegis/Data/DA_PuffFX"); mark = L("/Game/Aegis/Materials/FX/M_TelegraphDecal"); slam = L("/Game/Aegis/Data/DA_SlamFX"); ice3 = [L(BM + "/SM_Ice_Crystal_" + c) for c in "ABC"]
    cold = da("/Game/Aegis/Data", "DA_PuffFX_Ice", unreal.AegisPuffData); put(cold, card=dust.get_editor_property("card"), cloud_material=dust.get_editor_property("cloud_material"), spark_material=dust.get_editor_property("spark_material"), chunk_meshes=[L(BM + "/SM_Ice_Crystal_" + c) for c in "AC"], chunk_material=L(MT + "/M_BossIce"), max_clouds=360, max_sparks=200, max_chunks=220)
    base = dict(mark_material=mark, slam_fx=slam); M = BM + "/Data"
    PORT = "/Game/Aegis/Environment/Port/"
    mal = put(da(M, "DA_Moves_Malik", unreal.AegisMalikMoveData), puffs=dust, **base, containers=[L(PORT + "Meshes/SM_Port_Container20")], paints=[L(PORT + "Materials/MI_Port_Container_" + c) for c in ("Red", "Blue", "Orange", "Green")], spreader=L(BM + "/SM_Crane_Spreader"), cable=L("/Engine/BasicShapes/Cylinder"),
              chain_link=L(BM + "/SM_Chain_Link"), link_length=15.5, fire=L("/Game/Aegis/Data/Environment/DA_Fire_BarrelWreck"), crane_sound=snd("Crane_Move"), release_sound=snd("Crane_Release"), crash_sound=snd("Container_Crash"), chain_sound=snd("Malik_Chain"), swing_sound=snd("Malik_Swing"))
    fro = put(da(M, "DA_Moves_Frost", unreal.AegisFrostMoveData), puffs=cold, **base, crystals=ice3, crystal_material=L(MT + "/M_BossIce"), crack_material=L(MT + "/M_FrostCrack"), charge_sound=snd("Frost_Charge"), wave_sound=snd("Frost_Wave"), spike_sound=snd("Frost_Spike"), slam_sound=snd("Frost_Slam"))
    twi = put(da(M, "DA_Moves_Twins", unreal.AegisTwinMoveData), puffs=dust, **base, arc_mesh=L("/Engine/BasicShapes/Cylinder"), arc_material=L(MT + "/M_BossArc"), charge_sound=snd("Arc_Charge"), arc_loop=snd("Arc_Loop"), zap_sound=snd("Arc_Zap"), take_sound=snd("Twin_Take"))
    wol = put(da(M, "DA_Moves_Vural", unreal.AegisWolfMoveData), puffs=dust, **base, image_material=L(MT + "/M_WolfImage"), vanish_sound=snd("Wolf_Vanish"), appear_sound=snd("Wolf_Appear"), knife_sound=snd("Wolf_Knife"), image_sound=snd("Wolf_Image"), land_sound=snd("Wolf_Land"), growl_sound=snd("Wolf_Growl"))
    put(da("/Game/Aegis/Data", "DA_PlayerFreeze", unreal.AegisPlayerFreezeData), view_material=L(MT + "/M_IceView"), arms_material=L(MT + "/M_BossIceSkin"), puffs=cold, freeze_sound=snd("Ice_Close"), crack_sound=snd("Ice_Crack"), shatter_sound=snd("Ice_Burst"), cold_loop=snd("Ice_Cold_Loop"))

    def atk(t, T_, dmg, cd, r=300, n=1, rng=1200, weak=0, sp=1800, col=(1, .35, .1), cls=None, dat=None, body=None, wind=None, strike=None):
        a = unreal.AegisBossAttack(); put(a, type=getattr(A, t), telegraph=T_, damage=dmg, cooldown=cd, radius=r, count=n, range=rng, weak_window=weak, speed=sp, color=unreal.LinearColor(*col, 1), move_class=cls, move_data=dat, body_move=body or "None", windup_montage=wind, strike_montage=strike); return a
    def boss(name, health, phases, **extra):
        d = L(BOSS + name + "/DA_Boss_" + name); ph = list(d.get_editor_property("phases")); out = []
        for i, (frac, gap, at) in enumerate(phases):
            p = ph[min(i, len(ph) - 1)].copy(); put(p, start_fraction=frac, attack_interval=gap); p.set_editor_property("attacks", at); out.append(p)
        put(d, phases=out, **extra); e = L(BOSS + name + "/DA_Enemy_" + name); put(e, locomotion=L(BOSS + name + "/DA_Loco_" + name)); put(e.get_editor_property("vitals"), max_health=float(health)); return e
    ICE, FIRE, ARC, WOLF = (.35, .75, 1), (1, .35, .06), (.35, .7, 1), (1, .12, .05); steel = lambda n: L(BOSS + "Frost/" + n) if EAL.does_asset_exist(BOSS + "Frost/" + n) else None
    old = {a.get_editor_property("type"): a for p in L(BOSS + "Frost/DA_Boss_Frost").get_editor_property("phases") for a in p.get_editor_property("attacks")}; ram = old.get(A.CHARGE); ramw, rams = (ram.get_editor_property("windup_montage"), ram.get_editor_property("strike_montage")) if ram else (None, None)
    # ---- Malik: the harbour
    drop = lambda n, cd, T_: atk("CONTAINER_DROP", T_, 46, cd, r=390, n=n, rng=6000, col=(1, .55, .1), cls=unreal.AegisMalikContainer, dat=mal); swing = lambda cd: atk("CHAIN_BARREL", 1.5, 10, cd, r=340, rng=2600, weak=4, sp=1500, col=FIRE, cls=unreal.AegisMalikBarrel, dat=mal)
    gun = lambda n, cd: atk("SHOTGUN_BURST", .5, 30, cd, n=n, rng=900); hook = lambda cd: atk("HOOK", .8, 20, cd, weak=1.5)
    e = boss("Malik", 5200, [(1.0, 2.0, [drop(1, 11, 1.9), gun(3, 3.5), hook(6)]), (.6, 1.5, [drop(2, 12, 1.7), swing(8), gun(4, 3), hook(4.5)])], gun=L("/Game/Aegis/Data/Weapons/DA_Weapon_Breacher")); put(e, chain_link_mesh=L(BM + "/SM_Chain_Link"), chain_link_length=15.5, chain_link_scale=1.55, chain_hook_mesh=L(BM + "/SM_Chain_Hook"), chain_socket="hand_l")
    # ---- Frost: the ice
    wave = lambda T_, cd: atk("FREEZE_WAVE", T_, 12, cd, rng=2700, weak=1.6, sp=1500, col=ICE, cls=unreal.AegisFrostWave, dat=fro); spikes = lambda n, cd, T_=1.0: atk("ICE_SPIKES", T_, 26, cd, r=95, n=n, rng=2300, sp=2500, col=ICE, cls=unreal.AegisFrostSpikes, dat=fro)
    ch = lambda T_, d_, cd: atk("CHARGE", T_, d_, cd, rng=1900, weak=2.5, sp=2200, wind=ramw, strike=rams); mort = lambda n, cd: atk("MORTAR_RAIN", 1.2, 22, cd, n=n, rng=700, col=ICE, body="Slam"); add = lambda n: atk("SUMMON_ADDS", 1, 0, 18, n=n)
    boss("Frost", 6800, [(1.0, 2.0, [wave(1.05, 9), spikes(1, 5), mort(3, 6)]), (.7, 1.7, [wave(1.0, 9), spikes(3, 5.5), ch(.9, 38, 6), add(2)]), (.35, 1.3, [wave(.9, 7.5), spikes(5, 4.5, .9), ch(.7, 42, 4.5), atk("GROUND_SLAM", .9, 30, 6, r=480, col=ICE, body="Slam")])])
    # ---- the twins: the bond, then both weapons in two hands
    bond = lambda cd: atk("TWIN_CHAIN", 1.1, 20, cd, rng=4000, sp=430, col=ARC, cls=unreal.AegisTwinChain, dat=twi); take = atk("TWIN_TAKE", 1.9, 0, 999, cls=unreal.AegisTwinTake, dat=twi); rush = lambda T_, cd, sp=2000: atk("CHARGE", T_, 30, cd, rng=1700, weak=1.2, sp=sp, body="Rush"); smash = lambda T_, cd: atk("GROUND_SLAM", T_, 28, cd, r=380, body="Slam"); jump = lambda cd: atk("TELEPORT", .5, 20, cd, r=950)
    # hand_r of the Tripo bodies: fingers -Y, thumb -X, palm -Z. grip(where the tool's +x goes, where its +z goes)
    grip = lambda x, z: unreal.Transform(location=[-1, -10, -4], rotation=unreal.MathLibrary.make_rot_from_xz(V3(*x), V3(*z)), scale=[1, 1, 1])
    haft, pistol, saber = grip((-1, 0, 0), (0, -1, 0)), grip((0, -1, 0), (-1, 0, 0)), grip((-.55, -.83, 0), (.83, -.55, 0))
    boss("Kastor", 3600, [(1.0, 1.7, [bond(15), rush(.7, 5), smash(.85, 5)]), (.5, 1.4, [bond(14), rush(.6, 4), smash(.75, 4.5), jump(7)]), (.2, 1.1, [rush(.5, 3, 2300), smash(.7, 3.5)])], take_over=take, hand_weapon=L(BM + "/SM_Twin_Hammer"), hand_bone="hand_r", hand_offset=haft)
    rain = lambda T_, n, cd: atk("MORTAR_RAIN", T_, 24, cd, n=n, rng=750, col=(.6, .3, 1), body="Mortar"); shoot = lambda cd: atk("SHOTGUN_BURST", .55, 16, cd, n=4, rng=1600, col=(.6, .3, 1), body="Shoot")
    boss("Polluks", 3400, [(1.0, 1.9, [rain(1.2, 3, 5), shoot(4)]), (.5, 1.6, [rain(1.0, 4, 4.5), shoot(3.5), jump(8)]), (.2, 1.2, [rain(.85, 5, 3.5), shoot(3)])], take_over=take, hand_weapon=L(BM + "/SM_Twin_Cannon"), hand_bone="hand_r", hand_offset=pistol)
    # ---- Vural: the Wolf
    dive = lambda T_, cd: atk("WOLF_DIVE", T_, 44, cd, r=270, rng=6000, weak=2.2, sp=720, col=WOLF, cls=unreal.AegisWolfDive, dat=wol); stab = lambda n, cd, T_=.58: atk("BACKSTAB", T_, 30, cd, n=n, rng=3500, weak=1.6, col=WOLF, cls=unreal.AegisWolfBackstab, dat=wol); smoke = lambda n, cd: atk("WOLF_SMOKE", 1.15, 42, cd, n=n, rng=6000, weak=4.5, col=WOLF, cls=unreal.AegisWolfSmoke, dat=wol)
    run = lambda T_, cd: atk("CHARGE", T_, 36, cd, rng=2200, weak=1, sp=3000, body="Stab")
    boss("Vural", 9000, [(1.0, 1.7, [stab(1, 6), dive(1.75, 8), run(.6, 5)]), (.65, 1.5, [smoke(4, 17), stab(2, 7), dive(1.6, 8), add(4)]), (.3, 1.1, [smoke(6, 15), stab(3, 6, .5), dive(1.45, 6), run(.45, 4)])], hand_weapon=L(BM + "/SM_Wolf_Knife"), hand_bone="hand_r", hand_offset=saber)


for s_ in STEPS: globals()["step_" + s_]()
