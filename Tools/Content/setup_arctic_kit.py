"""GDD §7.2, §19.8 - glacier and camp of Chapter 2: textures (ambientCG, CC0), M_Glacier, M_CampKit, their instances, the meshes of
Tools/Content/Models/Arctic. Run in the editor, PIE stopped; safe to run again. Textures are only imported when they are missing:
builtins.aegis_tex_src = folder with the unpacked ambientCG 2K-JPG archives (Snow010A, Ice004, Rock035)."""
import builtins, unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())

DIR = "/Game/Aegis/Environment/Arctic/Glacier"
FBX = ROOT + "Tools/Content/Models/Arctic/"
TEX = getattr(builtins, "aegis_tex_src", "")
# Snow lies on what looks up, ice shows on what stands; blue where the ice is deep (vertex colour R), rock through it on the mountains.
GLACIER = r"""
struct FN { float h(float3 p) { p = frac(p * 0.1031 + 0.37); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float n(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y), lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); } } N;
float3 p = WP * 0.01, n = normalize(Nrm);
float big = N.n(p * 0.23), mid = N.n(p * 1.7);
// snow, two scales so that nothing repeats
float2 us = p.xy / (3.1 * Scale), us2 = float2(p.y, -p.x) / (11.7 * Scale);
float3 sc = Texture2DSample(SnowC, SnowCSampler, us).rgb * lerp(1.0, Texture2DSample(SnowC, SnowCSampler, us2).rgb * 1.25, 0.6);
float2 sn = Texture2DSample(SnowN, SnowNSampler, us).xy + 0.7 * Texture2DSample(SnowN, SnowNSampler, us2).xy;
// ice (or rock), projected from the two sides
float2 w = pow(abs(n.xy) + 1e-3, 4); w /= w.x + w.y;
float2 ux = float2(p.y, -p.z) / (4.3 * Scale) + p.x * 0.013, uy = float2(p.x, -p.z) / (4.3 * Scale) + p.y * 0.013;
float3 ic = Texture2DSample(IceC, IceCSampler, ux).rgb * w.x + Texture2DSample(IceC, IceCSampler, uy).rgb * w.y;
float2 ix = Texture2DSample(IceN, IceNSampler, ux).xy, iy = Texture2DSample(IceN, IceNSampler, uy).xy;
float lum = dot(ic, 0.34);
float deep = saturate(VC.r + (0.42 - lum) * 0.9 + (big - 0.5) * 0.35);
float band = smoothstep(0.35, 0.9, sin(p.z * 5.1 + big * 9 + mid * 1.3) * 0.5 + 0.5);
float3 ice = lerp(Pale.rgb * (0.65 + lum * 0.9), Deep.rgb * (0.55 + lum * 1.4), deep) * (1 - 0.16 * band);
float rock = RockShare * smoothstep(0.35, 0.6, mid * 0.35 + big * 0.65 + (1 - n.z) * 0.25 - VC.g * 0.25);
float3 rc = Texture2DSample(RockC, RockCSampler, ux / 3).rgb * w.x + Texture2DSample(RockC, RockCSampler, uy / 3).rgb * w.y;
ice = lerp(ice, rc * 0.8, rock);
// blown snow sticks to the faces in patches
float stuck = smoothstep(0.50, 0.80, big * 0.45 + mid * 0.25 + N.n(p * 7.3) * 0.18 + lum * 0.25) * 0.55 * (1 - RockShare);
float snow = saturate(stuck + smoothstep(SnowLow, SnowLow + 0.22, n.z + (mid - 0.5) * 0.30 + (big - 0.5) * 0.22) * (1 - 0.85 * smoothstep(0.35, 0.8, VC.r)) + VC.g * smoothstep(0.15, 0.55, n.z));
Color = lerp(ice, sc * SnowTint.rgb, snow);
float3 nice = n + (float3(0, ix.x, -ix.y) * w.x + float3(iy.x, 0, -iy.y) * w.y) * 1.1;
float3 nsn = n + float3(sn.x, -sn.y, 0) * 0.55;
float fade = saturate(1 - Depth / 60000);
Normal = normalize(lerp(n, lerp(nice, nsn, snow), 0.25 + 0.75 * fade));
float3 cell = floor(p * 150); float glint = step(0.9965, N.h(cell)) * snow * saturate(1 - Depth / 1400);
Rough = lerp(lerp(0.12 + 0.35 * mid + 0.25 * lum, 0.8, rock), 0.82, snow) - glint * 0.62;
Spec = lerp(0.5, 0.35, snow) + glint * 0.5;
return (1 - snow) * (1 - rock) * Deep.rgb * deep * Inner + Color * Glow;
"""
KIT = r"""
struct FN { float h(float3 p) { p = frac(p * 0.1031 + 0.37); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float n(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y), lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); } } N;
float3 n = normalize(Nrm), p = WP * 0.01;
float big = N.n(L * 0.011), mid = N.n(L * 0.05), fine = N.n(L * float3(0.4, 0.4, 0.09)), chip = N.n(L * 0.3) * mid;
float wear = smoothstep(0.42, 0.56, chip) * Wear, grime = smoothstep(0.5, 0.85, fine) * Wear * 0.5;
float3 c = C.rgb * (0.7 + 0.5 * big + 0.12 * mid) * (1 - grime);
c = lerp(c, float3(0.16, 0.12, 0.095), wear * 0.75);
float dust = saturate(smoothstep(0.42, 0.78, n.z + (N.n(p * 2.1) - 0.5) * 0.45) * Cover + saturate(0.55 - n.z) * smoothstep(0.62, 0.85, N.n(p * float3(3, 3, 1.2))) * Cover * 0.35);
float3 sc = Texture2DSample(CoverC, CoverCSampler, p.xy / 2.3).rgb * CoverTint.rgb;
Rough = lerp(saturate(R + (mid - 0.5) * 0.3 * Wear), 0.85, max(dust, wear * 0.6));
Metal = lerp(M, 0.0, max(dust, wear * 0.7));
return lerp(c, sc, dust);
"""
# colour, metallic, roughness, wear, cover (snow), glow
KITS = {"Paint": ((0.105, 0.115, 0.125), 0.25, 0.5, 0.7, 1.0, 0), "Dark": ((0.014, 0.014, 0.016), 0.0, 0.75, 0.3, 0.7, 0), "Metal": ((0.24, 0.25, 0.27), 0.9, 0.42, 0.8, 0.8, 0),
        "Glass": ((0.006, 0.010, 0.013), 0.0, 0.10, 0.0, 0.9, 0), "Trim": ((0.52, 0.13, 0.018), 0.1, 0.55, 0.8, 1.0, 0), "Cloth": ((0.34, 0.085, 0.022), 0.0, 0.9, 0.35, 1.0, 0), "Glow": ((1.0, 0.32, 0.07), 0.0, 0.4, 0.0, 0.0, 14.0)}


