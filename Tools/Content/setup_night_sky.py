import unreal
# GDD §18.4 Night sky · M_NightSky (one procedural dome material, no textures) + MI_Sky_Ch1 / MI_Sky_Ch2 / MI_Sky_Menu, and the
# dome placed in the levels (tag "NightSky"). Not in GDD §11: Karahan 21.12.2026.
#  - three star layers (size, brightness, colour, slow twinkle), kept at least one pixel wide so they never shimmer
#  - Milky Way band with dark dust lanes and its own dust of faint stars
#  - moon with craters, limb shading and a halo; drifting cloud layer that hides stars, silver near the moon and
#    lit from below by the town at the horizon; aurora curtains (chapter 2)
#  - the sky lights nothing: unlit, no shadow, far outside the fog (the fog's cutoff distance excludes it)
# Run with PIE stopped:  SKY_LEVELS = [...] (default: both chapters and the menu). Safe to run again.

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MAT = "/Game/Aegis/Materials/Sky"
MPC = "/Game/Aegis/Environment/Weather/MPC_Weather"
RADIUS = 500000.0          # cm; the fog stops at FOG_CUTOFF
FOG_CUTOFF = 300000.0

HLSL = r"""
struct FS {
  // + 0.37: without it cell 0 lands on 0 or 1 by rounding, which drew a seam through the clouds at d.y = 0
  float h1(float3 p) { p = frac(p * 0.1031 + 0.37); p += dot(p, p.yzx + 33.33); return frac((p.x + p.y) * p.z); }
  float3 h3(float3 p) { p = frac(p * float3(0.1031, 0.1030, 0.0973) + 0.37); p += dot(p, p.yxz + 33.33); return frac((p.xxy + p.yxx) * p.zyx); }
  float vn(float3 p) { float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h1(i), h1(i + float3(1,0,0)), f.x), lerp(h1(i + float3(0,1,0)), h1(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h1(i + float3(0,0,1)), h1(i + float3(1,0,1)), f.x), lerp(h1(i + float3(0,1,1)), h1(i + float3(1,1,1)), f.x), f.y), f.z); }
  float fbm(float3 p, int oct) { float s = 0.0; float a = 0.5; for (int k = 0; k < oct; k++) { s += a * vn(p); p = p * 2.03 + 17.1; a *= 0.5; } return s; }
  // One layer: a jittered star in some of the cells the unit sphere passes through.
  float3 stars(float3 d, float n, float share, float size, float px, float t) {
    float3 p = d * n; float3 c0 = floor(p); float3 sum = 0.0;
    for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) {
      float3 c = c0 + float3(x, y, z); float3 r = h3(c);
      if (r.x > share) continue;
      float3 s = normalize(c + 0.2 + 0.6 * h3(c + 7.7)) * n;
      if (any(floor(s) != c)) continue;                                  // the star left its cell: skip, no doubles
      float w = max(size, px * n * 0.75); float q = length(p - s) / w;
      float mag = pow(r.y, 5.0) * 0.95 + 0.05;                            // few bright ones, many faint ones
      float keep = (size * size) / (w * w);                              // a widened star keeps its energy
      float tw = 1.0 + 0.35 * sin(t * (1.5 + 4.0 * r.z) + r.y * 60.0);
      float3 col = lerp(float3(1.0, 0.72, 0.5), float3(0.62, 0.78, 1.0), smoothstep(0.15, 0.75, r.z));
      sum += col * (exp(-q * q * 2.5) + 0.05 * mag / (0.4 + q * q * 2.0) * step(0.6, mag)) * mag * keep * tw;
    }
    return sum;
  }
  // A hanging curtain seen from below: the ridge line of slow warped noise (1 on the fold, 0 away from it).
  float curtain(float2 p, float t) {
    float2 w = float2(vn(float3(p * 0.9, t * 0.05)), vn(float3(p * 0.9 + 21.0, t * 0.04))) - 0.5;
    float2 q = p + w * 1.5;
    float fold = 1.0 - abs(vn(float3(q.x * 0.55, q.y * 1.5, t * 0.03 + 5.0)) * 2.0 - 1.0);
    float rays = 0.55 + 0.9 * vn(float3(q.x * 9.0 + w.y * 6.0, q.y * 2.0, t * 0.35));
    return pow(saturate(fold), 14.0) * rays;
  }
};
FS s;
float3 d = normalize(Dir);
float px = max(length(fwidth(d)), 1e-5);
float up = saturate(d.z);
float t = Time;

// Base: deep zenith, haze to the horizon, a warm town glow on one side.
float haze = pow(1.0 - up, 6.0);
float3 col = lerp(Zenith, Horizon, pow(1.0 - up, 2.5));
float side = saturate(dot(normalize(d.xy + 1e-4), normalize(GlowDir.xy)) * 0.5 + 0.5);
col += Glow * pow(1.0 - up, 9.0) * (0.35 + 0.65 * side * side);

// Milky Way.
float3 bn = normalize(BandDir);
float lat = dot(d, bn);
float n1 = s.fbm(d * 3.2 + 4.0, 5), n2 = s.fbm(d * 9.0 + 11.0, 4);
float band = exp(-pow(lat + (n1 - 0.5) * 0.16, 2.0) * 22.0);
float lane = smoothstep(0.42, 0.66, s.fbm(d * float3(6.0, 6.0, 9.0) + 30.0, 5)) * exp(-pow(lat, 2.0) * 90.0);
float milk = band * (0.25 + 1.3 * n1 * n2 * 2.0) * (1.0 - 0.85 * lane);
float3 sky = lerp(float3(0.45, 0.55, 0.85), float3(1.0, 0.82, 0.66), saturate(n2 * 1.4 - 0.2)) * milk * Milky;

// Stars.
sky += s.stars(d, 38.0, 0.30, 0.040, px, t) * 5.0 * Stars;
sky += s.stars(d, 85.0, 0.34, 0.055, px, t * 1.3) * 1.6 * Stars;
sky += s.stars(d, 170.0, 0.22 + 0.5 * band * (1.0 - lane), 0.075, px, 0.0) * 0.55 * Stars;

// Moon.
float3 m = normalize(MoonDir);
float md = dot(d, m); float ang = acos(min(md, 0.999999));
float disc = smoothstep(MoonSize, MoonSize - max(px * 1.5, MoonSize * 0.02), ang);
float3 mx = normalize(cross(float3(0, 0, 1), m)); float3 my = cross(m, mx);
float2 mu = float2(dot(d, mx), dot(d, my)) / max(sin(MoonSize), 1e-4);
float mz = sqrt(saturate(1.0 - dot(mu, mu)));
float3 mp = float3(mu, mz);
float maria = smoothstep(0.38, 0.62, s.fbm(mp * 1.7 + 5.0, 5));
float rough = s.fbm(mp * 7.0 + 2.0, 4);
float lit = saturate(dot(normalize(mp + (rough - 0.5) * 0.25), normalize(float3(0.55, 0.35, 0.75))) * 1.25);
float3 moon = MoonColor * lerp(0.42, 1.0, 1.0 - 0.75 * maria) * (0.72 + 0.5 * rough) * lit;
sky = lerp(sky, moon, disc);
float halo = exp(-ang * 9.0) * 0.10 + exp(-ang * 34.0) * 0.35;
col += MoonColor * halo * 0.09 * (1.0 - disc);

// Aurora.
[branch] if (Aurora > 0.001)
{
  // March up through the glowing layer: green at the lower edge, violet at the top.
  float3 au = 0.0; float j = frac(sin(dot(d.xy, float2(12.99, 78.23))) * 43758.5);
  const int N = 18;
  for (int i = 0; i < N; i++)
  {
    float h = (i + j) / N;
    float2 q = d.xy / (max(d.z, 0.02) + 0.12) * (1.0 + h * 0.55);
    float3 c = lerp(float3(0.06, 1.0, 0.45), float3(0.50, 0.12, 0.95), smoothstep(0.15, 0.95, h));
    au += c * s.curtain(q + float2(3.1, 1.7), t) * smoothstep(0.0, 0.08, h) * exp(-h * 2.6) / N * 2.4;
  }
  float where = saturate(0.25 + dot(normalize(d.xy + 1e-4), normalize(AuroraDir.xy)) * 1.1);
  sky += au * Aurora * smoothstep(0.03, 0.22, d.z) * where;
}

// Clouds: a flat layer seen in perspective, drifting.
float2 cp = d.xy / (up + 0.18);
float cn = s.fbm(float3(cp * CloudScale + Wind.xy * t, 0.02 * t), 6);
float cn2 = s.fbm(float3(cp * CloudScale * 0.35 + Wind.xy * t * 0.5 + 9.0, 3.0), 3);
float dens = smoothstep(1.0 - CloudCover, 1.25 - CloudCover, cn * 0.75 + cn2 * 0.55);
float thick = smoothstep(1.02 - CloudCover, 1.5 - CloudCover, cn * 0.75 + cn2 * 0.55);
float3 cc = CloudColor * (0.55 + 0.9 * (1.0 - thick));
cc += MoonColor * (exp(-ang * 3.2) * 0.05 + exp(-ang * 11.0) * 0.13) * (1.0 - 0.75 * thick);         // silver lining
cc += Glow * (0.18 + 0.82 * side) * pow(1.0 - up, 3.0) * 0.8;                                         // lit by the town from below
dens *= smoothstep(-0.02, 0.10, d.z);
// Thunderstorm: the clouds light up from inside round the strike, and a branched bolt stands on the horizon.
if (Storm > 0.0)
{
  float2 az = normalize(d.xy + 1e-5);
  float across = atan2(StormDir.x * az.y - StormDir.y * az.x, dot(StormDir.xy, az)), high = d.z;
  float seed = StormDir.z;
  float lit = Flash * exp(-(across * across * 1.6 + high * high * 2.4));
  cc += float3(0.42, 0.50, 0.72) * lit * (0.25 + 1.3 * cn2) * (1.25 - 0.8 * thick) * Storm;
  float bolt = 0.0;
  [loop] for (int b = 0; b < 4; b++)
  {
    float top = b == 0 ? 0.50 : 0.36 - b * 0.07;                                    // branches leave the trunk lower down
    float fall = saturate((top - high) / top);
    float trunk = (s.fbm(float3(high * 9.0, seed, 1.0), 5) - 0.5) * 0.34;
    float x0 = trunk + (b == 0 ? 0.0 : (b % 2 ? 1.0 : -1.0) * fall * (0.10 + 0.05 * b) + (s.fbm(float3(high * 16.0, seed + b * 7.0, 4.0), 4) - 0.5) * 0.16 * fall);
    float w0 = (b == 0 ? 0.0016 : 0.0008) * (0.5 + high * 1.4);
    float dx = abs(across - x0);
    bolt += (saturate(1.6 - dx / w0) * (b == 0 ? 1.0 : 0.5) + 0.05 * exp(-dx * 55.0)) * step(high, top) * smoothstep(0.0, 0.015, high) * (b == 0 ? 1.0 : 1.0 - fall * 0.8);
  }
  sky += float3(0.75, 0.86, 1.0) * bolt * Flash * 9.0 * Storm;
  dens *= 1.0 - saturate(bolt * Flash * 1.2) * smoothstep(0.42, 0.20, high);      // below the cloud base the bolt is in the open
}
col = lerp(col + sky * smoothstep(0.0, 0.16, d.z) * (1.0 - haze), cc, dens * 0.96);
return max(col, 0.0) * Brightness;
"""

