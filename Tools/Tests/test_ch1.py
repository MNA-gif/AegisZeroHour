# GDD §7.1 Chapter 1 "Rusty Rain" · PIE test for L_Ch1_RustyRain (built by Tools/Env/build_ch1_rusty_rain.py).
# Plays the tutorial descent with real input (12 m drop -> shock wave, slide under the pipes, double jumps onto the
# container walls, jump + dash over the gap), then checks the level content, the Storm chain (guard sees the player ->
# zone Combat -> yard arena), the maze / customs / pier arena starts, the filled-in dry dock and the weather.
#
# How to run (PIE on L_Ch1_RustyRain, started at the bridge):
#   exec(open(r"<project>/Tools/Tests/test_ch1.py", encoding="utf-8").read())
# Results: Saved/Tests/ch1_results.txt and builtins.aegis_ch1_results.

import unreal, builtins, math, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "ch1_results.txt")
AS = unreal.AegisArenaState
V = unreal.Vector
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


class Ctx:
    def __init__(self):
        w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.world = w
        self.pc = unreal.GameplayStatics.get_player_controller(w, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.cmc = self.pawn.get_component_by_class(unreal.AegisCharacterMovementComponent)
        self.capsule = self.pawn.get_component_by_class(unreal.CapsuleComponent)
        self.shockwaves = []
        self.cmc.on_landing_shockwave.add_callable(lambda loc, r, slam: self.shockwaves.append((self.now(), loc.z)))
        self.labels = {}
        for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
            self.labels[a.get_actor_label()] = a

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def loc(self): return self.pawn.get_actor_location()
    def feet(self): return self.loc().z - self.capsule.get_scaled_capsule_half_height()
    def move(self): IS.inject_action(I + "IA_Move", 0.0, 1.0, 0.0)
    def tap(self, action): IS.inject_action(I + action, 1.0)

    def place(self, x, y, z_feet, yaw):
        self.pawn.set_actor_location(unreal.Vector(x, y, z_feet + self.capsule.get_scaled_capsule_half_height() + 2), False, True)
        self.cmc.stop_movement_immediately()
        self.pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw))

    def of(self, cls):
        return list(unreal.GameplayStatics.get_all_actors_of_class(self.world, cls))

    def find(self, part):
        return [a for l, a in self.labels.items() if part in l]

    def top_z(self, x, y, z_from=2000.0, z_to=-1000.0):
        hit = unreal.SystemLibrary.line_trace_single(self.world, unreal.Vector(x, y, z_from), unreal.Vector(x, y, z_to),
                                                     unreal.TraceTypeQuery.ECC_VISIBILITY, False, [self.pawn] + self.of(unreal.AegisEnemyBase),
                                                     unreal.DrawDebugTrace.NONE, True)   # geometry only (guards patrol there)
        if hit is None:
            return None
        b = hit.to_tuple()          # (blocking_hit, initial_overlap, time, distance, location, impact_point, ...)
        return round(b[5].z, 1) if b[0] else None


def wait(c, seconds, each=None):
    t0 = c.now()
    while c.now() - t0 < seconds:
        if each: each()
        yield


def until(c, fn, timeout, each=None):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        if each: each()
        yield


def director(c, label):
    d = c.find(label)
    return d[0] if d else None


# ------------------------------------------------------------------ scenarios

