"""GDD §7.4 / §7.5 in one place (Nebil 22.12.2026: Chapter 4 ends the story) - materials of the ocean lab and the golden floors above it.
M_OceanKit (everything solid: wet steel, lab panels, marble with veins, gold), M_OceanGlass (glass, tank liquid), M_CloudSea.
No textures: all patterns are computed. Run in the editor, PIE stopped; safe to run again."""
import unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
DIR = "/Game/Aegis/Environment/Ocean"
NOISE = r"""
struct FN { float h(float3 p) { p = frac(p * 0.1031 + 0.37); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float n(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y), lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
  float f3(float3 p) { return n(p) * 0.55 + n(p * 2.03 + 7.1) * 0.28 + n(p * 4.1 + 3.7) * 0.17; } } N;
"""
# Local position in m (large rooms are built in place, so detail stays where it is); VC.b = random per plate, VC.r = shade.
KIT = NOISE + r"""
float3 p = L * 0.01 + VC.b * 3.1 * Vary, n = normalize(Nrm), q = L * 0.01;
float mid = N.n(q * 1.9), worn = 0, chip = 0, film = 0; float2 rip = 0;
float3 c = C.rgb * (1 + (VC.b - 0.5) * Vary) * (0.86 + 0.28 * N.n(q * 0.45));
[branch] if (Vein > 0.01)   // marble: two sets of bent veins, thin and dark or gold
{
  float3 w = p * 0.55 + (float3(N.n(p * 0.8), N.n(p * 0.8 + 9), N.n(p * 0.8 + 21)) - 0.5) * 2.2 + (N.n(p * 2.6) - 0.5) * 0.5;
  float v1 = 1 - smoothstep(0.0, 0.016, abs(N.f3(w * 0.8) - 0.5)), v2 = 1 - smoothstep(0.0, 0.012, abs(N.n(w * 2.3 + 5) - 0.5));
  c = lerp(c, VeinC.rgb, saturate(v1 * smoothstep(0.35, 0.6, N.n(p * 0.5 + 3)) + v2 * 0.30 * smoothstep(0.45, 0.7, N.n(p * 0.7 + 8))) * Vein * 0.7);
}
[branch] if (Wear > 0.12)   // dirt that ran down the walls, blots, chipped paint
{
  float wall = saturate(1 - abs(n.z) * 1.6), run = smoothstep(0.52, 0.80, N.n(q * float3(5.5, 5.5, 0.5))) * wall;
  worn = saturate(run * 0.75 + smoothstep(0.46, 0.72, N.n(q * 1.1 + 4) * 0.65 + mid * 0.35) * 0.6) * Wear;
  c = lerp(c, c * Dirt.rgb, worn); chip = smoothstep(0.60, 0.70, N.n(q * 5.1) * 0.40 + N.n(q * 19) * 0.32 + N.n(q * 47) * 0.16 + mid * 0.12) * Wear * Chips * 0.85; c = lerp(c, Under.rgb, chip); film = 0.35 * run;
}
c *= 1 - 0.8 * saturate(VC.r);
[branch] if (Wet > 0.01)    // water film: puddles on floors, streaks on walls
{
  float pud = smoothstep(0.42, 0.62, N.n(q * 0.55 + 12) * 0.7 + mid * 0.3) * saturate(n.z * 1.5 - 0.4);
  film = saturate(pud + film) * Wet; c *= 1 - 0.35 * saturate(Wet * (0.4 + film));
  rip = float2(N.n(float3(q.xy * 9, T * 1.7)) - 0.5, N.n(float3(q.yx * 9 + 5, T * 1.7)) - 0.5) * pud * Wet * 0.16;
}
else { film = 0; }
float r = R + (mid - 0.5) * 0.16 * (0.3 + Wear) + worn * 0.18;
Rough = clamp(lerp(lerp(r, r * 0.55, Wet), 0.045, film), 0.04, 1.0);
Metal = lerp(M, M * 0.35, saturate(worn * 0.6)) * (1 - chip * 0.5);
Normal = normalize(float3(rip + (mid - 0.5) * Bump * (1 - film), 1));
return c;
"""
GLASS = NOISE + r"""
float f = pow(1 - saturate(abs(dot(normalize(Nrm), normalize(Cam)))), 2.6);
float3 q = L * 0.01; float smear = N.n(q * float3(1.4, 1.4, 0.5)), bub = smoothstep(0.80, 0.86, N.n(q * 14 - float3(0, 0, T * 1.6))) * Liquid;
Op = saturate(Base + f * Edge + smear * Smear + bub * 0.5);
Glow = C.rgb * (Power * (0.35 + 0.65 * smear) + bub * Power * 2.5 + f * Power);
return C.rgb;
"""
# Clouds seen from above: soft hills of light, blue in the hollows, drifting.
CLOUD = NOISE + r"""
float3 p = float3(WP.xy * 0.00011, T * 0.012) + float3(T * 0.010, 0, 0);
float h = N.f3(p) * 0.6 + N.f3(p * 3.1 + 5) * 0.28 + N.f3(p * 9.3 + 9) * 0.12;
float hx = N.f3(p + float3(0.05, 0.02, 0)) * 0.6 + N.f3((p + float3(0.05, 0.02, 0)) * 3.1 + 5) * 0.28;
float lit = saturate(0.55 + (h - 0.12 - hx * 1.0) * 3.0 + (h - 0.5) * 1.3);
return lerp(Low.rgb, High.rgb, lit) * Power;
"""
STEEL_UNDER = (0.085, 0.040, 0.020)
# colour, metallic, roughness, wear, wet, vein, vary, bump, chips, glow
KITS = {
    "Panel": ((0.60, 0.63, 0.63), 0.05, 0.34, 0.55, 0.0, 0, 0.10, 0.03, 0.15, 0), "PanelDark": ((0.055, 0.062, 0.072), 0.45, 0.40, 0.6, 0.0, 0, 0.22, 0.04, 0.25, 0),
    "Steel": ((0.13, 0.14, 0.155), 0.85, 0.42, 0.8, 0.0, 0, 0.18, 0.06, 0.6, 0), "SteelWet": ((0.085, 0.095, 0.105), 0.8, 0.46, 1.0, 1.0, 0, 0.25, 0.08, 0.9, 0),
    "HullWhite": ((0.42, 0.44, 0.44), 0.15, 0.45, 1.0, 0.8, 0, 0.10, 0.05, 0.9, 0), "Dark": ((0.012, 0.013, 0.016), 0.2, 0.7, 0.3, 0.0, 0, 0.1, 0.05, 0, 0),
    "Hazard": ((0.52, 0.27, 0.02), 0.1, 0.5, 0.9, 0.3, 0, 0.1, 0.05, 0.9, 0), "Tile": ((0.42, 0.46, 0.46), 0.0, 0.16, 0.6, 0.35, 0, 0.12, 0.015, 0, 0), "TileDark": ((0.045, 0.052, 0.060), 0.2, 0.24, 0.5, 0.4, 0, 0.3, 0.02, 0, 0),
    "Marble": ((0.72, 0.70, 0.66), 0.0, 0.10, 0.05, 0.0, 1.0, 0.07, 0.0, 0, 0), "MarbleWall": ((0.66, 0.63, 0.58), 0.0, 0.22, 0.08, 0.0, 0.8, 0.08, 0.0, 0, 0), "MarbleDark": ((0.030, 0.030, 0.036), 0.0, 0.09, 0.0, 0.0, 1.0, 0.2, 0.0, 0, 0),
    "Gold": ((0.83, 0.52, 0.17), 1.0, 0.22, 0.15, 0.0, 0, 0.06, 0.02, 0, 0), "Plaster": ((0.70, 0.68, 0.64), 0.0, 0.55, 0.1, 0.0, 0, 0.05, 0.03, 0, 0), "Soil": ((0.045, 0.030, 0.020), 0.0, 0.9, 0.5, 0.2, 0, 0.3, 0.4, 0, 0),
    "Leaf": ((0.055, 0.15, 0.035), 0.0, 0.45, 0.2, 0.0, 0, 0.7, 0.05, 0, 0), "Bark": ((0.13, 0.085, 0.05), 0.0, 0.85, 0.6, 0.0, 0, 0.4, 0.3, 0, 0), "Rubber": ((0.02, 0.02, 0.022), 0.0, 0.75, 0.3, 0.2, 0, 0.1, 0.1, 0, 0),
    "Flesh": ((0.20, 0.055, 0.045), 0.0, 0.30, 0.8, 0.5, 0, 0.4, 0.15, 0, 0), "Red": ((0.42, 0.015, 0.012), 0.1, 0.35, 0.4, 0.0, 0, 0.1, 0.03, 0.3, 0),
    "White": ((0.80, 0.92, 1.0), 0, 0.4, 0, 0, 0, 0, 0, 0, 14.0), "Purple": ((0.50, 0.10, 1.0), 0, 0.4, 0, 0, 0, 0, 0, 0, 20.0), "Toxic": ((0.25, 1.0, 0.18), 0, 0.4, 0, 0, 0, 0, 0, 0, 11.0), "Warm": ((1.0, 0.72, 0.38), 0, 0.4, 0, 0, 0, 0, 0, 0, 12.0), "RedGlow": ((1.0, 0.06, 0.03), 0, 0.4, 0, 0, 0, 0, 0, 0, 16.0),
}


