# GDD §21.11 · Chapter 2 filled: the facility inside the glacier gets the machines, the laboratory, the workshop and the control room it was built for.
# Own models SM_FW_* (Tools/Content/Models/Arctic/build_facility.py, setup_facility_kit.py). Tag "Ch2Dress" (+ _<zone>), folder Dress/<zone>.
# builtins.dress_zone = "tunnels" | "pods" | "turbines" | "security" | "yard" | "control" (default: all). Safe to run again; prints what stands on a
# spawn, patrol, checkpoint, tank or terminal. Afterwards: save and rebuild the navigation.
import math, builtins, random, unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); V = unreal.Vector; D = "/Game/Aegis/Environment/Arctic/Facility/SM_FW_"; Z = -2400.0
ZONES = [getattr(builtins, "dress_zone", "")] if getattr(builtins, "dress_zone", "") else ["tunnels", "pods", "turbines", "security", "yard", "control"]
ALL = eas.get_all_level_actors(); assert unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name() == "L_Ch2_WhiteSilence"
KEEP = []; count = {}
for a in ALL:
    if isinstance(a, (unreal.AegisArenaSpawnPoint, unreal.AegisCheckpoint, unreal.AegisEnemyBase, unreal.AegisHackTerminal, unreal.AegisStash, unreal.AegisSupplySpot, unreal.AegisWeaponPickup, unreal.AegisNitrogenTank)) or "HeatVent" in a.get_actor_label() or "Laser" in a.get_actor_label():
        KEEP.append((a.get_actor_label(), a.get_actor_location()))
    if isinstance(a, unreal.AegisPatrolRoute):
        sp = a.get_component_by_class(unreal.SplineComponent); n = sp.get_number_of_spline_points()
        KEEP += [(a.get_actor_label(), sp.get_location_at_distance_along_spline(sp.get_spline_length() * k / 24, unreal.SplineCoordinateSpace.WORLD)) for k in range(25)]


def tagged(a, name):
    a.tags = ["Ch2Dress", "Ch2Dress_" + ZONE]; count[ZONE] = count.get(ZONE, 0) + 1; a.set_actor_label("Dress_%s_%s_%03d" % (ZONE, name, count[ZONE])); a.set_folder_path("Dress/" + ZONE); return a


def put(name, x, y, yaw=0.0, z=0.0, s=1.0, solid=True, room=60):
    """z above the floor of the facility (-2400)"""
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, V(x, y, Z + z), unreal.Rotator(0, 0, yaw)); c = a.static_mesh_component; m = unreal.load_asset(D + name); assert m, name
    c.set_static_mesh(m); a.set_actor_scale3d(V(*s) if isinstance(s, tuple) else V(s, s, s)); tagged(a, name)
    if not solid: c.set_collision_profile_name("NoCollision")
    c.set_editor_property("can_ever_affect_navigation", bool(solid))
    if solid:
        o, e, _ = unreal.SystemLibrary.get_component_bounds(c)
        for n, p in KEEP:
            if abs(p.x - o.x) < e.x + room and abs(p.y - o.y) < e.y + room and o.z - e.z - 10 < p.z < o.z + e.z + 120: print("IN THE WAY", a.get_actor_label(), "of", n, [round(p.x), round(p.y)]); break
    return a


def lamp(x, y, z, color=(.45, .8, 1), cd=9.0, r=700):
    a = tagged(eas.spawn_actor_from_class(unreal.PointLight, V(x, y, Z + z)), "Light"); c = a.point_light_component
    for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=cd, attenuation_radius=r, cast_shadows=False, light_color=unreal.Color(r=int(color[0] * 255), g=int(color[1] * 255), b=int(color[2] * 255), a=255)).items(): c.set_editor_property(k, v)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)


