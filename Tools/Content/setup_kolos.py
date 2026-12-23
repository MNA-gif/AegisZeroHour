"""GDD §21.9 KOLOS (Karahan 23.12.2026) - materials, meshes, sounds and data of the colossus of Chapter 3.
Meshes: Tools/Content/Models/Kolos/build_kolos.py (Blender, about 1 minute) writes the FBX files; FBX_DIR = where they lie.
Vertex colour: R = edge, G = cavity, B = grey per solid. Custom primitive data: 0 = heat, 1 = sand that still lies on him, 2 = soot and damage.
Steps: mat, mesh, fx, sound, data (STEPS = which ones to run). Needs DA_PuffFX (setup_puffs.py)."""
import unreal, json, os
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
KF = "/Game/Aegis/Characters/Bosses/Kolos"; KM = KF + "/Materials"; PT = "/Game/Aegis/Environment/Port/Textures/"; DT = "/Game/Aegis/Environment/Desert/Dig/Textures/"
STEPS = globals().get("STEPS", ("mat", "mesh", "fx", "sound", "data")); FBX_DIR = globals().get("FBX_DIR", ROOT + "Saved/Kolos/")
LAYOUT = json.load(open(ROOT + "Tools/Content/Models/Kolos/kolos_layout.json"))
NOISE = """
struct FN { float H(float3 p) { p = frac(p * 0.3183099 + float3(.71, .113, .419)); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
 float N(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
  return lerp(lerp(lerp(H(i), H(i + float3(1,0,0)), f.x), lerp(H(i + float3(0,1,0)), H(i + float3(1,1,0)), f.x), f.y), lerp(lerp(H(i + float3(0,0,1)), H(i + float3(1,0,1)), f.x), lerp(H(i + float3(0,1,1)), H(i + 1), f.x), f.y), f.z); }
 float F(float3 p) { return N(p) * .5 + N(p * 2.03 + 7.1) * .25 + N(p * 4.1 + 3.3) * .125 + N(p * 8.3 + 1.7) * .125; } } n;
"""


def cpd(m, name, i, v=0.0): return (m.ex(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=v, use_custom_primitive_data=True, primitive_data_index=i), "")


