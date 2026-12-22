# GDD §7.1 · PIE test on L_Ch1_RustyRain: Malik's death scene (AAegisBossDeath): he falls instead of dying, says his 3 lines, the
# player shoots him in the head, the world goes on. Run via run_suites ("bossdeath"). Results: Saved/Tests/bossdeath_results.txt
# builtins.bd_shots = True: slows time at a few moments for screenshots (builtins.es_ready / es_go handshake).
import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "bossdeath_results.txt")
RESULTS = []
SHOTS = getattr(builtins, "bd_shots", False)
W = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
PC = unreal.GameplayStatics.get_player_controller(W, 0)
P = PC.get_controlled_pawn()
PH = unreal.AegisBossDeathPhase


def check(name, ok, detail): RESULTS.append(("PASS" if ok else "FAIL", name, detail))
def V(x, y, z): return unreal.Vector(float(x), float(y), float(z))
def of(cls): return list(unreal.GameplayStatics.get_all_actors_of_class(W, cls))
def now(): return unreal.GameplayStatics.get_time_seconds(W)
def hit(e, dmg): unreal.AegisDamageLibrary.apply_damage(P, e, dmg, unreal.GameplayTag(), None)
def scene(): return unreal.AegisBossDeath.get_active(W)


def wait(sec):
    t0 = now()
    while now() - t0 < sec: yield


def until(f, sec):
    t0 = now()
    while not f() and now() - t0 < sec: yield


def shot(name):
    if not SHOTS: return
    unreal.GameplayStatics.set_global_time_dilation(W, 0.02)
    for _ in range(2): yield
    builtins.es_ready, builtins.es_go = name, False
    while not builtins.es_go: yield
    unreal.GameplayStatics.set_global_time_dilation(W, 1.0)


def scenario():
    yield from wait(0.5)
    malik = [e for e in of(unreal.AegisEnemyBase) if e.get_boss()][0]
    bc = malik.get_boss()
    pick = next(a for a in of(unreal.AegisWeaponPickup) if a.get_actor_label() == "Ch1_Weapon_Breacher_FromMalik")
    sub = unreal.AegisSubtitleSubsystem.get(W)
    m = malik.get_actor_location()
    P.set_actor_location(V(m.x - 700, m.y, m.z), False, True)
    yield from wait(1.5)
    hp = P.get_health()
    voices = sub.get_voice_play_count()
    hit(malik, 1.0e6)
    yield from until(lambda: scene() is not None, 6.0)
    s = scene()
    check("A lethal hit starts the scene, Malik is still alive", s is not None and not malik.is_dead() and bc.is_dying() and not bc.is_defeated(), "scene %s dead %s" % (s, malik.is_dead()))
    if not s: return
    head0 = malik.get_component_by_class(unreal.SkeletalMeshComponent).get_socket_location("head").z
    check("The camera leaves the player, he is locked and safe", PC.get_view_target() == s and P.get_assist().is_cinematic_locked(), "view %s" % PC.get_view_target().get_name())
    yield from wait(0.7)
    yield from shot("fall")
    hit(malik, 1.0e6)
    s.fire_pressed()
    yield
    check("He cannot be shot or finished before he has spoken", not malik.is_dead() and s.get_phase() == PH.FALL, "phase %s" % s.get_phase())
    seen, times, mesh = [], [], malik.get_component_by_class(unreal.SkeletalMeshComponent)
    feet = malik.get_actor_location().z - malik.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
    low, moved, last, inview, n = 1e9, 0.0, None, 0, 0
    t0 = now()
    while s.get_phase() in (PH.FALL, PH.LINES) and now() - t0 < 60.0:
        i = s.get_line_index()
        if i >= 0:
            h = mesh.get_socket_location("head")
            low = min(low, h.z - feet)
            if last: moved += (h - last).length()
            last = h
            cam = PC.player_camera_manager
            d = (h - cam.get_camera_location()).normal()
            n += 1; inview += d.dot(unreal.MathLibrary.get_forward_vector(cam.get_camera_rotation())) > 0.88
            if i not in seen:
                seen.append(i); times.append(now())
                yield from wait(1.6)
                yield from shot("line%d" % (i + 1))
        yield
    times.append(now())
    check("He lies on the ground, moves while he talks and his head stays in the picture", low < 90 and moved > 20 and n and inview / n > 0.97, "head %.0f cm above the floor (standing %.0f), moved %.0f cm, in view %d/%d" % (low, head0 - feet, moved, inview, n))
    check("He says his 3 lines, each with its recording", seen == [0, 1, 2] and sub.get_voice_play_count() - voices >= 3, "lines %s, %s s, voices %d" % (seen, [round(b - a, 1) for a, b in zip(times, times[1:])], sub.get_voice_play_count() - voices))
    yield from until(lambda: s.is_waiting_for_shot(), 3.0)
    yield from wait(0.3)
    h = mesh.get_socket_location("head")
    cam = PC.player_camera_manager
    aim = (h - cam.get_camera_location()).normal().dot(unreal.MathLibrary.get_forward_vector(cam.get_camera_rotation()))
    check("Back in the player's eyes, next to him, the weapon on his head", PC.get_view_target() == P and aim > 0.995 and (h - P.get_actor_location()).length() < 260, "aim %.4f, %.0f cm" % (aim, (h - P.get_actor_location()).length()))
    yield from shot("aim")
    w = P.get_weapon_inventory().get_current_weapon()
    fired = w.get_shots_fired()
    unreal.InputService.inject_action("/Game/Aegis/Core/Input/IA_Fire", 1.0)
    yield from until(lambda: malik.is_dead(), 1.0)
    by_key = malik.is_dead()
    yield
    yield from shot("shot")
    check("The trigger ends him: the weapon fires and his head is gone", by_key and w.get_shots_fired() == fired + 1 and "head" in [str(b) for b in malik.get_detached_limbs()], "dead %s, shots %d" % (by_key, w.get_shots_fired() - fired))
    yield from wait(1.0)
    yield from shot("after")
    yield from until(lambda: scene() is None, 4.0)
    check("The scene ends: boss defeated, the player is free and unhurt", scene() is None and bc.is_defeated() and not P.get_assist().is_cinematic_locked() and P.get_health() >= hp - 0.01, "defeated %s, health %.0f -> %.0f" % (bc.is_defeated(), hp, P.get_health()))
    yield from until(lambda: pick.is_available(), 3.0)
    check("The Breacher is there to take", pick.is_available(), "")
    yield from wait(1.0)
    corpse = malik.get_actor_location() if malik else None
    check("The body stays where he fell", corpse is not None and (mesh.get_socket_location("pelvis") - h).length() < 300, "")


def finish():
    unreal.GameplayStatics.set_global_time_dilation(W, 1.0)
    unreal.PerformanceService.set_background_throttling(True)
    ok = sum(1 for r in RESULTS if r[0] == "PASS")
    with open(OUT, "w", encoding="utf-8") as f:
        for r in RESULTS: f.write("%s  %s  [%s]\n" % r)
        f.write("TOTAL %d/%d\n" % (ok, len(RESULTS)))


gen = scenario()


def tick(dt):
    try:
        next(gen)
    except StopIteration:
        unreal.unregister_slate_post_tick_callback(builtins.bd_handle); finish()
    except Exception:
        import traceback
        check("script", False, traceback.format_exc().replace("\n", " | "))
        unreal.unregister_slate_post_tick_callback(builtins.bd_handle); finish()


builtins.bd_handle = unreal.register_slate_post_tick_callback(tick)