def kit():
    g = Mat(DIR, "M_OceanKit"); N_ = g.node; U = unreal
    ins = dict(L=N_(U.MaterialExpressionLocalPosition), Nrm=N_(U.MaterialExpressionVertexNormalWS), VC=N_(U.MaterialExpressionVertexColor), T=N_(U.MaterialExpressionTime), C=g.vector("Color", (0.5, 0.5, 0.5, 1)), VeinC=g.vector("VeinColor", (0.20, 0.17, 0.15, 1)),
               Dirt=g.vector("Dirt", (0.42, 0.36, 0.30, 1)), Under=g.vector("Under", STEEL_UNDER + (1,)), M=g.scalar("Metallic", 0), R=g.scalar("Roughness", 0.5), Wear=g.scalar("Wear", 0.5), Wet=g.scalar("Wet", 0), Vein=g.scalar("Vein", 0), Vary=g.scalar("Vary", 0.1), Bump=g.scalar("Bump", 0.05), Chips=g.scalar("Chips", 0))
    c = g.code(KIT, F3, ins, Rough=F1, Metal=F1, Normal=F3)
    for prop, pin in ((P.MP_BASE_COLOR, "return"), (P.MP_ROUGHNESS, "Rough"), (P.MP_METALLIC, "Metal"), (P.MP_NORMAL, "Normal")): g.out(c, prop, pin)
    e = g.code("return C.rgb * G;", F3, dict(C=g.vector("Color", ()), G=g.scalar("Glow", 0))); g.out(e, P.MP_EMISSIVE_COLOR); g.m.set_editor_property("used_with_nanite", True); m = g.done(); r = {}
    for n, (c0, a, b, w, wet, vein, vary, bump, chips, glow) in KITS.items():
        r[n] = inst(DIR, "MI_Ocean_" + n, m, dict(Metallic=a, Roughness=b, Wear=w, Wet=wet, Vein=vein, Vary=vary, Bump=bump, Chips=chips, Glow=glow), dict(Color=c0, VeinColor=(0.62, 0.42, 0.15) if n == "MarbleDark" else (0.21, 0.18, 0.16)))
    return r


