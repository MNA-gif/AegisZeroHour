"""GDD §7.3 - canyon, dig and temple of Chapter 3: textures (ambientCG, CC0), M_Desert (rock + sand), M_Sandstone (cut stone), M_SunBeam,
M_Hologram, instances of the camp kit material, and the meshes of Tools/Content/Models/Desert.
Run in a fresh editor on the test map, PIE stopped; safe to run again. Textures are only imported when they are missing:
builtins.aegis_tex_src = folder with the unpacked ambientCG 2K-JPG archives (Rock029, Ground054). builtins.aegis_only = "mat" / "mesh"."""
import builtins, glob, unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())

DIR = "/Game/Aegis/Environment/Desert/Dig"
FBX = ROOT + "Tools/Content/Models/Desert/"
TEX = getattr(builtins, "aegis_tex_src", "")
NOISE = r"""
struct FN { float h(float3 p) { p = frac(p * 0.1031 + 0.37); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float n(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y), lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); } } N;
"""
# Layered sandstone with sand on everything that looks up; wind ripples on the sand; Flow > 0 lets it run to the middle of the actor.
DESERT = NOISE + r"""
float3 p = WP * 0.01, n = normalize(Nrm);
float big = N.n(p * 0.09 / Scale), mid = N.n(p * 0.9 / Scale), fine = N.n(p * 5.3);
// rock from two sides
float2 w = pow(abs(n.xy) + 1e-3, 4); w /= w.x + w.y;
float2 ux = float2(p.y, -p.z) / (5.1 * Scale) + p.x * 0.013, uy = float2(p.x, -p.z) / (5.1 * Scale) + p.y * 0.013;
float3 rc = Texture2DSample(RockC, RockCSampler, ux).rgb * w.x + Texture2DSample(RockC, RockCSampler, uy).rgb * w.y;
rc *= 0.75 + 0.6 * dot(Texture2DSample(RockC, RockCSampler, (ux * w.x + uy * w.y) / 5.7).rgb, 0.5);
float2 rx = Texture2DSample(RockN, RockNSampler, ux).xy, ry = Texture2DSample(RockN, RockNSampler, uy).xy;
// beds of different colour, bent a little
float bz = p.z / Scale + (big - 0.5) * 2.4 + (mid - 0.5) * 0.5;
float bed = N.h(float3(floor(bz * 0.75), 3, 7)), bed2 = N.n(float3(bz * 3.7, 0.5, 2.5)), line_ = smoothstep(0.42, 0.5, abs(frac(bz * 0.75) - 0.5));
float3 rock = rc * lerp(Red.rgb, Pale.rgb, saturate(bed * 0.75 + (bed2 - 0.5) * 0.6)) * (1 - 0.35 * line_) * (1 - 0.72 * saturate(VC.r));
rock = lerp(rock, rock * float3(0.42, 0.34, 0.33), smoothstep(0.58, 0.82, N.n(p * float3(0.8, 0.8, 0.10) / Scale)) * 0.6);   // desert varnish runs down
// sand
float2 q = p.xy; float run = 0;
if (Flow > 0.0001)
{
  float2 d = (WP.xy - Mid.xy) * 0.01; float r = length(d) + 0.05, a = atan2(d.y, d.x) + 1.4 * log(r) + Flow * 0.55;
  q = float2(log(r) * 5.0 + Flow * 0.9, a * 1.9); run = 1;
}
float2 us = q / 2.3;
float3 sc = Texture2DSample(SandC, SandCSampler, us).rgb * (0.8 + 0.4 * big);
float2 sn = Texture2DSample(SandN, SandNSampler, us).xy;
float ph = (q.x * 0.82 + q.y * 0.57) * 21 + 5.5 * N.n(float3(q * 0.7, 1)) + 1.7 * N.n(float3(q * 2.9, 4));
float calm = smoothstep(0.30, 0.62, N.n(float3(q * 0.16, 9)));
float rip = sin(ph) * 0.5 + 0.5; rip *= rip; float2 rd = float2(0.82, 0.57) * cos(ph) * calm;
float3 sand = sc * Sand.rgb * (0.90 + 0.16 * rip * calm) * (1 - run * 0.22 * smoothstep(0.4, 0.9, N.n(float3(q * 3.1, 2))));
sand = lerp(sand, sand * float3(0.80, 0.52, 0.40), smoothstep(0.52, 0.8, big * 0.7 + mid * 0.3) * 0.7);   // red dust from the cliffs
float on = saturate(smoothstep(SandLow, SandLow + 0.20, n.z + (mid - 0.5) * 0.34 + (fine - 0.5) * 0.12) * (1 - 0.8 * smoothstep(0.35, 0.8, VC.r)) + VC.g * smoothstep(0.30, 0.62, n.z + (fine - 0.5) * 0.2));
Color = lerp(rock, sand, on);
float near_ = saturate(1 - Depth / 4500), far_ = saturate(1 - Depth / 50000);
float3 nr = n + (float3(0, rx.x, -rx.y) * w.x + float3(ry.x, 0, -ry.y) * w.y) * 1.2;
float3 ns = n + float3(sn.x, -sn.y, 0) * 0.35 * near_ - float3(rd * 0.20 * near_, 0);
Normal = normalize(lerp(n, lerp(nr, ns, on), 0.2 + 0.8 * far_));
float glint = step(0.9972, N.h(floor(p * 170))) * on * saturate(1 - Depth / 900);
Rough = lerp(0.80 + 0.12 * mid, 0.90, on) - glint * 0.6; Spec = 0.26 + glint * 0.6;
return Color * Glow;
"""
# Cut stone: every block has its own tint (vertex colour B), soot (R), sand in the joints and on ledges (G).
STONE = NOISE + r"""
float3 n = normalize(Nrm), p = WP * 0.01;
float3 c = Texture2DSample(RockC, RockCSampler, UV + VC.b * 3.7).rgb; float l = dot(c, 0.40);
float3 far = Texture2DSample(RockC, RockCSampler, UV * 0.23 + VC.b).rgb;
float3 base = lerp(Dark.rgb, Light.rgb, saturate(0.15 + VC.b * 0.62 + (l - 0.25) * 1.5)) * (0.72 + 0.9 * dot(far, 0.45));
float fine = N.n(p * 7.1), mid = N.n(p * 1.3);
base = lerp(base, base * float3(0.36, 0.28, 0.26), smoothstep(0.55, 0.85, N.n(p * float3(1.7, 1.7, 0.22))) * Grime);
base *= 1 - 0.78 * saturate(VC.r);
float up = smoothstep(0.55, 0.9, n.z + (mid - 0.5) * 0.4);
float dust = saturate(up * SandOn * smoothstep(0.30, 0.72, N.n(p * 0.55) + (fine - 0.5) * 0.3 + VC.g * 0.8) + VC.g * smoothstep(0.35, 0.7, fine * 0.5 + mid * 0.5) * 0.65);
float3 sand = Texture2DSample(SandC, SandCSampler, p.xy / 2.3).rgb * Sand.rgb;
float2 nn = Texture2DSample(RockN, RockNSampler, UV + VC.b * 3.7).xy;
Normal = normalize(float3(nn * Bump * (1 - 0.7 * dust), 1));
Rough = lerp(0.70 + 0.2 * fine - 0.12 * up, 0.92, dust); Spec = 0.3;
return lerp(base, sand, dust);
"""
# Light that hangs in the dusty air: soft at the edges (fresnel), dust drifting through.
BEAM = NOISE + r"""
float f = pow(saturate(abs(dot(normalize(Nrm), normalize(Cam)))), Soft);
float d = N.n(WP * 0.021 + float3(T * 0.12, T * 0.05, -T * 0.09)) * 0.6 + N.n(WP * 0.06 + float3(-T * 0.2, T * 0.1, T * 0.14)) * 0.4;
return Color.rgb * f * (0.55 + 0.75 * d) * Power * saturate(Depth / 160);
"""
# Blue light picture: scan lines, flicker, torn rows. Bad = how broken it is.
HOLO = NOISE + r"""
float row = floor(WP.z * 0.35); float tear = step(1 - Bad * 0.16, N.h(float3(row, floor(T * 9), 1)));
float scan = 0.62 + 0.38 * sin(WP.z * 2.1 - T * 9), rim = pow(1 - saturate(abs(dot(normalize(Nrm), normalize(Cam)))), 1.6);
float drop = 1 - Bad * 0.75 * step(0.72, N.h(float3(floor(T * 13), 5, 2)));
return Color.rgb * Power * (0.18 + 0.95 * rim) * scan * drop * (1 + 2.2 * tear);
"""
PAINT, STEEL = (0.42, 0.21, 0.028), (0.16, 0.15, 0.145)
# colour, metallic, roughness, wear, cover (sand), glow
KITS = {"Canvas": ((0.40, 0.33, 0.225), 0.0, 0.94, 0.45, 0.55, 0), "Paint": (PAINT, 0.15, 0.55, 0.9, 0.9, 0), "Steel": (STEEL, 0.75, 0.5, 0.8, 0.8, 0), "Concrete": ((0.25, 0.235, 0.215), 0.0, 0.86, 0.35, 0.8, 0), "Glow": ((0.72, 0.90, 1.0), 0.0, 0.4, 0.0, 0.0, 9.0),
        "Wood": ((0.17, 0.105, 0.06), 0.0, 0.85, 0.6, 0.6, 0), "Rubber": ((0.03, 0.028, 0.026), 0.0, 0.85, 0.3, 0.7, 0), "Gold": ((0.62, 0.36, 0.085), 1.0, 0.36, 0.5, 0.25, 0),
        "Hull": ((0.035, 0.042, 0.050), 0.3, 0.48, 0.5, 0.0, 0), "Case": ((0.20, 0.21, 0.225), 0.35, 0.45, 0.7, 0.35, 0), "Mirror": ((0.95, 0.78, 0.46), 1.0, 0.07, 0.0, 0.0, 0), "Hot": ((1.0, 0.30, 0.05), 0.0, 0.4, 0.0, 0.0, 22.0), "Inside": ((0.10, 0.098, 0.094), 0.0, 0.8, 0.3, 0.45, 0)}


