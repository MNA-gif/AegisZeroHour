# GDD 21.12 effects - materials and looks of AegisShotFX: DA_ShotFX (muzzles per weapon, impacts per surface, named bursts), its pool DA_ShotPuffs,
# M_PuffGlow (flashes, rings, jets, lightning), M_PuffChip, M_Singularity. Run on the test map with PIE stopped.
# builtins.shotfx_steps = ("mat", "data") picks parts.
import builtins
import unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
SFX_PF = "/Game/Aegis/Effects/Puffs"
SFX_B, SFX_S = unreal.BlendMode, unreal.MaterialShadingModel
SFX_STEPS = getattr(builtins, "shotfx_steps", ("mat", "sound", "data"))
SFX_AU = "/Game/Aegis/Audio/SFX/Impacts"


def sfx_floats(m, names):
    return {n: (m.ex(unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=d), "") for i, (n, d) in enumerate(names)}


GLOW = r"""
// Kinds: 0 star, 1 soft, 2 ring, 3 flame jet (+u), 4 arcs, 5 swirl, 6 bolt (+u)
struct S { Texture2D T; SamplerState P; float3 n(float2 q) { return T.SampleLevel(P, q, 0).rgb; }
  float h(float k) { return frac(sin(k * 12.9898 + 4.1) * 43758.5453); }
  float2 v(float k, float N, float sd, float amp, float L) { float x = (k + (h(k + sd * 57.3) - .5) * .6) / N; return float2(x, (h(k * 1.7 + sd * 91.7) - .5) * amp * saturate(x * N * .5) * saturate((L - x) * N * .5)); }
  // distance to a broken line of N corners per unit that starts and ends on the axis: every stroke is equally thin, however steep it is
  float zig(float2 p, float N, float sd, float amp, float L) { float k = floor(p.x * N), m = 9; [unroll] for (int i = -2; i <= 2; ++i) { float2 a = v(k + i, N, sd, amp, L), b = v(k + i + 1, N, sd, amp, L) - a; float2 w = p - a; m = min(m, length(w - b * saturate(dot(w, b) / dot(b, b)))); } return m; } };
S s; s.T = T; s.P = TSampler;
float2 u = UV * 2 - 1; float r = length(u); float2 d = u / max(r, 1e-4); float2 o = float2(Seed * 7.13, Seed * 3.71);
float f = 0, core = 0, fade = pow(saturate(1 - Age), 1.4); float edge = saturate((1 - r) * 6);
if (Kind < .5) {
  // ragged spikes: the noise read on a small circle gives every direction its own length
  float a = s.n(d * .16 + o).r, b = s.n(d * .43 + o * 1.7).g; float L = lerp(.20, 1.02, pow(saturate(a * .75 + b * .55 - .12), 2.2));
  float tear = s.n(u * .35 + d * Age * .2 + o).r; f = saturate(1 - r / L); f = f * f * (.45 + 1.2 * tear) * edge * 1.5; core = pow(saturate(1 - r / (.20 + .30 * L)), 2) * 1.4;
} else if (Kind < 1.5) { f = pow(saturate(1 - r), 2.4); fade = pow(saturate(1 - Age), 1.1); }
else if (Kind < 2.5) {
  float R = lerp(.10, .94, 1 - pow(1 - Age, 3)); float w = lerp(.20, .035, Age); float n = s.n(d * .5 + o).r; float x = (r - R) / w;
  f = (x > 0 ? exp(-x * x * 9) : exp(-x * x * 1.3)) * (.35 + 1.1 * n) * edge; core = exp(-x * x * 26) * .5 * n * edge; f += saturate(1 - r / R) * .05 * step(r, R);
} else if (Kind < 3.5) {
  float x = UV.x; float n = s.n(float2(x * .35 - Age * .5, u.y * .16) + o).r - .5, n2 = s.n(float2(x * .9 - Age, u.y * .4) + o * 2).g - .5;
  float y = u.y + (n * .9 + n2 * .35) * x; float w = .62 * pow(x + .02, .38) * pow(saturate(1.02 - x), .85); float k = saturate(1 - abs(y) / max(w, .001));
  f = k * k * (3 - 2 * k) * saturate(1.3 + n2 * 2 - x * .8) * saturate(x * 14); core = pow(k, 3) * saturate(1 - x * 1.7) * 1.1;
} else if (Kind < 4.5) {
  float t = floor(Age * 5) * .37; // jumps to a new shape, like a real discharge
  [loop] for (int i = 0; i < 6; ++i) { float h = frac(sin((i + 1) * 12.99 + (Seed + t) * 78.2) * 43758.5); float an = 6.2832 * (i + h) / 6; float2 q = float2(cos(an), sin(an)); float al = dot(u, q), ac = dot(u, float2(-q.y, q.x));
    float len = lerp(.40, .95, frac(h * 7.7)); float c = s.zig(float2(al, ac), 7, h * 9 + t, .42, 2); float on = step(0, al) * smoothstep(len, len * .55, al), b = 1 - .6 * al;
    core += on * b * .006 / (c * c * 60 + .006) * saturate(1.05 - c * 12); f += on * b * .035 / (c + .035) * saturate(1 - c * 5) * .55; }
  f = f * edge + pow(saturate(1 - r * 3.6), 2) * .45; core *= edge; fade = step(frac(Age * 7.3 + Seed), .86) * sqrt(saturate(1 - Age));
} else if (Kind < 5.5) {
  float w = 1.6 / (r + .12) + Time * 5; float cs = cos(w), sn = sin(w); float2 q = float2(u.x * cs - u.y * sn, u.x * sn + u.y * cs);
  float n = s.n(q * .45 + .37).r, n2 = s.n(q * 1.3 + .11).g; float band = smoothstep(.30, .40, r) * pow(saturate(1 - (r - .34) / .66), 1.8);
  f = band * saturate(n * 1.7 + n2 * .8 - .75) * 1.7; core = exp(-pow((r - .37) / .035, 2)) * (.5 + n); fade = sin(saturate(Age) * 3.1416);
} else {
  float t = floor(Age * 4) * .41, L = Aspect * 2; float2 q = float2(UV.x * L, u.y); // units: half the width of the card; the pieces of a long bolt meet at their ends
  float c = s.zig(q, .75, Seed * 9 + t, 1.25, L); core = saturate(1.15 - c * 22) + .012 / (c * c * 14 + .012) * .5; f = .10 / (c + .10) * pow(saturate(1 - c * 1.5), 2);
  float c2 = s.zig(q, 1.1, Seed * 5 + t + .5, 1.9, L); core += saturate(1 - c2 * 40) * .5 * step(.42, s.n(float2(q.x * .11, t)).r); f *= saturate((1 - abs(u.y)) * 5); core *= saturate((1 - abs(u.y)) * 5); fade = saturate(1 - Age) * (.7 + .3 * step(.4, frac(Age * 9)));
}
float3 C = float3(CR, CG, CB); float top = max(C.r, max(C.g, C.b));
return (C * f + lerp(C, top.xxx, .62) * core) * fade * saturate((Depth - 14) / 22);
"""