def s_content(c):
    yield
    dirs = c.of(unreal.AegisArenaDirector)
    zones = c.of(unreal.AegisAlarmZone)
    stashes = c.of(unreal.AegisStash)
    fuses = c.of(unreal.AegisFuseBox)
    enemies = [e for e in c.of(unreal.AegisEnemyBase) if not e.get_actor_label().startswith("F1_Pier_Boss_")]   # + Captain Malik (boss)
    check("5 arenas, 2 alarm zones, 16 placed enemies (+ the boss; 4 in the freight station, 23.12.2026)",
          len(dirs) == 5 and len(zones) == 2 and len(enemies) == 16,
          "arenas %d, zones %d (members %s), enemies %d" % (len(dirs), len(zones), [len(z.get_members()) for z in zones], len(enemies)))
    kit = [s for s in stashes if "StartKit" in s.get_actor_label()]   # chapter-start bench kit (Nebil 12.12.2026), outside the GDD stash budget
    stashes = [s for s in stashes if s not in kit]
    nano = sum(s.get_editor_property("units") for s in stashes if s.get_editor_property("resource") == unreal.AegisResourceType.NANO_ALLOY)
    bio = sum(s.get_editor_property("units") for s in stashes if s.get_editor_property("resource") == unreal.AegisResourceType.BIO_POLYMER)
    hidden = sum(1 for s in stashes if s.get_editor_property("route") != unreal.AegisStashRoute.STORM)
    check("Stashes match the chapter 1 budget (GDD §4.12: stash part ~4.0 Nano / ~3.2 Bio, >= 60 % hidden)",
          nano == 4 and bio == 3 and hidden / max(1, len(stashes)) >= 0.6,
          "Nano %d, Bio %d, hidden %d of %d" % (nano, bio, hidden, len(stashes)))
    linked = all(len(f.get_editor_property("light_volumes")) == 1 and len(f.get_editor_property("lights")) >= 2 for f in fuses)
    check("2 fuse boxes in the yard, each darkens one light volume and at least 2 lamps", len(fuses) == 2 and linked, "fuse boxes %d" % len(fuses))
    yard = director(c, "B1_Yard_Storm_Director")
    zb = director(c, "B1_Yard_AlarmZone")
    dock = director(c, "E1_Drydock_Storm_Director")
    ze = director(c, "E1_Drydock_AlarmZone")
    check("Alarm zones start their Storm arenas (yard, dry dock)",
          zb.get_editor_property("storm_arena") == yard and ze.get_editor_property("storm_arena") == dock, "ok")
    wcs = c.of(unreal.AegisWeatherController)
    mpc = unreal.load_asset("/Game/Aegis/Environment/Weather/MPC_Weather")
    wet = unreal.MaterialLibrary.get_scalar_parameter_value(c.world, mpc, "Wetness")
    check("Weather: rain running, wetness 1, lightning in 20-40 s",
          len(wcs) == 1 and unreal.AegisAirComponent.get(c.world).get_layers() >= 3 and unreal.AegisAirComponent.get(c.world).get_amount() > 0.9 and abs(wet - 1.0) < 0.01 and 20 <= wcs[0].get_next_lightning_time() <= 41,
          "rain %.2f, wetness %.2f, next lightning at %.1f s" % (unreal.AegisAirComponent.get(c.world).get_amount(), wet, wcs[0].get_next_lightning_time()))


