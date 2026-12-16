# GDD §7.1 Chapter 1 "Rusty Rain" · Builds /Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain from the port kit.
# Layout v2 (docs/levels/L_Ch1_RustyRain_LDD.md): a reverse-S path, x = east, y = north.
#   A1 Bridge (12 m, start, north-west)  -> A2 Descent (lane turns south: drop, slide, double jump, dash, takedown)
#   B  Yard (entered from a 2.5 m loading dock = prospect + fallback; Storm tanker gate east, Shadow tunnel north + walkways)
#   T1 Gate passage (release) -> C Maze (3 bending streets into the crane plaza = L1, arena at the plaza)
#   T2 Covered ramp down -> D Customs (quiet hall, side office, glass booth Chrono arena, stair up)
#   T3 Catwalk overlook over the dry dock -> E1 Dry dock -> E2 Office block + cell ("Geç kaldık")
#   T4 Burning quay sprint -> F1 Escape pier (boss stand-in, boat = L2) -> F2 Helipad at the far end of the pier
# Colours: warm = critical path, blue = Shadow route, green = optional reward, red / orange = landmarks.
# Re-runnable: removes only actors tagged "Ch1" in this level, then rebuilds. Grid 50 cm.
# Movement numbers used for sizes (measured in PIE 10.12.2026): feet peak ~87 cm with one jump, ~216 cm with a
# double jump, automatic mantle up to 260 cm above the feet (so walls <= 400 are climbable, >= 500 are not),
# dash 750 cm, run 950 cm/s, a running jump off 12 m flies ~15 m.
import unreal

LEVEL = "/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain"
MESH = "/Game/Aegis/Environment/Port/Meshes/SM_Port_"
MAT = "/Game/Aegis/Environment/Port/Materials/MI_Port_"
ENEMY = "/Game/Aegis/Characters/Enemies/"
DATA = "/Game/Aegis/Data/"
TAG = "Ch1"

EAL = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

RUSHER = EAL.load_blueprint_class(ENEMY + "Rusher/BP_Enemy_Rusher")
SUPPORT = EAL.load_blueprint_class(ENEMY + "Support/BP_Enemy_Support")
GLASS = EAL.load_blueprint_class(ENEMY + "GlassCannon/BP_Enemy_GlassCannon")
ELITE = EAL.load_blueprint_class(ENEMY + "Elite/BP_Enemy_Elite")


# --- Arena data (numbers from GDD §7.1; points from DA role points: Rusher 2, Support / Glass Cannon 3, Elite 8) ---
def arena_data(name, waves, max_alive=10):
    path = DATA + name
    da = unreal.load_asset(path)          # load first: does_asset_exist() can be False while the registry is scanning
    if not da:
        da = EAL.duplicate_asset(DATA + "DA_Arena_Test", path)
        print("CREATED:", path)
    ws = []
    for enemies, group in waves:
        pts = sum(8 if e == ELITE else 3 if e in (SUPPORT, GLASS) else 2 for e in enemies)
        ws.append(unreal.AegisArenaWave(budget=pts, group_points=group, refill_below_points=4, enemies=enemies))
    da.set_editor_property("waves", ws)
    da.set_editor_property("max_alive_enemies", max_alive)
    EAL.save_loaded_asset(da, False)
    return da


R = RUSHER
DA_YARD = arena_data("DA_Arena_Ch1_Yard", [([GLASS, R, R, R, R, R], 8), ([GLASS, R, R, R, R, R], 8)])          # ~12, 2 Glass Cannons
DA_MAZE = arena_data("DA_Arena_Ch1_Maze", [([SUPPORT, R, R, R, R, R, R], 9),                                     # 6 + 1 Technician
                                            ([SUPPORT, GLASS, GLASS, R, R, R, R], 9),                            # 4 + 2 + 1
                                            ([ELITE, R, R, R, R], 16)])                                          # Chained Bouncer + 4
DA_CUSTOMS = arena_data("DA_Arena_Ch1_Customs", [([R, R, R, R], 8)])                                             # 4 behind the glass
DA_DOCK = arena_data("DA_Arena_Ch1_Drydock", [([GLASS, R, R, R], 9)])                                            # short Storm layer
DA_PIER = arena_data("DA_Arena_Ch1_Pier_StandIn", [([R, R, R, R], 8)])                                              # GDD 6 Ch1: the 4 Fedai who help Malik (max 4)

# --- Level ---------------------------------------------------------------------------------------
if EAL.does_asset_exist(LEVEL):
    les.load_level(LEVEL)
else:
    les.new_level(LEVEL)
    print("CREATED:", LEVEL)
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)

count = {"mesh": 0, "light": 0, "enemy": 0}
zone = {"folder": "A_Bridge", "prefix": "A1_Bridge"}


def set_zone(folder, prefix):
    zone["folder"], zone["prefix"] = folder, prefix


def tag(a, label, sub=""):
    a.tags = [TAG]
    a.set_actor_label(label)
    a.set_folder_path(zone["folder"] + ("/" + sub if sub else ""))
    return a


def mesh(name, x, y, z=0.0, yaw=0.0, mat=None, piece=None, scale=None, sub="Geo"):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(MESH + name))
    if mat:
        c.set_material(0, unreal.load_asset(MAT + mat))
    if scale:
        a.set_actor_scale3d(unreal.Vector(*scale))
    count["mesh"] += 1
    return tag(a, "%s_%s_%03d" % (zone["prefix"], piece or name, count["mesh"]), sub)


COLORS = ["Container_Red", "Container_Blue", "Container_Orange", "Container_Green"]


def stack(x, y, levels, yaw=0.0, long=True, c0=0, z0=0.0):
    for lvl in range(levels):
        mesh("Container40" if long else "Container20", x, y, z0 + lvl * 250, yaw, COLORS[(c0 + lvl) % 4], "Container")
    return z0 + levels * 250


def floor_rect(x0, x1, y0, y1, z=0.0, mat=None, piece="Floor"):
    """Fills the rectangle with 2000 cm floor tiles (top at z); the last row / column is scaled to fit."""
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


def wall_run(a0, a1, c, along_x, z=0.0, h=400.0, gaps=(), mat=None, piece="Wall", sub="Walls"):
    """Straight wall from a0 to a1 on the line c (y for along_x, x otherwise), 50 thick, base at z, h high.
    Tall outer walls (h >= 600) use the 2000 pieces, the rest 400 pieces; the last piece is scaled to fit."""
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


def cont_run(a0, a1, c, along_x, levels, c0=0, width=250.0):
    """A row of containers from a0 to a1 on the line c, `levels` high (250 each); the last one is scaled to fit."""
    a, i = a0, 0
    while a1 - a > 1:
        rem = a1 - a
        name, L, base = ("Container40", 1200.0, 1200.0) if rem >= 1200 else ("Container20", min(600.0, rem), 600.0)
        for lvl in range(levels):
            sc = (L / base, width / 250.0, 1)
            col = COLORS[(c0 + i + lvl) % 4]
            if along_x:
                mesh(name, a + L / 2, c, lvl * 250, 0, col, "Container", scale=sc)
            else:
                mesh(name, c, a + L / 2, lvl * 250, 90, col, "Container", scale=sc)
        a += L
        i += 1