def build_metal():
    m = Mat(KM, "M_Kolos", tangent_space_normal=False, used_with_nanite=True)
    lp = m.ex(unreal.MaterialExpressionPreSkinnedPosition); vi = m.ex(unreal.MaterialExpressionVertexInterpolator); assert MEL.connect_material_expressions(lp, "", vi, "")
    ln = m.ex(unreal.MaterialExpressionPreSkinnedNormal); vj = m.ex(unreal.MaterialExpressionVertexInterpolator); assert MEL.connect_material_expressions(ln, "", vj, "")
    vc = m.ex(unreal.MaterialExpressionVertexColor)
    ins = dict(P=(vi, ""), LN=(vj, ""), R=(vc, "R"), G=(vc, "G"), B=(vc, "B"), NW=m.node(unreal.MaterialExpressionVertexNormalWS), W=m.node(unreal.MaterialExpressionWorldPosition),
               Color=m.vector("Color", (.05, .045, .04, 1)), Edge=m.vector("EdgeColor", (.3, .25, .2, 1)), Metal=m.scalar("Metallic", .8), Rough=m.scalar("Roughness", .5), Wear=m.scalar("Wear", 1), Rust=m.scalar("Rust", .6), Detail=m.scalar("DetailSize", 420), Bump=m.scalar("Bump", 1),
               TexMix=m.scalar("TexMix", .5), RustColor=m.vector("RustColor", (.20, .062, .020, 1)), SandColor=m.vector("SandColor", (.52, .30, .135, 1)), TC=m.tex("DetailColor", unreal.load_asset(PT + "T_Rust009_BaseColor")), TN=m.tex("DetailNormal", unreal.load_asset(PT + "T_Rust009_Normal"), "normal"),
               Heat=cpd(m, "Heat", 0), Sand=cpd(m, "Sand", 1), Soot=cpd(m, "Soot", 2), T=m.node(unreal.MaterialExpressionTime))
    c = m.code(NOISE + """
float3 q = P * .01; float big = n.F(q * .22 + B * 9), mid = n.F(q * .9 + 11.3), fine = n.F(q * 4.2 + 3.7);
float3 w = pow(abs(LN), 4); w /= dot(w, 1); float3 u = P / Detail;
float3 tx = Texture2DSample(TC, TCSampler, u.yz).rgb * w.x + Texture2DSample(TC, TCSampler, u.xz).rgb * w.y + Texture2DSample(TC, TCSampler, u.xy).rgb * w.z; float lum = dot(tx, float3(.3, .5, .2));
float3 nx = UnpackNormalMap(Texture2DSample(TN, TNSampler, u.yz)), ny = UnpackNormalMap(Texture2DSample(TN, TNSampler, u.xz)), nz = UnpackNormalMap(Texture2DSample(TN, TNSampler, u.xy));
// forged skin: dents of the hammer, rust that starts in the corners and runs down in streaks
float streak = n.F(float3(P.x * .035, P.y * .035, P.z * .0022) + B * 4); float cav = saturate(G);
float rust = saturate(smoothstep(.46, .66, big * .62 + mid * .38 + cav * .30 + (streak - .5) * .55) * Rust); rust = saturate(rust + smoothstep(.55, .72, streak) * Rust * .45);
float wear = saturate(R * 1.5 * smoothstep(.34, .56, mid * .6 + fine * .4)) * Wear * (1 - rust * .45);
float3 col = Color.rgb * (.72 + .5 * B) * (.75 + .5 * mid); col *= lerp(1, saturate(.35 + lum * 1.9), TexMix);
col = lerp(col, RustColor.rgb * (.45 + 1.5 * lum) * (.7 + .6 * fine), rust * .85); col = lerp(col, Edge.rgb * (.8 + .4 * fine), wear); col *= lerp(1, .16, cav * cav * .9 + cav * .1);
rough = saturate(Rough + rust * .34 - wear * .20 + (fine - .47) * .30 + cav * .2 + (lum - .4) * .2); metal = saturate(Metal * (1 - rust * .85) * (1 - cav * .4) + wear * .6 * step(.05, Metal));
// soot of the fight, sand that lay on him for ages (it slides off when he wakes)
float3 N0 = normalize(NW); float so = saturate(Soot * smoothstep(.30, .62, big + (1 - Soot) * -.1 + .2 * Soot)); col = lerp(col, col * .12 + .004, so); rough = lerp(rough, .8, so);
float lie = saturate((N0.z - .30 + (n.F(W * .006) - .5) * .9 + cav * .45) * 2.2) * saturate(Sand * 1.25 - (1 - n.F(W * .011)) * (1 - Sand)); lie = max(lie, saturate(Sand - .35) * smoothstep(.50, .62, n.F(float3(W.xy * .012, W.z * .0025))) * .55);
col = lerp(col, SandColor.rgb * (.75 + .5 * n.F(W * .05)), lie); rough = lerp(rough, .95, lie); metal *= 1 - lie;
// heat: only the deep seams glow, dark red first; the skin itself never lights up
float glow = pow(saturate(Heat), 1.5) * smoothstep(.35, .95, cav) * smoothstep(.30, .62, big * .5 + mid * .5) * (.8 + .2 * sin(T * 5 + big * 20)); em = float3(1, .05 + .10 * Heat * Heat, .006) * glow * 3.2 * (1 - lie * .7);
ao = 1 - cav * .8;
float3 d = float3(nx.z * 0 + (ny.x * w.y + nz.x * w.z), nx.x * w.x + nz.y * w.z, nx.y * w.x + ny.y * w.y); float e = .06; float3 r = q * 1.35 + B * 3; float h = n.N(r);
float3 dent = float3(n.N(r + float3(e,0,0)) - h, n.N(r + float3(0,e,0)) - h, n.N(r + float3(0,0,e)) - h) / e; float3 g = (dent * .13 - d * .55 * (.4 + rust)) * Bump * (1 - lie * .7);
float3 gw = TransformLocalVectorToWorld(Parameters, g); gw *= length(g) / max(length(gw), 1e-5); gw -= N0 * dot(gw, N0); nrm = normalize(N0 - gw);
return max(col, 0);
""", F3, ins, rough=F1, metal=F1, ao=F1, nrm=F3, em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_ROUGHNESS, "rough"); m.out(c, P.MP_METALLIC, "metal"); m.out(c, P.MP_AMBIENT_OCCLUSION, "ao"); m.out(c, P.MP_NORMAL, "nrm"); m.out(c, P.MP_EMISSIVE_COLOR, "em")
    return m.done()


