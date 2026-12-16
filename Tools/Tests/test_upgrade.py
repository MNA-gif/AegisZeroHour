# Feel pass (Not in GDD; Nebil 12.12.2026) · PIE test on L_Test_Movement: armored soldiers shed plates and chips as the armor drops,
# slide sparks, weapon power level (sounds, strips, banner) and the workbench stat preview.
# Run: exec(open(r"<project>/Tools/Tests/test_upgrade.py", encoding="utf-8").read())   Results: Saved/Tests/upgrade_results.txt

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "upgrade_results.txt")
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
        self.inv = self.pawn.get_weapon_inventory()
        self.cmc = self.pawn.get_movement_component()
        self.mods = unreal.AegisModSubsystem.get(self.world)
        self.eco = unreal.AegisEconomySubsystem.get(self.world)

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def cam(self): return self.pc.player_camera_manager.get_camera_location()

    def aim_at(self, point):
        self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(self.cam(), point))


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def tap_fire(c):
    IS.inject_action(I + "IA_Fire", 1.0)
    yield
    yield
    yield


def equip(c, wid):
    for i in range(c.inv.get_weapon_count()):
        w = c.inv.get_weapon_in_slot(i)
        if w and w.get_weapon_data().get_editor_property("weapon_id") == wid:
            c.inv.equip_slot(i)
            return w
    return None


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        e.set_actor_location(V(-2800, -2500, 92), False, True)
    c.inv.give_all_weapons()
    c.mods.reset_mods()
    c.eco.reset_economy()
    yield
    hud = c.pc.get_hud()

    # ---- Armored soldier: plates follow the armor bar ----
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    rcls = unreal.load_asset("/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher").generated_class()
    r = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, rcls, V(-2300, 2500, 92), unreal.Rotator(0, 0, 180))
    yield from wait(c, 0.3)
    check("Armored Rusher wears 4 plates", r.get_plate_count() == 4 and r.get_plates_left() == 4 and r.get_armor() > 0,
          "plates %d/%d armor %.0f" % (r.get_plates_left(), r.get_plate_count(), r.get_armor()))
    a0 = r.get_armor()
    mapping_ok = True; seen = []; steps = 0
    while r.get_armor() > 0.01 and steps < 80:
        unreal.AegisDamageLibrary.apply_damage(c.pawn, r, 2.0, unreal.GameplayTag(), None)
        yield
        steps += 1
        lost = 1.0 - r.get_armor() / a0
        want = 4 if r.get_armor() <= 0.01 else int(lost * 4 + 0.001)
        if r.get_plates_left() != 4 - want: mapping_ok = False
        if not seen or seen[-1] != r.get_plates_left(): seen.append(r.get_plates_left())
    yield from wait(c, 0.1)
    check("Armor hits throw chips off the armor", r.get_armor_chips_spawned() > 0, "chips %d" % r.get_armor_chips_spawned())
    check("A plate falls off for every quarter of armor lost; none left at 0 armor", mapping_ok and seen == [4, 3, 2, 1, 0],
          "plates over time %s, armor %.1f" % (seen, r.get_armor()))
    check("Armored soldiers get no weak point (only the Tank-like plated heavies do)", r.get_weak_points_open() == 0, "weak %d" % r.get_weak_points_open())
    # ---- Glory kill: flickering diamond + prompt (GDD 4.8) ----
    c.pawn.set_actor_location(V(-2500, 2500, 100), False, True)
    r.set_actor_location(V(-2300, 2500, 92), False, True)
    c.aim_at(r.get_actor_location())
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r, r.get_health() - r.get_max_health() * 0.15, unreal.GameplayTag(), None)
    yield
    yield
    check("Glory stagger shows the flickering diamond and the [F] prompt in reach", r.is_glory_staggered() and hud.get_last_glory_icon_count() >= 1
          and "Glory" in hud.get_prompt_text(), "staggered %s icons %d prompt '%s'" % (r.is_glory_staggered(), hud.get_last_glory_icon_count(), hud.get_prompt_text()))
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    yield
    yield
    check("Out of reach: icon stays, prompt goes", hud.get_last_glory_icon_count() >= 1 and "Glory" not in hud.get_prompt_text(),
          "icons %d prompt '%s'" % (hud.get_last_glory_icon_count(), hud.get_prompt_text()))
    r.set_actor_location(V(-2800, -2600, 92), False, True)

    # ---- Slide sparks ----
    c.pawn.set_actor_location(V(-2800, 2000, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    c.cmc.stop_movement_immediately()
    yield from wait(c, 0.2)
    s0 = c.pawn.get_slide_sparks_spawned()
    t0 = c.now()
    while c.now() - t0 < 0.6:
        IS.inject_action(I + "IA_Move", 0.0, 1.0, 0.0); yield
    t0 = c.now(); slid = False
    while c.now() - t0 < 0.6:
        IS.inject_action(I + "IA_Move", 0.0, 1.0, 0.0); IS.inject_action(I + "IA_Slide", 1.0)
        slid = slid or c.cmc.is_sliding()
        yield
    sparks = c.pawn.get_slide_sparks_spawned() - s0
    check("Slide: sparks from the floor all through the slide", slid and sparks >= 4, "slid %s sparks %d" % (slid, sparks))
    yield from wait(c, 0.3)

    # ---- Weapon power level ----
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    w = equip(c, "Wraith")
    yield from wait(c, 0.8)
    c.pc.set_control_rotation(unreal.Rotator(0, 30, 0))
    check("Wraith: power 0, no strips before upgrades", w.get_power_level() == 0 and w.get_power_strip_count() == 0, "power %d strips %d" % (w.get_power_level(), w.get_power_strip_count()))
    snd0 = w.get_shot_sounds_played()
    shots0 = w.get_shots_fired()
    pre = "mag %d reloading %s current %s" % (w.get_ammo_in_magazine(), w.is_reloading(), c.inv.get_current_weapon() == w)
    yield from tap_fire(c)
    yield from wait(c, 0.3)
    p0 = w.get_last_shot_pitch()
    check("Every shot plays a fire sound", w.get_shot_sounds_played() > snd0, "sounds %d -> %d, shots %d -> %d, before: %s" % (
        snd0, w.get_shot_sounds_played(), shots0, w.get_shots_fired(), pre))

    # ---- Workbench: stat preview, install, banner ----
    bench = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, unreal.AegisWorkbench, V(-2800, 2200, 50), unreal.Rotator(0, 0, 0))
    equip(c, "Breacher")
    yield from wait(c, 0.8)
    c.eco.add_units(9, 0)
    bench.open_menu(c.pawn)
    yield
    for _ in range(bench.get_tab_count()):
        if str(bench.get_tab_name(bench.get_tab())).startswith("VX-9"): break
        bench.move_tab(1)
    yield
    yield
    no_change = []
    start_tab = bench.get_tab()
    for t in range(bench.get_tab_count()):
        for i in range(len(bench.get_rows())):
            ls = bench.get_stat_preview()
            if not any(abs(l.current - l.preview) > 0.001 for l in ls):
                no_change.append(str(bench.get_rows()[bench.get_selection()].mod_id))
            bench.move_selection(1)
        bench.move_tab(1)
    while bench.get_tab() != start_tab: bench.move_tab(1)
    yield
    yield
    lines = bench.get_stat_preview()
    check("Workbench: stat bars for every tab, every mod shows what it changes", len(lines) >= 6 and not no_change,
          "%d lines, mods without a visible change %s" % (len(lines), no_change))
    check("Workbench HUD draws the stat panel", hud.get_last_stat_line_count() == len(lines), "hud %d" % hud.get_last_stat_line_count())
    bought = 0
    for i in range(3):
        rows = bench.get_rows()
        bench.move_selection(0)
        if not rows[bench.get_selection()].owned:
            if bench.confirm() == unreal.AegisModBuyResult.BOUGHT: bought += 1
        bench.move_selection(1)
        yield
    check("Workbench: the three Wraith mods installed", bought == 3 and bench.get_tab_power_level() == 3, "bought %d power %d" % (bought, bench.get_tab_power_level()))
    bench.close_menu()
    yield
    yield
    check("Closing the bench brings the upgraded weapon to hand", c.inv.get_current_weapon() == w or c.inv.is_switching(), "current %s" % c.inv.get_current_weapon())
    check("Upgrade banner after the bench", "POWER III" in hud.get_last_banner_text(), hud.get_last_banner_text())
    yield from wait(c, 0.8)
    check("Power level 3 shows 3 glowing strips on the weapon", w.get_power_level() == 3 and w.get_power_strip_count() == 3, "power %d strips %d" % (w.get_power_level(), w.get_power_strip_count()))
    if w.get_ammo_in_magazine() == 0: w.set_ammo_in_magazine(10)
    yield from tap_fire(c)
    yield from wait(c, 0.3)
    p3 = w.get_last_shot_pitch()
    check("Upgraded shot is deeper (heavier) than the base shot", p3 < p0 - 0.08, "pitch %.2f -> %.2f" % (p0, p3))
    c.mods.reset_mods()
    c.eco.reset_economy()
    yield from wait(c, 0.1)
    check("Strips go when the mods are gone", w.get_power_strip_count() == 0, "strips %d" % w.get_power_strip_count())
    bench.set_actor_location(V(-2800, -2600, 50), False, True)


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
    builtins.aegis_upgrade_results = RESULTS
    print("upgrade test started ->", OUT)


run()
