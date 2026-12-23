"""GDD §19.7 (Karahan 22.12.2026) - the air of the chapters: M_AirParticle (rain streaks / flakes / grains placed by the vertex
shader), M_AirSplash, M_LensRain (post process), M_BodyRain (overlay on weapon + arms), M_RotorWash, their instances, DA_Air_Ch1.
Meshes: Tools/Content/Models/build_particle_meshes.py. Height map: Tools/Env/bake_rain_height.py. Safe to run again (PIE stopped)."""
import os
import unreal

AT, EAL, MEL, P = unreal.AssetToolsHelpers.get_asset_tools(), unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
DIR, MESH = "/Game/Aegis/Materials/Air", "/Game/Aegis/Environment/Shared/Particles"
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Content", "Models", "Particles")
E = unreal
F1, F3, F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT4

HEIGHT = r"""
float ground = -1e6;
if (HasMap > 0.5) { float2 m = (w.xy - MapMin.xy) / MapSize.xy; if (all(m > 0) && all(m < 1)) ground = Texture2DSampleLevel(Map, MapSampler, m, 0).r * MapSize.z + MapMin.z; }
"""
# Places one quad. Corner = UV0, Rnd = random xyz + w. Everything is relative to the camera.
PARTICLE = r"""
float3 rel = (frac(float3(RndA, RndB.x) + (Offset - Eye) / Box) - 0.5) * Box;
float R = RndB.y, R2 = frac(R * 57.31);
rel.xy += Sway * sin(Clock * (0.7 + R) + R2 * 40.0 + float2(0, 1.6));
float3 w = Eye + rel;
""" + HEIGHT + r"""
if (Low > 0) { w.z = (ground > -1e5 ? ground : Eye.z - 165) + frac(RndB.x * 3.7) * Low; rel.z = w.z - Eye.z; if (abs(rel.z) > Box * 0.5) return -At; }
if (frac(R * 7.31) > Amount * Share || w.z < ground) return -At;
float2 d = w.xy - Wash.xy; float r = length(d);
float3 push = float3(d / max(r, 1.0), 0.3) * WashPower * exp(-r * r / 1.4e6);
rel += push * 260.0;
float3 v = Velocity + push * 3200.0 - EyeVelocity * 0.8;
float dist = length(rel), wid = max(Width * (0.6 + 0.8 * R2), dist * 0.0014);
float3 ax = normalize(v), side = normalize(cross(ax, rel) + 1e-4);
float len = Length * (0.55 + 0.9 * R);
if (Round > 0.5) { ax = normalize(cross(side, rel)); float a = Clock * (R - 0.5) * 3.0 + R * 6.0; float3 s0 = side; side = s0 * cos(a) + ax * sin(a); ax = ax * cos(a) - s0 * sin(a); len = wid; }
return rel + ax * (Corner.y - 0.5) * len + side * (Corner.x - 0.5) * wid - At;
"""
PARTICLE_A = r"""
float2 c = Corner * 2 - 1;
float line_ = (1 - c.x * c.x) * smoothstep(1.0, 0.2, abs(c.y));
float dot_ = saturate(1 - dot(c, c)); dot_ *= dot_;
float soft = Soft > 0 ? saturate((Scene - Depth) / Soft) * smoothstep(Soft * 0.8, Soft * 2.6, Depth) * (0.6 + 0.4 * sin(Corner.x * 8 + RndB.y * 40 + sin(Corner.y * 6 + RndB.y * 23) * 1.8)) : 1;
return (Round > 0.5 ? dot_ : line_) * Opacity * soft * smoothstep(25, 130, Depth) * smoothstep(0.5, 0.3, Depth / Box);
"""
SPLASH = r"""
float R = RndB.y, ph = Clock * (2.2 + R) + R * 61.0, cyc = floor(ph), t = frac(ph);
float2 h2 = frac(sin(float2(dot(RndA + cyc * 0.0137, float2(127.1, 311.7)), dot(RndA + cyc * 0.0171, float2(269.5, 183.3)))) * 4375.85);
float3 w = float3(Eye.xy + (frac(h2 - Eye.xy / Box) - 0.5) * Box, Eye.z - 165.0);
""" + HEIGHT + r"""
if (ground > -1e5) w.z = ground;
float2 d = w.xy - Wash.xy;
if (frac(R * 7.31) > Amount || abs(w.z - Eye.z) > 900 || WashPower * exp(-dot(d, d) / 1.0e6) > 0.35) return -At;
float3 rel = w - Eye, side = normalize(float3(-rel.y, rel.x, 0) + 1e-4);
float s = Width * (0.6 + 0.8 * R);
return rel + side * (Corner.x - 0.5) * s * (0.6 + 1.1 * t) + float3(0, 0, 1) * Corner.y * s * 3.0 * t * (1 - t) - At;
"""
SPLASH_A = r"""
float x = Corner.x * 2 - 1, y = Corner.y, s = 0;
[unroll] for (int k = 0; k < 5; k++) { float u = (k - 2) * 0.36 + (frac(RndB.y * (17.3 + k * 5.1)) - 0.5) * 0.2; float v = 0.80 - u * u * 0.75 - 0.35 * frac(RndB.y * (41.7 + k * 3.3)); s += saturate(1 - length(float2((x - u) * 1.3, y - v)) * 9.0); }
float base = saturate(1 - length(float2(x * 1.5, y * 3.2)));
return saturate(s + base * 0.55) * Opacity * smoothstep(60, 200, Depth) * smoothstep(0.5, 0.22, Depth / Box);
"""
# Rotor wind: quads that run outwards over the ground. Kind 0 = spray, 1 = scraps of paper and leaves.
WASH = r"""
float R = RndB.y, R2 = frac(R * 57.31), life = Kind > 0.5 ? 2.6 : 1.5;
float ph = Clock / life * (0.75 + 0.5 * R2) + R * 23.0, t = frac(ph), cyc = floor(ph);
float a = 6.2831 * frac(RndA.x + cyc * 0.618);
float2 dir = float2(cos(a), sin(a));
float run = pow(t, 0.62), r = (0.10 + 0.16 * RndA.y) * Radius + run * Radius * (0.55 + 0.45 * RndB.x);
float lift = Kind > 0.5 ? 40 + 330 * RndA.y * sin(3.14 * t) * (0.5 + 0.5 * sin(t * 9 + R * 30)) : 18 + 330 * t * t * RndA.y;
float3 w = float3(Center.xy + dir * r + float2(-dir.y, dir.x) * sin(t * 5 + R * 20) * 70, Center.z + lift);
float3 rel = w - Eye;
if (frac(R * 7.31) > Strength * (Kind > 0.5 ? 0.45 : 1.3)) return -At;
float3 f = normalize(rel), side = normalize(cross(float3(0, 0, 1), f)), up = cross(f, side);
float s = Kind > 0.5 ? 14 * (0.5 + R2) : (70 + 260 * t) * (0.6 + 0.8 * R2);
float g = R * 6.28 + t * (Kind > 0.5 ? 22 : 1.2) * (R2 - 0.5);
float3 s1 = side * cos(g) + up * sin(g), u1 = up * cos(g) - side * sin(g);
if (Kind > 0.5) u1 *= 0.35 + 0.65 * abs(sin(t * 17 + R * 9));                  // it tumbles
return rel + s1 * (Corner.x - 0.5) * s + u1 * (Corner.y - 0.5) * s * (Kind > 0.5 ? 0.7 : 0.62) - At;
"""
WASH_A = r"""
float2 c = Corner * 2 - 1; float d2 = dot(c, c);
if (Kind > 0.5) return step(max(abs(c.x), abs(c.y)), 0.93) * Opacity;
float n = 0.5 + 0.5 * sin(Corner.x * 9 + RndB.y * 50 + sin(Corner.y * 7 + RndB.y * 31) * 1.7);
float soft = saturate(1 - d2); soft *= soft;
return soft * (0.45 + 0.55 * n) * Opacity * smoothstep(60, 320, Depth) * saturate((Scene - Depth) / 90.0) * saturate(Strength * 1.4);
"""
# Own drop field: beads that sit and dry, and runners that stick, slip and leave beads behind.
LENS = r"""
struct FDrops {
  float3 H(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1130, 0.0937) + 0.37); q += dot(q, q.yzx + 33.33); return frac((q.xxy + q.yzz) * q.zyx); }
  float Beads(float2 p, float t, float wet) { float2 i = floor(p), f = frac(p) - 0.5; float3 n = H(i); float age = frac(n.z + t * 0.07);
    float r = (0.10 + 0.27 * n.x * n.x) * smoothstep(0.0, 0.04, age) * smoothstep(1.0, 0.55, age); float d = length((f - (n.xy - 0.5) * 0.5) * float2(1, 0.86));
    return n.y < wet * 0.75 ? smoothstep(r, r * 0.25, d) * r * 2.6 : 0; }
  float Runs(float2 p, float t, float wet) { float col = floor(p.x); float3 c = H(float2(col, 7)); p.y += c.x * 9 + t * (0.10 + 0.16 * c.y); float2 i = floor(p), f = frac(p); float3 n = H(i + 3.7);
    if (n.z > wet * 0.62) return 0; float k = frac(t * (0.16 + 0.12 * n.x) + n.y); float slip = k * 0.12 + smoothstep(0.42, 1.0, k) * 0.76; float live = smoothstep(0.0, 0.08, k) * smoothstep(1.0, 0.86, k);
    float x = 0.5 + (n.x - 0.5) * 0.45 + sin(f.y * 5 + n.y * 20) * 0.03; float y = 0.92 - slip * 0.95;
    float2 q = (f - float2(x, y)) * float2(1, 0.26); float head = smoothstep(0.10, 0.0, length(q * float2(1, q.y > 0 ? 0.55 : 1.1)));
    float up = saturate((f.y - y) * 9) * smoothstep(0.98, 0.80, f.y), old = saturate(1 - (f.y - y) * 1.25);
    float trail = smoothstep(0.05, 0.0, abs(f.x - x)) * up * old * 0.07;
    float2 b = float2(f.x - x, (frac(f.y * 8 + n.x) - 0.5) * 0.34); float beads = smoothstep(0.05, 0.0, length(b)) * step(0.35, frac(n.y * 13 + floor(f.y * 8) * 0.37)) * up * old * 0.32;
    return max(head, max(trail, beads)) * live; }
  float Field(float2 uv, float t, float wet) { return Beads(uv * 19, t, wet) + Beads(uv * 34 + 5.3, t * 1.4, wet) * 0.6 + Runs(float2(uv.x * 9, -uv.y * 2.1), t * 1.7, wet) + Runs(float2(uv.x * 15 + 3.1, -uv.y * 3.4), t * 2.3, wet) * 0.7; }
} D;
float2 asp = float2(View.ViewSizeAndInvSize.x * View.ViewSizeAndInvSize.w, 1), q = UV * asp;
float rim = smoothstep(0.12, 0.62, length((UV - 0.5) * float2(1.15, 1)));
float wet = Wet * lerp(0.26, 0.92, rim);
float e = 0.0026, h = D.Field(q, Clock, wet);
float2 g = float2(D.Field(q + float2(e, 0), Clock, wet) - h, D.Field(q + float2(0, e), Clock, wet) - h) / e;
g = g * 0.0036 / (1 + length(g) * 0.075) * saturate(h * 4);
float2 s = clamp(UV + g / asp, 0.001, 0.999);
float3 c = SceneTextureLookup(ViewportUVToSceneTextureUV(s, 14), 14, false).rgb;
float light = saturate(dot(normalize(g + 1e-5), float2(-0.5, -0.86))) * saturate(length(g) * 22);
c = c * (1 - 0.12 * saturate(length(g) * 16)) + light * (0.035 + 0.16 * c);
return c;
"""
BODY = r"""
struct FBeads {
  float3 H(float3 p) { p = frac(p * float3(0.1031, 0.1030, 0.0973) + 0.37); p += dot(p, p.yxz + 33.33); return frac((p.xxy + p.yxx) * p.zyx); }
  float Cell(float3 p, float fill) { float3 i = floor(p), f = frac(p) - 0.5; float3 n = H(i); float r = 0.16 + 0.26 * n.x; float d = length(f - (n - 0.5) * 0.45); return n.y < fill ? sqrt(saturate(1 - d * d / (r * r))) * r : 0; }
} D;
float still = max(D.Cell(Pos * 0.95, Wet * 0.42), D.Cell(Pos * 1.9 + 7.1, Wet * 0.80) * 0.6);
float3 run = Pos * float3(0.8, 0.8, 0.34); float3 lane = D.H(float3(floor(run.xy), 3)); run.z += Clock * (0.35 + 0.9 * lane.x) + lane.y * 9;
float r = D.Cell(run, Wet * 0.30) * 0.9;
float h = max(still, r);
float3 dx = ddx(WP), dy = ddy(WP); float3 e1 = cross(dy, Nrm), e2 = cross(Nrm, dx); float det = dot(dx, e1);
float3 grad = (e1 * ddx(h) + e2 * ddy(h)) / (abs(det) > 1e-8 ? det : 1e-8);
Bump = normalize(Nrm - clamp(grad * 1.1, -1.6, 1.6));
float film = 0.10 * Wet;
// 23.12.2026: water is clear. It was 80 % black, which showed as holes on the light weapons; now a thin dark rim and a glint on the side of the sky.
float drop = smoothstep(0.02, 0.10, h), slope = saturate(1 - dot(Bump, Nrm)); float3 V = normalize(-WP);
Shine = (pow(saturate(dot(reflect(-V, Bump), normalize(float3(0.25, -0.2, 1)))), 14) * 0.55 + slope * 0.035) * drop * View.OneOverPreExposure;
return saturate(drop * (0.14 + 0.45 * saturate(slope * 1.6)) + film);
"""


