# GDD §4.9 Stealth alarm states (Hidden / Suspicious / Search / Combat, zone alarm + Storm arena, corpses) · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement):
#   exec(open(r"<project>/Tools/Tests/test_alarm.py", encoding="utf-8").read())
# Results: Saved/Tests/alarm_results.txt and builtins.aegis_alarm_results.
# The GDD timers (15 / 60 / 45 s) are checked in the data, then shortened in memory for the run and put back at the end.

import unreal, builtins, os, math

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "alarm_results.txt")
RUSHER = "/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher"
A = unreal.AegisAlarmState
N = unreal.AegisNoiseType
RESULTS = []
TEST_TIMERS = {"suspicious_timeout": 5.0, "search_timeout": 4.0, "combat_no_contact_timeout": 3.0, "search_point_wait": 1.0}


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z=100):
    return unreal.Vector(float(x), float(y), float(z))


def d2(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.cls = unreal.load_asset(RUSHER).generated_class()
        self.data = unreal.load_asset("/Game/Aegis/Characters/Enemies/Rusher/DA_Enemy_Rusher")
        self.t = unreal.load_asset("/Game/Aegis/Data/DA_DetectionTuning")
        self.saved = {k: self.t.get_editor_property(k) for k in TEST_TIMERS}
        self.temp = []

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def enemy(self, x, y, yaw):
        return unreal.AegisTestLibrary.spawn_actor_for_test(self.world, self.cls, V(x, y, 110), unreal.Rotator(0, 0, yaw))

    def spawn(self, cls, x, y, z=100):
        a = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, cls, V(x, y, z), unreal.Rotator(0, 0, 0))
        self.temp.append(a)
        return a

    def gone(self, e):
        if not e.is_dead():
            unreal.AegisDamageLibrary.apply_damage(None, e, 10000.0, unreal.GameplayTag(), None)
        e.set_actor_location(V(-4000, 4000, -500), False, True)

    def put_player(self, x, y, yaw=0.0):
        self.pawn.set_actor_location(V(x, y, 100), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))
        self.pc.set_control_rotation(unreal.Rotator(0, 0, yaw))

    def hit(self, e, amount=5.0):
        unreal.AegisDamageLibrary.apply_damage(self.pawn, e, amount, unreal.GameplayTag(), None)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def wait_until(c, fn, timeout):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        yield
    return fn()


def frames(n):
    for _ in range(n):
        yield


def st(e): return e.get_detection().get_alarm_state()
def speed(e): return e.get_movement_component().get_editor_property("max_walk_speed")


