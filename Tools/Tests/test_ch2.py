# GDD §7.2 Chapter 2 "White Silence" · PIE test for L_Ch2_WhiteSilence (Tools/Env/build_ch2_white_silence.py).
# Checks the level content, the start kit (Breacher), the shaft elevator ride, the invisible walls and the KillZ respawn,
# Emre's hack door, nitrogen tanks (bullet burst, freeze, player slow, slide-kick shatter), breakable ice walls, the
# turbines, and the Frost yard (wake, laser grid per terminal, cold aura vs heat vent, phase 3 fog, Kodiak after Frost,
# the flight-log lines and the chapter exit).
#
# How to run: suite "ch2" in Tools/Tests/run_suites.py (starts PIE in the cargo plane), or by hand in PIE:
#   exec(open(r"<project>/Tools/Tests/test_ch2.py", encoding="utf-8").read())
# Results: Saved/Tests/ch2_results.txt

import unreal, builtins, math, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
V = unreal.Vector
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "ch2_results.txt")
AS = unreal.AegisArenaState
Z = -2400.0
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
        self.labels = {}
        for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
            self.labels[a.get_actor_label()] = a

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def loc(self): return self.pawn.get_actor_location()
    def feet(self): return self.loc().z - self.capsule.get_scaled_capsule_half_height()
    def tap(self, action): IS.inject_action(I + action, 1.0)

    def move(self, x=0.0, y=1.0): IS.inject_action(I + "IA_Move", x, y, 0.0)

    def place(self, x, y, z_feet, yaw, pitch=0.0):
        self.pawn.set_actor_location(V(x, y, z_feet + self.capsule.get_scaled_capsule_half_height() + 2), False, True)
        self.cmc.stop_movement_immediately()
        self.pc.set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))

    def aim_at(self, target):
        cam = self.pc.player_camera_manager.get_camera_location()
        self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, target))

    def of(self, cls):
        return list(unreal.GameplayStatics.get_all_actors_of_class(self.world, cls))

    def find(self, part):
        return [a for l, a in self.labels.items() if part in l]

    def one(self, part):
        f = self.find(part)
        return f[0] if f else None

    def blocked(self, a, b):
        hit = unreal.SystemLibrary.line_trace_single(self.world, a, b, unreal.TraceTypeQuery.ECC_VISIBILITY, False,
                                                     [self.pawn] + self.of(unreal.AegisEnemyBase), unreal.DrawDebugTrace.NONE, True)
        return bool(hit and hit.to_tuple()[0])

    def weapons(self):
        return [str(n) for n in self.pawn.get_weapon_inventory().get_weapon_ids()]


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


def pulse_fire(c):
    """Semi-automatic weapons fire on a press: alternate pressed / released frames."""
    c.flip = not getattr(c, "flip", False)
    IS.inject_action(I + "IA_Fire", 1.0 if c.flip else 0.0)


def emre(c):
    e = c.of(unreal.AegisCompanion)
    return e[0] if e else None


def hack(c, terminal, stand):
    """Player and Emre next to a terminal; Emre hacks (enemies frozen so nothing blocks it)."""
    c.place(stand[0], stand[1], stand[2], 0)
    yield from wait(c, 0.3)
    c.console("aegis.Arena.Skip")             # a hold arena may start here: its enemies in Combat pause the hack (by design)
    yield from wait(c, 0.3)
    e = emre(c)
    if e:
        tl = terminal.get_actor_location()
        e.set_actor_location(V(tl.x - 150, tl.y, tl.z + 100), False, True)
    yield from until(c, lambda: terminal.is_done(), 8.0)
    if not terminal.is_done():
        RESULTS.append(("INFO", "hack not done at " + terminal.get_actor_label(), "blocked %s, progress %.2f, emre at %s"
                        % (terminal.is_blocked(), terminal.get_progress(), e and e.get_actor_location())))


# ------------------------------------------------------------------ scenarios

