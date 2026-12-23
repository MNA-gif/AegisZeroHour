"""GDD 21.12 - M_NitrogenCloud (nitrogen burst, frozen steam in Chapter 2) as a real volume: the ray through the sphere is walked in 12 steps
through moving noise, up to the wall behind it. Before 23.12.2026 it was a painted sphere with a visible outline. Run it on the test map."""
import unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
MIST = r"""
if (TwoSidedSign > 0) return float4(0, 0, 0, 0);          // only the far side is drawn, so it also works from the inside
float3 ro = EyeL / 50, rd = (PosL - EyeL) / 50; float tMax = min(1, Scene / max(Pix, 1));
float a = dot(rd, rd), b = dot(ro, rd), c = dot(ro, ro) - 1, disc = b * b - a * c; if (disc <= 0) return float4(0, 0, 0, 0);
float t0 = max(0, (-b - sqrt(disc)) / a); if (tMax <= t0) return float4(0, 0, 0, 0);
const int N = 12; float dt = (tMax - t0) / N, len = length(PosW - EyeW) * dt, trans = 1, lum = 0;
float jit = InterleavedGradientNoise(Parameters.SvPosition.xy, View.StateFrameIndexMod8);
[loop] for (int i = 0; i < N; ++i) {
  float t = t0 + dt * (i + jit); float3 p = ro + rd * t, w = EyeW + (PosW - EyeW) * t; float body = saturate(1 - dot(p, p));
  float2 q = w.xy + float2(w.z * .7, -w.z * .4), q2 = float2(w.x + w.y * .5, w.z * 1.5);
  float n = T.SampleLevel(TSampler, q / 1050 + Time * float2(.011, .006), 0).r * .55 + T.SampleLevel(TSampler, q2 / 620 - Time * float2(.008, .021), 0).g * .45;
  float fine = T.SampleLevel(TSampler, (q + q2) / 260 + Time * float2(-.03, .02), 0).b;
  float d = saturate((n + (fine - .5) * .28) * 2.6 - 1.55 + body * .95) * smoothstep(0, .55, body) * smoothstep(0, 90, t * length(PosW - EyeW));
  float s = exp(-d * len * .010 * Opacity * 1.6); lum += trans * (1 - s) * (.62 + .30 * p.z + .55 * saturate(n * 1.6 - .5)); trans *= s; }
float al = 1 - trans; return float4(Color.rgb * lum / max(al, 1e-3), al);
"""


def mist():
    m = Mat("/Game/Aegis/Materials/Ch2", "M_NitrogenCloud", blend=unreal.BlendMode.BLEND_TRANSLUCENT, shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, disable_depth_test=True)
    S = unreal.MaterialPositionTransformSource
    wp = m.ex(unreal.MaterialExpressionWorldPosition); eye = m.ex(unreal.MaterialExpressionCameraPositionWS)
    def local(e):
        x = m.ex(unreal.MaterialExpressionTransformPosition, transform_source_type=S.TRANSFORMPOSSOURCE_WORLD, transform_type=S.TRANSFORMPOSSOURCE_LOCAL)
        assert MEL.connect_material_expressions(e, "", x, ""); return (x, "")
    c = m.code(MIST, F4, dict(PosW=(wp, ""), EyeW=(eye, ""), PosL=local(wp), EyeL=local(eye), Scene=m.node(unreal.MaterialExpressionSceneDepth), Pix=m.node(unreal.MaterialExpressionPixelDepth), TwoSidedSign=m.node(unreal.MaterialExpressionTwoSidedSign),
                              Time=m.node(unreal.MaterialExpressionTime), T=m.tex("Noise", unreal.load_asset("/Game/Aegis/Effects/Puffs/T_PuffNoise"), "mask"), Color=m.vector("Color", (.24, .36, .52, 1)), Opacity=m.scalar("Opacity", .85)))
    rgb = m.ex(unreal.MaterialExpressionComponentMask, r=True, g=True, b=True, a=False); al = m.ex(unreal.MaterialExpressionComponentMask, r=False, g=False, b=False, a=True)
    for x in (rgb, al): MEL.connect_material_expressions(c, "", x, "")
    m.out(rgb, P.MP_EMISSIVE_COLOR); m.out(al, P.MP_OPACITY)
    return m.done()


mist()
# the steam round the pipes and over the turbine pit
_st = unreal.load_asset("/Game/Aegis/Materials/Ch2/MI_FrozenSteam")
if _st:
    MEL.set_material_instance_vector_parameter_value(_st, "Color", unreal.LinearColor(.13, .19, .27, 1)); MEL.set_material_instance_scalar_parameter_value(_st, "Opacity", .6)
    MEL.update_material_instance(_st); EAL.save_loaded_asset(_st)