def load_textures():
    r = {}
    for a, key in (("Rock029", "Rock"), ("Ground054", "Sand")):
        for q in ("Color", "NormalDX"):
            r[key + q[0]] = texture(DIR + "/Textures", "T_%s_%s" % (a, "Color" if q == "Color" else "Normal"), "%s/%s/%s_2K-JPG_%s.jpg" % (TEX, a, a, q), "color" if q == "Color" else "normal")
    return r


def desert(t):
    g = Mat(DIR, "M_Desert", tangent_space_normal=False); N_ = g.node
    ins = dict(WP=N_(unreal.MaterialExpressionWorldPosition), Nrm=N_(unreal.MaterialExpressionVertexNormalWS), VC=N_(unreal.MaterialExpressionVertexColor), Depth=N_(unreal.MaterialExpressionPixelDepth), Mid=N_(unreal.MaterialExpressionActorPositionWS),
               RockC=g.tex("RockC", t["RockC"]), RockN=g.tex("RockN", t["RockN"], "normal"), SandC=g.tex("SandC", t["SandC"]), SandN=g.tex("SandN", t["SandN"], "normal"),
               Red=g.vector("Red", (1.35, 0.62, 0.42, 1)), Pale=g.vector("Pale", (2.1, 1.35, 0.95, 1)), Sand=g.vector("Sand", (1.55, 1.05, 0.62, 1)),
               Scale=g.scalar("Scale", 1), SandLow=g.scalar("SandLow", 0.55), Flow=g.scalar("Flow", 0), Glow=g.scalar("Glow", 0))
    c = g.code(DESERT, F3, ins, Color=F3, Normal=F3, Rough=F1, Spec=F1)
    for prop, pin in ((P.MP_EMISSIVE_COLOR, "return"), (P.MP_BASE_COLOR, "Color"), (P.MP_NORMAL, "Normal"), (P.MP_ROUGHNESS, "Rough"), (P.MP_SPECULAR, "Spec")):
        g.out(c, prop, pin)
    g.m.set_editor_property("used_with_nanite", True); g.m.set_editor_property("used_with_instanced_static_meshes", True); m = g.done()
    return dict(Rock=inst(DIR, "MI_Desert", m), Far=inst(DIR, "MI_Desert_Mesas", m, dict(Scale=26, SandLow=0.62)), Flow=inst(DIR, "MI_Desert_Flow", m, dict(Flow=0.01)), Tunnel=inst(DIR, "MI_Desert_Tunnel", m, dict(SandLow=0.7)))


