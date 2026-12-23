# GDD §21.11 · Chapter 3 filled: the dig becomes a place where people worked and an old city comes out of the sand, the temple is furnished.
# Own models SM_DW_* (Tools/Content/Models/Desert/build_dig_world.py). Actors are tagged "Ch3Dress", so rebuild_ch3_zone.py leaves them alone.
# builtins.dress_zone = "dig" | "camp" | "temple" | "server" (default: all). Safe to run again; prints everything that stands on a spawn, patrol or checkpoint.
import builtins, math, random, unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); V = unreal.Vector; D = "/Game/Aegis/Environment/Desert/Dig/SM_"
ZONES = [getattr(builtins, "dress_zone", "")] if getattr(builtins, "dress_zone", "") else ["camp", "dig", "temple", "server"]
ALL = eas.get_all_level_actors(); assert unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name() == "L_Ch3_CrimsonTemple"
FIELD = next(a for a in ALL if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name() == "SM_Dig_Field").static_mesh_component
KEEP = []                                                                       # places that have to stay free
for a in ALL:
    if isinstance(a, (unreal.AegisArenaSpawnPoint, unreal.AegisCheckpoint, unreal.AegisEnemyBase, unreal.AegisHackTerminal, unreal.AegisStash, unreal.AegisSupplySpot, unreal.AegisWeaponPickup)): KEEP.append((a.get_actor_label(), a.get_actor_location()))
    if isinstance(a, unreal.AegisPatrolRoute):
        sp = a.get_component_by_class(unreal.SplineComponent); KEEP += [(a.get_actor_label(), sp.get_location_at_spline_point(i, unreal.SplineCoordinateSpace.WORLD)) for i in range(sp.get_number_of_spline_points())]
count = {}


def gz(x, y):
    r = FIELD.line_trace_component(V(x, y, 3500), V(x, y, -900), True, False, False); assert r, "no ground at %s %s" % (x, y); return r[0].z


def put(name, x, y, yaw=0.0, z=None, s=1.0, solid=True, sink=6.0, pitch=0.0, roll=0.0, foot=0.0, nav=True):
    """z None = on the desert; foot = radius over which the lowest ground counts."""
    if z is None: z = min([gz(x, y)] + [gz(x + math.cos(a) * foot, y + math.sin(a) * foot) for a in (0, 1.57, 3.14, 4.71) if foot]) - sink
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, V(x, y, z), unreal.Rotator(roll, pitch, yaw)); c = a.static_mesh_component; m = unreal.load_asset(D + name); assert m, name
    c.set_static_mesh(m); a.set_actor_scale3d(V(s, s, s) if not isinstance(s, tuple) else V(*s))
    if not solid: c.set_collision_profile_name("NoCollision")
    c.set_editor_property("can_ever_affect_navigation", bool(solid and nav)); a.tags = ["Ch3Dress", "Ch3Dress_" + ZONE]; count[ZONE] = count.get(ZONE, 0) + 1
    a.set_actor_label("Dress_%s_%s_%03d" % (ZONE, name.replace("DW_", ""), count[ZONE])); a.set_folder_path("Dress/" + ZONE)
    if solid:
        o, e, _ = unreal.SystemLibrary.get_component_bounds(c)
        for n, p in KEEP:
            if abs(p.x - o.x) < e.x + 55 and abs(p.y - o.y) < e.y + 55 and o.z - e.z < p.z < o.z + e.z + 120:
                hit = c.sphere_trace_component(p + V(0, 0, 1), p, 50.0, True) if False else c.k2_sphere_trace_component(p + V(0, 0, 30), p, 50.0, True, False, False) if hasattr(c, "k2_sphere_trace_component") else True
                if hit: print("IN THE WAY", a.get_actor_label(), "of", n, [round(p.x), round(p.y)])
    return a


def fire(x, y, z, s=0.7):
    f = eas.spawn_actor_from_class(unreal.AegisFireFX, V(x, y, z)); f.set_editor_property("data", unreal.load_asset("/Game/Aegis/Data/Environment/DA_Fire_Barrel")); f.set_editor_property("scale", s)
    f.tags = ["Ch3Dress", "Ch3Dress_" + ZONE]; f.set_actor_label("Dress_Fire"); f.set_folder_path("Dress/" + ZONE)


