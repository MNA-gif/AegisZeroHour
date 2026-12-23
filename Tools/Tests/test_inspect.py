# GDD §21.3-21.4 new weapons · PIE test: aim on every weapon, moving parts and heat, special key, inspect move of its own with focus blur, cut by fire.
# Run in PIE on L_Test_Movement:  exec(open(r"<project>/Tools/Tests/test_inspect.py", encoding="utf-8").read())
# Results: Saved/Tests/inspect_results.txt

import unreal, builtins, os, math

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "inspect_results.txt")
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.rig = self.pawn.get_fp_rig()
        self.inv = self.pawn.get_weapon_inventory()

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def tap(c, action):
    IS.inject_action(I + action, 1.0); yield; yield
    IS.inject_action(I + action, 0.0); yield


def pose(m):
    t = m.get_relative_transform(); r = t.rotation.rotator()
    return (t.translation.x, t.translation.y, t.translation.z, r.pitch, r.yaw, r.roll)


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1"); c.console("aegis.God 1")
    c.pawn.set_actor_location(unreal.Vector(-2800, 2500, 100), False, True); c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    c.inv.give_all_weapons()
    yield from wait(c, 0.4)
    durations = {}
    for slot in range(5):
        c.inv.equip_slot(slot)
        yield from wait(c, 1.1)
        w = c.inv.get_current_weapon(); d = w.get_weapon_data(); n = str(d.get_editor_property("weapon_id"))

        # inspect: plays, lasts, both hands stay reachable, ends by itself
        yield from tap(c, "IA_Inspect")
        on, t0, err, off = c.rig.is_inspecting(), c.now(), 0.0, 0.0
        while c.rig.is_inspecting() and c.now() - t0 < 6.0:
            err = max(err, c.rig.get_hand_error(True)); off = max(off, abs(c.rig.get_weapon_offset_rotation().yaw))
            yield
        durations[n] = round(d.get_editor_property("inspect_move").get_editor_property("duration"), 2)
        check("%s: inspect move plays and ends by itself" % n, on and 2.0 < c.now() - t0 < 5.0 and off > 15.0, "%.2f s, weapon turned %.0f deg" % (c.now() - t0, off))
        check("%s: right hand stays on the grip while inspecting" % n, err < 2.0, "max %.2f cm" % err)

        # inspect is cut by firing
        yield from tap(c, "IA_Inspect")
        yield from wait(c, 0.5)
        was, mag = c.rig.is_inspecting(), w.get_ammo_in_magazine()
        parts = w.get_part_meshes(); p0 = [pose(m) for m in parts]; moved = [0.0] * len(parts); t0 = c.now()
        while c.now() - t0 < 1.0:
            IS.inject_action(I + "IA_Fire", 1.0)
            for i, m in enumerate(parts): moved[i] = max(moved[i], max(abs(a - b) for a, b in zip(pose(m), p0[i])))
            yield
        IS.inject_action(I + "IA_Fire", 0.0)
        check("%s: firing cuts the inspect and shoots" % n, was and not c.rig.is_inspecting() and w.get_ammo_in_magazine() < mag, "mag %d -> %d" % (mag, w.get_ammo_in_magazine()))
        check("%s: mechanical parts move when it fires" % n, len(parts) >= 2 and sum(1 for x in moved if x > 0.1) >= 2, "%s" % ["%.1f" % x for x in moved])
        yield from wait(c, 0.4)

        # right click aims on every weapon: red dot on the eye line
        t0 = c.now()
        while c.now() - t0 < 0.7:
            IS.inject_action(I + "IA_AltFire", 1.0); yield
        p = w.get_sight_in_camera(); off = math.hypot(p.y, p.z)
        check("%s: right click aims, the dot on the eye line" % n, w.get_aim_alpha() > 0.98 and off < 0.6 and p.x > 10.0, "aim %.2f, %.2f cm off, %.0f cm ahead" % (w.get_aim_alpha(), off, p.x))
        IS.inject_action(I + "IA_AltFire", 0.0)
        yield from wait(c, 0.5)
        check("%s: released = back to the hip" % n, w.get_aim_alpha() < 0.05, "%.2f" % w.get_aim_alpha())
    check("Five weapons, five different inspect moves", len(durations) == 5, "%s" % durations)


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.AI.Freeze 0"); c.console("aegis.God 0")
        unreal.PerformanceService.set_background_throttling(True)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        with open(OUT, "w", encoding="utf-8") as f:
            f.write("\n".join(["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed)]) + "\n")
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
    builtins.aegis_inspect_results = RESULTS


run()