def new(name, blend, shading, domain=None):
    path = DIR + "/" + name
    m = unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    if domain:
        m.set_editor_property("material_domain", domain)
    m.set_editor_property("blend_mode", blend)
    m.set_editor_property("shading_model", shading)
    m.set_editor_property("two_sided", True)
    return m


class Graph:
    def __init__(self, m):
        self.m, self.n = m, {}

    def ex(self, cls, **kw):
        e = MEL.create_material_expression(self.m, cls, -900, 90 * len(self.n))
        for k, v in kw.items():
            e.set_editor_property(k, v)
        self.n[id(e)] = e
        return e

    def scalar(self, name, v):
        return (self.ex(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=v), "")

    def vector(self, name, v=(0, 0, 0, 0), pin=""):
        if name not in self.n:
            self.n[name] = MEL.create_material_expression(self.m, unreal.MaterialExpressionVectorParameter, -900, 90 * len(self.n))
            self.n[name].set_editor_property("parameter_name", name)
            self.n[name].set_editor_property("default_value", unreal.LinearColor(*v))
        return (self.n[name], pin)

    def uv(self, i):
        return (self.ex(unreal.MaterialExpressionTextureCoordinate, coordinate_index=i), "")

    def code(self, text, out, ins, extra=()):
        c = self.ex(unreal.MaterialExpressionCustom, code=text, output_type=out)
        pins = []
        for name in ins:
            p = unreal.CustomInput(); p.set_editor_property("input_name", name); pins.append(p)
        c.set_editor_property("inputs", pins)
        outs = []
        for name, t in extra:
            o = unreal.CustomOutput(); o.set_editor_property("output_name", name); o.set_editor_property("output_type", t); outs.append(o)
        c.set_editor_property("additional_outputs", outs)
        for name, (e, pin) in ins.items():
            assert MEL.connect_material_expressions(e, pin, c, name), name
        return c

    def out(self, e, prop, pin=""):
        assert MEL.connect_material_property(e, pin, prop), prop

    def done(self):
        MEL.recompile_material(self.m)
        EAL.save_loaded_asset(self.m)
        s = MEL.get_statistics(self.m)
        print("MATERIAL", self.m.get_name(), "vs", s.num_vertex_shader_instructions, "ps", s.num_pixel_shader_instructions)