def block(x0, x1, y0, y1, levels=3, c0=0):
    """Container block (maze walls): thin blocks are one scaled row, wide blocks are lined on all four sides."""
    w, d = x1 - x0, y1 - y0
    if d <= 500:
        cont_run(x0, x1, (y0 + y1) / 2, True, levels, c0, d)
    elif w <= 500:
        cont_run(y0, y1, (x0 + x1) / 2, False, levels, c0, w)
    else:
        cont_run(x0, x1, y0 + 125, True, levels, c0)
        cont_run(x0, x1, y1 - 125, True, levels, c0 + 1)
        cont_run(y0 + 250, y1 - 250, x0 + 125, False, levels, c0 + 2)
        cont_run(y0 + 250, y1 - 250, x1 - 125, False, levels, c0 + 3)


def light(x, y, z, color, intensity, radius, label, cls=unreal.PointLight):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(0, -90, 0))
    lc = a.get_component_by_class(unreal.LightComponent)
    lc.set_light_color(unreal.LinearColor(color[0], color[1], color[2], 1.0))
    lc.set_intensity(intensity)
    if hasattr(lc, "set_attenuation_radius"):
        lc.set_attenuation_radius(radius)
    count["light"] += 1
    return tag(a, "%s_%s" % (zone["prefix"], label), "Lights")


SODIUM, BLUE, RED, ORANGE, COLD = (1.0, 0.55, 0.2), (0.15, 0.35, 1.0), (1.0, 0.08, 0.12), (1.0, 0.35, 0.05), (0.8, 0.9, 1.0)
GREEN = (0.2, 1.0, 0.3)


def main_light(x, y, z, label):          # GDD §7.0: main path = warm chapter colour
    return light(x, y, z, SODIUM, 120, 1800, "Main_" + label)


def shadow_light(x, y, z, label):        # GDD §7.0: Shadow route entrance = cold blue maintenance light
    return light(x, y, z, BLUE, 80, 900, "Shadow_" + label)


def reward_light(x, y, z, label):        # LDD v2: green only marks optional rewards (never the critical path)
    return light(x, y, z, GREEN, 40, 600, "Reward_" + label)


def enemy(cls, x, y, z=0.0, yaw=0.0, label="Guard"):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(x, y, z + 100), unreal.Rotator(0, 0, yaw))
    count["enemy"] += 1
    return tag(a, "%s_%s_%02d" % (zone["prefix"], label, count["enemy"]), "Enemies")


def patrol(guard, points, loop=True, label="Patrol"):
    # GDD §4.9 Hidden: AAegisPatrolRoute (spline points = stops, world space); the guard walks it while calm.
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
    """Arena director + spawn points. entry / fallback (x, y, z) are markers for the readability checks
    (LDD §7: no spawn behind the entry or out of view, a fallback position within 15 m of the entry)."""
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


def checkpoint(x, y, z, n, boss=False):  # GDD 4.15: real checkpoint actors
    a = eas.spawn_actor_from_class(unreal.AegisCheckpoint, unreal.Vector(x, y, z + 100))
    a.set_editor_property("checkpoint_id", "Ch1_CP%02d" % n)
    a.set_editor_property("chapter_start", n == 1)
    a.set_editor_property("boss_start", boss)
    return tag(a, "Ch1_Checkpoint_%02d" % n, "Gameplay")


def stash(x, y, z, resource, units, route, label):
    a = eas.spawn_actor_from_class(unreal.AegisStash, unreal.Vector(x, y, z))
    a.set_editor_property("resource", resource)
    a.set_editor_property("units", units)
    a.set_editor_property("route", route)
    return tag(a, "%s_Stash_%s" % (zone["prefix"], label), "Gameplay")


NANO, BIO = unreal.AegisResourceType.NANO_ALLOY, unreal.AegisResourceType.BIO_POLYMER
SHADOW, STORM, EXPLORE = unreal.AegisStashRoute.SHADOW, unreal.AegisStashRoute.STORM, unreal.AegisStashRoute.EXPLORATION

# ================================================================================================
# Ground (z 0) for the west half (bridge, descent, yard, maze); the east half builds its own floors per zone.
set_zone("Z_World", "W0_World")
floor_rect(-19000, 5850, -7000, 6000)
floor_rect(5850, 6450, -7000, -4000)
floor_rect(5850, 6450, -3400, 1200)
# Sea bed (stops endless falls) east of the office quay, under the burning quay and the pier.
sea_bed = mesh("Floor_2000", 21000, -500, -320, 0, "Concrete", "SeaBed", scale=(6.0, 4.5, 1.0), sub="Floor")
# No navmesh on the seabed (also under the pier deck): the play-test bot found pier arena enemies walking under the deck
# and staying there, unseen, so the arena never ended (11.12.2026). The player still walks it and has the sea steps.
sea_bed.static_mesh_component.set_editor_property("can_ever_affect_navigation", False)

# ================================================================================================
# A1 · Railway bridge: 40 x 8 m deck at 12 m, x -18000..-14000, y 3600..4400, broken end facing east.
# The spawn view frames L1 crane (centre), L3 tanker (left, red), L2 boat (far right, orange).
set_zone("A_Bridge", "A1_Bridge")
for i in range(10):
    x = -17800 + i * 400
    for y in (3800, 4200):
        mesh("Platform_400", x, y, 1200, 0, None, "Deck")
    for y in (3575, 4425):
        mesh("Wall_400", x, y, 1200, 0, "Rust", "Parapet", scale=(1, 0.5, 0.25))
for x in (-17800, -17000, -16200, -15400, -14600):
    for y in (3850, 4150):
        mesh("Pillar_600", x, y, 0, 0, None, "Pillar")
        mesh("Pillar_600", x, y, 580, 0, None, "Pillar")        # top 1180 = under the deck (no z-fighting)
mesh("Wall_400", -18000, 4000, 1200, 90, "Rust", "Parapet", scale=(2, 0.5, 0.25))
# Story: derailed freight cars, an empty cartel sniper nest at the broken end.
mesh("Container40", -16600, 4250, 1200, 0, "Container_Red", "FreightCar_Derailed")
mesh("Container20", -14900, 4250, 1200, 12, "Container_Blue", "FreightCar_Tipped")     # north side: keeps the view south-east free
for y in (3650, 4350):                 # along the parapets, so the view south-east (boat, tanker) stays open
    mesh("Wall_400", -14300, y, 1200, 0, "Rust", "SniperNest_Sandbag", scale=(0.5, 0.5, 0.25))
