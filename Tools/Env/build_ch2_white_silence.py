# GDD §7.2 Chapter 2 "White Silence" · Builds /Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence (grey box).
# Emrecan 17.12.2026. Same approach as build_ch1_rusty_rain.py: port kit pieces, every actor tagged "Ch2", re-runnable
# (removes only its own actors). The art pass (Frostscape, Megascans, Tripo props) comes on top in a separate script.
# The facility is dug into a glacier, so the chapter goes DOWN. x = east, y = north, z = up. GDD tempo table:
#   T1 Cargo plane (surface, z 0)        0:00-1:00  safe room: bench, start kit, Emre, chapter start
#   Z1 Elevator shaft (z 0 -> -2400)     1:00-2:30  ledges down a 40 m wide shaft, ambush on the elevator floor
#   Z2 Cooling tunnels (z -2400)         2:30-6:30  Storm: main cooling hall; Shadow: vent catwalk (+600) with sniper nests;
#                                                    Emre hack point #1 at the far door
#   Z3 Cryo pod hall (z -2400)           6:30-10:30 arena, 3 waves (Cryo Juggernaut last), pod rows = slide lanes,
#                                                    8 nitrogen tanks, catwalk ring at +600
#   Z4 Turbine gallery (z -2400)         10:30-12:00 platforms over a 8 m pit (fall = lower floor + stairs back up),
#                                                    turbine blades, 2 stashes behind ice walls
#   Z5 High-security pod (z -2400)       12:00-13:30 Kerem's empty pod, terminal (L4 line), lights go red
#   Z6 Pod courtyard (z -2400)           13:30-17:00 boss Warden Frost: laser line splits the yard, 3 hack terminals,
#                                                    heat vents on the edges
#   Z7 Control room                      17:00-18:00 chapter exit (Emre reads the flight logs)
# Movement numbers (PIE 10.12.2026): double jump ~216 cm, mantle up to 260 cm above the feet, dash 750 cm.
# Not built here (need code, see docs/art/CH2_CH3_ART_PLAN.md): moving elevator, freezing nitrogen tanks, laser grid
# switched by terminals, rotating turbine blades. They are placeholders (markers + static meshes) so the layout,
# fights and timing can be played now.
import unreal

LEVEL = "/Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence"
MESH = "/Game/Aegis/Environment/Port/Meshes/SM_Port_"
MAT = "/Game/Aegis/Environment/Port/Materials/MI_Port_"
ARCTIC = "/Game/Aegis/Environment/Arctic/"
E2 = "/Game/Aegis/Characters/Enemies/Ch2_Arctic/"
DATA = "/Game/Aegis/Data/"
TAG = "Ch2"

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

BREAKER = EAL.load_blueprint_class(E2 + "IceBreaker/BP_Enemy_IceBreaker")          # Rusher
MEDIC = EAL.load_blueprint_class(E2 + "ThermalMedic/BP_Enemy_ThermalMedic")         # Support
SNIPER = EAL.load_blueprint_class(E2 + "RailSniper/BP_Enemy_RailSniper")            # Glass Cannon
JUGGER = EAL.load_blueprint_class(E2 + "CryoJuggernaut/BP_Enemy_CryoJuggernaut")    # Elite
POINTS = {JUGGER: 8, MEDIC: 3, SNIPER: 3}                                           # Rusher 2 (GDD §5.2)


def arena_data(name, waves, max_alive=10):
    path = DATA + name
    da = unreal.load_asset(path)
    if not da:
        da = EAL.duplicate_asset(DATA + "DA_Arena_Test", path)
        print("CREATED:", path)
    ws = []
    for enemies, group in waves:
        pts = sum(POINTS.get(e, 2) for e in enemies)
        ws.append(unreal.AegisArenaWave(budget=pts, group_points=group, refill_below_points=4, enemies=enemies))
    da.set_editor_property("waves", ws)
    da.set_editor_property("max_alive_enemies", max_alive)
    EAL.save_loaded_asset(da, False)
    return da


B, M, S, J = BREAKER, MEDIC, SNIPER, JUGGER
DA_SHAFT = arena_data("DA_Arena_Ch2_ShaftAmbush", [([B, B, B, S], 9)])                                   # Breacher lesson
DA_TUNNEL = arena_data("DA_Arena_Ch2_CoolingHall", [([M, B, B, B, B], 9), ([S, B, B, B], 9)])            # first medic
DA_HACK1 = arena_data("DA_Arena_Ch2_HackDoor", [([B, B, B, S], 8)], max_alive=6)                         # hold 30 s
DA_PODS = arena_data("DA_Arena_Ch2_PodHall", [([B, B, B, B, S, S], 10), ([M, B, B, B, S], 10),
                                              ([J, M, B, B], 16)], max_alive=10)                         # Juggernaut last