def tunnels():
    N, S = 1362, -1362                                                                     # north: under the vent catwalk; south: the long wall
    for n, x in (("Chiller", 3700), ("Chiller", 4180), ("Dewar", 4620), ("Chiller", 6240), ("Chiller", 6720), ("Dewar", 7230), ("Dewar", 7520), ("Cabinets", 8080), ("Lockers", 8560)): put(n, x, N + (60 if n in ("Cabinets", "Lockers") else 0), -90)
    put("Manifold", 5560, 1452, -90); put("Pump", 9000, 1330, 90, s=.95); put("Crates", 3150, 1330, 95)
    for n, x in (("Dewar", 3060), ("Dewar", 3350), ("Chiller", 4240), ("Cabinets", 5620), ("Chiller", 6180), ("Chiller", 6660), ("Lockers", 7700), ("Cabinets", 8200)): put(n, x, S - (70 if n in ("Cabinets", "Lockers") else 0), 90)
    put("Manifold", 3760, -1452, 90); put("Pump", 7180, -1300, -90, s=.95); put("Forklift", 8700, -1230, 24); put("Crates", 8960, -1330, 80); put("Crates", 4700, -1310, 85)
    put("Fallen", 5650, 60, 78); put("Crates", 7080, -60, 14); put("Barrier", 8330, 250, 0); put("Barrier", 8330, -260, 0); put("Barrier", 4550, 420, 0); put("Crates", 3560, -180, 200)
    put("Gurney", 6380, 250, 62); put("Monitor", 6330, 380, 200)
    for x, y, yaw in ((3300, 180, 4), (6900, 240, 176), (9100, 60, 0)): put("Cables", x, y, yaw, solid=False)
    rnd = random.Random(2)
    for k in range(13): put("Icicles", 2400 + k * 600, rnd.uniform(-900, 700), 90 + rnd.uniform(-20, 20), 992, rnd.uniform(1.0, 1.7), False)
    for k in range(8): put("Icicles", 3000 + k * 900, 1098, 90, 596, (.9, 1.2, .62), False)
    for x in (4180, 6720): lamp(x, 1120, 260)
    for x in (4240, 6660): lamp(x, -1120, 260, (1, .62, .3), 6)
    lamp(8330, 0, 300, (1, .55, .25), 7)


def pods():
    for y, n in ((-1160, "Bench"), (-1580, "Bench"), (-2010, "Fridge"), (1080, "Fridge"), (2500, "Bench")): put(n, 10105 if n == "Bench" else 10110, y, 0)
    for s in (-1, 1):                                                                       # under the catwalks
        yaw = -90 * s
        for n, x in (("Cabinets", 11750), ("Fridge", 13150), ("Bench", 13560), ("Racks", 14500), ("Lockers", 15060), ("Bench", 15600), ("Fridge", 16020), ("Chiller", 16700)):
            put(n, x, s * (3930 if n in ("Cabinets", "Lockers", "Bench", "Fridge") else 3900 if n == "Racks" else 3850), yaw)
        lamp(13500, s * 3650, 330, (.6, .88, 1), 10, 800); lamp(15700, s * 3650, 330, (.6, .88, 1), 10, 800); lamp(10330, s * 1600, 340, (.6, .88, 1), 10, 800)
        put("Gurney", 14050, s * 3560, 8 * s); put("Monitor", 13900, s * 3640, -60 * s); put("Gurney", 12250, s * 2620, 90 + 12 * s); put("PodRack", 17800, s * 2900, 180); put("PodRack", 17800, s * 1000, 180)
        put("PodCrane", 12000 if s < 0 else 16350, s * 1700, 0, 1392); put("Crates", 10350, s * 2950, 40 * s)
        for k in range(5): put("Icicles", 10900 + k * 1500, s * 3595, 90, 596, (.9, 1.3, .6), False)
    put("RobotArm", 14150, -240, 90); put("Console", 13050, 0, 0); put("Console", 16020, 0, 0); put("RobotArm", 17150, 1450, 200); put("RobotArm", 17150, -1450, 160); put("PodCrane", 14150, 200, 0, 1392)
    put("Gurney", 10560, 1420, 74); put("Monitor", 10470, 1290, 30); put("Gurney", 10620, -1500, 100); put("Monitor", 10500, -1420, -20); put("Cables", 12500, 330, 3, solid=False); put("Cables", 15300, -330, 178, solid=False)
    rnd = random.Random(3)
    for k in range(16): put("Icicles", rnd.uniform(10400, 17600), rnd.uniform(-3400, 3400), rnd.choice((0, 90)), 1390, rnd.uniform(1.3, 2.2), False)
    lamp(13050, 0, 260, (.45, .85, 1), 8, 600); lamp(16020, 0, 260, (.45, .85, 1), 8, 600)


