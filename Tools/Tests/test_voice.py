# GDD §4.3 VALKYRIE lines + §13 subtitle options, SFX captions, role icons · PIE test on L_Test_Movement.
# Run via run_suites ("voice"). Results: Saved/Tests/voice_results.txt
import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "voice_results.txt")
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
        self.sub = unreal.AegisSubtitleSubsystem.get(self.world)
        self.hud = self.pc.get_hud()
        self.spawned = []

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def said(self, key): return self.sub.get_said_count(key)

    def spawn(self, path, x, y, yaw=0):
        a = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, unreal.load_asset(path).generated_class(), V(x, y, 92), unreal.Rotator(0, 0, yaw))
        self.spawned.append(a)
        return a

    def park(self, a):
        a.set_actor_location(V(-2800, -2500, 92), False, True)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


S = unreal.get_default_object(unreal.AegisAccessibilitySettings)
SAVED = {}


def setopt(k, v):
    if k not in SAVED: SAVED[k] = S.get_editor_property(k)
    S.set_editor_property(k, v)


def scenario(c):
    yield
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        c.park(e)
    for dm in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisTrainingDummy):
        dm.set_actor_location(V(-1000, -3500, 92), False, True)
    for em0 in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisCompanion):
        em0.set_actor_location(V(-2800, -2600, 100), False, True)
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    c.console("aegis.God 0")
    yield from wait(c, 0.5)

    # ---- armor plate lines, 30 s rule ----
    c.pawn.heal(1000.0); c.pawn.add_armor(1000.0)
    yield
    def hit_until_plate_lost():
        p0 = c.pawn.get_armor_plates_left()
        for _ in range(60):
            unreal.AegisDamageLibrary.apply_damage(None, c.pawn, 5.0, unreal.GameplayTag(), None)
            yield from wait(c, 0.05)
            if c.pawn.get_armor_plates_left() < p0: break
    yield from hit_until_plate_lost()
    yield from wait(c, 0.1)
    n1 = c.said("ArmorPlateLost")
    yield from hit_until_plate_lost()
    yield from wait(c, 0.1)
    n2 = c.said("ArmorPlateLost")
    check("VALKYRIE: plate lost line, not again within 30 s", n1 == 1 and n2 == 1, "after 1st %d after 2nd %d plates %d" % (n1, n2, c.pawn.get_armor_plates_left()))
    for _ in range(10):
        if c.pawn.get_armor_plates_left() == 0: break
        yield from hit_until_plate_lost()
    yield from wait(c, 0.1)
    check("VALKYRIE: armor depleted line when the last plate goes", c.said("ArmorDepleted") == 1 and c.pawn.get_armor_plates_left() == 0, "said %d plates %d" % (c.said("ArmorDepleted"), c.pawn.get_armor_plates_left()))
    unreal.AegisDamageLibrary.apply_damage(None, c.pawn, c.pawn.get_health() - c.pawn.get_max_health() * 0.15, unreal.GameplayTag(), None)
    yield from wait(c, 0.2)
    check("VALKYRIE: vitals critical under 25 % health", c.said("VitalsCritical") == 1, "health %.0f / %.0f" % (c.pawn.get_health(), c.pawn.get_max_health()))
    lines = [str(l.text) for l in c.sub.get_history() if str(l.speaker) == "Valkyrie"]
    check("Lines are the Turkish DA texts", any("kritik" in t for t in lines), str(lines))
    check("VALKYRIE lines play their recorded voice (DA_VoiceTable)", c.sub.get_voice_play_count() >= 3, "voices started %d" % c.sub.get_voice_play_count())
    vt = unreal.load_asset("/Game/Aegis/Audio/VO/DA_VoiceTable")
    short = [k for k in vt.get_editor_property("lines").keys() if c.sub.get_voice_duration(unreal.Text(k)) < 1.0]
    check("Every voiced line has a recording longer than 1 s", len(vt.get_editor_property("lines")) >= 75 and not short, "lines %d short %s" % (len(vt.get_editor_property("lines")), short))
    c.pawn.heal(1000.0); c.pawn.add_armor(1000.0)
    c.console("aegis.God 1")

    # ---- chrono full ----
    ch = c.pawn.get_editor_property("chrono") if False else c.pawn.get_component_by_class(unreal.AegisChronoComponent)
    ch.set_energy(50.0)
    ch.gain_energy(80.0)
    yield
    check("VALKYRIE: Chrono full line when the bar fills", c.said("ChronoFull") == 1, "energy %.0f said %d" % (ch.get_energy(), c.said("ChronoFull")))

    # ---- bond detected ----
    sup = c.spawn("/Game/Aegis/Characters/Enemies/Support/BP_Enemy_Support", -2000, 2700)
    r1 = c.spawn("/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher", -2000, 2400)
    c.console("aegis.AI.Freeze 1")
    sup.alert(c.pawn); r1.alert(c.pawn)
    for _ in range(30):
        yield from wait(c, 0.1)
        if c.said("BondDetected"): break
    check("VALKYRIE: energy bond detected when a Support bonds near the player", c.said("BondDetected") == 1, "bonded %s" % r1.is_bonded())

    # ---- suppressor failure ----
    c.pawn.break_temporary_suppressor()
    yield
    inv = c.pawn.get_weapon_inventory()
    has = any(inv.get_weapon_in_slot(i).has_removable_suppressor() for i in range(inv.get_weapon_count()) if inv.get_weapon_in_slot(i))
    check("Ch1 end: temporary suppressor falls off with its line", (not has) and c.said("SuppressorFailed") == 1, "has %s" % has)

    # ---- SFX captions with direction ----
    setopt("sfx_captions", True)
    setopt("subtitle_speaker_names", False)
    setopt("role_icons", True)
    r1.get_detection().force_alarm_state(unreal.AegisAlarmState.HIDDEN)
    yield
    r1.set_actor_location(V(-2800, 3300, 92), False, True)     # to the left of the player looking +X (y up = left in UE screen? checked below)
    yield
    r1.get_detection().force_alarm_state(unreal.AegisAlarmState.COMBAT)
    yield from wait(c, 0.3)
    print("alarm said", [k for k in ("Alarm_" + r1.get_name(),)], c.said("Alarm_" + r1.get_name()), r1.get_detection().get_alarm_state())
    texts = list(c.hud.get_last_subtitle_texts())
    sfx = [t for t in texts if "[" in t]
    check("SFX caption for the alarm shout, with a direction arrow", len(sfx) >= 1 and sfx[-1][0] in "<>^v", str(texts))
    check("Speaker names can be turned off", not any(t.startswith("Valkyrie:") for t in texts), str(texts))
    setopt("sfx_captions", False)
    yield from wait(c, 0.2)
    check("SFX captions are off by default / when the option is off", not any("[" in t for t in c.hud.get_last_subtitle_texts()), str(list(c.hud.get_last_subtitle_texts())))

    # ---- role icons ----
    r1.set_actor_location(V(-2000, 2500, 92), False, True)
    sup.set_actor_location(V(-2000, 2800, 92), False, True)
    yield
    yield
    check("Role shape icons drawn over visible enemies", c.hud.get_last_role_icon_count() >= 2, "icons %d" % c.hud.get_last_role_icon_count())
    for k, v in SAVED.items():
        S.set_editor_property(k, v)

    # The ducking check (GDD 18.10) needs the chapter music: suite ch1, s_ducking.
    for a in c.spawned:
        c.park(a)
    c.console("aegis.AI.Freeze 0")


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
    builtins.aegis_voice_results = RESULTS
    print("voice test started ->", OUT)


run()