def glass():
    g = Mat(DIR, "M_OceanGlass", blend=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); N_ = g.node; U = unreal
    c = g.code(GLASS, F3, dict(L=N_(U.MaterialExpressionLocalPosition), Nrm=N_(U.MaterialExpressionVertexNormalWS), Cam=N_(U.MaterialExpressionCameraVectorWS), T=N_(U.MaterialExpressionTime), C=g.vector("Color", (0.5, 0.7, 0.75, 1)),
                               Base=g.scalar("Base", 0.10), Edge=g.scalar("Edge", 0.55), Smear=g.scalar("Smear", 0.10), Power=g.scalar("Power", 0.0), Liquid=g.scalar("Liquid", 0)), Op=F1, Glow=F3)
    g.out(c, P.MP_BASE_COLOR, "return"); g.out(c, P.MP_OPACITY, "Op"); g.out(c, P.MP_EMISSIVE_COLOR, "Glow"); g.out(g.scalar("Rough", 0.06)[0], P.MP_ROUGHNESS); g.out(g.scalar("Spec", 0.8)[0], P.MP_SPECULAR); m = g.done()
    A = lambda n, col, **k: inst(DIR, "MI_Ocean_" + n, m, k, dict(Color=col))
    return dict(Glass=A("Glass", (0.42, 0.55, 0.58)), GlassFloor=A("GlassFloor", (0.22, 0.42, 0.50), Base=0.34, Edge=0.5, Smear=0.22, Rough=0.12), GlassGreen=A("GlassGreen", (0.16, 0.95, 0.30), Base=0.30, Edge=0.4, Smear=0.15, Power=0.55, Liquid=1),
                Water=A("Water", (0.10, 0.30, 0.34), Base=0.62, Edge=0.35, Smear=0.1, Rough=0.03), Holo=A("Holo", (1.0, 0.68, 0.25), Base=0.10, Edge=0.3, Smear=0.1, Power=2.2))