def shared(g):
    at = g.ex(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS)
    return dict(At=(at, ""), Corner=g.uv(0), RndA=g.uv(1), RndB=g.uv(2), Eye=g.vector("Eye"), Clock=g.scalar("Clock", 0))


def heightmap(g):
    t = g.ex(unreal.MaterialExpressionTextureObjectParameter, parameter_name="Map", sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE,
             texture=unreal.load_asset(HMAP))
    return dict(Map=(t, ""), HasMap=g.scalar("HasMap", 0), MapMin=g.vector("MapMin"), MapSize=g.vector("MapSize", (1, 1, 1, 0)))


def surface(g, m, alpha, color, glow, flash=0.0):
    col = g.vector("Color", color)
    g.out(col[0], P.MP_BASE_COLOR)
    g.out(alpha, P.MP_OPACITY)
    mpc = g.ex(unreal.MaterialExpressionCollectionParameter)
    mpc.set_editor_property("collection", unreal.load_asset(MPC)); mpc.set_editor_property("parameter_name", "LightningFlash")
    e = g.code("return C * (Glow + Flash * F);", F3, dict(C=g.vector("Color", color), Glow=g.scalar("Glow", glow), Flash=g.scalar("Flash", flash), F=(mpc, "")))
    g.out(e, P.MP_EMISSIVE_COLOR)
    r = g.scalar("Roughness", 0.35); g.out(r[0], P.MP_ROUGHNESS)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)