def glow():
    m = Mat(SFX_PF, "M_PuffGlow", blend=SFX_B.BLEND_ADDITIVE, shading=SFX_S.MSM_UNLIT, two_sided=True, used_with_instanced_static_meshes=True)
    ins = sfx_floats(m, [("Age", .2), ("Seed", .3), ("CR", 6), ("CG", 3), ("CB", 1), ("Kind", 0), ("Aspect", 1)])
    ins.update(UV=m.node(unreal.MaterialExpressionTextureCoordinate), T=m.tex("Noise", unreal.load_asset(SFX_PF + "/T_PuffNoise"), "mask"), Depth=m.node(unreal.MaterialExpressionPixelDepth), Time=m.node(unreal.MaterialExpressionTime))
    c = m.code(GLOW, F3, ins)
    fade = m.ex(unreal.MaterialExpressionDepthFade, fade_distance_default=14.0); mul = m.ex(unreal.MaterialExpressionMultiply)
    MEL.connect_material_expressions(c, "", mul, "A"); MEL.connect_material_expressions(fade, "", mul, "B"); m.out(mul, P.MP_EMISSIVE_COLOR)
    return m.done()


def chip():
    m = Mat(SFX_PF, "M_PuffChip", used_with_instanced_static_meshes=True)
    ins = sfx_floats(m, [("CR", .3), ("CG", .3), ("CB", .3), ("Heat", 0)])
    ins["N"] = m.node(unreal.MaterialExpressionVertexNormalWS)
    c = m.code("Em = Heat * float3(9, 2.4, .35) + float3(CR, CG, CB) * .02; return float3(CR, CG, CB) * (.8 + .2 * N.z);", F3, ins, Em=F3)
    m.out(c, P.MP_BASE_COLOR); m.out(c, P.MP_EMISSIVE_COLOR, "Em"); r = m.ex(unreal.MaterialExpressionConstant, r=.78); m.out(r, P.MP_ROUGHNESS)
    return m.done()


