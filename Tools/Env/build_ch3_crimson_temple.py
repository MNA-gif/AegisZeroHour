# GDD §7.3 Chapter 3 "Crimson Temple" · builds /Game/Aegis/Levels/L_Ch3_CrimsonTemple/L_Ch3_CrimsonTemple from the own desert kit
# (Tools/Content/Models/Desert, setup_desert_kit.py, setup_ch3_data.py). Every actor of this script is tagged "Ch3"; safe to run again.
# Afterwards: RebuildNavigation, bake_rain_height.py, place_map_edges.py. x = east, y = north, z = up. GDD tempo table:
#   T2 Canyon camp (z 1200)     x -4000..1200    bench, start kit, Emre; the way down: ramp (south) or the long dune (slide)
#   Z1 Outer dig                x 1200..15900    mortar posts at 30-60 m, sand storm, Shadow: old tunnel in the north ridge
#   Z2 Hall                     x 16000..18000   the way splits: catacombs (north, Shadow) / sand pool (south, Storm)
#   Z3 Seal hall                x 24000..27000   three sun mirrors, archaeologist's note, L7 niche
#   Z4 Server temple            x 27200..33200   3 minutes, 3 entrances, Sand Claw at minute 2
#   Z5 Server records           x 33300..35200   the neural map, L6 terminal
#   Z6 The pit at the cliff     centre 40300, 0  KOLOS in the chasm east of it (GDD 21.9); vault with the Vektor in the north
#   One zone alone: Tools/Env/rebuild_ch3_zone.py
#   Z7 Night boat               far away         last scene (AAegisBoatScene)
import unreal, random, math

TAG = "Ch3"
LEVEL = "/Game/Aegis/Levels/L_Ch3_CrimsonTemple/L_Ch3_CrimsonTemple"
D, SHARED, ARCTIC, DATA = "/Game/Aegis/Environment/Desert/Dig/", "/Game/Aegis/Environment/Shared/", "/Game/Aegis/Environment/Arctic/", "/Game/Aegis/Data/"
SFX = "/Game/Aegis/Audio/SFX/"
EAL, L = unreal.EditorAssetLibrary, unreal.load_asset
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
V, LC = unreal.Vector, unreal.LinearColor
R = lambda pitch=0.0, yaw=0.0, roll=0.0: unreal.Rotator(roll, pitch, yaw)
rnd = random.Random(703)
E = "/Game/Aegis/Characters/Enemies/Ch3_Hazmat/"
cls = lambda p: L(p).generated_class()
MORTAR, CLAW, HUNTER, PRIEST = (cls(E + "%s/BP_Enemy_%s" % (n, n)) for n in ("PlasmaMortar", "SandClaw", "SandHunter", "TechnoPriest"))
POINTS = {CLAW: 8, PRIEST: 3, MORTAR: 3}                                               # Rusher 2 (GDD §5.2)
TEMPLE = L(DATA + "Environment/DA_CrimsonTemple")


def arena_data(name, waves, max_alive=8, refill=4):
    p = DATA + name
    da = L(p) if EAL.does_asset_exist(p) else EAL.duplicate_asset(DATA + "DA_Arena_Test", p)
    da.set_editor_property("waves", [unreal.AegisArenaWave(budget=sum(POINTS.get(e, 2) for e in en), group_points=g, refill_below_points=refill, enemies=en) for en, g in waves])
    da.set_editor_property("max_alive_enemies", max_alive); EAL.save_loaded_asset(da, False)
    return da


H, P, M, K = HUNTER, PRIEST, MORTAR, CLAW
DA_DIG = arena_data("DA_Arena_Ch3_Dig", [([H, H, H], 6), ([P, H, H, H], 9)], 6)
DA_GATE = arena_data("DA_Arena_Ch3_Gate", [([M, H, H, H], 9), ([P, M, H, H, H], 9)], 7)
DA_POOL = arena_data("DA_Arena_Ch3_Pool", [([P, H, H, H], 9), ([P, M, H, H, H], 9), ([K, H, H], 12)], 7)
# Three minutes (GDD: high intensity, the glory kill loop keeps you alive): many light enemies, a priest and a gunner in every wave.
DA_SIEGE = arena_data("DA_Arena_Ch3_Siege", [([H, H, H, H], 8), ([P, H, H, H, H], 9), ([M, H, H, H, H, H], 10), ([P, M, H, H, H, H], 10), ([M, M, H, H, H, H, H], 12), ([P, P, H, H, H, H, H], 12),
                                               ([M, P, H, H, H, H, H, H], 14)], 9, 5)

if EAL.does_asset_exist(LEVEL): les.load_level(LEVEL)
else: les.new_level(LEVEL); print("CREATED:", LEVEL)
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]: eas.destroy_actor(a)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert world.get_name() == "L_Ch3_CrimsonTemple", world.get_name()
zone, count = {"f": "T2_Camp", "p": "T2"}, {"mesh": 0, "light": 0, "enemy": 0}


def set_zone(f, p): zone["f"], zone["p"] = f, p


def tag(a, label, sub=""):
    a.tags = list(a.tags) + [TAG]; a.set_actor_label("%s_%s" % (zone["p"], label)); a.set_folder_path(zone["f"] + ("/" + sub if sub else "")); return a


def spawn(c, x, y, z=0.0, yaw=0.0, label="", sub="Gameplay", pitch=0.0, roll=0.0):
    return tag(eas.spawn_actor_from_class(c, V(x, y, z), R(pitch, yaw, roll)), label or c.__name__, sub)


def put(name, x=0.0, y=0.0, z=0.0, yaw=0.0, s=1.0, sub="Geo", solid=True, pitch=0.0, roll=0.0, mat=None, nav=True, label=None, shadow=True):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, V(x, y, z), R(pitch, yaw, roll)); c = a.static_mesh_component
    m = L(name if name.startswith("/") else D + "SM_" + name); assert m, name
    c.set_static_mesh(m); a.set_actor_scale3d(V(*s) if isinstance(s, tuple) else V(s, s, s))
    if not solid: c.set_collision_profile_name("NoCollision")
    c.set_editor_property("can_ever_affect_navigation", bool(solid and nav))
    if not shadow: c.set_editor_property("cast_shadow", False)
    if mat: c.set_material(0, L(mat if mat.startswith("/") else D + mat))
    count["mesh"] += 1
    return tag(a, "%s_%03d" % (label or name.split("/")[-1], count["mesh"]), sub)


def camp(name, x, y, z, yaw=0.0, s=1.0):
    """Camp model of Chapter 2 with desert dust in place of the snow."""
    a = put(ARCTIC + "Glacier/SM_Camp_" + name, x, y, z, yaw, s, "Camp"); c = a.static_mesh_component
    for i, sl in enumerate(c.static_mesh.static_materials):
        p = D + "MI_Dig_" + str(sl.material_slot_name).split(".")[0]
        c.set_material(i, L(p) if EAL.does_asset_exist(p) else L(D + "MI_Dig_Paint"))
    return a


def gz(x, y, top=3500.0):
    """Height of the desert floor. Asks the field mesh itself: a world trace does not see actors spawned in the same script run
    (every height came back as 0 and the camp was built 12 m under the ground)."""
    r = FIELD.static_mesh_component.line_trace_component(V(x, y, top), V(x, y, -900), True, False, False)
    assert r, "no ground at %s %s" % (x, y)
    return r[0].z


