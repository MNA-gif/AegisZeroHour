# GDD §7.1 / review 14.12.2026 · PIE test on L_Ch1_RustyRain for the 17.12.2026 fixes (Tools/Env/place_ch1_story.py):
# story lines, the Breacher after Malik, the helipad scene (helicopter, Emre, Vural's message), death before the first checkpoint (respawn at the chapter start), the death
# screen state (no input while dead), KillZ, and the chapter carry-over into L_Ch2 (weapons go with the player, the
# Chapter 1 checkpoint does not).
# How to run: suite "ch1story" in Tools/Tests/run_suites.py. Results: Saved/Tests/ch1story_results.txt

import unreal, builtins, os, re, time

V = unreal.Vector
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "ch1story_results.txt")
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def heard(c, sound):
    """Volume of a sound that plays now, from the audio engine (the component does not know its fade). Coroutine."""
    log = os.path.join(PROJECT, "Saved", "Logs", "AegisZeroHour.log")
    start = os.path.getsize(log)
    c.console("au.DumpActiveSounds")
    yield from wait(c, 1.0)
    with open(log, encoding="utf-8", errors="ignore") as f:
        f.seek(start)
        found = re.findall(sound + r" \(.*\) - ([\d.]+)\s", f.read())
    return float(found[-1]) if found else -1.0


class Ctx:
    def refresh(self):
        w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.world = w
        self.pc = unreal.GameplayStatics.get_player_controller(w, 0)
        self.pawn = self.pc.get_controlled_pawn() if self.pc else None
        self.labels = {a.get_actor_label(): a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)}

    def __init__(self):
        self.refresh()

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def of(self, cls): return list(unreal.GameplayStatics.get_all_actors_of_class(self.world, cls))
    def weapons(self): return [str(n) for n in self.pawn.get_weapon_inventory().get_weapon_ids()]

    def place(self, x, y, z, yaw=0.0):
        self.pawn.set_actor_location(V(x, y, z + 100), False, True)
        self.pc.set_control_rotation(unreal.Rotator(0, 0, yaw))


def wait(c, seconds, each=None):
    t0 = c.now()
    while c.now() - t0 < seconds:
        if each: each()
        yield


def until(c, fn, timeout):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        yield


def save(c):
    return unreal.AegisSaveSubsystem.get(c.world)