def build_fire():
    """furnace, core, eyes: dark when cold (Heat 0), a boiling bed of embers when hot"""
    m = Mat(KM, "M_KolosFire", tangent_space_normal=False, used_with_nanite=True)
    lp = m.ex(unreal.MaterialExpressionPreSkinnedPosition); vi = m.ex(unreal.MaterialExpressionVertexInterpolator); assert MEL.connect_material_expressions(lp, "", vi, "")
    c = m.code(NOISE + """
float3 q = P * Size * .01; float a = n.F(q + float3(0, T * .22, -T * .9)), b = n.F(q * 2.3 + a * 1.7 + float3(T * .3, 0, -T * 1.6)); float k = lerp(1, smoothstep(.25, .75, a * .55 + b * .45) * 1.7, Boil);
float h = saturate(Heat); em = lerp(Color.rgb, Hot.rgb, saturate(k * h - .55)) * k * Glow * (h * h + max(0, Heat - 1) * 1.6); return float3(.012, .010, .009);
""", F3, dict(P=(vi, ""), T=m.node(unreal.MaterialExpressionTime), Color=m.vector("Color", (1, .10, .012, 1)), Hot=m.vector("Hot", (1, .42, .09, 1)), Glow=m.scalar("Glow", 9), Size=m.scalar("Size", 1), Boil=m.scalar("Boil", 1), Heat=cpd(m, "Heat", 0)), em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_EMISSIVE_COLOR, "em"); r = m.scalar("Roughness", .45); m.out(r[0], P.MP_ROUGHNESS)
    return m.done()


LOOK = {"Iron": dict(Color=(.060, .052, .046), EdgeColor=(.34, .28, .23), Metallic=.85, Roughness=.50, Rust=.62), "Brass": dict(Color=(.46, .265, .085), EdgeColor=(.85, .60, .28), Metallic=1.0, Roughness=.36, Rust=.16, TexMix=.55, RustColor=(.035, .075, .055)),
        "Steel": dict(Color=(.36, .355, .35), EdgeColor=(.7, .69, .66), Metallic=1.0, Roughness=.22, Rust=.10, TexMix=.3, Bump=.25), "Dark": dict(Color=(.016, .014, .013), EdgeColor=(.09, .075, .06), Metallic=.6, Roughness=.62, Rust=.35, Wear=.5),
        "Stone": dict(Color=(.34, .135, .066), EdgeColor=(.50, .245, .135), Metallic=0.0, Roughness=.90, Rust=0.0, Wear=.45, TexMix=.95, Bump=1.6, DetailSize=360, rock=True)}


def step_mat():
    b, f = build_metal(), build_fire(); out = {}
    for n, v in LOOK.items():
        v = dict(v); rock = v.pop("rock", False); vec = {k: v.pop(k) for k in list(v) if isinstance(v[k], tuple)}
        out[n] = inst(KM, "MI_Kolos_" + n, b, v, vec, dict(DetailColor=unreal.load_asset(DT + "T_Rock029_Color"), DetailNormal=unreal.load_asset(DT + "T_Rock029_Normal")) if rock else {})
    out["Fire"] = inst(KM, "MI_Kolos_Fire", f, dict(Glow=9), {}); out["Eye"] = inst(KM, "MI_Kolos_Eye", f, dict(Glow=30, Boil=.35, Size=2), dict(Color=(1, .012, .006), Hot=(1, .16, .07)))
    print("KOLOS materials", len(out))