def light(x, y, z, color, cd, radius, label, vol=1.0, shadow=False, spot=None, pitch=-90.0, yaw=0.0, source=20.0):
    a = eas.spawn_actor_from_class(unreal.SpotLight if spot else unreal.PointLight, V(x, y, z), R(pitch, yaw)); c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); c.set_intensity(cd)
    c.set_light_color(LC(*color, 1)); c.set_attenuation_radius(radius); c.set_cast_shadows(shadow); c.set_volumetric_scattering_intensity(vol); c.set_editor_property("source_radius", source)
    if spot: c.set_outer_cone_angle(spot); c.set_inner_cone_angle(spot * 0.55)
    count["light"] += 1
    return tag(a, "Light_" + label, "Lights")


GOLD, FLAME, COLD, CYAN, REDL, GREEN = (1.0, 0.63, 0.27), (1.0, 0.42, 0.13), (0.78, 0.90, 1.0), (0.20, 0.55, 1.0), (1.0, 0.10, 0.05), (0.2, 1.0, 0.3)


def shaft(x, y, top, floor, r, label, cd=900.0, color=GOLD, lean=(0.10, 0.05), beams=3):
    """Sunlight through a hole in the roof: a spot that lights the mist, and soft bodies of light inside it."""
    h = top - floor; ax, ay = math.degrees(math.atan(lean[0])), lean[1]
    d = V(lean[0], lean[1], -1.0); yaw = math.degrees(math.atan2(lean[1], lean[0])); pitch = -math.degrees(math.atan2(1.0, math.hypot(*lean)))
    light(x - lean[0] * 250, y - lean[1] * 250, top + 250, color, cd, h + 1400, label, 5.0, True, math.degrees(math.atan2(r, h + 250)) * 1.05, pitch, yaw, 60)
    for k in range(beams):
        q = r * rnd.uniform(0.38, 0.75); ox, oy = rnd.uniform(-0.4, 0.4) * r, rnd.uniform(-0.4, 0.4) * r
        put("Beam_Tube", x + ox, y + oy, top - 20, yaw, ((h + 40) / 100, q / 50, q / 50), "Lights", False, pitch, mat="MI_SunBeam_Shaft", shadow=False, label="Shaft")


def enemy(c, x, y, z=0.0, yaw=0.0, label="Guard"):
    count["enemy"] += 1; return spawn(c, x, y, z + 100, yaw, "%s_%02d" % (label, count["enemy"]), "Enemies")


def patrol(pts, who=None, loop=True, label="Patrol"):
    r = spawn(unreal.AegisPatrolRoute, pts[0][0], pts[0][1], pts[0][2] + 50, 0, label); sp = r.get_component_by_class(unreal.SplineComponent); sp.clear_spline_points(False)
    for x, y, z in pts: sp.add_spline_point(V(x, y, z + 50), unreal.SplineCoordinateSpace.WORLD, False)
    sp.set_closed_loop(loop, False); sp.update_spline(); r.set_editor_property("loop", loop)
    if who: who.set_editor_property("patrol_route", r)
    return r


def drone(pts, master, label, loop=True, height=235.0):
    a = spawn(unreal.AegisWatchDrone, pts[0][0], pts[0][1], pts[0][2] + height, 0, label); a.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(L(D + "SM_Watch_Drone"))
    for k, v in dict(route=patrol(pts, None, loop, label + "_Route"), master=master, height=height, cone_mesh=L(D + "SM_Drone_Cone"), alarm_sound=L(SFX + "SFX_OffScreenWarning"), down_sound=L(SFX + "Ch3/SFX_Tower_Hit")).items(): a.set_editor_property(k, v)
    return a


def box(c, x, y, z, ext, label, sub="Gameplay"):
    a = spawn(c, x, y, z, 0, label, sub); a.get_component_by_class(unreal.BoxComponent).set_box_extent(V(*ext)); return a


def arena(da, at, ext, spawns, label, doors=()):
    d = box(unreal.AegisArenaDirector, *at, ext, label + "_Director"); d.set_editor_property("arena_data", da)
    d.set_editor_property("spawn_points", [spawn(unreal.AegisArenaSpawnPoint, x, y, z + 10, 0, "%s_Spawn_%02d" % (label, i)) for i, (x, y, z) in enumerate(spawns)])
    if doors: d.set_editor_property("doors", list(doors))
    return d


def checkpoint(x, y, z, n, boss=False):
    a = spawn(unreal.AegisCheckpoint, x, y, z + 100, 0, "Checkpoint_%02d" % n)
    for k, v in dict(checkpoint_id="Ch3_CP%02d" % n, chapter_start=n == 1, boss_start=boss).items(): a.set_editor_property(k, v)
    return a


RES, ROUTE = unreal.AegisResourceType, unreal.AegisStashRoute


def stash(x, y, z, res, units, route, label):
    a = spawn(unreal.AegisStash, x, y, z, 0, "Stash_" + label)
    for k, v in dict(resource=res, units=units, route=route).items(): a.set_editor_property(k, v)
    light(x, y, z + 110, GREEN, 6, 420, "Stash_" + label, 0.4)
    return a


LOOT = unreal.AegisLootType


def supply(x, y, z, loot, respawn, label, reach=6000.0):
    """Ammo / Bio-Gel that lies there (again after `respawn` s; 0 = once)."""
    a = spawn(unreal.AegisSupplySpot, x, y, z, 0, "Supply_" + label, "Supply")
    for k, v in dict(type=loot, respawn_seconds=respawn, active_range=reach).items(): a.set_editor_property(k, v)
    return a


def story(x, y, z, ext, lines, label, on_start=False, wait_for=None):
    a = eas.spawn_actor_from_class(unreal.AegisStoryTrigger, V(x, y, z)); a.trigger.set_box_extent(V(*ext)); out = []
    for sp, text, delay, dur in lines:
        n = unreal.AegisStoryLine()
        for k, v in dict(speaker=sp, text=text, delay=delay, duration=dur).items(): n.set_editor_property(k, v)
        out.append(n)
    a.set_editor_property("lines", out); a.set_editor_property("play_on_start", on_start)
    if wait_for: a.set_editor_property("wait_for_dead", wait_for)
    return tag(a, "Story_" + label, "Story")


def pickup(x, y, z, weapon, mode, label, speaker="", line=""):
    a = spawn(unreal.AegisWeaponPickup, x, y, z, 0, "Weapon_" + label); a.set_editor_property("weapon", L(DATA + "Weapons/DA_Weapon_" + weapon)); a.set_editor_property("mode", mode)
    if line: a.set_editor_property("line_speaker", speaker); a.set_editor_property("line", line)
    return a


def blast_door(x, y, w, h, label, is_open):
    a = spawn(unreal.AegisArenaDoor, x, y, 0, 0, label); a.set_editor_property("open_at_start", is_open); a.set_actor_scale3d(V(1.4, w / 400, h / 300))
    p = a.get_component_by_class(unreal.StaticMeshComponent); p.set_static_mesh(L(D + ("SM_Blast_Door_Big" if w > 700 else "SM_Blast_Door"))); a.set_editor_property("own_move_time", 1.1); return a


def sound(name, x, y, z, label, vol=1.0, inner=400.0, fall=3000.0):
    a = spawn(unreal.AmbientSound, x, y, z, 0, "Sound_" + label, "Audio"); c = a.get_component_by_class(unreal.AudioComponent); c.set_sound(L(SFX + name)); c.set_editor_property("volume_multiplier", vol)
    c.set_editor_property("override_attenuation", True); t = c.get_editor_property("attenuation_overrides"); t.set_editor_property("attenuation_shape_extents", V(inner, 0, 0)); t.set_editor_property("falloff_distance", fall); c.set_editor_property("attenuation_overrides", t)
    return a