def stone(t):
    g = Mat(DIR, "M_Sandstone"); N_ = g.node
    ins = dict(WP=N_(unreal.MaterialExpressionWorldPosition), Nrm=N_(unreal.MaterialExpressionVertexNormalWS), VC=N_(unreal.MaterialExpressionVertexColor), UV=N_(unreal.MaterialExpressionTextureCoordinate),
               RockC=g.tex("RockC", t["RockC"]), RockN=g.tex("RockN", t["RockN"], "normal"), SandC=g.tex("SandC", t["SandC"]),
               Dark=g.vector("Dark", (0.17, 0.060, 0.034, 1)), Light=g.vector("Light", (0.44, 0.22, 0.125, 1)), Sand=g.vector("Sand", (1.55, 1.05, 0.62, 1)), Grime=g.scalar("Grime", 0.55), SandOn=g.scalar("SandOn", 1), Bump=g.scalar("Bump", 1.3))
    c = g.code(STONE, F3, ins, Normal=F3, Rough=F1, Spec=F1)
    for prop, pin in ((P.MP_BASE_COLOR, "return"), (P.MP_NORMAL, "Normal"), (P.MP_ROUGHNESS, "Rough"), (P.MP_SPECULAR, "Spec")):
        g.out(c, prop, pin)
    g.m.set_editor_property("used_with_nanite", True); g.m.set_editor_property("used_with_instanced_static_meshes", True); m = g.done()
    return dict(Stone=inst(DIR, "MI_Sandstone", m), Tomb=inst(DIR, "MI_Sandstone_Tomb", m, dict(Grime=0.85, SandOn=0.7), dict(Dark=(0.095, 0.045, 0.030), Light=(0.27, 0.155, 0.10))), Out=inst(DIR, "MI_Sandstone_Outside", m, dict(Grime=0.4), dict(Dark=(0.24, 0.085, 0.045), Light=(0.52, 0.27, 0.15))))