def singularity():
    # A hole: black in the middle, a thin burning edge where the light bends round it.
    m = Mat(SFX_PF, "M_Singularity", shading=SFX_S.MSM_UNLIT)
    c = m.code("""float f = 1 - saturate(dot(normalize(N), normalize(V))); float2 q = float2(atan2(N.y, N.x) * .16, N.z * .4); float n = Texture2DSample(T, TSampler, q + Time * float2(.11, .05)).r;
float rim = pow(f, 3.2) * (.5 + n); float hot = pow(f, 9); return float3(3.2, 1.3, 8) * rim * 1.6 + float3(9, 7, 12) * hot;""", F3,
               dict(N=m.node(unreal.MaterialExpressionPixelNormalWS), V=m.node(unreal.MaterialExpressionCameraVectorWS), T=m.tex("Noise", unreal.load_asset(SFX_PF + "/T_PuffNoise"), "mask"), Time=m.node(unreal.MaterialExpressionTime)))
    m.out(c, P.MP_EMISSIVE_COLOR); return m.done()


THERMAL = r"""
// 1 scene depth, 13 custom depth (warm bodies), 14 the finished picture
float4 vs = View.BufferSizeAndInvSize; float2 px = vs.zw; float3 src = SceneTextureLookup(UV, 14, false).rgb; float sd = SceneTextureLookup(UV, 1, false).r;
float hit = 0, nearD = 1e8, core = 0; float2 g = 0; float c0 = SceneTextureLookup(UV, 13, false).r;
[loop] for (int i = 0; i < 12; ++i) { float a = i * 2.399963; float2 o = float2(cos(a), sin(a)); float d1 = SceneTextureLookup(UV + o * px * 1.3 * sqrt((i + .5) / 6.0), 13, false).r; float in1 = d1 < 1e6 ? 1 : 0; hit += in1; nearD = min(nearD, d1); g += o * (in1 > 0 && c0 < 1e6 ? clamp(d1 - c0, -30, 30) : 0); }
hit /= 12.0; float body = nearD < 1e6 ? nearD : 1000;
[loop] for (int j = 0; j < 10; ++j) { float a = j * 2.399963 + 1.3; float2 o = float2(cos(a), sin(a)); float rad = clamp(9000.0 / body, 2.5, 34.0) * sqrt((j + .5) / 10.0); core += SceneTextureLookup(UV + o * px * rad, 13, false).r < 1e6 ? .1 : 0; }
float L = dot(src, float3(.3, .55, .15)); float n = frac(sin(dot(floor(UV * vs.xy * .5) + floor(Time * 24) * 17.0, float2(12.9898, 78.233))) * 43758.5453) - .5;
// the cold world: depth outlines, distance fades to deep blue
float e = 0; { float2 q = px * 1.5; float a = SceneTextureLookup(UV + float2(q.x, 0), 1, false).r, b = SceneTextureLookup(UV - float2(q.x, 0), 1, false).r, c = SceneTextureLookup(UV + float2(0, q.y), 1, false).r, d = SceneTextureLookup(UV - float2(0, q.y), 1, false).r; e = saturate((abs(a + b - 2 * sd) + abs(c + d - 2 * sd)) / (sd * .05 + 2) - .15); }
float far = saturate(sd / 9000); float3 cold = lerp(float3(.012, .030, .085), float3(.10, .27, .42), pow(saturate(L), .8)) * lerp(1.1, .75, far) + float3(.05, .16, .24) * e * (1 - far * .6); cold += n * .035;
// heat: hot in the middle, cooler at the rim and where the shape turns away; behind something it is dimmer and torn by scan lines
float facing = saturate(1 - length(g) * .035); float occ = smoothstep(15, 60, nearD - sd); float line_ = .82 + .18 * step(.5, frac(UV.y * vs.y * .25));
float heat = saturate(.30 + .50 * pow(saturate(core), 1.6) + .28 * facing - .04 + n * .10); heat *= lerp(1, .70 * line_, occ);
float3 p0 = float3(.10, .02, .30), p1 = float3(.78, .05, .28), p2 = float3(1.0, .42, .03), p3 = float3(1.0, .92, .35), p4 = float3(1, 1, .96);
float3 hot = heat < .3 ? lerp(p0, p1, heat / .3) : heat < .6 ? lerp(p1, p2, (heat - .3) / .3) : heat < .85 ? lerp(p2, p3, (heat - .6) / .25) : lerp(p3, p4, (heat - .85) / .15);
float3 res = lerp(cold, hot, smoothstep(.12, .62, hit)); res += hot * saturate(core - hit) * .16; // glow around the body
float2 v = UV * 2 - 1; res *= 1 - dot(v, v) * .16; float wipe = saturate(Amount * 1.6 - abs(v.y) * .6); return lerp(src, res, wipe) + float3(.10, .35, .5) * wipe * (1 - wipe) * 1.2;
"""


