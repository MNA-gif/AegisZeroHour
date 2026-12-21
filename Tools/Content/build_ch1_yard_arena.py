# B · Entrance Yard as a 3-layer arena (Nebil 20.12.2026, plan: docs/levels/Ch1_Yard_Redesign.md).
# Coordinates: x east, y north. Layers: ground z 0, terraces z 250 (same as the west loading dock),
# high level z 500 (crane walkway in the north and the container stack B1_Yard_Container_247/248).
# New actors go to the outliner folder "B_Yard/Arena" (labels "B4_Arena_*"); build() clears only that folder first.
# tweak_existing() sets absolute values on existing yard actors (re-running is safe).
# Run in the editor with L_Ch1 open, PIE stopped:
#   exec(open(R + "Tools/Content/build_ch1_yard_arena.py", encoding="utf-8").read()); build(); tweak_existing()
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
FOLDER = "B_Yard/Arena"
M = "/Game/Aegis/Environment/Port/Meshes/"
MAT = "/Game/Aegis/Environment/Port/Materials/"
WALL400 = M + "SM_Port_Wall_400"          # x +-200, y +-25, z 0..400 (the loading dock is this mesh, scaled)
RAMP = M + "SM_Port_Ramp_600"             # x +-300 (high end at +x), y +-200, z 0..250
PLAT = M + "SM_Port_Platform_400"         # x/y +-200, z -20..0
PILLAR = M + "SM_Port_Pillar_600"         # x/y +-50, z 0..600
BARRIER = "/Game/Aegis/Environment/Port/PolyHaven/concrete_road_barrier_02/SM_concrete_road_barrier_02"   # 157 x 44 x 111
CONT40 = M + "SM_Port_Container40"        # x +-600, y +-125, z 0..250
Z1, Z2 = 250.0, 500.0


def clear():
    n = 0
    for a in EAS.get_all_level_actors():
        if str(a.get_folder_path()) == FOLDER:
            EAS.destroy_actor(a); n += 1
    print("CLEARED: %s (%d actors)" % (FOLDER, n))


def put(label, mesh, loc, scale=(1, 1, 1), yaw=0.0, mat=None, collide=True, shadows=True):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(yaw=yaw))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(mesh))
    a.set_actor_scale3d(unreal.Vector(*scale))
    if mat:
        for i in range(c.get_num_materials()):
            c.set_material(i, unreal.load_asset(mat))
    c.set_cast_shadow(shadows)
    if not collide:
        c.set_collision_profile_name("NoCollision")   # set_collision_enabled() alone does not stick in the editor
    a.set_actor_label("B4_Arena_" + label)
    a.set_folder_path(FOLDER)
    return a


def block(label, x0, x1, y0, y1, top, mat=MAT + "MI_PortW_DockConcrete"):
    """Solid concrete box from the ground to `top`, like the west loading dock."""
    return put(label, WALL400, ((x0 + x1) / 2, (y0 + y1) / 2, 0), ((x1 - x0) / 400, (y1 - y0) / 50, top / 400), mat=mat)


def deck(label, x0, x1, y0, y1, top, mat=MAT + "MI_Port_Walkway"):
    return put(label, PLAT, ((x0 + x1) / 2, (y0 + y1) / 2, top), ((x1 - x0) / 400, (y1 - y0) / 400, 1), mat=mat)


def ramp(label, x, y, base, yaw):
    """600 x 400 ramp rising 250 towards local +x (yaw 0: up to the east, 180: up to the west, 90: up to the north)."""
    return put(label, RAMP, (x, y, base), yaw=yaw, mat=MAT + "MI_PortW_RampPlate")


def light(label, loc, color, intensity, radius, shadows=False):
    a = EAS.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*loc), unreal.Rotator())
    l = a.get_component_by_class(unreal.LocalLightComponent)
    l.set_intensity(intensity); l.set_light_color(unreal.LinearColor(*color, 1)); l.set_attenuation_radius(radius)
    l.set_cast_shadows(shadows)
    a.set_actor_label("B4_Arena_" + label); a.set_folder_path(FOLDER)
    return a