def brazier(x, y, z=0.0, s=1.2): put("Temple_Brazier", x, y, 0, z, s); fire(x, y, z + 48 * s, 0.6)


def camp():
    for x, y, yaw in ((-2400, -2150, 40), (-1700, -2500, 100), (-3050, -2500, 5), (-3950, -1950, -30)): put("DW_Tent", x, y, yaw)
    put("DW_Marquee", -2650, 830, 180, foot=300); put("DW_FindsTable", -2900, 800, 90); put("DW_FindsTable", -2450, 900, 0); put("DW_CrateOpen", -2700, 980, 15); put("DW_Crates", -2300, 700, 90)
    for x, y, yaw in ((-2650, 340, 0), (-2300, -1750, 25)): put("DW_Lamps", x, y, yaw, solid=False)
    put("DW_Crates", -1500, 950, 30); put("DW_Crates", -3300, -1050, 100); put("DW_Generator", -1550, 520, 200); put("DW_Tank", -3750, 350, 80); put("DW_Drums", -3500, 550, 0); put("DW_Reel", -1950, 1150, 60); put("DW_Sieve", -3350, 250, 20)
    for x, y, yaw in ((-330, -950, 95), (-380, 420, 85), (-1050, -1150, 20), (-1000, 560, -25)): put("DW_Sandbags", x, y, yaw)
    for x, y, yaw, s in ((-1300, -2850, 0, 1.0), (-4050, 2250, 80, 1.15), (-850, 2150, 200, .9), (-4450, -1200, 40, .8)): put("DW_DeadTree", x, y, yaw, s=s, sink=14)
    scatter((-4600, -300, -2900, 2400), 46)


def scatter(b, n):
    r = random.Random(len(ZONE) * 97 + n)
    for _ in range(n):
        x, y = r.uniform(b[0], b[1]), r.uniform(b[2], b[3])
        if abs(gz(x, y) - gz(x + 60, y)) < 45: put("DW_Shrub", x, y, r.uniform(0, 360), s=r.uniform(.7, 1.7), solid=False, sink=3)