# =============================================================================== the desert
set_zone("Z0_Desert", "W0")
FIELD = put("Dig_Field", label="Field"); put("Desert_Mesas", 22000, 0, -300, 0, (1.4, 1.4, 1.25), solid=False, label="Mesas")   # ring round everything: inner radius 36400
WALLS = ("Canyon_Wall_A", "Canyon_Wall_B", "Canyon_Wall_C")
for i, x in enumerate(range(2100, 17000, 2600)):                                       # both sides of the canyon
    put(WALLS[i % 3], x, 6250 + rnd.uniform(-120, 120), -60, rnd.uniform(-5, 5), (1.0, 1.0, rnd.uniform(1.0, 1.25)), "Canyon")
    put(WALLS[(i + 1) % 3], x + 500, -6250 + rnd.uniform(-120, 120), -60, 180 + rnd.uniform(-5, 5), (1.0, 1.0, rnd.uniform(1.05, 1.35)), "Canyon")
for y, k in ((3350, 1), (5700, 0), (-3350, 0), (-5700, 1)): put(WALLS[k], 15950, y, -60, -90, (1, 1, 1.05), "Canyon")          # beside the temple front
for y, k in ((4050, 2), (6300, 0), (-4750, 2), (-6900, 1)): put(WALLS[k], 500, y, -60, 90, (1, 1, 1.45), "Canyon")              # the cliff the camp stands on
for x, y, yaw, k in ((-1700, 2850, 0, 0), (-4300, 2700, 8, 1), (-5000, 200, 90, 2), (-4900, -2300, 84, 0), (-3300, -3650, 180, 1), (-700, -3750, 176, 0)):
    put(WALLS[k], x, y, 1120, yaw, (1, 1, 0.9), "Canyon")
put("Canyon_Arch", -250, -350, 1185, 90, 1.25, "Canyon")
for y, yaw in ((-2110, 20), (2110, 200)): put("Canyon_Rock_A", 16260, y, -120, yaw, (2.0, 2.1, 2.6), "Rocks")                       # closes the gaps between the front and the cliff
put("Temple_Facade", label="Facade"); put("Temple_Pyramid", label="Pyramid", solid=False)
for k in range(46):                                                                     # boulders at the foot of the walls and in the open
    side = rnd.choice((-1, 1)); x = rnd.uniform(2200, 15200); y = side * rnd.uniform(4300 if side < 0 else 2600, 5350 if side < 0 else 4000) if k < 30 else rnd.uniform(-3800, 2600)
    if k >= 30 and any(math.hypot(x - a, y - b) < 900 for a, b in ((6700, 1900), (9600, -2300), (12000, 2100), (9600, -3800))) or (x > 13400 and abs(y) < 1500) or (x < 5600 and -2900 < y < 2100): continue
    put(rnd.choice(("Canyon_Rock_A", "Canyon_Rock_B", "Canyon_Rock_B", "Canyon_Rock_C")), x, y, gz(x, y) - rnd.uniform(10, 40), rnd.uniform(0, 360), rnd.uniform(0.7, 1.7), "Rocks")
for x, y, yaw, n in ((3400, -4600, 20, "Dune_A"), (11400, -4700, 200, "Dune_A"), (14300, 3000, 100, "Dune_A"), (7700, -700, 70, "Dune_B"), (12900, -2100, 300, "Dune_B"), (4300, 2500, 10, "Dune_B")):
    put(n, x, y, gz(x, y) - 12, yaw, 1.0, "Rocks")

# =============================================================================== T2 · canyon camp (GDD §4.11 T2: bench)
set_zone("T2_Camp", "T2"); Z = 1200.0
spawn(unreal.PlayerStart, -3100, -350, gz(-3100, -350) + 100, 0, "PlayerStart"); checkpoint(-2800, -350, gz(-2800, -350), 1)
pickup(-3100, -350, Z + 100, "Kodiak", unreal.AegisWeaponPickupMode.START_KIT, "Kodiak_StartKit")
emre = spawn(L("/Game/Aegis/Characters/Companions/Emre/BP_Emre").generated_class(), -2650, 60, gz(-2650, 60) + 110, -60, "Emre")
emre.set_editor_property("own_chatter", ["Botlarımın içinde küçük bir çöl var abi.", "Dün donuyordum, bugün pişiyorum. Bir orta yol yok mu?", "Dört bin yıllık tapınağa sunucu kurmuşlar. Kablolamasını merak ettim.",
                                         "Anneme söz verdim abi, dönünce yemeğe gideceğim.", "Duvardaki adam bana mı bakıyor, yoksa bana mı öyle geliyor?", "Sen hiç konuşmuyorsun abi, tamam, anladım, ben konuşurum."])
spawn(unreal.AegisWorkbench, -2000, 1250, gz(-2000, 1250), 180, "Workbench_T2")
stash(-1500, 1350, gz(-1500, 1350) + 5, RES.NANO_ALLOY, 2, ROUTE.EXPLORATION, "Camp")
for x, y, yaw in ((-2300, 1750, -90), (-3500, 1350, -60)):
    put("/Game/Aegis/Environment/Desert/SM_Desert_AegisTent", x, y, gz(x, y) - 4, yaw, 6.5, "Camp")
for n, x, y, yaw, s in (("CargoStack", -3300, -1500, 20, 1), ("Carrier", -1500, -1650, 155, 1), ("RadioMast", -3950, -900, 0, 1), ("CargoStack", -1150, 1700, 100, 0.9), ("WeatherStation", -900, -2350, 0, 1)):
    camp(n, x, y, gz(x, y) - 6, yaw, s)
for x, y in ((-2150, 950), (-2900, -1100), (-1000, -900)): light(x, y, Z + 260, GOLD, 24, 900, "Camp_%d" % x)
for x, y, yaw in ((900, 100, 90), (900, -400, 86), (880, -900, 97)): put("Dig_Barrier", x, y, gz(x, y) - 4, yaw, 1.0, "Camp")
story(-2700, -200, Z + 200, (1500, 1700, 500), [
    ("Emre", "Buz bitti, kum başladı abi. Botlarımın içi şimdiden çöl.", 1.5, 3.5),
    ("Kaelen", "Tezgâh şurada. Hazırlan.", 0.5, 2.5)], "Camp", on_start=True)
story(200, -300, Z + 200, (450, 3000, 500), [
    ("Emre", "Komutanım, bir şey sorabilir miyim? Sibirya'daki uçak neden hazırdı? Kim haber verdi onlara?", 0.4, 5.0),
    ("Vural", "Sorgulamayı kesin de işinize bakın! Gobi'deki bu antik bok çukurunun altında nöral veri madenciliği yapıyorlar.", 0.5, 5.5),
    ("Vural", "Kerem'in beynindeki şifreleri oradaki ana sunucuya aktarıyorlar. İçeri girin ve o sunucuları havaya uçurun!", 0.1, 5.5),
    ("Emre", "...Bana bağırdı mı az önce?", 1.6, 2.5),
    ("Kaelen", "Hareket et.", 0.6, 2.0)], "Briefing")

# =============================================================================== Z1 · the way down and the outer dig
set_zone("Z1_OuterDig", "Z1")
POSTS = [(6700, 1900, 180), (9600, -2300, 180), (12000, 2100, 180)]
for i, (x, y, yaw) in enumerate(POSTS):
    z = gz(x, y); put("Dig_Scaffold", x, y, z - 6, 0, 1.0, "Dig")
    enemy(MORTAR, x + 60, y, z + 665, yaw, "MortarPost"); spawn(unreal.AegisPerchPoint, x + 60, y, z + 665, yaw, "Perch_%d" % i)
    light(x, y, z + 900, REDL, 30, 1400, "Post_%d" % i, 2.0)