def load_textures():
    r = {}
    for a, key, maps in (("Snow010A", "Snow", ("Color", "NormalDX")), ("Ice004", "Ice", ("Color", "NormalDX")), ("Rock035", "Rock", ("Color",))):
        for q in maps:
            r[key + ("C" if q == "Color" else "N")] = texture(DIR + "/Textures", "T_%s_%s" % (a, "Color" if q == "Color" else "Normal"), "%s/%s/%s_2K-JPG_%s.jpg" % (TEX, a, a, q), "color" if q == "Color" else "normal")
    return r


def glacier(t):
    g = Mat(DIR, "M_Glacier", tangent_space_normal=False)
    ins = dict(WP=g.node(unreal.MaterialExpressionWorldPosition), Nrm=g.node(unreal.MaterialExpressionVertexNormalWS), VC=g.node(unreal.MaterialExpressionVertexColor), Depth=g.node(unreal.MaterialExpressionPixelDepth),
               SnowC=g.tex("SnowC", t["SnowC"]), SnowN=g.tex("SnowN", t["SnowN"], "normal"), IceC=g.tex("IceC", t["IceC"]), IceN=g.tex("IceN", t["IceN"], "normal"), RockC=g.tex("RockC", t["RockC"]),
               Pale=g.vector("Pale", (0.56, 0.73, 0.82, 1)), Deep=g.vector("Deep", (0.03, 0.20, 0.34, 1)), SnowTint=g.vector("SnowTint", (0.86, 0.92, 1.0, 1)),
               Scale=g.scalar("Scale", 1), SnowLow=g.scalar("SnowLow", 0.46), RockShare=g.scalar("RockShare", 0), Inner=g.scalar("Inner", 0.10), Glow=g.scalar("Glow", 0))
    c = g.code(GLACIER, F3, ins, Color=F3, Normal=F3, Rough=F1, Spec=F1)
    for prop, pin in ((P.MP_EMISSIVE_COLOR, "return"), (P.MP_BASE_COLOR, "Color"), (P.MP_NORMAL, "Normal"), (P.MP_ROUGHNESS, "Rough"), (P.MP_SPECULAR, "Spec")):
        g.out(c, prop, pin)
    g.m.set_editor_property("used_with_nanite", True)
    m = g.done()
    return dict(Glacier=inst(DIR, "MI_Glacier", m), Field=inst(DIR, "MI_Glacier_Field", m, dict(SnowLow=0.2)), Far=inst(DIR, "MI_Glacier_Mountains", m, dict(Scale=60, RockShare=1, SnowLow=0.5, Inner=0.0)),
                Shaft=inst(DIR, "MI_Glacier_Shaft", m, dict(SnowLow=0.7, Inner=0.09)))


