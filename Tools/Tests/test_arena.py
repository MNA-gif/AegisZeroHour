# GDD §5.2 AI Director, GDD §5.1 Elite limit, GDD §14.3 AAegisArenaDirector, GDD §14.6 aegis.Arena.Skip · PIE regression test
#
# How to run (PIE must be running on /Game/Aegis/Levels/Test/L_Test_Arena):
#   exec(open(r"<project>/Tools/Tests/test_arena.py", encoding="utf-8").read())
# Results: Saved/Tests/arena_results.txt and builtins.aegis_arena_results.

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "arena_results.txt")
RESULTS = []
S = unreal.AegisArenaState


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        dirs = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisArenaDirector)
        self.director = dirs[0]
        self.doors = sorted(self.director.get_editor_property("doors"), key=lambda d: d.get_actor_label())  # DoorEntry, DoorExit
        self.data = self.director.get_arena_data()
        self.events = []
        self.director.on_arena_started.add_callable(lambda: self.events.append("started"))
        self.director.on_wave_started.add_callable(lambda i: self.events.append("wave%d" % i))
        self.director.on_arena_cleared.add_callable(lambda: self.events.append("cleared"))
        self.max_alive = 0

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def put_player(self, x, y, z=100, yaw=0.0):
        self.pawn.set_actor_location(V(x, y, z), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))
        self.pc.set_control_rotation(unreal.Rotator(0, 0, yaw))

    def alive(self, d=None):
        return list((d or self.director).get_alive_enemies())

    def kill(self, enemy):
        unreal.AegisDamageLibrary.apply_damage(self.pawn, enemy, 5000.0, unreal.GameplayTag(), None)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        c.max_alive = max(c.max_alive, len(c.alive()))
        yield


def wait_until(c, fn, timeout):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        c.max_alive = max(c.max_alive, len(c.alive()))
        yield
    return fn()


def records_text(recs):
    return ", ".join("w%d p%d %.0fcm%s" % (r.wave + 1, r.spawn_point_index + 1, r.distance_to_player, " VIS" if r.visible_to_player else "") for r in recs)