def s_content(c):
    yield
    counts = {
        "arena directors": (len(c.of(unreal.AegisArenaDirector)), 5),
        "checkpoints": (len(c.of(unreal.AegisCheckpoint)), 5),
        "chapter exit": (len(c.of(unreal.AegisChapterExit)), 1),
        "nitrogen tanks": (len(c.of(unreal.AegisNitrogenTank)), 11),
        "hack barriers": (len(c.of(unreal.AegisHackBarrier)), 2),
        "turbines": (len(c.of(unreal.AegisRotatingHazard)), 4),
        "elevator": (len(c.of(unreal.AegisElevator)), 1),
        "frost arena": (len(c.of(unreal.AegisFrostArena)), 1),
        "weapon pickups": (len(c.of(unreal.AegisWeaponPickup)), 2),
        "hack terminals": (len(c.of(unreal.AegisHackTerminal)), 4),
        "ice walls": (len(c.find("_IceWall_")), 2),
    }
    bad = {k: v for k, v in counts.items() if v[0] != v[1]}
    check("Chapter 2 content: 5 arenas, 5 checkpoints, exit, 11 nitrogen tanks, door + laser grid, 4 turbines, elevator, "
          "Frost arena, 2 weapon pickups, 4 terminals, 2 ice walls", not bad, "wrong: %s" % bad if bad else "ok")
    stories = c.of(unreal.AegisStoryTrigger)
    check("GDD §7.2 lines are placed (first talk, duct, nitrogen hint, guard diary, evac terminal, ambush, flight logs)",
          len(stories) >= 7, "%d story triggers" % len(stories))
    cps = sorted(c.of(unreal.AegisCheckpoint), key=lambda a: a.get_actor_location().x)
    check("Checkpoint 1 is the chapter start (Zero Hour saves only there), checkpoint 5 starts the boss fight",
          cps[0].get_editor_property("chapter_start") and cps[-1].get_editor_property("boss_start"),
          "%s" % [(str(a.get_editor_property("checkpoint_id")), a.get_editor_property("chapter_start"), a.get_editor_property("boss_start")) for a in cps])
    boss = c.one("Z6_Boss_WardenFrost")
    check("Warden Frost is placed behind the laser line with his boss data", boss is not None and boss.get_boss() is not None
          and abs(boss.get_max_health() - boss.get_enemy_data().vitals.max_health) < 1 and boss.get_actor_location().x > 29500,
          "boss %s" % str(boss and (boss.get_max_health(), round(boss.get_actor_location().x))))


def s_start(c):
    yield from wait(c, 0.5)
    w = c.weapons()
    check("Start kit: the Breacher (GDD §7.2 main weapon) is in the inventory at the chapter start", "Breacher" in w, "%s" % w)
    first = c.one("T1_Story_FirstTalk")
    check("The first talk with Emre and Vural's briefing start in the cargo plane", first is not None and first.has_started(),
          "started %s" % (first and first.has_started()))
    e = emre(c)
    check("Emre is in the plane with his Tripo body", e is not None and "Emre" in str(e.get_component_by_class(unreal.SkeletalMeshComponent).skeletal_mesh_asset.get_name()),
          "%s" % (e and e.get_component_by_class(unreal.SkeletalMeshComponent).skeletal_mesh_asset.get_name()))


def s_bounds(c):
    c.console("aegis.God 1")
    cut = []
    for w in c.of(unreal.AegisPawnBlocker):
        o, e = w.get_actor_bounds(False)
        if w.actor_has_tag("MapEdge") and o.x + e.x > 18300 and o.x - e.x < 23700 and abs(o.y) - e.y < 1900:
            cut.append(w.get_actor_label())
    check("Map border: no invisible wall inside the turbine gallery (it would stop the jumps)", not cut, "%s" % cut)
    c.place(-6000, 4600, 0, 90)
    yield from wait(c, 2.5, lambda: c.move())
    check("Invisible wall: walking north off the snowfield stops at y 5000", c.loc().y < 5000 and c.feet() > -50,
          "y %.0f feet %.0f" % (c.loc().y, c.feet()))
    c.place(-3500, 2600, 0, 0)               # clear snow (an ice block of the glacier stands at y 3500)
    yield from wait(c, 2.5, lambda: c.move())
    check("Invisible wall: east of the snowfield beside the shaft is closed (no walking onto empty ground)",
          -3150 < c.loc().x < -3000 and c.feet() > -50, "x %.0f y %.0f feet %.0f" % (c.loc().x, c.loc().y, c.feet()))
    c.console("aegis.God 0")
    save = unreal.AegisSaveSubsystem.get(c.world)
    cp = save.get_checkpoint_id()
    c.place(21000, 1600, Z - 1700, 0)     # far under the turbine pit: a fall that would last for ever
    yield from until(c, lambda: c.pawn.is_dead(), 4.0)
    died = c.pawn.is_dead()
    yield from until(c, lambda: not c.pawn.is_dead(), 6.0)
    back = not c.pawn.is_dead() and c.feet() > Z - 100
    check("Falling below KillZ kills once and respawns (checkpoint %s or the chapter start), never an endless fall" % cp,
          died and back, "died %s, alive again %s at %s" % (died, not c.pawn.is_dead(), c.loc()))
    c.console("aegis.God 1")


