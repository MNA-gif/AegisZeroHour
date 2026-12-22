# GDD §4.12 Workbench economy · PIE regression test: 3 fragments = 1 unit, whole units from stashes (hold E),
# spending, and aegis.Economy.Report against the GDD chapter budgets (27 Nano-Alloy / 19 Bio-Polymer in total).
#
# How to run (PIE must be running on L_Test_Movement):
#   exec(open(r"<project>/Tools/Tests/test_economy.py", encoding="utf-8").read())
# Results: Saved/Tests/economy_results.txt and builtins.aegis_economy_results.

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "economy_results.txt")
L = unreal.AegisLootType
R = unreal.AegisResourceType
RT = unreal.AegisStashRoute
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z=100):
    return unreal.Vector(float(x), float(y), float(z))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.hud = self.pc.get_hud()
        self.eco = unreal.AegisEconomySubsystem.get(self.world)
        wp = self.world.get_path_name()
        self.loot = unreal.find_object(None, wp + ":AegisLootSubsystem_0")
        self.t = unreal.load_asset("/Game/Aegis/Data/DA_EconomyTuning")
        self.temp = []
        self.units_done = []
        self.opened = []
        self.eco.on_unit_completed.add_callable(lambda t: self.units_done.append(t))
        self.eco.on_stash_opened.add_callable(lambda s: self.opened.append(s.get_name()))

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def stash(self, x, y, res, units, route):
        s = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, unreal.AegisStash, V(x, y, 15), unreal.Rotator(0, 0, 0))
        s.set_contents(res, units)
        s.set_editor_property("route", route)
        self.temp.append(s)
        return s

    def put_player(self, x, y, yaw=0.0, pitch=0.0):
        self.pawn.set_actor_location(V(x, y, 100), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))
        self.pc.set_control_rotation(unreal.Rotator(0, pitch, yaw))

    def u(self, r): return self.eco.get_units(r)
    def f(self, r): return self.eco.get_fragments(r)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def wait_until(c, fn, timeout):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        yield
    return fn()


def frames(n):
    for _ in range(n):
        yield