put("Dig_DrillRig", 9600, -3950, gz(9600, -3950) - 30, 0, 1.0, "Dig")
bit = spawn(unreal.AegisQuicksand, 9600, -3950, gz(9600, -3950) - 60, 0, "RigBit", "Dig"); bit.sand.set_collision_profile_name("NoCollision"); bit.drill.set_static_mesh(L(D + "SM_Dig_DrillBit")); bit.set_editor_property("radius", 420.0)
bit.set_editor_property("data", TEMPLE)
for x, y, yaw, s in ((7800, -5000, 15, 1.0), (13700, 3800, -10, 0.9), (13900, -3900, 25, 1.1), (4700, 3500, 40, 0.75)): put("Dig_HeliosTower", x, y, gz(x, y) - 60, yaw, s, "Dig")
for x, y, yaw in ((5600, -700, 30), (8900, 1100, 200), (11300, -1300, 80), (13300, 1500, 220), (14700, -1500, 140), (14700, 1500, 220)):
    z = gz(x, y); put("Dig_FloodMast", x, y, z - 4, yaw, 1.0, "Dig")
for x, y, yaw in ((6100, 0, 90), (6400, -1500, 70), (7600, 900, 100), (8800, -1200, 90), (9000, 300, 85), (10600, -900, 95), (10900, 900, 90), (11900, -200, 80), (12700, -1000, 100), (12900, 700, 90), (13900, 300, 90), (13900, -500, 90), (7200, -2300, 60), (12300, -2700, 120)):
    put("Dig_Barrier", x, y, gz(x, y) - 6, yaw + rnd.uniform(-8, 8), (1.25, 1.2, 1.15), "Cover")
for x, y, yaw in ((5300, -1050, 100), (8100, -400, 15), (10100, 200, 95), (11700, 1000, 160), (13200, -1700, 30), (6900, 2900, 0)): put("Dig_Pipes", x, y, gz(x, y) - 4, yaw, 1.15, "Cover")
for x, y, n, yaw in ((7300, -1100, "Temple_PillarBroken", 0), (9700, -300, "Temple_ColumnFallen", 30), (12300, -1700, "Temple_PillarBroken", 0), (12950, -900, "Temple_ColumnFallen", 100), (14500, 700, "Temple_PillarBroken", 0), (14500, -700, "Temple_PillarBroken", 40), (10800, 1700, "Temple_Rubble", 0), (11800, -1000, "Temple_Rubble", 90)):
    put(n, x, y, gz(x, y) - 14, yaw, 1.1, "Cover")
for y in (-620, 620):
    for x in (13900, 14900): put("Temple_Pillar_900", x, y, gz(x, y) - 30, 0, 1.0, "Cover")
    put("Temple_Brazier", 15450, y * 0.72, gz(15450, y * 0.72), 0, 1.5, "Cover")
    f = spawn(unreal.AegisFireFX, 15450, y * 0.72, gz(15450, y * 0.72) + 60, 0, "GateFire", "Lights"); f.set_editor_property("data", L(DATA + "Environment/DA_Fire_Barrel")); f.set_editor_property("scale", 0.7)
# Shadow route: ridge with the old tunnel (floor z 12, middle y 5300, x 4000..12000, windows to the south)
put("Canyon_Ridge", label="Ridge"); put("Canyon_RidgeFrames", solid=False, label="RidgeFrames")
for x in range(4500, 11800, 1450): put("Dig_TunnelProps", x, 5300, 12, 0, 1.0, "Tunnel", False)
for x in (4300, 5900, 7900, 9900, 11600): light(x, 5420, 330, FLAME, 26, 1300, "Tunnel_%d" % x, 1.5)
light(3950, 5000, 380, CYAN, 26, 1100, "Shadow_TunnelIn", 1.5)
stash(8050, 5470, 14, RES.BIO_POLYMER, 2, ROUTE.SHADOW, "Tunnel"); stash(9600, -5000, gz(9600, -5000) + 4, RES.NANO_ALLOY, 1, ROUTE.STORM, "BehindRig")
g1 = enemy(HUNTER, 6400, 5300, 14, 180, "TunnelGuard"); patrol([(4900, 5300, 12), (7600, 5300, 12)], g1, False, "TunnelPatrol_A")
g2 = enemy(HUNTER, 10200, 5300, 14, 0, "TunnelGuard"); patrol([(8400, 5300, 12), (11300, 5300, 12)], g2, False, "TunnelPatrol_B")
for x, y, pts in ((7400, -300, [(7400, -300), (7000, 1000), (8300, 1200), (8500, -200)]), (11200, 200, [(11200, 200), (12400, 600), (12300, -1300), (10700, -1300)])):
    g = enemy(HUNTER, x, y, gz(x, y), 180, "DigGuard"); patrol([(a, b, gz(a, b)) for a, b in pts], g, True, "DigPatrol_%d" % x)
pr = enemy(PRIEST, 9200, 900, gz(9200, 900), 180, "DigPriest")
drone([(a, b, gz(a, b)) for a, b in ((7900, -1500), (9400, -900), (9700, 700), (8000, 800))], pr, "DigDrone", True, 330)
box(unreal.AegisAlarmZone, 8700, 0, 500, (7000, 6200, 2200), "AlarmZone")
SP = lambda pts: [(x, y, gz(x, y)) for x, y in pts]
arena(DA_DIG, (6900, 0, 300), (500, 4200, 1400), SP([(9000, -900), (9100, 1500), (8700, 200), (10100, 900), (10000, -1300)]), "Dig")
arena(DA_GATE, (11900, 0, 300), (450, 4200, 1400), SP([(13900, 1500), (13900, -1500), (14900, 300), (14900, -300), (13500, 0), (14200, -2500)]), "Gate")
checkpoint(5400, -2000, gz(5400, -2000), 2); checkpoint(5200, 1100, gz(5200, 1100), 2)
story(4600, 0, 500, (700, 5600, 1400), [
    ("Valkyrie", "Uzun menzil bölgesi. İskelelerde plazma havanları tespit edildi.", 0.6, 3.5),
    ("Emre", "Kodiak tam buranın silahı abi. Yaklaşmadan indir şunları!", 0.4, 3.5)], "KodiakLesson")
sound("Ch3/SFX_Drill_Loop", 9600, -3950, 400, "Rig", 1.2, 900, 6500)

# =============================================================================== Z2 · hall, catacombs (Shadow), sand pool (Storm)
set_zone("Z2_Temple", "Z2")
for n in ("Hall", "Catacombs", "Pool", "Ante", "Seal", "Server", "Records"): put("Temple_" + n, label="Room_" + n, sub="Rooms")
for x in (16500, 17500):
    for y in (-950, -350, 350, 950):
        if (x, abs(y)) != (17500, 350): put("Temple_Pillar_900", x, y, 0, 0, 1.0, "Hall")
put("Temple_ColumnFallen", 17450, 60, 0, 70, 1.0, "Hall"); put("Temple_PillarBroken", 17500, 350, 0, 0, 1.0, "Hall")
for x, y in ((16250, -1200), (16300, 1250), (17800, 200), (17850, -500)): put("Temple_Rubble", x, y, 0, rnd.uniform(0, 360), 1.2, "Hall", nav=False)
shaft(16925, 0, 1560, 0, 260, "HallShaft", 1500)


def fill(x, y, z, cd, r, color=(1.0, 0.60, 0.32), vol=0.5):
    """Bounce light of a room: soft, no shadow, no highlight."""
    a = light(x, y, z, color, cd, r, "Fill_%d_%d" % (x, y), vol, source=120.0); a.get_component_by_class(unreal.PointLightComponent).set_specular_scale(0.0)


FIRE = L(DATA + "Environment/DA_Fire_Barrel")


