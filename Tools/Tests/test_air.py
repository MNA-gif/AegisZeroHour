# GDD §19.7 · PIE test: the air of Chapter 1 (rain into the face, wet screen and weapon, dry under a roof), the landing helicopter
# (wind, shake), and that the controls card has its keys right after a cold level start.
# Run in PIE on L_Ch1_RustyRain (suite "air"). Results: Saved/Tests/air_results.txt

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "air_results.txt")
E = "/Game/Aegis/Characters/Enemies/"
RESULTS = []
ROOFS = [(8000, -3800, -140), (7000, -4400, -140), (14000, -1000, 100)]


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
    c.console("aegis.God 1"); c.console("aegis.AI.Freeze 1")
    GS = unreal.GameplayStatics
    ui = unreal.AegisInGameUISubsystem.get(c.world)
    t0 = c.now()
    while c.now() - t0 < 15 and not ui.get_control_rows():
        yield
    rows = [r.split(" = ") for r in ui.get_control_rows()]
    check("The controls card of Chapter 1 shows a key for every action", len(rows) == 14 and all(len(r) == 2 and r[1].strip() for r in rows), str(rows))
    ui.show_controls(False)

    air = unreal.AegisAirComponent.get(c.world)
    check("Chapter 1 has its air", air is not None and air.get_layers() >= 3, "layers %d" % (air.get_layers() if air else 0))
    c.pawn.set_actor_location(V(-14000, 4300, 1300), False, True)
    worst = 1e9
    for yaw in (0, 90, 180, -90):
        c.pc.set_control_rotation(unreal.Rotator(0, 0, yaw))
        yield from wait(c, 2.6)
        v, f = air.get_velocity(), c.pc.get_control_rotation().get_forward_vector()
        worst = min(worst, -(v.x * f.x + v.y * f.y))
    check("The rain falls fast and towards the eyes wherever the player looks", worst > 300 and air.get_velocity().z < -2000, "towards %.0f, down %.0f" % (worst, -air.get_velocity().z))
    check("Outside: drops on the screen, beads on weapon and arms", air.get_lens_wet() > 0.4 and air.get_body_wet() > 0.4 and air.get_wet_meshes() >= 2 and not air.is_under_roof(),
          "lens %.2f body %.2f meshes %d" % (air.get_lens_wet(), air.get_body_wet(), air.get_wet_meshes()))
    wet, roof = air.get_lens_wet(), None
    for a in GS.get_all_actors_of_class(c.world, unreal.PlayerStart):
        pass
    for x, y, z in ROOFS:
        c.pawn.set_actor_location(V(x, y, z), False, True)
        yield from wait(c, 0.6)
        if air.is_under_roof():
            roof = (x, y, z); break
    if roof:
        yield from wait(c, 5.0)
    check("Under a roof the screen dries", roof is not None and air.get_lens_wet() < wet * 0.5, "%s lens %.2f -> %.2f" % (roof, wet, air.get_lens_wet()))

    # ---- Helicopter ----
    sc = GS.get_all_actors_of_class(c.world, unreal.AegisHelipadScene)[0]
    pad = sc.get_actor_location()
    c.pawn.set_actor_location(pad + V(-560, -430, 120), False, True)
    yield from wait(c, 1.0)
    fl = sc.get_editor_property("Flight")
    hulls = [m for m in sc.get_components_by_class(unreal.StaticMeshComponent) if m.static_mesh and "Downwash" not in m.static_mesh.get_name()]
    check("A helicopter exists on every machine", len(hulls) >= 3, "%s own=%s" % ([m.static_mesh.get_name() for m in hulls], sc.uses_own_helicopter()))
    sc.play()
    wash = shake = 0.0
    seen = False
    t0 = c.now()
    while c.now() - t0 < 9.5:
        wash = max(wash, sc.get_wash()); shake = max(shake, c.pawn.get_camera_shake())
        seen = seen or any(m.is_visible() and "Downwash" in m.static_mesh.get_name() for m in sc.get_components_by_class(unreal.StaticMeshComponent) if m.static_mesh)
        yield
    check("Landing: rotor wind over the pad", wash > 0.8 and seen, "wash %.2f" % wash)
    check("Landing: the ground shakes", shake > 0.5, "shake %.2f deg" % shake)
    check("It stands on the pad", abs(fl.get_world_location().z - pad.z) < 40, "%.0f cm" % (fl.get_world_location().z - pad.z))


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
    builtins.aegis_air_results = RESULTS
    print("air test started ->", OUT)


run()