DA_FROST = arena_data("DA_Arena_Ch2_FrostGuards", [([B, B, S], 7), ([M, B, B], 7)], max_alive=4)        # phase 1 guards

# --- Level ---------------------------------------------------------------------------------------
if unreal.load_asset(LEVEL):
    les.load_level(LEVEL)
else:
    les.new_level(LEVEL)
    print("CREATED:", LEVEL)
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)

count = {"mesh": 0, "light": 0, "enemy": 0}
zone = {"folder": "T1_CargoPlane", "prefix": "T1"}


def set_zone(folder, prefix):
    zone["folder"], zone["prefix"] = folder, prefix


def tag(a, label, sub=""):
    a.tags = [TAG]
    a.set_actor_label(label)
    a.set_folder_path(zone["folder"] + ("/" + sub if sub else ""))
    return a


def mesh(name, x, y, z=0.0, yaw=0.0, mat=None, piece=None, scale=None, sub="Geo", path=None):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(path or MESH + name))
    if mat:
        c.set_material(0, unreal.load_asset(MAT + mat))
    if scale:
        a.set_actor_scale3d(unreal.Vector(*scale))
    count["mesh"] += 1
    return tag(a, "%s_%s_%03d" % (zone["prefix"], piece or name, count["mesh"]), sub)


def prop(asset, x, y, z=0.0, yaw=0.0, scale=1.0, piece=None, collide=True):
    """Tripo story prop (Environment/Arctic or Shared). Props with no collision do not touch navmesh or gameplay."""
    a = mesh(None, x, y, z, yaw, None, piece or asset, (scale, scale, scale), "Props", path=asset if asset.startswith("/") else ARCTIC + asset)
    if not collide:
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        a.static_mesh_component.set_editor_property("can_ever_affect_navigation", False)
    return a


def floor_rect(x0, x1, y0, y1, z=0.0, mat="Concrete", piece="Floor"):
    x = x0
    while x1 - x > 1:
        w = min(2000.0, x1 - x)
        y = y0
        while y1 - y > 1:
            d = min(2000.0, y1 - y)
            mesh("Floor_2000", x + w / 2, y + d / 2, z, 0, mat, piece, scale=(w / 2000, d / 2000, 1), sub="Floor")
            y += d
        x += w


def _segments(a0, a1, gaps):
    segs = [(a0, a1)]
    for g0, g1 in gaps:
        out = []
        for s0, s1 in segs:
            if g1 <= s0 or g0 >= s1:
                out.append((s0, s1))
                continue
            if g0 > s0:
                out.append((s0, g0))
            if g1 < s1:
                out.append((g1, s1))
        segs = out
    return segs


def wall_run(a0, a1, c, along_x, z=0.0, h=800.0, gaps=(), mat="Concrete", piece="Wall", sub="Walls"):
    unit, name, base_h = (2000.0, "Wall_2000", 600.0) if h >= 600 else (400.0, "Wall_400", 400.0)
    for s0, s1 in _segments(a0, a1, gaps):
        a = s0
        while s1 - a > 1:
            L = min(unit, s1 - a)
            sc = (L / unit, 1, h / base_h)
            if along_x:
                mesh(name, a + L / 2, c, z, 0, mat, piece, scale=sc, sub=sub)
            else:
                mesh(name, c, a + L / 2, z, 90, mat, piece, scale=sc, sub=sub)
            a += L


def wall_x(x0, x1, y, **kw):
    wall_run(x0, x1, y, True, **kw)


def wall_y(y0, y1, x, **kw):
    wall_run(y0, y1, x, False, **kw)


def room(x0, x1, y0, y1, z, h=800.0, doors_w=(), doors_e=(), doors_n=(), doors_s=(), ceiling=True, mat="Concrete"):
    """Closed room: floor at z, four walls with door gaps (ranges along the wall), optional ceiling."""
    floor_rect(x0, x1, y0, y1, z, mat)
    wall_y(y0, y1, x0 - 25, z=z, h=h, gaps=doors_w, mat=mat)
    wall_y(y0, y1, x1 + 25, z=z, h=h, gaps=doors_e, mat=mat)
    wall_x(x0, x1, y0 - 25, z=z, h=h, gaps=doors_s, mat=mat)
    wall_x(x0, x1, y1 + 25, z=z, h=h, gaps=doors_n, mat=mat)
    if ceiling:
        floor_rect(x0, x1, y0, y1, z + h + 20, mat, "Ceiling")


def light(x, y, z, color, intensity, radius, label, cls=unreal.PointLight):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(0, -90, 0))
    lc = a.get_component_by_class(unreal.LightComponent)
    lc.set_light_color(unreal.LinearColor(color[0], color[1], color[2], 1.0))
    lc.set_intensity(intensity)
    if hasattr(lc, "set_attenuation_radius"):
        lc.set_attenuation_radius(radius)
    count["light"] += 1
    return tag(a, "%s_%s" % (zone["prefix"], label), "Lights")


