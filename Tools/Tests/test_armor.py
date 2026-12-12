# Armor plates + weak points (Not in GDD; Nebil 12.12.2026) · PIE test on L_Test_Movement: Tank plates absorb shots, break off as pieces,
# armor shards drop, the broken plate's spot is a weak point and one hit there kills.
# Run: exec(open(r"<project>/Tools/Tests/test_armor.py", encoding="utf-8").read())   Results: Saved/Tests/armor_results.txt

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "armor_results.txt")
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
        self.tank_class = unreal.load_asset("/Game/Aegis/Characters/Enemies/Tank/BP_Enemy_Tank").generated_class()

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def cam(self): return self.pc.player_camera_manager.get_camera_location()

    def aim_at(self, point):
        self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(self.cam(), point))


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
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    tank = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, c.tank_class, V(-2500, 2500, 92), unreal.Rotator(0, 0, 180))
    for _ in range(8): yield
    check("Tank: 4 plates, 500 health, no weak point yet", tank.get_plates_left() == 4 and tank.get_max_health() == 500.0 and tank.get_weak_points_open() == 0,
          "plates %d hp %.0f weak %d" % (tank.get_plates_left(), tank.get_max_health(), tank.get_weak_points_open()))

    # ---- Shoot the front chest plate until it breaks ----
    hp0 = tank.get_health()
    best_kind, shots = -1, 0
    while tank.get_plates_left() == 4 and shots < 25:
        c.aim_at(tank.get_plate_location(0))
        for _ in range(3): yield
        yield from tap_fire(c)
        shots += 1
        for _ in range(4):
            if hud.get_hit_marker_alpha() > 0.2: best_kind = max(best_kind, hud.get_hit_marker_kind()) if hud.get_hit_marker_kind() != 4 else 4
            yield
        yield from wait(c, 0.12)
    check("Plate: shots on the plate break it", tank.get_plates_left() == 3, "plates %d after %d shots" % (tank.get_plates_left(), shots))
    check("Plate: the body lost little health while the plate took the hits", tank.get_health() > hp0 * 0.7 and tank.get_health() <= hp0,
          "health %.1f of %.1f" % (tank.get_health(), hp0))
    check("Plate: armor hit marker (kind 4) shown", best_kind == 4, "kind %d" % best_kind)
    check("Plate: a broken plate opens one weak point", tank.get_weak_points_open() == 1, "weak %d" % tank.get_weak_points_open())
    check("Plate: armor shard dropped", tank.get_shards_dropped() >= 1, "shards %d" % tank.get_shards_dropped())

    # ---- One hit on the yellow weak point kills ----
    yield from wait(c, 0.4)
    best_kind = -1
    c.aim_at(tank.get_weak_point_location(0))
    for _ in range(4): yield
    yield from tap_fire(c)
    for _ in range(6):
        best_kind = max(best_kind, hud.get_hit_marker_kind())
        yield
    check("Weak point: one hit kills the Tank", tank.is_dead(), "dead %s hp %.0f" % (tank.is_dead(), tank.get_health()))
    check("Weak point: kill marker shown", best_kind in (2, 3), "kind %d" % best_kind)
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
    builtins.aegis_armor_results = RESULTS
    print("armor test started ->", OUT)


run()
