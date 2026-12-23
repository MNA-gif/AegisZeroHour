# GDD §21.11 · materials and meshes of the garden above the clouds (SM_Hv_*, Tools/Content/Models/Heaven/build_heaven.py): plants in the breeze, falling
# water, butterflies, doves, drifting leaves and petals, cloud puffs, light shafts. The cards sit in the origin of their mesh, the material moves them.
# Run on the test map, PIE stopped. builtins.hv_steps = ("mats", "cards", "mesh"); builtins.hv_range = (first, last) splits the meshes (30 s limit).
import builtins, glob, os, unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
HV, HSRC, HO = "/Game/Aegis/Environment/Ocean/Heaven", ROOT + "Tools/Content/Models/Heaven/", "/Game/Aegis/Environment/Ocean/"
HB, HM = unreal.BlendMode, unreal.MaterialShadingModel
NZ = r"""
struct NZ { float h(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1130, 0.0937) + 0.37); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
  float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); }
  float f(float2 p) { return n(p) * .53 + n(p * 2.07 + 7.7) * .27 + n(p * 4.3 + 3.1) * .13 + n(p * 8.9 + 1.7) * .07; }
  // the breeze: long gusts that walk over the garden, a quick flutter on top
  float3 wind(float3 p, float T) { float g = .35 + .65 * n(p.xy * .0011 - T * float2(.22, .06)); float a = sin(T * 1.15 + p.x * .006 + p.y * .003), b = sin(T * 2.3 + p.y * .011 + p.z * .01), c = sin(T * 7.1 + dot(p, float3(.09, .07, .11))); return float3(g * (5 + 5 * a) + c * .7 * g, g * 4 * b + c * .6 * g, -g * 1.5 * abs(a) + c * .5 * g); }
} Z;
"""


def wpos(g, before=True):
    k = dict(world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS) if before else {}
    return g.node(unreal.MaterialExpressionWorldPosition, **k)


def four(g):
    VC = g.node(unreal.MaterialExpressionVertexColor); f = g.ex(unreal.MaterialExpressionAppendVector); MEL.connect_material_expressions(VC[0], "", f, "A"); MEL.connect_material_expressions(VC[0], "A", f, "B"); return (f, "")