# Chapter palette (GDD §7.2 / ART_DIRECTION §4): cobalt inside, orange emergency lights as contrast, white outside.
COBALT, ORANGE, RED, WHITE, BLUE, GREEN = (0.25, 0.45, 1.0), (1.0, 0.4, 0.08), (1.0, 0.06, 0.08), (0.9, 0.95, 1.0), (0.15, 0.35, 1.0), (0.2, 1.0, 0.3)


def main_light(x, y, z, label):          # GDD §7.0: the main path carries the warm chapter colour (here emergency orange)
    return light(x, y, z, ORANGE, 220, 1900, "Main_" + label)


def shadow_light(x, y, z, label):        # GDD §7.0: Shadow route entrances = cold blue maintenance light
    return light(x, y, z, BLUE, 80, 900, "Shadow_" + label)


def fill_light(x, y, z, label, r=2600):  # cobalt room light
    return light(x, y, z, COBALT, 260, r, "Fill_" + label)


def reward_light(x, y, z, label):
    return light(x, y, z, GREEN, 40, 600, "Reward_" + label)


def enemy(cls, x, y, z=0.0, yaw=0.0, label="Guard"):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(x, y, z + 100), unreal.Rotator(0, 0, yaw))
    count["enemy"] += 1
    return tag(a, "%s_%s_%02d" % (zone["prefix"], label, count["enemy"]), "Enemies")


def patrol(guard, points, loop=True, label="Patrol"):
    x0, y0, z0 = points[0]
    r = eas.spawn_actor_from_class(unreal.AegisPatrolRoute, unreal.Vector(x0, y0, z0 + 50))
    sp = r.get_component_by_class(unreal.SplineComponent)
    sp.clear_spline_points(False)
    for (x, y, z) in points:
        sp.add_spline_point(unreal.Vector(x, y, z + 50), unreal.SplineCoordinateSpace.WORLD, False)
    sp.set_closed_loop(loop, False)
    sp.update_spline()
    r.set_editor_property("loop", loop)
    guard.set_editor_property("patrol_route", r)
    return tag(r, "%s_%s" % (zone["prefix"], label), "Gameplay")


def perch(x, y, z, yaw=0.0):
    a = eas.spawn_actor_from_class(unreal.AegisPerchPoint, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    return tag(a, "%s_Perch_%d_%d" % (zone["prefix"], x, y), "Gameplay")


def box_actor(cls, x, y, z, extent, label):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(x, y, z))
    a.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(*extent))
    return tag(a, "%s_%s" % (zone["prefix"], label), "Gameplay")


def marker(x, y, z, label):
    a = eas.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(x, y, z))
    return tag(a, "%s_%s" % (zone["prefix"], label), "Placeholders")


def arena(da, start_center, start_extent, spawns, label="Arena", entry=None, fallback=None):
    d = box_actor(unreal.AegisArenaDirector, *start_center, start_extent, label + "_Director")
    d.set_editor_property("arena_data", da)
    pts = []
    for i, (x, y, z) in enumerate(spawns):
        p = eas.spawn_actor_from_class(unreal.AegisArenaSpawnPoint, unreal.Vector(x, y, z + 10))
        pts.append(tag(p, "%s_%s_Spawn_%02d" % (zone["prefix"], label, i), "Gameplay"))
    d.set_editor_property("spawn_points", pts)
    if entry:
        marker(*entry, label + "_Entry")
    if fallback:
        marker(*fallback, label + "_Fallback")
    return d


def checkpoint(x, y, z, n, boss=False):
    a = eas.spawn_actor_from_class(unreal.AegisCheckpoint, unreal.Vector(x, y, z + 100))
    a.set_editor_property("checkpoint_id", "Ch2_CP%02d" % n)
    a.set_editor_property("chapter_start", n == 1)
    a.set_editor_property("boss_start", boss)
    return tag(a, "Ch2_Checkpoint_%02d" % n, "Gameplay")


def stash(x, y, z, resource, units, route, label):
    a = eas.spawn_actor_from_class(unreal.AegisStash, unreal.Vector(x, y, z))
    a.set_editor_property("resource", resource)
    a.set_editor_property("units", units)
    a.set_editor_property("route", route)
    return tag(a, "%s_Stash_%s" % (zone["prefix"], label), "Gameplay")