def s_tutorial(c):
    # Start on the bridge (x -18000..-14000, y 4000), run off the broken east end (12 m drop).
    c.place(-14800, 4000, 1200, 0)
    yield from wait(c, 0.2)
    n0 = len(c.shockwaves)
    yield from until(c, lambda: len(c.shockwaves) > n0, 6.0, c.move)
    landed = len(c.shockwaves) > n0
    check("12 m drop from the bridge gives the landing shock wave (GDD §7.1: 12 m leap -> shock wave)",
          landed and c.feet() < 30, "shock wave %s, feet %.0f, x %.0f" % (landed, c.feet(), c.loc().x))
    # The lane turns south (v2): slide under the pipe racks at y 700 (130 cm gap).
    c.place(-10400, 1700, 0, -90)
    yield from wait(c, 0.2)
    yield from until(c, lambda: c.loc().y < 1200, 3.0, c.move)
    stand = c.capsule.get_scaled_capsule_half_height() * 2
    blocked_standing = c.top_z(-10400, 700, 1000, 0) is not None
    min_feet = [999.0]

    def slide_step():
        c.move(); IS.inject_action(I + "IA_Slide", 1.0)
        min_feet[0] = min(min_feet[0], c.feet())
    yield from until(c, lambda: c.loc().y < 500, 3.0, slide_step)
    passed = c.loc().y < 500
    check("Slide under the pipe racks (standing capsule %.0f cm does not fit the 130 cm gap)" % stand,
          passed and blocked_standing and stand > 130 and min_feet[0] < 40, "y %.0f, feet min %.0f" % (c.loc().y, min_feet[0]))
    yield from wait(c, 0.3, c.move)
    # The 400 cm block at y -425..-175: a plain run (mantle only) must NOT get up.
    yield from until(c, lambda: c.loc().y < 0, 2.0, c.move)
    yield from wait(c, 1.0, c.move)
    blocked = c.feet() < 300
    check("A plain run + automatic mantle does not climb the 400 cm block", blocked, "feet %.0f, y %.0f" % (c.feet(), c.loc().y))
    # Back off and double jump onto it.
    c.place(-10400, 200, 0, -90)
    yield from wait(c, 0.2)
    yield from until(c, lambda: c.loc().y < -20, 2.0, c.move)
    c.tap("IA_Jump")
    yield from until(c, lambda: c.cmc.get_editor_property("velocity").z > 100, 0.5, c.move)   # first jump has left the ground
    yield from until(c, lambda: c.cmc.get_editor_property("velocity").z < 60, 1.0, c.move)    # near its top
    c.tap("IA_Jump")
    yield from until(c, lambda: c.feet() > 390 and c.loc().y < -200 and c.cmc.is_moving_on_ground(), 3.0, c.move)
    on2 = c.feet() > 390
    check("Double jump (+ mantle) onto the 400 cm block", on2, "feet %.0f, y %.0f" % (c.feet(), c.loc().y))
    # Jump + dash over the 600 cm gap (y -425..-1025) to the next block.
    yield from until(c, lambda: c.loc().y < -370, 2.0, c.move)
    c.tap("IA_Jump")
    yield from wait(c, 0.25, c.move)
    c.tap("IA_Dash")
    low = [999.0]

    def over_gap():
        c.move()
        if -1025 < c.loc().y < -425:
            low[0] = min(low[0], c.feet())
    yield from until(c, lambda: c.loc().y < -1100, 3.0, over_gap)
    check("Jump + dash crosses the 600 cm gap without falling in (dash 750 cm)",
          c.loc().y < -1100 and low[0] > 300, "lowest over the gap %.0f, y %.0f" % (low[0], c.loc().y))
    yield from until(c, lambda: c.loc().y < -1750 and c.cmc.is_moving_on_ground(), 4.0, c.move)
    check("Tutorial lane leads on to the first guards (y < -1750 on the ground)",
          c.loc().y < -1750 and c.feet() < 30, "y %.0f, feet %.0f" % (c.loc().y, c.feet()))
    gap_step = c.top_z(-9950, -725)
    check("A fallen player can climb out of the dash gap (1-high step, 250 cm)", gap_step is not None and abs(gap_step - 250) < 10,
          "step top %s" % gap_step)
    guards = [e for e in c.of(unreal.AegisEnemyBase) if "Guard_Idle" in e.get_actor_label()]
    facing = all(abs(e.get_actor_rotation().yaw + 90) < 20 for e in guards)
    check("2 first guards stand with their backs to the lane (first takedown)", len(guards) == 2 and facing,
          "%s" % [(round(e.get_actor_location().y), round(e.get_actor_rotation().yaw)) for e in guards])


def s_shadow_geometry(c):
    yield
    tunnel_roof = c.top_z(-5000, -1000)
    walk = c.top_z(-6600, -2000)
    step = c.top_z(-7800, -2400)
    cabin = c.top_z(-4300, -2000)
    check("Shadow route: covered tunnel (roof 420), walkway 500 reached from a 250 step, cabin 750",
          tunnel_roof and abs(tunnel_roof - 420) < 10 and walk and abs(walk - 500) < 10 and step and abs(step - 250) < 10
          and cabin and abs(cabin - 750) < 10,
          "roof %s, walkway %s, step %s, cabin %s" % (tunnel_roof, walk, step, cabin))
    # The dry dock pit was filled in (20.12.2026, Nebil: it trapped players): its floor is level with the quay and the
    # hull containers / old exit steps stand on it as cover and 2-step towers (250 -> 500).
    floor = c.top_z(11600, -500)
    s1, s2 = c.top_z(12200, 950), c.top_z(12200, 1250)
    w1, w2 = c.top_z(10900, -2350), c.top_z(10300, -2350)
    check("Dry dock is filled: floor level with the quay (0), stair towers 250 / 500 on two sides",
          floor is not None and abs(floor) < 10 and s1 and abs(s1 - 250) < 10 and s2 and abs(s2 - 500) < 10
          and w1 and abs(w1 - 250) < 10 and w2 and abs(w2 - 500) < 10,
          "floor %s, NE steps %s / %s, SW steps %s / %s" % (floor, s1, s2, w1, w2))
    cat, hull = c.top_z(9925, 100), c.top_z(10500, -100)
    check("Overlook catwalk at 250, the hull top (lookout) at 500",
          cat and abs(cat - 250) < 10 and hull and abs(hull - 500) < 10, "catwalk %s, hull %s" % (cat, hull))