def hv_mats():
    U = unreal
    g = Mat(HV, "M_HvPlant", shading=HM.MSM_TWO_SIDED_FOLIAGE, two_sided=True); N_ = g.node; T = N_(U.MaterialExpressionTime); VC = N_(U.MaterialExpressionVertexColor)
    g.out(g.code(NZ + "float w = max(VC.r * ByColor, saturate((P.z - Org.z) / 420) * ByHeight); return Z.wind(P, T) * w * w * Sway;", F3, dict(P=wpos(g), Org=N_(U.MaterialExpressionObjectPositionWS), T=T, VC=VC, ByColor=g.scalar("ByColor", 1), ByHeight=g.scalar("ByHeight", 0), Sway=g.scalar("Sway", 1))), P.MP_WORLD_POSITION_OFFSET)
    c = g.code(NZ + "float3 c = lerp(Heart.rgb, Rim.rgb, smoothstep(0, 1, VC.g * ByColor + (1 - ByColor) * VC.r * 2)); c *= lerp(1 - Vary, 1 + Vary, VC.b); c = lerp(c, c * float3(1.25, 1.06, .7), Vary * step(.8, frac(VC.b * 7.3))); Sub = c * Through.rgb; Glow = c * Fill; return c;", F3,
               dict(P=wpos(g), VC=VC, Heart=g.vector("Heart", (.05, .14, .03, 1)), Rim=g.vector("Rim", (.09, .22, .05, 1)), Through=g.vector("Through", (.9, 1.0, .5, 1)), Vary=g.scalar("Vary", .35), ByColor=g.scalar("ByColor", 1), Fill=g.scalar("Fill", .03)), Sub=F3, Glow=F3)
    g.out(c, P.MP_BASE_COLOR, "return"); g.out(c, P.MP_SUBSURFACE_COLOR, "Sub"); g.out(c, P.MP_EMISSIVE_COLOR, "Glow"); g.out(g.scalar("Rough", .5)[0], P.MP_ROUGHNESS); g.out(g.scalar("Spec", .3)[0], P.MP_SPECULAR); g.m.set_editor_property("used_with_nanite", True); m = g.done()
    for n, h, r, t, v in (("Leaf", (.040, .100, .024), (.115, .215, .050), (.95, 1.0, .40), .38), ("RoseWhite", (.80, .62, .36), (.86, .83, .76), (1, .92, .8), .08), ("RosePink", (.52, .055, .10), (.86, .40, .43), (1, .6, .6), .14), ("RoseGold", (.86, .30, .04), (.93, .66, .24), (1, .75, .4), .12), ("Lilac", (.16, .07, .40), (.44, .31, .78), (.7, .6, 1), .16)):
        inst(HV, "MI_Hv_" + n, m, dict(Vary=v, Rough=.5 if n == "Leaf" else .65), dict(Heart=h, Rim=r, Through=t))
    inst(HV, "MI_Hv_TreeLeaf", m, dict(Vary=.55, ByColor=0, ByHeight=1, Sway=.8), dict(Heart=(.045, .14, .028), Rim=(.13, .26, .05), Through=(1, 1, .35)))
    inst(HV, "MI_Hv_BushLeaf", m, dict(Vary=.5, ByColor=0, ByHeight=2.6, Sway=.35), dict(Heart=(.03, .10, .02), Rim=(.09, .20, .04), Through=(.9, 1, .35)))
    g = Mat(HV, "M_HvLawn"); N_ = g.node                                                    # the ground under the grass
    c = g.code(NZ + "float a = Z.f(P.xy * .013), b = Z.f(P.xy * .09 + 31), d = Z.f(P.xy * .5 + 7); float3 c = lerp(float3(.020, .055, .012), float3(.055, .115, .024), saturate(a * .7 + d * .6 - .15)); c = lerp(c, float3(.060, .040, .022), smoothstep(.60, .74, b) * .7); return c * (.7 + .6 * d);", F3, dict(P=wpos(g)))
    g.out(c, P.MP_BASE_COLOR); g.out(g.scalar("Rough", .9)[0], P.MP_ROUGHNESS); g.out(g.scalar("Spec", .15)[0], P.MP_SPECULAR); g.m.set_editor_property("used_with_nanite", True); g.done()
    # water: ripples on what lies flat, streaks that run down on what falls, foam where it lands
    g = Mat(HV, "M_HvWater", blend=HB.BLEND_TRANSLUCENT, shading=HM.MSM_DEFAULT_LIT, two_sided=True, translucency_lighting_mode=U.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, tangent_space_normal=False); N_ = g.node
    c = g.code(NZ + r"""float flat_ = smoothstep(.55, .8, abs(N.z)); float a = atan2(L.y, L.x) / 6.2832, v = L.z;
float2 q = float2(a * Around, v * .02 * Scale + T * Speed); float s = Z.n(q) * .5 + Z.n(q * float2(2.3, 1.7) + 9) * .3 + Z.n(q * float2(5, 2.6) + 4) * .2; float streak = smoothstep(.42, .78, s);
float r = length(L.xy), rip = sin(r * .21 - T * 5) * .5 + .5; float2 w = L.xy * .035; float k = Z.n(w + T * .5) * .5 + Z.n(w * 2.1 - T * .7) * .5; float spark = smoothstep(.62, .85, k * .75 + rip * .25);
float3 g_ = float3(ddx(k), ddy(k), 0); Normal = normalize(N + flat_ * float3(Z.n(w * 1.7 + T * .6) - .5, Z.n(w * 1.7 + 31 - T * .5) - .5, 0) * .5 + (1 - flat_) * float3(s - .5, s - .5, 0) * .5);
Op = lerp(.10 + .55 * streak, .34 + .30 * spark, flat_) * Amount; Glow = Light.rgb * lerp(streak * .55 + .05, spark * .5 + .03, flat_); return lerp(float3(.62, .80, .84), float3(.20, .46, .50), flat_);""", F3,
               dict(L=N_(U.MaterialExpressionLocalPosition), N=N_(U.MaterialExpressionVertexNormalWS), T=N_(U.MaterialExpressionTime), Around=g.scalar("Around", 60), Scale=g.scalar("Scale", 1), Speed=g.scalar("Speed", 1.6), Amount=g.scalar("Amount", 1), Light=g.vector("Light", (.75, .72, .66, 1))), Op=F1, Glow=F3, Normal=F3)
    g.out(c, P.MP_BASE_COLOR, "return"); g.out(c, P.MP_OPACITY, "Op"); g.out(c, P.MP_EMISSIVE_COLOR, "Glow"); g.out(c, P.MP_NORMAL, "Normal"); g.out(g.scalar("Rough", .08)[0], P.MP_ROUGHNESS); m = g.done()
    inst(HV, "MI_Hv_Water", m, dict(Around=60)); inst(HV, "MI_Hv_Fall", m, dict(Around=420, Scale=.10, Speed=.55, Amount=1.3), dict(Light=(1.1, .9, .72)))