def brazier(x, y, z=0.0):
    put("Temple_Brazier", x, y, z, rnd.uniform(0, 90), 1.0, "Fire"); f = spawn(unreal.AegisFireFX, x, y, z + 92, 0, "BrazierFire", "Lights"); f.set_editor_property("data", FIRE); f.set_editor_property("scale", 0.55); f.set_editor_property("smoke", False)


for x, y in ((17850, 780), (17850, -780), (16250, 700), (16250, -700)): brazier(x, y)
for x in (16500, 17500):
    for y in (-900, 0, 900): fill(x, y, 520, 55, 1900)
for x, y in ((18600, 1500), (19500, 1680), (20600, 1650), (18600, 2600), (18750, 3350), (19950, 3400), (21150, 3250), (20950, 2550), (21600, 1680), (22550, 1300), (22550, 2200), (22550, 2850)): fill(x, y, 260, 9, 1100, (1.0, 0.45, 0.20), 0.3)
checkpoint(16300, 0, 0, 3)
stash(16200, -1250, 5, RES.NANO_ALLOY, 1, ROUTE.EXPLORATION, "Hall")
light(18050, 1025, 260, CYAN, 22, 900, "Shadow_Catacombs", 1.5)
story(16700, 0, 200, (500, 1300, 400), [
    ("Emre", "Vay anasını... Adamlar tapınağın içine sunucu gömmüş.", 1.0, 3.5),
    ("Emre", "Yol ikiye ayrılıyor abi. Kuzeyde mezarlar, sessiz. Güneyden matkap sesi geliyor.", 0.6, 4.5)], "Hall")
# --- catacombs. Torches light it: every one that is shot out makes its part darker (AAegisTorch).
VOL = {}
for k, (x, y, ex, ey) in dict(A=(19200, 1450, 950, 800), B=(20600, 1650, 550, 800), C=(19450, 3350, 1200, 400), D=(21600, 3000, 1150, 750), E=(22300, 1800, 850, 850)).items():
    v = box(unreal.AegisLightVolume, x, y, 200, (ex, ey, 300), "LightVolume_" + k); v.set_editor_property("light_level", 0.55); VOL[k] = v


def torch(k, x, y, yaw, z=175.0):
    t = spawn(unreal.AegisTorch, x, y, z, yaw, "Torch_%d_%d" % (x, y), "Fire"); t.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(L(D + "SM_Temple_TorchHolder"))
    for a, b in dict(fire_data=FIRE, volume=VOL[k], out_sound=L(SFX + "Ch3/SFX_Torch_Out")).items(): t.set_editor_property(a, b)


for k, x, y, yaw in (("A", 18300, 1400, 0), ("A", 18300, 1900, 0), ("A", 18900, 1300, 180), ("A", 19500, 1850, -90), ("B", 20100, 1200, 0), ("B", 20100, 2050, 0), ("B", 21100, 1250, 180), ("B", 20600, 2300, -90), ("C", 18300, 3350, 0), ("C", 18800, 3700, -90),
                     ("C", 19950, 3250, 90), ("D", 20600, 3000, 0), ("D", 21150, 3700, -90), ("D", 21150, 2800, 90), ("D", 22200, 3400, -90), ("E", 22100, 2250, 0), ("E", 23000, 1900, 180), ("E", 22550, 1000, 90)): torch(k, x, y, yaw)
for x, y, yaw, op in ((18480, 1500, 90, 0), (18750, 2000, 0, 1), (20350, 1150, 0, 0), (20850, 1150, 0, 0), (20350, 2080, 0, 1), (20850, 1950, 90, 0), (18600, 3450, 0, 0), (19050, 3180, 90, 1), (20880, 3470, 0, 0), (21350, 3480, 0, 0), (21350, 3000, 0, 1), (22350, 1250, 90, 0), (22350, 2300, 90, 0), (22780, 1550, 90, 1), (22780, 2350, 90, 0)):
    put("Temple_SarcophagusOpen" if op else "Temple_Sarcophagus", x, y, 0, yaw, 1.0, "Tombs")
for k in range(26):
    x, y = rnd.choice(((18330, 900), (18850, 2150), (20150, 950), (21050, 2250), (20650, 3650), (21650, 2850), (22150, 1050), (22950, 2550), (18350, 3050), (19250, 3650))); put("Temple_Urn", x + rnd.uniform(-10, 55) * (1 if x % 1000 < 500 else -1), y + rnd.uniform(-60, 60), 0, 0, rnd.uniform(0.7, 1.25), "Tombs", nav=False)
for x, y in ((19600, 1550), (18550, 2600), (20950, 2500), (21500, 1780)): put("Temple_Rubble", x, y, 0, rnd.uniform(0, 360), 0.7, "Tombs", nav=False)
g = enemy(HUNTER, 18600, 1200, 0, -90, "TombGuard"); patrol([(18620, 850, 0), (18620, 1750, 0)], g, False, "Tomb_A")
g = enemy(HUNTER, 20600, 1500, 0, 90, "TombGuard"); patrol([(20600, 1350, 0), (20600, 1900, 0), (20150, 1680, 0)], g, False, "Tomb_B")
g = enemy(HUNTER, 19800, 3400, 0, 180, "TombGuard"); patrol([(18750, 3350, 0), (20500, 3400, 0)], g, False, "Tomb_C")
pr1 = enemy(PRIEST, 21100, 3250, 0, 180, "TombPriest"); pr2 = enemy(PRIEST, 22550, 1900, 0, 90, "TombPriest")
g = enemy(HUNTER, 22550, 1300, 0, -90, "TombGuard"); patrol([(22550, 1150, 0), (22550, 2450, 0)], g, False, "Tomb_E")
drone([(19000, 1680, 0), (20500, 1680, 0), (21900, 1680, 0)], pr2, "TombDrone_A", False, 225); drone([(20800, 3050, 0), (21500, 3100, 0), (21500, 3500, 0), (20800, 3400, 0)], pr1, "TombDrone_B", True, 260)
box(unreal.AegisAlarmZone, 20700, 2200, 250, (2450, 1600, 400), "Tombs_AlarmZone")
stash(18400, 3620, 5, RES.BIO_POLYMER, 2, ROUTE.SHADOW, "Tombs_A"); stash(22900, 1100, 5, RES.NANO_ALLOY, 1, ROUTE.SHADOW, "Tombs_B")
# --- sand pool
sand = spawn(unreal.AegisQuicksand, 20650, -2250, 0, 0, "SandPool"); sand.sand.set_static_mesh(L(D + "SM_Sand_Pool")); sand.drill.set_static_mesh(L(D + "SM_Pool_Drill")); sand.drill.set_relative_location(V(0, 0, -330), False, False); sand.set_editor_property("data", TEMPLE); sand.set_editor_property("nav_avoid_radius", 620.0)
put("Pool_Floor", 20650, -2250, 0, label="PoolFloor", sub="Pool")
for x, y, yaw in ((19750, -1420, 12), (21500, -1500, -20), (19800, -3080, -8), (21450, -3050, 24)): put("Temple_ColumnFallen", x, y, -8, yaw, 1.0, "Pool")
for x in (18600, 19150, 22150, 22700):
    for y in (-3300, -1200): put("Temple_Pillar_1300", x, y, 0, 0, (1, 1, 1.16), "Pool")
