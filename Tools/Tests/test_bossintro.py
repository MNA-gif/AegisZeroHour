# GDD §18.2 · PIE test on L_Ch1_RustyRain: nobody falls into the sea, and Malik's intro scene.
# Run via run_suites ("bossintro"). Results: Saved/Tests/bossintro_results.txt
# builtins.bi_shots = True: stops time at a few moments for screenshots (builtins.es_ready / es_go handshake).
import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "bossintro_results.txt")
RESULTS = []
SHOTS = getattr(builtins, "bi_shots", False)


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


W = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
PC = unreal.GameplayStatics.get_player_controller(W, 0)
P = PC.get_controlled_pawn()
IS = unreal.InputService


def of(cls): return list(unreal.GameplayStatics.get_all_actors_of_class(W, cls))
def now(): return unreal.GameplayStatics.get_time_seconds(W)
def con(s): unreal.SystemLibrary.execute_console_command(W, s)


def wait(sec):
    t0 = now()
    while now() - t0 < sec:
        yield


def shot(name):
    if not SHOTS:
        return
    unreal.GameplayStatics.set_global_time_dilation(W, 0.02)
    for _ in range(2):
        yield
    builtins.es_ready = name
    builtins.es_go = False
    while not builtins.es_go:
        yield
    unreal.GameplayStatics.set_global_time_dilation(W, 1.0)