def depth(g):
    return (g.ex(unreal.MaterialExpressionPixelDepth), "")


def materials():
    T, LIT = unreal.BlendMode.BLEND_TRANSLUCENT, unreal.MaterialShadingModel.MSM_DEFAULT_LIT
    # --- rain, snow, sand
    m = new("M_AirParticle", T, LIT); g = Graph(m)
    box, rnd = g.scalar("Box", 2400), g.scalar("Round", 0)
    ins = dict(shared(g), Box=box, Offset=g.vector("Offset"), Velocity=g.vector("Velocity", (0, 0, -2900, 0)), EyeVelocity=g.vector("EyeVelocity"), Wash=g.vector("Wash"), WashPower=g.vector("Wash", pin="A"),
               Amount=g.scalar("Amount", 1), Width=g.scalar("Width", 0.35), Length=g.scalar("Length", 60), Sway=g.scalar("Sway", 0), Share=g.scalar("Share", 1), Low=g.scalar("Low", 0), Round=rnd, **heightmap(g))
    g.out(g.code(PARTICLE, F3, ins), P.MP_WORLD_POSITION_OFFSET)
    a = g.code(PARTICLE_A, F1, dict(Corner=g.uv(0), Round=rnd, Opacity=g.scalar("Opacity", 0.3), Depth=depth(g), Box=box, RndB=g.uv(2), Soft=g.scalar("Soft", 0), Scene=(g.ex(unreal.MaterialExpressionSceneDepth), "")))
    surface(g, m, a, (0.72, 0.80, 0.90, 1), 0.012, 0.5); g.done()
    # --- splashes
    m = new("M_AirSplash", T, LIT); g = Graph(m)
    box = g.scalar("Box", 1800)
    ins = dict(shared(g), Box=box, Wash=g.vector("Wash"), WashPower=g.vector("Wash", pin="A"), Amount=g.scalar("Amount", 1), Width=g.scalar("Width", 9), **heightmap(g))
    g.out(g.code(SPLASH, F3, ins), P.MP_WORLD_POSITION_OFFSET)
    a = g.code(SPLASH_A, F1, dict(Corner=g.uv(0), RndB=g.uv(2), Opacity=g.scalar("Opacity", 0.4), Depth=depth(g), Box=box))
    surface(g, m, a, (0.75, 0.82, 0.90, 1), 0.012, 0.4); g.done()
    # --- rotor wind
    m = new("M_RotorWash", T, LIT); g = Graph(m)
    kind, strength = g.scalar("Kind", 0), g.scalar("Strength", 1)
    ins = dict(shared(g), Center=g.vector("Center"), Radius=g.scalar("Radius", 2400), Strength=strength, Kind=kind)
    g.out(g.code(WASH, F3, ins), P.MP_WORLD_POSITION_OFFSET)
    a = g.code(WASH_A, F1, dict(Corner=g.uv(0), RndB=g.uv(2), Kind=kind, Strength=strength, Opacity=g.scalar("Opacity", 0.16), Depth=depth(g), Scene=(g.ex(unreal.MaterialExpressionSceneDepth), "")))
    surface(g, m, a, (0.62, 0.70, 0.78, 1), 0.004, 0.2); g.done()
    # --- drops on the screen
    m = new("M_LensRain", unreal.BlendMode.BLEND_OPAQUE, unreal.MaterialShadingModel.MSM_UNLIT, unreal.MaterialDomain.MD_POST_PROCESS); g = Graph(m)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    st = g.ex(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    c = g.code("float4 keep = Scene * 0;\n" + LENS.replace("return c;", "return c + keep.rgb;"), F3, dict(UV=g.uv(0), Wet=g.scalar("Wet", 0), Clock=g.scalar("Clock", 0), Scene=(st, "Color")))
    g.out(c, P.MP_EMISSIVE_COLOR); g.done()
    # --- beads on weapon and arms
    body_rain()


def body_rain():
    """water on the weapon and the arms"""
    T, LIT = unreal.BlendMode.BLEND_TRANSLUCENT, unreal.MaterialShadingModel.MSM_DEFAULT_LIT
    m = new("M_BodyRain", T, LIT); g = Graph(m)
    m.set_editor_property("two_sided", False)
    m.set_editor_property("used_with_skeletal_mesh", True)
    m.set_editor_property("tangent_space_normal", False)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    vi = g.ex(unreal.MaterialExpressionVertexInterpolator)
    pos = g.ex(unreal.MaterialExpressionPreSkinnedPosition)
    MEL.connect_material_expressions(pos, "", vi, "")
    wp = g.ex(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
    b = g.code(BODY, F1, dict(Pos=(vi, ""), WP=(wp, ""), Nrm=(g.ex(unreal.MaterialExpressionVertexNormalWS), ""), Wet=g.scalar("Wet", 0), Clock=g.scalar("Clock", 0)), [("Bump", F3), ("Shine", F1)])
    g.out(b, P.MP_OPACITY, "return"); g.out(b, P.MP_NORMAL, "Bump"); g.out(b, P.MP_EMISSIVE_COLOR, "Shine")
    for prop, v in ((P.MP_ROUGHNESS, 0.06), (P.MP_SPECULAR, 0.75)):
        e = g.ex(unreal.MaterialExpressionConstant, r=v); g.out(e, prop)
    g.out(g.vector("Color", (0.02, 0.024, 0.028, 1))[0], P.MP_BASE_COLOR); g.done()


def instance(name, parent, scalars, color=None, tex=None, vectors=None):
    path = DIR + "/" + name
    mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(name, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(DIR + "/" + parent))
    for k, v in scalars.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    if color:
        MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*color, 1))
    for k, v in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    if tex:
        MEL.set_material_instance_texture_parameter_value(mi, "Map", tex)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def meshes():
    for n in ("SM_RainVolume", "SM_RainSplash", "SM_Downwash"):
        if EAL.does_asset_exist(MESH + "/" + n):
            continue
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        d = ui.static_mesh_import_data
        d.set_editor_property("remove_degenerates", False); d.set_editor_property("auto_generate_collision", False); d.set_editor_property("generate_lightmap_u_vs", False)
        t = unreal.AssetImportTask()
        for k, v in dict(filename=os.path.join(SRC, n + ".fbx"), destination_path=MESH, destination_name=n, automated=True, replace_existing=True, save=False, options=ui).items():
            t.set_editor_property(k, v)
        AT.import_asset_tasks([t])
        sm = unreal.load_asset(MESH + "/" + n)
        sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        bs = sub.get_lod_build_settings(sm, 0)
        for k, v in dict(remove_degenerates=False, use_full_precision_u_vs=True, generate_lightmap_u_vs=False, recompute_normals=False, recompute_tangents=False).items():
            bs.set_editor_property(k, v)
        sub.set_lod_build_settings(sm, 0, bs)
        EAL.save_loaded_asset(sm)
        print("MESH", n, "tris", sm.get_num_triangles(0), "uv", sub.get_num_uv_channels(sm, 0))