for x, y in ((18900, -2700), (19150, -1900), (22200, -1900), (22350, -2700)): put("Temple_PillarBroken", x, y, 0, rnd.uniform(0, 360), 1.0, "Pool")
for x, y, yaw in ((18850, -2100, 90), (22500, -2250, 90), (22150, -3050, 60)): put("Dig_Barrier", x, y, 0, yaw, 1.15, "Pool")
shaft(20650, -2250, 2150, 0, 620, "PoolShaft", 3600, lean=(0.16, 0.08), beams=5)
for x, y in ((18400, -3550), (18400, -950), (22800, -3550), (22800, -1700)): brazier(x, y)
for x in (18850, 19900, 21400, 22400):
    for y in (-3000, -1500): fill(x, y, 700, 90, 2600)
arena(DA_POOL, (19250, -2250, 200), (150, 1400, 400), [(22400, -1400, 0), (22500, -3200, 0), (22700, -2300, 0), (18500, -3400, 0), (22000, -2700, 0)], "Pool")
stash(18450, -3300, 5, RES.NANO_ALLOY, 1, ROUTE.STORM, "Pool")
story(18900, -2250, 200, (350, 1400, 400), [
    ("Emre", "Kum matkaba akıyor! Kapılırsan zıpla abi, yürüyerek çıkamazsın!", 0.6, 3.5),
    ("Valkyrie", "Rezonans kalkanı dışarıdan delinmiyor. İçine girin.", 3.0, 3.5)], "PoolHint")

# =============================================================================== Z3 · ante room and seal hall
set_zone("Z3_SealHall", "Z3")
checkpoint(23500, 0, 0, 4)
for y in (-1250, -650, 650, 1250): put("Temple_Pillar_600", 23500, y, 0, 0, (1, 1, 1.17), "Seal")
for y in (-1450, 1450): brazier(23800, y)
stash(23300, 1480, 5, RES.NANO_ALLOY, 1, ROUTE.EXPLORATION, "Ante")
for x in (24500, 25300, 26100, 26800):
    for y in (-1330, 1330):
        if not (x == 26100 and y > 0): put("Temple_Pillar_1300", x, y, 0, 0, 1.0, "Seal")
# The way of the light (GDD 21.11): 1 mirror -> eye A wakes mirror 2 -> eye B wakes mirror 3 -> the seal. Two obelisks stand in the short cuts.
MIR = [(25200, -900, 0.0, 0), (25200, 600, 225.0, 330), (26400, 600, 120.0, 330)]
mirrors, eyes = [], []
for i, (x, y, yaw, sunk) in enumerate(MIR):
    m = spawn(unreal.AegisSunMirror, x, y, 0, 0, "SunMirror_%d" % (i + 1)); m.base.set_static_mesh(L(D + "SM_Temple_MirrorBase")); m.disc.set_static_mesh(L(D + "SM_Temple_MirrorDisc")); mirrors.append(m)
    for k, v in dict(data=TEMPLE, start_yaw=yaw, sunk=float(sunk)).items(): m.set_editor_property(k, v)
for i, (x, y, yaw) in enumerate(((24800, 1462, -90), (25720, -1462, 90))):
    e = spawn(unreal.AegisSunEye, x, y, 175, yaw, "SunEye_%s" % "AB"[i]); e.mesh.set_static_mesh(L(D + "SM_Temple_Eye")); e.iris.set_static_mesh(L(D + "SM_Temple_EyeIris")); eyes.append(e)
    for k, v in dict(data=TEMPLE, wakes=mirrors[i + 1]).items(): e.set_editor_property(k, v)
for x, y in ((25950, -520), (26250, 250)): put("Temple_Pillar_600", x, y, 0, 45, (1, 1, 0.8), "Seal")
doors = [put("Temple_Seal_" + s, 27060, 0, 0, 0, 1.0, "Seal", nav=False, label="Seal" + s) for s in ("L", "R")]
for d in doors: d.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
pz = spawn(unreal.AegisSunPuzzle, 27000, 0, 175, 180, "SunPuzzle")
for k, v in dict(data=TEMPLE, mirrors=mirrors, eyes=eyes, sun_hole=V(25420, -160, 1980), doors=doors, door_moves=[V(0, -345, 0), V(0, 345, 0)]).items(): pz.set_editor_property(k, v)
shaft(25500, 0, 1960, 0, 240, "SealShaft", 1500, lean=(-0.12, -0.06), beams=2)
for x, y in ((24150, -1250), (24150, 1250), (26850, -1000), (26850, 1000)): brazier(x, y)
for y in (-900, 0, 900): fill(23500, y, 420, 40, 1500)
for x in (24600, 25500, 26400):
    for y in (-800, 800): fill(x, y, 620, 70, 2200)
fill(25850, 1900, 300, 14, 700, (0.35, 0.6, 1.0))
for x, y, yaw in ((24500, 500, 0), (24500, -500, 0), (26600, -1150, 90)): put("Temple_Sarcophagus", x, y, 0, yaw, 1.0, "Seal")
stash(24200, -900, 5, RES.BIO_POLYMER, 2, ROUTE.EXPLORATION, "Seal_A"); stash(26700, 1300, 5, RES.NANO_ALLOY, 2, ROUTE.EXPLORATION, "Seal_B")
put("/Game/Aegis/Environment/Shared/SM_Shared_HackTerminal", 24250, -1300, 0, 35, 1.1, "Seal", label="NoteTerminal")
story(24330, -1150, 100, (170, 170, 200), [
    ("Arkeolog", "[Not] Aynalar bozulmamış. Dört bin yıl önce güneşi bu kapıya taşımışlar. Kapı ışığı tanıyor.", 0.2, 5.5),
    ("Arkeolog", "[Not] Helios bugün işime son verdi. \"Kazı bitti\" dediler. Oysa daha kapıyı bile açmadık.", 0.3, 5.5)], "Intel_Archaeologist")
rec = spawn(unreal.AegisHoloRecord, 25850, 1990, 4, -90, "HoloRecord_L7")
for k, v in dict(mesh_a=L("/Game/Aegis/Characters/Story/Lantern/SK_Lantern"), mesh_b=L(E + "TechnoPriest/SK_Ch3_TechnoPriest"), scale_a=1.82, scale_b=1.78, material=L(D + "MI_Hologram_Broken"), sound=L(SFX + "Ch3/SFX_Holo_Record"), label="GÖZLEM 14").items(): rec.set_editor_property(k, v)
stash(26120, 1800, 5, RES.BIO_POLYMER, 1, ROUTE.EXPLORATION, "Niche")
story(24600, 0, 200, (300, 1300, 400), [("Emre", "Kapı kapalı. Kol yok, tuş yok... Duvarlarda gözler var. Şu ayna ne iş abi?", 1.0, 3.5)], "SealHint")

# =============================================================================== Z4 · server temple (3 minutes, 3 entrances)
set_zone("Z4_ServerTemple", "Z4")
checkpoint(27500, 0, 0, 5)
tower = spawn(unreal.AegisServerTower, 30200, 0, 48, 0, "ServerTower"); tower.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(L(D + "SM_Temple_ServerCore"))
term = spawn(unreal.AegisHackTerminal, 29350, 0, 0, 0, "ServerTerminal"); term.set_editor_property("hack_seconds", 4.0)
tl = [light(30200 + 620 * math.cos(a), 620 * math.sin(a), 900, COLD, 90, 2600, "Tower_%d" % i, 1.4) for i, a in enumerate((0.8, 2.36, 3.93, 5.5))]
out = blast_door(33250, 0, 520, 420, "RecordsDoor", False); wing = []
siege = arena(DA_SIEGE, (28900, 0, -1500), (50, 50, 50), [(30200, 3850, 0), (30050, 3500, 0), (30200, -3850, 0), (30350, -3500, 0), (26650, 2300, 0), (26950, 2450, 0), (32900, 2300, 0), (32900, -2300, 0)], "Siege", [out])
sd = spawn(unreal.AegisServerDefense, 30200, 0, 60, 0, "ServerDefense")
for k, v in dict(data=TEMPLE, terminal=term, tower=tower, arena=siege, elite_point=V(31700, 900, 10), tower_lights=tl).items(): sd.set_editor_property(k, v)
shaft(30200, 0, 2250, 50, 300, "ServerShaft", 2600, beams=3)
for x in (27700, 29000, 31400, 32700):
    for y in (-1500, 1500): light(x, y, 1250, COLD, 60, 2400, "Hall_%d_%d" % (x, y), 1.2)
