# GDD §4.14 style + §4.15 difficulty/save · PIE test on L_Test_Movement.
# Run: exec(open(r"<project>/Tools/Tests/test_phaseb.py", encoding="utf-8").read())   Results: Saved/Tests/phaseb_results.txt

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "phaseb_results.txt")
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
    c.console("aegis.AI.Freeze 1")
    enemies = list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase))
    for e in enemies:
        e.set_actor_location(V(-2800, -2500, 92), False, True)
    yield
    style = unreal.AegisStyleSubsystem.get(c.world)
    check("Style subsystem exists", style is not None, str(style))
    style.reset_chapter()
    check("Starts at D, 0 points", style.get_rank() == unreal.AegisStyleRank.D and style.get_score() == 0, "%s %.0f" % (style.get_rank(), style.get_score()))
    # variety: the same action pays less
    a = style.note_action(unreal.AegisStyleAction.KILL, "Wraith", 100.0)
    b = style.note_action(unreal.AegisStyleAction.KILL, "Wraith", 100.0)
    d = style.note_action(unreal.AegisStyleAction.KILL, "Breacher", 100.0)
    check("Variety: fresh 125 > repeat 80 ; new action 125", abs(a - 125) < 1 and abs(b - 80) < 1 and abs(d - 125) < 1, "%.0f %.0f %.0f" % (a, b, d))
    for i in range(12):
        style.note_action(unreal.AegisStyleAction.KILL, "K%d" % i, 100.0)
    check("Score climbs through ranks", style.get_rank().value >= 3, "%s %.0f" % (style.get_rank(), style.get_score()))
    s0 = style.get_score()
    style.note_damage_taken(50.0)
    check("Damage taken lowers the score", style.get_score() < s0 - 150, "%.0f -> %.0f" % (s0, style.get_score()))
    s1 = style.get_score()
    yield from wait(c, 5.0)
    check("Score decays when idle", style.get_score() < s1 - 50, "%.0f -> %.0f" % (s1, style.get_score()))
    # real kill reaches the style
    style.reset_chapter()
    e = enemies[0]
    e.set_actor_location(V(-2500, 2500, 92), False, True)
    yield
    k0 = style.build_report().kills
    unreal.AegisDamageLibrary.apply_damage(c.pawn, e, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.5)
    rep = style.build_report()
    check("A kill is counted and scored", rep.kills == k0 + 1 and style.get_score() > 0, "kills %d score %.0f" % (rep.kills, style.get_score()))
    check("Report has grade and ghost medal (no alarm)", rep.grade != "" and rep.ghost_medal, "grade %s ghost %s alarms %d" % (rep.grade, rep.ghost_medal, rep.alarms))

    # ---- difficulty ----
    diff = unreal.AegisDifficultySubsystem.get(c.world)
    check("Default difficulty is Operator", diff.get_difficulty_index() == 1, str(diff.get_difficulty_index()))
    c.console("aegis.God 0")
    mults = []
    for idx in (0, 1, 2, 3):
        if idx == 3:
            diff.set_game_finished(True)
        ok = diff.set_difficulty(idx)
        data = diff.get_data()
        mults.append((ok, round(data.get_editor_property("damage_taken_multiplier"), 2), round(data.get_editor_property("telegraph_seconds"), 2)))
    check("Four difficulties load: x0.5/1/1.5/2, telegraph 1.6/1.2/1.0/0.8",
          mults == [(True, 0.5, 1.6), (True, 1.0, 1.2), (True, 1.5, 1.0), (True, 2.0, 0.8)], str(mults))
    # damage taken
    diff.set_difficulty(1)
    hp = c.pawn.get_health() + c.pawn.get_armor()
    unreal.AegisDamageLibrary.apply_damage(e, c.pawn, 10.0, unreal.GameplayTag(), None)
    yield
    lost1 = hp - (c.pawn.get_health() + c.pawn.get_armor())
    c.pawn.heal(1000.0)
    diff.set_difficulty(3)
    hp = c.pawn.get_health() + c.pawn.get_armor()
    unreal.AegisDamageLibrary.apply_damage(e, c.pawn, 10.0, unreal.GameplayTag(), None)
    yield
    lost2 = hp - (c.pawn.get_health() + c.pawn.get_armor())
    check("Zero Hour deals double damage to the player", lost1 > 0 and abs(lost2 - 2 * lost1) < 0.6, "%.1f vs %.1f" % (lost1, lost2))
    diff.set_difficulty(1)

    # ---- save / checkpoint ----
    save = unreal.AegisSaveSubsystem.get(c.world)
    save.new_game()
    mods = unreal.AegisModSubsystem.get(c.world)
    eco = unreal.AegisEconomySubsystem.get(c.world)
    eco.add_units(5, 7)
    mods.grant("WraithSuppressor") if hasattr(mods, "grant") else None
    save.activate_checkpoint("Test_CP1", unreal.Transform(V(-2800, 2500, 100)), True, c.pawn)
    check("Checkpoint remembered", save.get_checkpoint_id() == "Test_CP1" and save.has_checkpoint(), str(save.get_checkpoint_id()))
    check("Checkpoint wrote the auto slot", save.get_slot_info(3).exists, "")
    eco.add_units(20, 20)
    c.pawn.set_actor_location(V(-1000, 0, 100), False, True)
    save.auto_respawn_delay = 0.0
    unreal.AegisDamageLibrary.apply_damage(e, c.pawn, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.3)
    check("Player died", c.pawn.is_dead(), "")
    save.respawn_at_checkpoint(c.pawn)
    yield from wait(c, 0.3)
    loc = c.pawn.get_actor_location()
    check("Respawn at the checkpoint with full health", abs(loc.x + 2800) < 150 and c.pawn.get_health() > 50, "%s hp %.0f" % (loc, c.pawn.get_health()))
    check("Respawn restores the resources of the checkpoint", eco.get_units(unreal.AegisResourceType.NANO_ALLOY) == 5, str(eco.get_units(unreal.AegisResourceType.NANO_ALLOY)))
    # manual slot round trip
    eco.add_units(3, 0)
    check("Manual save works", save.save_to_slot(0, c.pawn), "")
    eco.reset_economy()
    check("Load restores resources", save.load_from_slot(0, c.pawn) and eco.get_units(unreal.AegisResourceType.NANO_ALLOY) == 8, str(eco.get_units(unreal.AegisResourceType.NANO_ALLOY)))
    save.delete_slot(0); save.delete_slot(3)
    check("Slots deleted", not save.get_slot_info(0).exists, "")
    # Zero Hour only chapter start checkpoints
    diff.set_difficulty(3)
    check("Zero Hour: only chapter start checkpoints", save.is_checkpoint_allowed(True) and not save.is_checkpoint_allowed(False), "")
    diff.set_difficulty(1)
    # ---- accessibility (GDD 13) ----
    acc = unreal.AegisAccessibilityLibrary
    st = unreal.AegisAccessibilitySettings.get_default_object() if hasattr(unreal.AegisAccessibilitySettings, "get_default_object") else None
    check("Accessibility settings exist", st is not None, str(st))
    if st is not None:
        st.set_editor_property("game_speed", 0.6)
        check("Game speed 60 % allowed on Operator", abs(acc.get_effective_game_speed(c.world) - 0.6) < 0.01, str(acc.get_effective_game_speed(c.world)))
        diff.set_difficulty(2)
        check("Game speed locked on Valkyrie", acc.get_effective_game_speed(c.world) == 1.0, str(acc.get_effective_game_speed(c.world)))
        diff.set_difficulty(1)
        st.set_editor_property("game_speed", 1.0)
        pre = c.pawn.get_editor_property("camera_shake") if False else None
        st.set_editor_property("camera_shake_scale", 0.0)
        check("Shake scale option stored", st.get_editor_property("camera_shake_scale") == 0.0, "")
        st.set_editor_property("camera_shake_scale", 1.0)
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
    builtins.aegis_phaseb_results = RESULTS
    print("phaseb test started ->", OUT)


run()
