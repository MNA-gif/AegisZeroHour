import unreal, os, random
# GDD §18.5 Explosive red barrels · assets of AAegisExplosiveBarrel (Not in GDD §4: Karahan 21.12.2026).
#  - SM_Break_FuelBarrel_Piece_*: torn sheet metal (a hollow drum of the size of SM_Port_FuelBarrel, Voronoi plane cuts)
#    with MI_Barrel_Torn (red paint) outside and MI_Barrel_Charred on the torn edges.
#  - M_ScorchDecal + MI_Scorch_Barrel: burnt floor (procedural: soot star with noise, no texture).
#  - DA_Fire_BarrelWreck: what burns on afterwards (low flames, tall black smoke column).
#  - DA_Break_ExplosiveBarrel, DA_ExplosiveBarrel (all numbers).
# Reuses the helpers of setup_slam.py (its part before run()). Safe to run again; PIE stopped.

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
exec(open(os.path.join(ROOT, "Tools", "Content", "setup_slam.py"), encoding="utf-8").read().split("\ndef run():")[0], globals())
MAT = "/Game/Aegis/Materials/FX"      # the helpers read these module globals
MESH = "/Game/Aegis/Meshes/Barrel"
P = unreal.MaterialProperty
BARREL = "/Game/Aegis/Environment/Port/Tripo/SM_Port_FuelBarrel"


def drum(size):
    def build():
        po = unreal.GeometryScriptPrimitiveOptions()
        base = unreal.GeometryScriptPrimitiveOriginMode.BASE
        r, h = max(size.x, size.y) * 0.5, size.z
        G = unreal.GeometryScript_Primitives
        out = G.append_cylinder(unreal.DynamicMesh(), po, unreal.Transform(), r, h, 28, 5, True, base)
        inner = G.append_cylinder(unreal.DynamicMesh(), po, unreal.Transform(unreal.Vector(0, 0, 3.0)), r - 2.5, h - 6.0, 28, 5, True, base)
        r = unreal.GeometryScript_MeshBooleans.apply_mesh_boolean(out, unreal.Transform(), inner, unreal.Transform(),
                                                                  unreal.GeometryScriptBooleanOperation.SUBTRACT, unreal.GeometryScriptMeshBooleanOptions())
        return r[0] if isinstance(r, tuple) else r
    return build


