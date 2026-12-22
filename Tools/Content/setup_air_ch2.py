"""GDD §7.2, §19.7 - the air of Chapter 2: a snow storm (flakes, fast streaks, spindrift over the ground), frost that grows on the visor
with breath fog, snow that settles on weapon and arms. DA_Air_Ch2 for the AAegisAirActor of the level. Needs setup_air.py first; safe to run again."""
import unreal
_r = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
exec(open(_r + "Tools/Content/setup_air.py", encoding="utf-8").read().rsplit("\nrun()", 1)[0])
LENS_FROST = r"""
struct FF { float h(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1130, 0.0937) + 0.37); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
  float2 h2(float2 p) { return float2(h(p), h(p + 17.3)); }
  float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); }
  // Ferns of ice: branches that fork off stems, two sizes, bent by noise so that no grid shows.
  float fern(float2 p, float seed) { float c = floor(p.x + seed), x = frac(p.x + seed) - 0.5, s = 0;
    x += (n(float2(c * 7.1, p.y * 1.3)) - 0.5) * 0.7; float y = p.y + abs(x) * 1.15 * (h(float2(c, seed)) > 0.5 ? 1 : -1);
    float k = floor(y * 7), f = abs(frac(y * 7) - 0.5) * 2, len = 0.18 + 0.32 * h(float2(k, c + seed));
    s = smoothstep(0.55, 1.0, f) * smoothstep(len, len * 0.45, abs(x)); return max(s, smoothstep(0.045, 0.0, abs(x))); }
  float frost(float2 q) { float2 w = q + 0.05 * float2(n(q * 7), n(q * 7 + 9)); float2 r1 = float2(w.x * 0.80 - w.y * 0.60, w.x * 0.60 + w.y * 0.80), r2 = float2(w.x * 0.42 + w.y * 0.91, w.y * 0.42 - w.x * 0.91), r3 = float2(w.x * 0.98 - w.y * 0.17, w.x * 0.17 + w.y * 0.98);
    return max(max(fern(r1 * 4.5, 0.0), fern(r2 * 7, 3.7) * 0.8), fern(r3 * 11, 8.1) * 0.6) * 0.75 + n(w * 19) * 0.30; } } D;
float2 asp = float2(View.ViewSizeAndInvSize.x * View.ViewSizeAndInvSize.w, 1), q = UV * asp;
float2 c2 = abs(UV - 0.5) * 2; float edge = pow(pow(c2.x, 3.2) + pow(c2.y, 3.0), 0.32);
float reach = lerp(1.35, 0.86, Wet) + (D.n(q * 3.1 + 2) - 0.5) * 0.42;
float m = smoothstep(reach, reach + 0.34, edge);
float f = D.frost(q), e = 0.004, g1 = D.frost(q + float2(e, 0)), g2 = D.frost(q + float2(0, e));
float body = saturate(m * (0.42 + f)) ;
float2 g = float2(g1 - f, g2 - f) / e * 0.00010 * m;
float2 s = clamp(UV + g / asp, 0.001, 0.999);
float3 c = SceneTextureLookup(ViewportUVToSceneTextureUV(s, 14), 14, false).rgb;
// Breath: every 3.4 s a soft cloud on the lower glass that shrinks again.
float t = frac(Clock / 3.4), puff = smoothstep(0.0, 0.16, t) * smoothstep(1.0, 0.20, t);
float fog = puff * smoothstep(0.62, 0.05, length((UV - float2(0.5, 1.06)) * float2(1.25, 1.5))) * (0.55 + 0.45 * D.n(q * 6 + Clock * 0.05)) * saturate(Wet * 1.6) * 0.42;
float lum = dot(c, float3(0.3, 0.5, 0.2)); float3 white = float3(0.60, 0.76, 0.92) * (0.10 + 0.75 * lum + 0.16 * f);
c = lerp(c, white, saturate(body * 0.72)); c = lerp(c, float3(0.62, 0.72, 0.82) * (0.10 + 0.8 * lum), fog);
return c;
"""
BODY_SNOW = r"""
struct FB { float h(float3 p) { p = frac(p * 0.1031 + 0.37); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float n(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y), lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); } } D;
float a = D.n(Pos * 0.9) * 0.5 + D.n(Pos * 2.6) * 0.32 + D.n(Pos * 7.0) * 0.18;
float up = Nrm.z * 0.5 + 0.5, need = lerp(1.05, 0.40, Wet * smoothstep(0.35, 0.95, up));
float flake = step(0.988, D.h(floor(Pos * 3.2))) * Wet * 0.6;
Bump = normalize(Nrm + (float3(D.n(Pos * 5), D.n(Pos * 5 + 9), D.n(Pos * 5 + 23)) - 0.5) * 0.5);
return saturate(smoothstep(need, need + 0.13, a) * 0.92 + flake);
"""