def s_storm(c):
    c.console("aegis.God 1")
    yard = director(c, "B1_Yard_Storm_Director")
    zb = director(c, "B1_Yard_AlarmZone")
    c.place(-4700, -2600, 0, 0)      # 8 m in front of a gate guard, in a lit area
    yield from until(c, lambda: zb.get_zone_state() == unreal.AegisAlarmState.COMBAT, 25.0)
    combat = zb.get_zone_state() == unreal.AegisAlarmState.COMBAT
    yield from until(c, lambda: yard.get_state() == AS.ACTIVE, 3.0)
    check("Storm: the gate guard sees the player -> yard zone Combat -> yard arena starts",
          combat and yard.get_state() == AS.ACTIVE, "zone %s, arena %s" % (zb.get_zone_state(), yard.get_state()))
    yield from wait(c, 4.0)
    check("Yard arena wave 1 sends enemies (GDD: 2 waves, ~12, Glass Cannons)",
          yard.get_alive_count() > 0, "alive %d, wave %d of %d" % (yard.get_alive_count(), yard.get_current_wave() + 1, yard.get_wave_count()))
    c.console("aegis.Arena.Skip")
    yield from wait(c, 0.5)


def arena_start(c, label, x, y, yaw, name, z=0.0):
    d = director(c, label)
    c.place(x, y, z, yaw)
    yield from until(c, lambda: d.get_state() == AS.ACTIVE, 4.0, c.move)
    ok = d.get_state() == AS.ACTIVE
    yield from wait(c, 3.0)
    alive = d.get_alive_enemies()
    names = sorted(set(e.get_class().get_name().replace("BP_Enemy_", "").replace("_C", "") for e in alive))
    check("%s arena starts when the player walks in" % name, ok, "state %s, alive %d %s" % (d.get_state(), len(alive), names))
    c.console("aegis.Arena.Skip")
    yield from wait(c, 0.5)
    return names


def s_arenas(c):
    names = yield from arena_start(c, "C2_Plaza_Arena_Director", 600, -1700, 0, "Container Maze (crane plaza)")
    check("Maze wave 1 has the Support (Technician) intro", "Support" in names, "%s" % names)
    yield from arena_start(c, "D2_Glass_Chrono_Director", 7300, -3700, 0, "Customs (4 behind the glass)", -250)
    yield from arena_start(c, "F1_Pier_Boss_StandIn_Director", 18600, -1100, 0, "Pier boss stand-in")


def s_patrol(c):
    # GDD §4.9 Hidden: guards with an AAegisPatrolRoute walk it while calm; guards without one stay at their post.
    c.place(-17600, 4000, 1200, 0)          # on the bridge, far from every guard
    guards = [e for e in c.of(unreal.AegisEnemyBase) if e.get_actor_label().startswith(("A2_", "B1_", "B3_", "E1_"))]
    start = {g: g.get_actor_location() for g in guards}
    moved = {g: 0.0 for g in guards}
    low_z = {g: 99999.0 for g in guards}

    def track():
        for g in guards:
            l = g.get_actor_location()
            moved[g] = max(moved[g], (l - start[g]).length())
            low_z[g] = min(low_z[g], l.z)
    yield from wait(c, 20.0, track)
    routed = [g for g in guards if g.get_editor_property("patrol_route")]
    still = [g for g in guards if not g.get_editor_property("patrol_route")]
    bad = []
    for g in routed:
        stops = g.get_controller().get_patrol_stops_reached() if g.get_controller() else -1
        calm = g.get_detection().get_alarm_state() == unreal.AegisAlarmState.HIDDEN
        if moved[g] < 400 or stops < 1 or not calm:
            bad.append("%s moved %.0f stops %d calm %s" % (g.get_actor_label(), moved[g], stops, calm))
    check("Guards with a patrol route walk it while calm (moved > 4 m, >= 1 stop reached in 20 s)",
          len(routed) == 7 and not bad, "routed %d, failing %s" % (len(routed), bad))
    walk = [g for g in routed if "Walkway" in g.get_actor_label()]
    check("The crane walkway guard stays up on the walkway (z 500)",
          walk and low_z[walk[0]] > 550, "lowest actor z %.0f" % (low_z[walk[0]] if walk else -1))
    drift = [(g.get_actor_label(), round(moved[g])) for g in still if moved[g] > 100]
    check("Guards without a route stay at their post", not drift, "%d still, drifted %s" % (len(still), drift))


