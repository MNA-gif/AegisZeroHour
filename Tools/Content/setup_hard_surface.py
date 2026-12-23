"""GDD §21.0 (Karahan 23.12.2026) - M_HardSurface: one material for our own weapons, arms and machines, and M_RedDot for the sights.
The meshes come from Tools/Content/Models/hs_lib.py; vertex colour: R = edge (paint worn off), G = cavity (dirt), B = a random grey per solid.
Custom primitive data 0 = extra glow (heat, shot). exec() from the setup scripts or run it alone."""
import unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
HS = "/Game/Aegis/Materials/HardSurface"
NOISE = """
struct FN { float H(float3 p) { p = frac(p * 0.3183099 + float3(.71, .113, .419)); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
 float N(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
  return lerp(lerp(lerp(H(i), H(i + float3(1,0,0)), f.x), lerp(H(i + float3(0,1,0)), H(i + float3(1,1,0)), f.x), f.y), lerp(lerp(H(i + float3(0,0,1)), H(i + float3(1,0,1)), f.x), lerp(H(i + float3(0,1,1)), H(i + 1), f.x), f.y), f.z); }
 float F(float3 p) { return N(p) * .5 + N(p * 2.03 + 7.1) * .25 + N(p * 4.1 + 3.3) * .125 + N(p * 8.3 + 1.7) * .125; } } n;
"""


def build_hard_surface():
    m = Mat(HS, "M_HardSurface", tangent_space_normal=False)
    lp = m.ex(unreal.MaterialExpressionPreSkinnedPosition); vi = m.ex(unreal.MaterialExpressionVertexInterpolator); assert MEL.connect_material_expressions(lp, "", vi, "")
    vc = m.ex(unreal.MaterialExpressionVertexColor); vn = m.node(unreal.MaterialExpressionVertexNormalWS)
    ins = dict(P=(vi, ""), R=(vc, "R"), G=(vc, "G"), B=(vc, "B"), NW=vn, Color=m.vector("Color", (.1, .1, .1, 1)), Edge=m.vector("EdgeColor", (.4, .4, .4, 1)), Metal=m.scalar("Metallic", .2), Rough=m.scalar("Roughness", .4),
               Wear=m.scalar("Wear", 1), Dirt=m.scalar("Dirt", 1), Grain=m.scalar("Grain", .35), Brush=m.scalar("Brushed", 0), Glow=m.scalar("Glow", 0),
               Heat=(m.ex(unreal.MaterialExpressionScalarParameter, parameter_name="GlowBoost", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=0), ""),
               Held=(m.ex(unreal.MaterialExpressionScalarParameter, parameter_name="HeldFill", default_value=0.0, use_custom_primitive_data=True, primitive_data_index=1), ""), Fill=m.scalar("Fill", .45),
               Cam=m.node(unreal.MaterialExpressionCameraVectorWS))
    c = m.code(NOISE + """
float big = n.F(P * .55), mid = n.F(P * 2.6 + 11.3), fine = n.N(P * 14.0);
float px = max(length(fwidth(P)), 1e-4);                       // cm a pixel: fine detail fades with distance
float near = saturate(1.6 - px * 14.0);
// paint worn off on the edges, in patches; long scratches here and there on flat faces
float wear = saturate(R * smoothstep(.34, .60, mid * .55 + big * .5) * 1.25) * Wear;
float3 q = float3(P.x * .8, P.y * .22, P.z * .8); float s1 = abs(n.N(q * 3.1 + 5.0) - .5), s2 = abs(n.N(float3(P.y * 1.3 + P.z, P.z * .35 - P.y * .3, P.x) * 1.7 + 19.0) - .5);
float scratch = (smoothstep(.012, .0, s1) * smoothstep(.55, .72, big) + smoothstep(.010, .0, s2) * smoothstep(.56, .70, mid)) * near * Wear;
wear = saturate(wear + scratch * .55);
float cav = saturate(G * Dirt), dust = saturate(cav * 1.3 - .25) * smoothstep(.35, .7, mid);
float brushed = n.N(float3(P.x * 26, P.y * 1.4, P.z * 26)) - .5;
float3 col = Color.rgb * (.86 + .28 * B) * (.90 + .20 * big); col *= 1 + brushed * Brush * .28;
col = lerp(col, Edge.rgb, wear); col *= lerp(1, .22, cav); col = lerp(col, float3(.055, .048, .040), dust * .35);
float smudge = smoothstep(.42, .66, n.F(P * .9 + 31.0));
rough = saturate(lerp(Rough + (mid - .47) * .26 + smudge * .10 + (fine - .5) * .08 * near + brushed * Brush * .18, .30, wear * .7) + cav * .25); rough = max(rough, .06);
metal = saturate(lerp(Metal, .92, wear * step(.02, dot(Edge.rgb, 1) - dot(Color.rgb, 1))) * (1 - cav * .5));
ao = 1 - cav * .75;
// grain of the coating as a small bump
float e = .02; float h0 = n.N(P * 24.0); float3 g = float3(n.N((P + float3(e,0,0)) * 24.0), n.N((P + float3(0,e,0)) * 24.0), n.N((P + float3(0,0,e)) * 24.0)) - h0;
float3 gw = TransformLocalVectorToWorld(Parameters, g); gw *= length(g) / max(length(gw), 1e-5); float3 N0 = normalize(NW); gw -= N0 * dot(gw, N0);
nrm = normalize(N0 - gw * Grain * .5 * near * (1 - wear * .7));
em = Color.rgb * Glow * (1 + max(0, Heat));
// in the hands of the player: a soft light from the eye and the sky, the same brightness on screen in every level (the shaded side is never black)
float facing = saturate(dot(nrm, Cam)); em += Held * Fill * View.OneOverPreExposure * ao * (.45 + .35 * nrm.z + .35 * facing * facing) * (col * (1 - metal * .55) + .05 * pow(1 - facing, 4) + lerp(.01, col, metal) * pow(saturate(dot(reflect(-Cam, nrm), normalize(float3(0,0,1) + Cam * .4))), 6) * (1 - rough) * 1.6);
return col * (Glow > 0 ? .1 : 1);
""", F3, ins, rough=F1, metal=F1, ao=F1, nrm=F3, em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_ROUGHNESS, "rough"); m.out(c, P.MP_METALLIC, "metal"); m.out(c, P.MP_AMBIENT_OCCLUSION, "ao"); m.out(c, P.MP_NORMAL, "nrm"); m.out(c, P.MP_EMISSIVE_COLOR, "em")
    return m.done()


