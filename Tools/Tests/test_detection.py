# GDD §4.9 Stealth detection model (sight cone / range, light, stance, noise, meter arc) · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement):
#   exec(open(r"<project>/Tools/Tests/test_detection.py", encoding="utf-8").read())
# Results: Saved/Tests/detection_results.txt and builtins.aegis_detection_results.

import unreal, builtins, os, math

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "detection_results.txt")
RUSHER = "/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher"
IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
N = unreal.AegisNoiseType
STG = unreal.AegisDetectionStage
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
        self.hud = self.pc.get_hud()
        self.cls = unreal.load_asset(RUSHER).generated_class()
        self.data = unreal.load_asset("/Game/Aegis/Characters/Enemies/Rusher/DA_Enemy_Rusher")
        self.t = unreal.load_asset("/Game/Aegis/Data/DA_DetectionTuning")
        self.spawned = []

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def enemy(self, x, y, yaw):
        e = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, self.cls, V(x, y, 110), unreal.Rotator(0, 0, yaw))
        e.get_movement_component().disable_movement()     # Suspicious walks to the player (GDD 4.9); fill times are measured standing
        self.spawned.append(e)
        return e

    def gone(self, e):
        if not e.is_dead():
            unreal.AegisDamageLibrary.apply_damage(None, e, 10000.0, unreal.GameplayTag(), None)
        e.set_actor_location(V(-4000, 4000, -500), False, True)

    def put_player(self, x, y, yaw=0.0):
        self.pawn.set_actor_location(V(x, y, 100), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))
        self.pc.set_control_rotation(unreal.Rotator(0, 0, yaw))

    def light(self, x, y, level, extent=600):
        v = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, unreal.AegisLightVolume, V(x, y, 100), unreal.Rotator(0, 0, 0))
        v.set_actor_scale3d(V(extent / 500.0, extent / 500.0, 1.0))
        v.set_light_level(level)
        return v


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


def time_to_detect(c, e, timeout):
    """Seconds until e's meter is full (or -1)."""
    d = e.get_detection()
    t0 = c.now()
    ok = yield from wait_until(c, lambda: d.is_detected(), timeout)
    return (c.now() - t0) if ok else -1.0


def fill_time(c, dist, rng, light=1.0, stance=1.0):
    t = c.t
    alpha = min(1.0, max(0.0, (dist - t.near_distance) / max(rng - t.near_distance, 1.0)))
    time = t.fill_time_near + (t.fill_time_far - t.fill_time_near) * alpha
    return time / (stance * (t.dark_fill_multiplier + (1 - t.dark_fill_multiplier) * light))