def s_elevator(c):
    el = c.of(unreal.AegisElevator)[0]
    ambush = c.one("Z1_ShaftAmbush_Director")
    c.console("aegis.AI.Freeze 1")
    top = el.get_actor_location()
    c.place(top.x, top.y, top.z + 25, 0)
    yield from until(c, lambda: el.is_moving(), 4.0)
    moving = el.is_moving()
    yield from until(c, lambda: el.has_arrived(), 20.0)
    yield from wait(c, 0.5)
    rode = el.has_arrived() and abs(c.feet() - Z) < 80 and c.cmc.is_moving_on_ground()
    check("Elevator: stepping on starts the ride, the player rides it 24 m down to the shaft floor",
          moving and rode, "moving %s, arrived %s, feet %.0f" % (moving, el.has_arrived(), c.feet()))
    c.place(300, 0, Z, 0)
    yield from until(c, lambda: ambush.get_state() == AS.ACTIVE, 3.0)
    check("The shaft ambush (Breacher lesson) starts at the bottom", ambush.get_state() == AS.ACTIVE, "state %s" % ambush.get_state())
    c.console("aegis.Arena.Skip")
    yield from wait(c, 0.5)


def s_hack_door(c):
    door = c.one("Z2_HackDoor1")
    term = c.one("Z2_HackTerminal_Door1")
    shut = c.blocked(V(9700, 0, Z + 120), V(10400, 0, Z + 120))
    term.set_editor_property("hack_seconds", 1.5)
    yield from hack(c, term, (9600, 500, Z))
    yield from until(c, lambda: door.is_fully_open(), 3.0)
    yield from wait(c, 1.5)
    open_ = not c.blocked(V(9700, 0, Z + 120), V(10400, 0, Z + 120))
    check("Hack door #1: closed and bullet-proof until Emre finishes the terminal, then it opens",
          shut and term.is_done() and door.is_fully_open() and open_, "shut %s, hacked %s, open %s, clear %s" % (shut, term.is_done(), door.is_fully_open(), open_))


