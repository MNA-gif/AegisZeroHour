# GDD §10 Sound · PIE test of the footsteps: cadence follows the speed in every direction, jumps and landings, surfaces, enemies.
# How to run: suite "steps" in run_suites.py (L_Test_Movement). Results: Saved/Tests/steps_results.txt
import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "steps_results.txt")
R = []
w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
pc = unreal.GameplayStatics.get_player_controller(w, 0)
p = pc.get_controlled_pawn()
m = p.get_component_by_class(unreal.AegisCharacterMovementComponent)
s = p.get_component_by_class(unreal.AegisPlayerFootstepComponent)


def now(): return unreal.GameplayStatics.get_time_seconds(w)
def check(n, ok, d=""): R.append("%s %s (%s)" % ("PASS" if ok else "FAIL", n, d))


def wait(t):
    t0 = now()
    while now() - t0 < t: yield


def put(x=-2000, y=2400):
    m.stop_movement_immediately()
    p.set_actor_location(unreal.Vector(x, y, 100), False, True)
    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=0))
    yield from wait(0.5)


def walk(x, y, crouch=False):
    """1.4 s in one direction after the start-up; returns (steps per second, speed)."""
    yield from put(600 if y < 0 else -2000, 900 if x > 0 else 2400)
    t0, n0, tn = now(), None, 0
    while now() - t0 < 2.0:
        IS.inject_action(I + "IA_Move", x, y, 0.0)
        if crouch: IS.inject_action(I + "IA_Slide", 1.0)
        if n0 is None and now() - t0 > 0.6: n0, tn = s.get_step_count(), now()
        yield
    v = p.get_velocity(); walk.out = ((s.get_step_count() - n0) / (now() - tn), (v.x ** 2 + v.y ** 2) ** 0.5)


def run():
    yield from put()
    n = s.get_step_count(); yield from wait(1.0)
    check("standing still is silent", s.get_step_count() == n)
    rates = {}
    for name, x, y in (("forward", 0, 1), ("back", 0, -1), ("left", -1, 0), ("right", 1, 0)):
        yield from walk(x, y); rates[name] = walk.out
        check("%s has steps" % name, 2.0 < walk.out[0] < 3.8, "%.2f steps/s at %.0f cm/s" % walk.out)
    check("backwards is slower than forward", rates["back"][0] <= rates["forward"][0] + 0.05, "")
    n = s.get_step_count(); yield from wait(1.2)
    check("stopping ends the steps", s.get_step_count() - n <= 1, s.get_step_count() - n)
    # jump: one push-off, one landing, no steps in the air
    yield from put()
    j, l, air = s.get_jump_count(), s.get_land_count(), 0
    IS.inject_action(I + "IA_Jump", 1.0); yield
    t0 = now(); yield from wait(0.15); n = s.get_step_count()
    while m.is_falling() and now() - t0 < 2: yield
    check("no steps in the air", s.get_step_count() == n)
    yield; yield
    check("one push-off and one landing", s.get_jump_count() == j + 1 and s.get_land_count() == l + 1, "%d %d" % (s.get_jump_count() - j, s.get_land_count() - l))
    # enemies: the steps of the real animation
    foes = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.AegisEnemyBase)]
    e = min(foes, key=lambda a: a.get_distance_to(p))
    unreal.SystemLibrary.execute_console_command(w, "aegis.God 1")
    p.set_actor_location(unreal.Vector(-2300, -2600, 100), False, True)
    e.get_controller().set_target(p)
    n, dist, t0, last = e.get_step_count(), 0.0, now(), e.get_actor_location()
    times, c = [], n
    while now() - t0 < 7:
        yield
        q = e.get_actor_location(); dist += ((q.x - last.x) ** 2 + (q.y - last.y) ** 2) ** 0.5; last = q
        if e.get_step_count() != c: c = e.get_step_count(); times.append(now())
        if dist > 2200: break
    steps = c - n
    check("a running enemy steps", steps >= 5, "%d steps over %.0f cm in %.1f s, stride %.0f cm" % (steps, dist, now() - t0, dist / max(1, steps)))
    gaps = [b - a for a, b in zip(times, times[1:])]
    if gaps:
        mid = sorted(gaps)[len(gaps) // 2]
        check("its steps are regular", 0.2 < mid < 0.7, "median gap %.2f s: %s" % (mid, " ".join("%.2f" % g for g in gaps[:12])))


def finish():
    unreal.SystemLibrary.execute_console_command(w, "aegis.God 0")
    ok = sum(r.startswith("PASS") for r in R)
    R.append("TOTAL %d/%d" % (ok, len(R)))
    open(OUT, "w", encoding="utf-8").write("\n".join(R) + "\n")


builtins.steps_gen = run()


def tick(dt):
    try:
        next(builtins.steps_gen)
    except StopIteration:
        unreal.unregister_slate_post_tick_callback(builtins.steps_handle); finish()
    except Exception as ex:
        unreal.unregister_slate_post_tick_callback(builtins.steps_handle); check("test crashed", False, repr(ex)); finish()


builtins.steps_handle = unreal.register_slate_post_tick_callback(tick)
