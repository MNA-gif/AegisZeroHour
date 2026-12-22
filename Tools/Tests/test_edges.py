# GDD §19.5 · PIE test: nobody leaves the map. A player capsule is pushed outwards through every invisible wall at four
# heights, and the real player dashes and jumps at a few of them.
# Run in PIE on a chapter level (suites "edges1", "edges2"). Results: Saved/Tests/edges_results.txt

import unreal, builtins, os, math

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "edges_results.txt")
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

    def now(self): return unreal.GameplayStatics.get_real_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def scenario(c):
    yield
    c.console("aegis.God 1"); c.console("aegis.AI.Freeze 1")
    walls = [w for w in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisPawnBlocker) if w.actor_has_tag("MapEdge")]
    check("The level has a border", len(walls) > 20, "%d walls" % len(walls))
    boxes = []
    for w in walls:
        o, e = w.box.get_world_location(), w.box.get_scaled_box_extent()
        boxes.append((o, e))
    leaks, shots = [], 0
    for w, (o, e) in zip(walls, boxes):
        along_y = e.y > e.x                       # wall face normal is X
        half = max(e.x, e.y) - 60
        for k in range(-3, 4):
            s = half * k / 3.0
            p = V(o.x, o.y + s, 0) if along_y else V(o.x + s, o.y, 0)
            d = V(250, 0, 0) if along_y else V(0, 250, 0)
            for z in (100, 900, 2400, 4000):
                shots += 1
                q = V(p.x, p.y, z)
                h = unreal.SystemLibrary.capsule_trace_single_by_profile(c.world, q - d, q + d, 34, 88, "Pawn", False, [c.pawn], unreal.DrawDebugTrace.NONE, True)
                if not h:
                    leaks.append((w.get_name(), z))
        yield
    check("No gap in the border at any height", not leaks, "%d pushes, leaks %s" % (shots, leaks[:4]))
    # Shots and sight pass: a trace on Visibility must not stop at a wall.
    stopped = 0
    for o, e in boxes[:20]:
        d = V(200, 0, 0) if e.y > e.x else V(0, 200, 0)
        h = unreal.SystemLibrary.line_trace_single(c.world, V(o.x, o.y, 4500) - d, V(o.x, o.y, 4500) + d, unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
        stopped += 1 if h and h.to_tuple()[9] and h.to_tuple()[9].get_class().get_name() == "AegisPawnBlocker" else 0
    check("Bullets and sight pass the border", stopped == 0, "%d of 20 stopped" % stopped)
    # The real player at full speed, high in the air: launched outwards at eight walls.
    out = 0
    tried = boxes[::max(1, len(boxes) // 8)][:8]
    for o, e in tried:
        n = V(1, 0, 0) if e.y > e.x else V(0, 1, 0)
        for sign in (1, -1):
            a = V(o.x, o.y, 3300) - n * (sign * 200)
            c.pawn.set_actor_location(a, False, True)
            c.pawn.launch_character(n * (sign * 3000) + V(0, 0, 300), True, True)
            yield from wait(c, 0.35)
            p = c.pawn.get_actor_location()
            side = (p.x - o.x) * n.x + (p.y - o.y) * n.y
            out += 1 if side * sign > 0 else 0
    check("The player cannot fly through", out == 0, "%d of %d got through" % (out, 2 * len(tried)))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None, "busy": False}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.AI.Freeze 0"); c.console("aegis.God 0")
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines = ["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed)]
        with open(OUT, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        state["done"] = True

    def tick(dt):
        if state["done"] or state["busy"]:
            return
        state["busy"] = True
        try:
            next(state["gen"])
        except StopIteration:
            finish()
        except Exception:
            import traceback
            RESULTS.append(("FAIL", "crashed", traceback.format_exc().replace("\n", " | "))); finish()
        finally:
            state["busy"] = False

    state["handle"] = unreal.register_slate_post_tick_callback(tick)
    builtins.aegis_edges_results = RESULTS
    print("edges test started ->", OUT)


run()