VECTORS = {"Zenith": (0.0016, 0.0026, 0.0060), "Horizon": (0.010, 0.013, 0.022), "Glow": (0.10, 0.042, 0.014), "GlowDir": (1.0, 0.0, 0.0),
           "BandDir": (0.55, 0.62, 0.42), "MoonDir": (0.627, -0.526, 0.574), "MoonColor": (2.6, 2.9, 3.4), "CloudColor": (0.010, 0.013, 0.020),
           "Wind": (0.006, 0.003, 0.0), "AuroraDir": (1.0, 0.0, 0.0)}
SCALARS = {"Storm": 0.0, "Stars": 1.0, "Milky": 0.05, "MoonSize": 0.035, "Aurora": 0.0, "CloudCover": 0.45, "CloudScale": 0.9, "Brightness": 1.0}

INSTANCES = {
    # Rusty Rain: broken rain clouds, cold moon over the orange port. The moon stands where the level's moon light comes from.
    "MI_Sky_Ch1": ({"Glow": (0.13, 0.055, 0.018), "GlowDir": (1.0, 0.25, 0.0), "CloudColor": (0.016, 0.019, 0.027)}, {"CloudCover": 0.66, "Stars": 1.8, "Milky": 0.08, "MoonSize": 0.075, "Storm": 1.0, "CloudScale": 1.15}),
    # White Silence: clear polar night, dense stars, aurora.
    "MI_Sky_Ch2": ({"MoonDir": (-0.785, -0.453, 0.423), "AuroraDir": (1.0, 0.2, 0.0), "Zenith": (0.0012, 0.0030, 0.0070), "Horizon": (0.012, 0.022, 0.034), "Glow": (0.010, 0.020, 0.022), "CloudColor": (0.010, 0.016, 0.022)},
                   {"CloudCover": 0.30, "Stars": 3.4, "Milky": 0.30, "Aurora": 0.9, "MoonSize": 0.050}),
    # Neon Abattoir: closed storm over the ocean, no moon, lightning in the clouds.
    "MI_Sky_Ch4": ({"Glow": (0.030, 0.018, 0.060), "GlowDir": (1.0, 0.0, 0.0), "Horizon": (0.010, 0.014, 0.022), "Zenith": (0.004, 0.006, 0.010), "CloudColor": (0.022, 0.028, 0.040)}, {"CloudCover": 0.92, "Stars": 0.4, "Milky": 0.0, "MoonSize": 0.0, "Storm": 1.0, "CloudScale": 1.3}),
    "MI_Sky_Menu": ({}, {"CloudCover": 0.45, "Stars": 3.0, "Milky": 0.24, "MoonSize": 0.070}),
}
LEVELS = {"/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain": "MI_Sky_Ch1", "/Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence": "MI_Sky_Ch2",
          "/Game/Aegis/Levels/L_MainMenu": "MI_Sky_Menu"}


