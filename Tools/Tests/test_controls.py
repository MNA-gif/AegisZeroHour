# GDD §19.6 · PIE test: the controls card (keys from the real bindings, ticks off what was tried, H hides it), the
# Chrono-Reflex reminders, the pause menu page.
# Run in PIE on L_Test_Movement (suite "controls"). Results: Saved/Tests/controls_results.txt

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "controls_results.txt")
E = "/Game/Aegis/Characters/Enemies/"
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


def press(name):
    unreal.InputService.inject_key(name)


def scenario(c):
    yield
    c.console("aegis.God 1"); c.console("aegis.AI.Freeze 0")
    ui = unreal.AegisInGameUISubsystem.get(c.world)
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        e.get_movement_component().disable_movement()
        e.set_actor_location(V(-2800, -2500, 92), False, True)
    c.pawn.set_actor_location(V(-2800, 2000, 100), False, True)
    yield from wait(c, 3.0)
    check("The card stays away outside Chapter 1", not ui.is_controls_shown(), "")
    ui.show_controls(True)
    yield from wait(c, 0.8)
    rows = ui.get_control_rows()
    keys = dict(r.split(" = ") for r in rows)
    imc = unreal.load_asset("/Game/Aegis/Core/Input/IMC_Default").get_editor_property("default_key_mappings").get_editor_property("mappings")
    q = [m.key.export_text() for m in imc if m.action.get_name() == "IA_Chrono" and "Gamepad" not in m.key.export_text()]
    check("The card names every action with a key", ui.is_controls_shown() and len(rows) == 12 and all(keys.values()), str(rows))
    check("Chrono-Reflex shows the key of the mapping context", keys.get("CHRONO-REFLEX") == q[0].upper(), "%s / %s" % (keys.get("CHRONO-REFLEX"), q))
    press("R")
    yield from wait(c, 0.3)
    press("LeftShift")
    yield from wait(c, 0.3)
    check("Tried actions are ticked off", ui.get_controls_done() >= 2, "%d of %d" % (ui.get_controls_done(), len(rows)))
    ui.show_controls(False)
    yield from wait(c, 0.8)
    check("Hidden again", not ui.is_controls_shown() and not ui.get_control_rows(), "")

    # ---- Reminders ----
    chrono = c.pawn.get_chrono()
    chrono.set_energy(100.0)
    e = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, unreal.load_asset(E + "Rusher/BP_Enemy_Rusher").generated_class(), V(-1900, 2000, 95), unreal.Rotator(0, 0, 180))
    yield from wait(c, 0.2)
    e.get_movement_component().disable_movement()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, e, 1.0, unreal.GameplayTag(), None)
    t0, seen = c.now(), ""
    while c.now() - t0 < 5 and not seen:
        seen = ui.get_key_hint()
        yield
    check("First fight with a charged bar: the key is shown", seen.startswith("[%s]" % q[0].upper()) and "CHRONO" in seen, seen)
    n = ui.get_key_hint_count()
    chrono.start_chrono()
    yield from wait(c, 0.8)
    check("Using it takes the reminder away", ui.get_key_hint() == "", ui.get_key_hint())
    chrono.stop_chrono()
    e.set_actor_location(V(-2800, -2500, 92), False, True)
    yield from wait(c, 0.3)

    # ---- Pause menu ----
    ui.open_pause_menu()
    yield from wait(c, 0.5)
    has = "CONTROLS" in [str(x) for x in ui.get_pause_entries()]
    ui.pause_activate("CONTROLS")
    yield from wait(c, 0.5)
    check("Pause menu has a CONTROLS page", has and ui.get_pause_screen() == 3, "screen %d" % ui.get_pause_screen())
    ui.pause_back()
    yield from wait(c, 0.4)
    ui.close_pause_menu()
    yield from wait(c, 0.6)
    check("The menu closes again", not ui.is_pause_menu_open(), "")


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
    builtins.aegis_controls_results = RESULTS
    print("controls test started ->", OUT)


run()
