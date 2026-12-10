# GDD §5.1 Glass Cannon (high ground, 1.2 s red laser + rising sound, 70 damage, counters: dash / headshot),
# GDD §5.1 Elite variant (health x2.5, a new ability, max 3 per chapter), GDD §5.3 Ch1 Elite "Zincirli Fedai"
# (throws a chain and pulls the player), GDD §5.2 Elite = 8 points · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement):
#   exec(open(r"<project>/Tools/Tests/test_elite.py", encoding="utf-8").read())
# Results: Saved/Tests/elite_results.txt and builtins.aegis_elite_results.
# The "max 3 per chapter" director rule is checked in test_arena.py (it needs the arena level).

import unreal, builtins, os, math

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "elite_results.txt")
ELITE = "/Game/Aegis/Characters/Enemies/Elite/BP_Enemy_Elite"
ELITE_DATA = "/Game/Aegis/Characters/Enemies/Elite/DA_Enemy_Elite"
RUSHER_DATA = "/Game/Aegis/Characters/Enemies/Rusher/DA_Enemy_Rusher"
RESULTS = []
P = unreal.AegisChainPhase


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z=100):
    return unreal.Vector(float(x), float(y), float(z))


def dist2d(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.data = unreal.load_asset(ELITE_DATA)
        self.cls = unreal.load_asset(ELITE).generated_class()
        self.hits = []        # (time, instigator, damage, type)
        self.pawn.on_damaged.add_callable(lambda r: self.hits.append(
            (self.now(), r.instigator, round(r.incoming_damage, 2), r.damage_type.export_text())))

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def spawn(self, x, y, yaw=0.0):
        return unreal.AegisTestLibrary.spawn_actor_for_test(self.world, self.cls, V(x, y, 110), unreal.Rotator(0, 0, yaw))

    def put(self, actor, x, y, z=100):
        actor.set_actor_location(V(x, y, z), False, True)

    def put_player(self, x, y):
        self.pawn.set_actor_location(V(x, y, 100), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))

    def look_at(self, actor):
        cam = self.pc.player_camera_manager.get_camera_location()
        rot = unreal.MathLibrary.find_look_at_rotation(cam, actor.get_actor_location())
        self.pc.set_control_rotation(unreal.Rotator(0, rot.pitch, rot.yaw))

    def refill(self):
        self.pawn.heal(1000.0)
        self.pawn.add_armor(1000.0)

    def kill(self, enemy):
        if not enemy.is_dead():
            unreal.AegisDamageLibrary.apply_damage(self.pawn, enemy, 10000.0, unreal.GameplayTag(), None)

    def hits_from(self, enemy, since):
        return [h for h in self.hits if h[1] == enemy and h[0] >= since]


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


class Track:
    """Chain and attack events of one Elite."""
    def __init__(self, c, e):
        self.windup, self.thrown, self.result, self.tele = [], [], [], []
        e.on_chain_windup.add_callable(lambda: self.windup.append(c.now()))
        e.on_chain_thrown.add_callable(lambda: self.thrown.append(c.now()))
        e.on_chain_result.add_callable(lambda hit: self.result.append((c.now(), hit)))
        e.on_attack_telegraph.add_callable(lambda: self.tele.append(c.now()))


def fresh(c, x, y):
    """A new Elite at (x, y) facing the player at the origin; AI frozen."""
    c.console("aegis.AI.Freeze 1")
    c.put_player(0, 0)
    e = c.spawn(x, y, math.degrees(math.atan2(-y, -x)))
    return e, Track(c, e)


def clear(c, e):
    c.console("aegis.AI.Freeze 1")
    c.kill(e)
    c.put(e, -4000, 4000, -500)