def kit(t):
    g = Mat(DIR, "M_CampKit")
    col = g.vector("Color", (0.1, 0.11, 0.12, 1))
    ins = dict(L=g.node(unreal.MaterialExpressionLocalPosition), WP=g.node(unreal.MaterialExpressionWorldPosition), Nrm=g.node(unreal.MaterialExpressionVertexNormalWS), C=col, M=g.scalar("Metallic", 0.2), R=g.scalar("Roughness", 0.5),
               Wear=g.scalar("Wear", 0.6), Cover=g.scalar("Cover", 1), CoverC=g.tex("CoverC", t["SnowC"]), CoverTint=g.vector("CoverTint", (0.86, 0.92, 1.0, 1)))
    c = g.code(KIT, F3, ins, Rough=F1, Metal=F1)
    g.out(c, P.MP_BASE_COLOR, "return"); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_METALLIC, "Metal")
    e = g.code("return C.rgb * G;", F3, dict(C=col, G=g.scalar("Glow", 0))); g.out(e, P.MP_EMISSIVE_COLOR)
    g.m.set_editor_property("used_with_nanite", True); g.m.set_editor_property("two_sided", True)
    m = g.done()
    return {n: inst(DIR, "MI_Camp_" + n, m, dict(Metallic=a, Roughness=b, Wear=c_, Cover=d, Glow=e_), dict(Color=c0)) for n, (c0, a, b, c_, d, e_) in KITS.items()}


def run():
    t = load_textures(); g = glacier(t); k = kit(t)
    for n in ("SM_Glacier_Wall_A", "SM_Glacier_Wall_B", "SM_Glacier_Wall_C", "SM_Ice_Spikes_A", "SM_Ice_Spikes_B", "SM_Ice_Spikes_C", "SM_Ice_Serac_A", "SM_Ice_Serac_B", "SM_Ice_Serac_C"):
        mesh(DIR, n, FBX + n + ".fbx", dict(Glacier=g["Glacier"]), nanite=True, collision="complex")
    for n in ("SM_Snow_Drift_A", "SM_Snow_Drift_B", "SM_Glacier_Field"):
        mesh(DIR, n, FBX + n + ".fbx", dict(Glacier=g["Field"]), nanite=True, collision="complex")
    mesh(DIR, "SM_Glacier_Mountains", FBX + "SM_Glacier_Mountains.fbx", dict(Glacier=g["Far"]))
    for n in ("CargoPlane", "WinchTower", "Carrier", "Tent", "TentTorn", "RadioMast", "GuidePole", "Sled", "CargoStack", "WeatherStation"):
        mesh(DIR, "SM_Camp_" + n, FBX + "SM_Camp_" + n + ".fbx", k, nanite=n in ("CargoPlane", "WinchTower", "Carrier"), collision="complex")
    print("ARCTIC KIT done")


run()