def cloud():
    g = Mat(DIR, "M_CloudSea", shading=unreal.MaterialShadingModel.MSM_UNLIT); N_ = g.node
    c = g.code(CLOUD, F3, dict(WP=N_(unreal.MaterialExpressionWorldPosition), T=N_(unreal.MaterialExpressionTime), Low=g.vector("Low", (0.30, 0.34, 0.52, 1)), High=g.vector("High", (1.25, 0.86, 0.56, 1)), Power=g.scalar("Power", 0.75))); g.out(c, P.MP_EMISSIVE_COLOR); return g.done()


# The dome above the clouds: dawn at +X, blue on top, thin streaks of high cloud, the sun.
SKY = NOISE + r"""
float3 d = normalize(WP - CamP); float e = saturate(d.z), az = dot(normalize(float3(d.xy, 0.001)), float3(1, 0, 0)) * 0.5 + 0.5;
float3 hor = lerp(Far.rgb, Hor.rgb, pow(az, 2.0)); float3 c = lerp(hor, Zen.rgb, 1 - pow(1 - e, 3.2));
c = lerp(c, Hor.rgb * 1.25, exp(-e * 9) * pow(az, 3));
float2 u = d.xy / (e + 0.16); float s = N.f3(float3(u * float2(0.9, 2.6) + T * 0.004, 2)) * 0.7 + N.n(float3(u * float2(3, 9), 5)) * 0.3;
c = lerp(c, lerp(float3(0.75, 0.55, 0.62), float3(1.5, 0.95, 0.60), pow(az, 1.5)), smoothstep(0.52, 0.78, s) * 0.55 * smoothstep(0.02, 0.14, e));
float k = dot(d, normalize(Sun.rgb)); c += float3(1.0, 0.62, 0.30) * (pow(saturate(k), 900) * 3 + pow(saturate(k), 60) * 0.7 + pow(saturate(k), 8) * 0.22) + float3(1, 0.85, 0.6) * smoothstep(0.99965, 0.9998, k) * 30;
return c * Power;
"""


def sky():
    g = Mat(DIR, "M_DawnSky", shading=unreal.MaterialShadingModel.MSM_UNLIT); N_ = g.node; g.m.set_editor_property("is_sky", True); g.m.set_editor_property("two_sided", True)
    c = g.code(SKY, F3, dict(WP=N_(unreal.MaterialExpressionWorldPosition), CamP=N_(unreal.MaterialExpressionCameraPositionWS), T=N_(unreal.MaterialExpressionTime), Zen=g.vector("Zenith", (0.075, 0.19, 0.47, 1)), Hor=g.vector("Horizon", (1.15, 0.62, 0.30, 1)),
                                Far=g.vector("Far", (0.40, 0.44, 0.66, 1)), Sun=g.vector("SunDir", (0.985, 0.0, 0.14, 1)), Power=g.scalar("Power", 1.0))); g.out(c, P.MP_EMISSIVE_COLOR); return g.done()


def ocean_mats():
    """Name -> material of everything the kit uses (existing assets only)."""
    return {n: unreal.load_asset(DIR + "/MI_Ocean_" + n) for n in list(KITS) + ["Glass", "GlassFloor", "GlassGreen", "Water", "Holo"]}


if getattr(__import__("builtins"), "aegis_ocean", "mat") == "mat":
    kit(); glass(); cloud(); sky(); print("OCEAN MATERIALS done")