def scenario():
    yield from wait(0.5)
    malik = [e for e in of(unreal.AegisEnemyBase) if e.get_boss()][0]
    guard = of(unreal.AegisSeaGuard)[0]
    bc = malik.get_boss()

    # ---- the edges hold (before the fight: quay side, far from Malik) ----
    out = []
    for name, at, push in (("quay S", (17500, -1420, 100), (0, -1)), ("quay N", (18300, -780, 100), (0, 1))):
        P.set_actor_location(V(*at), False, True)
        yield
        P.launch_character(V(push[0] * 2500, push[1] * 2500, 900), True, True)
        yield from wait(0.9)
        l = P.get_actor_location()
        if l.z < 0 or not -1560 < l.y < -640:
            out.append("%s -> %s" % (name, l))
    check("Player thrown at the quay edges stays on land", not out, "; ".join(out))

    # ---- safety net: in the water anyway ----
    P.set_actor_location(V(18000, -1100, 100), False, True)
    yield from wait(0.6)
    h0, a0 = P.get_health(), P.get_armor()
    P.set_actor_location(V(18000, -3000, -200), False, True)
    yield from wait(0.6)
    l = P.get_actor_location()
    lost = h0 + a0 - P.get_health() - P.get_armor()
    check("Player in the water comes back to the last safe ground, 10 damage", guard.get_player_rescues() == 1 and l.z > 0 and abs(l.y + 1100) < 200 and 5 < lost <= 10.5,
          "rescues %d at %s, lost %.1f" % (guard.get_player_rescues(), l, lost))

    # ---- the intro ----
    con("aegis.Arena.Skip") if False else None
    P.set_actor_location(V(19350, -1100, 100), False, True)
    PC.set_control_rotation(unreal.Rotator(0, 0, 0))
    t0 = now()
    intro = None
    while now() - t0 < 4 and intro is None:
        intro = unreal.AegisBossIntro.get_active(W)
        yield
    check("Malik's intro starts when the player walks into his arena", intro is not None and bc.is_in_intro(), "after %.1f s" % (now() - t0))
    if intro is None:
        return
    s0 = now()
    pl0 = P.get_actor_location()
    hits0 = P.get_health() + P.get_armor()
    unreal.AegisDamageLibrary.apply_damage(malik, P, 40.0, unreal.GameplayTag(), None)
    names = [(0.85, "low"), (1.35, "impact"), (2.2, "card"), (3.7, "aim")]
    held, cam_low, attacks = True, False, bc.get_attacks_done()
    while unreal.AegisBossIntro.get_active(W) is not None and now() - s0 < 8:
        IS.inject_action("/Game/Aegis/Input/IA_Fire", 1.0)
        el = intro.get_elapsed()
        if names and el >= names[0][0]:
            yield from shot(names.pop(0)[1])
        held = held and all(e.is_cinematic_hold() for e in of(unreal.AegisEnemyBase) if not e.is_dead()) if el > 0.1 else held
        if el < 1.0 and PC.player_camera_manager.get_camera_location().z < malik.get_actor_location().z:
            cam_low = True
        yield
    dur = now() - s0
    moved = P.get_actor_location().distance(pl0) if hasattr(P.get_actor_location(), "distance") else 0.0
    check("The scene lasts about 4.5 s, the camera starts below his belt", 3.9 < dur < 5.2 and cam_low, "%.1f s, low %s" % (dur, cam_low))
    check("Meanwhile: no damage to the player, all enemies hold, Malik does not attack", P.get_health() + P.get_armor() >= hits0 - 0.1 and held and bc.get_attacks_done() == attacks,
          "health+armor %.0f -> %.0f, held %s, moved %.0f" % (hits0, P.get_health() + P.get_armor(), held, moved))
    yield
    check("The view is back on the player and the fight is on", PC.get_view_target() == P and bc.is_engaged() and not malik.is_cinematic_hold(),
          "view %s engaged %s" % (PC.get_view_target().get_name(), bc.is_engaged()))
    yield from shot("back")
    con("aegis.God 1")
    yield from wait(5.0)
    check("Malik attacks after the intro", bc.get_attacks_done() > attacks, "attacks %d" % bc.get_attacks_done())

    # ---- Malik and the sea ----
    bad = []
    for name, at, push in (("S", (21300, -2450, 130), (0, -1)), ("N", (21800, 60, 130), (0, 1)), ("E", (23250, -2200, 130), (1, 0))):
        malik.set_actor_location(V(*at), False, True)
        yield
        malik.launch_character(V(push[0] * 3000, push[1] * 3000, 900), True, True)
        yield from wait(1.0)
        l = malik.get_actor_location()
        if l.z < 0 or not (-2640 < l.y < 240 and 18960 < l.x < 23440):
            bad.append("%s -> %s" % (name, l))
    check("Malik thrown at the pier edges stays on the pier", not bad, "; ".join(bad))
    n0 = guard.get_boss_rescues()
    malik.set_actor_location(V(20500, -3500, -200), False, True)
    yield from wait(1.0)
    l = malik.get_actor_location()
    check("Malik in the water is put back on the pier", l.z > 0 and -2640 < l.y < 240, "at %s, rescues %d" % (l, guard.get_boss_rescues() - n0))

    # ---- second look: the short cut ----
    if hasattr(bc, "replay_intro"):
        bc.replay_intro()
        t0, intro = now(), None
        while now() - t0 < 3 and intro is None:
            intro = unreal.AegisBossIntro.get_active(W)
            yield
        s0 = now()
        short = intro is not None and intro.is_short()
        while unreal.AegisBossIntro.get_active(W) is not None and now() - s0 < 6:
            yield
        check("The second try plays the 1.5 s cut", short and now() - s0 < 2.0, "short %s, %.1f s" % (short, now() - s0))


GEN = scenario()


def finish():
    unreal.GameplayStatics.set_global_time_dilation(W, 1.0)
    con("aegis.God 0")
    fails = [r for r in RESULTS if r[0] == "FAIL"]
    with open(OUT, "w", encoding="utf-8") as f:
        for r in RESULTS:
            f.write("%s  %s  (%s)\n" % r)
        f.write("TOTAL %d passed, %d failed\n" % (len(RESULTS) - len(fails), len(fails)))
    builtins.es_ready = "END"


def tick(dt):
    try:
        next(GEN)
        return
    except StopIteration:
        pass
    except Exception:
        import traceback
        check("no exception", False, traceback.format_exc().replace("\n", " | "))
    unreal.unregister_slate_post_tick_callback(builtins.bossintro_handle)
    try:
        finish()
    except Exception:
        builtins.es_ready = "END"


builtins.es_ready = ""
if os.path.exists(OUT):
    os.remove(OUT)
builtins.bossintro_handle = unreal.register_slate_post_tick_callback(tick)
