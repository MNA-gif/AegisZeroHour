# GDD §21.1 (Karahan 23.12.2026) · PIE test: death stops the world at once and brings the CHAPTER back to the last checkpoint, not only the player.
# Run with run_suites.py ("checkpoint") on L_Ch1_RustyRain. Results: Saved/Tests/checkpoint_results.txt. It writes the auto save slot.
import unreal, builtins, os, time

OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Tests", "checkpoint_results.txt")
RESULTS = []
GS, SL = unreal.GameplayStatics, unreal.SystemLibrary


def check(name, ok, detail=""): RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def world():
    w = unreal.EditorLevelLibrary.get_pie_worlds(False)
    return w[0] if w else None


def pawn():
    w = world(); pc = GS.get_player_controller(w, 0) if w else None
    p = pc.get_controlled_pawn() if pc else None
    return p if isinstance(p, unreal.AegisPlayerCharacter) else None


def of(cls): return {a.get_name(): a for a in GS.get_all_actors_of_class(world(), cls)}
def placed(): return {n: e for n, e in of(unreal.AegisEnemyBase).items() if not e.get_boss()}
def save(): return unreal.AegisSaveSubsystem.get(world())


def real(s):
    t = time.time()
    while time.time() - t < s: yield


def kill(target):
    for _ in range(5):
        if not target.is_dead(): unreal.AegisDamageLibrary.apply_damage(pawn(), target, 1.0e6, unreal.GameplayTag(), None)


def kill_player(by):
    for _ in range(6):
        if not pawn().is_dead(): unreal.AegisDamageLibrary.apply_damage(by, pawn(), 1.0e5, unreal.GameplayTag(), None)
    return pawn().is_dead()


def alive(names):
    now = placed(); return [n for n in names if n in now and not now[n].is_dead()]


def die_and_return(name, by):
    old = world(); at = pawn().get_actor_location()
    ok = kill_player(by); t0 = time.time()
    yield; yield; yield
    slow = GS.get_global_time_dilation(world()); g0 = GS.get_time_seconds(world())
    yield from real(0.45)
    ran = GS.get_time_seconds(world()) - g0
    yield from real(0.5)
    g1 = GS.get_time_seconds(world()); paused = GS.is_game_paused(world())
    yield from real(0.5)
    check(name + ": the world stops with the last hit", ok and slow < 0.1 and ran < 0.1 and paused and GS.get_time_seconds(world()) - g1 < 0.001,
          "dead %s, speed %.2f, %.3f s of world time in 0.45 s, paused %s" % (ok, slow, ran, paused))
    while time.time() - t0 < 60:
        yield
        p = pawn()
        if p and world() != old and not p.is_dead() and not save().is_reloading() and GS.get_time_seconds(world()) > 0.8: break
    check(name + ": the chapter is loaded again and runs", pawn() is not None and world() != old and not pawn().is_dead() and not GS.is_game_paused(world())
          and abs(GS.get_global_time_dilation(world()) - 1.0) < 0.01 and pawn().get_health() > 99.0,
          "%.1f s, speed %.2f, health %.0f, %d actors put back" % (time.time() - t0, GS.get_global_time_dilation(world()), pawn().get_health(), save().get_restored_actors()))


def go(loc, up=60.0):
    pawn().set_actor_location(loc + unreal.Vector(0, 0, up), False, True)


def scenario():
    yield from real(1.0)
    SL.execute_console_command(world(), "aegis.AI.Freeze 1"); SL.execute_console_command(world(), "aegis.Save.ReloadOnDeath 1")
    names = sorted(placed()); check("placed enemies found", len(names) >= 8, str(len(names)))
    a, b, c = names[0], names[1], names[2]
    start = pawn().get_actor_location()

    # 1. before the first checkpoint: the chapter's start
    kill(placed()[a]); yield from real(0.3)
    yield from die_and_return("No checkpoint yet", placed()[c])
    check("No checkpoint yet: back at the start, the enemy lives again", a in alive(names) and (pawn().get_actor_location() - start).length() < 250.0, "%.0f cm from the start" % (pawn().get_actor_location() - start).length())

    # 2. A dies before checkpoint 1, B after it
    kill(placed()[a]); yield from real(0.3)
    cp = of(unreal.AegisCheckpoint); one = next(x for x in cp.values() if x.get_actor_label() == "Ch1_Checkpoint_01"); at = one.get_actor_location()
    go(at); yield from real(0.5)
    if not one.is_activated(): one.activate(pawn())
    check("checkpoint reached", save().has_checkpoint() and one.is_activated(), str(save().get_checkpoint_id()))
    kill(placed()[b]); yield from real(0.3)
    go(at + unreal.Vector(1500, 0, 0)); yield
    yield from die_and_return("After checkpoint 1", placed()[c])
    left = alive(names)
    check("After checkpoint 1: killed before it = dead, killed after it = alive", a not in left and b in left and len(left) == len(names) - 1, "%d of %d alive" % (len(left), len(names)))
    d = (pawn().get_actor_location() - at).length(); check("After checkpoint 1: the player stands at the checkpoint", d < 400.0, "%.0f cm" % d)
    one = next(x for x in of(unreal.AegisCheckpoint).values() if x.get_actor_label() == "Ch1_Checkpoint_01"); check("the used checkpoint stays used", one.is_activated())

    # 3. a fight that was running starts from its beginning
    arena = next(x for x in of(unreal.AegisArenaDirector).values() if "Yard" in x.get_actor_label())
    arena.start_arena(); yield from real(3.0)
    was = (str(arena.get_state()), arena.get_alive_count())
    yield from die_and_return("In an arena", next(iter(placed().values())))
    arena = next(x for x in of(unreal.AegisArenaDirector).values() if "Yard" in x.get_actor_label())
    check("In an arena: the fight is as it was at the checkpoint", str(arena.get_state()) != was[0] and arena.get_alive_count() == 0, "%s with %d -> %s with %d" % (was + (str(arena.get_state()), arena.get_alive_count())))
    check("In an arena: only the placed enemies stand there", len(placed()) <= len(names), "%d" % len(placed()))


def finish():
    if world(): SL.execute_console_command(world(), "aegis.AI.Freeze 0")
    unreal.PerformanceService.set_background_throttling(True)
    p = sum(r[0] == "PASS" for r in RESULTS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join("%s | %s | %s" % r for r in RESULTS) + "\nTOTAL %d/%d passed\n" % (p, len(RESULTS)))


_gen = scenario()


def _tick(dt):
    try: next(_gen)
    except StopIteration: unreal.unregister_slate_post_tick_callback(builtins.checkpoint_handle); finish()
    except Exception:
        import traceback
        unreal.unregister_slate_post_tick_callback(builtins.checkpoint_handle); check("test crashed", False, traceback.format_exc().replace("\n", " | ")); finish()


builtins.checkpoint_handle = unreal.register_slate_post_tick_callback(_tick)
