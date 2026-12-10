# GDD §14.6 Debug console commands (M0 step 10), GDD §4.6 Overdrive · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement: Rusher_1..3):
#   exec(open(r"<project>/Tools/Tests/test_cheats.py", encoding="utf-8").read())
# Results: Saved/Tests/cheats_results.txt and builtins.aegis_cheats_results.

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "cheats_results.txt")
RESULTS = []
I = "/Game/Aegis/Core/Input/"


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def tag(name):
    t = unreal.GameplayTag()
    t.import_text('(TagName="%s")' % name)
    return t


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.asc = unreal.AbilitySystemLibrary.get_ability_system_component(self.pawn)
        self.move = self.pawn.get_movement_component()
        self.chrono = self.pawn.get_component_by_class(unreal.AegisChronoComponent)
        found = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisEnemyBase)
        self.enemies = sorted(found, key=lambda e: e.get_actor_label())
        self.tuning = self.enemies[0].get_combat_tuning()

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def overdrive(self): return self.asc.has_matching_gameplay_tag(tag("State.Overdrive.Active"))


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def wait_until(c, fn, timeout):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        yield
    return fn()


def pool(e):
    return e.get_health() + e.get_armor()


def dash_recharge(c):
    """Dash once, return the time until both charges are back."""
    c.pawn.set_actor_location(V(-1500, -1500, 100), False, True)
    yield from wait(c, 0.3)
    yield from wait_until(c, lambda: c.move.get_dash_charges() == 2, 3.0)
    unreal.InputService.inject_action(I + "IA_Dash")
    ok = yield from wait_until(c, lambda: c.move.get_dash_charges() == 1, 1.0)
    t0 = c.now()
    yield from wait_until(c, lambda: c.move.get_dash_charges() == 2, 3.0)
    return (c.now() - t0) if ok else -1.0


def scenario(c):
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    c.console("aegis.Overdrive 0")
    yield from wait(c, 0.3)
    r1, r2 = c.enemies[0], c.enemies[1]

    # --- damage +40 % ---
    before = pool(r1)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r1, 10.0, unreal.GameplayTag(), None)
    yield
    normal = before - pool(r1)
    c.console("aegis.Overdrive 1")
    yield
    on = c.overdrive()
    before = pool(r1)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r1, 10.0, unreal.GameplayTag(), None)
    yield
    boosted = before - pool(r1)
    mult = c.tuning.overdrive_damage_multiplier
    check("aegis.Overdrive 1 sets State.Overdrive.Active", on, "tag %s" % on)
    check("Overdrive: player damage x%.2f (GDD §4.6 +40 %%)" % mult, abs(normal - 10.0) < 0.01 and abs(boosted - 10.0 * mult) < 0.01,
          "10 damage took %.2f off normally, %.2f in Overdrive" % (normal, boosted))
    before = c.pawn.get_health() + c.pawn.get_armor()
    c.console("aegis.God 0")
    unreal.AegisDamageLibrary.apply_damage(r2, c.pawn, 10.0, unreal.GameplayTag(), None)
    yield
    taken = before - (c.pawn.get_health() + c.pawn.get_armor())
    c.console("aegis.God 1")
    check("Overdrive does not boost enemy damage", abs(taken - 10.0) < 0.01, "player lost %.2f" % taken)

    # --- Chrono gain x2 ---
    c.chrono.set_energy(0.0)
    c.chrono.gain_energy(10.0)
    gain_on = c.chrono.get_energy()
    c.console("aegis.Overdrive 0")
    yield
    c.chrono.set_energy(0.0)
    c.chrono.gain_energy(10.0)
    gain_off = c.chrono.get_energy()
    check("Overdrive: Chrono bar fills x%.0f" % c.tuning.chrono_gain_multiplier_overdrive,
          abs(gain_on - 10.0 * c.tuning.chrono_gain_multiplier_overdrive) < 0.01 and abs(gain_off - 10.0) < 0.01,
          "+10 %% gain -> %.1f in Overdrive, %.1f without" % (gain_on, gain_off))
    c.chrono.set_energy(0.0)

    # --- dash recharge 0.8 s ---
    t_off = yield from dash_recharge(c)
    c.console("aegis.Overdrive 1")
    yield
    t_on = yield from dash_recharge(c)
    check("Overdrive: dash charge time 0.8 s (normal 1.2 s)", abs(t_on - 0.8) < 0.08 and abs(t_off - 1.2) < 0.08,
          "recharge %.2f s in Overdrive, %.2f s without" % (t_on, t_off))

    # --- glory kill threshold 35 % ---
    hp_max = r2.get_max_health()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r2, 1.0, unreal.GameplayTag(), None)   # strip nothing; just a hit
    yield
    # bring r2 to ~30 % health: damage until health below 0.3 * max, in small steps (armor takes its share first)
    for _ in range(200):
        if r2.get_health() <= 0.30 * hp_max or r2.is_dead():
            break
        unreal.AegisDamageLibrary.apply_damage(c.pawn, r2, 2.0, unreal.GameplayTag(), None)
        yield
    pct = r2.get_health() / hp_max
    check("Overdrive: glory stagger at %.0f %% health (normal %.0f %%)" % (c.tuning.glory_kill_health_threshold_overdrive * 100, c.tuning.glory_kill_health_threshold * 100),
          r2.is_glory_staggered() and pct > c.tuning.glory_kill_health_threshold,
          "staggered %s at %.0f %% health" % (r2.is_glory_staggered(), pct * 100))

    c.console("aegis.Overdrive 0")
    yield
    check("aegis.Overdrive 0 clears the tag", not c.overdrive(), "tag %s" % c.overdrive())
    c.console("aegis.Overdrive")
    yield
    toggled = c.overdrive()
    c.console("aegis.Overdrive 0")
    yield
    check("aegis.Overdrive without argument toggles", toggled and not c.overdrive(), "after toggle %s" % toggled)

    # --- resources ---
    eco = unreal.AegisEconomySubsystem.get(c.world)
    n0, b0 = eco.get_units(unreal.AegisResourceType.NANO_ALLOY), eco.get_units(unreal.AegisResourceType.BIO_POLYMER)
    c.console("aegis.GiveResources 5 3")
    yield
    n1, b1 = eco.get_units(unreal.AegisResourceType.NANO_ALLOY), eco.get_units(unreal.AegisResourceType.BIO_POLYMER)
    check("aegis.GiveResources 5 3", n1 - n0 == 5 and b1 - b0 == 3, "Nano-Alloy %d -> %d, Bio-Polymer %d -> %d" % (n0, n1, b0, b1))

    # --- detection debug cvar ---
    c.console("aegis.AI.ShowDetection 1")
    yield from wait(c, 0.2)
    v = unreal.SystemLibrary.get_console_variable_int_value("aegis.AI.ShowDetection")
    check("aegis.AI.ShowDetection 1 is set (cones drawn each frame)", v == 1, "cvar %d" % v)


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.Overdrive 0")
        c.console("aegis.AI.Freeze 0")
        c.console("aegis.AI.ShowDetection 0")   # the cvar outlives PIE: leave the sight cones off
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
    builtins.aegis_cheats_results = RESULTS
    print("cheats test started ->", OUT)


run()