def materials_ch2():
    m = new("M_LensFrost", unreal.BlendMode.BLEND_OPAQUE, unreal.MaterialShadingModel.MSM_UNLIT, unreal.MaterialDomain.MD_POST_PROCESS); g = Graph(m)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    st = g.ex(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    c = g.code("float4 keep = Scene * 0;\n" + LENS_FROST.replace("return c;", "return c + keep.rgb;"), F3, dict(UV=g.uv(0), Wet=g.scalar("Wet", 0), Clock=g.scalar("Clock", 0), Scene=(st, "Color")))
    g.out(c, P.MP_EMISSIVE_COLOR); g.done()
    m = new("M_BodySnow", unreal.BlendMode.BLEND_TRANSLUCENT, unreal.MaterialShadingModel.MSM_DEFAULT_LIT); g = Graph(m)
    m.set_editor_property("two_sided", False); m.set_editor_property("used_with_skeletal_mesh", True); m.set_editor_property("tangent_space_normal", False)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    vi = g.ex(unreal.MaterialExpressionVertexInterpolator); MEL.connect_material_expressions(g.ex(unreal.MaterialExpressionPreSkinnedPosition), "", vi, "")
    b = g.code(BODY_SNOW, F1, dict(Pos=(vi, ""), Nrm=(g.ex(unreal.MaterialExpressionVertexNormalWS), ""), Wet=g.scalar("Wet", 0)), [("Bump", F3)])
    g.out(b, P.MP_OPACITY, "return"); g.out(b, P.MP_NORMAL, "Bump")
    g.out(g.ex(unreal.MaterialExpressionConstant, r=0.85), P.MP_ROUGHNESS); g.out(g.vector("Color", (0.72, 0.80, 0.90, 1))[0], P.MP_BASE_COLOR); g.done()


def run_ch2():
    materials_ch2()
    vol = unreal.load_asset(MESH + "/SM_RainVolume"); C = (0.80, 0.88, 1.0)
    tex, MAP = unreal.load_asset(DIR + "/T_RainHeight_Ch2"), dict(MapMin=(-11000, -9000, -3200, 0), MapSize=(46500, 18000, 7000, 0))      # Tools/Env/bake_rain_height.py
    flakes = instance("MI_Air_Snow", "M_AirParticle", dict(Round=1, Width=3.0, Opacity=0.95, Share=1, Sway=22, Glow=0.12, HasMap=1), color=C, tex=tex, vectors=MAP)
    near = instance("MI_Air_SnowNear", "M_AirParticle", dict(Round=1, Width=1.5, Opacity=0.9, Share=1, Sway=10, Glow=0.12, HasMap=1), color=C, tex=tex, vectors=MAP)
    streak = instance("MI_Air_SnowStreak", "M_AirParticle", dict(Round=0, Width=1.5, Length=60, Opacity=0.55, Share=1, Sway=6, Glow=0.10, HasMap=1), color=C, tex=tex, vectors=MAP)
    drift = instance("MI_Air_Spindrift", "M_AirParticle", dict(Round=1, Width=460, Opacity=0.16, Share=0.040, Low=150, Soft=90, Glow=0.045, HasMap=1), color=(0.60, 0.72, 0.86), tex=tex, vectors=MAP)
    cloud = instance("MI_Air_SnowCloud", "M_AirParticle", dict(Round=1, Width=1100, Opacity=0.08, Share=0.014, Low=900, Soft=260, Glow=0.030, HasMap=1), color=(0.52, 0.64, 0.80), tex=tex, vectors=MAP)
    data("DA_Air_Ch2", volume_mesh=vol, roof_height=700.0, wind=unreal.Vector(620, 330, -210), toward_player=520.0, turn_time=1.6, gust_share=0.45, gust_period=7.0,
         layers=[layer(flakes, 1500), layer(flakes, 3000), layer(near, 900, (0.7, 0.7, 0.8)), layer(streak, 1700, (1.7, 1.7, 1.0)), layer(streak, 3600, (1.9, 1.9, 1.0)), layer(drift, 4600, (1.1, 1.1, 0)), layer(cloud, 9000, (0.9, 0.9, 0))],
         lens_material=unreal.load_asset(DIR + "/M_LensFrost"), lens_amount=0.55, lens_look_up=0.25, lens_in_time=9.0, lens_dry_time=6.0,
         body_material=unreal.load_asset(DIR + "/M_BodySnow"), body_in_time=14.0, body_dry_time=25.0)
    print("AIR CH2 done")


run_ch2()