def scenario(c):
    d = c.director
    entry, exit_ = c.doors
    c.console("aegis.God 1")
    yield from wait(c, 0.5)

    # --- role points (GDD §5.1 roles, §5.2 points: Rusher 2, Support 3, Glass Cannon 3, Elite 8) ---
    def role_data(role, elite=False):
        t = unreal.GameplayTag(); t.import_text('(TagName="%s")' % role)
        data = unreal.new_object(unreal.AegisEnemyData)
        data.set_editor_property("role", t)
        data.set_editor_property("elite", elite)
        return data
    want = [("Enemy.Role.Rusher", False, 2), ("Enemy.Role.Support", False, 3), ("Enemy.Role.GlassCannon", False, 3),
            ("Enemy.Role.Rusher", True, 8), ("Enemy.Role.GlassCannon", True, 8)]
    got = [(r, e, c.data.get_points_for_data(role_data(r, e))) for r, e, _ in want]
    check("Role points: Rusher 2, Support 3, Glass Cannon 3, any Elite 8",
          [g[2] for g in got] == [w[2] for w in want], "%s" % [("%s%s" % (r.split(".")[-1], " Elite" if e else ""), p) for r, e, p in got])
    elite = role_data("Enemy.Role.Support", True)
    check("An Elite uses the Elite tag for director and loot, keeps its own role for behaviour",
          elite.get_director_role().export_text() == '(TagName="Enemy.Role.Elite")'
          and elite.get_editor_property("role").export_text() == '(TagName="Enemy.Role.Support")',
          "director role %s, role %s" % (elite.get_director_role().export_text(), elite.get_editor_property("role").export_text()))
    dt = unreal.load_asset("/Game/Aegis/Data/DT_LootRules")
    loot_roles = [str(x) for x in unreal.DataTableFunctionLibrary.get_data_table_column_as_string(dt, "Role")]
    check("DT_LootRules has a base row for every role (step 1 RollBaseTable)",
          all(any(r in x for x in loot_roles) for r in ("Rusher", "Support", "GlassCannon", "Elite")), "%s" % loot_roles)

    # --- before the arena ---
    check("Before: arena idle, entry door open, exit door closed",
          d.get_state() == S.IDLE and entry.get_open_alpha() == 1.0 and exit_.get_open_alpha() == 0.0,
          "state %s, entry %.2f, exit %.2f" % (d.get_state(), entry.get_open_alpha(), exit_.get_open_alpha()))

    # --- the player walks in: doors lock ---
    c.put_player(-1700, 0, 100, 0.0)
    ok = yield from wait_until(c, lambda: d.get_state() == S.ACTIVE, 1.0)
    yield from wait(c, (c.data.door_move_time or 0.0) + 0.3)
    check("Entering the start volume starts the arena and locks every door",
          ok and not entry.is_open() and entry.get_open_alpha() == 0.0 and exit_.get_open_alpha() == 0.0 and "started" in c.events,
          "state %s, entry %.2f, exit %.2f, events %s" % (d.get_state(), entry.get_open_alpha(), exit_.get_open_alpha(), c.events))
    hit = unreal.SystemLibrary.line_trace_single(c.world, V(-1900, 0, 100), V(-2300, 0, 100), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [c.pawn], unreal.DrawDebugTrace.NONE, True)
    blocked = hit is not None and hit.to_tuple()[0]
    check("Locked entry door blocks the way back", bool(blocked), "trace through the door blocked: %s" % blocked)

    # --- wave 1: first group ---
    w1 = c.data.waves[0]
    first_group = w1.group_points // 2
    ok = yield from wait_until(c, lambda: len(d.get_spawn_records()) >= first_group, c.data.wave_start_delay + 4.0)
    yield from wait(c, c.data.spawn_interval * 2)
    recs = list(d.get_spawn_records())
    check("Wave 1 first group: %d Rushers (%d points)" % (first_group, w1.group_points),
          ok and len(recs) == first_group and d.get_alive_points() == w1.group_points,
          "spawned %d, alive points %d, spent %d/%d" % (len(recs), d.get_alive_points(), d.get_wave_spent_points(), w1.budget))

    # spawned Rushers are told where the player is and come
    e0 = c.alive()[0]
    ai = e0.get_controller()
    dist0 = e0.get_distance_to(c.pawn)
    yield from wait(c, 2.5)
    dist1 = e0.get_distance_to(c.pawn) if not e0.is_actor_being_destroyed() else 0
    check("Arena Rushers target the player at once and run at him",
          ai is not None and ai.get_target() == c.pawn and (dist1 < dist0 - 300 or dist0 < 250),   # or he is already at the player
          "target %s, distance %.0f -> %.0f cm" % (ai.get_target().get_name() if ai and ai.get_target() else None, dist0, dist1))

    # --- refill below the threshold ---
    for e in c.alive()[:-1]:
        c.kill(e)
    left_pts = d.get_alive_points()   # before the director's next tick refills
    ok = yield from wait_until(c, lambda: d.get_wave_spent_points() >= w1.budget, 3.0)
    yield from wait(c, c.data.spawn_interval * 2)
    check("Points on the field below %d -> the rest of the wave budget is sent" % w1.refill_below_points,
          ok and left_pts < w1.refill_below_points and len(d.get_spawn_records()) == w1.budget // 2,
          "left %d points, spent %d/%d, wave-1 spawns %d" % (left_pts, d.get_wave_spent_points(), w1.budget, len(d.get_spawn_records())))

    # --- wave 1 cleared -> wave 2 ---
    for e in c.alive():
        c.kill(e)
    ok = yield from wait_until(c, lambda: d.get_current_wave() == 1, 2.0)
    check("Killing every wave-1 enemy starts wave 2", ok and "wave1" in c.events, "wave %d, events %s" % (d.get_current_wave(), c.events))

    # --- the 14 cap (lowered to 3 for the test) ---
    cap = c.data.max_alive_enemies
    c.data.set_editor_property("max_alive_enemies", 3)
    base = len(d.get_spawn_records())
    yield from wait(c, c.data.wave_start_delay + 2.0)
    capped_alive = len(c.alive()); peak = c.max_alive
    c.kill(c.alive()[0])
    yield from wait(c, c.data.spawn_interval * 3)
    after_kill = len(c.alive())
    check("Never more alive than MaxAliveEnemies (cap 3 for the test); a death frees a slot",
          capped_alive == 3 and after_kill == 3 and len(d.get_spawn_records()) - base == 4,
          "alive %d at the cap, %d after one kill, wave-2 spawns %d" % (capped_alive, after_kill, len(d.get_spawn_records()) - base))
    c.data.set_editor_property("max_alive_enemies", cap)

    # --- finish wave 2 ---
    w2 = c.data.waves[1]
    for _ in range(40):
        for e in c.alive():
            c.kill(e)
        yield from wait(c, 0.3)
        if d.get_state() == S.CLEARED:
            break
    yield from wait(c, (c.data.door_move_time or 0.0) + 0.3)
    recs = list(d.get_spawn_records())
    check("Last wave cleared -> arena cleared, every door opens",
          d.get_state() == S.CLEARED and "cleared" in c.events and entry.get_open_alpha() == 1.0 and exit_.get_open_alpha() == 1.0,
          "state %s, entry %.2f, exit %.2f" % (d.get_state(), entry.get_open_alpha(), exit_.get_open_alpha()))
    total = w1.budget // 2 + w2.budget // 2
    check("Budgets: %d + %d points = %d Rushers in all" % (w1.budget, w2.budget, total), len(recs) == total, "spawned %d" % len(recs))
    check("Never more than %d enemies alive (GDD §5.2)" % cap, d.get_max_alive_seen() <= cap, "max alive seen %d" % d.get_max_alive_seen())
    vis = [r for r in recs if r.visible_to_player]
    close = [r for r in recs if r.distance_to_player < c.data.min_spawn_distance]
    check("Every spawn point used was out of the player's sight", len(vis) == 0, records_text(recs))
    check("Every spawn was at least %.0f cm from the player" % c.data.min_spawn_distance, len(close) == 0,
          "closest %.0f cm" % min(r.distance_to_player for r in recs))

    # --- reset, then aegis.Arena.Skip ---
    d.reset_arena()
    yield from wait(c, (c.data.door_move_time or 0.0) + 0.3)
    check("ResetArena: idle again, doors back to their start state",
          d.get_state() == S.IDLE and entry.get_open_alpha() == 1.0 and exit_.get_open_alpha() == 0.0 and len(d.get_spawn_records()) == 0,
          "state %s, entry %.2f, exit %.2f" % (d.get_state(), entry.get_open_alpha(), exit_.get_open_alpha()))
    d2 = d
    c.put_player(0, 0, 100, 180.0)
    d2.start_arena()
    yield from wait_until(c, lambda: len(d2.get_alive_enemies()) >= 2, c.data.wave_start_delay + 3.0)
    doomed = list(d2.get_alive_enemies())
    closed = entry.get_open_alpha() < 1.0
    c.console("aegis.Arena.Skip")
    yield from wait(c, (c.data.door_move_time or 0.0) + 0.3)
    def removed(e):
        try:
            return (not unreal.SystemLibrary.is_valid(e)) or e.is_actor_being_destroyed()
        except Exception:
            return True       # the wrapper of a destroyed, garbage-collected actor cannot even be passed to IsValid
    gone = all(removed(e) for e in doomed)
    check("aegis.Arena.Skip ends the active arena: enemies removed, doors open",
          closed and d2.get_state() == S.CLEARED and gone and entry.get_open_alpha() == 1.0 and exit_.get_open_alpha() == 1.0,
          "doors were closing %s, state %s, %d enemies removed %s" % (closed, d2.get_state(), len(doomed), gone))

    # --- GDD §5.1: an Elite is used at most 3 times per chapter ---
    tuning = unreal.load_asset("/Game/Aegis/Data/DA_CombatTuning")
    max_elites = tuning.get_editor_property("max_elites_per_chapter")
    elite_cls = unreal.load_asset("/Game/Aegis/Characters/Enemies/Elite/BP_Enemy_Elite").generated_class()
    saved_waves = list(c.data.waves)
    ew = unreal.AegisArenaWave()
    ew.set_editor_property("budget", 8 * (max_elites + 2))          # could buy 5 Elites
    ew.set_editor_property("group_points", 8)
    ew.set_editor_property("refill_below_points", 1)
    ew.set_editor_property("enemies", [elite_cls])
    c.data.set_editor_property("waves", [ew])
    try:
        d.reset_arena()
        yield from wait(c, (c.data.door_move_time or 0.0) + 0.3)
        c.put_player(0, 0, 100, 180.0)
        d.start_arena()
        seen = set()
        for _ in range(80):
            for e in c.alive():
                seen.add(e.get_name())
                c.kill(e)
            yield from wait(c, 0.3)
            if d.get_state() == S.CLEARED:
                break
        check("At most %d Elites per chapter: a wave budget for 5 sends %d, then the arena can end" % (max_elites, max_elites),
              d.get_elite_spawns() == max_elites and len(seen) == max_elites and d.get_state() == S.CLEARED,
              "elite spawns %d, seen %d, state %s" % (d.get_elite_spawns(), len(seen), d.get_state()))
        d.reset_arena()
        check("ResetArena (retry after death) gives the arena its Elites back", d.get_elite_spawns() == 0, "%d" % d.get_elite_spawns())
    finally:
        c.data.set_editor_property("waves", saved_waves)
    yield from wait(c, (c.data.door_move_time or 0.0) + 0.3)

    # --- nav: every spawn point reaches the arena centre ---
    bad = []
    for p in d.get_editor_property("spawn_points"):
        path = unreal.NavigationSystemV1.find_path_to_location_synchronously(c.world, p.get_actor_location() + V(0, 0, 10), V(0, 0, 10))
        if not (path and path.is_valid() and not path.is_partial()):
            bad.append(p.get_actor_label())
    check("NavMesh path from every spawn point to the arena centre", len(bad) == 0, "no path: %s" % bad)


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
    builtins.aegis_arena_results = RESULTS
    print("arena test started ->", OUT)


run()
