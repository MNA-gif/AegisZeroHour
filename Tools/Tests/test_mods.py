# GDD §4.11 Workbench / §4.12 Mods · PIE test: mod assets, buying with Nano-Alloy / Bio-Polymer, stats on weapons and armor, workbench menu.
# Run: exec(open(r"<project>/Tools/Tests/test_mods.py", encoding="utf-8").read())   Results: Saved/Tests/mods_results.txt

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "mods_results.txt")
RESULTS = []
R = unreal.AegisModBuyResult


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.inv = self.pawn.get_weapon_inventory()
        self.mods = unreal.AegisModSubsystem.get(self.world)
        self.eco = unreal.AegisEconomySubsystem.get(self.world)

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def mod(self, mid): return self.mods.find_mod(mid)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def scenario(c):
    yield
    m = c.mods
    c.inv.give_all_weapons()
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    allm = m.get_all_mods()
    check("Mods: 23 mod assets found", len(allm) == 23, "%d" % len(allm))
    check("Mods: 3 per weapon, 8 armor", len(m.get_mods_for_weapon("Wraith")) == 3 and len(m.get_mods_for_weapon("Breacher")) == 3
          and len(m.get_armor_mods()) == 8, "wraith %d breacher %d armor %d" % (len(m.get_mods_for_weapon("Wraith")), len(m.get_mods_for_weapon("Breacher")), len(m.get_armor_mods())))
    costs = sorted(int(x.get_editor_property("cost")) for x in m.get_armor_mods())
    check("Armor mod prices match GDD (3,3,3,4,4,5,5,5 Bio-Polymer)", costs == [3, 3, 3, 4, 4, 5, 5, 5], "%s" % costs)

    # ---- Buying ----
    m.reset_mods()
    c.eco.reset_economy()
    ap = c.mod("Wraith_ArmorPiercing")
    r0 = m.buy(ap)
    check("Buy: no Nano-Alloy -> not enough resources", r0 == R.NOT_ENOUGH_RESOURCES and not m.is_owned("Wraith_ArmorPiercing"), "%s" % r0)
    c.eco.add_units(5, 0)
    r1 = m.buy(ap)
    left = c.eco.get_units(unreal.AegisResourceType.NANO_ALLOY)
    check("Buy: Armor-Piercing Core costs 3 Nano-Alloy", r1 == R.BOUGHT and m.is_owned("Wraith_ArmorPiercing") and left == 2, "%s units left %d" % (r1, left))
    check("Buy: owning it again is refused, nothing spent", m.buy(ap) == R.ALREADY_OWNED and c.eco.get_units(unreal.AegisResourceType.NANO_ALLOY) == 2, "")
    r2 = m.buy(c.mod("Armor_ChronoII"))
    check("Buy: Chrono Core II needs Chrono Core I first", r2 == R.MISSING_REQUIRED, "%s" % r2)
    c.eco.add_units(0, 8)
    ok1 = m.buy(c.mod("Armor_ChronoI")) == R.BOUGHT
    ok2 = m.buy(c.mod("Armor_ChronoII")) == R.BOUGHT
    bio = c.eco.get_units(unreal.AegisResourceType.BIO_POLYMER)
    check("Buy: Chrono I (3) then II (5) with Bio-Polymer", ok1 and ok2 and bio == 0, "bio left %d" % bio)

    # ---- Weapon stats ----
    w = c.inv.get_weapon_in_slot(0)
    st = w.get_mod_stats()
    check("Weapon: Armor-Piercing Core gives x1.6 vs armor", abs(st.get_editor_property("armored_damage_multiplier") - 1.6) < 0.01, "%.2f" % st.get_editor_property("armored_damage_multiplier"))
    check("Weapon: Armor-Piercing Core goes through 1 enemy", w.get_mod_stats().get_editor_property("pierce_enemies") == 1, "")
    m.grant("Wraith_DoubleMag")
    check("Weapon: Double Magazine = every 2nd reload 0.9 s", w.get_mod_stats().get_editor_property("fast_reload_every") == 2, "")
    m.set_active("Wraith_DoubleMag", False)
    check("Weapon: a switched-off mod does nothing", w.get_mod_stats().get_editor_property("fast_reload_every") == 0, "")
    m.set_active("Wraith_DoubleMag", True)
    b = c.inv.get_weapon_in_slot(1)
    m.grant("Breacher_AutoDrum")
    check("Weapon: Automatic Feed Drum -> magazine 16", b.get_magazine_size() == 16, "%d" % b.get_magazine_size())

    # ---- Armor stats ----
    max0 = c.pawn.get_max_armor()
    m.grant("Armor_PlateI")
    m.grant("Armor_PlateII")
    yield
    check("Armor: Extra Plate I + II = +50 max armor", abs(c.pawn.get_max_armor() - (max0 + 50.0)) < 0.5, "%.0f -> %.0f" % (max0, c.pawn.get_max_armor()))
    move = c.pawn.get_movement_component()
    d0 = move.get_max_dash_charges()
    m.grant("Armor_DashCell")
    check("Armor: Dash Cell = +1 dash charge", move.get_max_dash_charges() == d0 + 1, "%d -> %d" % (d0, move.get_max_dash_charges()))
    a = m.get_armor_stats()
    check("Armor: Chrono I + II = +2 s and +15 % gain", abs(a.get_editor_property("chrono_duration_bonus") - 2.0) < 0.01 and abs(a.get_editor_property("chrono_gain_bonus") - 0.15) < 0.01,
          "%.2f %.2f" % (a.get_editor_property("chrono_duration_bonus"), a.get_editor_property("chrono_gain_bonus")))

    # ---- Workbench menu ----
    bench = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, unreal.AegisWorkbench, V(-2800, 2200, 50), unreal.Rotator(0, 0, 0))
    yield
    rows = bench.get_rows()
    check("Workbench: 6 tabs, Wraith tab lists 3 mods", bench.get_tab_count() == 6 and len(rows) == 3, "tabs %d rows %d" % (bench.get_tab_count(), len(rows)))
    bench.open_menu(c.pawn)
    yield
    check("Workbench: menu open pauses the game", bench.is_menu_open() and unreal.GameplayStatics.is_game_paused(c.world), "open %s paused %s" % (bench.is_menu_open(), unreal.GameplayStatics.is_game_paused(c.world)))
    cards = unreal.load_asset("/Game/Aegis/UI/DA_HUD").get_editor_property("workbench_cards")
    ids = [str(bench.get_tab_id(i)) for i in range(bench.get_tab_count())]
    no_art = [i for i in ids if i not in [str(k) for k in cards.keys()] or not cards[i].get_editor_property("art")]
    models = {i: unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_" + i).get_editor_property("view_mesh").get_name() for i in ids if i != "Armor"}
    check("Workbench: every tab has its picture, every weapon its own model", not no_art and len(set(models.values())) == len(models), "no art %s, models %s" % (no_art, models))
    check("Workbench: only found weapons have a slot number", [bench.get_tab_slot(i) > 0 for i in range(6)].count(True) == c.inv.get_weapon_count() and bench.get_tab_slot(ids.index("Wraith")) == 1,
          "slots %s, weapons %d" % ([bench.get_tab_slot(i) for i in range(6)], c.inv.get_weapon_count()))
    bench.move_tab(1)
    check("Workbench: next tab is Breacher", str(bench.get_tab_name(bench.get_tab())) == "BREACHER", "%s" % bench.get_tab_name(bench.get_tab()))
    m.reset_mods()
    c.eco.reset_economy()
    c.eco.add_units(2, 0)
    bench.move_selection(0)
    res = bench.confirm()
    check("Workbench: Enter buys the selected Dragon's Breath (2 Nano-Alloy)", res == R.BOUGHT and m.is_owned("Breacher_DragonsBreath"), "%s" % res)
    bench.close_menu()
    yield
    check("Workbench: closing resumes the game", not unreal.GameplayStatics.is_game_paused(c.world), "paused %s" % unreal.GameplayStatics.is_game_paused(c.world))

    # ---- Dragon's Breath burns ----
    enemy = None
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        if not e.is_dead():
            enemy = e
            break
    if enemy:
        c.console("aegis.AI.Freeze 0")
        enemy.set_actor_location(V(-2200, 2500, 92), False, True)
        yield
        h0 = enemy.get_health() + enemy.get_armor()
        enemy.apply_burn(20.0, 2.0, c.pawn)
        yield from wait(c, 1.0)
        check("Dragon's Breath: the target burns and loses health", enemy.is_burning() and enemy.get_health() + enemy.get_armor() < h0 - 8.0, "burning %s hp+armor %.1f -> %.1f" % (enemy.is_burning(), h0, enemy.get_health() + enemy.get_armor()))
    m.reset_mods()
    c.eco.reset_economy()
    c.console("aegis.AI.Freeze 0")


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.AI.Freeze 0")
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
    builtins.aegis_mods_results = RESULTS
    print("mods test started ->", OUT)


run()
