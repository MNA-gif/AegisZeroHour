# GDD §4.2 Movement (addition, Emrecan 22.12.2026) · PIE test of the jet glide (Space held while falling from a height).
# How to run: suite "glide" in run_suites.py (L_Test_Movement). Results: Saved/Tests/glide_results.txt
import unreal, builtins, math, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "glide_results.txt")
R = []
w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
pc = unreal.GameplayStatics.get_player_controller(w, 0)
p = pc.get_controlled_pawn()
m = p.get_component_by_class(unreal.AegisCharacterMovementComponent)
tun = unreal.load_asset("/Game/Aegis/Data/DA_MovementTuning")
sink = tun.get_editor_property("glide_fall_speed")
shocks = []
m.on_landing_shockwave.add_callable(lambda loc, radius, slam: shocks.append(slam))


def now(): return unreal.GameplayStatics.get_time_seconds(w)
def v(): return m.get_editor_property("velocity")
def check(n, ok, d=""): R.append("%s %s (%s)" % ("PASS" if ok else "FAIL", n, d))


def place(z):
    m.stop_movement_immediately()
    p.set_actor_location(unreal.Vector(-2000, 2400, z), False, True)
    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=0))


def fall(z, held, forward=False, slam_at=None, release_at=None):
    """Drops the player; returns (time in the air, slowest and fastest late fall speed, distance, glided)."""
    place(z)
    yield
    t0, x0, late, glided = now(), p.get_actor_location().x, [], False
    while now() - t0 < 12:
        t = now() - t0
        hold = held and (release_at is None or t < release_at)
        if hold: IS.inject_action(I + "IA_Jump", 1.0)
        if forward: IS.inject_action(I + "IA_Move", 0.0, 1.0, 0.0)
        if slam_at is not None and t > slam_at: IS.inject_action(I + "IA_Slide", 1.0)
        glided = glided or m.is_gliding()
        if t > 1.0 and m.is_falling(): late.append(-v().z)
        if t > 0.1 and m.is_moving_on_ground(): break
        yield
    fall.out = (now() - t0, min(late or [0]), max(late or [0]), p.get_actor_location().x - x0, glided)


def run():
    unreal.SystemLibrary.execute_console_command(w, "aegis.AI.Freeze 1")
    for _ in range(20): yield
    yield from fall(1600, False)
    free = fall.out; n0 = len(shocks)
    check("free fall makes a shock wave", n0 == 1, "%.2f s, %.0f cm/s" % (free[0], free[2]))
    yield from fall(1600, True)
    g = fall.out
    check("holding Space glides", g[4], g[4])
    check("glide sinks at the tuned speed", abs(g[2] - sink) < 25, "%.0f cm/s, tuned %.0f" % (g[2], sink))
    check("glide takes much longer than the fall", g[0] > free[0] * 2, "%.2f s against %.2f s" % (g[0], free[0]))
    check("a glided landing is soft", len(shocks) == n0, len(shocks) - n0)
    check("glide ends on the ground", not m.is_gliding())
    yield from fall(1600, True, forward=True)
    check("the glide can be steered", fall.out[3] > 1500, "%.0f cm forward" % fall.out[3])
    yield from fall(1600, True, release_at=1.6)
    check("letting go falls again", fall.out[2] > sink * 1.8, "%.0f cm/s" % fall.out[2])
    n1 = len(shocks)
    yield from fall(1600, True, slam_at=1.6)
    check("Ctrl still slams out of a glide", len(shocks) == n1 + 1 and shocks[-1], shocks[n1:])
    # Normal jump with the key held: no floating near the ground.
    place(120)
    for _ in range(20): yield
    t0, glided = now(), False
    IS.inject_action(I + "IA_Jump", 1.0); yield
    while now() - t0 < 2.0:
        IS.inject_action(I + "IA_Jump", 1.0); glided = glided or m.is_gliding()
        if now() - t0 > 0.3 and m.is_moving_on_ground(): break
        yield
    check("a normal jump does not float", not glided and now() - t0 < 1.2, "%.2f s" % (now() - t0))


def finish():
    unreal.SystemLibrary.execute_console_command(w, "aegis.AI.Freeze 0")
    ok = sum(r.startswith("PASS") for r in R)
    R.append("TOTAL %d/%d" % (ok, len(R)))
    open(OUT, "w", encoding="utf-8").write("\n".join(R) + "\n")


builtins.glide_gen = run()


def tick(dt):
    try:
        next(builtins.glide_gen)
    except StopIteration:
        unreal.unregister_slate_post_tick_callback(builtins.glide_handle); finish()
    except Exception as e:
        unreal.unregister_slate_post_tick_callback(builtins.glide_handle); check("test crashed", False, repr(e)); finish()


builtins.glide_handle = unreal.register_slate_post_tick_callback(tick)
