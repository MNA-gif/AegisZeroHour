# GDD §4.3 / §4.2 / §4.8 Game feel · PIE test: hit marker, FOV punch, hit-stop, ragdoll on a shot kill, dash feedback.
# Run in PIE on L_Test_Movement:  exec(open(r"<project>/Tools/Tests/test_feel.py", encoding="utf-8").read())
# Results: Saved/Tests/feel_results.txt

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "feel_results.txt")
RUSHER = "/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher"
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.rusher_class = unreal.load_asset(RUSHER).generated_class()

    def now(self): return unreal.GameplayStatics.get_real_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def fresh_enemy(self, health=None):
        self.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
        self.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
        e = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, self.rusher_class, V(-2450, 2500, 92), unreal.Rotator(0, 0, 180))
        return e

    def aim_chest(self, e):
        # A level shot from the eye goes over the head of a hunched Tripo Rusher (head top 154 cm): aim at the chest
        # like a player, not at the head (the first hit must leave the enemy alive).
        cam = self.pc.player_camera_manager.get_camera_location()
        self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, e.mesh.get_socket_location("spine_03")))


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def tap_fire(c):
    IS.inject_action(I + "IA_Fire", 1.0)
    yield
    yield
    yield


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        e.set_actor_location(V(-2800, -2500, 92), False, True)
    yield
    hud = c.pc.get_hud()

    # ---- A normal hit: marker + FOV punch + flash, enemy not dead ----
    e = c.fresh_enemy()
    for _ in range(5): yield
    c.aim_chest(e)
    yield
    base_fov = c.pawn.first_person_camera.field_of_view if hasattr(c.pawn, "first_person_camera") else None
    best_punch, best_marker = 0.0, 0.0
    yield from tap_fire(c)
    for _ in range(6):
        best_punch = max(best_punch, c.pawn.get_fov_punch())
        best_marker = max(best_marker, hud.get_hit_marker_alpha())
        yield
    check("Hit: FOV punch > 0 after a hit", best_punch > 0.05, "punch %.2f" % best_punch)
    check("Hit: HUD hit marker shows", best_marker > 0.3, "alpha %.2f" % best_marker)
    check("Hit: enemy health dropped, still alive", (not e.is_dead()) and e.get_health() < e.get_max_health(), "hp %.1f" % e.get_health())

    # ---- Killing shot: hit-stop, kill marker, ragdoll ----
    for _ in range(20):
        if e.get_health() <= 8.0: break
        unreal.AegisDamageLibrary.apply_damage(c.pawn, e, min(e.get_health() - 5.0, 30.0), unreal.GameplayTag(), None)
    yield
    c.aim_chest(e)
    yield
    hip0 = e.mesh.get_socket_location("pelvis")
    stops0 = c.pawn.get_hit_stop_count()
    seen_stop = False
    kill_marker = 0.0
    IS.inject_action(I + "IA_Fire", 1.0)
    for _ in range(40):
        seen_stop = seen_stop or c.pawn.is_in_hit_stop() or c.pawn.get_hit_stop_count() > stops0
        kill_marker = max(kill_marker, hud.get_hit_marker_alpha())
        yield
    check("Kill: enemy dead", e.is_dead(), "dead %s" % e.is_dead())
    check("Kill: hit-stop happened", seen_stop, "seen %s" % seen_stop)
    check("Kill: kill marker (kind 2)", hud.get_hit_marker_kind() == 2 and kill_marker > 0.3, "kind %d alpha %.2f" % (hud.get_hit_marker_kind(), kill_marker))
    check("Kill: global time dilation back to 1 after hit-stop", abs(unreal.GameplayStatics.get_global_time_dilation(c.world) - 1.0) < 0.001,
          "dilation %.3f" % unreal.GameplayStatics.get_global_time_dilation(c.world))
    check("Kill: body is a ragdoll (physics simulating)", e.mesh.is_simulating_physics(), "simulating %s" % e.mesh.is_simulating_physics())
    yield from wait(c, 0.8)
    hip1 = e.mesh.get_socket_location("pelvis")
    moved = (hip1 - hip0).length()
    check("Kill: ragdoll moved along the shot", moved > 40.0, "pelvis moved %.0f cm" % moved)

    # ---- Dash feedback ----
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    yield from wait(c, 0.3)
    IS.inject_action(I + "IA_Move", unreal.Vector2D(0.0, 1.0)) if False else None
    best_dash, best_fov = 0.0, 0.0
    IS.inject_action(I + "IA_Dash", 1.0)
    for _ in range(10):
        best_dash = max(best_dash, c.pawn.get_dash_streak())
        best_fov = max(best_fov, c.pawn.get_fov_punch())
        yield
    check("Dash: streak effect starts (HUD)", best_dash > 0.5, "streak %.2f" % best_dash)
    yield from wait(c, 0.6)
    check("Dash: streak fades", c.pawn.get_dash_streak() < 0.05, "streak %.2f" % c.pawn.get_dash_streak())
    c.console("aegis.AI.Freeze 0")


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
    builtins.aegis_feel_results = RESULTS
    print("feel test started ->", OUT)


run()