# Where a winged animal is at time t: a wandering loop inside the box Range round the actor.
FLY = r"""
struct FL { float3 at(float t, float4 c, float3 R) { float a = c.r * 6.2832, b = c.g * 6.2832; return float3(sin(t * (.7 + .5 * c.b) + a) * .6 + sin(t * 1.9 + b) * .28 + .2 * sin(t * 4.3 + a), cos(t * (.6 + .5 * c.a) + b) * .6 + sin(t * 2.3 + a) * .28 + .2 * cos(t * 3.7 + b), sin(t * (1.1 + c.r) + b) * .5 + sin(t * 3.1 + a) * .25 + (c.g - .5) * .9) * R; } } K;
"""
FLY_VS = FLY + r"""
float t = T * Speed * (.8 + .4 * VC.a) + VC.r * 50; float3 q = K.at(t, VC, Range), v = K.at(t + .02, VC, Range) - q; float3 f = normalize(float3(v.xy, v.z * .35) + 1e-4), s = normalize(cross(float3(0, 0, 1), f)), u = cross(f, s);
float x = UV.x * 2 - 1, y = UV.y * 2 - 1, ph = T * Flap * (.85 + .3 * VC.g) + VC.b * 40, glide = smoothstep(.15, .6, sin(T * .9 + VC.r * 30) * Glide + 1 - Glide); float open = lerp(.18, sin(ph) * .5 + .5 * sin(ph) * sin(ph) - .1, glide) * 1.25, sa, ca; sincos(open, sa, ca);
float S = Size * (.75 + .5 * VC.b); return Org + q + f * x * S * Long + s * y * ca * S + u * (abs(y) * sa * S + sin(ph + 1.6) * S * .22 * glide) - WP;
"""
BFLY_PS = NZ + r"""
float2 p = float2(UV.x * 2 - 1, abs(UV.y * 2 - 1)); float r = length(p - float2(.34, .42)), r2 = length((p - float2(-.38, .34)) * float2(1, 1.1)); float wing = max(smoothstep(.62, .56, r * (1 - .18 * p.x)), smoothstep(.47, .42, r2)); float body = smoothstep(.06, .04, p.y) * step(abs(p.x), .62);
float edge = r * (1 - .18 * p.x) < .60 ? smoothstep(.41, .55, r) : smoothstep(.30, .42, r2); float vein = smoothstep(.10, .02, abs(frac(atan2(p.y, p.x + .1) * 2.4) - .5)) * .5; float spot = smoothstep(.09, .06, length(p - float2(.62, .62))) + smoothstep(.10, .06, length(p - float2(-.46, .50)));
float3 c = VC.r < .34 ? float3(.95, .93, .86) : VC.r < .62 ? float3(.98, .62, .12) : VC.r < .84 ? float3(.18, .42, .95) : float3(.92, .36, .44); c = lerp(c, float3(.03, .02, .02), saturate(edge + vein * .4)); c = lerp(c, float3(1, .95, .8), saturate(spot) * .8); c = lerp(c, float3(.03, .02, .015), body);
Op = max(wing, body); Glow = c * Fill; return c;
"""
DOVE_PS = NZ + r"""
float2 p = float2(UV.x * 2 - 1, abs(UV.y * 2 - 1)); float lead = .42 - .35 * p.y * p.y, back = lead - lerp(.62, .16, p.y); float fe = .05 * sin(p.y * 46) * smoothstep(.2, .8, p.y); float wing = smoothstep(lead + .02, lead - .02, p.x) * smoothstep(back + fe - .02, back + fe + .02, p.x) * step(p.y, .97);
float body = smoothstep(.15, .12, p.y / (1.02 - .8 * p.x * p.x)) * step(p.x, .80) * step(-.45, p.x), tail = smoothstep(.20, .17, p.y * .75 / max(.08, -.3 - p.x)) * step(p.x, -.3) * step(-.95, p.x);
Op = max(wing, max(body, tail)); float3 c = float3(.92, .92, .94) * (.86 + .14 * sin(p.y * 46 * step(p.x, back + .25))); Glow = c * Fill; return c;
"""
DRIFT_VS = NZ + r"""
float t = T * Speed * (.6 + .8 * VC.g) + VC.r * 90; float3 cyc = frac(float3(VC.b, VC.a, VC.r * 7.7) + float3(t * .035, t * .012 * (VC.b - .3), -t * .05)); float3 q = (cyc - .5) * Range * 2; q.xy += float2(sin(t * 1.3 + VC.a * 6), cos(t * 1.1 + VC.b * 6)) * 34; q.z += sin(t * 1.9 + VC.g * 9) * 14;
float a = t * (1.1 + VC.a) + VC.b * 6.3, b = t * .8 + VC.g * 6.3; float3 d = float3(cos(a) * cos(b), sin(a) * cos(b), sin(b)), e = normalize(cross(d, float3(sin(b * .7), cos(a * .6), .6))); float x = UV.x * 2 - 1, y = UV.y * 2 - 1; float3 n = cross(d, e);
float e_ = saturate(min(min(cyc.x, 1 - cyc.x), min(cyc.z, 1 - cyc.z)) * 14); return Org + q + (d * x + e * y * .62 + n * (x * x + y * y) * .22) * Size * (.6 + .8 * VC.a) * e_ - WP;
"""
DRIFT_PS = r"""
float2 p = UV * 2 - 1; float w = (1 - p.x * p.x) * lerp(1, .72 + .28 * p.x, step(.5, VC.r)); Op = step(abs(p.y), w * .98); float3 leaf = lerp(float3(.12, .24, .04), float3(.62, .40, .07), frac(VC.g * 5.3)), pet = lerp(float3(.93, .87, .78), float3(.90, .44, .47), step(.45, frac(VC.b * 3.7)));
float3 c = VC.r < Petals ? pet : leaf * (1 - .35 * smoothstep(.10, .02, abs(p.y))); Sub = c; Glow = c * Fill; return c;
"""
PUFF_VS = r"""
float t = T * Speed + VC.r * 40; float3 q = (float3(VC.b, VC.a, frac(VC.r * 7.31)) - .5) * 2 * Range; q.x += (frac(t * .01 + VC.g) - .5) * Drift; float s = Size * (.55 + .9 * VC.g), sr, cr; sincos(VC.r * 6.28 + T * .02 * (VC.b - .5), sr, cr);
float2 c = (UV - .5) * 2; c = float2(c.x * cr - c.y * sr, c.x * sr + c.y * cr); return Org + q + (ResolvedView.ViewRight * c.x + ResolvedView.ViewUp * c.y) * s - WP;
"""
PUFF_PS = NZ + r"""
float2 c = UV * 2 - 1; float r = length(c), id = VC.r * 71; float e = Z.f(UV * 2.6 + id + T * .015) + .35 * Z.f(UV * 7 + id * 2); float a = smoothstep(1, .2, r + (e - .62) * .9); float sr, cr; sincos(VC.r * 6.28 + T * .02 * (VC.b - .5), sr, cr); float up = c.x * sr + c.y * cr;
float lit = saturate(.5 + .55 * up + (e - .6) * 1.1); Op = a * Amount * saturate((Scene - Depth) / 260) * saturate((Depth - 90) / 520); return lerp(Shade.rgb, Light.rgb, lit * lit * (3 - 2 * lit)) * Power;
"""
SHAFT_PS = NZ + r"""
float e = sin(saturate(UV.x) * 3.1416), v = UV.y; float beam = .55 + .45 * Z.n(float2(UV.x * 9 + VC.r * 40, T * .05)) * Z.n(float2(UV.x * 23 + VC.r * 11, 4 - T * .04)) * 2; float dust = smoothstep(.80, .97, Z.n(WP.xz * .16 + float2(T * .7, T * 1.1) + VC.r * 50)) * .5;
float a = e * e * beam * smoothstep(0, .08, v) * (1 - smoothstep(.35, 1, v)) * (1 + dust); a *= saturate((Scene - Depth) / 90) * saturate((Depth - 60) / 380); return Color.rgb * a * Power;
"""