def dig():
    # the old city
    put("DW_Colossus_Head", 10250, 3500, 206, foot=500, sink=110, pitch=8, roll=-6, s=1.55); put("DW_Colossus_Hand", 8700, 3050, 215, foot=150, sink=30, roll=7, s=1.25)
    put("DW_Ruin_A", 8050, 2170, 8, foot=350, sink=0); put("DW_Ruin_B", 11600, -700, 0, foot=250, sink=0); put("DW_Ruin_B", 5700, -2650, 200, foot=250, sink=4, s=.9)
    put("DW_Ruin_Arch", 12320, 0, 0, foot=260, sink=4); put("DW_Obelisk", 13350, 1000, 4, sink=20, foot=120); put("DW_Obelisk_Broken", 13520, -1000, 181, sink=20, foot=120)
    for s in (-1, 1): put("DW_Guardian", 14250, s * 1130, -90 * s, foot=170, sink=8)
    put("DW_Obelisk", 6000, 1050, 12, sink=60, foot=130, s=.85, roll=5)
    # what Helios brought
    put("DW_Excavator", 5300, -4400, 12, foot=600, sink=14); put("DW_Conveyor", 11500, -3650, 8, s=(1, 1, 1.32), foot=80, sink=20); put("DW_Truck", 12310, -3540, 8, foot=320, sink=4)
    put("DW_Truck", 15020, -3500, 95, foot=320, sink=4)
    put("DW_Marquee", 6650, -2200, 180, foot=400, sink=2); put("DW_Lamps", 6650, -1560, 0, solid=False); put("DW_Cabin", 8350, -2550, 3, foot=280, sink=4); put("DW_Generator", 8850, -2600, 170); put("DW_Tank", 7850, -2720, 95); put("DW_Drums", 8000, -2380, 40)
    put("DW_Gantry", 11000, 1900, 20, foot=250, sink=6); put("DW_Reel", 10500, 1500, 60); put("DW_CrateOpen", 10620, 2080, 20); put("DW_Crates", 11330, 1420, 10)
    for x, y, yaw in ((6420, -2280, 0), (6900, -2150, 90), (8750, 1600, 25), (11450, -820, 90)): put("DW_FindsTable", x, y, yaw)
    for x, y, yaw in ((6200, -1700, 20), (8800, 2250, 60), (7300, 1850, 130), (12050, -420, 200)): put("DW_Sieve", x, y, yaw)
    for x, y, yaw in ((6250, -2380, 80), (5750, 420, 20), (9900, -1650, 70), (13250, 2150, 0), (15000, 1150, 90), (15000, -1200, 0), (7100, 2350, 10)): put("DW_Crates", x, y, yaw)
    for x, y, yaw in ((7100, -2380, 0), (8120, 2080, 95), (13400, -1650, 40)): put("DW_CrateOpen", x, y, yaw)
    for x, y, yaw in ((8650, -480, 88), (10420, 420, 95), (9350, 950, 80), (13700, 760, 86), (13800, -420, 92), (10350, -650, 75), (7350, -1150, 60), (11650, 400, 100)): put("DW_Sandbags", x, y, yaw)
    for x in (9050, 9460, 9870): put("DW_Fence", x, -3120, 0, sink=10)
    for x, y in ((9950, -2100), (6300, 2200), (12500, 1750), (14600, 1850)): put("DW_Drums", x, y, x % 90)
    put("DW_Cart", 12650, 1250, 40); put("DW_Cart", 9950, -1950, 160); put("DW_Generator", 13000, 1900, 30); put("DW_Reel", 7450, -1700, 10); put("DW_Urns", 8350, 1900, 0); put("DW_Urns", 11500, -480, 60)
    for x, y in ((13450, 430), (13450, -430), (14450, 430), (14450, -430)): put("DW_Lamps", x, y, 0, solid=False)
    for x, y, yaw, s in ((5500, 2750, 10, 1.2), (10900, -4350, 90, 1.0), (15000, -2250, 30, 1.1), (12750, -2350, 160, .9), (3900, -3650, 70, 1.2), (7700, 3950, 200, 1.0), (14900, 2350, 300, 1.2)): put("DW_DeadTree", x, y, yaw, s=s, sink=14)
    scatter((3900, 15300, -4900, 4100), 120)


def temple():
    P = lambda *a, **k: put(*a, z=k.pop("z", 0.0), **k)
    for s in (-1, 1): P("DW_Guardian", 17000, s * 1190, -90 * s, s=.9); P("DW_Offering", 17000, s * 870, 0); P("DW_Banner", 16000 + 750, s * 1392, -90 * s, z=980, solid=False, s=1.2); P("DW_Banner", 17250, s * 1392, -90 * s, z=980, solid=False, s=1.2); brazier(16750, s * 1010); brazier(17250, s * 1010)
    P("DW_Urns", 16250, 1000, 20); P("DW_Urns", 17850, 1250, 100); P("DW_Shelf", 17930, -700, 90); P("DW_Crates", 16250, -720, 90); P("DW_Cables", 16900, -120, 5, solid=False); P("DW_Cables", 17650, 700, 60, solid=False); P("DW_Cart", 16180, 620, 80)
    # catacombs
    for x, y, yaw in ((18850, 1150, 90), (20900, 1235, 0), (22880, 1560, 90), (22150, 2330, 90), (20150, 2060, 90)): P("DW_Shelf", x, y, yaw)
    for x, y, yaw in ((18420, 1010, 0), (21020, 1300, 200), (22250, 2570, 90), (18540, 2080, 20), (22900, 2180, 60)): P("DW_Urns", x, y, yaw, s=.9)
    P("DW_Offering", 22190, 1090, 90); P("DW_Offering", 20600, 1010, 0, s=.8)
    # sand pool
    P("DW_Guardian", 18560, -1750, 0); P("DW_Guardian", 18560, -2650, 0); P("DW_Guardian", 22800, -1850, 180); P("DW_Guardian", 22780, -2750, 180); P("DW_Generator", 18700, -920, -20); P("DW_Tank", 19250, -900, 0); P("DW_Crates", 22550, -900, 180); P("DW_Reel", 22100, -930, 20); P("DW_Cart", 19000, -2250, 60)
    P("DW_Urns", 18850, -3600, 0); P("DW_Urns", 19300, -3520, 90); P("DW_Shelf", 22300, -3640, 0); P("DW_Crates", 22700, -3560, 180)
    for x in (19700, 20650, 21600): [P("DW_Banner", x, y, yaw, z=1050, solid=False, s=1.3) for y, yaw in ((-1232, -90), (-3262, 90))]
    # ante room and seal hall
    P("DW_Urns", 23260, 960, 0); P("DW_Urns", 23780, -1480, 40); P("DW_Crates", 23700, 1500, 180); P("DW_Cart", 23300, -950, 30); P("DW_Cables", 23500, 250, 90, solid=False)
    for s in (-1, 1): P("DW_Guardian", 26800, s * 830, 180, s=.9); P("DW_Banner", 26985, s * 1050, 180, z=1050, solid=False, s=1.3); P("DW_Offering", 24170, s * 640, 90)
    for x in (24500, 25300, 26100): P("DW_Banner", x, -1488, 90, z=1050, solid=False, s=1.2)
    for x in (24400, 25300): P("DW_Banner", x, 1488, -90, z=1050, solid=False, s=1.2)
    P("DW_Shelf", 24750, -1430, 0); P("DW_Urns", 24180, 1330, 0); P("DW_Urns", 24180, -1300, 90); P("DW_Urns", 26500, 1350, 10); P("DW_CrateOpen", 24250, -480, 80); P("DW_FindsTable", 25500, -1370, 180); P("DW_Sieve", 25950, 1330, 90)


