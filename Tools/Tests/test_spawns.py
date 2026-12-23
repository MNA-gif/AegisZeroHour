# GDD §21.2 (Karahan 23.12.2026) · PIE measurement on a chapter level: every arena is started and its enemies killed as they come, while the player
# walks between the places of the arena and looks around. No enemy may appear in his sight near him, or where he cannot be reached.
# Run with run_suites.py ("spawns1" ... "spawns4"). Results: Saved/Tests/spawnsN_results.txt
import unreal, builtins, os, random, time

NAME = globals().get("SUITE", "spawns1")
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Tests", NAME + "_results.txt")
RESULTS, NOTES = [], []
GS, SL, NAV = unreal.GameplayStatics, unreal.SystemLibrary, unreal.NavigationSystemV1
W = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
PC = GS.get_player_controller(W, 0); P = PC.get_controlled_pawn()
random.seed(7)
SPEED = 4.0


def check(name, ok, detail=""): RESULTS.append(("PASS" if ok else "FAIL", name, detail))
def cmd(s): SL.execute_console_command(W, s)
def reach(a, b):
    p = NAV.find_path_to_location_synchronously(W, a, b)
    return p is not None and p.is_valid() and not p.is_partial()


def scenario():
    cmd("aegis.God 1"); cmd("aegis.AI.Freeze 0")
    for _ in range(30): yield
    dirs = sorted(GS.get_all_actors_of_class(W, unreal.AegisArenaDirector), key=lambda d: d.get_actor_location().x)
    for d in dirs:
        label = d.get_actor_label(); data = d.get_arena_data(); pts = [p for p in d.get_editor_property("spawn_points") if p]
        if not data or not pts or not data.get_editor_property("waves"): NOTES.append("%s: no waves / points" % label); continue
        spots = [p.get_actor_location() for p in pts]
        mid = unreal.Vector(sum(s.x for s in spots) / len(spots), sum(s.y for s in spots) / len(spots), sum(s.z for s in spots) / len(spots))
        # places inside the arena that belong to the same piece of navmesh as most points
        places = []
        for _ in range(60):
            r = NAV.get_random_reachable_point_in_radius(W, random.choice(spots), 1800.0)
            if isinstance(r, unreal.Vector) and r.length() > 1: places.append(r)
            if len(places) >= 12: break
        if not places: NOTES.append("%s: no navmesh at the points" % label); check(label + ": navmesh", False); continue
        best = max(places, key=lambda q: sum(reach(s, q) for s in spots)); ok = [i for i, s in enumerate(spots) if reach(s, best)]
        dead = [pts[i].get_actor_label() for i in range(len(pts)) if i not in ok]
        places = [q for q in places if reach(q, best)] or [best]
        P.set_actor_location(best + unreal.Vector(0, 0, 100), False, True); yield; yield
        cmd("aegis.Arena.Skip"); yield          # the teleport may have touched the entry of a neighbour arena, or of this one
        d.reset_arena(); n0 = len(d.get_spawn_records()); d.start_arena(); GS.set_global_time_dilation(W, SPEED)
        t0 = time.time(); move = 0.0; born, bad = {}, []
        while time.time() - t0 < 14.0 and d.get_state() != unreal.AegisArenaState.CLEARED:
            now = time.time()
            if now >= move:
                move = now + 0.9; q = random.choice(places); P.set_actor_location(q + unreal.Vector(0, 0, 100), False, True)
                PC.set_control_rotation(unreal.Rotator(0, random.uniform(-10, 5), random.uniform(0, 360)))
            for e in d.get_alive_enemies():
                k = e.get_name()
                if k not in born:
                    born[k] = now; f = e.get_actor_location()
                    if not reach(f, P.get_actor_location()): bad.append("%s at %.0f %.0f %.0f" % (e.get_actor_label(), f.x, f.y, f.z))
                elif now - born[k] > 0.35: unreal.AegisDamageLibrary.apply_damage(P, e, 1.0e6, unreal.GameplayTag(), None)
            yield
        GS.set_global_time_dilation(W, 1.0)
        recs = list(d.get_spawn_records())[n0:]; vis = [r for r in recs if r.visible_to_player]; near = [r for r in vis if r.distance_to_player < 2500.0]
        free = [r for r in recs if r.spawn_point_index < 0]
        check("%s: nobody appears in sight nearby" % label, len(recs) > 0 and not near, "%d spawns, %d in view far away, %d in view near, %d beside the points, min %.0f cm" %
              (len(recs), len(vis) - len(near), len(near), len(free), min([r.distance_to_player for r in recs] or [0])))
        check("%s: everybody can reach the player" % label, not bad, "; ".join(bad[:4]))
        if dead: NOTES.append("%s: points without a way into the arena: %s" % (label, ", ".join(dead)))
        cmd("aegis.Arena.Skip")
        for _ in range(8): yield


def finish():
    GS.set_global_time_dilation(W, 1.0); cmd("aegis.God 0"); unreal.PerformanceService.set_background_throttling(True)
    p = sum(r[0] == "PASS" for r in RESULTS)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join("%s | %s | %s" % r for r in RESULTS) + "\n" + "".join("NOTE | %s\n" % n for n in NOTES) + "TOTAL %d/%d passed\n" % (p, len(RESULTS)))


_gen = scenario()


def _tick(dt):
    try: next(_gen)
    except StopIteration: unreal.unregister_slate_post_tick_callback(builtins.spawns_handle); finish()
    except Exception:
        import traceback
        unreal.unregister_slate_post_tick_callback(builtins.spawns_handle); check("test crashed", False, traceback.format_exc().replace("\n", " | ")); finish()


builtins.spawns_handle = unreal.register_slate_post_tick_callback(_tick)
