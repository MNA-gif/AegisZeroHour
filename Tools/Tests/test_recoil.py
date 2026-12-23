# GDD §21.2 (Karahan 23.12.2026) · PIE test: firing / hitting / killing while moving never throws the player (the hit stop and Chrono once ran one
# frame of his movement 20 times as long). Run with run_suites.py ("recoil") on L_Test_Movement. Results: Saved/Tests/recoil_results.txt
import unreal, builtins, os, math

I, IS, GS = "/Game/Aegis/Core/Input/", unreal.InputService, unreal.GameplayStatics
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Tests", "recoil_results.txt")
RESULTS = []
W = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
PC = GS.get_player_controller(W, 0); P = PC.get_controlled_pawn(); INV = P.get_weapon_inventory()


def check(name, ok, detail=""): RESULTS.append(("PASS" if ok else "FAIL", name, detail))
def real(): return GS.get_real_time_seconds(W)


def walk(seconds, side, fwd, act=None, every=0.35):
    """moves with real input, calls act() again and again; returns (largest speed between two frames in cm/s of REAL time, hit stops, distance)"""
    t0 = last = real(); at = P.get_actor_location(); top, dist, nxt, stops = 0.0, 0.0, t0 + 0.4, P.get_hit_stop_count()
    while real() - t0 < seconds:
        IS.inject_action(I + "IA_Move", float(side), float(fwd), 0.0)
        if act and real() >= nxt: nxt = real() + every; act()
        yield
        now, l = real(), P.get_actor_location(); d = math.hypot(l.x - at.x, l.y - at.y)
        if now - last > 0.004: top = max(top, d / (now - last)); dist += d; at, last = l, now
    return top, P.get_hit_stop_count() - stops, dist


def scenario():
    unreal.SystemLibrary.execute_console_command(W, "aegis.AI.Freeze 1"); unreal.SystemLibrary.execute_console_command(W, "aegis.God 1"); unreal.SystemLibrary.execute_console_command(W, "aegis.GiveAllWeapons")
    for _ in range(20): yield
    IS.inject_action(I + "IA_WeaponSlot", 2.0)
    for _ in range(90): yield
    w = INV.get_current_weapon(); check("the shotgun is in the hands", str(w.get_weapon_data().get_editor_property("weapon_id")) == "Breacher")
    home = P.get_actor_location()
    base, _, dist = yield from walk(0.9, 1, 0); base2, _, _ = yield from walk(0.9, -1, 0); base = max(base, base2)
    check("walking alone", dist > 200.0, "%.0f cm, at most %.0f cm/s" % (dist, base))

    def shot(): IS.inject_action(I + "IA_Fire", 1.0)
    a = w.get_ammo_in_magazine(); s1, _, _ = yield from walk(1.5, 1, 0, shot, 0.8); s2, _, _ = yield from walk(1.5, -1, 0, shot, 0.8)
    check("shotgun fired while moving: no jump", max(s1, s2) < base * 1.35 + 60 and w.get_ammo_in_magazine() < a, "at most %.0f cm/s (walking %.0f), ammo %d -> %d" % (max(s1, s2), base, a, w.get_ammo_in_magazine()))

    def stop(): P.start_hit_stop(0.06)
    for name, side, fwd in (("sideways", 1, 0), ("backwards", 0, -1), ("forwards", 0, 1), ("sideways back", -1, 0)):
        s, n, _ = yield from walk(1.4, side, fwd, stop)
        check("hit stop while moving %s: no jump" % name, n >= 2 and s < base * 1.35 + 60, "%d stops, at most %.0f cm/s (walking %.0f)" % (n, s, base))
        P.set_actor_location(home, False, True); yield
    for _ in range(10): yield
    check("the player runs at normal speed again", abs(P.get_editor_property("custom_time_dilation") - 1.0) < 0.001 and abs(GS.get_global_time_dilation(W) - 1.0) < 0.001,
          "own %.2f, world %.2f" % (P.get_editor_property("custom_time_dilation"), GS.get_global_time_dilation(W)))


def finish():
    unreal.SystemLibrary.execute_console_command(W, "aegis.AI.Freeze 0"); unreal.SystemLibrary.execute_console_command(W, "aegis.God 0")
    unreal.PerformanceService.set_background_throttling(True)
    p = sum(r[0] == "PASS" for r in RESULTS)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join("%s | %s | %s" % r for r in RESULTS) + "\nTOTAL %d/%d passed\n" % (p, len(RESULTS)))


_gen = scenario()


def _tick(dt):
    try: next(_gen)
    except StopIteration: unreal.unregister_slate_post_tick_callback(builtins.recoil_handle); finish()
    except Exception:
        import traceback
        unreal.unregister_slate_post_tick_callback(builtins.recoil_handle); check("test crashed", False, traceback.format_exc().replace("\n", " | ")); finish()


builtins.recoil_handle = unreal.register_slate_post_tick_callback(_tick)