def scenario(c):
    yield
    t = c.t
    c.console("aegis.AI.Freeze 0")
    c.console("aegis.God 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        c.gone(e)
    yield from frames(2)

    # ---------------- data (GDD §4.9) ----------------
    check("GDD numbers: cone 70 deg, range 2500 cm (dark 1200), crouch x0.5 / run x1.0 / slide-dash x1.5",
          c.data.get_editor_property("sight_cone_degrees") == 70 and c.data.get_editor_property("sight_radius") == 2500
          and t.dark_sight_radius == 1200 and t.crouch_multiplier == 0.5 and t.run_multiplier == 1.0 and t.slide_dash_multiplier == 1.5, "")
    check("GDD noise radii: suppressed 500, gunshot 4000, dash 800, ground slam 2000 cm",
          (t.suppressed_gunshot_noise_radius, t.gunshot_noise_radius, t.dash_noise_radius, t.ground_slam_noise_radius) == (500, 4000, 800, 2000),
          "%s" % [t.suppressed_gunshot_noise_radius, t.gunshot_noise_radius, t.dash_noise_radius, t.ground_slam_noise_radius])

    # ---------------- sight fills the meter; full = target ----------------
    c.put_player(0, 0, 0)                                     # the camera looks at the enemy (the arc is on screen)
    e = c.enemy(1000, 0, 180)                                 # 10 m in front of it, lit, standing
    d = e.get_detection()
    yield from frames(2)
    expect = fill_time(c, 1000, c.data.get_editor_property("sight_radius"))
    samples = []
    t0 = c.now()
    while not d.is_detected() and c.now() - t0 < expect + 2.0:
        samples.append((c.now() - t0, d.get_meter(), d.get_stage(), c.hud.get_detection_arcs_shown(), list(c.hud.get_detection_arc_colors())))
        yield
    took = c.now() - t0 if d.is_detected() else -1
    yield from frames(2)
    check("Standing in the open at 10 m: the meter fills in %.2f s (closer = faster), then it is detected" % expect,
          took > 0 and abs(took - expect) < 0.2, "took %.2f s" % took)
    check("Full meter -> the AI takes the player as target", e.get_controller().get_target() == c.pawn, "target %s" % e.get_controller().get_target())
    white = [s for s in samples if 0.05 < s[1] < t.suspicious_threshold - 0.05]
    yellow = [s for s in samples if s[1] > t.suspicious_threshold + 0.05]
    w_ok = bool(white) and all(s[2] == STG.NOTICING and s[3] >= 1 and s[4] and s[4][0].r > 0.9 and s[4][0].g > 0.9 and s[4][0].b > 0.9 for s in white)
    y_ok = bool(yellow) and all(s[2] == STG.SUSPICIOUS and s[3] >= 1 and s[4] and s[4][0].b < 0.3 and s[4][0].g > 0.6 for s in yellow)
    check("HUD arc over the enemy while filling: white, then yellow from %.0f %%" % (t.suspicious_threshold * 100), w_ok and y_ok,
          "white samples %d ok %s, yellow samples %d ok %s" % (len(white), w_ok, len(yellow), y_ok))
    red = c.hud.get_detection_arc_colors()
    shown_red = c.hud.get_detection_arcs_shown() >= 1 and red and red[0].r > 0.9 and red[0].g < 0.3
    yield from wait(c, t.detected_show_time + 0.3)
    check("Detected: a full red arc for %.0f s, then hidden" % t.detected_show_time,
          shown_red and c.hud.get_detection_arcs_shown() == 0, "red %s, after %d" % (shown_red, c.hud.get_detection_arcs_shown()))
    c.gone(e)

    # ---------------- not seen: behind, too far, behind a wall ----------------
    cases = []
    e = c.enemy(500, 0, 0)                                    # 5 m away but facing away
    c.put_player(0, 0, 0)
    yield from wait(c, 1.5)
    cases.append(("behind it at 5 m", e.get_detection().get_meter()))
    c.gone(e)
    e = c.enemy(2700, 0, 180)                                 # 27 m in front
    yield from wait(c, 1.5)
    cases.append(("27 m in front", e.get_detection().get_meter()))
    c.gone(e)
    e = c.enemy(800, -1200, 90)                               # Block_300 between it and the player
    c.put_player(800, -200)
    yield from wait(c, 1.5)
    cases.append(("behind Block_300", e.get_detection().get_meter()))
    c.gone(e)
    check("Out of the 70 deg cone, beyond 25 m, or behind a wall: the meter stays empty",
          all(m == 0 for _, m in cases), "%s" % ["%s %.2f" % x for x in cases])

    # ---------------- stance: crouch x0.5 ----------------
    c.put_player(0, 0, 180)
    c.pawn.crouch(False)
    yield from frames(5)
    e = c.enemy(1000, 0, 180)
    expect = fill_time(c, 1000, 2500, stance=0.5)
    took = yield from time_to_detect(c, e, expect + 2.0)
    stance = e.get_detection().get_stance_multiplier_now()
    c.pawn.un_crouch(False)
    check("Crouching at 10 m: x0.5 -> %.2f s" % expect, took > 0 and abs(took - expect) < 0.25 and stance == 0.5, "took %.2f s, stance x%.1f" % (took, stance))
    c.gone(e)
    yield from frames(5)

    # ---------------- light: dark volume ----------------
    vol = c.light(0, 0, 0.0)
    c.put_player(0, 0, 180)
    e = c.enemy(1600, 0, 180)                                 # lit: would see at 16 m; dark range is 12 m
    yield from wait(c, 1.5)
    far_meter, rng = e.get_detection().get_meter(), e.get_detection().get_sight_radius_now()
    c.gone(e)
    e = c.enemy(1000, 0, 180)
    expect = fill_time(c, 1000, 1200, light=0.0)
    took = yield from time_to_detect(c, e, expect + 2.0)
    check("Player in a dark light volume: sight range 1200 cm (16 m unseen), and at 10 m the meter fills x%.1f slower -> %.2f s"
          % (1.0 / t.dark_fill_multiplier, expect),
          far_meter == 0 and abs(rng - 1200) < 1 and took > 0 and abs(took - expect) < 0.35,
          "meter at 16 m %.2f, range %.0f, took %.2f s" % (far_meter, rng, took))
    c.gone(e)
    vol.set_light_level(1.0)
    vol.destroy_actor()

    # ---------------- drain ----------------
    c.put_player(0, 0, 180)
    e = c.enemy(1500, 0, 180)
    d = e.get_detection()
    yield from wait_until(c, lambda: d.get_meter() >= 0.4, 4.0)
    c.put_player(-3000, 0, 180)                               # out of its range
    m0 = d.get_meter()
    yield from wait(c, t.drain_delay - 0.3)
    m1 = d.get_meter()
    yield from wait(c, 1.3)
    m2 = d.get_meter()
    check("Out of sight: the meter holds for %.0f s, then drains %.1f/s" % (t.drain_delay, t.drain_per_second),
          abs(m1 - m0) < 0.01 and m2 < m1 - 0.1 and not d.is_detected(), "%.2f -> %.2f -> %.2f" % (m0, m1, m2))
    c.gone(e)

    # ---------------- noise ----------------
    c.put_player(0, 0, 180)                                   # shoot away from the enemies (the bullet must not hit them)
    e = c.enemy(3000, 0, 0)                                   # 30 m, facing away: cannot see
    far = c.enemy(4500, 0, 0)                                 # 45 m: outside the 40 m gunshot radius
    yield from frames(3)
    d = e.get_detection()
    gun = c.pawn.get_weapon_inventory().get_current_weapon()
    if gun.is_suppressor_attached():                          # the Wraith starts with the temporary suppressor (GDD §6)
        gun.toggle_suppressor()
    IS.inject_action(I + "IA_Fire", 1.0)                      # a real unsuppressed shot
    yield from frames(3)
    one = (d.get_noises_heard(), d.get_meter(), d.get_last_stimulus_location())
    yield from wait(c, 0.3)
    IS.inject_action(I + "IA_Fire", 1.0)
    yield from wait_until(c, lambda: d.is_detected(), 1.0)
    check("Gunshot heard 30 m away (radius 40 m): +%.1f meter per shot, 2 shots = detected; 45 m away hears nothing" % t.noise_gain,
          one[0] == 1 and abs(one[1] - t.noise_gain) < 0.01 and one[2].x < 100 and d.is_detected()
          and far.get_detection().get_noises_heard() == 0 and e.get_controller().get_target() == c.pawn,
          "first shot: heard %d meter %.2f at x %.0f; detected %s; 45 m heard %d" % (one[0], one[1], one[2].x, d.is_detected(), far.get_detection().get_noises_heard()))
    c.gone(e); c.gone(far)
    yield from wait(c, 1.0)                                   # let the weapon stop firing
    radii = []
    for typ, r in ((N.SUPPRESSED_GUNSHOT, 500), (N.DASH, 800), (N.GROUND_SLAM, 2000)):
        a = c.enemy(r - 100, 0, 0)
        b = c.enemy(-(r + 100), 0, 180)
        yield from frames(2)
        a0, b0 = a.get_detection().get_noises_heard(), b.get_detection().get_noises_heard()
        unreal.AegisDetectionComponent.report_noise(c.world, V(0, 0, 100), typ, c.pawn)
        radii.append((str(typ), a.get_detection().get_noises_heard() - a0, b.get_detection().get_noises_heard() - b0))
        c.gone(a); c.gone(b)
        yield
    check("Suppressed 5 m, dash 8 m, ground slam 20 m: heard just inside, not just outside", all(x[1] == 1 and x[2] == 0 for x in radii), "%s" % radii)
    e = c.enemy(600, 0, 0)                                    # facing away, 6 m: a real dash (800 cm) is heard
    yield from frames(3)
    IS.inject_action(I + "IA_Dash", 1.0)
    yield from frames(4)
    check("A real dash 6 m from an enemy is heard", e.get_detection().get_noises_heard() >= 1, "heard %d" % e.get_detection().get_noises_heard())
    c.gone(e)

    # ---------------- damage = instant, no arc ----------------
    c.put_player(0, 0, 0)
    e = c.enemy(1500, 0, 0)
    yield from frames(2)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, e, 5.0, unreal.GameplayTag(), None)
    yield from frames(2)
    check("Shot without being seen: target at once, meter full, no arc", e.get_controller().get_target() == c.pawn
          and e.get_detection().is_detected() and c.hud.get_detection_arcs_shown() == 0,
          "target %s, arcs %d" % (e.get_controller().get_target(), c.hud.get_detection_arcs_shown()))
    c.gone(e)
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
    builtins.aegis_detection_results = RESULTS
    print("detection test started ->", OUT)


run()