def s_nitrogen(c):
    c.console("aegis.AI.Freeze 0")
    tanks = sorted(c.of(unreal.AegisNitrogenTank), key=lambda t: t.get_actor_label())
    t0 = [t for t in tanks if t.get_actor_label().endswith("NitrogenTank_0")][0]
    t1 = [t for t in tanks if t.get_actor_label().endswith("NitrogenTank_1")][0]
    t3 = [t for t in tanks if t.get_actor_label().endswith("NitrogenTank_3")][0]
    # an Ice Breaker next to tank 0 (moved over from the tunnel patrol)
    breakers = [e for e in c.of(unreal.AegisEnemyBase) if "IceBreaker" in e.get_class().get_name() and not e.is_dead()]
    e = breakers[0]
    tl = t0.get_actor_location()
    e.set_actor_location(V(tl.x + 250, tl.y, Z + 100), False, True)
    e.get_movement_component().disable_movement()
    # 1) a Breacher shot bursts tank 0 and freezes him
    c.place(tl.x - 1200, tl.y, Z, 0)
    inv = c.pawn.get_weapon_inventory()
    for i in range(inv.get_weapon_count()):
        if str(inv.get_weapon_ids()[i]) == "Breacher":
            inv.equip_slot(i)
    yield from wait(c, 0.6)
    c.aim_at(V(tl.x, tl.y, Z + 120))
    yield from until(c, lambda: t0.has_burst(), 3.0, lambda: (c.aim_at(V(tl.x, tl.y, Z + 120)), pulse_fire(c)))
    yield from wait(c, 0.2)
    frozen = unreal.AegisFreezeComponent.is_enemy_frozen(e)
    check("A Breacher shot bursts a nitrogen tank and the enemy beside it freezes (GDD §7.2: 500 cm, 4 s)",
          t0.has_burst() and frozen and t0.get_last_frozen_count() >= 1, "burst %s, frozen %s, count %d" % (t0.has_burst(), frozen, t0.get_last_frozen_count()))
    # 2) slide kick into the frozen enemy = shatter (glory kill loot)
    n0 = unreal.AegisFreezeComponent.get_shatter_count()
    el = e.get_actor_location()
    c.place(el.x - 900, el.y, Z, 0)
    yield from wait(c, 0.2)

    def run_in():
        c.aim_at(V(el.x, el.y, Z + 90))
        c.move(0.0, 1.0)

    def slide():
        run_in()
        IS.inject_action(I + "IA_Slide", 1.0)
    yield from wait(c, 0.35, run_in)          # up to running speed first (a slide from standing is a crouch)
    yield from until(c, lambda: e.is_dead(), 2.5, slide)
    check("Slide kick into the frozen enemy shatters it at once (ice shards, glory kill loot)",
          e.is_dead() and unreal.AegisFreezeComponent.get_shatter_count() == n0 + 1,
          "dead %s, shatters %d -> %d" % (e.is_dead(), n0, unreal.AegisFreezeComponent.get_shatter_count()))
    yield from wait(c, 0.5)
    # 3) the player inside a burst is slowed to 50 % for 2 s, not frozen
    l1 = t1.get_actor_location()
    c.place(l1.x - 250, l1.y, Z, 0)
    yield from wait(c, 0.2)
    t1.burst()
    slowed = abs(c.pawn.get_editor_property("custom_time_dilation") - 0.5) < 0.01
    yield from wait(c, 2.6)
    back = abs(c.pawn.get_editor_property("custom_time_dilation") - 1.0) < 0.01
    check("Player in the nitrogen cloud: 50 %% slow for 2 s, then normal", slowed and back, "slowed %s, back %s" % (slowed, back))
    # 4) a ground slam on a frozen enemy shatters too
    if len(breakers) > 1:
        e2 = breakers[1]
        l3 = t3.get_actor_location()
        e2.set_actor_location(V(l3.x + 250, l3.y, Z + 100), False, True)
        e2.get_movement_component().disable_movement()
        t3.burst()
        yield from wait(c, 0.2)
        n1 = unreal.AegisFreezeComponent.get_shatter_count()
        c.place(l3.x + 250, l3.y + 150, Z + 700, 0, -80)
        yield from wait(c, 0.1)
        IS.inject_action(I + "IA_Slide", 1.0)
        yield from until(c, lambda: c.cmc.is_moving_on_ground(), 2.0, lambda: IS.inject_action(I + "IA_Slide", 1.0))
        yield from wait(c, 0.3)
        check("A ground slam next to a frozen enemy shatters it", e2.is_dead() and unreal.AegisFreezeComponent.get_shatter_count() > n1,
              "dead %s, shatters %d" % (e2.is_dead(), unreal.AegisFreezeComponent.get_shatter_count()))


def s_ice_and_turbines(c):
    ice = c.one("Z4_IceWall_0")
    il = ice.get_actor_location()
    c.place(il.x, il.y - 300, Z, 90)
    yield from wait(c, 0.4)
    yield from until(c, lambda: ice.is_broken(), 8.0, lambda: (c.aim_at(V(il.x, il.y, Z + 150)), pulse_fire(c)))
    check("The Breacher breaks the ice wall in front of the stash ledge", ice.is_broken() and ice.get_pieces_spawned() > 5,
          "broken %s, pieces %d, hp %.0f" % (ice.is_broken(), ice.get_pieces_spawned(), ice.get_health()))
    turbines = c.of(unreal.AegisRotatingHazard)
    a0 = [t.get_angle() for t in turbines]
    yield from wait(c, 1.0)
    a1 = [t.get_angle() for t in turbines]
    turning = all(abs(x - y) > 20 for x, y in zip(a0, a1))
    t = sorted(turbines, key=lambda a: a.get_actor_location().x)[0]
    tl = t.get_actor_location()
    hits0 = t.get_hits()
    c.cmc.set_movement_mode(unreal.MovementMode.MOVE_FLYING)
    c.place(tl.x, 0, Z + 20, 0)
    c.cmc.set_movement_mode(unreal.MovementMode.MOVE_FLYING)
    yield from until(c, lambda: t.get_hits() > hits0, 9.0, lambda: c.pawn.set_actor_location(V(tl.x, 0, Z + 110), False, True) if t.get_hits() == hits0 else None)
    check("Turbines turn (~48 deg/s) and a blade sweeping the gap hits and knocks the player off",
          turning and t.get_hits() > hits0, "turning %s, hits %d" % (turning, t.get_hits()))
    c.cmc.set_movement_mode(unreal.MovementMode.MOVE_FALLING)
    yield from wait(c, 0.5)


