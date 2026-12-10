# GDD §5.1 Glass Cannon (high ground, 1.2 s red laser + rising sound, 70 damage, counters: dash / headshot),
# GDD §5.2 off-screen attack rule (x0.5 damage, sound warning before the first off-screen shot) · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement):
#   exec(open(r"<project>/Tools/Tests/test_glasscannon.py", encoding="utf-8").read())
# Results: Saved/Tests/glasscannon_results.txt and builtins.aegis_glasscannon_results.

import unreal, builtins, os, math

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "glasscannon_results.txt")
GC = "/Game/Aegis/Characters/Enemies/GlassCannon/BP_Enemy_GlassCannon"
GC_DATA = "/Game/Aegis/Characters/Enemies/GlassCannon/DA_Enemy_GlassCannon"
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z=100):
    return unreal.Vector(float(x), float(y), float(z))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.data = unreal.load_asset(GC_DATA)
        self.tuning = unreal.load_asset("/Game/Aegis/Data/DA_CombatTuning")
        self.gc_cls = unreal.load_asset(GC).generated_class()
        self.hits = []        # (time, instigator, damage, type)
        self.pawn.on_damaged.add_callable(lambda r: self.hits.append(
            (self.now(), r.instigator, round(r.incoming_damage, 2), r.damage_type.export_text())))

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def spawn(self, cls, x, y, yaw=0.0, z=100):
        return unreal.AegisTestLibrary.spawn_actor_for_test(self.world, cls, V(x, y, z), unreal.Rotator(0, 0, yaw))

    def put(self, actor, x, y, z=100):
        actor.set_actor_location(V(x, y, z), False, True)

    def put_player(self, x, y):
        self.pawn.set_actor_location(V(x, y, 100), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))

    def look_at(self, actor, away=False):
        cam = self.pc.player_camera_manager.get_camera_location()
        rot = unreal.MathLibrary.find_look_at_rotation(cam, actor.get_actor_location())
        self.pc.set_control_rotation(unreal.Rotator(0, 0 if away else rot.pitch, rot.yaw + (180 if away else 0)))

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
    """Telegraph / strike times of one enemy."""
    def __init__(self, c, enemy):
        self.tele, self.strikes = [], []
        enemy.on_attack_telegraph.add_callable(lambda: self.tele.append(c.now()))
        enemy.on_attack_strike.add_callable(lambda hit: self.strikes.append((c.now(), hit)))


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

    # ---------------- data (GDD §5.1, §5.2) ----------------
    v = d.get_editor_property("vitals")
    check("DA_Enemy_GlassCannon: role Glass Cannon, 60 health / 0 armor, ranged, high ground",
          d.get_editor_property("role").export_text() == '(TagName="Enemy.Role.GlassCannon")'
          and v.get_editor_property("max_health") == 60 and v.get_editor_property("max_armor") == 0
          and d.get_editor_property("ranged_attack") and d.get_editor_property("uses_perches"),
          "%s, %.0f / %.0f" % (d.get_editor_property("role").export_text(), v.get_editor_property("max_health"), v.get_editor_property("max_armor")))
    check("GDD numbers: 1.2 s telegraph with red laser + rising sound, 70 damage",
          abs(d.get_editor_property("attack_telegraph_time") - 1.2) < 1e-4 and d.get_editor_property("ranged_damage") == 70
          and d.get_editor_property("aim_laser") and d.get_editor_property("telegraph_sound") is not None,
          "%.2f s, %.0f damage, laser %s, sound %s" % (d.get_editor_property("attack_telegraph_time"), d.get_editor_property("ranged_damage"),
                                                       d.get_editor_property("aim_laser"), d.get_editor_property("telegraph_sound")))
    check("Off-screen rule numbers (GDD §5.2): x0.5 damage, warning sound set",
          abs(c.tuning.get_editor_property("off_screen_damage_multiplier") - 0.5) < 1e-4
          and c.tuning.get_editor_property("off_screen_warning_sound") is not None,
          "x%.2f, %s" % (c.tuning.get_editor_property("off_screen_damage_multiplier"), c.tuning.get_editor_property("off_screen_warning_sound")))
    arena = unreal.load_asset("/Game/Aegis/Data/DA_Arena_Test")
    check("AI Director: a Glass Cannon costs 3 points (GDD §5.2)", arena.get_points_for_data(d) == 3, "%d" % arena.get_points_for_data(d))
    # One trigger pull into the head (all pellets of a shotgun shot hit) against 60 health.
    one_shot = []
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    weapons = registry.get_assets(unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisWeaponData")]))
    for asset in weapons:
        w = asset.get_asset()
        shot = w.get_editor_property("damage") * w.get_editor_property("pellets_per_shot") * w.get_editor_property("headshot_multiplier")
        one_shot.append("%s %.0f%s" % (str(asset.asset_name).replace("DA_Weapon_", ""), shot, " kills" if shot >= 60 else ""))
    check("Headshot counter (GDD §5.1): at least one weapon kills it with one shot to the head",
          any("kills" in s for s in one_shot), ", ".join(one_shot))

    # ---------------- telegraph: laser + sound, 1.2 s, 70 damage ----------------
    c.put_player(0, 0)
    g = c.spawn(c.gc_cls, 0, -1850, 90)
    t = Track(c, g)
    yield from frames(3)
    c.look_at(g)
    c.refill()
    c.console("aegis.AI.Freeze 0")
    g.alert(c.pawn)
    ok = yield from wait_until(c, lambda: len(t.tele) >= 1, 4.0)
    yield from frames(3)
    laser_on, sound_on, on_screen = g.is_aim_laser_on(), g.is_telegraph_sound_playing(), g.is_on_screen_for(c.pawn)
    ok2 = yield from wait_until(c, lambda: len(t.strikes) >= 1, 2.0)
    gap = t.strikes[0][0] - t.tele[0] if ok2 else -1
    yield from frames(2)
    mine = c.hits_from(g, t.tele[0]) if ok else []
    check("Telegraph: red laser on and the rising sound plays while aiming",
          ok and laser_on and sound_on and on_screen, "laser %s, sound %s, on screen %s" % (laser_on, sound_on, on_screen))
    check("Shot comes 1.2 s after the telegraph starts", ok2 and abs(gap - 1.2) < 0.1, "gap %.2f s" % gap)
    check("On-screen hit: 70 Kinetic damage, laser off and sound stopped after the shot",
          len(mine) == 1 and mine[0][2] == 70 and "Kinetic" in mine[0][3] and not g.is_aim_laser_on() and not g.is_telegraph_sound_playing(),
          "hits %s, laser %s, sound %s" % ([(h[2], h[3]) for h in mine], g.is_aim_laser_on(), g.is_telegraph_sound_playing()))
    c.refill()

    # ---------------- aim follows the player, then locks: a dash out of the line dodges ----------------
    ok = yield from wait_until(c, lambda: len(t.tele) >= 2, 5.0)
    yield from wait(c, 0.3)
    c.put_player(-300, 0)
    c.look_at(g)
    yield from frames(3)
    followed = g.get_aim_point().x
    ok_lock = yield from wait_until(c, lambda: g.is_aim_locked(), 1.5)
    locked_at = g.get_aim_point()
    since = c.now()
    c.put_player(-300 + 350, 0)                               # "dash" 3.5 m to the side after the lock
    c.look_at(g)
    strikes_before = len(t.strikes)
    ok2 = yield from wait_until(c, lambda: len(t.strikes) > strikes_before, 1.0)
    yield from frames(2)
    check("Before the lock the aim follows the player", ok and abs(followed - (-300)) < 5, "aim x %.0f (player x -300)" % followed)
    check("Aim locks %.1f s before the shot; a dash out of the line makes it miss (GDD §5.1 counter)" % d.get_editor_property("aim_lock_time"),
          ok_lock and ok2 and not t.strikes[-1][1] and not c.hits_from(g, since) and abs(g.get_aim_point().x - locked_at.x) < 1,
          "locked %s, shot hit %s, damage %s" % (ok_lock, t.strikes[-1][1] if ok2 else None, c.hits_from(g, since)))
    c.put_player(0, 0)
    c.look_at(g)
    c.refill()

    # ---------------- stagger during the telegraph cancels the shot ----------------
    ok = yield from wait_until(c, lambda: len(t.tele) >= 3, 5.0)
    yield from wait(c, 0.4)
    strikes_before = len(t.strikes)
    g.apply_stagger(1.0)
    yield from frames(2)
    laser_after, sound_after = g.is_aim_laser_on(), g.is_telegraph_sound_playing()
    yield from wait(c, 0.9)
    check("Slide-kick stagger during the aim cancels the shot: laser off, sound stopped, no shot",
          ok and not laser_after and not sound_after and len(t.strikes) == strikes_before,
          "laser %s, sound %s, shots during stagger %d" % (laser_after, sound_after, len(t.strikes) - strikes_before))

    # ---------------- off-screen rule (GDD §5.2) ----------------
    c.look_at(g, away=True)
    yield from frames(3)
    check("Looking away: the Glass Cannon counts as off screen", not g.is_on_screen_for(c.pawn), "on screen %s" % g.is_on_screen_for(c.pawn))
    warn_before, tele_before, strikes_before = g.get_off_screen_warnings(), len(t.tele), len(t.strikes)
    warn_times = []
    g.on_off_screen_warning.add_callable(lambda: warn_times.append(c.now()))
    ok = yield from wait_until(c, lambda: len(t.strikes) >= strikes_before + 2, 9.0)
    yield from frames(2)
    off_hits = c.hits_from(g, t.tele[tele_before]) if len(t.tele) > tele_before else []
    first_shot = t.strikes[strikes_before][0] if ok else 0
    check("First off-screen shot: a sound warning comes before it, and only once for two shots",
          ok and g.get_off_screen_warnings() - warn_before == 1 and warn_times and warn_times[0] < first_shot,
          "warnings %d, warning at %s, first shot at %.2f" % (g.get_off_screen_warnings() - warn_before, [round(x, 2) for x in warn_times], first_shot))
    check("Off-screen shots do x0.5 damage (70 -> 35)",
          len(off_hits) == 2 and all(h[2] == 35 for h in off_hits) and g.get_off_screen_shots() >= 2,
          "hits %s, off-screen shots %d" % ([h[2] for h in off_hits], g.get_off_screen_shots()))
    c.refill()

    # back on screen: full damage again, and the next off-screen episode is warned again
    c.look_at(g)
    strikes_before = len(t.strikes)
    ok = yield from wait_until(c, lambda: len(t.strikes) > strikes_before, 5.0)
    yield from frames(2)
    back = c.hits_from(g, t.strikes[-1][0] - 0.01) if ok else []
    check("Back on screen: 70 damage again", ok and len(back) == 1 and back[0][2] == 70, "hits %s" % [h[2] for h in back])
    c.refill()

    # turned away only during the aim: the warning comes at the shot and the shot waits for it
    tele_before = len(t.tele)
    ok = yield from wait_until(c, lambda: len(t.tele) > tele_before, 5.0)
    start = t.tele[-1] if ok else 0
    yield from frames(2)
    warn_mid = g.get_off_screen_warnings()
    c.look_at(g, away=True)
    strikes_before = len(t.strikes)
    ok2 = yield from wait_until(c, lambda: len(t.strikes) > strikes_before, 3.0)
    yield from frames(2)
    delay = (t.strikes[-1][0] - start) if ok2 else -1
    late = c.hits_from(g, start)
    lead = c.tuning.get_editor_property("off_screen_warning_lead_time")
    check("Turned away mid-aim: warning at the shot, shot waits %.1f s more, then x0.5" % lead,
          ok and ok2 and g.get_off_screen_warnings() == warn_mid + 1 and abs(delay - (1.2 + lead)) < 0.12
          and len(late) == 1 and late[0][2] == 35,
          "warnings +%d, telegraph -> shot %.2f s, hits %s" % (g.get_off_screen_warnings() - warn_mid, delay, [h[2] for h in late]))
    c.console("aegis.AI.Freeze 1")
    c.kill(g)
    yield from frames(2)
    c.put(g, -4000, 3800, -500)
    c.refill()

    # ---------------- high ground (GDD §5.1): takes a perch that sees the player ----------------
    c.console("aegis.God 1")
    perch = c.spawn(unreal.AegisPerchPoint, 1650, -1500, 0, z=215)   # on top of Ramp_Block (2 m high, ramp from the west)
    c.put_player(2500, 1500)                                           # Block_300 is not between the perch and here
    g2 = c.spawn(c.gc_cls, -200, -1500, 0)
    t2 = Track(c, g2)
    yield from frames(3)
    c.look_at(g2)
    c.console("aegis.AI.Freeze 0")
    g2.alert(c.pawn)
    ok = yield from wait_until(c, lambda: perch.get_claimer() == g2 and g2.get_actor_location().z > 250, 12.0)
    up = g2.get_actor_location()
    shots0 = g2.get_ranged_shots()
    ok2 = yield from wait_until(c, lambda: g2.get_ranged_shots() > shots0, 6.0)
    check("Glass Cannon claims the high point, walks up the ramp and shoots from it",
          ok and ok2 and g2.get_distance_to(perch) < 150,
          "claimed %s, at (%.0f, %.0f, %.0f), shots from the perch %d" % (perch.get_claimer() == g2, up.x, up.y, up.z, g2.get_ranged_shots() - shots0))

    g3 = c.spawn(c.gc_cls, -200, -1900, 0)
    yield from frames(2)
    g3.alert(c.pawn)
    kept = True
    t0 = c.now()
    while c.now() - t0 < 3.0:
        kept = kept and perch.get_claimer() == g2
        yield
    check("A second Glass Cannon does not take a perch that is in use", kept, "claimer %s" % (perch.get_claimer().get_name() if perch.get_claimer() else None))

    c.put_player(1650, -750)                                           # 7.5 m from the perch: too close for a "back line" spot
    c.look_at(g2)
    ok = yield from wait_until(c, lambda: perch.get_claimer() is None, 3.0)
    check("Player within %.0f cm of the perch -> it gives the perch up" % d.get_editor_property("perch_min_target_distance"),
          ok, "claimer %s" % (perch.get_claimer().get_name() if perch.get_claimer() else None))

    c.put_player(2500, 1500)
    ok = yield from wait_until(c, lambda: perch.get_claimer() is not None, 4.0)
    owner = perch.get_claimer()
    if owner:
        c.kill(owner)
    yield from frames(2)
    check("A dead Glass Cannon frees its perch", ok and perch.get_claimer() is None,
          "claimed again by %s, claimer after death %s" % (owner.get_name() if owner else None, perch.get_claimer()))

    c.console("aegis.AI.Freeze 1")
    for e in (g2, g3):
        c.kill(e)
    yield from frames(2)
    for i, e in enumerate((g2, g3)):
        c.put(e, -4000 - i * 200, 3600, -500)
    c.put(perch, -4000, 3000, -500)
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
    builtins.aegis_glasscannon_results = RESULTS
    print("glasscannon test started ->", OUT)


run()