def scenario(c):
    yield
    c.console("aegis.God 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        e.set_actor_location(V(-4000, 4000, -500), False, True)
    for s in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisStash):
        s.destroy_actor()
    c.eco.reset_economy()
    yield from frames(2)
    t = c.t
    b = [(x.nano_alloy, x.bio_polymer) for x in t.chapter_budgets]
    check("GDD numbers: 3 fragments = 1 unit; chapter budgets 5/4 5/4 6/4 6/4 5/3 = 27 / 19; >= 60 % of stashes hidden",
          t.fragments_per_unit == 3 and b == [(5, 4), (5, 4), (6, 4), (6, 4), (5, 3)] and sum(x[0] for x in b) == 27 and sum(x[1] for x in b) == 19
          and abs(t.min_hidden_stash_share - 0.6) < 1e-4 and abs(t.fragment_share_of_budget - 0.2) < 1e-4,
          "per unit %d, budgets %s, hidden %.2f, fragment share %.2f" % (t.fragments_per_unit, b, t.min_hidden_stash_share, t.fragment_share_of_budget))

    # ---------------- fragments ----------------
    c.put_player(-1500, 0, 0)
    yield from frames(2)
    seen = []
    for i in range(3):
        c.loot.spawn_drops([L.NANO_FRAGMENT], V(-1300, 0, 0))
        yield from wait_until(c, lambda: c.eco.get_fragments_collected(R.NANO_ALLOY) > i, 2.0)
        seen.append((c.u(R.NANO_ALLOY), c.f(R.NANO_ALLOY)))
    check("Picking up Nano-Alloy fragments: 1 -> 0 units + 1, 2 -> 0 + 2, 3 -> 1 unit + 0 (event fired once)",
          seen == [(0, 1), (0, 2), (1, 0)] and c.units_done == [R.NANO_ALLOY], "(units, fragments) %s, unit events %s" % (seen, c.units_done))
    for i in range(2):
        c.loot.spawn_drops([L.BIO_POLYMER_FRAGMENT], V(-1300, 0, 0))
        yield from wait_until(c, lambda: c.eco.get_fragments_collected(R.BIO_POLYMER) > i, 2.0)
    check("2 Bio-Polymer fragments stay fragments (0 units, 2 / 3); Nano-Alloy is untouched",
          c.u(R.BIO_POLYMER) == 0 and c.f(R.BIO_POLYMER) == 2 and c.u(R.NANO_ALLOY) == 1,
          "Bio %d + %d/3, Nano %d" % (c.u(R.BIO_POLYMER), c.f(R.BIO_POLYMER), c.u(R.NANO_ALLOY)))

    # ---------------- stash ----------------
    s = c.stash(-2500, -2500, R.BIO_POLYMER, 2, RT.SHADOW)
    yield from frames(2)
    c.put_player(-2380, -2500, 180, -40)
    yield from frames(2)
    cam = c.pc.player_camera_manager.get_camera_location()
    c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, s.get_actor_location()))   # aim at the case
    yield from frames(3)
    focus = c.pawn.get_focused_interactable() == s
    prompt = c.hud.get_prompt_text()
    lit = (s.get_led_level(), s.is_glowing())
    c.pawn.start_interact()
    t0 = c.now()
    yield from wait_until(c, lambda: s.is_opened(), 2.0)
    took = c.now() - t0
    c.pawn.stop_interact()
    yield from frames(3)
    after = (c.u(R.BIO_POLYMER), c.hud.get_prompt_text(), c.pawn.get_focused_interactable() is None)
    c.pawn.start_interact()
    yield from wait(c, 1.0)
    c.pawn.stop_interact()
    check("Stash: \"[E] Open stash\", held %.1f s -> +2 Bio-Polymer, then no prompt and it cannot be opened again" % t.stash_open_time,
          focus and prompt == "[E] Open stash" and abs(took - t.stash_open_time) < 0.12 and after[0] == 2 and after[1] == "" and after[2]
          and c.u(R.BIO_POLYMER) == 2 and c.opened == [s.get_name()] and c.eco.get_stashes_opened() == 1,
          "focus %s, prompt '%s', took %.2f s, Bio %d, prompt after '%s', opened %s" % (focus, prompt, took, after[0], after[1], c.opened))

    yield from wait(c, t.stash_led_off_time)
    dark = (s.get_led_level(), s.is_glowing())
    check("The LED strips of a stash are on while it is full and go out when it is taken", lit == (1.0, True) and dark == (0.0, False),
          "full: level %.2f, glowing %s; taken: level %.2f, glowing %s" % (lit + dark))

    snd = t.stash_open_sound
    check("The stash has its opening sound, and it lasts as long as the LEDs flicker", snd is not None and snd.get_editor_property("duration") >= t.stash_led_off_time,
          "%s %.2f s, LEDs %.2f s" % (snd.get_name() if snd else None, snd.get_editor_property("duration") if snd else 0, t.stash_led_off_time))

    # ---------------- spending ----------------
    before = (c.u(R.NANO_ALLOY), c.u(R.BIO_POLYMER))
    no = c.eco.spend(2, 0)
    mid = (c.u(R.NANO_ALLOY), c.u(R.BIO_POLYMER))
    yes = c.eco.spend(1, 2)
    end = (c.u(R.NANO_ALLOY), c.u(R.BIO_POLYMER))
    check("Spend: 2 Nano with only 1 -> refused, nothing taken; 1 Nano + 2 Bio -> paid (workbench will use this)",
          before == (1, 2) and not no and mid == before and yes and end == (0, 0), "before %s, refused %s -> %s, paid %s -> %s" % (before, not no, mid, yes, end))

    # ---------------- aegis.Economy.Report ----------------
    c.stash(-2500, -2200, R.NANO_ALLOY, 2, RT.EXPLORATION)
    c.stash(-2500, -1900, R.NANO_ALLOY, 2, RT.STORM)
    c.stash(-2500, -1600, R.BIO_POLYMER, 1, RT.STORM)
    yield
    rep1 = unreal.AegisEconomySubsystem.build_report(c.world, 1)
    rep3 = unreal.AegisEconomySubsystem.build_report(c.world, 3)
    rep6 = unreal.AegisEconomySubsystem.build_report(c.world, 6)
    ok1 = "Stashes 4: Nano-Alloy 4, Bio-Polymer 3; Shadow/Exploration 2 (50 %" in rep1 and "TOO FEW HIDDEN" in rep1 and "Nano OK / Bio OK" in rep1
    check("Report, chapter 1 (budget 5/4 -> stashes ~4.0/~3.2): 4 Nano + 3 Bio = OK; 2 of 4 hidden (50 %) = TOO FEW HIDDEN",
          ok1, rep1.replace("\n", " | "))
    check("Report, chapter 3 (6/4 -> ~4.8/~3.2): Nano 4 still within 1 -> OK; chapter 6: no budget (nothing after T5)",
          "Nano OK" in rep3 and "No GDD budget for chapter 6" in rep6, rep3.splitlines()[-2] + " | " + rep6.splitlines()[-2])
    c.console("aegis.Economy.Report 1")
    yield from frames(2)


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        try:
            c.pawn.stop_interact()
        except Exception:
            pass
        for a in c.temp:
            try:
                a.destroy_actor()
            except Exception:
                pass
        c.console("aegis.God 0")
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
    builtins.aegis_economy_results = RESULTS
    print("economy test started ->", OUT)


run()