def s_frost(c):
    c.console("aegis.God 1")
    c.console("aegis.AI.Freeze 1")
    fa = c.of(unreal.AegisFrostArena)[0]
    boss = c.one("Z6_Boss_WardenFrost")
    grid = c.one("Z6_LaserGrid")
    c.place(25000, 0, Z, 0)
    yield from until(c, lambda: fa.is_alarm_on() and c.one("Z5_Story_EvacTerminal").has_started(), 2.0)   # both: the alarm may already be on from an earlier visit (s_benches)
    check("Kerem's pod: empty, the evac terminal line plays and the lights turn red", fa.is_alarm_on() and c.one("Z5_Story_EvacTerminal").has_started(),
          "alarm %s" % fa.is_alarm_on())
    c.place(27000, 0, Z, 0)
    yield from until(c, lambda: fa.is_boss_woken(), 2.0)
    check("Entering the yard wakes Frost behind the laser grid", fa.is_boss_woken() and boss.get_boss().is_engaged(),
          "woken %s, engaged %s" % (fa.is_boss_woken(), boss.get_boss().is_engaged()))
    blocked = c.blocked(V(29000, 0, Z + 150), V(30200, 0, Z + 150)) and c.blocked(V(29000, -2600, Z + 150), V(30200, -2600, Z + 150))
    check("The laser grid blocks bullets (Frost cannot be shot in phase 1)", blocked, "blocked %s" % blocked)
    terms = sorted(c.find("Z6_HackTerminal_Laser"), key=lambda a: a.get_actor_label())
    opened = []
    for t in terms:
        t.set_editor_property("hack_seconds", 1.0)
        tl = t.get_actor_location()
        yield from hack(c, t, (tl.x - 400, tl.y, Z))
        yield from wait(c, 0.3)
        opened.append(grid.get_open_count())
    yield from wait(c, 1.5)
    clear = not c.blocked(V(29000, 0, Z + 150), V(30200, 0, Z + 150))
    check("Each hacked terminal drops one laser strip (1, 2, 3), then the yard is open", opened == [1, 2, 3] and grid.is_fully_open() and clear,
          "open counts %s, clear %s" % (opened, clear))
    # cold aura and heat vents
    bl = boss.get_actor_location()
    c.place(bl.x - 600, bl.y, Z, 0)
    yield from wait(c, 0.3)
    aura = fa.is_player_in_cold_aura() and c.pawn.get_editor_property("custom_time_dilation") < 0.95
    boss.set_actor_location(V(31000, -3000, Z + 150), False, True)
    c.place(31000, -3700, Z + 10, 0)
    yield from wait(c, 0.3)
    vent = fa.is_player_on_heat_vent() and not fa.is_player_in_cold_aura()
    c.place(31000, -2400, Z, 0)
    yield from wait(c, 0.3)
    aura2 = fa.is_player_in_cold_aura()
    check("Cold aura near Frost slows the player; standing on a heat vent cancels it", aura and vent and aura2,
          "aura %s, vent %s, aura off-vent %s" % (aura, vent, aura2))
    # phase 3 storm
    g = boss.get_boss().get_damage_gate()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, boss, (boss.get_health() - 0.3 * boss.get_max_health()) / (g if g > 0 else 1.0), unreal.GameplayTag(), None)
    c.console("aegis.AI.Freeze 0")
    yield from until(c, lambda: boss.get_boss().get_phase_index() >= 2 and fa.get_storm_alpha() > 0.9, 8.0)
    check("Phase 3 Cryo Storm: below 35 %% the yard fills with fog", boss.get_boss().get_phase_index() >= 2 and fa.get_storm_alpha() > 0.9,
          "phase %d storm %.2f" % (boss.get_boss().get_phase_index(), fa.get_storm_alpha()))
    # defeat -> Kodiak, flight logs, fog lifts (AI unfrozen: a frozen boss clock never ends the phase transition)
    c.console("aegis.AI.Freeze 0")
    yield from wait(c, 2.0)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, boss, 1.0e6, unreal.GameplayTag(), None)
    yield from until(c, lambda: boss.is_dead(), 8.0, lambda: unreal.AegisDamageLibrary.apply_damage(c.pawn, boss, 1.0e6, unreal.GameplayTag(), None))
    kod = c.one("Z6_Weapon_Kodiak_FrostArmory")
    yield from until(c, lambda: kod.is_available(), 3.0)
    avail = kod.is_available()
    kl = kod.get_actor_location()
    c.place(kl.x, kl.y, Z, 0)
    yield from until(c, lambda: "Kodiak" in c.weapons(), 3.0)
    check("Frost down: the Kodiak appears in his armory and is taken by walking in (Emre's line)", avail and "Kodiak" in c.weapons(),
          "available %s, weapons %s" % (avail, c.weapons()))
    yield from until(c, lambda: fa.get_storm_alpha() < 0.05, 8.0)
    check("The storm fog lifts after the fight", fa.get_storm_alpha() < 0.05, "storm %.2f" % fa.get_storm_alpha())
    logs = c.one("Z7_Story_FlightLogs")
    c.place(34700, 0, Z, 0)
    yield from until(c, lambda: logs.has_started(), 2.0)
    check("Control room: the flight-log exchange plays after Frost is dead", logs.has_started(), "started %s" % logs.has_started())
    c.console("aegis.AI.Freeze 0")