marker(-14300, 4000, 1210, "Placeholder_SniperNest_Empty_CigaretteButts")
ps = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-17600, 4000, 1300), unreal.Rotator(0, 0, -12))
tag(ps, "A1_Bridge_PlayerStart", "Gameplay")
# Chapter-start workbench (Not in GDD: a bench at every chapter start, Nebil 12.12.2026) with a small start kit so the
# player can install a first mod and feel it before the first fight.
bench = eas.spawn_actor_from_class(unreal.AegisWorkbench, unreal.Vector(-17150, 3790, 1200), unreal.Rotator(0, 0, 90))
tag(bench, "A1_Bridge_Workbench_ChapterStart", "Gameplay")
kit = eas.spawn_actor_from_class(unreal.AegisStash, unreal.Vector(-16900, 3790, 1210))
kit.set_editor_property("resource", unreal.AegisResourceType.NANO_ALLOY)
kit.set_editor_property("units", 2)
kit.set_editor_property("route", unreal.AegisStashRoute.EXPLORATION)
tag(kit, "A1_Stash_Nano_BenchStartKit", "Gameplay")
marker(-17400, 4000, 1210, "Placeholder_OpeningCinematic_Briefing_VuralRadio")
main_light(-12000, 4000, 600, "Landing")          # the exit: a warm lamp on the landing below, visible on spawn

# ================================================================================================
# A2 · Descent (tutorial). Landing yard x -14000..-9200, y 1800..6000 (a running jump off the bridge flies ~15 m),
# then the lane turns 90 deg south: inner x -11000..-9800 (3-high container walls), y 1800 .. -4200.
set_zone("A_Bridge", "A2_Descent")
wall_x(-19000, -9200, 6025, h=600)
wall_y(1800, 6000, -19025, h=600)
wall_y(1800, 6000, -9175, h=600)
wall_x(-19000, -11250, 1775, h=600)
wall_x(-9550, -9200, 1775, h=600)
mesh("Container40", -12600, 5400, 0, 15, "Container_Red", "Crushed_LandingPad", scale=(1, 1, 0.3))
mesh("Container40", -12900, 2500, 0, -20, "Container_Orange", "Crushed_LandingPad", scale=(1, 1, 0.3))
for y in (1200, 0, -1200, -2400, -3600):
    stack(-11125, y, 3, 90, True, 0)
for y in (1200, 0, -1200, -2400):              # east side open at y -4200..-3000 (exit to the yard loading dock)
    stack(-9675, y, 3, 90, True, 2)
cont_run(-11250, -9800, -4325, True, 3, 1)     # south cap
main_light(-10400, 2000, 700, "LaneEntrance")
# 1) Pipe racks across the lane: slide under (130 cm gap).
for x in (-10800, -10400, -10000):
    mesh("PipeRack_400", x, 700, 0, 0, None, "PipeRack")
main_light(-10400, 700, 600, "Pipes")
# 2) Double jump: a 400 cm block across the lane (measured: mantle 260 above the feet, double jump ~216 -> ~476).
mesh("Wall_400", -10400, -300, 0, 0, None, "DoubleJumpBlock", scale=(3, 5, 1))          # y -425..-175
# 3) Dash gap: 600 cm at 400 cm height (dash 750), 1-high climb-out step at the lane side.
mesh("Wall_400", -10400, -1150, 0, 0, None, "DashBlock", scale=(3, 5, 1))               # y -1275..-1025
mesh("Container20", -9950, -725, 0, 90, "Container_Green", "GapStep", scale=(0.5, 1, 1))
main_light(-10400, -725, 900, "DashGap")
# 4) First takedown: 2 inattentive guards facing away (south) under a flickering lamp.
enemy(RUSHER, -10650, -2250, 0, -90, "Guard_Idle")
enemy(RUSHER, -10100, -2100, 0, -80, "Guard_Idle")
light(-10400, -2000, 500, SODIUM, 50, 900, "Takedown_FlickerLamp")
marker(-10400, -2000, 480, "Placeholder_FlickeringLamp")
checkpoint(-10400, -3000, 10, 1)
main_light(-10000, -3600, 600, "LaneExit")

# ================================================================================================
# B · Entrance Yard: x -9800..-3550, y -6800..-800 (60 x 60 m). Entered from the west on a 2.5 m loading dock
# (prospect position + fallback); main gate on the east wall (y -3200..-2400) with the tanker in front (L3).
set_zone("B_Yard", "B1_Yard")
wall_x(-9550, -3550, -775, h=600)
wall_x(-9800, -3550, -6825, h=600)
wall_y(-6800, -4400, -9825, h=600)
wall_y(-6800, -800, -3525, h=600, gaps=[(-3200, -2400), (-1200, -800)])
for y in (-3250, -2350):
    mesh("Pillar_600", -3525, y, 0, 0, "Rust", "GatePost", scale=(1.5, 1.5, 1.33))
mesh("Wall_400", -9200, -3600, 0, 0, None, "LoadingDock", scale=(3, 32, 0.625))           # x -9800..-8600, top 250
mesh("Ramp_600", -10100, -3600, 0, 0, None, "Ramp_Up")                                     # from the lane
mesh("Ramp_600", -8300, -3600, 0, 180, None, "Ramp_Down")                                  # into the yard
for y in (-4100, -3100):
    mesh("Wall_400", -8800, y, 250, 90, "Concrete", "Dock_LowCover", scale=(0.5, 1, 0.25))
# Fuel tanker in front of the gate: visible from the bridge (GDD: "shoot me"). Explosion: not yet (M2).
mesh("FuelTanker", -4600, -3400, 0, 90, None, "FuelTanker")
light(-4600, -3400, 600, RED, 120, 1200, "Tanker_Warning")
marker(-4600, -3400, 400, "Placeholder_TankerExplosion_WarningStripes_FuelLeak")
main_light(-3900, -2800, 800, "Gate")
for i, (bx, by) in enumerate([(-4900, -3600), (-5000, -2500), (-4300, -4200)]):
    mesh("Barrel", bx, by, 0, i * 40, None, "Barrel_Explosive")
# Cover: two 1-high containers with ramps, a 2-high lookout stack.
mesh("Container20", -7000, -5400, 0, 0, "Container_Blue", "Cover")
mesh("Ramp_600", -7000, -4975, 0, -90, None, "Ramp")
mesh("Container20", -5400, -3700, 0, 90, "Container_Orange", "Cover")
mesh("Ramp_600", -5400, -3100, 0, -90, None, "Ramp")
stack(-5400, -5000, 2, 0, True, 2)
# Story: cartel camp by the gate (tarp shelter, fire barrel, card table, van full of crates).
for dx in (-300, 300):
    for dy in (-300, 300):
        mesh("Pillar_600", -4300 + dx, -5600 + dy, 0, 0, "Rust", "Camp_TarpPole", scale=(0.2, 0.2, 0.5))