def thermal():
    m = Mat(SFX_PF, "M_ThermalView", domain=unreal.MaterialDomain.MD_POST_PROCESS)
    m.m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    I = unreal.SceneTextureId; ins = dict(Amount=m.scalar("Amount", 1.0), Time=m.node(unreal.MaterialExpressionTime))
    for n, t in (("A", I.PPI_POST_PROCESS_INPUT0), ("B", I.PPI_SCENE_DEPTH), ("C", I.PPI_CUSTOM_DEPTH)):
        ins[n] = m.node(unreal.MaterialExpressionSceneTexture, "Color", scene_texture_id=t)
    c = m.code("float2 UV = GetDefaultSceneTextureUV(Parameters, 14);" + THERMAL, F3, ins)
    m.out(c, P.MP_EMISSIVE_COLOR); return m.done()


def sfx_struct(cls, **kw):
    s = cls()
    for k, v in kw.items():
        s.set_editor_property(k, unreal.LinearColor(*(tuple(v) + (1,))[:4]) if isinstance(v, tuple) else v)
    return s


def data():
    pool = asset("/Game/Aegis/Data", "DA_ShotPuffs", unreal.AegisPuffData, unreal.DataAssetFactory())
    big = unreal.load_asset("/Game/Aegis/Data/DA_PuffFX")
    for k in ("card", "cloud_material", "spark_material", "chunk_meshes", "chunk_material"):
        pool.set_editor_property(k, big.get_editor_property(k))
    for k, v in dict(glow_material=unreal.load_asset(SFX_PF + "/M_PuffGlow"), chip_material=unreal.load_asset(SFX_PF + "/M_PuffChip"), max_clouds=360, max_sparks=420, max_chunks=320, max_glows=200, max_lights=8,
                     chip_meshes=[unreal.load_asset("/Game/Aegis/Meshes/Slam/SM_SlamDebris_" + c) for c in "ABC"]).items():
        pool.set_editor_property(k, v)
    EAL.save_loaded_asset(pool, False)

    M, G, Q = unreal.AegisMuzzleLook, unreal.AegisSurfaceLook, unreal.AegisBurstLook
    fire, white = (10., 3.7, .7), (16., 10., 4.6)
    muzzles = [
        sfx_struct(M, id="Wraith", light=55., core=white, flame=fire, size=34., life=.042, tongue=44., side_jets=0, sparks=2, smoke=1, smoke_size=26., smoke_opacity=.12),
        sfx_struct(M, id="Breacher", light=120., core=(20., 12., 5.), flame=(12., 4., .7), size=66., life=.075, tongue=120., side_jets=5, side_jet=48., ring=60., sparks=16, spark_speed=1500., spark_cone=17., smoke=4, smoke_size=58., smoke_opacity=.24,
                   tracer_length=260., tracer_width=1.5, tracer_speed=21000.),
        sfx_struct(M, id="Kodiak", light=75., core=white, flame=fire, size=48., life=.052, tongue=74., side_jets=3, side_jet=46., sparks=5, spark_speed=1200., smoke=2, smoke_size=36., smoke_opacity=.17, tracer_width=2.6),
        sfx_struct(M, id="Vektor", light=70., core=(9., 7., 17.), flame=(4.2, 2.1, 12.), size=36., life=.06, tongue=58., arcs=52., ring=34., sparks=2, smoke=1, smoke_size=24., smoke_opacity=.08, smoke_color=(.36, .34, .5),
                   tracer_color=(3.6, 2.2, 10.), tracer_length=640., tracer_width=2.8, hit_glow=30.),
        sfx_struct(M, id="ARC9", light=90., core=(5., 11., 20.), flame=(1., 4.6, 14.), size=46., life=.08, tongue=40., arcs=84., ring=52., sparks=6, spark_speed=700., spark_cone=50., smoke=1, smoke_size=30., smoke_opacity=.08, smoke_color=(.32, .42, .52),
                   tracer_speed=0., hit_glow=58.),
        sfx_struct(M, id="Companion", core=white, flame=fire, size=44., tongue=60., side_jets=2, side_jet=36., sparks=3, smoke=1, light=70., tracer_color=(2.2, 6.5, 9.)),
        sfx_struct(M, id="Enemy", core=white, flame=(12., 3., .5), size=58., life=.07, tongue=70., side_jets=3, side_jet=48., sparks=4, smoke=1, smoke_size=44., light=90., tracer_color=(13., 3.2, .7), tracer_width=4., tracer_length=560., tracer_speed=17000.),
        sfx_struct(M, id="Enemy_Energy", core=(13., 9., 6.), flame=(12., 4., 1.4), size=60., life=.08, tongue=60., arcs=70., ring=50., sparks=3, smoke=0, light=110., tracer_color=(13., 4., 1.6), tracer_width=5., tracer_length=520., tracer_speed=15000., hit_glow=40.),
        sfx_struct(M, id="Enemy_Shock", core=(5., 11., 20.), flame=(1., 4.4, 14.), size=60., life=.08, tongue=50., arcs=80., sparks=3, smoke=0, light=110., tracer_color=(1.6, 6., 14.), tracer_width=5., tracer_length=520., tracer_speed=15000., hit_glow=46.),
        sfx_struct(M, id="Enemy_Cryo", core=(9., 13., 17.), flame=(2.6, 7., 12.), size=60., life=.08, tongue=60., ring=44., sparks=2, smoke=2, smoke_size=50., smoke_color=(.6, .7, .78), light=100., tracer_color=(3., 8., 13.), tracer_width=5., tracer_length=560., tracer_speed=16000., hit_glow=34.),
        sfx_struct(M, id="Enemy_Fire", core=(18., 10., 4.), flame=(12., 3.4, .5), size=70., life=.09, tongue=100., side_jets=2, sparks=8, smoke=2, smoke_size=50., light=130., tracer_color=(14., 4., .7), tracer_width=5.5, tracer_length=420., tracer_speed=14000.),
    ]
    off = (0., 0., 0.)
    surfaces = [
        sfx_struct(G, name="Concrete", dust=(.27, .26, .245), dust_count=10, dust_size0=9., dust_size1=74., dust_speed=900., dust_life=1.25, dust_opacity=.27, chip=(.34, .33, .31), chips=10, chip_min=1.2, chip_max=6.5, sparks=3, spark_length=18., flash_size=20.),
        sfx_struct(G, name="Metal", dust=(.13, .13, .14), dust_count=4, dust_size0=6., dust_size1=40., dust_speed=420., dust_life=.7, dust_opacity=.2, chip=(.12, .12, .13), chips=3, chip_min=.5, chip_max=1.8, chip_speed=600., chip_heat=1., sparks=15, spark_speed=1150.,
                   spark_length=34., flash=(13., 7.5, 3.), flash_size=34., light=26.),
        sfx_struct(G, name="Wood", dust=(.3, .22, .14), dust_count=6, dust_size0=8., dust_size1=52., dust_speed=600., dust_life=.9, dust_opacity=.2, chip=(.36, .23, .12), chips=13, chip_min=1.2, chip_max=7.5, chip_speed=460., sparks=0, flash_size=12.),
        sfx_struct(G, name="Sand", dust=(.36, .26, .16), dust_count=11, dust_size0=12., dust_size1=86., dust_speed=1100., dust_life=1.4, dust_opacity=.3, dust_lift=-150., dust_cone=18., chip=(.42, .3, .18), chips=5, chip_min=.5, chip_max=1.8, chip_speed=380., sparks=0, flash_size=0.),
        sfx_struct(G, name="Snow", dust=(.55, .59, .65), dust_count=11, dust_size0=11., dust_size1=80., dust_speed=1000., dust_life=1.3, dust_opacity=.28, dust_lift=-120., dust_cone=20., chip=(.78, .82, .88), chips=9, chip_min=1.2, chip_max=5., chip_speed=360., sparks=0, flash_size=0.),
        sfx_struct(G, name="Ice", dust=(.42, .52, .6), dust_count=7, dust_size0=8., dust_size1=64., dust_speed=800., dust_life=.95, dust_opacity=.2, chip=(.5, .68, .8), chips=13, chip_min=1.2, chip_max=7., chip_speed=560., sparks=4, spark=(2.4, 5., 7.), spark_length=12., flash=(2.5, 4.5, 6.), flash_size=18.),
        sfx_struct(G, name="Glass", dust=(.5, .55, .58), dust_count=4, dust_size0=6., dust_size1=42., dust_speed=600., dust_life=.6, dust_opacity=.12, chip=(.55, .7, .74), chips=14, chip_min=1., chip_max=5.5, chip_speed=640., sparks=7, spark=(4., 5.5, 6.), spark_length=9., flash=(4., 5., 5.5), flash_size=16.),
        sfx_struct(G, name="Water", dust=(.42, .47, .52), dust_count=10, dust_size0=9., dust_size1=54., dust_speed=1100., dust_life=.75, dust_opacity=.24, dust_lift=-650., dust_cone=13., chip=(.5, .58, .64), chips=12, chip_min=.4, chip_max=2.4, chip_speed=520., sparks=0, flash_size=0.),
    ]
    bursts = [
        sfx_struct(Q, name="Fire", flash=(22., 12., 5.), flash_size=1.9, flash_life=.13, ring=(2.6, 1.5, .7), ring_size=1.7, ring_life=.38, smoke=11, smoke_size0=.32, smoke_size1=1.15, smoke_speed=1.5, smoke_life=3.4, smoke_opacity=.62, smoke_lift=95.,
                   dust=16, dust_speed=3.4, dust_size=.8, dust_life=1.9, dust_opacity=.38, sparks=64, spark_speed=2100., spark_length=70., chips=20, chip_heat=1.6),
        sfx_struct(Q, name="Shock", flash=(8., 17., 30.), flash_size=1.9, flash_life=.14, arcs=6, arc_life=.42, ring=(1.6, 4.6, 9.), ring_size=1.5, ring_life=.42, fire=7, fire_color=(.35, .42, .5), fire_glow=0., fire_size=.6, fire_speed=2.2, fire_life=.8,
                   smoke=6, smoke_color=(.24, .27, .31), smoke_size0=.25, smoke_size1=.8, smoke_speed=1.2, smoke_life=1.7, smoke_opacity=.36, dust=13, dust_speed=3.2, dust_size=.7, dust_life=1.4, dust_opacity=.32, sparks=46, spark_color=(2., 7., 14.), spark_speed=1700., spark_length=46.,
                   chips=8, light_color=(.35, .72, 1.), light=900., light_life=.45),
        sfx_struct(Q, name="Singularity", flash=(16., 9., 30.), flash_size=2.3, flash_life=.18, arcs=7, arc_life=.6, ring=(4.6, 2., 11.), ring_size=1.9, ring_life=.55, smoke=9, smoke_color=(.2, .16, .3), smoke_size0=.3, smoke_size1=1., smoke_speed=1.7, smoke_life=2., smoke_opacity=.42,
                   dust=18, dust_speed=4., dust_size=.8, dust_life=1.6, dust_opacity=.34, sparks=70, spark_color=(5., 2.4, 13.), spark_speed=2300., spark_length=70., chips=14, light_color=(.55, .32, 1.), light=1600., light_life=.6),
        sfx_struct(Q, name="SingularityOpen", flash=(7., 3.6, 15.), flash_size=1.1, flash_life=.16, arcs=3, ring=(2.4, 1.1, 6.), ring_size=1.4, ring_life=.4, light_color=(.55, .32, 1.), light=500., light_life=.3),
        sfx_struct(Q, name="GravityWave", flash=(5., 2.4, 11.), flash_size=.9, flash_life=.1, arcs=4, arc_life=.2, ring=(2.2, 1., 5.), ring_size=.9, ring_life=.22, sparks=10, spark_color=(5., 2.6, 11.), spark_speed=1500., spark_cone=32., spark_length=34., light_color=(.55, .3, 1.), light=130., light_life=.22),
        sfx_struct(Q, name="GravityGrab", flash=(5., 2.5, 11.), flash_size=1.3, flash_life=.12, arcs=4, arc_life=.2, ring=(2.6, 1.2, 6.), ring_size=1.3, ring_life=.25, light_color=(.55, .3, 1.), light=50., light_life=.2),
        sfx_struct(Q, name="GravityHold", flash=(.9, .42, 2.1), flash_size=1.2, flash_life=.12, arcs=1, arc_life=.12, light_color=(.55, .3, 1.), light=14., light_life=.12),
        sfx_struct(Q, name="GravityThrow", flash=(7., 3.4, 15.), flash_size=1.5, flash_life=.1, arcs=4, arc_life=.25, ring=(3.4, 1.6, 8.), ring_size=1.6, ring_life=.3, sparks=8, spark_color=(5., 2.6, 11.), spark_speed=1100., spark_cone=40., spark_length=26., light_color=(.55, .3, 1.), light=90., light_life=.2),
        sfx_struct(Q, name="Nitrogen", flash=(3., 6., 9.), flash_size=.9, flash_life=.12, ring=(1.1, 2., 2.8), ring_size=1.7, ring_life=.5, smoke=9, smoke_color=(.6, .68, .76), smoke_size0=.2, smoke_size1=.62, smoke_speed=1.6, smoke_life=2.2, smoke_opacity=.4, smoke_lift=-60., dust=12, dust_speed=1.8, dust_size=.5, dust_life=1.6, dust_opacity=.32, sparks=16, spark_color=(1.4, 2.6, 3.6), spark_speed=900., spark_length=12., light_color=(.55, .8, 1.), light=260., light_life=.35),
        sfx_struct(Q, name="EmpSpark", flash=(4., 9., 17.), flash_size=1., flash_life=.09, arcs=2, arc_life=.18, sparks=7, spark_color=(2., 6.5, 13.), spark_speed=420., spark_length=14., light_color=(.35, .72, 1.), light=18., light_life=.12),
        sfx_struct(Q, name="PropHit", flash=(7., 3.8, 1.4), flash_size=.6, flash_life=.06, smoke=2, smoke_color=(.36, .33, .3), smoke_size0=.25, smoke_size1=1.1, smoke_speed=3., smoke_life=.8, smoke_opacity=.32, smoke_cone=35., sparks=5, spark_speed=800., spark_cone=45., spark_length=20., chips=5),
        sfx_struct(Q, name="PropBreak", smoke=8, smoke_color=(.4, .36, .32), smoke_size0=.5, smoke_size1=1.7, smoke_speed=2.2, smoke_life=1.5, smoke_opacity=.42, smoke_lift=-20., dust=9, dust_speed=2.6, dust_size=1.1, dust_life=1.3, dust_opacity=.34, sparks=8, spark_speed=900., spark_length=22., chips=16,
                   chip_color=(.24, .21, .18)),
        # Suit thrusters: a cold blue push, a ring where it leaves, air and dust that are thrown away.
        sfx_struct(Q, name="Dash", flash=(3.5, 8., 15.), flash_size=.9, flash_life=.09, ring=(1., 2.8, 5.), ring_size=.8, ring_life=.3, smoke=6, smoke_color=(.5, .56, .62), smoke_size0=.3, smoke_size1=1., smoke_speed=5., smoke_life=.6, smoke_opacity=.16, smoke_cone=24., smoke_lift=10., dust=7, dust_speed=2.6, dust_size=.8,
                   dust_life=.9, dust_opacity=.2, sparks=9, spark_color=(2., 6., 12.), spark_speed=900., spark_cone=22., spark_length=34., light_color=(.35, .72, 1.), light=60., light_life=.16),
        sfx_struct(Q, name="DoubleJump", flash=(3.5, 8., 15.), flash_size=.9, flash_life=.1, ring=(1.4, 3.8, 7.), ring_size=1.1, ring_life=.34, smoke=7, smoke_color=(.52, .58, .64), smoke_size0=.3, smoke_size1=1.1, smoke_speed=5.5, smoke_life=.7, smoke_opacity=.18, smoke_cone=30., smoke_lift=0., sparks=10, spark_color=(2., 6., 12.),
                   spark_speed=800., spark_cone=26., spark_length=30., light_color=(.35, .72, 1.), light=70., light_life=.18),
        sfx_struct(Q, name="Glide", flash=(2., 5., 9.), flash_size=.42, flash_life=.08, smoke=1, smoke_color=(.5, .56, .62), smoke_size0=.25, smoke_size1=1., smoke_speed=6., smoke_life=.5, smoke_opacity=.13, smoke_cone=14., smoke_lift=0., sparks=2, spark_color=(1.6, 5., 10.), spark_speed=700., spark_cone=16., spark_length=22.),
        sfx_struct(Q, name="Slide", smoke=5, smoke_color=(.42, .4, .37), smoke_size0=.2, smoke_size1=.9, smoke_speed=2.6, smoke_life=.9, smoke_opacity=.3, smoke_cone=50., smoke_lift=0., dust=6, dust_speed=2., dust_size=.7, dust_life=.9, dust_opacity=.26, sparks=16, spark_speed=900., spark_cone=38., spark_length=26.),
        sfx_struct(Q, name="SlideTrail", smoke=1, smoke_color=(.42, .4, .37), smoke_size0=.35, smoke_size1=1.6, smoke_speed=3., smoke_life=.8, smoke_opacity=.24, smoke_cone=30., smoke_lift=0., sparks=5, spark_speed=620., spark_cone=26., spark_length=20.),
    ]
    for g in surfaces:
        n = str(g.get_editor_property("name")); g.set_editor_property("sounds", [w for w in (sfx_wave("SFX_Impact_%s_%d" % (n, i)) for i in (1, 2, 3, 4)) if w])
        g.set_editor_property("volume", {"Metal": .5, "Glass": .5, "Sand": .34, "Snow": .34, "Water": .4}.get(n, .42))
    for q in bursts:
        w = {"Shock": ["SFX_Blast_Shock_1", "SFX_Blast_Shock_2"], "Singularity": ["SFX_Blast_Singularity"], "SingularityOpen": ["SFX_Singularity_Open"], "GravityWave": ["SFX_Gravity_Wave"], "GravityGrab": ["SFX_Gravity_Grab"], "GravityThrow": ["SFX_Gravity_Throw"]}.get(str(q.get_editor_property("name")))
        if w:
            q.set_editor_property("sounds", [x for x in map(sfx_wave, w) if x])
    d = asset("/Game/Aegis/Data", "DA_ShotFX", unreal.AegisShotFXData, unreal.DataAssetFactory())
    for k, v in dict(puffs=pool, suppressed_flash=.42, impact_attenuation=unreal.load_asset(SFX_AU + "/ATT_Impact"), muzzles=muzzles, surfaces=surfaces, bursts=bursts, singularity_mesh=singular_mesh(), grenade_mesh=grenade_mesh(), thermal_material=unreal.load_asset(SFX_PF + "/M_ThermalView")).items():
        if v is not None:
            d.set_editor_property(k, v)
    EAL.save_loaded_asset(d, False)
    print("DA_ShotFX", len(muzzles), len(surfaces), len(bursts), d.get_editor_property("grenade_mesh"), d.get_editor_property("singularity_mesh"))