def step_mesh(names=None):
    ms = {n: unreal.load_asset(KM + "/MI_Kolos_" + n) for n in ("Iron", "Brass", "Steel", "Dark", "Stone", "Fire", "Eye")}
    for f in sorted(os.listdir(FBX_DIR)):
        n = f[:-4]
        if not f.endswith(".fbx") or (names and n.replace("SM_Kolos_", "") not in names): continue
        mesh(KF + "/Meshes", n, FBX_DIR + f, ms, nanite=True, collision="complex")


def local_pos(m):
    p = m.ex(unreal.MaterialExpressionPreSkinnedPosition); v = m.ex(unreal.MaterialExpressionVertexInterpolator); assert MEL.connect_material_expressions(p, "", v, ""); return (v, "")


def step_fx():
    """shock ring, eye beam, shadow under a fist, burnt ground"""
    B, S, D = unreal.BlendMode, unreal.MaterialShadingModel, unreal.MaterialDomain; noise = unreal.load_asset("/Game/Aegis/Effects/Puffs/T_PuffNoise")
    # ring: a low wall of dust with a burning foot, the part that hurts
    m = Mat(KM, "M_KolosRing", blend=B.BLEND_TRANSLUCENT, shading=S.MSM_UNLIT, two_sided=True)
    c = m.code("""
float ang = atan2(P.y, P.x) / 6.28318; float R = max(Rad, 100); float n = max(6, round(R / 220)); float2 q = float2(ang * n, P.z * .009);
float a = Texture2DSample(X, XSampler, q * float2(.5, .8) + float2(0, -T * .55)).r, b = Texture2DSample(X, XSampler, q * float2(1.7, 1.6) + float2(T * .12, -T * 1.1)).b; float h = saturate(P.z / 100);
float body = smoothstep(h * .95, h * .95 + .30, a * .75 + b * .45); float foot = pow(saturate(1 - h * 2.1), 3) * (.55 + .75 * b); float rim = pow(saturate(1 - h * 7), 2);
A = saturate(body * .62 * (1 - h) + foot * .8 + rim) * saturate(L * 1.4); return lerp(Dust.rgb * (.35 + .5 * a), Hot.rgb, saturate(foot * 1.1 + rim)) + Hot.rgb * rim * 1.8;
""", F3, dict(P=local_pos(m), T=m.node(unreal.MaterialExpressionTime), X=m.tex("Noise", noise, "mask"), L=cpd(m, "Life", 0, 1), Rad=cpd(m, "Radius", 1, 600),
                  Dust=m.vector("Dust", (.60, .34, .17, 1), "RGBA"), Hot=m.vector("Hot", (9.0, 2.3, .35, 1), "RGBA")), A=F1)
    f = m.ex(unreal.MaterialExpressionDepthFade, fade_distance_default=12.0); assert MEL.connect_material_expressions(c, "A", f, "Opacity") or MEL.connect_material_expressions(c, "A", f, "InOpacity")
    m.out(c, P.MP_EMISSIVE_COLOR); m.out(f, P.MP_OPACITY); m.done()
    # beam: white core, red sheath that tears along it
    m = Mat(KM, "M_KolosBeam", blend=B.BLEND_ADDITIVE, shading=S.MSM_UNLIT)
    c = m.code("""
float f = saturate(dot(normalize(N), normalize(V))); float z = W.z * .001 + W.x * .0007; float ang = atan2(P.y, P.x) / 6.28318;
float a = Texture2DSample(X, XSampler, float2(ang * 2, dot(W, float3(.0006, .0006, .0009)) + T * 2.6)).r, b = Texture2DSample(X, XSampler, float2(ang * 3 + T * .4, dot(W, float3(.0015, .0012, .0018)) + T * 4.4)).b;
float core = smoothstep(.74, .97, f + (a - .5) * .12), sheath = pow(f, 1.6) * (.30 + 1.1 * a * b); return Hot.rgb * core + Glow.rgb * sheath * (.85 + .15 * sin(T * 70));
""", F3, dict(P=local_pos(m), W=m.node(unreal.MaterialExpressionWorldPosition), N=m.node(unreal.MaterialExpressionVertexNormalWS), V=m.node(unreal.MaterialExpressionCameraVectorWS),
                  T=m.node(unreal.MaterialExpressionTime), X=m.tex("Noise", noise, "mask"), Hot=m.vector("Hot", (34, 20, 12, 1), "RGBA"), Glow=m.vector("Glow", (16, 1.1, .25, 1), "RGBA")))
    m.out(c, P.MP_EMISSIVE_COLOR); m.done()
    m = Mat(KM, "M_KolosShadow", blend=B.BLEND_TRANSLUCENT, domain=D.MD_DEFERRED_DECAL)
    c = m.code("float2 u = UV * 2 - 1; float r = length(u); return smoothstep(1, .35, r) * .82;", F1, dict(UV=m.node(unreal.MaterialExpressionTextureCoordinate)))
    k = m.ex(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(.012, .007, .004, 1)); m.out(k, P.MP_BASE_COLOR); m.out(c, P.MP_OPACITY); m.done()
    m = Mat(KM, "M_KolosBurn", blend=B.BLEND_TRANSLUCENT, domain=D.MD_DEFERRED_DECAL)
    c = m.code("""
float2 u = UV * 2 - 1; float r = length(u); float a = Texture2DSample(X, XSampler, UV * .5 + O.xy * .0007).r, b = Texture2DSample(X, XSampler, UV * 1.1 + O.yx * .0009).b;
float k = smoothstep(.95, .35, r + (a - .5) * .7); float heat = saturate((Life - .45) * 2.2); Em = float3(11, 1.7, .15) * k * pow(b, 2.5) * heat * heat * 2; A = saturate(k * .9) * saturate(Life * 2.5); return float3(.012, .009, .008) * (1 + a);
""", F3, dict(UV=m.node(unreal.MaterialExpressionTextureCoordinate), O=m.node(unreal.MaterialExpressionActorPositionWS), X=m.tex("Noise", noise, "mask"), Life=m.node(unreal.MaterialExpressionDecalLifetimeOpacity)), A=F1, Em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_OPACITY, "A"); m.out(c, P.MP_EMISSIVE_COLOR, "Em"); r = m.ex(unreal.MaterialExpressionConstant, r=.9); m.out(r, P.MP_ROUGHNESS); m.done()