mesh("Platform_400", -4300, -5600, 320, 0, "Rust", "Camp_Tarp", scale=(1.6, 1.6, 1))
mesh("Pillar_600", -4300, -5600, 0, 0, "Planks", "Camp_CardTable", scale=(1.0, 0.6, 0.125))
mesh("Barrel", -4800, -4900, 0, 0, None, "Camp_FireBarrel")
light(-4800, -4900, 160, ORANGE, 30, 600, "Camp_Fire")
mesh("Container20", -4300, -6350, 0, 0, "Container_Green", "Camp_Van", scale=(0.8, 0.9, 0.85))
for i, (bx, by) in enumerate([(-4700, -6200), (-4650, -6450)]):
    mesh("Barrel", bx, by, 0, i * 30, "Planks", "Camp_Crate", scale=(1.2, 1.2, 0.8))
marker(-4300, -6350, 10, "Placeholder_CartelCamp_VanOpen_Crates")
# Shadow route 1: flooded tunnel along the north wall (inner y -1200..-800, roof 420), entrance x -7150,
# 25 m from the loading dock; it leaves the yard through the gate wall and bends south into T1.
set_zone("B_Yard", "B2_Tunnel")
wall_x(-7150, -2750, -1225)
wall_x(-3550, -2350, -775)
wall_y(-1200, -800, -2325)
for x in range(-6950, -2349, 400):
    mesh("Platform_400", x, -1000, 420, 0, "Concrete", "TunnelRoof")
wall_y(-2400, -1200, -2775)
wall_y(-2400, -1200, -2325)
for y in (-1400, -1800, -2200):
    mesh("Platform_400", -2550, y, 420, 0, "Concrete", "TunnelRoof")
shadow_light(-7350, -1000, 350, "TunnelEntrance")
light(-5000, -1000, 350, BLUE, 25, 700, "Tunnel_Inside")
marker(-5000, -1000, 10, "Placeholder_KneeDeepWater_Noise1.5x")
stash(-2550, -1000, 0, BIO, 1, SHADOW, "Bio_TunnelEnd")
reward_light(-2550, -1000, 300, "TunnelLocker")
# Shadow route 2: crane walkways on 2-high stacks along y -2000 (x -8400..-4800), stair-step at the west end.
set_zone("B_Yard", "B3_Crane")
mesh("Container20", -7800, -2400, 0, 0, "Container_Green", "WalkwayStep")        # step 250, then mantle to 500
for x in (-7800, -6600, -5400):
    stack(x, -2000, 2, 0, True, 1)
# Deck plates, not the railed Walkway_400: on top of a 2-high stack the railed grating got no navmesh (10.12.2026),
# so the walkway lookout could not patrol. A free-standing Walkway_400 (dock catwalk) does get navmesh.
for x in range(-8200, -4799, 400):
    mesh("Platform_400", x, -2000, 500, 0, "Walkway", "CraneWalkway", scale=(1, 0.625, 1))
shadow_light(-7800, -2400, 600, "WalkwayAccess")
stack(-4500, -2000, 3, 0, False, 0)                    # "crane cabin" tower, 750 high, lit window
stash(-4500, -2000, 750, NANO, 1, SHADOW, "Nano_CraneCabin")
reward_light(-4500, -2000, 950, "CraneCabin")
light(-4500, -2000, 1100, RED, 60, 1200, "CraneLight_Red")
# Yard lights + light volumes, two fuse boxes (each darkens half the yard).
set_zone("B_Yard", "B1_Yard")
lv_s = box_actor(unreal.AegisLightVolume, -6675, -5300, 300, (3125, 1500, 500), "LightVolume_South")
lv_n = box_actor(unreal.AegisLightVolume, -6675, -2300, 300, (3125, 1500, 500), "LightVolume_North")
for lv in (lv_s, lv_n):
    lv.set_editor_property("light_level", 1.0)
    lv.set_editor_property("priority", 1)
lamp_s = [main_light(-7200, -5800, 700, "YardLamp_S1"), main_light(-5000, -6000, 700, "YardLamp_S2")]
lamp_n = [main_light(-7000, -3000, 700, "YardLamp_N1"), main_light(-5200, -2600, 700, "YardLamp_N2")]
fb1 = eas.spawn_actor_from_class(unreal.AegisFuseBox, unreal.Vector(-6600, -1280, 120), unreal.Rotator(0, 0, -90))
tag(fb1, "B1_Yard_FuseBox_Tunnel", "Gameplay")
fb1.set_editor_property("light_volumes", [lv_s])
fb1.set_editor_property("lights", lamp_s)
fb2 = eas.spawn_actor_from_class(unreal.AegisFuseBox, unreal.Vector(-6000, -2080, 620), unreal.Rotator(0, 0, -90))
tag(fb2, "B1_Yard_FuseBox_Walkway", "Gameplay")
fb2.set_editor_property("light_volumes", [lv_n])
fb2.set_editor_property("lights", lamp_n)
# Guards (Hidden). GDD §7.1 "Gözcüler susturuculu Wraith ile indirilir": only ranged enemies stand up high.
enemy(RUSHER, -3900, -2600, 0, 180, "Gate_Guard")
enemy(RUSHER, -3900, -3000, 0, 180, "Gate_Guard")
yard_guard = enemy(RUSHER, -6400, -3600, 0, 180, "Yard_Guard")
patrol(yard_guard, [(-6400, -3600, 0), (-7800, -4600, 0), (-7800, -6300, 0), (-4600, -6300, 0), (-4600, -4600, 0)],
       True, "Yard_Patrol")
walk_guard = enemy(GLASS, -6600, -2000, 500, 180, "Walkway_Lookout")
patrol(walk_guard, [(-8000, -2000, 500), (-5000, -2000, 500)], False, "Walkway_Patrol")    # GDD §7.1: walkway guard
enemy(GLASS, -5400, -5000, 500, 160, "Lookout")
perch(-5400, -5000, 500, 160)
perch(-5000, -2000, 500, 180)
# Storm arena (started by the alarm zone; its start box is out of reach under the floor). Spawns only from the
# east gate, on the walkway / cabin (raised Glass Cannon spots) and over the south wall on visible ladders.
yard_arena = arena(DA_YARD, (-6675, -3800, -2000), (10, 10, 10),
                   [(-3850, -2650, 0), (-3850, -2450, 0), (-7200, -6550, 0), (-4400, -6550, 0), (-6600, -2000, 500),
                    (-4500, -2000, 750)],
                   "Storm", entry=(-9000, -3600, 250), fallback=(-9300, -3600, 250))
for x in (-7200, -4400):
    mesh("Pillar_600", x, -6750, 0, 0, "Rust", "Ladder_OverSouthWall", scale=(0.3, 0.1, 1.1))