def light_mats():
    U_, A_ = unreal.MaterialShadingModel.MSM_UNLIT, unreal.BlendMode.BLEND_ADDITIVE
    g = Mat(DIR, "M_SunBeam", blend=A_, shading=U_, two_sided=True); N_ = g.node
    c = g.code(BEAM, F3, dict(WP=N_(unreal.MaterialExpressionWorldPosition), Nrm=N_(unreal.MaterialExpressionVertexNormalWS), Cam=N_(unreal.MaterialExpressionCameraVectorWS), T=N_(unreal.MaterialExpressionTime), Depth=N_(unreal.MaterialExpressionPixelDepth),
                              Color=g.vector("Color", (1.0, 0.66, 0.26, 1)), Soft=g.scalar("Soft", 2.6), Power=g.scalar("Power", 0.5)))
    g.out(c, P.MP_EMISSIVE_COLOR); b = g.done(); inst(DIR, "MI_SunBeam_Mirror", b, dict(Power=0.62, Soft=2.6)); inst(DIR, "MI_SunBeam_Shaft", b, dict(Power=0.055, Soft=2.4))
    g = Mat(DIR, "M_Hologram", blend=A_, shading=U_, two_sided=True); N_ = g.node
    c = g.code(HOLO, F3, dict(WP=N_(unreal.MaterialExpressionWorldPosition), Nrm=N_(unreal.MaterialExpressionVertexNormalWS), Cam=N_(unreal.MaterialExpressionCameraVectorWS), T=N_(unreal.MaterialExpressionTime),
                              Color=g.vector("Color", (0.22, 0.62, 1.0, 1)), Power=g.scalar("Power", 1.6), Bad=g.scalar("Bad", 0.15)))
    g.out(c, P.MP_EMISSIVE_COLOR); g.m.set_editor_property("used_with_skeletal_mesh", True); h = g.done(); inst(DIR, "MI_Hologram_Broken", h, dict(Bad=1.0, Power=2.0))