for y, s in ((3300, 1), (-3300, -1)): light(30200, y, 330, REDL, 40, 1500, "Entry_%d" % y, 2.0)
for x in (27900, 30200, 32500):
    for y in (-2500, 0, 2500): fill(x, y, 800, 70, 2800, (0.80, 0.80, 0.86))
light(26900, 2300, 330, REDL, 40, 1300, "Entry_West", 2.0)
for x in (28500, 29400, 31000, 31900):
    for y in (-2880, 2880): put("Temple_Rack", x, y, 500, 90 if y < 0 else -90, 1.0, "Server")
for x, y, yaw in ((28300, -900, 0), (28300, 900, 0), (31900, -1000, 180), (31900, 1000, 180), (29500, -1500, 90), (30900, 1500, 90)): put("Dig_Barrier", x, y, 0, yaw + 90, 1.2, "Server")
for x, y, k in ((28000, -1750, 3), (28000, 1750, 3), (31300, -1750, 3), (31300, 1750, 3), (29300, -1950, 2), (29300, 1950, 2)):   # rows of racks: cover and lanes
    for i in range(k): put("Temple_Rack", x + i * 122, y, 0, -90 if y > 0 else 90, 1.0, "Server")
for x, y in ((28000, -700), (28000, 700), (32400, -700), (32400, 700), (30200, -2050), (30200, 2050)):                  # cold floodlight cones out of the roof beams
    light(x, y, 1480, COLD, 420, 2600, "Cone_%d_%d" % (x, y), 4.0, True, 24, -90, 0, 30)
for x, y in ((27400, -2900), (27400, 2900), (33000, -2900), (33000, 2900)): light(x, y, 260, REDL, 24, 1300, "Corner_%d_%d" % (x, y), 1.5)
for x, y in ((28700, -1900), (31700, 1900), (28700, 1900), (31700, -1900)): put("Temple_PillarBroken", x, y, 0, rnd.uniform(0, 360), 1.0, "Server")
story(27900, 0, 200, (300, 1400, 400), [
    ("Emre", "İşte ana sunucu. Verileri çekmem üç dakika sürer abi. Üç giriş var, hepsinden gelecekler.", 0.6, 4.5),
    ("Emre", "Kuleyi vururlarsa çekim durur. Uzak tut şunları!", 0.3, 3.5)], "SiegeBrief")
sound("Ch3/SFX_Server_Hum_Loop", 30200, 0, 400, "Server", 0.9, 700, 3200)

# =============================================================================== Z5 · the records: what they really did
for x, y in ((28300, -2350), (28300, 2350), (32000, -2350), (32000, 2350)): supply(x, y, 0, LOOT.AMMO_UNIVERSAL, 45.0, "Server_%d_%d" % (x, y), 5000.0)
set_zone("Z5_Records", "Z5")
checkpoint(33700, 0, 0, 6)
put("Holo_Table", 34250, 0, 0, 0, 1.0, "Records")
hm = spawn(unreal.AegisHoloMap, 34250, 0, 175, 0, "NeuralMap"); hm.map.set_static_mesh(L(D + "SM_Neural_Map")); hm.set_editor_property("after", sd)
for x in (33650, 34050, 34450, 34850):
    for y in (-810, 810): put("Temple_Rack", x, y, 0, 90 if y < 0 else -90, 1.0, "Records")
for x in (33700, 34900): light(x, 0, 430, COLD, 60, 1700, "Records_%d" % x)
put("/Game/Aegis/Environment/Shared/SM_Shared_HackTerminal", 35050, -640, 0, 150, 1.1, "Records", label="SideTerminal")
story(34300, 100, 100, (450, 700, 250), [
    ("Emre", "Abi... zihnini kopyalamışlar. Tamamını. Şifreleri değil, onu.", 1.2, 4.5),
    ("Emre", "Son aşama 'nöral montaj' diye bir şey... Okyanusun ortasında yüzen bir laboratuvara götürüyorlar.", 0.6, 5.5)], "Records")
story(35000, -560, 100, (190, 190, 200), [
    ("Terminal", "ÇIKARIM YÖNTEMİ: —  //  OTURUM: KULLANICI TARAFINDAN AÇILDI", 0.3, 4.5),
    ("Terminal", "TELEMETRİ AKIŞI: VALKYRIE-MK9  //  AKTİF", 0.0, 2.5)], "Terminal_Side")

for x, y, loot in ((33800, -520, LOOT.AMMO_UNIVERSAL), (33800, 520, LOOT.AMMO_UNIVERSAL), (34600, 560, LOOT.AMMO_UNIVERSAL), (34500, -300, LOOT.BIO_GEL_LARGE)): supply(x, y, 0, loot, 0.0, "Records_%d_%d" % (x, y), 1800.0)

# =============================================================================== Z6 · the pit at the cliff (KOLOS), vault
set_zone("Z6_DrillPit", "Z6"); CX = 40300.0
checkpoint(35450, 0, 0, 7, boss=True)
put("Pit_Crater", CX, 0, 0, label="Crater"); put("Pit_Floor", CX, 0, 0, label="Floor"); put("Pit_Edge", CX, 0, 0, label="Edge", nav=False); put("Pit_Chasm", CX, 0, 0, label="Chasm", nav=False)
sc = []
for a in (60, 135, 225, 300):
    x, y = CX + 3000 * math.cos(math.radians(a)), 3000 * math.sin(math.radians(a)); s = spawn(unreal.AegisPitScaffold, x, y, 0, a, "Scaffold_%d" % a)
    for c in s.storeys: c.set_static_mesh(L(D + "SM_Pit_Storey"))
    s.wreck.set_static_mesh(L(D + "SM_Pit_Wreck")); sc.append(s)
boss = spawn(L("/Game/Aegis/Characters/Bosses/Kolos/BP_Boss_Kolos").generated_class(), CX + 3700, 0, 1600, 180, "Boss_Kolos")
entry, leave = blast_door(CX - 4560, 0, 960, 760, "PitDoor_West", True), blast_door(CX, 4560, 960, 760, "PitDoor_North", False); leave.set_actor_rotation(R(0, 90), False)
pit = spawn(unreal.AegisDrillPit, CX, 0, 0, 0, "BossPit")
for k, v in dict(boss=boss, entry_door=entry, exit_door=leave).items(): pit.set_editor_property(k, v)
for a in range(0, 360, 45):
    x, y = CX + 3420 * math.cos(math.radians(a + 22.5)), 3420 * math.sin(math.radians(a + 22.5))
    if x < CX + 1500: put("Dig_FloodMast", x, y, 0, a + 22.5 + 180, 1.0, "Pit", nav=False)
for a in (75, 110, 160, 200, 250, 285):
    x, y = CX + 2300 * math.cos(math.radians(a)), 2300 * math.sin(math.radians(a)); put("Dig_Barrier", x, y, 0, a + 90, 1.25, "Pit")
