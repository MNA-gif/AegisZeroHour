# GDD §4.9 Stealth takedown (F behind, <= 150 cm, not in Combat, 1.2 s, silent, witnesses Suspicious) and fuse boxes
# (E hold 1.5 s, lights out = sight range -50 %, 1-2 enemies come to check, can be switched back) · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement):
#   exec(open(r"<project>/Tools/Tests/test_takedown.py", encoding="utf-8").read())
# Results: Saved/Tests/takedown_results.txt and builtins.aegis_takedown_results.

import unreal, builtins, os, math

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "takedown_results.txt")
RUSHER = "/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher"
IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
A = unreal.AegisAlarmState
RESULTS = []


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
        self.hud = self.pc.get_hud()
        self.cls = unreal.load_asset(RUSHER).generated_class()
        self.ct = unreal.load_asset("/Game/Aegis/Data/DA_CombatTuning")
        self.t = unreal.load_asset("/Game/Aegis/Data/DA_DetectionTuning")
        self.temp = []
        self.kills = []

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def enemy(self, x, y, yaw):
        e = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, self.cls, V(x, y, 110), unreal.Rotator(0, 0, yaw))
        e.get_movement_component().disable_movement()     # stand still (Suspicious enemies would walk)
        e.on_died.add_callable(lambda enemy, killer, kill_type: self.kills.append((enemy.get_name(), kill_type)))
        return e

    def spawn(self, cls, x, y, z=100, yaw=0.0):
        a = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, cls, V(x, y, z), unreal.Rotator(0, 0, yaw))
        self.temp.append(a)
        return a

    def gone(self, e):
        if not e.is_dead():
            unreal.AegisDamageLibrary.apply_damage(None, e, 10000.0, unreal.GameplayTag(), None)
        e.set_actor_location(V(-4000, 4000, -500), False, True)

    def put_player(self, x, y, yaw=0.0, pitch=0.0):
        self.pawn.set_actor_location(V(x, y, 100), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))
        self.pc.set_control_rotation(unreal.Rotator(0, pitch, yaw))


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


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 0")
    c.console("aegis.God 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        c.gone(e)
    yield from frames(2)
    ct, t = c.ct, c.t
    check("GDD numbers: takedown 150 cm and 1.2 s; fuse box hold 1.5 s",
          ct.stealth_takedown_range == 150 and abs(ct.stealth_takedown_duration - 1.2) < 1e-4 and abs(t.fuse_hold_time - 1.5) < 1e-4,
          "%.0f cm, %.2f s, hold %.2f s" % (ct.stealth_takedown_range, ct.stealth_takedown_duration, t.fuse_hold_time))

    # ---------------- when F works ----------------
    e = c.enemy(1500, 1500, 0)                                # faces +X
    yield from frames(2)
    cases = {}
    for name, (x, y) in {"behind 1.3 m": (1370, 1500), "in front 1.3 m": (1630, 1500), "side 1.3 m": (1500, 1630), "behind 2 m": (1300, 1500)}.items():
        c.put_player(x, y, 0)
        yield from frames(2)
        cases[name] = (c.pawn.get_stealth_takedown_target() == e, c.hud.get_prompt_text())
    e.get_detection().force_alarm_state(A.COMBAT)
    c.put_player(1370, 1500, 0)
    yield from frames(2)
    cases["behind, enemy in Combat"] = (c.pawn.get_stealth_takedown_target() == e, c.hud.get_prompt_text())
    ok = cases["behind 1.3 m"][0] and cases["behind 1.3 m"][1] == "[F] Takedown" and not any(v[0] or v[1] for k, v in cases.items() if k != "behind 1.3 m")
    check("Takedown only from behind (<= 1.5 m, rear arc) and not in Combat; the HUD shows \"[F] Takedown\" only then", ok, "%s" % cases)
    c.gone(e)
    yield from frames(2)

    # ---------------- the takedown ----------------
    v = c.enemy(1500, 0, 0)                                   # victim faces +X
    w = c.enemy(-400, 0, 0)                                   # witness 19 m behind the player, looking at it
    n = c.enemy(2500, 900, 0)                                 # facing away: sees nothing
    yield from frames(2)
    c.put_player(1370, 0, 0)
    yield from frames(2)
    c.kills.clear()
    IS.inject_action(I + "IA_Execute", 1.0)                   # a real F press
    yield from frames(2)
    started = c.pawn.is_in_glory_kill() and not v.is_dead()
    t0 = c.now()
    move = str(c.pawn.get_fp_rig().get_move_name())
    yield from wait_until(c, lambda: not c.pawn.is_in_glory_kill(), 3.0)
    took = c.now() - t0
    yield from frames(2)
    check("It is animated: a TD_ move on the arms rig, the body goes limp", move.startswith("TD_") and v.is_dead(), "move '%s', dead %s" % (move, v.is_dead()))
    kill = [k for k in c.kills if k[0] == v.get_name()]
    check("F behind it: a %.1f s takedown, then it dies with kill type StealthTakedown; input free again" % ct.stealth_takedown_duration,
          started and abs(took - ct.stealth_takedown_duration) < 0.15 and kill and kill[0][1] == unreal.AegisKillType.STEALTH_TAKEDOWN and not c.pawn.is_in_glory_kill(),
          "started %s, took %.2f s, kill %s" % (started, took, kill))
    check("Silent: nobody heard a noise; the body stays %.0f s (killed outside Combat)" % t.stealth_corpse_life_span,
          w.get_detection().get_noises_heard() == 0 and n.get_detection().get_noises_heard() == 0 and v.get_life_span() > t.stealth_corpse_life_span - 2,
          "noises %d / %d, body %.1f s" % (w.get_detection().get_noises_heard(), n.get_detection().get_noises_heard(), v.get_life_span()))
    c.put_player(-2800, -2800, 0)                             # leave before the witness detects
    yield from wait(c, 0.5)
    check("An enemy that saw it -> Suspicious (not Search, not Combat); one looking away stays Hidden",
          st(w) == A.SUSPICIOUS and w.get_detection().get_takedowns_witnessed() >= 1 and st(n) == A.HIDDEN and n.get_detection().get_takedowns_witnessed() == 0,
          "witness %s (%d), other %s" % (st(w), w.get_detection().get_takedowns_witnessed(), st(n)))
    for x in (v, w, n):
        c.gone(x)
    yield from frames(2)

    # ---------------- fuse box ----------------
    box = c.spawn(unreal.AegisFuseBox, -2500, -2500, 45, 0)  # faces +X
    vol = c.spawn(unreal.AegisLightVolume, -2000, -2000, 100)
    vol.set_actor_scale3d(V(2.0, 2.0, 1.0))                   # 20 x 20 m
    vol.set_light_level(1.0)
    lamp = c.spawn(unreal.PointLight, -2400, -2500, 300)
    box.set_editor_property("light_volumes", [vol])
    box.set_editor_property("lights", [lamp])
    near = [c.enemy(-1500, -2500, 0), c.enemy(-1200, -1800, 0), c.enemy(-900, -2900, 0)]
    far = c.enemy(2500, 2500, 0)
    yield from frames(2)
    c.put_player(-2340, -2500, 180, -35)
    yield from frames(3)
    focus = c.pawn.get_focused_interactable() == box
    prompt = c.hud.get_prompt_text()
    lit_range = near[0].get_detection().get_sight_radius_now()
    c.pawn.start_interact()
    yield from wait(c, 0.75)
    mid = (c.pawn.get_interact_progress(), c.hud.get_hold_fill(), box.are_lights_on())
    c.pawn.stop_interact()                                    # released early: nothing happens
    yield from wait(c, 1.0)
    early = box.are_lights_on()
    check("Looking at the box: \"[E] Lights off\"; holding E fills the ring; released before %.1f s = nothing" % t.fuse_hold_time,
          focus and prompt == "[E] Lights off" and 0.4 < mid[0] < 0.6 and abs(mid[1] - mid[0]) < 0.05 and mid[2] and early,
          "focus %s, prompt '%s', at 0.75 s progress %.2f ring %.2f, lights on %s / %s" % (focus, prompt, mid[0], mid[1], mid[2], early))
    c.pawn.start_interact()
    t0 = c.now()
    yield from wait_until(c, lambda: not box.are_lights_on(), 3.0)
    took = c.now() - t0
    yield from frames(2)
    lamp_vis = lamp.get_component_by_class(unreal.PointLightComponent).is_visible()
    dark_range = near[0].get_detection().get_sight_radius_now()
    checkers = box.get_last_checkers()
    check("Held %.1f s: lights off (volume dark, lamp off); sight range %.0f -> %.0f cm (about -50 %%)" % (t.fuse_hold_time, lit_range, dark_range),
          abs(took - t.fuse_hold_time) < 0.15 and abs(vol.get_editor_property("light_level")) < 1e-4 and not lamp_vis and abs(dark_range - lit_range * 0.48) < 30,
          "took %.2f s, level %.2f, lamp visible %s" % (took, vol.get_editor_property("light_level"), lamp_vis))
    names = sorted(x.get_name() for x in checkers)
    nearest = sorted(near, key=lambda x: d2(x.get_actor_location(), box.get_actor_location()))
    ok = 1 <= len(checkers) <= 2 and all(st(x) == A.SUSPICIOUS for x in checkers) and all(d2(x.get_detection().get_last_stimulus_location(), box.get_check_point()) < 60 for x in checkers) \
        and [x.get_name() for x in nearest[:len(checkers)]] == [x.get_name() for x in sorted(checkers, key=lambda x: d2(x.get_actor_location(), box.get_actor_location()))] \
        and st(far) == A.HIDDEN and all(st(x) == A.HIDDEN for x in near if x not in checkers)
    check("1-2 of the nearest enemies turn Suspicious and go to check the box; the rest and a far one stay Hidden",
          ok, "%d checkers %s, far %s, near %s" % (len(checkers), names, st(far), [(x.get_name(), str(st(x)), round(d2(x.get_detection().get_last_stimulus_location(), box.get_check_point()))) for x in near]))
    c.pawn.stop_interact()
    yield
    prompt_on = c.hud.get_prompt_text()
    c.pawn.start_interact()
    yield from wait_until(c, lambda: box.are_lights_on(), 3.0)
    yield
    c.pawn.stop_interact()
    check("Switched back on: \"[E] Lights on\" -> volume level and lamp restored",
          prompt_on == "[E] Lights on" and box.are_lights_on() and abs(vol.get_editor_property("light_level") - 1.0) < 1e-4
          and lamp.get_component_by_class(unreal.PointLightComponent).is_visible(),
          "prompt '%s', level %.2f" % (prompt_on, vol.get_editor_property("light_level")))
    for x in near + [far]:
        c.gone(x)
    yield from frames(2)


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        try:
            c.pawn.stop_interact()
        except Exception:
            pass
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
    builtins.aegis_takedown_results = RESULTS
    print("takedown test started ->", OUT)


run()