def scenario(c):
    yield from wait(c, 1.0)
    brief = c.labels.get("Ch1_Story_Briefing")
    check("Opening briefing (VALKYRIE, Vural, Kaelen) plays at the chapter start", brief is not None and brief.has_started(),
          "started %s" % (brief and brief.has_started()))
    # Death before the first checkpoint: respawn at the chapter start, input off while dead.
    c.console("aegis.God 0")
    s = save(c)
    start = c.pawn.get_actor_location()
    has_cp = s.has_checkpoint()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, c.pawn, 1.0e6, unreal.GameplayTag(), None)
    t1 = time.time()          # real time: the world all but stops with the last hit (GDD 21.1), the game clock would outlast the death screen
    while time.time() - t1 < 0.3: yield
    dead = c.pawn.is_dead()
    p0 = c.pawn.get_actor_location()
    t1 = time.time()          # real time: the game is paused behind the death screen
    while time.time() - t1 < 1.2:
        unreal.InputService.inject_action("/Game/Aegis/Core/Input/IA_Move", 0.0, 1.0, 0.0); yield
    no_input = (c.pawn.get_actor_location() - p0).length() < 20
    yield from until(c, lambda: not c.pawn.is_dead(), 6.0)
    back = not c.pawn.is_dead() and (c.pawn.get_actor_location() - start).length() < 400 
    check("Death before the first checkpoint respawns at the chapter start after 3 s (review #1), no input while dead (review #4)",
          not has_cp and dead and no_input and back, "checkpoint before %s, dead %s, input off %s, back at start %s"
          % (has_cp, dead, no_input, back))
    # KillZ: out to sea beyond the sea bed.
    c.place(26000, 6000, -1500)
    yield from until(c, lambda: c.pawn.is_dead(), 4.0)
    died = c.pawn.is_dead()
    yield from until(c, lambda: not c.pawn.is_dead(), 6.0)
    check("Walking off the sea bed: KillZ -2500 kills and respawns (review #2, no endless fall)",
          died and not c.pawn.is_dead() and c.pawn.get_actor_location().z > -400, "died %s, now %s" % (died, c.pawn.get_actor_location()))
    c.console("aegis.God 1")
    # The empty cell.
    cell = c.labels.get("Ch1_Story_EmptyCell")
    c.place(14700, -1300, 0)
    yield from until(c, lambda: cell.has_started(), 2.0)
    check("The empty cell plays 'Geç kaldık' and Vural's order", cell.has_started(), "started %s" % cell.has_started())
    # Malik down -> Breacher on the jetty, then his last words + Emre.
    malik = c.labels["F1_Pier_Boss_Malik"]
    pick = c.labels["Ch1_Weapon_Breacher_FromMalik"]
    hidden = not pick.is_available()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, malik, 1.0e6, unreal.GameplayTag(), None)
    yield from until(c, lambda: malik.is_dead(), 5.0)
    yield from until(c, lambda: pick.is_available(), 3.0)
    shown = pick.is_available()
    c.place(23300, -1100, 0)                  # walking up the jetty passes the trigger first
    yield from until(c, lambda: c.labels["Ch1_Story_AfterMalik"].has_started(), 3.0)
    pl = pick.get_actor_location()
    c.place(pl.x, pl.y, 0)
    yield from until(c, lambda: "Breacher" in c.weapons(), 3.0)
    after = c.labels["Ch1_Story_AfterMalik"]
    yield from until(c, lambda: after.has_started(), 3.0)
    check("GDD §7.1 loot: the Breacher appears on the jetty only after Malik is down and is taken by walking in",
          hidden and shown and "Breacher" in c.weapons(), "hidden before %s, shown %s, weapons %s" % (hidden, shown, c.weapons()))
    check("After Malik: the suppressor failure plays (his last words: suite bossdeath)", after.has_started(), "started %s" % after.has_started())
    # Carry-over into Chapter 2: an extra weapon must survive the map change.
    c.pawn.get_weapon_inventory().add_weapon_by_id("Vektor")
    cp1 = str(save(c).get_checkpoint_id())
    ui = unreal.AegisInGameUISubsystem.get(c.world)
    ex = c.of(unreal.AegisChapterExit)[0]
    # GDD §7.1 "Bölüm geçiş ara sahnesi" (Nebil 22.12.2026): the helicopter lands with Emre in it; walking up to it starts the
    # ride, the lines are said on board, cut to Vural's message, then the scene itself opens the report.
    scene = c.labels["Ch1_Story_HelipadScene"]
    P = unreal.AegisHelipadPhase
    yield from until(c, lambda: scene.get_phase() != P.WAITING, 3.0)
    started = scene.get_phase() != P.WAITING
    # The chapter exit is locked while the scene runs: standing on the pad does not end the chapter.
    c.place(25600, -1300, 20)
    yield from wait(c, 0.8)
    locked = ex.get_editor_property("locked") and not ex.has_fired() and not ui.is_report_open()
    pl = pick.get_actor_location()
    c.place(pl.x, pl.y, 0)                    # back on the jetty, looking at the pad
    top = [0.0]
    yield from until(c, lambda: top.__setitem__(0, max(top[0], scene.get_height_above_pad())) or scene.get_phase() == P.BOARDING, 15.0)
    landed = scene.get_phase() == P.BOARDING and scene.get_height_above_pad() < 1.0
    check("Helipad scene: after Malik the evac helicopter flies in from high over the sea and lands on the pad",
          started and landed and top[0] > 1500, "started %s, highest %.0f cm, landed %s (%.0f cm)" % (started, top[0], landed, scene.get_height_above_pad()))
    emre, heli = scene.emre, scene.get_actor_location()
    yield from wait(c, 2.0)                   # far away: nothing happens
    d = (emre.get_world_location() - heli).length()
    check("Emre stays seated in the helicopter; no cutscene while the player is far; the chapter exit stays locked",
          emre.is_visible() and d < 300 and scene.get_phase() == P.BOARDING and not scene.is_riding() and locked,
          "visible %s, %.0f cm from the helicopter, phase %s, riding %s, exit locked %s" % (emre.is_visible(), d, scene.get_phase(), scene.is_riding(), locked))
    pad_vol = yield from heard(c, "SFX_Helicopter_Rotor_Loop")
    c.place(25330, -1000, 0)
    yield from until(c, lambda: scene.is_riding(), 3.0)
    view = unreal.GameplayStatics.get_player_controller(c.world, 0).get_view_target()
    riding, before = scene.is_riding(), scene.get_lines_said()
    yield from until(c, lambda: scene.get_lines_said() >= 1, 12.0)
    yield from wait(c, 0.5)
    flight = (emre.get_world_location() - heli).length()
    ride_vol = yield from heard(c, "SFX_Helicopter_Rotor_Loop")
    check("Walking up to the helicopter starts the cutscene; Emre talks in flight, over a softer rotor",
          riding and view == scene and before == 0 and scene.get_phase() == P.LINES and flight > 3000 and 0.0 < ride_vol < 0.5 * pad_vol,
          "riding %s, view %s, lines at boarding %d, phase %s, %.0f m from the pad, rotor volume %.2f -> %.2f" % (riding, view.get_name() if view else None, before, scene.get_phase(), flight / 100, pad_vol, ride_vol))
    yield from until(c, lambda: scene.get_phase() == P.CUT, 40.0)   # the lines wait for their voice recordings
    cut = scene.get_phase() == P.CUT and scene.get_lines_said() == 2 and not ui.is_report_open()
    yield from until(c, lambda: scene.get_cut_typed()[0], 3.0)
    key_vol = yield from heard(c, r"SFX_Msg_Key_\d+")
    yield from until(c, lambda: scene.get_cut_typed()[1], 4.0)
    yield from wait(c, 0.1)
    sent_vol = yield from heard(c, "SFX_Msg_Sent")
    check("The message is typed with key sounds and confirmed with a sound when it is sent", key_vol > 0 and sent_vol > 0,
          "key volume %.2f, sent volume %.2f" % (key_vol, sent_vol))
    yield from until(c, lambda: scene.get_phase() == P.DONE, 9.0)
    yield from (None for _ in range(10))      # frames: the report pauses game time
    check("After Emre and Vural in flight: cut to Vural's message, then the scene opens the chapter report",
          cut and scene.get_phase() == P.DONE and ui.is_report_open(), "cut %s (lines %d), phase %s, report %s"
          % (cut, scene.get_lines_said(), scene.get_phase(), ui.is_report_open()))
    nxt = "L_Ch2_WhiteSilence"
    for _ in range(60):
        for _f in range(15):                  # frames: the report pauses game time
            yield
        try:
            if not ui.is_report_open():
                break
            ui.report_advance()
        except Exception:
            break                             # Continue opened the next map: this world (and its subsystem) is gone
    for _ in range(600):      # frames; the world changes under us
        yield
        try:
            w = unreal.EditorLevelLibrary.get_pie_worlds(False)
            if w and "L_Ch2" in w[0].get_name():
                break
        except Exception:
            pass
    yield from (None for _ in range(120))
    c.refresh()
    yield from wait(c, 1.0)
    in2 = "L_Ch2" in c.world.get_name()
    w = c.weapons() if c.pawn else []
    cp2 = str(save(c).get_checkpoint_id())
    check("Chapter exit -> %s: weapons carry over (Vektor, Breacher) and the Chapter 1 checkpoint is dropped" % nxt.split("/")[-1],
          in2 and "Vektor" in w and "Breacher" in w and not cp2.startswith("Ch1"),
          "map %s, weapons %s, checkpoint ch1 %s -> %s" % (c.world.get_name(), w, cp1, cp2))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        try:
            c.console("aegis.God 0")
        except Exception:
            pass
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
    builtins.aegis_ch1story_results = RESULTS
    print("ch1story test started ->", OUT)


run()