def turbines():
    P = -800
    for x, s in ((21150, 1), (22250, 1), (23350, 1), (23450, -1)): put("Housing", x, s * 1790, -90 * s, P)
    put("BladeCradle", 18600, 1250, 90, P); put("BladeCradle", 18650, 1620, 86, P); put("BladeCradle", 22700, 1180, 94, P); put("Panel", 21700, 1420, -90, P); put("Panel", 22800, 1480, -90, P); put("Panel", 23900, -1150, 180, P)
    put("Chiller", 18220, 700, 0, P); put("Cabinets", 18150, -500, 0, P); put("Crates", 19300, 1700, 20, P); put("Crates", 22000, -1650, 80, P); put("Forklift", 21900, -1250, 150, P); put("Dewar", 23800, 700, 180, P); put("Dewar", 23800, 1000, 180, P); put("Fallen", 20600, 1250, 12, P)
    for x in range(18600, 23700, 1000):
        for s in (-1, 1): put("Manifold", x, s * 1985, -90 * s, 260, (1.6, 1.8, 1.8), False)
    rnd = random.Random(4)
    for x, y, w in ((18600, 0, 800), (19700, 500, 400), (20800, -400, 400), (21900, 300, 400), (23000, 0, 400)): [put("Icicles", x, y + s * 392, 90, -14, (.8, w / 620, .8), False) for s in (-1, 1)]
    for k in range(12): put("Icicles", 18300 + k * 480, rnd.uniform(-1500, 1500), rnd.choice((0, 90)), 1390, rnd.uniform(1.4, 2.4), False)
    # torn end of a gangway on platform 3: the gap from platform 2 was 9.3 m, the very limit of jump + dash (the bot fell in two of three runs)
    for w, h, m in ((240, 12, "MI_ArcticW_Grate"), (18, 22, "MI_ArcticW_SteelYellow")):
        for o in ((0,) if w > 100 else (-120, 120)):
            t = math.radians(141); b = tagged(eas.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), V(20600 + 70 * math.cos(t) - o * math.sin(t), -200 + 70 * math.sin(t) + o * math.cos(t), Z - 1 - h / 2 + (0 if w > 100 else 8)), unreal.Rotator(0, 0, 141)), "Gangway")
            b.set_actor_scale3d(V(2.4, w / 100, h / 100)); mt = next((c.get_material(0) for q in ALL if isinstance(q, unreal.StaticMeshActor) for c in [q.static_mesh_component] if c.get_material(0) and c.get_material(0).get_name() == m), None); mt and b.static_mesh_component.set_material(0, mt)
    for x in (18700, 21700, 23300): lamp(x, 1350, P + 380, (.45, .8, 1), 14, 1100)


def security():
    put("SurgeonLamp", 25000, 420, 90, 596, 1.55, False); put("Monitor", 24760, 520, 20); put("Monitor", 25250, 500, 160); put("Bench", 24110, 720, 0); put("Fridge", 24110, -700, 0); put("Lockers", 25905, -720, 180); put("Racks", 25890, 760, 180)
    put("Gurney", 24560, 330, 70); put("Cables", 25100, 80, 92, s=.8, solid=False); lamp(24400, 700, 300, (.6, .88, 1), 7, 600)
    for s in (-1, 1): put("Icicles", 25000, s * 960, 90, 594, (1, 2.8, .8), False)


