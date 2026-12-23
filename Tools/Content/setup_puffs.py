"""Not in GDD (Karahan 23.12.2026) - materials and data of the cloud pool AAegisPuffFX (dust, steam, smoke, fire, sparks, stones).
/Game/Aegis/Effects/Puffs + /Game/Aegis/Data/DA_PuffFX. Used by KOLOS; the next bosses and chapters use the same pool."""
import unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
PF = "/Game/Aegis/Effects/Puffs"; B, S = unreal.BlendMode, unreal.MaterialShadingModel
noise = texture(PF, "T_PuffNoise", ROOT + "Tools/Content/Textures/T_PuffNoise.png", "mask", 512)


def floats(m, names):
    return {n: (m.ex(unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=d), "") for i, (n, d) in enumerate(names)}


def cloud():
    m = Mat(PF, "M_PuffCloud", blend=B.BLEND_TRANSLUCENT, used_with_instanced_static_meshes=True, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_DIRECTIONAL,
            translucency_directional_lighting_intensity=1.6)
    ins = floats(m, [("Age", .3), ("Seed", .2), ("CR", .6), ("CG", .35), ("CB", .2), ("Op", .6), ("Glow", 0)])
    ins.update(UV=m.node(unreal.MaterialExpressionTextureCoordinate), T=m.tex("Noise", noise, "mask"))
    c = m.code("""
float2 u = UV * 2 - 1; float r2 = dot(u, u); clip(1 - r2); float2 o = float2(Seed * 7.13, Seed * 3.71); float s = .34 + .12 * frac(Seed * 5.7);
float2 q = UV * s * (1 - .25 * Age) + o; float2 w = (Texture2DSample(T, TSampler, q * .7 + Age * .05).gb - .5) * .07;
float a = Texture2DSample(T, TSampler, q + w).r, b = Texture2DSample(T, TSampler, q * 2.6 + w * 2 - Age * .06).r, f = Texture2DSample(T, TSampler, q * 5.1 + o).g;
float h = a * .58 + b * .29 + f * .13; float ball = sqrt(saturate(1 - r2));
// the billows eat into the ball: hard lumps when it is young, rags when it is old
float d = ball * 1.05 + h * 1.25 - 1.02 - Age * .30; float thin = saturate(1.35 - Op * 1.7); float al = smoothstep(0, lerp(lerp(.30, .95, thin), .95, Age), d) * smoothstep(1, .72, r2);
float e = .012; float hx = Texture2DSample(T, TSampler, q + w + float2(e, 0)).r - a, hy = Texture2DSample(T, TSampler, q + w + float2(0, e)).r - a;
N = normalize(float3(u * .85 - float2(hx, hy) * 3.2, ball + .30));
float life = smoothstep(0, lerp(.05, .20, thin), Age) * pow(1 - Age, 1.15); A = saturate(al * Op * life * 1.25);
float3 col = float3(CR, CG, CB); float hot = saturate(d * 1.4) * saturate(1 - Age * 1.35); Em = Glow > .01 ? Glow * hot * hot * float3(1, lerp(.22, .62, hot) , .06 + .22 * hot * hot) * dot(col, .9) : 0;
return saturate(col * (.62 + .55 * h)) * (Glow > .01 ? .25 : 1);
""", F3, ins, N=F3, A=F1, Em=F3)
    fade = m.ex(unreal.MaterialExpressionDepthFade, fade_distance_default=70.0); assert MEL.connect_material_expressions(c, "A", fade, "Opacity") or MEL.connect_material_expressions(c, "A", fade, "InOpacity")
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_NORMAL, "N"); m.out(c, P.MP_EMISSIVE_COLOR, "Em"); m.out(fade, P.MP_OPACITY)
    r = m.ex(unreal.MaterialExpressionConstant, r=1.0); m.out(r, P.MP_ROUGHNESS); z = m.ex(unreal.MaterialExpressionConstant, r=0.0); m.out(z, P.MP_SPECULAR)
    return m.done()


def spark():
    m = Mat(PF, "M_PuffSpark", blend=B.BLEND_ADDITIVE, shading=S.MSM_UNLIT, two_sided=True, used_with_instanced_static_meshes=True)
    ins = floats(m, [("CR", 7), ("CG", 2), ("CB", .4), ("K", 1)]); ins["UV"] = m.node(unreal.MaterialExpressionTextureCoordinate); ins["Depth"] = m.node(unreal.MaterialExpressionPixelDepth)
    c = m.code("""float2 u = UV * 2 - 1; float w = lerp(.10, .95, smoothstep(-1, .7, u.x)); float y = saturate(1 - abs(u.y) / w); float a = y * y; float core = pow(y, 5); float head = smoothstep(-1, .85, u.x) * smoothstep(1, .86, u.x);
float3 c = float3(CR, CG, CB); float top = max(c.r, max(c.g, c.b)); // coloured glow, a thin hot line inside; gone before it touches the eye
return (c * a * .7 + lerp(c, top.xxx, .55) * core * 1.3) * head * smoothstep(0, .35, K) * smoothstep(50, 240, Depth);""", F3, ins)
    m.out(c, P.MP_EMISSIVE_COLOR); return m.done()


cl, sp = cloud(), spark()
d = asset("/Game/Aegis/Data", "DA_PuffFX", unreal.AegisPuffData, unreal.DataAssetFactory())
DIG = "/Game/Aegis/Environment/Desert/Dig/"
for k, v in dict(card=unreal.load_asset("/Engine/BasicShapes/Plane"), cloud_material=cl, spark_material=sp, chunk_meshes=[unreal.load_asset(DIG + "SM_Canyon_Rock_" + c) for c in "AB"] + [unreal.load_asset("/Game/Aegis/Meshes/Slam/SM_SlamDebris_" + c) for c in "AC"],
                 chunk_material=unreal.load_asset(DIG + "SM_Canyon_Rock_A").get_material(0)).items():
    d.set_editor_property(k, v)
EAL.save_loaded_asset(d)
for n in ("/Game/Aegis/Meshes/Slam/SM_SlamDebris_A", DIG + "SM_Canyon_Rock_A", DIG + "SM_Canyon_Rock_B", DIG + "SM_Canyon_Rock_C"):
    x = unreal.load_asset(n); b = x.get_bounding_box(); print(n.split("/")[-1], [round(b.max.x - b.min.x), round(b.max.y - b.min.y), round(b.max.z - b.min.z)], x.get_num_triangles(0), x.get_material(0).get_name())
print("PUFFS OK")