def load(path):
    try:
        return unreal.load_asset(path)
    except Exception:
        return None


def sky_material():
    path = MAT + "/M_NightSky"
    m = load(path) or AT.create_asset("M_NightSky", MAT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("is_sky", True)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 0)
    c.set_editor_property("code", HLSL)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    c.set_editor_property("description", "NightSky")
    src = []
    wp = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -1300, -300)
    cam = MEL.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, -1300, -200)
    sub = MEL.create_material_expression(m, unreal.MaterialExpressionSubtract, -1100, -250)
    MEL.connect_material_expressions(wp, "", sub, "A")
    MEL.connect_material_expressions(cam, "", sub, "B")
    src.append(("Dir", sub))
    src.append(("Time", MEL.create_material_expression(m, unreal.MaterialExpressionTime, -1100, -120)))
    y = 0
    for k, v in VECTORS.items():
        n = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -1100, y); y += 180
        n.set_editor_property("parameter_name", k)
        n.set_editor_property("default_value", unreal.LinearColor(v[0], v[1], v[2], 1.0))
        src.append((k, n))
    for k, v in SCALARS.items():
        n = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -1100, y); y += 90
        n.set_editor_property("parameter_name", k)
        n.set_editor_property("default_value", v)
        src.append((k, n))
    # Lightning comes from the weather (MPC_Weather); without a weather controller Flash stays 0.
    mpc = load(MPC)
    if "StormDir" not in [str(p.get_editor_property("parameter_name")) for p in mpc.get_editor_property("vector_parameters")]:
        v = unreal.CollectionVectorParameter(); v.set_editor_property("parameter_name", "StormDir"); v.set_editor_property("default_value", unreal.LinearColor(1, 0, 0, 1))
        mpc.set_editor_property("vector_parameters", list(mpc.get_editor_property("vector_parameters")) + [v]); EAL.save_loaded_asset(mpc)
    for k, p in (("Flash", "LightningFlash"), ("StormDir", "StormDir")):
        n = MEL.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, -1100, y); y += 90
        n.set_editor_property("collection", mpc); n.set_editor_property("parameter_name", p)
        src.append((k, n))
    ins = []
    for k, _ in src:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for k, n in src:
        MEL.connect_material_expressions(n, "", c, k)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    print("M_NightSky pixel instructions:", MEL.get_statistics(m).num_pixel_shader_instructions)
    return m