def scorch_material():
    m = fresh_material("M_ScorchDecal")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)      # first: a decal may not be opaque
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    uv = node(m, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    life = node(m, unreal.MaterialExpressionDecalLifetimeOpacity, -900, 200)
    col = vparam(m, "Color", (0.006, 0.005, 0.0045), -500, -200)
    op = custom(m, -500, 50, """
struct FN { float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
  float vn(float2 p) { float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + float2(1, 1)), f.x), f.y); } };
FN fn;
float2 p = (UV - 0.5) * 2.0;
float r = length(p);
float2 d = p / max(r, 0.001);
float rays = fn.vn(d * 6.0 + 3.0) * 0.6 + fn.vn(d * 15.0 + 9.0) * 0.4;     // soot thrown out in streaks
float grain = fn.vn(UV * 22.0) * 0.5 + fn.vn(UV * 60.0) * 0.5;
float edge = 0.45 + 0.5 * rays;
float a = saturate((edge - r) / 0.38);
a = a * a * (3.0 - 2.0 * a) * lerp(0.65, 1.0, grain);
return saturate(a * 0.95) * saturate((1.0 - r) * 8.0) * Life;""", [("UV", uv), ("Life", life)])
    to_prop(m, col, P.MP_BASE_COLOR)
    to_prop(m, op, P.MP_OPACITY)
    to_prop(m, sparam(m, "Roughness", 0.97, -500, 350), P.MP_ROUGHNESS)
    save_material(m)
    return instance(m, "MI_Scorch_Barrel")


def torn_metal():
    """Painted sheet metal for the pieces: red outside, burnt black inside."""
    m = fresh_material("M_BarrelTorn")
    m.set_editor_property("two_sided", True)
    paint, soot = vparam(m, "Color", (0.30, 0.018, 0.012), -900, -200), sparam(m, "Soot", 0.45, -900, -60)
    # The pieces move: noise from the object position keeps the soot on the metal.
    ob = node(m, unreal.MaterialExpressionTextureCoordinate, -900, 220)
    c = custom(m, -500, -100, "float n = frac(sin(dot(floor(UV * 40.0), float2(12.99, 78.23))) * 43758.5); float b = saturate(S * (0.6 + 0.8 * n)); return lerp(Col, float3(0.008, 0.007, 0.006), b);",
               [("Col", paint), ("S", soot), ("UV", ob)], unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    to_prop(m, c, P.MP_BASE_COLOR)
    to_prop(m, sparam(m, "Metallic", 0.55, -500, 100), P.MP_METALLIC)
    to_prop(m, sparam(m, "Roughness", 0.5, -500, 180), P.MP_ROUGHNESS)
    save_material(m)
    return instance(m, "MI_Barrel_Torn"), instance(m, "MI_Barrel_Charred", {"Color": (0.02, 0.016, 0.014)}, {"Soot": 0.8, "Roughness": 0.85})


FIREBALL = """
struct FN { float h(float3 p) { p = frac(p * 0.1031 + 0.37); p += dot(p, p.yzx + 33.33); return frac((p.x + p.y) * p.z); }
  float vn(float3 p) { float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
  float fbm(float3 p) { float s = 0.0; float a = 0.5; for (int k = 0; k < 5; k++) { s += a * abs(vn(p) * 2.0 - 1.0); p = p * 2.07 + 13.1; a *= 0.52; } return s; } };
FN fn;
float2 p = (UV - 0.5) * 2.0;
float r = length(p);
float3 n = float3(p, sqrt(saturate(1.0 - r * r)));                    // the card shows the front of a ball
float3 q = n * 1.7 + float3(Seed, Seed * 1.7, -Age * 1.6);
float boil = fn.fbm(q + 0.6 * fn.vn(q * 1.3 + 4.0));                  // billows: creases between round lobes
float lump = fn.vn(n * 1.6 + Seed * 3.1);
float R = 0.52 + 0.34 * lump + 0.18 * boil;                          // ragged outline
float body = smoothstep(R, R - 0.30, r);
float heat = saturate(0.92 - Age * 1.35 + (0.46 - boil) * 1.5 + (0.30 - r) * 0.5);
float3 fire = lerp(float3(0.10, 0.006, 0.0), float3(1.0, 0.16, 0.015), smoothstep(0.05, 0.45, heat));
fire = lerp(fire, float3(1.0, 0.62, 0.20), smoothstep(0.45, 0.8, heat));
fire = lerp(fire, float3(1.0, 0.92, 0.70), smoothstep(0.8, 1.0, heat));
if (min(Tint.r, min(Tint.g, Tint.b)) < 0.98) { fire = dot(fire, float3(0.32, 0.55, 0.13)); }   // plasma, ice: one hue, never white
float glow = pow(heat, 2.2) * Intensity;
float3 smoke = float3(0.020, 0.018, 0.017) * (0.5 + 0.9 * (1.0 - boil));
float a = body * (1.0 - smoothstep(0.55, 1.0, Age)) * Fade * smoothstep(70.0, 480.0, Dist);   // not in front of the player's eyes
return float4((fire * glow * Tint + smoke * (1.0 - heat)) * a, a * lerp(0.92, 0.75, heat));
"""


def fireball_material():
    m = fresh_material("M_Fireball")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ALPHA_COMPOSITE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    uv = node(m, unreal.MaterialExpressionTextureCoordinate, -900, -100)
    fade = node(m, unreal.MaterialExpressionDepthFade, -900, 300, fade_distance_default=60.0)
    c = custom(m, -500, 0, FIREBALL, [("UV", uv), ("Seed", sparam(m, "Seed", 0.0, -900, 0)), ("Age", sparam(m, "Age", 0.0, -900, 100)),
                                      ("Intensity", sparam(m, "Intensity", 9.0, -900, 200)), ("Fade", fade), ("Dist", node(m, unreal.MaterialExpressionPixelDepth, -900, 500)), ("Tint", vparam(m, "Tint", (1.0, 1.0, 1.0), -900, 400))], unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    rgb = node(m, unreal.MaterialExpressionComponentMask, -250, -40, r=True, g=True, b=True, a=False)
    al = node(m, unreal.MaterialExpressionComponentMask, -250, 80, r=False, g=False, b=False, a=True)
    MEL.connect_material_expressions(c, "", rgb, "")
    MEL.connect_material_expressions(c, "", al, "")
    to_prop(m, rgb, P.MP_EMISSIVE_COLOR)
    to_prop(m, al, P.MP_OPACITY)
    save_material(m)
    print("fireball pixel instructions:", MEL.get_statistics(m).num_pixel_shader_instructions)
    return m


def run_barrels():
    red, black = torn_metal()
    scorch = scorch_material()
    mesh = load(BARREL)
    bb = mesh.get_bounding_box()
    size = unreal.Vector(bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z)
    print("barrel size", size, "min", bb.min)
    rnd = random.Random(1805)
    r = max(size.x, size.y) * 0.5
    seeds = seeds_in((-r, -r, size.z * 0.05), (r, r, size.z * 0.95), 9, rnd)
    pieces = []
    for k, dm in enumerate(fracture(drum(size), seeds)):
        # the pieces share the barrel's pivot
        dm = unreal.GeometryScript_MeshTransforms.translate_mesh(dm, unreal.Vector((bb.min.x + bb.max.x) / 2, (bb.min.y + bb.max.y) / 2, bb.min.z))
        pieces.append(write_mesh(dm, MESH + "/SM_Break_FuelBarrel_Piece_%02d" % k, [red, black], ["Outer", "Inner"],
                                 unreal.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS))
    da_break = data_asset("DA_Break_ExplosiveBarrel", unreal.AegisBreakableData, {
        "intact_mesh": mesh, "pieces": pieces, "health": 1.0, "bullet_damage_scale": 1.0, "shockwave_damage_scale": 1.0,
        "piece_speed": 620.0, "piece_up_speed": 520.0, "piece_spin": 700.0, "max_force": 2.5, "piece_life": 14.0})
    base = load("/Game/Aegis/Data/Environment/DA_Fire_Barrel")
    path = "/Game/Aegis/Data/Environment/DA_Fire_BarrelWreck"
    wreck = load(path) or EAL.duplicate_asset(base.get_path_name(), path)
    for k, v in {"flame_count": 5, "flames_per_metre": 3.0, "flame_width": 80.0, "flame_height": 150.0, "smoke_cards": 6, "smoke_size": 260.0,
                 "smoke_base": 170.0, "smoke_step": 150.0, "ember_count": 26, "light_intensity": 45.0, "cast_shadows": False}.items():
        wreck.set_editor_property(k, v)
    EAL.save_loaded_asset(wreck)
    boom = load("/Game/Aegis/Audio/SFX/Explosion/SFX_Explosion")
    data_asset("DA_ExplosiveBarrel", unreal.AegisExplosiveData, {
        "explosion_fx": load("/Game/Effects/Particles/Explosion/NS_Grenade_Explosion"), "shock_fx": load("/Game/Aegis/Data/DA_SlamFX"),
        "scorch_decal": scorch, "fireball_material": fireball_material(), "fireball_cards": 8, "fireball_size": 380.0, "fireball_seconds": 1.5, "fireball_intensity": 3.2, "after_fire": wreck,
        "explosion_sound": load("/Game/Aegis/Audio/SFX/Explosion/SFX_Explosion_Big"), "metal_sound": load("/Game/Aegis/Audio/SFX/SFX_Break_Metal")})
    print("EXPLOSIVE BARREL CONTENT DONE: pieces", len(pieces), "boom", boom is not None)


run_barrels()