for a in (0, 90, 180, 270): light(CX + 2600 * math.cos(math.radians(a + 45)), 2600 * math.sin(math.radians(a + 45)), 1100, FLAME, 160, 3200, "Pit_%d" % a, 1.4)
for x, y, sz, yaw, r in ((2050, 3350, 1.5, 40, "A"), (1500, 3700, 1.1, 200, "B"), (2080, -3300, 1.4, 120, "A"), (1300, -3780, 1.2, 10, "B"), (-3300, 1500, .8, 70, "A"), (-3200, -1700, .9, 300, "B")): put("Canyon_Rock_" + r, CX + x, y, -60, yaw, sz, "Pit")
# The colossus drops what the player needs (GDD 21.9); this is only the reserve for an empty magazine.
for x, y, lt, s in ((-2400, 0, LOOT.AMMO_UNIVERSAL, 50.0), (0, -2900, LOOT.AMMO_UNIVERSAL, 50.0), (-700, 2700, LOOT.BIO_GEL_LARGE, 70.0)): supply(CX + x, y, 0, lt, s, "Pit_%d_%d" % (x, y))
for x, y, res in ((37300, -1300, RES.NANO_ALLOY), (CX - 1300, 3000, RES.BIO_POLYMER)): stash(x, y, 5, res, 1, ROUTE.STORM, "Pit_%d" % x)
# The vault room was modelled in the east; it stands in the north now: a quarter turn round the middle of the pit.
N = lambda x, y: (CX - y, x - CX)
put("Temple_Vault", CX, -CX, 0, 90, label="Room_Vault", sub="Rooms")
crate = spawn(unreal.AegisVault, *N(46200, 0), 0, 0, "PrototypeVault"); crate.crate.set_static_mesh(L(D + "SM_Vault_Crate")); crate.lid.set_static_mesh(L(D + "SM_Vault_Lid"))
vek = pickup(*N(46200, 0), 130, "Vektor", unreal.AegisWeaponPickupMode.LOCKED, "Vektor", "Emre", "Bu tüfek mi, bilim kurgu mu abi?! Dikkat et, çekiyor bu şey!")
for k, v in dict(pit=pit, pickup=vek, emre_line="Dur abi, kilit bende. Helios prototipi bu... Üstünde etiketi bile duruyor.", lock_sound=L(SFX + "Ch3/SFX_Vault_Lock"), open_sound=L(SFX + "Ch3/SFX_Vault_Open")).items(): crate.set_editor_property(k, v)
put("/Game/Aegis/Environment/Shared/SM_Shared_HeliosSign", *N(46960, 0), 260, 270, 2.2, "Vault", False)
for y in (-800, 800):
    for x in (45600, 46800): put("Temple_Rack", *N(x, y), 0, (90 if y < 0 else -90) + 90, 1.0, "Vault")
light(*N(46200, 0), 480, COLD, 90, 1700, "Vault", 1.6); light(*N(46200, 0), 560, COLD, 260, 1200, "VaultCone", 4.0, True, 26)
fill(35350, 0, 480, 50, 1500); fill(*N(44650, 0), 480, 50, 1500); light(*N(45400, 0), 420, GOLD, 30, 1200, "VaultIn")
for b_ in [a for a in eas.get_all_level_actors() if isinstance(a, unreal.AegisBoatScene)]: b_.set_editor_property("after", vek)

# =============================================================================== Z7 · the boat at night
set_zone("Z7_NightBoat", "Z7")
ex = spawn(unreal.AegisChapterExit, 46900, 0, -1500, 0, "ChapterExit"); ex.trigger.set_box_extent(V(10, 10, 10)); ex.set_editor_property("locked", True)

# =============================================================================== sun, sky, dust
set_zone("Z_World", "W0")
sun = eas.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 6000), R(-47, 38)); sc_ = sun.get_component_by_class(unreal.DirectionalLightComponent)
for k, v in dict(mobility=unreal.ComponentMobility.MOVABLE, atmosphere_sun_light=True, forward_shading_priority=1, light_source_angle=0.9, dynamic_shadow_distance_movable_light=16000.0, volumetric_scattering_intensity=1.6).items(): sc_.set_editor_property(k, v)
sc_.set_light_color(LC(1.0, 0.83, 0.60, 1)); sc_.set_intensity(7.5); tag(sun, "Sun", "Lights")
sky = eas.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 4000)); k_ = sky.get_component_by_class(unreal.SkyLightComponent); k_.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); k_.set_editor_property("real_time_capture", True); k_.set_editor_property("intensity", 1.2); k_.set_editor_property("lower_hemisphere_is_black", False); k_.set_editor_property("lower_hemisphere_color", LC(0.44, 0.285, 0.16, 1)); tag(sky, "SkyLight", "Lights")
atm = eas.spawn_actor_from_class(unreal.SkyAtmosphere, V(0, 0, 0)); ac = atm.get_component_by_class(unreal.SkyAtmosphereComponent); ac.set_editor_property("mie_scattering_scale", 0.012); ac.set_editor_property("mie_anisotropy", 0.76); tag(atm, "SkyAtmosphere", "Lights")
fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, 0)); fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
for k, v in dict(fog_density=0.018, fog_height_falloff=0.10, fog_inscattering_luminance=LC(0.30, 0.17, 0.085, 1), fog_max_opacity=0.92, start_distance=600.0, enable_volumetric_fog=True, volumetric_fog_scattering_distribution=0.55, volumetric_fog_extinction_scale=1.0, volumetric_fog_distance=7000.0).items(): fc.set_editor_property(k, v)
tag(fog, "HeightFog", "Lights")
ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0)); ppv.set_editor_property("unbound", True); s = ppv.get_editor_property("settings")
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=10.0, bloom_intensity=0.9, white_temp=6100.0, color_contrast=unreal.Vector4(1.06, 1.06, 1.06, 1.0), color_saturation=unreal.Vector4(1.06, 1.03, 1.0, 1.0), vignette_intensity=0.45).items():
    s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
ppv.set_editor_property("settings", s); tag(ppv, "PostProcess", "Lights")
storm = spawn(unreal.AegisSandstorm, 8600, 0, 1200, 0, "Sandstorm"); storm.area.set_box_extent(V(7100, 6200, 2600))
for k, v in dict(data=TEMPLE, fog=fog, sun=sun).items(): storm.set_editor_property(k, v)
air = spawn(unreal.AegisAirActor, 0, 0, 1500, 0, "DesertAir"); air.air.set_editor_property("tuning", L(DATA + "DA_Air_Ch3"))
set_zone("Z7_NightBoat", "Z7")
boat = spawn(unreal.AegisBoatScene, -250000, 0, 0, 0, "BoatScene", "Story")
for k, v in dict(data=L(DATA + "Story/DA_BoatScene_Ch3"), after=vek, chapter_exit=ex, sun=sun, fog=fog, sky=sky, storm=storm).items(): boat.set_editor_property(k, v)
set_zone("Z_World", "W0")
world.get_world_settings().set_editor_property("kill_z", -2500.0)
for i, (x, y, z, sx, sy, sz) in enumerate([(-1500, -400, 1400, 6200, 7000, 1400), (8600, 0, 700, 15400, 12600, 2600), (20300, 0, 300, 9000, 7700, 1400), (30200, 0, 500, 13400, 8400, 1500), (CX - 1100, 0, 500, 8200, 9200, 1700), (CX, 5600, 200, 2000, 2400, 600)]):
    nav = eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, V(x, y, z)); nav.set_actor_scale3d(V(sx / 200, sy / 200, sz / 200)); tag(nav, "NavMeshBounds_%d" % i, "Gameplay")
for rn in [a for a in eas.get_all_level_actors() if isinstance(a, unreal.RecastNavMesh)]: rn.set_editor_property("runtime_generation", unreal.RuntimeGenerationType.DYNAMIC)
les.save_current_level(); print("BUILT:", LEVEL, count)
