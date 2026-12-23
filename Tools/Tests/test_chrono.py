# GDD §4.5 Chrono-Reflex · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement: Rusher_1..3, training dummies at y=2500, player starts with the Wraith):
#   exec(open(r"<project>/Tools/Tests/test_chrono.py", encoding="utf-8").read())
# Results: Saved/Tests/chrono_results.txt and builtins.aegis_chrono_results.
# Durations are measured in REAL seconds (time.perf_counter), because Chrono changes world time.

import unreal, builtins, os, time

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "chrono_results.txt")
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def near(a, b, tol):
    return abs(a - b) <= tol


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def tag(name):
    t = unreal.GameplayTag()
    t.import_text('(TagName="%s")' % name)
    return t


def tags(name):
    c = unreal.GameplayTagContainer()
    c.import_text('(GameplayTags=((TagName="%s")))' % name)
    return c


def rt():
    return time.perf_counter()


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.chrono = self.pawn.get_chrono()
        self.asc = unreal.AbilitySystemLibrary.get_ability_system_component(self.pawn)
        self.inv = self.pawn.get_weapon_inventory()
        found = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisEnemyBase)
        self.enemies = sorted(found, key=lambda e: e.get_actor_label())
        dummies = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisTrainingDummy)
        self.dummy = sorted(dummies, key=lambda d: d.get_actor_location().x)[0]
        self.gains = []                 # (gained, new energy)
        self.chrono.on_energy_gained.add_callable(lambda g, e: self.gains.append((g, e)))
        self.glory_kills = []           # real time
        self.pawn.on_glory_kill.add_callable(lambda e: self.glory_kills.append(rt()))
        self.shots = []                 # real time
        w = self.inv.get_current_weapon()
        w.on_shot_fired.add_callable(lambda p, h: self.shots.append(rt()))
        self.deaths = {}
        for e in self.enemies:
            e.on_died.add_callable(self._died_cb(e.get_name()))

    def _died_cb(self, name):
        def cb(enemy, killer, kill_type):
            self.deaths[name] = (killer.get_name() if killer else None, kill_type, enemy.was_killed_by_headshot())
        return cb

    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def dilation(self): return unreal.GameplayStatics.get_global_time_dilation(self.world)
    def has(self, name): return self.asc.has_matching_gameplay_tag(tag(name))

    def put_player(self, x, y, face=None, z=100, yaw=None):
        self.pawn.set_actor_location(V(x, y, z), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))
        if face is not None:
            # The camera component moves with the teleport at once; the camera manager only next frame.
            cam = self.pawn.get_editor_property("first_person_camera").get_world_location()
            rot = unreal.MathLibrary.find_look_at_rotation(cam, face)
            self.pc.set_control_rotation(unreal.Rotator(0, rot.pitch, rot.yaw))
        elif yaw is not None:
            self.pc.set_control_rotation(unreal.Rotator(0, 0, yaw))

    def put(self, e, x, y, yaw=None):
        e.set_actor_location(V(x, y, 92), False, True)
        if yaw is not None:
            e.set_actor_rotation(unreal.Rotator(0, 0, yaw), True)


def wait_real(seconds):
    t0 = rt()
    while rt() - t0 < seconds:
        yield


def wait_until_real(fn, timeout):
    t0 = rt()
    while not fn() and rt() - t0 < timeout:
        yield
    return fn()


def hold_real(action, seconds, x=1.0, y=0.0):
    t0 = rt()
    while rt() - t0 < seconds:
        IS.inject_action(I + action, x, y, 0.0)
        yield