def s_high_ground(c):
    # Ranged lookouts hold the high spots; a melee enemy on a ledge with no navmesh way down jumps to the player.
    lk = {g.get_actor_label(): g for g in c.of(unreal.AegisEnemyBase) if "Lookout" in g.get_actor_label()}
    walk = [g for l, g in lk.items() if "Walkway" in l]
    hull = [g for l, g in lk.items() if "Hull" in l]
    crane = [g for l, g in lk.items() if "Crane" in l]
    check("All 4 lookouts (walkway, yard stack, hull, dock crane) are Glass Cannons standing on their high spots",
          len(lk) == 4 and walk and hull and crane and all("GlassCannon" in g.get_class().get_name() for g in lk.values())
          and walk[0].get_actor_location().z > 550 and hull[0].get_actor_location().z > 550
          and crane[0].get_actor_location().z > 800,
          "walkway z %.0f, hull z %.0f" % (walk[0].get_actor_location().z if walk else -1, hull[0].get_actor_location().z if hull else -1))
    c.console("aegis.God 1")
    # Python cannot spawn into the PIE world: borrow a gate guard (Rusher) and put it on the crane walkway.
    r = [g for g in c.of(unreal.AegisEnemyBase) if "Gate_Guard" in g.get_actor_label()][0]
    r.get_controller().stop_movement()
    r.set_actor_location(unreal.Vector(-6600, -2000, 600), False, True)
    c.place(-6600, -2800, 0, 90)                    # in the yard below the walkway, 5 m below the Rusher
    yield from wait(c, 0.5)
    r.get_controller().set_target(c.pawn)
    # The walkway has no rails (v2 deck plates), so the Rusher may also just run off the edge: both count as getting down.
    yield from until(c, lambda: r.get_actor_location().z < 200, 8.0)
    drops = r.get_controller().get_ledge_drops()
    # Down on the yard it either attacks (melee token) or waits at HoldDistance while others hold the tokens
    # (the sighting also starts the yard arena): both mean it is no longer stuck up on the ledge.
    near = r.get_editor_property("enemy_data").get_editor_property("hold_distance") + 50
    track, last = [], [-9.0]
    def close():
        if c.now() - last[0] > 0.5:
            last[0] = c.now()
            p, v, ai = r.get_actor_location(), r.get_velocity(), r.get_controller()
            track.append("(%d,%d,%d v%d %s)" % (p.x, p.y, p.z, v.length(), str(ai.get_move_status()).split(".")[-1].split(":")[0]))
        return (r.get_actor_location() - c.loc()).length() < near
    yield from until(c, close, 20.0)              # the way round over the yard ramp is about 70 m (~11 s at full run)
    dist = (r.get_actor_location() - c.loc()).length()
    check("A melee enemy on the crane walkway gets down to the player below (attack range or hold distance, not stuck)",
          r.get_actor_location().z < 200 and dist < near,
          "limit %.0f, ledge drops %d, enemy at %s, player at %s, distance %.0f" % (near, drops, [round(v) for v in (r.get_actor_location().x, r.get_actor_location().y, r.get_actor_location().z)], [round(c.loc().x), round(c.loc().y)], dist)
          + ("" if dist < near else " track " + " ".join(track)))
    r.destroy_actor()
    r.destroy_actor()                               # the borrowed guard would chase the player through later scenarios
    c.console("aegis.God 0")


# LDD v2 §7 readability checklist items 4-7, measured in the level.
ARENAS = [("B1_Yard_Storm", "Yard"), ("C2_Plaza_Arena", "Maze plaza"), ("D2_Glass_Chrono", "Customs"),
          ("F1_Pier_Boss_StandIn", "Pier")]