def scenario(c):
    yield
    d = c.data
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 0")
    c.console("aegis.Overdrive 0")
    yield from frames(2)
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        c.kill(e)
        c.put(e, -4000, 4000, -500)
    yield from frames(2)

    # ---------------- data ----------------
    rusher = unreal.load_asset(RUSHER_DATA)
    v, rv = d.get_editor_property("vitals"), rusher.get_editor_property("vitals")
    arena = unreal.load_asset("/Game/Aegis/Data/DA_Arena_Test")
    tuning = unreal.load_asset("/Game/Aegis/Data/DA_CombatTuning")
    check("DA_Enemy_Elite: the Rusher role upgraded (Elite flag, director role Elite, own role Rusher)",
          d.get_editor_property("elite") and d.get_director_role().export_text() == '(TagName="Enemy.Role.Elite")'
          and d.get_editor_property("role").export_text() == rusher.get_editor_property("role").export_text(),
          "%s / %s" % (d.get_director_role().export_text(), d.get_editor_property("role").export_text()))
    check("Health x2.5 (GDD §5.1): %.0f = %.0f x 2.5, armor %.0f like the Rusher" % (v.get_editor_property("max_health"), rv.get_editor_property("max_health"), v.get_editor_property("max_armor")),
          abs(v.get_editor_property("max_health") - 2.5 * rv.get_editor_property("max_health")) < 1e-3
          and v.get_editor_property("max_armor") == rv.get_editor_property("max_armor"), "")
    check("New ability: chain pull on, with wind-up and hit sounds (GDD §5.3)",
          d.get_editor_property("chain_pull") and d.get_editor_property("chain_windup_sound") is not None and d.get_editor_property("chain_hit_sound") is not None,
          "%.1f-%.0f cm, wind-up %.2f s" % (d.get_editor_property("chain_min_range"), d.get_editor_property("chain_max_range"), d.get_editor_property("chain_windup_time")))
    check("AI Director: an Elite costs 8 points (GDD §5.2); at most 3 per chapter",
          arena.get_points_for_data(d) == 8 and tuning.get_editor_property("max_elites_per_chapter") == 3,
          "%d points, max %d" % (arena.get_points_for_data(d), tuning.get_editor_property("max_elites_per_chapter")))

    # ---------------- the chain: wind-up -> throw -> hook -> pull -> melee ----------------
    e, t = fresh(c, 0, -1200)
    yield from frames(3)
    check("A spawned Elite has %.0f health" % e.get_max_health(), abs(e.get_max_health() - v.get_editor_property("max_health")) < 1e-3, "")
    c.look_at(e)
    c.refill()
    c.console("aegis.AI.Freeze 0")
    e.alert(c.pawn)
    ok = yield from wait_until(c, lambda: len(t.windup) >= 1, 4.0)
    yield from frames(2)
    phase_windup = e.get_chain_phase() == P.WINDUP
    start = c.pawn.get_actor_location()
    ok2 = yield from wait_until(c, lambda: len(t.thrown) >= 1, 2.0)
    yield from frames(2)
    line_on = e.is_chain_line_visible()
    ok3 = yield from wait_until(c, lambda: len(t.result) >= 1, 2.0)
    hooked_at = c.now()
    check("From mid range (12 m) the Elite stops and winds up the chain (telegraph, %.1f s)" % d.get_editor_property("chain_windup_time"),
          ok and phase_windup and ok2 and abs(t.thrown[0] - t.windup[0] - d.get_editor_property("chain_windup_time")) < 0.1,
          "wind-up %s, phase ok %s, thrown %.2f s after" % (ok, phase_windup, (t.thrown[0] - t.windup[0]) if ok2 else -1))
    check("The thrown chain is visible", line_on, "")
    mine = c.hits_from(e, t.windup[0]) if ok else []
    check("The chain hooks the player: %.0f Kinetic damage" % d.get_editor_property("chain_damage"),
          ok3 and t.result[0][1] and len(mine) >= 1 and mine[0][2] == d.get_editor_property("chain_damage") and "Kinetic" in mine[0][3],
          "result %s, hits %s" % (t.result[:1], mine[:1]))
    pulled = yield from wait_until(c, lambda: not e.is_chaining(), d.get_editor_property("chain_pull_max_time") + 1.0)
    end = c.pawn.get_actor_location()
    gap = dist2d(end, e.get_actor_location())
    check("The player is pulled to the Elite (ends within %.0f cm, in under %.1f s)" % (d.get_editor_property("chain_pull_stop_distance") + 80, d.get_editor_property("chain_pull_max_time")),
          pulled and gap <= d.get_editor_property("chain_pull_stop_distance") + 80 and dist2d(start, end) > 700 and c.now() - hooked_at <= d.get_editor_property("chain_pull_max_time") + 0.1,
          "moved %.0f cm, %.0f cm from the Elite, pull %.2f s" % (dist2d(start, end), gap, c.now() - hooked_at))
    ok4 = yield from wait_until(c, lambda: len(t.tele) >= 1, 2.0)
    check("After the pull the Elite attacks in melee (normal Rusher telegraph)", ok4, "telegraph %.2f s after the pull" % ((t.tele[0] - c.now()) if ok4 else -1))

    # ---------------- cooldown ----------------
    cd = e.get_chain_cooldown_left()
    c.put_player(0, 0)
    c.put(e, 0, -1200, 110)
    c.refill()
    n = len(t.windup)
    t0 = c.now()
    while e.get_chain_cooldown_left() > 0 and c.now() - t0 < cd + 1.0:   # keep it at mid range while the cooldown runs
        c.pawn.heal(1000.0)
        if dist2d(c.pawn.get_actor_location(), e.get_actor_location()) < 900:
            c.put(e, 0, -1200, 110)
        yield
    ready_at = c.now()
    early = len([w for w in t.windup[n:] if w < ready_at - 0.1])  # a throw on the frame the cooldown ends is on time
    c.put(e, 0, -1200, 110)
    ok5 = yield from wait_until(c, lambda: len(t.windup) > n, 1.5)
    check("Cooldown %.0f s between throws" % d.get_editor_property("chain_cooldown"),
          cd > d.get_editor_property("chain_cooldown") - 2.5 and early == 0 and ok5,
          "cooldown left after the pull %.1f s, throws before it ended %d, next throw %s (now: phase %s, cooldown %.1f, attack %s, token %s, %.0f cm, player health %.0f)"
          % (cd, early, ok5, e.get_chain_phase(), e.get_chain_cooldown_left(), e.get_attack_phase(), e.get_controller().has_attack_token() if e.get_controller() else None,
             dist2d(c.pawn.get_actor_location(), e.get_actor_location()), c.pawn.get_health()))
    clear(c, e)
    yield from frames(2)

    # ---------------- counter: step out of the locked line ----------------
    e, t = fresh(c, 0, -1200)
    yield from frames(3)
    c.look_at(e)
    c.refill()
    c.console("aegis.AI.Freeze 0")
    e.alert(c.pawn)
    ok = yield from wait_until(c, lambda: len(t.windup) >= 1, 4.0)
    lock_at = d.get_editor_property("chain_windup_time") - d.get_editor_property("chain_aim_lock_time")
    yield from wait(c, lock_at + 0.08)
    c.put_player(400, 0)                                       # side step after the aim locked
    ok2 = yield from wait_until(c, lambda: len(t.result) >= 1, 2.5)
    since = t.windup[0] if ok else c.now()
    check("Counter: a side step after the aim locks makes the chain miss (no damage, no pull)",
          ok and ok2 and not t.result[0][1] and len(c.hits_from(e, since)) == 0,
          "result %s, hits %s" % (t.result[:1], c.hits_from(e, since)))
    clear(c, e)
    yield from frames(2)

    # ---------------- counter: dash i-frame (State.Invulnerable) ----------------
    e, t = fresh(c, 0, -1200)
    yield from frames(3)
    c.look_at(e)
    c.refill()
    c.console("aegis.AI.Freeze 0")
    e.alert(c.pawn)
    ok = yield from wait_until(c, lambda: len(t.windup) >= 1, 4.0)
    c.console("aegis.God 1")                                   # State.Invulnerable.Cheat, the same parent tag as the dash i-frame
    start = c.pawn.get_actor_location()
    ok2 = yield from wait_until(c, lambda: len(t.result) >= 1, 2.5)
    yield from frames(3)
    c.console("aegis.God 0")
    check("Counter: while invulnerable (dash i-frame) the chain passes through",
          ok and ok2 and not t.result[0][1] and dist2d(start, c.pawn.get_actor_location()) < 50,
          "result %s, moved %.0f cm" % (t.result[:1], dist2d(start, c.pawn.get_actor_location())))
    clear(c, e)
    yield from frames(2)

    # ---------------- counter: a stagger stops the wind-up ----------------
    e, t = fresh(c, 0, -1200)
    yield from frames(3)
    c.look_at(e)
    c.refill()
    c.console("aegis.AI.Freeze 0")
    e.alert(c.pawn)
    ok = yield from wait_until(c, lambda: len(t.windup) >= 1, 4.0)
    yield from wait(c, 0.2)
    e.apply_stagger(1.0)
    yield from frames(2)
    stopped = not e.is_chaining()
    yield from wait(c, d.get_editor_property("chain_windup_time"))
    check("Counter: a stagger (slide kick) during the wind-up stops the throw (no cooldown spent)",
          ok and stopped and len(t.thrown) == 0 and e.get_chain_cooldown_left() == 0,
          "stopped %s, throws %d, cooldown %.1f" % (stopped, len(t.thrown), e.get_chain_cooldown_left()))
    clear(c, e)
    yield from frames(2)

    # ---------------- no chain at close or far range ----------------
    e, t = fresh(c, 0, -2600)
    yield from frames(3)
    c.look_at(e)
    c.console("aegis.AI.Freeze 0")
    e.alert(c.pawn)
    far = [dist2d(c.pawn.get_actor_location(), e.get_actor_location())]
    ok = yield from wait_until(c, lambda: len(t.windup) >= 1, 6.0)
    far.append(dist2d(c.pawn.get_actor_location(), e.get_actor_location()))
    check("Beyond %.0f cm it walks closer first, then throws inside the range" % d.get_editor_property("chain_max_range"),
          ok and far[1] <= d.get_editor_property("chain_max_range") + 50,
          "start %.0f cm, thrown from %.0f cm" % tuple(far))
    clear(c, e)
    e, t = fresh(c, 0, -300)
    yield from frames(3)
    c.console("aegis.AI.Freeze 0")
    e.alert(c.pawn)
    yield from wait(c, 2.0)
    check("Closer than %.0f cm it does not throw (melee instead)" % d.get_editor_property("chain_min_range"),
          len(t.windup) == 0 and len(t.tele) >= 1, "throws %d, melee telegraphs %d" % (len(t.windup), len(t.tele)))
    clear(c, e)
    yield from frames(2)


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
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
    builtins.aegis_elite_results = RESULTS
    print("elite test started ->", OUT)


run()