def build_red_dot():
    """collimated dot: it stands where the line from the eye runs along the barrel, wherever the glass is"""
    m = Mat(HS, "M_RedDot", blend=unreal.BlendMode.BLEND_ADDITIVE, shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    lp = m.ex(unreal.MaterialExpressionPreSkinnedPosition); vi = m.ex(unreal.MaterialExpressionVertexInterpolator); assert MEL.connect_material_expressions(lp, "", vi, "")
    cam = m.node(unreal.MaterialExpressionCameraPositionWS); tl = m.ex(unreal.MaterialExpressionTransformPosition, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    assert MEL.connect_material_expressions(cam[0], "", tl, "")
    c = m.code("""
float3 d = P - Eye; float2 a = d.xz / max(d.y, .01) ; float r = length(a); float w = max(fwidth(r), 1e-5);
float dot0 = 1 - smoothstep(Size - w, Size + w, r); float halo = exp(-pow(r / (Size * 3.2), 2));
float ring = Ring * (1 - smoothstep(w, w * 2.2, abs(r - Size * 7))) * step(.55, abs(sin(atan2(a.y, a.x) * 2)));
float3 glass = float3(.018, .030, .050) * (.5 + .5 * saturate(P.z * .15));
return (Color.rgb * (dot0 * 1.6 + ring + halo * .10) * Bright) * step(0, d.y) + glass * .35;
""", F3, dict(P=(vi, ""), Eye=(tl, ""), Color=m.vector("Color", (1, .06, .03, 1)), Size=m.scalar("Size", .0042), Ring=m.scalar("Ring", 0), Bright=m.scalar("Bright", 9)))
    m.out(c, P.MP_EMISSIVE_COLOR)
    return m.done()


LOOK = {   # colour, metallic, roughness, worn-edge colour, glow: the same numbers as LOOK in Models/hs_lib.py
    "Shell": ((0.030, 0.034, 0.040), 0.25, 0.42, (0.33, 0.34, 0.36), 0), "Panel": ((0.20, 0.215, 0.235), 0.15, 0.45, (0.45, 0.46, 0.48), 0),
    "Steel": ((0.23, 0.235, 0.25), 1.0, 0.34, (0.62, 0.63, 0.65), 0), "Dark": ((0.035, 0.037, 0.042), 0.9, 0.38, (0.36, 0.37, 0.39), 0),
    "Rubber": ((0.013, 0.013, 0.015), 0.0, 0.72, (0.035, 0.035, 0.038), 0), "Accent": ((0.62, 0.17, 0.02), 0.1, 0.42, (0.55, 0.50, 0.45), 0),
    "Brass": ((0.62, 0.40, 0.14), 1.0, 0.28, (0.85, 0.66, 0.36), 0), "Glow": ((0.05, 0.55, 1.0), 0.0, 0.4, (0.05, 0.55, 1.0), 9.0), "Mark": ((0.62, 0.64, 0.66), 0.0, 0.55, (0.62, 0.64, 0.66), 0)}
EXTRA = {"Steel": dict(Brushed=1.0, Grain=.1), "Dark": dict(Brushed=.35, Grain=.15, Fill=.8), "Brass": dict(Brushed=.6, Grain=.05), "Rubber": dict(Grain=1.0, Wear=.3, Fill=.9), "Mark": dict(Grain=.1, Wear=.5), "Glow": dict(Wear=0, Dirt=0, Grain=0), "Shell": dict(Grain=.45, Fill=.9), "Panel": dict(Grain=.30), "Accent": dict(Grain=.2)}


def hs_set(folder, prefix, parent, over=None, dot=None, skip=()):
    """material instances of one machine: over = {slot: (colour, metallic, roughness[, edge, glow])}; returns slot -> material"""
    out = {}
    for n, v in LOOK.items():
        if n in skip: continue
        o = (over or {}).get(n)
        if o: v = (tuple(o[0]), o[1], o[2], tuple(o[3]) if len(o) > 3 else (tuple(o[0]) if n == "Glow" else v[3]), o[4] if len(o) > 4 else v[4])
        out[n] = inst(folder, "MI_%s_%s" % (prefix, n), parent, {**dict(Metallic=v[1], Roughness=v[2], Glow=v[4], Fill=.45), **EXTRA.get(n, {})}, dict(Color=v[0], EdgeColor=v[3]))
    if dot: out["Lens"] = inst(folder, "MI_%s_Lens" % prefix, dot[0], dot[1], dot[2])
    return out


if globals().get("HS_ONLY", True):
    build_hard_surface(); build_red_dot()