CRITICAL_PATH = [(-12000, 4000), (-10400, 2000), (-10400, -3600), (-9200, -3600), (-7000, -3600), (-5000, -2700),
                 (-3550, -2800), (-1550, -2800), (-1000, -2900), (-250, -2900), (-250, -1900), (1350, -1900),
                 (2450, -2800), (3650, -3700), (6450, -3700), (9250, -3700), (9250, -2600), (9925, -2600),
                 (9925, 1800), (9850, 2600), (12800, 2600), (12800, -1000), (14700, -1000), (15000, -1000),
                 (19000, -1100), (23400, -1100), (25600, -1100)]


def sight(c, a, b, ignore):
    """True if nothing blocks the line a -> b (a hit in the last 300 cm counts as seeing the target)."""
    hit = unreal.SystemLibrary.line_trace_single(c.world, a, b, unreal.TraceTypeQuery.ECC_VISIBILITY, False, ignore,
                                                 unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit else None
    return (not t) or (not t[0]) or (b - t[5]).length() < 300


def s_readability(c):
    yield
    ignore = [c.pawn] + c.of(unreal.AegisEnemyBase)
    hidden, far = [], []
    for base, name in ARENAS:
        d = director(c, base + "_Director")
        entry = director(c, base + "_Entry").get_actor_location()
        fb = director(c, base + "_Fallback").get_actor_location()
        eye = entry + unreal.Vector(0, 0, 170)
        for p in d.get_editor_property("spawn_points"):
            s = p.get_actor_location()
            behind = s.x < entry.x - 100            # every arena is entered going east (+X)
            if behind or not sight(c, eye, s + unreal.Vector(0, 0, 100), ignore):
                hidden.append("%s %s%s" % (name, p.get_actor_label()[-8:], " behind" if behind else ""))
        dist = (fb - entry).length()
        if dist > 1500:
            far.append("%s %.0f" % (name, dist))
    check("Arena spawn points are in view from the arena entry and never behind it (LDD §7 item 4)", not hidden,
          "hidden %s" % hidden)
    check("Every arena has a fallback position within 15 m of its entry (LDD §7 item 5)", not far, "too far %s" % far)
    holes = []
    for (x0, y0), (x1, y1) in zip(CRITICAL_PATH, CRITICAL_PATH[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 200))
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            z = c.top_z(x, y, 4000, -2000)
            if z is None or z < -300:
                holes.append((round(x), round(y), z))
    check("No hole or accidental drop on the critical path, bridge landing -> helipad (LDD §7 item 6)", not holes,
          "%d samples below -300: %s" % (len(holes), holes[:6]))
    eye = unreal.Vector(-17600, 4000, 1370)
    marks = {"L1 crane beacon": "C2_Plaza_Crane_Beacon", "L2 boat": "F1_Pier_Boat_Orange", "L3 tanker": "B1_Yard_Tanker_Warning"}
    seen = {k: sight(c, eye, director(c, v).get_actor_location(), ignore) for k, v in marks.items()}
    check("Landmarks L1 / L2 / L3 are in view from the bridge start (LDD §7 item 7)", all(seen.values()), "%s" % seen)
    ns = unreal.NavigationSystemV1
    wet = [(x, y) for x, y in [(19590, -1518), (21000, -1000), (22000, 0), (18900, -500), (17000, -2500)]
           if ns.project_point_to_navigation(c.world, unreal.Vector(x, y, -300), None, None, unreal.Vector(50, 50, 80))]
    check("No navmesh in the sea or under the pier deck (enemies cannot walk there and get lost)", not wet, "nav at %s" % wet)
    open_ramps = []
    for r in [a for a in c.labels.values() if a.get_actor_label().find("Ramp") >= 0 and isinstance(a, unreal.StaticMeshActor)
              and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name() == "SM_Port_Ramp_600"]:
        o = r.get_actor_location()
        side = r.get_actor_rotation().yaw + 90.0
        dx, dy = math.cos(math.radians(side)) * 400, math.sin(math.radians(side)) * 400
        if sight(c, o + unreal.Vector(dx, dy, 60), o + unreal.Vector(-dx, -dy, 60), [c.pawn]):
            open_ramps.append(r.get_actor_label())
    check("Ramps are closed wedges: nobody can walk under one and get stuck (play-test bot found the T3 ramp)",
          not open_ramps, "open below %s" % open_ramps)


def s_pacing(c):
    """level-design skill (Pattern 2): the chapter's beat table (Tools/Levels/chapter_beats.py) passes the pacing rules
    and matches the built level (zones, arena directors, checkpoints)."""
    yield
    import importlib.util
    spec = importlib.util.spec_from_file_location("chapter_beats", os.path.join(PROJECT, "Tools", "Levels", "chapter_beats.py"))
    cb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cb)
    beats, allow = cb.CH1, cb.CH1_ALLOW
    raw = cb.pacing_problems(beats)
    left = [p for p in raw if p not in allow]
    check("Ch1 pacing: opens with a teach beat, at most %d spikes in a row, rest + checkpoint before the climax"
          % cb.MAX_HIGH_RUN, not left,
          "; ".join(left) or ("allowed: " + "; ".join("%s (%s)" % (p, allow[p]) for p in raw) if raw else "no problems"))
    labels = {a.get_actor_label() for a in c.of(unreal.Actor)}
    dirs = [d.get_actor_label() for d in c.of(unreal.AegisArenaDirector)]
    lp = cb.level_problems(beats, labels, dirs)
    check("Ch1 beat table matches the level: %d beats, %d arena directors, every zone and checkpoint exists"
          % (len(beats), len(dirs)), not lp, "; ".join(lp) or "ok")


