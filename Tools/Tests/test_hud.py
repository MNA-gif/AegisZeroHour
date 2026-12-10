# GDD §12 HUD, GDD §4.3 armor feedback · PIE regression test for the helmet HUD (AAegisHUD + DA_HUD).
#
# How to run (PIE must be running on L_Test_Movement):
#   exec(open(r"<project>/Tools/Tests/test_hud.py", encoding="utf-8").read())
# Results: Saved/Tests/hud_results.txt and builtins.aegis_hud_results.

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "hud_results.txt")
I = "/Game/Aegis/Core/Input/"
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.hud = self.pc.get_hud()
        self.data = unreal.load_asset("/Game/Aegis/UI/DA_HUD")
        self.loot = unreal.find_object(None, self.world.get_path_name() + ":AegisLootSubsystem_0")
        self.enemy = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisEnemyBase)[0]

    def now(self): return unreal.GameplayStatics.get_real_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def hurt(self, amount):
        unreal.AegisDamageLibrary.apply_damage(self.enemy, self.pawn, float(amount), unreal.GameplayTag(), None)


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
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 0")
    c.console("aegis.Overdrive 0")
    p, h = c.pawn, c.hud
    yield from frames(3)

    check("DA_HUD is set on the HUD and the HUD draws (vitals text present)",
          h.get_vitals_text() != "", "vitals '%s'" % h.get_vitals_text())

    # ---- Health + armor plates ----
    def vitals_match():
        want = "%d | %d | %d/%d" % (int(-(-p.get_health() // 1)), int(-(-p.get_armor() // 1)), p.get_armor_plates_left(), p.get_armor_plate_count())
        return h.get_vitals_text() == want, want
    ok, want = vitals_match()
    check("Vitals show the player's health, armor and plates", ok, "shown '%s', player '%s'" % (h.get_vitals_text(), want))

    plates0 = p.get_armor_plates_left()
    per_plate = p.get_max_armor() / p.get_armor_plate_count()
    c.hurt(per_plate / 0.7 * 1.2)   # armor takes 70 %: enough to empty more than one plate
    yield from frames(3)
    ok, want = vitals_match()
    check("A lost plate: plate count drops and PLATE LOST shows (GDD §4.3)",
          h.get_plates_shown() < plates0 and h.is_plate_lost_shown() and ok,
          "plates %d -> %d, PLATE LOST %s, text '%s'" % (plates0, h.get_plates_shown(), h.is_plate_lost_shown(), h.get_vitals_text()))
    yield from wait(c, c.data.plate_lost_time + 0.2)
    check("PLATE LOST goes away after PlateLostTime (%.1f s, real time)" % c.data.plate_lost_time,
          not h.is_plate_lost_shown(), "shown %s" % h.is_plate_lost_shown())

    # ---- Low health pulse ----
    check("No low-health warning above %d %%" % int(c.data.low_health_fraction * 100),
          not h.is_low_health_shown(), "health %.0f / %.0f" % (p.get_health(), p.get_max_health()))
    for _ in range(200):   # small steps: get under the line without dying
        if p.get_health() / p.get_max_health() < c.data.low_health_fraction:
            break
        c.hurt(4)
        yield
    yield from frames(3)
    check("Low-health warning below %d %% (GDD §4.3)" % int(c.data.low_health_fraction * 100),
          h.is_low_health_shown() and not p.is_dead(), "health %.0f / %.0f, shown %s" % (p.get_health(), p.get_max_health(), h.is_low_health_shown()))

    # ---- Pickup messages (listen to OnLootCollected) ----
    c.console("aegis.God 1")
    p.heal(p.get_max_health() * 0.5)   # alive and not full, so the Bio-Gel is taken
    L = unreal.AegisLootType
    yield from wait(c, c.data.pickup_message_time + 0.2)
    c.loot.spawn_drops([L.BIO_GEL_SMALL, L.BIO_GEL_SMALL], c.pawn.get_actor_location() + unreal.Vector(40, 0, 0))
    name = str(c.data.get_editor_property("pickup_names")[L.BIO_GEL_SMALL])
    ok = yield from wait_until(c, lambda: (name + " x2") in h.get_pickup_messages(), 2.0)
    check("Two Bio-Gels picked up -> one message '%s x2'" % name, ok, "messages %s" % h.get_pickup_messages())
    yield from wait(c, c.data.pickup_message_time + 0.2)
    check("Pickup messages go away after PickupMessageTime (%.1f s)" % c.data.pickup_message_time,
          len(h.get_pickup_messages()) == 0, "messages %s" % h.get_pickup_messages())

    # ---- Chrono arc ----
    chrono = p.get_chrono()
    for pct in (10.0, 62.0, 100.0):
        chrono.set_energy(pct)
        yield from frames(2)
        check("Chrono arc filled %d %%" % int(pct), abs(h.get_chrono_fill_shown() - pct / 100.0) < 0.01,
              "shown %.2f" % h.get_chrono_fill_shown())

    # ---- Dash notches ----
    move = p.get_aegis_movement()
    yield from wait_until(c, lambda: move.get_dash_charges() == 2, 5.0)
    yield from frames(2)
    before = h.get_dash_notches_shown()
    unreal.InputService.inject_action(I + "IA_Dash", 1.0)
    yield from frames(4)
    check("Dash notches follow the charges (full, then one used)",
          before == 2 and h.get_dash_notches_shown() == move.get_dash_charges() == 1,
          "before %d, after %d (charges %d)" % (before, h.get_dash_notches_shown(), move.get_dash_charges()))

    # ---- Overdrive tint ----
    c.console("aegis.Overdrive 1")
    yield from frames(3)
    on = h.is_overdrive_tint_shown()
    c.console("aegis.Overdrive 0")
    yield from frames(3)
    check("Overdrive red tint only while Overdrive is on (GDD §4.6)", on and not h.is_overdrive_tint_shown(),
          "on %s, after off %s" % (on, h.is_overdrive_tint_shown()))

    # ---- Ammo block still there ----
    check("Ammo block still drawn (weapon | magazine / pool)", " | " in h.get_ammo_text() and " / " in h.get_ammo_text(),
          "'%s'" % h.get_ammo_text())


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.AI.Freeze 0")
        c.console("aegis.God 0")
        c.console("aegis.Overdrive 0")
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
    builtins.aegis_hud_results = RESULTS
    print("hud test started ->", OUT)


run()