def hack_terminal(x, y, z, yaw, label, seconds=6.0):
    a = eas.spawn_actor_from_class(unreal.AegisHackTerminal, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    a.set_editor_property("hack_seconds", seconds)
    return tag(a, "%s_HackTerminal_%s" % (zone["prefix"], label), "Gameplay")


NANO, BIO = unreal.AegisResourceType.NANO_ALLOY, unreal.AegisResourceType.BIO_POLYMER
SHADOW, STORM, EXPLORE = unreal.AegisStashRoute.SHADOW, unreal.AegisStashRoute.STORM, unreal.AegisStashRoute.EXPLORATION
Z = -2400.0   # level of the underground floors

# ================================================================================================
# T1 · Cargo plane hold on the surface (x -6000..-3200, y -900..900). Ramp door opens east onto the shaft rim.
set_zone("T1_CargoPlane", "T1")
room(-6000, -3200, -900, 900, 0, h=500, doors_e=[(-500, 500)], mat="CorrugatedSteel")
for x in (-5600, -4800, -4000):
    for y in (-650, 650):
        mesh("Container20", x, y, 0, 0, "Container_Blue", "CargoCrate", scale=(0.6, 0.8, 0.8))
ps = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-5700, 0, 100), unreal.Rotator(0, 0, 0))
tag(ps, "T1_PlayerStart", "Gameplay")
checkpoint(-5300, 0, 0, 1)
bench = eas.spawn_actor_from_class(unreal.AegisWorkbench, unreal.Vector(-4500, 700, 0), unreal.Rotator(0, 0, 180))
tag(bench, "T1_Workbench_T1", "Gameplay")                                     # GDD §4.11 T1
stash(-4200, 700, 10, NANO, 2, EXPLORE, "StartKit")
emre = eas.spawn_actor_from_class(unreal.load_asset("/Game/Aegis/Characters/Companions/Emre/BP_Emre").generated_class(),
                                  unreal.Vector(-5300, -400, 120), unreal.Rotator(0, 0, 0))
tag(emre, "T1_Emre", "Gameplay")
marker(-5000, 0, 100, "Placeholder_EmreChat_FirstTalk")
fill_light(-4600, 0, 420, "Hold", 1600)
light(-3300, 0, 300, WHITE, 200, 2500, "RampDoor_Daylight")
# Outside: the snowfield the ramp opens on (white-out, GDD 20 m visibility). Frostscape goes here in the art pass.
floor_rect(-9000, -3000, -5000, 5000, -20, "Concrete", "SnowField")

# ================================================================================================
# Z1 · Elevator shaft: 40 x 40 m pit, rim at z 0, floor at -2400. Ledges spiral down the walls (each 400 lower,
# within the mantle / drop range). The "elevator" is the shaft floor; the ambush happens when the player lands.
set_zone("Z1_ElevatorShaft", "Z1")
floor_rect(-3000, -1800, -2000, 2000, 0, "Concrete", "Rim")                   # rim the plane ramp lands on
wall_y(-2000, 2000, 2025, z=Z + 1000, h=1400)                                # east wall above the tunnel mouth
wall_y(-2000, 2000, 2025, z=Z, h=1000, gaps=[(-1500, 1500)])                 # tunnel mouth (20 m wide)
wall_x(-1800, 2000, -2025, z=Z, h=2400)               # tops at 0: the shaft is a hole in the snow
wall_x(-1800, 2000, 2025, z=Z, h=2400)
wall_y(-2000, 2000, -1825, z=Z, h=2400)
floor_rect(-1800, 2000, -2000, 2000, Z, "DiamondPlate", "ElevatorFloor")
ledges = [(-1200, -1600), (0, -1600), (1200, -1600), (1600, -600), (1600, 600), (1200, 1600), (0, 1600)]
for i, (lx, ly) in enumerate(ledges):
    lz = -300 * (i + 1)                                                      # 3 m drops: no damage, mantle back up
    mesh("Platform_400", lx, ly, lz, 0, None, "Ledge", scale=(2, 1.5, 1))
    mesh("Pillar_600", lx, ly, Z, 0, None, "LedgeStrut", scale=(1, 1, max(0.1, (lz - Z - 20) / 600)))
mesh("Container40", 300, 0, Z, 0, "Container_Orange", "ElevatorCage", scale=(0.6, 1.6, 0.3))
marker(300, 0, Z + 200, "Placeholder_Elevator_RideDown_OpeningCinematic")
main_light(-1500, 0, 200, "RimLamp")
fill_light(0, 0, -800, "ShaftUpper", 3000)
main_light(1900, 0, Z + 500, "ShaftExit")
for i, (lx, ly) in enumerate(ledges):
    light(lx, ly, -300 * (i + 1) + 250, COBALT, 25, 700, "LedgeGlow_%d" % i)
perch(0, 1600, -2100, 180)
arena(DA_SHAFT, (300, 0, Z + 200), (1500, 1500, 300),
      [(-1400, 1500, Z), (1500, -1500, Z), (1500, 1500, Z), (0, 1600, -2100)], "ShaftAmbush",
      entry=(-1200, -1600, Z), fallback=(-1400, -1400, Z))