def s_benches(c):
    """Workbenches (Nebil 20.12.2026): one at the chapter start and one before the boss, outside the boss start volume.
    Each one opens the mod menu when the player stands in front of it and holds Interact (Tools/Env/add_boss_benches.py)."""
    yield
    benches = c.of(unreal.AegisWorkbench)
    boss = [d for d in c.of(unreal.AegisArenaDirector) if d.get_actor_label() == "F1_Pier_Boss_StandIn_Director"][0]
    bo, be = boss.get_actor_bounds(False)
    before = [b for b in benches if "BeforeBoss" in b.get_actor_label()]
    bx = before[0].get_actor_location().x if before else None
    check("Ch1 has a workbench before the boss, outside the boss start volume (x < %d)" % (bo.x - be.x),
          len(benches) == 2 and bool(before) and bx < bo.x - be.x, "%d benches, before-boss x %s" % (len(benches), bx))
    for b in benches:
        o, e = b.get_actor_bounds(False)
        floor, p, spot = o.z - e.z, b.get_actor_location(), None
        for yaw in (0, 90, 180, 270):
            d = unreal.MathLibrary.get_forward_vector(unreal.Rotator(0, 0, yaw))
            x, y = p.x + d.x * (max(e.x, e.y) + 80), p.y + d.y * (max(e.x, e.y) + 80)
            hit = unreal.SystemLibrary.line_trace_single(c.world, V(x, y, floor + 150), V(x, y, floor - 100),
                                                         unreal.TraceTypeQuery.ECC_VISIBILITY, False, [c.pawn], unreal.DrawDebugTrace.NONE, True)
            if hit and abs(hit.to_tuple()[4].z - floor) < 20:
                spot = (x, y, yaw + 180)
                break
        if not spot:
            check("Workbench %s: free floor in front of it" % b.get_actor_label(), False, "no side with floor")
            continue
        c.place(spot[0], spot[1], floor, spot[2])
        for _ in range(3):
            yield
        cam = c.pc.player_camera_manager.get_camera_location()
        c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, o))
        for _ in range(3):
            yield
        c.pawn.start_interact()
        n = 0
        while not b.is_menu_open() and n < 300:
            n += 1
            yield
        opened = b.is_menu_open()
        b.close_menu()
        c.pawn.stop_interact()
        check("Workbench %s: hold Interact in front of it opens the mod menu" % b.get_actor_label(), opened,
              "open %s after %d frames, mesh %s" % (opened, n, b.get_component_by_class(unreal.StaticMeshComponent).static_mesh.get_name()))
        yield