def s_pacing(c):
    """level-design skill (Pattern 2): the chapter's beat table (Tools/Levels/chapter_beats.py) passes the pacing rules
    and matches the built level (zones, arena directors, checkpoints)."""
    yield
    import importlib.util
    spec = importlib.util.spec_from_file_location("chapter_beats", os.path.join(PROJECT, "Tools", "Levels", "chapter_beats.py"))
    cb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cb)
    beats, allow = cb.CH2, cb.CH2_ALLOW
    raw = cb.pacing_problems(beats)
    left = [p for p in raw if p not in allow]
    check("Ch2 pacing: opens with a teach beat, at most %d spikes in a row, rest + checkpoint before the climax"
          % cb.MAX_HIGH_RUN, not left,
          "; ".join(left) or ("allowed: " + "; ".join("%s (%s)" % (p, allow[p]) for p in raw) if raw else "no problems"))
    labels = {a.get_actor_label() for a in c.of(unreal.Actor)}
    dirs = [d.get_actor_label() for d in c.of(unreal.AegisArenaDirector)]
    lp = cb.level_problems(beats, labels, dirs)
    check("Ch2 beat table matches the level: %d beats, %d arena directors, every zone and checkpoint exists"
          % (len(beats), len(dirs)), not lp, "; ".join(lp) or "ok")