def yard():
    for s in (-1, 1):
        put("PodRack", 26140, s * 1500, 0); put("PodRack", 26140, s * 1960, 0); put("PodRack", 26140, s * 2700, 0); put("Mast", 26420, s * 3680, -45 * s); put("Mast", 33650, s * 3700, 180 + 45 * s)
        put("Barrier", 28050, s * 1500, 0); put("Barrier", 30650, s * 1250, 0); put("Barrier", 32600, s * 2650, 90); put("Crates", 30050, s * 3720, 85)
        put("Manifold", 32000, s * 3985, -90 * s, 40, (1, 1.8, 1.5), False); put("Manifold", 30200, s * 3985, -90 * s, 40, (1, 1.6, 1.5), False)
        for k in range(8): put("Icicles", 26600 + k * 1000, s * 3960, 90, 1300, (1.6, 1.7, 2.4), False)
    put("PodTruck", 32050, -3420, 4); put("PodRack", 32000, 3780, -90); put("Forklift", 31600, 3300, 205)
    for y, n in ((2300, "Chiller"), (2800, "Chiller"), (-1300, "Dewar"), (-1600, "Dewar"), (-2150, "Chiller"), (-2650, "Chiller"), (780, "Cabinets")): put(n, 33870 if n != "Cabinets" else 33940, y, 180)
    put("Fallen", 27700, 2350, 30); put("Cables", 28000, -2350, 60, solid=False); put("Cables", 30400, 2400, 110, solid=False)


def control():
    put("ScreenWall", 36472, 0, 180, 335, 1.15, False); put("Desk", 35930, 0, 0); put("Chair", 35700, 40, 20); put("Chair", 35640, -260, 60); put("Chair", 35610, 300, -80)
    put("Racks", 34500, -1140, 90); put("Racks", 34900, -1140, 90); put("Racks", 35300, -1140, 90); put("Cabinets", 35850, -1155, 90); put("Lockers", 34060, 820, 0); put("Lockers", 34060, -800, 0); put("Bench", 34700, 1130, -90)
    put("Cables", 35000, -760, 176, solid=False); lamp(36100, 0, 330, (.45, .82, 1), 14, 900); lamp(34900, -900, 300, (.45, .82, 1), 6, 600)


def walls():
    """panels on the grey-box walls, more light in the two dark halls, light lines on the floor of the pod hall"""
    F = "/Game/Aegis/Environment/Arctic/Facility/"; W = {k: unreal.load_asset(F + "MI_ColdWall_" + v) for k, v in dict(Z2="Tunnel", Z3="Lab", Z4="Turbine", Z5="Secure", Z6="Yard", Z7="Control").items()}; n = {}
    for a in ALL:
        L = a.get_actor_label(); z = L[:2]
        if isinstance(a, unreal.StaticMeshActor) and z in W and "Wall" in L and "Glacier" not in L:
            c = a.static_mesh_component
            for i in range(c.get_num_materials()): c.set_material(i, W[z])
            n[z] = n.get(z, 0) + 1
        elif isinstance(a, unreal.PointLight) and 10000 < a.get_actor_location().x < 24000 and a.point_light_component.attenuation_radius == 2800: a.point_light_component.set_editor_property("intensity", 1100.0)
    print("WALLS", n)
    cube, cold = unreal.load_asset("/Engine/BasicShapes/Cube"), unreal.load_asset(F + "MI_FW_Cold")
    for s in (-1, 1):
        for k in range(6):                                                                 # two guide lines through the hall
            b = tagged(eas.spawn_actor_from_object(cube, V(10900 + k * 1200, s * 375, Z + 1)), "Line"); b.set_actor_scale3d(V(9, .06, .025)); b.static_mesh_component.set_material(0, cold); b.static_mesh_component.set_collision_profile_name("NoCollision"); b.static_mesh_component.set_editor_property("cast_shadow", False)
        for x in (11950, 14150, 16350): lamp(x, s * 1870, 210, (.35, .75, 1), 26, 1100)
        lamp(20100, s * 1500, -800 + 420, (.5, .8, 1), 22, 1300)
    lamp(22600, -1200, -800 + 420, (1, .6, .28), 16, 1100)


for ZONE in ZONES:
    for a in ALL:
        if "Ch2Dress_" + ZONE in [str(t) for t in a.tags]: eas.destroy_actor(a)
    globals()[ZONE](); print("DRESSED", ZONE, count.get(ZONE))