zone_b = box_actor(unreal.AegisAlarmZone, -6675, -3800, 500, (3125, 3000, 1000), "AlarmZone")
zone_b.set_editor_property("storm_arena", yard_arena)

# ================================================================================================
# T1 · Gate passage (release): covered, x -3550..-1550, y -3200..-2400; the tunnel joins from the north.
set_zone("T1_Gate", "T1_Gate")
wall_x(-3550, -1550, -3225)
wall_x(-3550, -1550, -2375, gaps=[(-2750, -2350)])
for x in range(-3350, -1549, 400):
    mesh("Platform_400", x, -2800, 420, 0, "Concrete", "PassageRoof", scale=(1, 2, 1))
mesh("Barrel", -2000, -3100, 0, 0, "Container_Green", "AmmoCrate", scale=(1.2, 1.2, 0.8))
marker(-2000, -3100, 100, "Placeholder_AmmoCrate")
checkpoint(-2300, -2800, 10, 2)
light(-2500, -2800, 380, SODIUM, 40, 900, "Main_PassageInside")
marker(-2500, -2800, 300, "Placeholder_RainNoiseDrop")

# ================================================================================================
# C · Container Maze, x -1550..6450, y -6800..1200 (80 x 80 m). Local maze coordinates u = x + 1550, v = y + 6800.
# Streets: A foyer (from T1) -> B north -> C east into the crane plaza (main); N and S flank streets; E exit street.
# Plaza u 2800..5200, v 2800..5200 (24 x 24 m), crane (L1) in its centre.
MX, MY = -1550.0, -6800.0


def M(u, v):
    return u + MX, v + MY


set_zone("C_Maze", "C1_Maze")
wall_y(-6800, 1200, -1575, h=600, gaps=[(-3200, -2400)])
wall_x(-1550, 6450, -6825, h=600)
wall_x(-1550, 6450, 1225, h=600)
wall_y(-6800, 1200, 6475, h=600, gaps=[(-4800, -2800)])
for i, (u0, u1, v0, v1, lv) in enumerate([
        (600, 1000, 4400, 7400, 3),     # K1 between N1 and B
        (1000, 3200, 5200, 7400, 3),    # K2 north of C
        (1600, 2800, 3400, 4600, 3),    # K3 blocks the sight line foyer -> plaza
        (2400, 2800, 4600, 5000, 2),    # K3b high ground at the plaza mouth (narrows it to 2 m)
        (600, 2800, 600, 3400, 3),      # K4
        (2800, 3800, 600, 2800, 3),     # K4b
        (4400, 8000, 0, 2800, 3),       # K5
        (3800, 8000, 5200, 8000, 3),    # K6a
        (5200, 8000, 3400, 5200, 3)]):  # K6b
    x0, y0 = M(u0, v0)
    x1, y1 = M(u1, v1)
    block(x0, x1, y0, y1, lv, i)
# Story: an opened container with drug crates spilling out, a forklift mid-load (in the foyer).
x, y = M(1100, 3525)
mesh("Container20", x, y, 0, 0, "Container_Orange", "OpenedContainer")
for i, (du, dv) in enumerate([(-150, 300), (50, 330), (200, 260)]):
    mesh("Barrel", x + du, y + dv, 0, i * 30, "Planks", "DrugCrate", scale=(1.2, 1.2, 0.8))
mesh("Platform_400", x + 450, y + 250, 60, 0, "Container_Orange", "Forklift", scale=(0.5, 0.35, 3))
mesh("Pillar_600", x + 350, y + 250, 0, 0, "Rust", "Forklift_Mast", scale=(0.1, 0.4, 0.4))
marker(x, y, 300, "Placeholder_DrugCrates_Forklift_ShippingTonight")
for (u, v, lbl) in [(600, 3900, "Foyer"), (1300, 4800, "StreetB"), (2200, 4900, "StreetC")]:
    main_light(*M(u, v), 700, lbl)
for (u, v, lbl) in [(300, 6000, "FlankN"), (300, 1800, "FlankS")]:
    light(*M(u, v), 600, SODIUM, 25, 900, "Dim_" + lbl)

set_zone("C_Maze", "C2_Plaza")
# High ground ring: 2-high stacks with a 1-high step (NW = K3b, NE, SW); low cover.
for (u, v, lv, sc) in [(2950, 4675, 1, (0.5, 0.6, 1)),          # K3b step
                       (4800, 5075, 2, None), (4800, 4825, 1, None),
                       (3100, 2925, 2, None), (3100, 3175, 1, None),
                       (3300, 3600, 1, None)]:
    x, y = M(u, v)
    for lvl in range(lv):
        mesh("Container20", x, y, lvl * 250, 0, COLORS[(u + v + lvl) % 4], "HighGround", scale=sc)
x, y = M(4800, 5075)
stash(x, y, 500, NANO, 1, EXPLORE, "Nano_HighGround")
reward_light(x, y, 750, "HighGround")
# Crane (L1, placeholder until M2): 4 legs 30 m, arm, cabin at 22 m, hanging container, red beacons.
cx, cy = M(4000, 4000)
for dx in (-300, 300):
    for dy in (-300, 300):
        mesh("Pillar_600", cx + dx, cy + dy, 0, 0, "Rust", "Crane_Leg", scale=(1, 1, 5))
mesh("Wall_400", cx, cy, 2800, 0, "Container_Orange", "Crane_Arm", scale=(10, 4, 0.5))
mesh("Container20", cx - 300, cy - 550, 2200, 0, "Container_Orange", "Crane_Cabin", scale=(0.5, 1, 1))
mesh("Container20", cx + 900, cy, 1500, 90, "Container_Red", "Crane_HangingContainer")
mesh("Pillar_600", cx + 900, cy, 1750, 0, "Rust", "Crane_Cable", scale=(0.05, 0.05, 1.75))
light(cx, cy, 3150, RED, 300, 5000, "Crane_Beacon")
light(cx - 1900, cy, 3050, RED, 150, 3000, "Crane_Beacon_W")
light(cx + 1900, cy, 3050, RED, 150, 3000, "Crane_Beacon_E")
light(cx, cy, 1700, SODIUM, 120, 2500, "Main_CraneFloodlight")
shadow_light(cx - 300, cy - 300, 300, "CraneLadder")
marker(cx - 300, cy - 300, 10, "Placeholder_CraneLadder_Cabin22m_ContainerDrop_M2")
# Arena (GDD 3 waves): starts when the player steps into the plaza, after ~12 m of street with a view in.
maze_arena = arena(DA_MAZE, (cx, cy, 300), (1100, 1100, 400),
                   [(*M(5000, 3300), 0), (*M(5000, 4300), 0), (*M(4300, 2900), 0), (*M(5100, 3500), 0),
                    (*M(5100, 4500), 0), (*M(4800, 5075), 500), (*M(3500, 5100), 0), (*M(4400, 3200), 0)],
                   "Arena", entry=(*M(2900, 5100), 0), fallback=(*M(2600, 5100), 0))