def build():
    clear()
    # --- layer 1 (z 250): west strip from the loading dock down the west wall, then a south terrace (a loading bay
    # in front of the south shutter). The SW corner (junk, tyres) stays a ground-level nook.
    block("WestStrip", -9780, -9000, -5950, -4400, Z1)
    block("SouthTerrace", -9400, -5400, -6700, -5950, Z1)
    # connector: the old ramp B1_Yard_Ramp_244 + cover 243 (top 250) now lead on to the terrace
    block("Connector_243", -7150, -6850, -5950, -5525, Z1)
    # ground <-> terrace at its east end (rises to the west)
    ramp("Ramp_TerraceEast", -5100, -6500, 0, 180)
    # --- layer 2 (z 500): ramp from the terrace up north to the container stack (247/248, top 500), on 2 pillars:
    # open below, so the SE ladder spawn (B1_Yard_Storm_Spawn_03) stays in view from the arena entry (test_ch1).
    for i, x in enumerate((-5750, -5450)):
        put("RampPillar_%d" % i, PILLAR, (x, -5450, 0), (0.6, 0.6, Z1 / 600), mat=MAT + "MI_PortW_BridgePillar")
    ramp("Ramp_ToStack", -5600, -5650, Z1, 90)
    deck("Landing_Stack", -5800, -5400, -5350, -5100, Z2)
    # --- bridge (z 500) from the stack north to the crane walkway, 4 m wide, open below (4.8 m clearance)
    for i, y in enumerate(range(-4700, -2200, 400)):
        deck("Bridge_%d" % i, -6100, -5700, y - 200, y + 200, Z2)
    for i, y in enumerate((-4200, -2700)):
        put("BridgePillar_%d" % i, PILLAR, (-5900, y, 0), (0.6, 0.6, (Z2 - 20) / 600), mat=MAT + "MI_PortW_BridgePillar")
    # low rail on the east side only (the west side stays open for jumping down)
    put("BridgeRail", M + "SM_Port_Wall_400", (-5715, -3500, Z2), (2500 / 400 * 1.0, 0.2, 100 / 400), yaw=90,
        mat=MAT + "MI_Port_Rust")
    # --- landmark: gantry over the tanker with a container hanging from it, lit red
    for i, y in enumerate((-4400, -2450)):
        put("Gantry_Leg_%d" % i, PILLAR, (-4600, y, 0), (0.8, 0.8, 1450 / 600), mat=MAT + "MI_Port_Rust")
    put("Gantry_Beam", M + "SM_Port_Wall_400", (-4600, -3425, 1400), (2150 / 400, 2.0, 0.3), yaw=90, mat=MAT + "MI_Port_Rust")
    put("Hanging_Container", CONT40, (-4600, -3400, 950), yaw=90, mat=MAT + "MI_Port_Container_Red")
    for i, (dx, dy) in enumerate(((-90, -500), (90, -500), (-90, 500), (90, 500))):
        put("Cable_%d" % i, "/Engine/BasicShapes/Cylinder", (-4600 + dx, -3400 + dy, 1300), (0.04, 0.04, 2.0),
            mat=MAT + "MI_Port_Rust", collide=False, shadows=False)
    light("Hanging_Red", (-4600, -3400, 900), (1.0, 0.12, 0.05), 400, 1600, shadows=True)
    # --- low cover on the ground (100 cm, vaultable), in pairs, off the dock -> gate line
    covers = [(-7800, -2900, 90), (-7800, -4300, 90), (-6600, -4600, 0), (-5300, -4400, 0), (-4100, -4650, 0), (-6900, -2650, 0)]
    for i, (x, y, yaw) in enumerate(covers):
        for j, off in enumerate((-80, 80)):
            dx, dy = (off, 0) if yaw == 0 else (0, off)
            put("Barrier_%d%s" % (i, "ab"[j]), BARRIER, (x + dx, y + dy, 0), yaw=yaw)
    print("CREATED:", sum(1 for a in EAS.get_all_level_actors() if str(a.get_folder_path()) == FOLDER), "actors in", FOLDER)


# Absolute values for existing yard actors (originals in comments, for rollback).
TWEAKS_Z = {"B1_Yard_Storm_Spawn_02": 310.0}  # was 60: enemies now come down from the south terrace
LAMPS_70 = {"B1_Yard_Main_YardLamp_S1": 85.0, "B1_Yard_Main_YardLamp_S2": 85.0,   # were 120: the gate (120) and the
            "B1_Yard_Main_YardLamp_N1": 85.0, "B1_Yard_Main_YardLamp_N2": 85.0}   # exit beacon are now the brightest
# Yard patrol: was (-6400,-3600) (-7800,-4600) (-7800,-6300) (-4600,-6300) (-4600,-4600) at z 50; the south leg now runs
# along the terrace top (ground -> ramp 244 -> connector -> terrace -> east ramp -> ground).
PATROL = [(-6400, -3600, 50), (-7800, -4600, 50), (-7500, -6300, 300), (-5800, -6300, 300), (-4600, -4600, 50)]


def tweak_existing():
    acts = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}
    for n, z in TWEAKS_Z.items():
        a = acts[n]; l = a.get_actor_location()
        a.set_actor_location(unreal.Vector(l.x, l.y, z), False, False)
        print("MODIFIED: %s z -> %.0f" % (n, z))
    for n, v in LAMPS_70.items():
        acts[n].get_component_by_class(unreal.LocalLightComponent).set_intensity(v)
        print("MODIFIED: %s intensity -> %.0f" % (n, v))
    sp = acts["B1_Yard_Yard_Patrol"].get_component_by_class(unreal.SplineComponent)
    sp.set_spline_points([unreal.Vector(*p) for p in PATROL], unreal.SplineCoordinateSpace.WORLD, True)
    print("MODIFIED: B1_Yard_Yard_Patrol ->", PATROL)