def walk_distance(c, seconds):
    """Walk forward from rest for `seconds` real seconds, return the distance."""
    c.put_player(-1500, 0, yaw=0)
    yield from wait_real(0.2)
    p0 = c.pawn.get_actor_location()
    yield from hold_real("IA_Move", seconds, 0.0, 1.0)
    return (c.pawn.get_actor_location() - p0).length()


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    c.console("aegis.Chrono.Infinite 0")
    yield
    r1, r2, r3 = c.enemies[0], c.enemies[1], c.enemies[2]
    ch = c.chrono
    w = c.inv.get_current_weapon()

    # ---- 1. Start rules ----
    ch.set_energy(0)
    a0 = c.pawn.toggle_chrono()
    ch.set_energy(20)
    a20 = c.pawn.toggle_chrono()
    ch.set_energy(100)
    a100 = c.pawn.toggle_chrono()
    t_start = rt()
    yield
    check("Q: refused at 0 % and 20 %, starts at 100 % (minimum 25 %)", not a0 and not a20 and a100 and ch.is_chrono_active(),
          "0%%: %s, 20%%: %s, 100%%: %s" % (a0, a20, a100))
    check("On: world 0.25, player x4, weapon x4, State.Chrono.Active",
          near(c.dilation(), 0.25, 1e-4) and near(c.pawn.custom_time_dilation, 4.0, 1e-4) and near(w.custom_time_dilation, 4.0, 1e-4)
          and c.has("State.Chrono.Active"),
          "world %.3f, player %.2f, weapon %.2f, tag %s" % (c.dilation(), c.pawn.custom_time_dilation, w.custom_time_dilation, c.has("State.Chrono.Active")))
    yield from wait_real(0.3)
    pp = c.pawn.get_editor_property("first_person_camera").get_editor_property("post_process_settings")
    sat = pp.get_editor_property("color_saturation")
    check("Look: blend to full in 0.15 s, tuning saturation, edge fringe on; sound mix pushed",
          near(ch.get_look_alpha(), 1.0, 1e-4) and near(sat.x, unreal.load_asset("/Game/Aegis/Data/DA_CombatTuning").get_editor_property("chrono_saturation"), 1e-3) and pp.get_editor_property("scene_fringe_intensity") > 0.0 and ch.is_sound_mix_pushed(),
          "alpha %.2f, saturation %.2f, fringe %.2f, mix %s" % (ch.get_look_alpha(), sat.x, pp.get_editor_property("scene_fringe_intensity"), ch.is_sound_mix_pushed()))

    # ---- 2. Full bar = 4.0 real seconds ----
    yield from wait_until_real(lambda: not ch.is_chrono_active(), 8.0)
    t_end = rt()
    dt = t_end - t_start
    check("Full bar lasts 4.0 s real time, then off with 0 %", near(dt, 4.0, 0.12) and ch.get_energy() == 0.0,
          "%.3f s, bar %.1f %%" % (dt, ch.get_energy()))
    yield
    check("Off: world 1, player 1, weapon 1, tag removed, mix popped",
          near(c.dilation(), 1.0, 1e-4) and near(c.pawn.custom_time_dilation, 1.0, 1e-4) and near(w.custom_time_dilation, 1.0, 1e-4)
          and not c.has("State.Chrono.Active") and not ch.is_sound_mix_pushed(),
          "world %.3f, player %.2f, weapon %.2f, tag %s, mix %s" % (c.dilation(), c.pawn.custom_time_dilation, w.custom_time_dilation,
                                                                 c.has("State.Chrono.Active"), ch.is_sound_mix_pushed()))

    # ---- 3. 1.0 s cooldown, early cancel keeps the bar ----
    ch.set_energy(100)
    yield from wait_real(0.5 - (rt() - t_end))
    early = c.pawn.toggle_chrono()
    yield from wait_real(1.1 - (rt() - t_end))
    later = c.pawn.toggle_chrono()
    check("Cooldown: refused 0.5 s after the end, starts again after 1.1 s", not early and later,
          "at 0.5 s: %s, at 1.1 s: %s" % (early, later))
    t0 = rt()
    yield from wait_real(1.0)
    c.pawn.toggle_chrono()
    kept = ch.get_energy()
    used = rt() - t0
    check("Q again = early cancel, the rest of the bar stays", not ch.is_chrono_active() and near(kept, 100 - 25 * used, 2.0) and near(c.dilation(), 1.0, 1e-4),
          "after %.2f s: bar %.1f %% (expected %.1f), world %.2f" % (used, kept, 100 - 25 * used, c.dilation()))
    yield from wait_real(1.1)

    # ---- 4. The player stays at real time ----
    c.console("aegis.Chrono.Infinite 1")
    d_normal = yield from walk_distance(c, 0.8)
    ch.start_chrono()
    yield
    d_chrono = yield from walk_distance(c, 0.8)
    check("Player walks the same distance per real second in Chrono", ch.is_chrono_active() and d_normal > 100 and near(d_chrono / d_normal, 1.0, 0.1),
          "0.8 s walk: normal %.0f cm, Chrono %.0f cm (ratio %.2f)" % (d_normal, d_chrono, d_chrono / max(d_normal, 1)))

    # The Wraith keeps its fire rate in real time (the rate itself is tuning: DA_Weapon_Wraith)
    c.put_player(-2800, 2500, face=c.dummy.get_actor_location() + V(0, 0, 60))
    c.dummy.set_actor_location(V(-1800, 2500, 0), False, True)
    yield from wait_real(0.2)
    c.shots.clear()
    yield from hold_real("IA_Fire", 1.0)
    yield from wait_real(0.1)
    n = len(c.shots)
    rpm = 60.0 * (n - 1) / (c.shots[-1] - c.shots[0]) if n > 2 else 0.0
    want = unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_Wraith").get_editor_property("rpm")
    check("Wraith keeps its fire rate in real time during Chrono", near(rpm, want, 0.07 * want) and abs(n - 1 - want / 60.0) <= 2,
          "%d shots in 1.0 real s, %.0f RPM (data %.0f)" % (n, rpm, want))
    IS.inject_action(I + "IA_Reload", 1.0)
    yield; yield
    ch.stop_chrono()
    yield from wait_real(1.1)

    # ---- 5. Enemies run at 0.25 ----
    c.put(r1, 2600, 2600)
    c.put(r3, 2900, 2600)
    c.put(r2, 0, -2400, 90)
    c.put_player(0, 2000, yaw=-90)
    c.console("aegis.AI.Freeze 0")
    yield
    r2.get_controller().set_target(c.pawn)
    yield from wait_real(1.0)
    p0 = r2.get_actor_location(); yield from wait_real(0.5)
    v_normal = (r2.get_actor_location() - p0).length() / 0.5
    ch.start_chrono()
    c.put(r2, 0, -2400, 90)
    yield from wait_real(2.0)
    p0 = r2.get_actor_location(); yield from wait_real(0.5)
    v_chrono = (r2.get_actor_location() - p0).length() / 0.5
    check("Rusher runs at 0.25 speed (real time) during Chrono", v_normal > 400 and near(v_chrono / v_normal, 0.25, 0.04),
          "normal %.0f cm/s, Chrono %.0f cm/s (ratio %.3f)" % (v_normal, v_chrono, v_chrono / max(v_normal, 1)))

    # ---- 6. aegis.AI.Freeze and Chrono do not overwrite each other ----
    c.console("aegis.AI.Freeze 1"); yield
    frozen = (r2.custom_time_dilation, c.dilation())
    c.console("aegis.AI.Freeze 0"); yield
    thawed = (r2.custom_time_dilation, c.dilation())
    check("Freeze in Chrono: enemy 0 then back to 1, world stays 0.25", frozen == (0.0, 0.25) and thawed == (1.0, 0.25),
          "frozen (enemy, world) %s, unfrozen %s" % (frozen, thawed))
    c.console("aegis.AI.Freeze 1"); yield

    # ---- 7. Glory kill under Chrono: 0.8 real seconds, +25 ----
    c.put(r2, 2600, -2600)
    c.put(r1, 0, -2000, 90)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r1, 180.0, unreal.GameplayTag(), None)
    c.put_player(0, -2220, face=r1.get_actor_location())
    c.gains.clear()
    t0 = rt()
    c.console("aegis.GloryKill.Force 0")                       # the moves have different lengths; GDD: 0.8-1.1 s
    ok = c.pawn.try_glory_kill()
    yield from wait_until_real(lambda: len(c.glory_kills) > 0, 4.0)
    c.console("aegis.GloryKill.Force -1")
    dt = (c.glory_kills[0] - t0) if c.glory_kills else -1
    length = unreal.load_asset("/Game/Aegis/Data/DA_FPRig").get_editor_property("glory_kills")[0].get_editor_property("duration")
    check("Glory kill under Chrono takes its own length in real time (player clock, not four times that)", ok and ch.is_chrono_active() and length - 0.1 <= dt <= length + 0.35,
          "started %s, Chrono on %s, %.3f real s" % (ok, ch.is_chrono_active(), dt))
    g = [round(x[0], 2) for x in c.gains]
    check("Glory kill: +25 % (and not +10 on top)", g == [25.0] and c.deaths.get(r1.get_name(), (0, 0))[1] == unreal.AegisKillType.GLORY_KILL,
          "gains %s, death %s" % (g, c.deaths.get(r1.get_name())))
    ch.stop_chrono()
    c.console("aegis.Chrono.Infinite 0")
    yield from wait_real(1.1)

    # ---- 8. Headshot kill with the Wraith: +15 ----
    c.put(r3, -1800, 2500, 180)
    c.dummy.set_actor_location(V(-2800, -2500, 0), False, True)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r3, 180.0, unreal.GameplayTag(), None)   # 20 health left
    head = r3.get_editor_property("head").get_world_location()
    c.put_player(-2800, 2500, face=head)
    yield from wait_real(0.4)
    # The teleported model settles into its idle pose: aim at where the head is now, right before the shot.
    # Turn only: a second teleport lifts the player 10 cm, the camera drops again and the shot hits the neck.
    rot = unreal.MathLibrary.find_look_at_rotation(c.pc.player_camera_manager.get_camera_location(), r3.get_editor_property("head").get_world_location())
    c.pc.set_control_rotation(unreal.Rotator(0, rot.pitch, rot.yaw))
    yield
    hp0 = r3.get_health()
    ch.set_energy(0)
    c.gains.clear()
    IS.inject_action(I + "IA_Fire", 1.0)
    yield; yield; yield
    yield from wait_until_real(lambda: r3.is_dead(), 1.0)
    d = c.deaths.get(r3.get_name())
    check("Wraith headshot kill: +15 % (Damage.Headshot reaches the enemy)", d is not None and d[2] and [round(x[0], 2) for x in c.gains] == [15.0] and near(ch.get_energy(), 15.0, 0.01),
          "death %s, gains %s, bar %.1f, hp %.0f -> %.0f, mag %d" % (d, [round(x[0], 2) for x in c.gains], ch.get_energy(), hp0, r3.get_health(),
                                                                  c.inv.get_current_weapon().get_ammo_in_magazine()))

    # ---- 9. Slide kick: +3 ----
    c.put(r2, 0, -1200)
    c.put_player(0, -2200, face=r2.get_actor_location())
    ch.set_energy(0)
    c.gains.clear()
    yield from hold_real("IA_Move", 0.6, 0.0, 1.0)
    t0 = rt()
    while not c.gains and rt() - t0 < 1.5:
        IS.inject_action(I + "IA_Move", 0.0, 1.0, 0.0)
        IS.inject_action(I + "IA_Slide", 1.0)
        yield
    check("Slide kick stagger: +3 %", [round(x[0], 2) for x in c.gains] == [3.0] and 3.0 <= ch.get_energy() < 10.0,
          "gains %s, bar %.1f" % ([round(x[0], 2) for x in c.gains], ch.get_energy()))
    yield from wait_real(0.5)

    # ---- 10. Kill by another actor: nothing; Overdrive doubles ----
    ch.set_energy(0)
    c.gains.clear()
    unreal.AegisDamageLibrary.apply_damage(r3, r2, 30.0, unreal.GameplayTag(), None)   # not the player's hit
    yield
    check("Damage from someone else gives no bar", c.gains == [], "gains %s" % c.gains)

    unreal.AbilitySystemLibrary.add_loose_gameplay_tags(c.pawn, tags("State.Overdrive.Active"), False)
    yield
    c.gains.clear()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r2, 1000.0, unreal.GameplayTag(), None)   # body kill
    yield
    d = c.deaths.get(r2.get_name())
    check("Body kill in Overdrive: +10 % x2 = +20 %", d is not None and d[1] == unreal.AegisKillType.NORMAL and not d[2]
          and [round(x[0], 2) for x in c.gains] == [20.0],
          "death %s, gains %s" % (d, [round(x[0], 2) for x in c.gains]))
    unreal.AbilitySystemLibrary.remove_loose_gameplay_tags(c.pawn, tags("State.Overdrive.Active"), False)
    yield
    c.gains.clear()
    ch.gain_energy(10.0)
    check("Without Overdrive a +10 gain is +10", [round(x[0], 2) for x in c.gains] == [10.0], "gains %s" % c.gains)

    # ---- 11. aegis.Chrono.Infinite ----
    c.console("aegis.Chrono.Infinite 1")
    yield
    ch.start_chrono()
    yield from wait_real(2.0)
    full = ch.get_energy()
    still = ch.is_chrono_active()
    ch.stop_chrono()
    c.console("aegis.Chrono.Infinite 0")
    check("aegis.Chrono.Infinite 1: bar stays 100 % after 2 s", still and full == 100.0, "active %s, bar %.1f" % (still, full))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        try:
            c.chrono.stop_chrono()
        except Exception:
            pass
        c.console("aegis.Chrono.Infinite 0")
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
    builtins.aegis_chrono_results = RESULTS
    print("chrono test started ->", OUT)


run()