def layer(mat, box, share=(1, 1, 1), start=0.0):
    l = unreal.AegisAirLayer()
    l.set_editor_property("material", mat); l.set_editor_property("box", box)
    l.set_editor_property("wind_share", unreal.Vector(*[float(s) for s in share])); l.set_editor_property("from_amount", start)
    return l


def data(name, **kw):
    path = "/Game/Aegis/Data/" + name
    if EAL.does_asset_exist(path):
        da = unreal.load_asset(path)
    else:
        f = unreal.DataAssetFactory(); f.set_editor_property("data_asset_class", unreal.AegisAirTuning)
        da = AT.create_asset(name, "/Game/Aegis/Data", unreal.AegisAirTuning, f)
    for k, v in kw.items():
        da.set_editor_property(k, v)
    EAL.save_loaded_asset(da)
    return da


HMAP = DIR + "/T_RainHeight_Ch1"
MPC = str(unreal.load_asset("/Game/Aegis/Data/DA_WeatherTuning").get_editor_property("weather_collection").get_path_name()) if unreal.load_asset("/Game/Aegis/Data/DA_WeatherTuning") else ""


def run():
    if getattr(__import__("builtins"), "air_body_only", False):
        body_rain()
        return
    if not EAL.does_asset_exist(HMAP):
        print("STOP: run Tools/Env/bake_rain_height.py on L_Ch1_RustyRain first")
        return
    meshes()
    materials()
    from_map = dict(MapMin=(-19500, -10000, -1600, 0), MapSize=(47000, 17500, 6800, 0))
    tex = unreal.load_asset(HMAP)
    rain = instance("MI_Air_Rain", "M_AirParticle", dict(Width=0.42, Length=96, Opacity=0.62, Round=0, Sway=0, Glow=0.030, HasMap=1), tex=tex, vectors=from_map)
    splash = instance("MI_Air_RainSplash", "M_AirSplash", dict(Width=5.5, Opacity=0.55, Glow=0.02, HasMap=1), tex=tex, vectors=from_map)
    mist = instance("MI_Air_MistCh1", "M_AirParticle", dict(Round=1, Width=640, Opacity=0.085, Share=0.014, Low=210, Soft=120, Glow=0.004, Flash=0.08, HasMap=1), color=(0.42, 0.50, 0.58), tex=tex, vectors=from_map)
    spray = instance("MI_Air_RainSpray", "M_AirParticle", dict(Round=1, Width=150, Opacity=0.045, Share=0.05, Low=70, Soft=50, Glow=0.004, Flash=0.08, HasMap=1), color=(0.55, 0.62, 0.70), tex=tex, vectors=from_map)
    instance("MI_Rotor_Spray", "M_RotorWash", dict(Kind=0, Opacity=0.34, Glow=0.42))
    instance("MI_Rotor_Scraps", "M_RotorWash", dict(Kind=1, Opacity=0.95, Glow=0.30, Flash=0.05), color=(0.36, 0.32, 0.25))
    vol = lambda n: unreal.load_asset(MESH + "/" + n)
    da = data("DA_Air_Ch1", volume_mesh=vol("SM_RainVolume"), layers=[layer(rain, 2400), layer(mist, 5200, (0.10, 0.10, 0)), layer(spray, 2600, (0.55, 0.55, 0))], splash_mesh=vol("SM_RainSplash"), splash_material=splash,
              lens_material=unreal.load_asset(DIR + "/M_LensRain"), body_material=unreal.load_asset(DIR + "/M_BodyRain"))
    w = unreal.load_asset("/Game/Aegis/Data/DA_WeatherTuning")
    w.set_editor_property("air", da); EAL.save_loaded_asset(w)
    print("AIR done")


run()