def s_benches(c):
    """Workbenches (Nebil 20.12.2026): one at the chapter start and one before the boss, outside the boss start volume.
    Each one opens the mod menu when the player stands in front of it and holds Interact (Tools/Env/add_boss_benches.py)."""
    yield
    benches = c.of(unreal.AegisWorkbench)
    boss = [d for d in c.of(unreal.AegisArenaDirector) if d.get_actor_label() == "Z6_FrostGuards_Director"][0]
    bo, be = boss.get_actor_bounds(False)
    before = [b for b in benches if "BeforeBoss" in b.get_actor_label()]
    bx = before[0].get_actor_location().x if before else None
    check("Ch2 has a workbench before the boss, outside the boss start volume (x < %d)" % (bo.x - be.x),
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


def s_ambience(c):
    """Snow and ambience (Emrecan 17.12.2026): blizzard outside only, hidden under the plane's roof, ice dust inside,
    the visor frosts outside and clears inside, the breath fogs it, chapter 2 music and the Ch2 sounds are there."""
    snows = {s.get_actor_label(): s for s in c.of(unreal.AegisSnowfall)}
    bl, dust = snows.get("Snow_Blizzard"), snows.get("Snow_IceDust")
    check("Snowfall actors: blizzard + facility ice dust with the flake mesh", bl is not None and dust is not None
          and bl.get_editor_property("flake_mesh") is not None, "%s" % list(snows))
    if not bl or not dust:
        return
    c.place(-5700, 0, 0, 0)                  # the cargo plane hold
    yield from wait(c, 0.8)
    check("Inside the cargo plane the blizzard is hidden (roof over the camera)", not bl.is_active_for_camera(),
          "active %s" % bl.is_active_for_camera())
    c.place(-3800, 1900, 0, 0)               # open snowfield between the ice walls (GDD 19.8)
    peak = {"b": 0.0}

    def sample():
        f, b = unreal.AegisSnowfall.get_visor_cold(c.world)
        peak["b"] = max(peak["b"], b)
    yield from wait(c, 5.0, sample)
    frost, _ = unreal.AegisSnowfall.get_visor_cold(c.world)
    check("Snowfield: the blizzard falls round the camera (all flakes live)", bl.is_active_for_camera() and bl.get_visible_flakes() >= 3000,
          "active %s flakes %d at %s" % (bl.is_active_for_camera(), bl.get_visible_flakes(), c.loc()))
    check("Snowfield: the visor frosts over and the breath fogs it", frost > 0.4 and peak["b"] > 0.2,
          "frost %.2f breath peak %.2f" % (frost, peak["b"]))
    c.console("aegis.AI.Freeze 1")           # do not wake the tunnel guards (they would block the hack door step later)
    c.place(4200, 0, Z, 0)                   # service tunnel
    yield from wait(c, 3.5)
    frost_in, _ = unreal.AegisSnowfall.get_visor_cold(c.world)
    check("Facility: blizzard off, ice dust on, the visor clears to a light frost", not bl.is_active_for_camera()
          and dust.is_active_for_camera() and frost_in < 0.3, "blizzard %s dust %s frost %.2f" % (
              bl.is_active_for_camera(), dust.is_active_for_camera(), frost_in))
    mus = unreal.AegisMusicSubsystem.get(c.world)
    check("Chapter 2 music plays (MUS_Ch2_Explore/Combat + facility ambience)", mus is not None and mus.is_music_playing(),
          "playing %s" % (mus and mus.is_music_playing()))
    names = ["SFX_Ice_Freeze", "SFX_Ice_Shatter", "SFX_Nitrogen_Burst", "SFX_Laser_Off", "SFX_Door_Open", "SFX_Steam_Hiss",
             "SFX_Turbine_Whoosh", "SFX_Machine_Hum", "SFX_Wind_Blizzard"]
    missing = [n for n in names if not unreal.load_asset("/Game/Aegis/Audio/SFX/Ch2/%s.%s" % (n, n))]
    c.console("aegis.AI.Freeze 0")
    c.place(-5700, 0, 0, 0)                  # back to the plane, where the next steps expect the player
    check("All Ch2 sounds exist (one-shots were once lost unsaved)", not missing, "missing %s" % missing)
    amb = [a for a in c.of(unreal.AmbientSound) if a.get_actor_label().startswith(("Amb_", "W0_Wind"))]
    wind = [a for a in amb if a.get_actor_label() == "W0_Wind_Snowfield"]
    check("Positional ambience: steam, turbines, pods, shaft wind; the snowfield wind has a range (not heard indoors)",
          len(amb) >= 12 and wind and wind[0].get_component_by_class(unreal.AudioComponent).get_editor_property("override_attenuation"),
          "%d sounds" % len(amb))


SCENARIOS = [s_content, s_pacing, s_benches, s_start, s_ambience, s_bounds, s_elevator, s_hack_door, s_nitrogen, s_ice_and_turbines, s_frost]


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
        c.console("aegis.AI.Freeze 0")
        unreal.PerformanceService.set_background_throttling(True)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines = ["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, sum(1 for r in RESULTS if r[0] == "FAIL"))]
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
    builtins.aegis_ch2_results = RESULTS
    print("ch2 test started ->", OUT)


run()
