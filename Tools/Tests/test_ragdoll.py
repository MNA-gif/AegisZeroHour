# GDD §19.2 / §19.3 · PIE test: hits and wind-ups never tint the whole enemy, a small yellow glint announces an attack;
# corpses fall, never hang or jump (also in slowed time), keep simulating and come to rest.
# Run in PIE on L_Test_Movement (suite "ragdoll"). Results: Saved/Tests/ragdoll_results.txt

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "ragdoll_results.txt")
E = "/Game/Aegis/Characters/Enemies/"
GS = unreal.GameplayStatics
BONES = ("pelvis", "head", "hand_l", "hand_r", "foot_l", "foot_r", "spine_03")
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


def low(e):
    return min(e.mesh.get_socket_location(b).z for b in BONES)


def spawn(c, path, x, y, z=95):
    return unreal.AegisTestLibrary.spawn_actor_for_test(c.world, unreal.load_asset(E + path).generated_class(), V(x, y, z), unreal.Rotator(0, 0, 180))


def fall(c, slow):
    """Kills eight enemies (on the ground and in the air) and follows each body every frame."""
    kinds = ["Rusher/BP_Enemy_Rusher", "GlassCannon/BP_Enemy_GlassCannon", "Tank/BP_Enemy_Tank", "Ch2_Arctic/IceBreaker/BP_Enemy_IceBreaker"]
    rows = []
    for k, p in enumerate(kinds):
        for z in (95, 420):
            rows.append(dict(name="%s %s" % (p.split("_")[-1], "air" if z > 200 else "ground"), e=spawn(c, p, -2300 + (220 if z > 200 else 0), 1250 + k * 330, z), up=0.0, kin=0, last=None))
    t0 = GS.get_time_seconds(c.world)
    while GS.get_time_seconds(c.world) - t0 < 0.12:
        yield
    for r in rows:
        unreal.AegisDamageLibrary.apply_damage(c.pawn, r["e"], 99999.0, unreal.GameplayTag(), None)
    t0, real0, slowed = GS.get_time_seconds(c.world), c.now(), False
    while GS.get_time_seconds(c.world) - t0 < 6.0 and c.now() - real0 < 25:
        t = GS.get_time_seconds(c.world) - t0
        if slow and t > 0.25 and not slowed:           # the hit-stop / chrono case that threw bodies into the air
            r0 = c.now()
            while c.now() - r0 < 1.5:
                GS.set_global_time_dilation(c.world, 0.02)
                yield
            GS.set_global_time_dilation(c.world, 1.0)
            slowed = True
        for r in rows:
            z = r["e"].mesh.get_socket_location("pelvis").z
            r["up"] = max(r["up"], z - r["last"]) if r["last"] is not None else 0.0
            r["last"] = z if r["last"] is None or z < r["last"] or t < 0.6 else r["last"]
            if t > 0.3 and not r["e"].mesh.is_simulating_physics():
                r["kin"] += 1
        yield
    tag = "slowed time" if slow else "normal time"
    check("%s: every corpse lies on the floor (none hangs)" % tag, all(low(r["e"]) < 30 and r["last"] < 75 for r in rows),
          ", ".join("%s %.0f/%.0f" % (r["name"], r["last"], low(r["e"])) for r in rows))
    check("%s: no corpse jumps back up" % tag, all(r["up"] < 45 for r in rows), ", ".join("%s +%.0f" % (r["name"], r["up"]) for r in rows))
    check("%s: bodies stay physical (never frozen into a pose)" % tag, all(r["kin"] == 0 for r in rows), str([r["kin"] for r in rows]))
    check("%s: bodies come to rest" % tag, sum(1 for r in rows if r["e"].is_ragdoll_settled()) >= 6,
          ", ".join("%s %s %.0f cm/s" % (r["name"], r["e"].is_ragdoll_settled(), r["e"].get_active_ragdoll().get_top_speed()) for r in rows))
    c.rows = rows


def scenario(c):
    yield
    c.console("aegis.God 1"); c.console("aegis.AI.Freeze 0")
    olds = GS.get_all_actors_of_class(c.world, unreal.AegisEnemyBase)
    for e in olds:
        e.get_movement_component().disable_movement()
        e.set_actor_location(V(-2800, -2500, 92), False, True)

    # ---- §19.2: one attacker in front of the player ----
    for path, dist, what in (("Rusher/BP_Enemy_Rusher", 170, "melee"), ("GlassCannon/BP_Enemy_GlassCannon", 800, "ranged")):
        c.pawn.set_actor_location(V(-2800, 2000, 100), False, True)
        c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
        e = spawn(c, path, -2800 + dist, 2000)
        yield from wait(c, 0.4)
        unreal.AegisDamageLibrary.apply_damage(c.pawn, e, 1.0, unreal.GameplayTag(), None)
        tint, t0 = 0, c.now()
        yield
        while c.now() - t0 < 9 and not (e.get_attack_glint() and e.get_attack_glint().get_flash_count()):
            tint += e.is_state_overlay_on()
            yield
        n = e.get_attack_glint().get_flash_count() if e.get_attack_glint() else 0
        on = n > 0 and e.get_attack_glint().is_flashing()
        r0 = c.now()
        while c.now() - r0 < 0.4:
            tint += e.is_state_overlay_on()
            yield
        check("A %s attack is announced by a glint" % what, n >= 1 and on, "%d glints after %.1f s" % (n, c.now() - t0))
        check("The hit and the wind-up of the %s enemy put no colour over the body" % what, tint == 0, "%d tinted frames" % tint)
        e.get_movement_component().disable_movement()
        e.set_actor_location(V(-2800, -2500, 92), False, True)
        c.console("aegis.AI.Freeze 1"); yield; c.console("aegis.AI.Freeze 0")

    c.console("aegis.AI.Freeze 1")
    yield from fall(c, False)
    for r in c.rows:
        r["e"].mesh.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    yield from fall(c, True)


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
    builtins.aegis_ragdoll_results = RESULTS
    print("ragdoll test started ->", OUT)


run()
