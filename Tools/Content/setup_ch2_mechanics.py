import unreal, os, random
# GDD §7.2 Chapter 2 mechanics · content for the C++ classes added 17.12.2026 (Emrecan):
#   - sounds from Tools/Content/Audio/Ch2 (make_ch2_sfx.py) -> /Game/Aegis/Audio/SFX/Ch2 (hums and wind loop)
#   - materials /Game/Aegis/Materials/Ch2: M_FrozenOverlay + MI (frozen enemies, UAegisFreezeComponent),
#     M_NitrogenCloud (AAegisNitrogenTank burst), M_LaserBeam (AAegisHackBarrier lasers), M_HackDoor + MI (doors),
#     M_TurbineBlade + MI (AAegisRotatingHazard), M_IceShard + MI (ice pieces)
#   - breakables: SM_Break_IceWall (+ Voronoi pieces, also the shatter shards), SM_Break_NitrogenTank pieces,
#     DA_Break_IceWall, DA_Break_NitrogenTank
# Reuses the mesh / material helpers of setup_slam.py (its part before run()). Safe to run again; PIE stopped.

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
_src = open(os.path.join(ROOT, "Tools", "Content", "setup_slam.py"), encoding="utf-8").read().split("\ndef run():")[0]
exec(_src, globals())          # load, fresh_material, node, vparam, sparam, custom, link, to_prop, instance, write_mesh, ...

MAT = "/Game/Aegis/Materials/Ch2"     # the helpers read these module globals
MESH = "/Game/Aegis/Meshes/Ch2"
SFX = "/Game/Aegis/Audio/SFX/Ch2"
SRC_SFX = os.path.join(ROOT, "Tools", "Content", "Audio", "Ch2")
CH2_SOUNDS = ["SFX_Ice_Freeze", "SFX_Ice_Shatter", "SFX_Nitrogen_Burst", "SFX_Laser_Off", "SFX_Laser_Hum",
              "SFX_Door_Open", "SFX_Elevator_Hum", "SFX_Wind_Blizzard"]
LOOPS = ("SFX_Laser_Hum", "SFX_Elevator_Hum", "SFX_Wind_Blizzard")
P = unreal.MaterialProperty


def ch2_sounds():
    snd = import_files(CH2_SOUNDS, SRC_SFX, ".wav", SFX)
    for k, s in snd.items():
        if s:
            if k in LOOPS:
                s.set_editor_property("looping", True)
            EAL.save_loaded_asset(s)   # save every one: an import with save=False is lost on the next editor start
    print("sounds:", {k: bool(v) for k, v in snd.items()})
    return snd