main_light(*M(5400, 3100), 700, "ExitRamp")             # the exit, seen from the plaza centre

# ================================================================================================
# T2 · Covered loading ramp down 2.5 m (E street end, x 5850..6450, y -4000..-3400) into customs.
set_zone("T2_Ramp", "T2_Ramp")
mesh("Ramp_600", 6150, -3700, -250, 180, None, "Ramp_Down", scale=(1, 1.5, 1))
for x in (4850, 5250, 5650, 6050):
    mesh("Platform_400", x, -3700, 420, 0, "CorrugatedSteel", "RampRoof", scale=(1, 1.5, 1))
checkpoint(5400, -3700, 10, 3)
light(5400, -3700, 380, SODIUM, 40, 900, "Main_RampInside")
marker(5400, -3700, 300, "Placeholder_RainOnMetalRoof")

# ================================================================================================
# D · Customs warehouse: floor -250, x 6450..9450, y -4800..-2800, walls 800 (top 550), roof 570.
set_zone("D_Customs", "D1_Customs")
floor_rect(6450, 9450, -4800, -2800, -250, "Concrete")
wall_y(-4800, -2800, 6475, z=-250, h=800, gaps=[(-4000, -3400)])
mesh("Wall_400", 6475, -3700, 350, 90, None, "DoorLintel", scale=(1.5, 1, 0.5))
wall_x(6450, 9450, -4825, z=-250, h=800)
wall_y(-4800, -2800, 9475, z=-250, h=800)
wall_x(6450, 9050, -2775, z=-250, h=800)
mesh("Wall_400", 9250, -2775, -250, 0, None, "Wall_UnderMezzanineDoor", scale=(1, 1, 1.25))   # door 250..550
mesh("Floor_2000", 7950, -3800, 570, 0, "CorrugatedSteel", "Roof", scale=(1.5, 1, 1))
light(7200, -3800, 450, COLD, 30, 1200, "Interior_ColdWorkLamp")
# Side office (intel #1 + Nano), door to the main hall.
wall_x(6450, 7650, -4025, z=-250, gaps=[(7050, 7450)])
wall_y(-4800, -4000, 7675, z=-250)
marker(6800, -4500, -150, "Placeholder_Intel_01_Innocent_VoiceMessage")
stash(6700, -4650, -250, NANO, 1, EXPLORE, "Nano_Office")
reward_light(7000, -4400, 100, "Office_DeskLamp")
# High shelves with an aisle between them (the fallback), Bio stash at the aisle end.
for y in (-3150, -3550):
    mesh("Wall_400", 7600, y, -250, 0, "Rust", "Shelf", scale=(3, 2, 1))
stash(8300, -3350, -250, BIO, 1, EXPLORE, "Bio_Shelf")
reward_light(8300, -3350, 150, "Shelf")
# D2 glass booth (Chrono teaching): low glass walls, 4 smugglers behind them see the player.
set_zone("D_Customs", "D2_Glass")
wall_x(8450, 9450, -4100, z=-250, h=100, mat="Concrete", piece="GlassPartition_Low")
wall_y(-4800, -4100, 8425, z=-250, h=100, mat="Concrete", piece="GlassPartition_Low")
marker(8425, -4450, -100, "Placeholder_GlassBooth_ChronoTutorial_Q")
light(8900, -4450, 450, COLD, 30, 1000, "Interior_Booth")
arena(DA_CUSTOMS, (8000, -3700, -50), (300, 900, 300),
      [(9000, -4600, -250), (9250, -4300, -250), (8750, -4350, -250), (9250, -4650, -250)],
      "Chrono", entry=(7700, -3700, -250), fallback=(7600, -3350, -250))
# Exit: stair (two ramps) along the east wall up to the mezzanine door at 250.
mesh("Ramp_600", 9250, -3700, -250, 90, None, "Stair")
mesh("Ramp_600", 9250, -3100, 0, 90, None, "Stair")
main_light(9250, -2950, 480, "CustomsExit")

# ================================================================================================
# T3 + E1 · Dry dock no. 4: pit x 10000..12500, y -2500..1500, floor -600. Quay (0) around it.
# Catwalk overlook at 250 (8.5 m above the pit floor) along the pit's west edge, from the customs door.
set_zone("E_Drydock", "T3_Overlook")
floor_rect(8450, 10000, -2800, 3500)
floor_rect(10000, 12500, 1500, 3500)
floor_rect(10000, 12500, -2800, -2500)
floor_rect(12500, 15000, -2800, 3500)
wall_y(-2750, 3500, 8425, h=600)
wall_x(8450, 15000, 3525, h=600)
wall_x(9450, 15000, -2825, h=600)
wall_y(-2800, -2000, 15025, h=100, piece="Curb")
wall_y(0, 3500, 15025, h=100, piece="Curb")
mesh("Platform_400", 9250, -2600, 250, 0, None, "Catwalk_Landing")
mesh("Walkway_400", 9550, -2600, 250, 0, None, "Catwalk", scale=(0.5, 1, 1))
mesh("Platform_400", 9850, -2600, 250, 0, None, "Catwalk_Corner")
for y in range(-2200, 1401, 400):
    mesh("Walkway_400", 9925, y, 250, 90, None, "Catwalk")
mesh("Platform_400", 9850, 1800, 250, 0, None, "Catwalk_Corner")
mesh("Ramp_600", 9850, 2300, 0, -90, None, "Catwalk_RampDown")
for y in range(-2600, 1801, 800):
    mesh("Pillar_600", 9925 if -2400 < y < 1600 else 9850, y, 0, 0, "Rust", "CatwalkPost", scale=(0.3, 0.3, 0.4))
checkpoint(9250, -2600, 260, 4)
light(9600, -2600, 600, SODIUM, 60, 1200, "Main_Overlook")
main_light(9850, 2600, 500, "CatwalkDown")

set_zone("E_Drydock", "E1_Drydock")
floor_rect(10000, 12500, -2500, 1500, -600, "Concrete", "PitFloor")
wall_x(10000, 12500, -2525, z=-600, h=600)
wall_x(10000, 12500, 1525, z=-600, h=600)
wall_y(-2500, 1500, 9975, z=-600, h=600)
wall_y(-2500, 1500, 12525, z=-600, h=600)
# Hull stand-in: two container rows along Y with a corridor between them (fallback), the Storm drop lands on its top.
for y in (-1300, -100, 1100):
    stack(10500, y, 2, 90, True, 1, -600)          # top -100, 4.5 m from the catwalk
    stack(11100, y, 1, 90, True, 3, -600)          # top -350