checkpoint(1700, 0, Z, 2)

# ================================================================================================
# Z2 · Cooling tunnels (x 2000..10000). Storm: the 20 m wide cooling hall (y -1500..1500, 10 m high) with frozen
# pipe racks as cover. Shadow: a vent catwalk along the north wall at +600 over the hall, behind the sniper nests.
# The far door (x 10000) is Emre's hack point #1 (30 s): Storm holds a wave, Shadow clears the patrols in that time.
set_zone("Z2_CoolingTunnels", "Z2")
floor_rect(2000, 10000, -1500, 1500, Z, "Concrete", "TunnelFloor")
wall_x(2000, 10000, -1525, z=Z, h=1000)
wall_x(2000, 10000, 1525, z=Z, h=1000)
floor_rect(2000, 10000, -1500, 1500, Z + 1000, "Concrete", "TunnelCeiling")
for x in range(3000, 9600, 1300):                                            # frozen pipe racks: cover rows
    mesh("PipeRack_400", x, -500 if (x // 1300) % 2 else 500, Z, 90, None, "PipeRack")
    mesh("Barrel", x + 300, 900, Z, 0, None, "CoolantDrum")
# Shadow catwalk (north wall, +600), reached by a vent ladder (stacked crates) near the entrance.
for x in range(2400, 9801, 400):
    mesh("Platform_400", x, 1300, Z + 600, 0, None, "VentCatwalk", scale=(1, 0.5, 1))
mesh("Container20", 2300, 1250, Z, 90, "Container_Green", "VentClimb", scale=(0.4, 0.8, 1.0))
mesh("Container20", 2700, 1250, Z + 250, 90, "Container_Green", "VentClimb", scale=(0.4, 0.8, 1.0))
shadow_light(2400, 1300, Z + 700, "VentEntrance")
for sx in (5200, 8000):                                                       # sniper nests on the catwalk
    mesh("Wall_400", sx, 1150, Z + 600, 0, "Concrete", "SniperNest", scale=(0.6, 0.5, 0.25))
    s = enemy(SNIPER, sx, 1300, Z + 600, -90, "RailSniper_Nest")
    perch(sx, 1300, Z + 600, -90)
marker(6000, 1300, Z + 620, "Placeholder_SteamValve_E_ShadowSmoke")
g1 = enemy(BREAKER, 4000, -900, Z, 0, "IceBreaker_Patrol")
patrol(g1, [(4000, -900, Z), (8500, -900, Z)])
g2 = enemy(BREAKER, 7500, 900, Z, 180, "IceBreaker_Patrol")
patrol(g2, [(7500, 700, Z), (3500, 700, Z)])
alarm = box_actor(unreal.AegisAlarmZone, 6000, 0, Z + 500, (4000, 1500, 600), "AlarmZone")
arena(DA_TUNNEL, (3200, 0, Z + 200), (600, 1400, 300),
      [(9500, -1200, Z), (9500, 1200, Z), (8800, 0, Z), (9600, 0, Z)], "CoolingHall",
      entry=(2300, 0, Z), fallback=(2600, -1200, Z))
hack_terminal(9800, -600, Z, 180, "Door1", 30.0)
arena(DA_HACK1, (9300, 0, Z + 200), (500, 1400, 300),
      [(5000, -1300, Z), (5000, 1300, Z), (4000, 0, Z)], "HackDoorHold", entry=(9000, 0, Z), fallback=(9600, 600, Z))
marker(10000, 0, Z + 200, "Placeholder_Door1_OpensOnHack")
for x in range(2800, 9900, 1800):
    fill_light(x, 0, Z + 850, "Tunnel_%d" % x, 1800)
main_light(9900, 0, Z + 600, "HackDoor")
stash(9400, 1300, Z + 610, NANO, 1, SHADOW, "Catwalk_End")
reward_light(9400, 1300, Z + 800, "Catwalk_End")

# ================================================================================================
# Z3 · Cryogenic pod hall (x 10000..18000, y -4000..4000, 14 m high). Pod rows north-south = slide lanes. 8 nitrogen
# tanks placed so fights drift onto them (GDD: freeze 500 cm, shatter with a slide / slam). Catwalk ring at +600.
set_zone("Z3_PodHall", "Z3")
floor_rect(10000, 18000, -4000, 4000, Z, "DiamondPlate", "HallFloor")
wall_x(10000, 18000, -4025, z=Z, h=1400)
wall_x(10000, 18000, 4025, z=Z, h=1400)
wall_y(-4000, 4000, 10025, z=Z, h=1400, gaps=[(-400, 400)])
wall_y(-4000, 4000, 17975, z=Z, h=1400, gaps=[(-400, 400)])
floor_rect(10000, 18000, -4000, 4000, Z + 1400, "Concrete", "HallCeiling")
for px in range(11400, 17000, 1100):                                         # pod rows (Tripo cryo pods)
    for py in range(-3000, 3001, 750):
        if abs(py) < 500:
            continue                                                         # central aisle
        prop("SM_Arctic_CryoPod", px, py, Z, 90, 2.3, "CryoPod")
for i, (tx, ty) in enumerate([(11800, 0), (13500, -1800), (13500, 1800), (15000, 0), (16300, -2600), (16300, 2600),
                              (12500, -3400), (12500, 3400)]):
    prop("SM_Arctic_NitrogenTank", tx, ty, Z, 0, 2.2, "NitrogenTank_%d" % i)
    light(tx, ty, Z + 350, COBALT, 30, 500, "TankGlow_%d" % i)
marker(14000, 0, Z + 100, "Placeholder_NitrogenTanks_Freeze500_ShatterOnSlideSlam")
for x in range(10400, 17601, 400):                                           # catwalk ring at +600
    mesh("Platform_400", x, 3800, Z + 600, 0, None, "Catwalk", scale=(1, 0.5, 1))
    mesh("Platform_400", x, -3800, Z + 600, 0, None, "Catwalk", scale=(1, 0.5, 1))
for y in range(-3400, 3401, 400):
    mesh("Platform_400", 17800, y, Z + 600, 0, None, "Catwalk", scale=(0.5, 1, 1))
mesh("Ramp_600", 10700, -3400, Z, 0, None, "CatwalkRamp", scale=(1, 0.5, 2.4))
mesh("Ramp_600", 10700, 3400, Z, 0, None, "CatwalkRamp", scale=(1, 0.5, 2.4))
for (px, py) in [(14000, 3800), (14000, -3800), (17800, 0)]:
    perch(px, py, Z + 600, 180 if px > 17000 else (-90 if py > 0 else 90))
checkpoint(10400, 0, Z, 3)
arena(DA_PODS, (11000, 0, Z + 200), (700, 3500, 300),
      [(17400, -3400, Z), (17400, 3400, Z), (16800, 0, Z), (17800, -2000, Z + 600), (17800, 2000, Z + 600), (15500, 3800, Z + 600)],
      "PodHall", entry=(10300, 0, Z), fallback=(10800, -2600, Z))
for x in range(11000, 17600, 2200):
    for y in (-2500, 2500):
        fill_light(x, y, Z + 1200, "Hall_%d_%d" % (x, y), 2600)
main_light(17700, 0, Z + 500, "HallExit")
prop("SM_Arctic_HeliosPoster", 10100, 1800, Z + 300, 90, 2.0, "ClimatePoster", collide=False)
marker(13000, 600, Z + 150, "Placeholder_Pods_CiviliansInside_RefugeeCities")

# ================================================================================================
# Z4 · Turbine gallery (x 18000..24000). Upper path: platforms at Z across a pit (floor Z-800); gaps 500-700 cm (dash /
# double jump), "turbine blades" between them. A fall lands on the lower floor; stairs (ramps) lead back up at the start.
set_zone("Z4_TurbineGallery", "Z4")
wall_x(18000, 24000, -2025, z=Z - 800, h=2200)
wall_x(18000, 24000, 2025, z=Z - 800, h=2200)
floor_rect(18000, 24000, -2000, 2000, Z - 800, "Concrete", "PitFloor")
floor_rect(18000, 24000, -2000, 2000, Z + 1400, "Concrete", "GalleryCeiling")
plats = [(18600, 0, 2), (19700, 500, 1), (20800, -400, 1), (21900, 300, 1), (23000, 0, 1), (23700, 0, 1)]
for (x, y, w) in plats:
    mesh("Platform_400", x, y, Z, 0, None, "TurbinePlatform", scale=(w, 2, 1))
    mesh("Pillar_600", x, y, Z - 800, 0, None, "PlatformStrut", scale=(1.5, 1.5, 1.3))
wall_y(-2000, 2000, 18000, z=Z - 800, h=800)                                # pit edges under the doors
wall_y(-2000, 2000, 24000, z=Z - 800, h=800)
for i, bx in enumerate((19150, 20250, 21350, 22450)):                       # blades beside the path (static until code exists)
    mesh("Wall_400", bx, 1300 if i % 2 else -1300, Z - 600, 0, "Rust", "TurbineBlade_%d" % i, scale=(0.4, 3, 2.6))
marker(20800, 0, Z + 300, "Placeholder_TurbineBlades_Rotate_DashThroughGap")
for i in range(4):                                                           # stairs back up from the pit
    mesh("Ramp_600", 18900 + i * 600, -1600, Z - 800 + i * 200, 0, None, "PitStairs", scale=(1, 0.8, 0.8))
mesh("Platform_400", 21300, -1600, Z, 0, None, "PitStairsTop", scale=(2, 1, 1))
for i, (ix, iy, iz, route) in enumerate([(19800, 1700, Z, EXPLORE), (22600, -1700, Z - 800, EXPLORE)]):
    prop("SM_Arctic_IceWall", ix, iy - (300 if iy > 0 else -300), iz, 0, 1.5, "IceWall_%d" % i)
    stash(ix, iy, iz + 10, NANO if i == 0 else BIO, 1, route, "BehindIce_%d" % i)
    reward_light(ix, iy, iz + 250, "BehindIce_%d" % i)
marker(19800, 1300, Z + 100, "Placeholder_IceWall_Breakable_BreacherOrDragonBreath")
marker(23000, 0, Z + 100, "Placeholder_Intel_GuardDiary_Innocent")
for x in range(18600, 24000, 1500):
    fill_light(x, 0, Z + 1200, "Gallery_%d" % x, 2200)
    light(x, 0, Z - 600, ORANGE, 40, 1200, "PitWarning_%d" % x)
checkpoint(18400, 0, Z, 4)

# ================================================================================================
# Z5 · High-security pod (x 24000..26000). Kerem's pod: open, empty, condensation inside. Terminal: L4 line (never
# highlighted). Lights turn red = ambush into the boss yard.
set_zone("Z5_SecurityPod", "Z5")
room(24000, 26000, -1000, 1000, Z, h=600, doors_w=[(-400, 400)], doors_e=[(-400, 400)], mat="Concrete")
prop("SM_Arctic_CryoPod", 25000, 600, Z, 180, 2.5, "KeremPod_Empty")
prop("/Game/Aegis/Environment/Shared/SM_Shared_HackTerminal", 25000, -700, Z, 0, 1.2, "EvacTerminal_L4")
marker(25000, -600, Z + 150, "Placeholder_Terminal_EvacProtocol_20minAgo_L4_KK0_Manual")
light(25000, 0, Z + 500, WHITE, 60, 1200, "PodSpot")
light(25000, 0, Z + 450, RED, 0, 1600, "AlarmRed_OnAmbush")
checkpoint(25800, 0, Z, 5, boss=True)

# ================================================================================================
# Z6 · Pod courtyard, boss Warden Frost (x 26000..34000, y -4000..4000). A laser line (x 29500) splits the yard;
# 3 terminals Emre hacks in phase 1 (15 s each) open it. Heat vents on the north / south edges cancel his cold aura
# and light the fog in phase 3.
set_zone("Z6_PodCourtyard", "Z6")
floor_rect(26000, 34000, -4000, 4000, Z, "DiamondPlate", "YardFloor")
wall_x(26000, 34000, -4025, z=Z, h=1600)
wall_x(26000, 34000, 4025, z=Z, h=1600)
wall_y(-4000, 4000, 34025, z=Z, h=1600, gaps=[(-400, 400)])
for y in range(-3800, 3801, 400):                                            # laser line (placeholder: red glow strips)
    mesh("Wall_400", 29500, y, Z, 90, "Rust", "LaserEmitter", scale=(0.1, 0.1, 0.4))
for y in range(-3600, 3601, 1200):
    light(29500, y, Z + 200, RED, 60, 700, "Laser_%d" % y)
marker(29500, 0, Z + 300, "Placeholder_LaserGrid_ThreeStrips_OffPerTerminal")
for i, (tx, ty) in enumerate([(27200, -3200), (27200, 3200), (28600, 0)]):
    hack_terminal(tx, ty, Z, 90, "Laser%d" % (i + 1), 15.0)
    light(tx, ty, Z + 250, COBALT, 50, 700, "TerminalCable_%d" % i)
for i, (vx, vy) in enumerate([(31000, -3700), (33000, -3700), (31000, 3700), (33000, 3700), (27500, -3700), (27500, 3700)]):
    mesh("Platform_400", vx, vy, Z + 10, 0, "Rust", "HeatVent_%d" % i, scale=(0.75, 0.5, 1))
    light(vx, vy, Z + 120, ORANGE, 80, 900, "HeatVent_%d" % i)
marker(32000, 3500, Z + 100, "Placeholder_HeatVents_CancelColdAura_SafeInFog")
for (tx, ty) in [(31500, -2000), (31500, 2000), (33200, 0)]:
    prop("SM_Arctic_NitrogenTank", tx, ty, Z, 0, 3.0, "BigNitrogenTank")
for x in (27000, 31000, 33500):
    for y in (-2600, 2600):
        prop("SM_Arctic_CryoPod", x, y, Z, 90, 2.3, "YardPod")
frost = eas.spawn_actor_from_class(unreal.load_asset("/Game/Aegis/Characters/Bosses/Frost/BP_Boss_Frost").generated_class(),
                                   unreal.Vector(32000, 0, Z + 150), unreal.Rotator(0, 0, 180))
tag(frost, "Z6_Boss_WardenFrost", "Gameplay")
arena(DA_FROST, (26600, 0, Z + 200), (500, 3500, 300),
      [(28500, -3500, Z), (28500, 3500, Z), (27000, 0, Z)], "FrostGuards", entry=(26100, 0, Z), fallback=(26500, -2000, Z))
for x in range(27000, 34000, 2000):
    for y in (-2800, 2800):
        fill_light(x, y, Z + 1300, "Yard_%d_%d" % (x, y), 3000)
light(32000, 0, Z + 900, RED, 120, 2500, "FrostLandmark_Red")

# ================================================================================================
# Z7 · Control room: Emre decodes the flight logs (L5), Vural's 1.5 s silence. Walking in ends the chapter.
set_zone("Z7_ControlRoom", "Z7")
room(34000, 36500, -1200, 1200, Z, h=600, doors_w=[(-400, 400)], mat="Concrete")
for x in (35200, 36000):
    prop("/Game/Aegis/Environment/Shared/SM_Shared_HackTerminal", x, 1000, Z, 180, 1.2, "FlightLogConsole")
marker(35500, 0, Z + 100, "Placeholder_Cinematic_FlightLogs_L5_VuralSilence1_5s")
light(35200, 0, Z + 500, COBALT, 80, 1500, "ControlRoom")
chapter_exit = eas.spawn_actor_from_class(unreal.AegisChapterExit, unreal.Vector(35800, 0, Z + 200), unreal.Rotator(0, 0, 0))
chapter_exit.trigger.set_box_extent(unreal.Vector(500, 900, 220))
tag(chapter_exit, "Z7_ChapterExit", "Gameplay")

# ================================================================================================
# Atmosphere: underground, so no sun in the facility; a cold key light for the snowfield, low sky light, cobalt fog.
set_zone("Z_World", "W0")
sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(-6000, 0, 3000), unreal.Rotator(0, -25, 30))
sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
sc.set_light_color(unreal.LinearColor(0.85, 0.92, 1.0, 1.0))
sc.set_intensity(2.0)
sc.set_editor_property("atmosphere_sun_light", True)
sc.set_editor_property("forward_shading_priority", 1)
tag(sun, "W0_ArcticSun", "Lights")
sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(-6000, 0, 2500))
slc = sky.get_component_by_class(unreal.SkyLightComponent)
slc.set_editor_property("intensity", 0.6)
slc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
tag(sky, "W0_SkyLight", "Lights")
atm = eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
tag(atm, "W0_SkyAtmosphere", "Lights")
fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, -2400))
fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
fc.set_editor_property("fog_density", 0.02)
fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.03, 0.05, 0.1, 1))
fc.set_editor_property("enable_volumetric_fog", True)
tag(fog, "W0_HeightFog_Cobalt", "Lights")
ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
ppv.set_editor_property("unbound", True)
s = ppv.get_editor_property("settings")
s.set_editor_property("override_auto_exposure_method", True)
s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
s.set_editor_property("override_auto_exposure_bias", True)
s.set_editor_property("auto_exposure_bias", 10.0)
s.set_editor_property("override_bloom_intensity", True)
s.set_editor_property("bloom_intensity", 1.0)
s.set_editor_property("override_white_temp", True)
s.set_editor_property("white_temp", 7600.0)                                  # cold grade
ppv.set_editor_property("settings", s)
tag(ppv, "W0_PostProcess_Cold", "Lights")
for i, (cx, cy, cz, sx, sy, sz) in enumerate([(-4000, 0, 0, 7000, 4000, 1600),            # plane + rim
                                              (100, 0, -1200, 4400, 4400, 3200),          # shaft
                                              (6000, 0, -2000, 8400, 3400, 1600),         # tunnels
                                              (14000, 0, -1800, 8400, 8400, 2000),        # pod hall
                                              (21000, 0, -2600, 6400, 4400, 2600),        # turbine gallery
                                              (30200, 0, -2000, 12800, 8400, 1600)]):     # pod room, yard, control
    nav = eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(cx, cy, cz))
    nav.set_actor_scale3d(unreal.Vector(sx / 200, sy / 200, sz / 200))
    tag(nav, "W0_NavMeshBounds_%d" % i, "Gameplay")
for rn in [a for a in eas.get_all_level_actors() if isinstance(a, unreal.RecastNavMesh)]:
    rn.set_editor_property("runtime_generation", unreal.RuntimeGenerationType.DYNAMIC)

les.save_current_level()
print("BUILT:", LEVEL, count)