def hv_cards():
    U = unreal; PDO = dict(Scene=None)

    def animal(name, ps, size, long, flap, glide, speed, rng, fill):
        g = Mat(HV, name, blend=HB.BLEND_MASKED, shading=HM.MSM_DEFAULT_LIT, two_sided=True); N_ = g.node; V4, uv, T = four(g), N_(U.MaterialExpressionTextureCoordinate), N_(U.MaterialExpressionTime); S = g.scalar
        g.out(g.code(FLY_VS, F3, dict(WP=wpos(g), Org=N_(U.MaterialExpressionObjectPositionWS), VC=V4, UV=uv, T=T, Size=S("Size", size), Long=S("Long", long), Flap=S("Flap", flap), Glide=S("Glide", glide), Speed=S("Speed", speed), Range=g.vector("Range", rng))), P.MP_WORLD_POSITION_OFFSET)
        c = g.code(ps, F3, dict(VC=V4, UV=uv, Fill=S("Fill", fill)), Op=F1, Glow=F3); g.out(c, P.MP_BASE_COLOR, "return"); g.out(c, P.MP_OPACITY_MASK, "Op"); g.out(c, P.MP_EMISSIVE_COLOR, "Glow"); g.out(S("Rough", .7)[0], P.MP_ROUGHNESS); return g.done()
    animal("M_HvButterfly", BFLY_PS, 9.0, .85, 21, .35, .34, (380, 380, 95, 1), .9); animal("M_HvDove", DOVE_PS, 62, 1.0, 11, .75, .15, (2200, 2200, 420, 1), .55)
    g = Mat(HV, "M_HvDrift", blend=HB.BLEND_MASKED, shading=HM.MSM_TWO_SIDED_FOLIAGE, two_sided=True); N_ = g.node; V4, uv, T = four(g), N_(U.MaterialExpressionTextureCoordinate), N_(U.MaterialExpressionTime)
    g.out(g.code(DRIFT_VS, F3, dict(WP=wpos(g), Org=N_(U.MaterialExpressionObjectPositionWS), VC=V4, UV=uv, T=T, Size=g.scalar("Size", 4.6), Speed=g.scalar("Speed", 1), Range=g.vector("Range", (900, 900, 330, 1)))), P.MP_WORLD_POSITION_OFFSET)
    c = g.code(DRIFT_PS, F3, dict(VC=V4, UV=uv, Petals=g.scalar("Petals", .62), Fill=g.scalar("Fill", .16)), Op=F1, Sub=F3, Glow=F3); g.out(c, P.MP_BASE_COLOR, "return"); g.out(c, P.MP_OPACITY_MASK, "Op"); g.out(c, P.MP_SUBSURFACE_COLOR, "Sub"); g.out(c, P.MP_EMISSIVE_COLOR, "Glow"); g.out(g.scalar("Rough", .6)[0], P.MP_ROUGHNESS); g.done()
    g = Mat(HV, "M_HvPuff", blend=HB.BLEND_TRANSLUCENT, shading=HM.MSM_UNLIT, two_sided=True); N_ = g.node; V4, uv, T = four(g), N_(U.MaterialExpressionTextureCoordinate), N_(U.MaterialExpressionTime)
    g.out(g.code(PUFF_VS, F3, dict(WP=wpos(g), Org=N_(U.MaterialExpressionObjectPositionWS), VC=V4, UV=uv, T=T, Size=g.scalar("Size", 420), Speed=g.scalar("Speed", 1), Drift=g.scalar("Drift", 600), Range=g.vector("Range", (1600, 1600, 260, 1)))), P.MP_WORLD_POSITION_OFFSET)
    c = g.code(PUFF_PS, F3, dict(VC=V4, UV=uv, T=T, Scene=N_(U.MaterialExpressionSceneDepth), Depth=N_(U.MaterialExpressionPixelDepth), Amount=g.scalar("Amount", .5), Power=g.scalar("Power", .75), Light=g.vector("Light", (1.35, .98, .70, 1)), Shade=g.vector("Shade", (.42, .42, .58, 1))), Op=F1); g.out(c, P.MP_EMISSIVE_COLOR, "return"); g.out(c, P.MP_OPACITY, "Op"); m = g.done()
    inst(HV, "MI_Hv_PuffStorm", m, dict(Amount=.6, Power=.5, Size=700), dict(Light=(.10, .115, .15), Shade=(.018, .022, .034), Range=(2600, 2600, 1500)))
    g = Mat(HV, "M_HvShaft", blend=HB.BLEND_ADDITIVE, shading=HM.MSM_UNLIT, two_sided=True); N_ = g.node
    g.out(g.code(SHAFT_PS, F3, dict(VC=N_(U.MaterialExpressionVertexColor), UV=N_(U.MaterialExpressionTextureCoordinate), WP=wpos(g), T=N_(U.MaterialExpressionTime), Scene=N_(U.MaterialExpressionSceneDepth), Depth=N_(U.MaterialExpressionPixelDepth), Color=g.vector("Color", (1.0, .78, .48, 1)), Power=g.scalar("Power", .10))), P.MP_EMISSIVE_COLOR); inst(HV, "MI_Hv_ShaftStrong", g.done(), dict(Power=.2))