SND = "/Game/Aegis/Audio/SFX/Ch3/Kolos"; MUS = "/Game/Aegis/Audio/Music"; MIX = "/Game/Aegis/Audio/Mix/"


def step_sound():
    """Tools/Content/Audio/Kolos (make_kolos_sfx.py) and the two pieces of music (Karahan's own, ../ beside the project)"""
    import glob
    jobs = [(SND, os.path.basename(f)[:-4], f, "SC_World", f.endswith("_Loop.wav")) for f in sorted(glob.glob(ROOT + "Tools/Content/Audio/Kolos/*.wav"))]
    jobs += [(MUS, "MUS_Kolos_Awakening", ROOT + "../Colossal War Horn.mp3", "SC_Music", False), (MUS, "MUS_Kolos_Battle", ROOT + "../BOSS3SONG.mp3", "SC_Music", True)]
    for folder, name, file, cls, loop in jobs:
        if not os.path.exists(file): print("NO FILE", file); continue
        w = imp(folder, name, file); w.set_editor_property("sound_class_object", unreal.load_asset(MIX + cls)); w.set_editor_property("looping", loop); EAL.save_loaded_asset(w); print("SOUND", name, round(w.get_editor_property("duration"), 2))


exec(open(ROOT + "Tools/Content/kolos_moves.py", encoding="utf-8").read())
if "mat" in STEPS: step_mat()
if "mesh" in STEPS: step_mesh(globals().get("ONLY"))
if "fx" in STEPS: step_fx()
if "sound" in STEPS: step_sound()
if "data" in STEPS: step_data()