def scenario(c):
    yield
    t = c.t
    c.console("aegis.AI.Freeze 0")
    c.console("aegis.God 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        c.gone(e)
    yield from frames(2)

    check("GDD timers in DA_DetectionTuning: Suspicious 15 s, Search 60 s, Combat 45 s without contact",
          (c.saved["suspicious_timeout"], c.saved["search_timeout"], c.saved["combat_no_contact_timeout"]) == (15, 60, 45),
          "%s (the run uses %s)" % (c.saved, TEST_TIMERS))
    for k, v in TEST_TIMERS.items():
        t.set_editor_property(k, v)
    walk, run = c.data.get_editor_property("walk_speed"), c.data.get_editor_property("run_speed")

    # ---------------- Hidden -> Suspicious by noise: walks to the noise, flashlight on ----------------
    c.put_player(-2500, -2500)
    e = c.enemy(1500, 1500, 0)                                # faces away from the noise point
    yield from frames(3)
    hidden_ok = st(e) == A.HIDDEN and not e.get_detection().is_flashlight_on() and abs(speed(e) - walk) < 1
    p = V(500, 1500)
    unreal.AegisDetectionComponent.report_noise(c.world, p, N.GUNSHOT, c.pawn)
    yield from frames(3)
    sus = st(e) == A.SUSPICIOUS and e.get_detection().is_flashlight_on()
    d0 = d2(e.get_actor_location(), p)
    yield from wait(c, 2.5)
    d1 = d2(e.get_actor_location(), p)
    check("Hidden at start (walk speed %.0f, flashlight off); a gunshot heard -> Suspicious, flashlight on, walks to the noise" % walk,
          hidden_ok and sus and e.get_controller().is_investigating() and d0 - d1 > 300 and e.get_controller().get_target() is None,
          "hidden %s, suspicious %s, %.0f -> %.0f cm from the noise" % (hidden_ok, sus, d0, d1))
    t0 = c.now()
    yield from wait_until(c, lambda: st(e) == A.HIDDEN, 6.0)
    took = c.now() - t0 + 2.5
    check("Suspicious -> Hidden %.0f s after the last stimulus (test timer), flashlight off" % TEST_TIMERS["suspicious_timeout"],
          st(e) == A.HIDDEN and abs(took - TEST_TIMERS["suspicious_timeout"]) < 0.4 and not e.get_detection().is_flashlight_on(),
          "after %.2f s, state %s" % (took, st(e)))
    c.gone(e)

    # ---------------- sight: meter starts -> Suspicious; full -> Combat ----------------
    e = c.enemy(2000, 1500, 180)
    c.put_player(0, 1500, 0)                                  # 20 m in front of it
    yield from wait_until(c, lambda: e.get_detection().get_meter() > 0.05, 2.0)
    yield
    sus = st(e) == A.SUSPICIOUS
    seen_at = e.get_detection().get_last_stimulus_location()
    c.put_player(-2500, -2500)                                # gone before the meter is full
    yield from wait(c, 1.0)
    walking = e.get_controller().is_investigating() and d2(e.get_controller().get_investigate_point(), seen_at) < 150
    check("The meter starts to fill -> Suspicious; the player gone -> it walks to where it saw the player",
          sus and walking and not e.get_detection().is_detected(), "suspicious %s, walking to the sight point %s" % (sus, walking))
    loc = e.get_actor_location()
    c.put_player(loc.x - 800, loc.y, 0)                       # in front of it again, 8 m
    yield from wait_until(c, lambda: st(e) == A.COMBAT, 3.0)
    yield from frames(2)
    check("Detected -> Combat: target = player, runs (%.0f), flashlight off" % run,
          st(e) == A.COMBAT and e.get_controller().get_target() == c.pawn and abs(speed(e) - run) < 1 and not e.get_detection().is_flashlight_on(),
          "state %s, speed %.0f" % (st(e), speed(e)))
    c.gone(e)

    # ---------------- zone: one in Combat -> all + Storm arena; contact lost -> Search -> Suspicious -> Hidden ----------------
    arena_data = None
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for ad in reg.get_assets_by_path("/Game/Aegis/Data", True):
        if str(ad.asset_class_path.asset_name) == "AegisArenaData":
            arena_data = ad.get_asset(); break
    arena = c.spawn(unreal.AegisArenaDirector, -2800, 2800, -1500)
    arena.set_editor_property("arena_data", arena_data)
    zone = c.spawn(unreal.AegisAlarmZone, 1500, 1500, 100)
    zone.set_editor_property("storm_arena", arena)
    c.put_player(-2500, -2500)
    m = [c.enemy(1000, 1500, 0), c.enemy(1800, 2200, 90), c.enemy(2200, 1200, 0)]
    yield from frames(3)
    members = len(zone.get_members())
    c.hit(m[0])                                               # a hit from out of sight: m0 -> Combat
    yield from frames(3)
    allc = all(st(x) == A.COMBAT and x.get_controller().get_target() == c.pawn for x in m)
    check("Alarm zone: members inside its box; one hit -> every member in Combat with the player as target, the zone's Storm arena starts",
          members == 3 and allc and zone.get_combat_raises() == 1 and zone.get_zone_state() == A.COMBAT and arena.get_state() == unreal.AegisArenaState.ACTIVE,
          "members %d, all combat %s, raises %d, arena %s" % (members, allc, zone.get_combat_raises(), arena.get_state()))
    t0 = c.now()
    yield from wait_until(c, lambda: all(st(x) == A.SEARCH for x in m), 6.0)
    took = c.now() - t0
    c.put_player(2800, -2800)                                 # far from the search centre
    yield from frames(2)
    srch = all(st(x) == A.SEARCH and x.get_controller().get_target() is None and x.get_detection().is_flashlight_on() and abs(speed(x) - walk) < 1 for x in m)
    check("No contact for %.0f s (test timer) -> the whole zone goes to Search together: target dropped, walks, flashlight on" % TEST_TIMERS["combat_no_contact_timeout"],
          srch and abs(took - TEST_TIMERS["combat_no_contact_timeout"]) < 0.5 and zone.get_zone_state() == A.SEARCH,
          "after %.2f s, states %s" % (took, [str(st(x)) for x in m]))
    yield from wait(c, TEST_TIMERS["search_point_wait"] + 0.6)
    centre = m[0].get_detection().get_search_center()
    pts = [(x.get_controller().is_investigating(), d2(x.get_controller().get_investigate_point(), x.get_detection().get_search_center())) for x in m]
    check("Search: each walks to random points within %.0f m of where the player was last seen" % (t.search_radius / 100),
          all(i and dd <= t.search_radius + 50 for i, dd in pts) and d2(centre, V(-2500, -2500)) < 300,
          "%s, centre %.0f %.0f" % (["%s %.0f" % x for x in pts], centre.x, centre.y))
    t0 = c.now()
    yield from wait_until(c, lambda: all(st(x) == A.SUSPICIOUS for x in m), TEST_TIMERS["search_timeout"] + 2.0)
    s_took = c.now() - t0 + TEST_TIMERS["search_point_wait"] + 0.6
    yield from wait_until(c, lambda: all(st(x) == A.HIDDEN for x in m), TEST_TIMERS["suspicious_timeout"] + 2.0)
    check("Search -> Suspicious after %.0f s, then -> Hidden (test timers); the arena stays (reinforcements stay)" % TEST_TIMERS["search_timeout"],
          abs(s_took - TEST_TIMERS["search_timeout"]) < 0.6 and all(st(x) == A.HIDDEN for x in m) and arena.get_state() == unreal.AegisArenaState.ACTIVE,
          "search lasted %.2f s, states %s" % (s_took, [str(st(x)) for x in m]))
    for x in m:
        c.gone(x)
    arena.reset_arena()
    yield from frames(2)
    for a in c.temp:
        a.destroy_actor()
    c.temp = []
    yield from frames(2)

    # ---------------- corpse ----------------
    c.put_player(-2500, -2500)
    b = c.enemy(1500, 0, 180)
    v = c.enemy(700, 0, 180)
    yield from frames(3)
    c.hit(v, 10000.0)                                         # killed in stealth by the player
    yield from frames(3)
    life = v.get_life_span()
    yield from wait_until(c, lambda: st(b) == A.SEARCH, 1.0)
    check("A body killed outside Combat stays %.0f s; a killing shot alarms nobody by itself" % t.stealth_corpse_life_span,
          v.is_dead() and life > t.stealth_corpse_life_span - 1 and b.get_controller().get_target() is None,
          "life span %.1f, witness target %s" % (life, b.get_controller().get_target()))
    check("An enemy that sees the body -> Search around it", st(b) == A.SEARCH and d2(b.get_detection().get_search_center(), v.get_actor_location()) < 100
          and b.get_detection().get_corpses_found() == 1, "state %s, corpses %d" % (st(b), b.get_detection().get_corpses_found()))
    c.hit(b)
    yield from frames(3)
    check("Hit while searching -> Combat with the player as target", st(b) == A.COMBAT and b.get_controller().get_target() == c.pawn, "state %s" % st(b))
    k = c.enemy(1200, 800, 180)
    yield from frames(2)
    k.get_detection().force_alarm_state(A.COMBAT)
    yield
    c.hit(k, 10000.0)
    yield from frames(2)
    check("A body killed in Combat keeps the short corpse time (%.0f s)" % c.data.get_editor_property("corpse_life_span"),
          k.get_life_span() <= c.data.get_editor_property("corpse_life_span") + 0.1, "life span %.1f" % k.get_life_span())
    for x in (b, v, k):
        c.gone(x)
    yield from frames(2)


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        for k, v in c.saved.items():
            c.t.set_editor_property(k, v)
        for a in c.temp:
            try:
                a.destroy_actor()
            except Exception:
                pass
        c.console("aegis.AI.Freeze 0")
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
    builtins.aegis_alarm_results = RESULTS
    print("alarm test started ->", OUT)


run()