def materials():
    t = load_textures(); r = desert(t); s = stone(t); light_mats(); m = unreal.load_asset("/Game/Aegis/Environment/Arctic/Glacier/M_CampKit")
    k = {n: inst(DIR, "MI_Dig_" + n, m, dict(Metallic=a, Roughness=b, Wear=w, Cover=d, Glow=e), dict(Color=c0, CoverTint=(1.55, 1.05, 0.62)), dict(CoverC=t["SandC"])) for n, (c0, a, b, w, d, e) in KITS.items()}
    return r, s, k


def meshes():
    L = lambda n: unreal.load_asset(DIR + "/" + n)
    k = {n: L("MI_Dig_" + n) for n in KITS}
    for f in sorted(glob.glob(FBX + "SM_*.fbx")):
        n = os.path.basename(f)[:-4]; only = getattr(builtins, "aegis_meshes", None)
        if only and not any(o in n for o in only):
            continue
        s = dict(k); s["Rock"] = L("MI_Desert_Mesas" if "Mesas" in n or n == "SM_Pit_Chasm" else "MI_Desert_Flow" if ("Funnel" in n or "Sand_Pool" in n) else "MI_Desert")
        s["Stone"] = L("MI_Sandstone_Outside" if n in ("SM_Temple_Facade", "SM_Temple_Pyramid") or n.startswith(("SM_DW_Ruin", "SM_DW_Obelisk", "SM_DW_Colossus", "SM_DW_Guardian", "SM_DW_Gantry")) else "MI_Sandstone_Tomb" if "Catacombs" in n or "Sarcophagus" in n else "MI_Sandstone")
        if n.startswith("SM_Boat"): s["Paint"] = k["Hull"]
        if n.startswith("SM_Vault") or n == "SM_Holo_Table": s["Paint"] = k["Case"]
        if n == "SM_Temple_MirrorDisc": s["Steel"] = k["Mirror"]
        if n == "SM_Temple_EyeIris": s["Glow"] = k["Hot"]
        if n == "SM_Pit_Cooler": s["Glow"] = k["Hot"]
        if n in ("SM_Temple_Server", "SM_Temple_Records", "SM_Temple_Vault", "SM_Temple_ServerCore", "SM_Temple_Rack"): s["Concrete"] = k["Concrete"]
        if n == "SM_Beam_Tube": s["Glow"] = L("MI_SunBeam_Mirror")
        far = "Mesas" in n or "Pyramid" in n; moves = n in ("SM_Dig_DrillBit", "SM_Pool_Drill", "SM_Beam_Tube", "SM_Pit_Cooler", "SM_Sand_Pool", "SM_Sand_Funnel", "SM_Sand_Funnel_Big", "SM_Temple_EyeIris")
        mesh(DIR, n, f, s, nanite=not moves and n not in ("SM_Boat_Attack", "SM_Vault_Lid", "SM_Holo_Table"), collision="none" if "Mesas" in n or n == "SM_Beam_Tube" else "none" if n in ("SM_DW_Banner", "SM_DW_Shrub", "SM_DW_Lamps", "SM_DW_Cables") else "box" if n == "SM_Pit_Cooler" else "complex")


def run():
    o = getattr(builtins, "aegis_only", "")
    if o != "mesh": materials()
    if o != "mat": meshes()
    print("DESERT KIT done")


run()