def instances(m):
    for name, (vec, sca) in INSTANCES.items():
        mi = load(MAT + "/" + name) or AT.create_asset(name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m)
        MEL.clear_all_material_instance_parameters(mi)
        for k, v in vec.items():
            MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
        for k, v in sca.items():
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
        print("MODIFIED:", name)


def place(level, mi_name):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if w.get_path_name().split(".")[0] != level:
        les.load_level(level)
    acts = eas.get_all_level_actors()
    dome = next((a for a in acts if a.actor_has_tag("NightSky")), None)
    if not dome:
        dome = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        dome.set_actor_label("W0_NightSky")
        dome.tags = ["NightSky"]
        dome.set_folder_path("Lights")
        print("CREATED: W0_NightSky in", level)
    dome.set_actor_scale3d(unreal.Vector(RADIUS / 50.0, RADIUS / 50.0, RADIUS / 50.0))
    c = dome.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(load("/Engine/BasicShapes/Sphere"))
    c.set_material(0, load(MAT + "/" + mi_name))
    c.set_collision_profile_name("NoCollision")      # not only set_collision_enabled: a StaticMeshActor went back to BlockAll and no pawn could spawn inside the dome
    for k, v in {"cast_shadow": False, "can_ever_affect_navigation": False, "affect_distance_field_lighting": False, "affect_dynamic_indirect_lighting": False,
                 "visible_in_ray_tracing": False, "visible_in_reflection_captures": False, "visible_in_real_time_sky_captures": False}.items():
        try:
            c.set_editor_property(k, v)
        except Exception as e:
            print("  no property", k)
    for a in acts:
        if isinstance(a, unreal.ExponentialHeightFog):
            f = a.component
            print("  fog", a.get_actor_label(), "cutoff", f.get_editor_property("fog_cutoff_distance"), "->", FOG_CUTOFF)
            f.set_editor_property("fog_cutoff_distance", FOG_CUTOFF)
    print("SAVED:", level, les.save_current_level())


def run_sky(levels=None):
    m = sky_material()
    instances(m)
    for level in (levels or list(LEVELS)):
        place(level, LEVELS[level])


if not globals().get("SKY_IMPORT_ONLY", False):
    run_sky(globals().get("SKY_LEVELS"))