def frozen_overlay():
    """Overlay shell on a frozen enemy: pale blue ice, brighter at grazing angles, a little crackle from world noise."""
    m = fresh_material("M_FrozenOverlay")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("used_with_skeletal_mesh", True)
    m.set_editor_property("two_sided", False)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    col = vparam(m, "IceColor", (0.55, 0.78, 1.0), -900, -200)
    glow = sparam(m, "Glow", 0.6, -900, -80)
    op = sparam(m, "Opacity", 0.72, -900, 40)
    fres = node(m, unreal.MaterialExpressionFresnel, -900, 160)
    wp = node(m, unreal.MaterialExpressionWorldPosition, -900, 300)
    c = custom(m, -500, -100, "float n = frac(sin(dot(floor(W.xyz / 6.0), float3(12.9898, 78.233, 37.719))) * 43758.55);"
                              "return Col * (0.75 + 0.35 * n + 0.6 * F);", [("Col", col), ("F", fres), ("W", wp)],
               unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    e = custom(m, -500, 60, "return Col * G * (0.25 + F);", [("Col", col), ("G", glow), ("F", fres)], unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    o = custom(m, -500, 200, "return saturate(O * (0.55 + 0.6 * F));", [("O", op), ("F", fres)])
    to_prop(m, c, P.MP_BASE_COLOR)
    to_prop(m, e, P.MP_EMISSIVE_COLOR)
    to_prop(m, o, P.MP_OPACITY)
    to_prop(m, node(m, unreal.MaterialExpressionConstant, -300, 300, r=0.08), P.MP_ROUGHNESS)
    to_prop(m, node(m, unreal.MaterialExpressionConstant, -300, 380, r=1.0), P.MP_SPECULAR)
    save_material(m)
    return m, instance(m, "MI_FrozenOverlay")


def nitrogen_cloud():
    m = fresh_material("M_NitrogenCloud")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    col = vparam(m, "Color", (0.82, 0.92, 1.0), -800, -100)
    op = sparam(m, "Opacity", 0.85, -800, 20)
    fres = node(m, unreal.MaterialExpressionFresnel, -800, 140)
    fres.set_editor_property("exponent", 1.3)   # a soft rim: with the default 5 the cloud sheets had hard edges
    depth = node(m, unreal.MaterialExpressionDepthFade, -800, 260)
    wp = node(m, unreal.MaterialExpressionWorldPosition, -800, 380)
    tm = node(m, unreal.MaterialExpressionTime, -800, 480)
    # Thick in the middle, soft at the rim, soft where it meets the floor; slow swirl from world noise.
    o = custom(m, -400, 60, "float3 p = W.xyz / 90.0 + float3(0, 0, T * 0.6);"
                            "float n = frac(sin(dot(floor(p), float3(12.9898, 78.233, 37.719))) * 43758.55);"
                            "return saturate(O * (1.0 - F) * (0.7 + 0.3 * n)) * D;",
               [("O", op), ("F", fres), ("D", depth), ("W", wp), ("T", tm)])
    link(node(m, unreal.MaterialExpressionConstant, -1000, 260, r=120.0), depth, "FadeDistance")
    to_prop(m, col, P.MP_EMISSIVE_COLOR)
    to_prop(m, o, P.MP_OPACITY)
    save_material(m)
    return m


def laser_beam():
    m = fresh_material("M_LaserBeam")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    col = vparam(m, "Color", (1.0, 0.06, 0.03), -700, -60)
    glow = sparam(m, "Glow", 1.0, -700, 60)
    tm = node(m, unreal.MaterialExpressionTime, -700, 160)
    e = custom(m, -350, 0, "return Col * G * 40.0 * (0.85 + 0.15 * sin(T * 47.0));", [("Col", col), ("G", glow), ("T", tm)],
               unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    to_prop(m, e, P.MP_EMISSIVE_COLOR)
    save_material(m)
    return m


def lit_material(name, base, metal, rough, stripe=None):
    """Plain lit surface; stripe = hazard stripes (yellow / black) in world space on the lower part."""
    m = fresh_material(name)
    b = vparam(m, "BaseColor", base, -800, -100)
    met = sparam(m, "Metallic", metal, -800, 40)
    r = sparam(m, "Roughness", rough, -800, 120)
    if stripe:
        wp = node(m, unreal.MaterialExpressionWorldPosition, -800, 220)
        lp = node(m, unreal.MaterialExpressionLocalPosition, -800, 320) if hasattr(unreal, "MaterialExpressionLocalPosition") else wp
        c = custom(m, -400, -60, "float s = frac((W.x + W.y + W.z) / 40.0) > 0.5 ? 1 : 0;"
                                 "float band = (frac(W.z / 300.0) < 0.18) ? 1 : 0;"
                                 "return lerp(B, lerp(float3(0.02,0.02,0.02), float3(0.75,0.5,0.02), s), band);",
                   [("B", b), ("W", wp)], unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        to_prop(m, c, P.MP_BASE_COLOR)
    else:
        to_prop(m, b, P.MP_BASE_COLOR)
    to_prop(m, met, P.MP_METALLIC)
    to_prop(m, r, P.MP_ROUGHNESS)
    save_material(m)
    return m


def ice_slab_mesh():
    po = unreal.GeometryScriptPrimitiveOptions()
    # 400 wide (Y), 60 thick (X), 300 high; the base on the floor. Slightly uneven front from a few plane cuts.
    dm = G.append_box(unreal.DynamicMesh(), po, unreal.Transform(), 60, 400, 300, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.BASE)
    return dm


def tank_mesh_builder(bounds_ext):
    ext = bounds_ext

    def build():
        po = unreal.GeometryScriptPrimitiveOptions()
        r = max(ext.x, ext.y)
        return G.append_cylinder(unreal.DynamicMesh(), po, unreal.Transform(), r, ext.z * 2, 24, 4, True,
                                 unreal.GeometryScriptPrimitiveOriginMode.BASE)
    return build


def run_ch2():
    snd = ch2_sounds()
    frozen, frozen_mi = frozen_overlay()
    cloud = nitrogen_cloud()
    laser = laser_beam()
    door = lit_material("M_HackDoor", (0.07, 0.075, 0.08), 0.85, 0.42, stripe=True)
    door_mi = instance(door, "MI_HackDoor")
    blade = lit_material("M_TurbineBlade", (0.16, 0.17, 0.19), 0.9, 0.35, stripe=True)
    instance(blade, "MI_TurbineBlade", {"BaseColor": (0.13, 0.15, 0.18)})
    ice_out = load("/Game/Aegis/Environment/Arctic/MI_Arctic_IceWall")
    ice_in_m = lit_material("M_IceInner", (0.6, 0.8, 0.95), 0.0, 0.05)
    ice_in = instance(ice_in_m, "MI_IceInner")

    rnd = random.Random(1712)
    hull = unreal.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS
    ice, ice_pieces = breakable("IceWall", ice_slab_mesh, ice_out, ice_in, seeds_in((-25, -190, 5), (25, 190, 295), 14, rnd), hull)
    # breakable() writes into MESH/SM_Break_<name>; MESH is the Ch2 folder here.
    da_ice = data_asset("DA_Break_IceWall", unreal.AegisBreakableData, {
        "intact_mesh": ice, "pieces": ice_pieces, "health": 260.0, "bullet_damage_scale": 1.0, "shockwave_damage_scale": 3.0,
        "piece_speed": 380.0, "piece_up_speed": 260.0, "piece_life": 10.0, "break_sound": snd["SFX_Ice_Shatter"]})

    tank = load("/Game/Aegis/Environment/Arctic/SM_Arctic_NitrogenTank")
    ext = tank.get_bounds().box_extent
    tank_out = load("/Game/Aegis/Environment/Arctic/MI_Arctic_NitrogenTank")
    build = tank_mesh_builder(ext)
    pieces = []
    for k, dm in enumerate(fracture(build, seeds_in((-ext.x * 0.8, -ext.y * 0.8, 5), (ext.x * 0.8, ext.y * 0.8, ext.z * 1.9), 8, rnd))):
        pieces.append(write_mesh(dm, MESH + "/SM_Break_NitrogenTank_Piece_%02d" % k, [tank_out, ice_in], ["Outer", "Inner"], hull))
    da_tank = data_asset("DA_Break_NitrogenTank", unreal.AegisBreakableData, {
        "intact_mesh": tank, "pieces": pieces, "health": 25.0, "bullet_damage_scale": 1.0, "shockwave_damage_scale": 2.0,
        "piece_speed": 650.0, "piece_up_speed": 450.0, "piece_life": 8.0})
    print("CH2 MECHANICS CONTENT DONE: ice pieces %d, tank pieces %d" % (len(ice_pieces), len(pieces)))


run_ch2()