marker(10800, -100, -590, "Placeholder_HullCorridor_Fallback")
# Ways in / out: SW scaffold steps under the overlook (Shadow), NE steps up to the office quay.
mesh("Container20", 10300, -2350, -600, 0, "Container_Blue", "ScaffoldStep")
mesh("Container20", 10300, -2350, -350, 0, "Container_Orange", "ScaffoldStep")
mesh("Container20", 10900, -2350, -600, 0, "Container_Red", "ScaffoldStep_Low")
shadow_light(10300, -2350, 200, "ScaffoldLadder")
mesh("Container20", 12200, 1250, -600, 0, "Container_Blue", "PitStep")
mesh("Container20", 12200, 1250, -350, 0, "Container_Orange", "PitStep")
mesh("Container20", 12200, 950, -600, 0, "Container_Red", "PitStep_Low")
light(11250, -500, 700, SODIUM, 120, 2500, "Main_DrydockFlood")
light(11250, -2650, 500, ORANGE, 60, 1500, "Drydock_South")
stash(10500, 1100, -100, NANO, 1, SHADOW, "Nano_Hull")
reward_light(10500, 1100, 150, "HullOpening")
# Crane tower on the north quay (second lookout).
stack(11200, 3100, 3, 0, False, 2)
light(11200, 3100, 1000, RED, 60, 1200, "DockCrane_Red")
g = enemy(RUSHER, 10500, 2500, 0, 0, "Dock_Guard")
patrol(g, [(10200, 2500, 0), (12900, 2500, 0)], False, "Quay_N_Patrol")
g = enemy(RUSHER, 12800, 0, 0, -90, "Dock_Guard")
patrol(g, [(12800, 2800, 0), (12800, -2400, 0)], False, "Quay_E_Patrol")
g = enemy(RUSHER, 11500, 0, -600, 0, "Pit_Guard")
patrol(g, [(11500, 1200, -600), (11500, -2000, -600), (12200, -2000, -600), (12200, 500, -600)], True, "Pit_Patrol")
enemy(GLASS, 10500, -100, -100, 180, "Hull_Lookout")
perch(10500, -100, -100, 180)
enemy(GLASS, 11200, 3100, 750, -90, "Crane_Lookout")
perch(11200, 3100, 750, -90)
dock_arena = arena(DA_DOCK, (11000, 0, -2000), (10, 10, 10),
                   [(14200, 2800, 0), (9000, 3000, 0), (11000, -2650, 0), (11800, -1000, -600)], "Storm")
zone_e = box_actor(unreal.AegisAlarmZone, 10700, 350, 0, (2250, 3150, 1000), "AlarmZone")   # x 8450..12950, not customs
zone_e.set_editor_property("storm_arena", dock_arena)

# ================================================================================================
# E2 · Office block x 13000..15000, y -2000..0: 2 m corridor (y -1100..-900) -> cell (x 14400..15000) -> back door.
set_zone("E_Drydock", "E2_Office")
wall_y(-2000, 0, 12975, gaps=[(-1100, -900)])
wall_y(-2000, 0, 15025, gaps=[(-1100, -900)])
wall_x(13000, 15000, -2025)
wall_x(13000, 15000, 25)
wall_x(13000, 14400, -1125)
wall_x(13000, 14400, -875, gaps=[(13600, 13800)])
wall_y(-1600, -400, 14375, gaps=[(-1100, -900)])
wall_x(14400, 15000, -1625)
wall_x(14400, 15000, -375)
wall_y(-875, 0, 13375)
wall_y(-875, 0, 14025)
for x in range(13200, 14801, 400):
    for y in range(-1800, -199, 400):
        mesh("Platform_400", x, y, 420, 0, "Concrete", "OfficeRoof")
main_light(12800, -1000, 500, "OfficeDoor")
light(13800, -1000, 350, COLD, 15, 500, "Corridor_FlickerLamp")
marker(13800, -1000, 330, "Placeholder_FlickeringLamp_LightUnderCellDoor")
# Narrative props (GDD §3.3 L1 / L2): table, two chairs facing each other, coffee + tea cups, no restraints.
mesh("Pillar_600", 14700, -1000, 0, 0, "Planks", "Table", scale=(1.2, 0.8, 0.125))
mesh("Pillar_600", 14700, -1170, 0, 0, "Planks", "Chair", scale=(0.45, 0.45, 0.075))
mesh("Pillar_600", 14700, -830, 0, 0, "Planks", "Chair", scale=(0.45, 0.45, 0.075))
mesh("Barrel", 14680, -1040, 75, 0, "Container_Blue", "Cup_Coffee", scale=(0.07, 0.07, 0.11))
mesh("Barrel", 14720, -960, 75, 0, "Container_Blue", "Cup_Tea", scale=(0.07, 0.07, 0.11))
marker(14350, -1000, 10, "Placeholder_DoorKick_F_Cinematic_KaelenLine_GecKaldik")
marker(14850, -1450, 10, "Placeholder_DragMarks_SingleFootprints_ShelfDustRectangle")
light(14700, -1000, 380, COLD, 12, 600, "Cell_Lamp")
marker(15000, -1000, 10, "Placeholder_BackDoorOpen_Sirens_BoatLightsFlare")
stash(13700, -300, 0, BIO, 1, EXPLORE, "Bio_SideRoom")
reward_light(13700, -300, 300, "SideRoom")

# ================================================================================================
# T4 · Burning quay sprint: x 15000..19000, y -1500..-700 (8 m), curbs, fire on the water, barrels to dodge.
set_zone("T4_Quay", "T4_Quay")
floor_rect(15000, 19000, -1500, -700)
wall_x(15000, 19000, -1525, h=100, piece="Curb")
wall_x(15000, 19000, -675, h=100, piece="Curb")
for i, (bx, by) in enumerate([(16000, -1300), (16800, -900), (17600, -1250), (18200, -850)]):
    mesh("Barrel", bx, by, 0, i * 25, None, "Barrel")
for i, (fx, fy) in enumerate([(15800, -300), (17000, -1900), (18200, -300)]):
    light(fx, fy, 150, ORANGE, 80, 1200, "FireOnWater_%d" % i)
    marker(fx, fy, -300, "Placeholder_FuelFire_Sparks_%d" % i)
for (sx, sy) in [(17000, -1625), (17000, -575), (15125, 2000)]:
    mesh("Container20", sx, sy, -320, 0 if sx != 15125 else 90, "Container_Green", "SeaStep")   # fallen in -> climb back
light(17000, -1100, 600, SODIUM, 60, 1500, "Main_Quay")
checkpoint(18800, -1100, 10, 5)

# ================================================================================================
# F1 · Escape pier (boss arena) x 19000..23400, y -2600..400: front deck, middle crates, toppled containers at the
# back (phase-2 high ground), fuel drums along the edges, the boat (L2) moored at the north side of the end.
set_zone("F_Pier", "F1_Pier")
for x in range(19200, 23201, 400):
    for y in range(-2400, 201, 400):
        mesh("Pier_400", x, y, 0, 0, None, "PierDeck")