def s_suppressor(c):
    """GDD §6 start weapon: Wraith with the temporary suppressor; V removes it. A suppressed shot in customs is not heard in
    the dry dock (500 cm), a loud one is (4000 cm): the customs fight must not alarm the dock by itself."""
    yield
    wp = c.pawn.get_weapon_inventory().get_current_weapon()
    starts = wp.is_suppressor_attached() and wp.is_suppressed()
    look = director(c, "E1_Drydock_Hull_Lookout")
    det = look.get_component_by_class(unreal.AegisDetectionComponent)
    c.place(9200, -3000, -250, 30)
    yield from wait(c, 0.3)
    n0 = det.get_noises_heard()
    yield from wait(c, 0.4, lambda: c.tap("IA_Fire"))
    quiet = det.get_noises_heard() == n0
    c.tap("IA_ToggleSuppressor")
    yield from wait(c, 0.3)
    off = not wp.is_suppressed()
    yield from wait(c, 0.4, lambda: c.tap("IA_Fire"))
    loud = det.get_noises_heard() > n0
    c.tap("IA_ToggleSuppressor")
    yield from wait(c, 0.3)
    check("Wraith starts with the suppressor, V removes it, a suppressed shot in customs is not heard by the dry dock lookout",
          starts and quiet and off and loud and wp.is_suppressed(),
          "starts %s, quiet %s, V off %s, loud heard %s, back on %s" % (starts, quiet, off, loud, wp.is_suppressed()))
    c.console("aegis.Arena.Skip")


def s_ducking(c):
    """GDD 18.10: the music steps back under a spoken line and comes back afterwards."""
    yield
    mu, sub = unreal.AegisMusicSubsystem.get(c.world), unreal.AegisSubtitleSubsystem.get(c.world)
    # The briefing speaks at the level start and the music still fades in: measure in a quiet moment at full volume.
    yield from until(c, lambda: not sub.is_voice_playing() and mu.get_voice_duck() <= 0.0 and mu.get_music_gain() > 0.95, 60.0)
    before = mu.get_music_gain()
    text = next(k for k in unreal.load_asset("/Game/Aegis/Audio/VO/DA_VoiceTable").get_editor_property("lines").keys() if sub.get_voice_duration(unreal.Text(k)) > 2.0)
    sub.push("Vural", unreal.Text(text), 3.0)
    yield from wait(c, 1.2)
    under, duck, voice = mu.get_music_gain(), mu.get_voice_duck(), sub.is_voice_playing()
    check("Music goes down to about a third while a line is spoken (GDD 18.10)", mu.is_music_playing() and voice and duck > 0.95 and before > 0.0 and under < before * 0.45,
          "music %s, gain %.2f -> %.2f, duck %.2f, voice %s" % (mu.is_music_playing(), before, under, duck, voice))
    t0 = c.now()
    while (sub.is_voice_playing() or mu.get_voice_duck() > 0.0) and c.now() - t0 < 20.0:
        yield
    check("Music comes back after the line", mu.get_music_gain() > before * 0.9, "gain %.2f" % mu.get_music_gain())


SCENARIOS = [s_content, s_ducking, s_pacing, s_benches, s_readability, s_patrol, s_high_ground, s_tutorial, s_shadow_geometry, s_storm, s_arenas, s_suppressor]
if getattr(builtins, "aegis_ch1_only", None):       # quick re-run of single scenarios: builtins.aegis_ch1_only = ["s_high_ground"]
    SCENARIOS = [s for s in SCENARIOS if s.__name__ in builtins.aegis_ch1_only]


def scenario(c):
    yield
    for s in SCENARIOS:
        try:
            yield from s(c)
        except Exception:
            import traceback
            RESULTS.append(("FAIL", s.__name__ + " crashed", traceback.format_exc().replace("\n", " | ")))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.God 0")
        unreal.PerformanceService.set_background_throttling(True)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines = ["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed)]
        with open(OUT, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        state["done"] = True

    def tick(dt):
        if state["done"]:
            return
        try:
            next(state["gen"])
        except StopIteration:
            finish()
        except Exception:
            import traceback
            RESULTS.append(("FAIL", "crashed", traceback.format_exc().replace("\n", " | "))); finish()

    state["handle"] = unreal.register_slate_post_tick_callback(tick)
    builtins.aegis_ch1_results = RESULTS
    print("ch1 test started ->", OUT)


run()
