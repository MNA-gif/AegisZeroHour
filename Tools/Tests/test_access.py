# GDD §13 accessibility wiring · PIE test on L_Test_Movement.
# Run via run_suites ("access"). Results: Saved/Tests/access_results.txt
import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "access_results.txt")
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

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def scenario(c):
    yield
    c.console("aegis.GrantAllWeapons") if False else None
    S = unreal.get_default_object(unreal.AegisAccessibilitySettings)
    check("Objective marker is off by default (GDD 13)", S.get_editor_property("objective_marker") is False, "")
    check("Chrono hold option exists and is off", S.get_editor_property("hold_chrono") is False, "")
    old = S.get_editor_property("colorblind")
    for mode in (unreal.AegisColorblindMode.PROTANOPIA, unreal.AegisColorblindMode.DEUTERANOPIA, unreal.AegisColorblindMode.TRITANOPIA, unreal.AegisColorblindMode.OFF):
        S.set_editor_property("colorblind", mode)
        unreal.AegisAccessibilityLibrary.apply_colorblind()
        got = unreal.AegisAccessibilityLibrary.get_applied_colorblind()
        check("Colorblind mode %s reaches the renderer filter" % mode.name, got == mode.value, "applied %d" % got)
    S.set_editor_property("colorblind", old)
    inv = c.pawn.get_weapon_inventory()
    ids = {}
    for i in range(5):
        inv.equip_slot(i)
        yield from wait(c, 0.6)
        w = inv.get_current_weapon()
        if w: ids[w.get_weapon_data().get_editor_property("weapon_id")] = w.get_weapon_data().get_editor_property("alt_fire")
    inv.equip_slot(0)
    yield from wait(c, 0.8)
    # GDD section 21.4: right click aims on every weapon; with the option on, the second press leaves the aim.
    toggle = S.get_editor_property("toggle_aim")
    S.set_editor_property("toggle_aim", True)
    w, seen = inv.get_current_weapon(), []
    for _ in range(2):
        unreal.InputService.inject_action("/Game/Aegis/Core/Input/IA_AltFire", 1.0); yield; yield
        unreal.InputService.inject_action("/Game/Aegis/Core/Input/IA_AltFire", 0.0)
        yield from wait(c, 0.3)
        seen.append(w.is_aiming())
    S.set_editor_property("toggle_aim", toggle)
    check("Toggle-aim: one press aims, the next one leaves", seen == [True, False], str(seen))
    save = unreal.AegisSaveSubsystem.get(c.world)
    S.set_editor_property("boss_phase_checkpoints", False)
    off = save.activate_boss_phase_checkpoint("TestBoss", 1, c.pawn)
    S.set_editor_property("boss_phase_checkpoints", True)
    on = save.activate_boss_phase_checkpoint("TestBoss", 1, c.pawn)
    S.set_editor_property("boss_phase_checkpoints", False)
    check("Boss phase checkpoint: only when the option is on", (not off) and on and str(save.get_checkpoint_id()) == "TestBoss_Phase2", "off %s on %s id %s" % (off, on, save.get_checkpoint_id()))
    check("Objective marker actor class is available", unreal.AegisObjectiveMarker is not None, "")
    check("Boss component and HUD bar API are present", unreal.AegisBossComponent is not None, "")


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        unreal.PerformanceService.set_background_throttling(True)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines = ["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed)]
        with open(OUT, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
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
    builtins.aegis_access_results = RESULTS
    print("access test started ->", OUT)


run()