# Gatehouse at the entry (fallback): two walls, a low window.
wall_x(19200, 19400, -200)
wall_x(19400, 19800, -200, h=100, piece="Gatehouse_Window")
wall_x(19800, 20000, -200)
wall_y(-200, 400, 20025)
mesh("Container20", 21000, -2300, 0, 0, "Container_Red", "Crates")
mesh("Container20", 20500, 0, 0, 0, "Container_Blue", "Crates")
for i, (bx, by) in enumerate([(20800, -800), (21600, -1400)]):
    mesh("Barrel", bx, by, 0, i * 25, None, "Barrel")
mesh("Container20", 22400, -2000, 0, 20, "Container_Orange", "Toppled_Cover")
mesh("Container20", 22800, 0, 0, -35, "Container_Green", "Toppled_Cover")
stack(23000, -1100, 2, 90, True, 1)                 # Malik phase-2 high ground
mesh("Container20", 22650, -1100, 0, 90, "Container_Red", "HighGround_Step", scale=(0.5, 1, 1))
for i, (bx, by) in enumerate([(19800, -2450), (21000, 250), (22000, -2450), (23200, 250)]):
    mesh("Barrel", bx, by, 0, i * 25, None, "FuelDrum")
mesh("Container40", 22600, 900, -150, 0, "Container_Blue", "EscapeBoat_StandIn", scale=(1.0, 1.2, 0.6))
light(22600, 900, 400, ORANGE, 120, 2200, "Boat_Orange")
light(23100, 900, 250, ORANGE, 60, 1200, "Boat_DeckLight")
for (sx, sy) in [(21000, -2725), (21000, 525)]:
    mesh("Container20", sx, sy, -320, 0, "Container_Green", "SeaStep")
checkpoint(19350, -1100, 10, 6, boss=True)           # start of the Malik fight (GDD 4.15: every boss fight)
malik = eas.spawn_actor_from_class(unreal.load_asset("/Game/Aegis/Characters/Bosses/Malik/BP_Boss_Malik").generated_class(), unreal.Vector(21800, -1100, 120), unreal.Rotator(0, 0, 180))
tag(malik, "F1_Pier_Boss_Malik", "Gameplay")
main_light(19000, -1100, 700, "PierEntrance")
light(21200, -1100, 800, RED, 120, 2200, "Pier_Red")
arena(DA_PIER, (19700, -1100, 200), (300, 1400, 300),
      [(22400, -800, 0), (21800, -2300, 0), (21800, 150, 0), (23000, -400, 0)],
      "Boss_StandIn", entry=(19300, -1100, 0), fallback=(19500, 100, 0))
# F2 · Helipad at the far end of the pier, past the boat (jetty x 23400..25000).
set_zone("F_Pier", "F2_Helipad")
for x in range(23600, 24801, 400):
    mesh("Pier_400", x, -1100, 0, 0, None, "Jetty")
for x in (25200, 25600, 26000):
    for y in (-1500, -1100, -700):
        mesh("Platform_400", x, y, 20, 0, None, "Helipad")
stack(25600, -1575, 2, 0, True, 2, 20)              # interrogation spot against a container wall
marker(25600, -1300, 100, "Placeholder_Interrogation_E_Hold_3Stages")
light(25600, -1100, 600, COLD, 60, 1200, "Helipad_Light")
marker(25600, -1000, 100, "Placeholder_Cinematic_EmreArrives_VuralMessage_LevelEnd")
# GDD §4.14: walking onto the helipad ends the chapter (report, then the next chapter / main menu).
chapter_exit = eas.spawn_actor_from_class(unreal.AegisChapterExit, unreal.Vector(25600, -1100, 220), unreal.Rotator(0, 0, 0))
chapter_exit.trigger.set_box_extent(unreal.Vector(620, 620, 220))
tag(chapter_exit, "F2_Helipad_ChapterExit", "Gameplay")

# ================================================================================================
# Atmosphere: moonlit storm, HDRI sky, fog, manual exposure, weather (rain + lightning every 20-40 s).
set_zone("Z_World", "W0_World")
moon = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000), unreal.Rotator(0, -35, 140))
mc = moon.get_component_by_class(unreal.DirectionalLightComponent)
mc.set_light_color(unreal.LinearColor(0.45, 0.55, 1.0, 1.0))
mc.set_intensity(0.35)
mc.set_editor_property("atmosphere_sun_light", True)
mc.set_editor_property("forward_shading_priority", 1)
tag(moon, "W0_Moon", "Lights")
sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 2500))
slc = sky.get_component_by_class(unreal.SkyLightComponent)
slc.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
slc.set_editor_property("cubemap", unreal.load_asset("/Game/Aegis/Environment/Port/Textures/T_HDRI_MoonlessGolf"))
slc.set_editor_property("intensity", 0.4)
slc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
tag(sky, "W0_SkyLight_HDRI", "Lights")
fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
fc.set_editor_property("fog_density", 0.03)
fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.02, 0.03, 0.05, 1))
fc.set_editor_property("enable_volumetric_fog", True)
tag(fog, "W0_HeightFog", "Lights")
ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
ppv.set_editor_property("unbound", True)
s = ppv.get_editor_property("settings")
s.set_editor_property("override_auto_exposure_method", True)
s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
s.set_editor_property("override_auto_exposure_bias", True)
s.set_editor_property("auto_exposure_bias", 10.0)
s.set_editor_property("override_bloom_intensity", True)
s.set_editor_property("bloom_intensity", 1.2)
ppv.set_editor_property("settings", s)
tag(ppv, "W0_PostProcess_Night", "Lights")
wc = eas.spawn_actor_from_class(unreal.AegisWeatherController, unreal.Vector(-6000, -3000, 0))
tag(wc, "W0_WeatherController", "Gameplay")
# Navmesh bounds per part of the port (brush 200 cm), so empty sea and roofs are not built.
for i, (cx, cy, cz, sx, sy, sz) in enumerate([(-11250, -500, 1000, 16500, 14000, 3000),     # bridge, descent, yard
                                              (1500, -3000, 1000, 10000, 9000, 3000),       # T1, maze
                                              (10750, -500, 250, 9500, 9000, 2500),         # customs, dock, office
                                              (20750, -750, 0, 11500, 4500, 2000)]):        # quay, pier, helipad
    nav = eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(cx, cy, cz))
    nav.set_actor_scale3d(unreal.Vector(sx / 200, sy / 200, sz / 200))
    tag(nav, "W0_NavMeshBounds_%d" % i, "Gameplay")
# Dynamic navmesh: PIE got an empty static navmesh copy (10.12.2026); the game builds it at start instead (doors later).
for rn in [a for a in eas.get_all_level_actors() if isinstance(a, unreal.RecastNavMesh)]:
    rn.set_editor_property("runtime_generation", unreal.RuntimeGenerationType.DYNAMIC)

les.save_current_level()
print("BUILT:", LEVEL, count)