def hv_mesh():
    ocean = {n: unreal.load_asset(HO + "MI_Ocean_" + n) for n in ("Marble", "MarbleWall", "Gold", "Bark", "Warm", "SteelWet", "PanelDark", "Purple", "White", "Red", "Steel")}; k = dict(ocean, Soil=unreal.load_asset(HV + "/M_HvLawn"), **{n: unreal.load_asset(HV + "/MI_Hv_" + n) for n in ("Leaf", "RoseWhite", "RosePink", "RoseGold", "Lilac", "Water")})
    k.update(Butterfly=unreal.load_asset(HV + "/M_HvButterfly"), Dove=unreal.load_asset(HV + "/M_HvDove"), Drift=unreal.load_asset(HV + "/M_HvDrift"), Puff=unreal.load_asset(HV + "/M_HvPuff"), Shaft=unreal.load_asset(HV + "/M_HvShaft")); assert all(k.values()), [n for n, v in k.items() if not v]
    f = sorted(os.path.basename(p)[:-4] for p in glob.glob(HSRC + "SM_Hv_*.fbx")); a, b = getattr(builtins, "hv_range", (0, 99))
    EXT = dict(SM_Hv_Butterflies=(500, 500, 220), SM_Hv_Doves=(5200, 5200, 1300), SM_Hv_Leaves=(1000, 1000, 420), SM_Hv_Puffs=(3400, 3400, 1800))
    for n in f[a:b]:
        q = dict(k, Water=unreal.load_asset(HV + "/MI_Hv_Fall")) if "Isle" in n else k; m = mesh(HV, n, HSRC + n + ".fbx", q, nanite=n in ("SM_Hv_Front", "SM_Hv_Base", "SM_Hv_Tower"), collision="complex" if n == "SM_Hv_Fountain" else "box" if n in ("SM_Hv_Urn", "SM_Hv_Topiary") else "none")
        if n in EXT: m.set_editor_property("positive_bounds_extension", unreal.Vector(*EXT[n])); m.set_editor_property("negative_bounds_extension", unreal.Vector(*EXT[n])); EAL.save_loaded_asset(m)


for _s, _f in (("mats", hv_mats), ("cards", hv_cards), ("mesh", hv_mesh)):
    if _s in getattr(builtins, "hv_steps", ("mats", "cards", "mesh")): _f(); print("HEAVEN", _s)