def server():
    P = lambda *a, **k: put(*a, z=k.pop("z", 0.0), **k)
    for s in (-1, 1): P("DW_Guardian", 27440, s * 1150, 0, s=1.15); P("DW_Guardian", 33020, s * 1150, 180, s=1.15); P("DW_Banner", 27215, s * 1900, 0, z=1200, solid=False, s=1.5); P("DW_Banner", 33195, s * 1900, 180, z=1200, solid=False, s=1.5)
    P("DW_Cabin", 28700, 2780, 180); P("DW_Cabin", 31550, -2780, 0); P("DW_Generator", 29300, 2750, 180); P("DW_Generator", 31000, -2700, 0); P("DW_Tank", 31750, 2780, 0); P("DW_Tank", 28700, -2780, 0)
    for x, y, yaw in ((28900, -350, 85), (28900, 420, 95), (31500, -420, 95), (31500, 380, 85), (30200, 1250, 0), (30200, -1250, 0), (29300, 2150, 20), (31050, -2150, 20), (27800, 1900, 90), (32650, -1900, 90)): P("DW_Sandbags", x, y, yaw)
    for x, y, yaw in ((29050, -2550, 0), (31300, 2450, 90), (27500, -500, 90), (32900, 480, 90), (29750, 1500, 30)): P("DW_Crates", x, y, yaw)
    for x, y, yaw in ((29650, -1050, 20), (30850, 980, 200), (28500, 1900, 90), (32000, -1700, 0), (27600, 620, 60)): P("DW_Cart", x, y, yaw)
    for x, y, yaw in ((29250, 200, 4), (31150, -200, 3), (30250, 1650, 92), (30120, -1650, 88), (28550, -2100, 40), (31900, 2050, 35), (29000, -900, 60), (31500, 950, 58)): P("DW_Cables", x, y, yaw, solid=False)
    for x, y, yaw in ((29550, 2550, 60), (30900, -2650, 100), (32700, 1650, 0)): P("DW_Reel", x, y, yaw)
    P("DW_Drums", 28250, -2700, 0); P("DW_Drums", 32250, 2350, 30); P("DW_Cart", 34900, 300, 90); P("DW_Cart", 33620, -250, 0); P("DW_Cables", 34500, 60, 8, solid=False); P("DW_Crates", 34950, 650, 0)


for ZONE in ZONES:
    for a in eas.get_all_level_actors():
        if ("Ch3Dress_" + ZONE) in [str(t) for t in a.tags]: eas.destroy_actor(a)
    globals()[ZONE](); print("DRESSED", ZONE, count.get(ZONE))