def sfx_wave(n):
    p = SFX_AU + "/" + n
    return unreal.load_asset(p) if EAL.does_asset_exist(p) else None


def sounds():
    # Tools/Content/make_impact_sfx.py mixes them from CC0 recordings.
    d = ROOT + "Tools/Content/Audio/Impacts/"; k = 0
    for f in sorted(os.listdir(d)):
        if f.endswith(".wav"):
            w = imp(SFX_AU, f[:-4], d + f); EAL.save_loaded_asset(w, False); k += 1
    a = asset(SFX_AU, "ATT_Impact", unreal.SoundAttenuation, unreal.SoundAttenuationFactory()); s = a.get_editor_property("attenuation")
    s.set_editor_property("attenuation_shape_extents", unreal.Vector(250, 0, 0)); s.set_editor_property("falloff_distance", 3500.0); a.set_editor_property("attenuation", s); EAL.save_loaded_asset(a, False)
    print("SOUNDS", k)


def singular_mesh():
    p = SFX_PF + "/SM_Singularity"
    sm = unreal.load_asset(p) if EAL.does_asset_exist(p) else EAL.duplicate_asset("/Engine/BasicShapes/Sphere", p)
    sm.set_material(0, unreal.load_asset(SFX_PF + "/M_Singularity")); EAL.save_loaded_asset(sm, False)
    return sm


def grenade_mesh():
    # Tools/Content/Models/Weapons/build_shock_grenade.py exports it to Saved/Models; it wears Kodiak's materials.
    p, f = SFX_PF + "/SM_ShockGrenade", ROOT + "Saved/Models/SM_ShockGrenade.fbx"
    if EAL.does_asset_exist(p) or not os.path.exists(f):
        return unreal.load_asset(p) if EAL.does_asset_exist(p) else None
    kodiak = unreal.load_asset("/Game/Aegis/Weapons/Kodiak/SM_Kodiak_World")
    slots = {str(s.material_slot_name).split(".")[0]: s.material_interface for s in kodiak.static_materials}; print(sorted(slots))
    return mesh(SFX_PF, "SM_ShockGrenade", f, slots)


if "mat" in SFX_STEPS:
    glow(); chip(); singularity(); thermal()
if "sound" in SFX_STEPS:
    sounds()
if "data" in SFX_STEPS:
    data()
print("SHOTFX OK")
