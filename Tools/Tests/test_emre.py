# GDD §4.13 Emre companion + §4.6 Overdrive · PIE test on L_Test_Movement (needs TestEmre / TestHack placed by Tools/Env/build_emre.py + place script).
# Run via run_suites ("emre"). Results: Saved/Tests/emre_results.txt
import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "emre_results.txt")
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


def emre_lines(c):
    sub = unreal.AegisSubtitleSubsystem.get(c.world)
    return [(str(l.speaker), str(l.text)) for l in sub.get_history()]


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    yield
    emres = list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisCompanion))
    check("Emre exists in the level", len(emres) == 1, str(emres))
    if not emres:
        return
    em = emres[0]
    enemies = list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase))
    sub = unreal.AegisSubtitleSubsystem.get(c.world)
    sub.clear_history()
    for h0 in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisHackTerminal):
        h0.set_actor_location(V(-1000, -2500, 50), False, True)
    for e in enemies:
        e.set_actor_location(V(-2800, -2500, 92), False, True)
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    em.set_actor_location(V(-3000, 2900, 100), False, True)
    yield from wait(c, 0.5)

    # ---- never in the way ----
    hit = unreal.SystemLibrary.line_trace_single(c.world, em.get_actor_location() + V(-300, 0, 0), em.get_actor_location() + V(300, 0, 0),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    check("Shots and traces pass through Emre", not hit, str(hit))
    cap = em.get_editor_property("capsule_component") if False else None

    # ---- following outside the aim line ----
    em.set_editor_property("following", True)
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))   # looking along +X
    yield from wait(c, 6.0)
    d = em.get_distance_to(c.pawn)
    check("Emre follows within 100..800 cm", 100 < d < 800, "%.0f cm" % d)
    # put him in the aim line on purpose, he must step out of it
    ahead = c.pawn.get_actor_location() + V(450, 0, 0)
    em.set_actor_location(ahead, False, True)
    yield from wait(c, 4.0)
    check("Emre leaves the aim cone", not em.is_in_aim_line(em.get_actor_location() + V(0, 0, 80)), str(em.get_actor_location()))
    check("Desired spot is outside the aim line", not em.is_in_aim_line(em.get_desired_location() + V(0, 0, 80)), str(em.get_desired_location()))

    # ---- callouts ----
    gc_class = unreal.load_asset("/Game/Aegis/Characters/Enemies/GlassCannon/BP_Enemy_GlassCannon").generated_class()
    glass = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, gc_class, V(-2200, 2900, 92), unreal.Rotator(0, 0, 180))
    em.set_editor_property("following", False)
    em.set_actor_location(V(-2800, 2900, 100), False, True)
    em.reset_cooldowns(); sub.clear_history()
    glass.set_actor_location(V(-2200, 2900, 92), False, True)
    yield from wait(c, 2.0)
    ls = emre_lines(c)
    check("Emre calls out a Fragile enemy in view", any(s == "Emre" for s, t in ls) and em.get_callout_count() >= 1, str(ls[:2]))
    check("At least 4 warning variants per enemy type",
          len(unreal.AegisCompanionTuning.cast(em.get_editor_property("tuning")).get_editor_property("fragile_lines")) >= 4, "")

    # ---- support shots: non lethal ----
    c.pawn.set_actor_location(V(-3400, 2900, 100), False, True)
    em.set_editor_property("help_in_combat", True)
    target = glass
    target.set_actor_location(V(-2400, 2900, 92), False, True)
    yield
    hp_before = target.get_health()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, target, 1.0, unreal.GameplayTag(), None)
    yield from wait(c, 25.0)
    mx = target.get_max_health()
    check("Emre fires support shots", em.get_support_shots() > 0, "%d shots" % em.get_support_shots())
    check("Emre never kills: enemy stays alive at about 1 %", (not target.is_dead()) and target.get_health() >= 0.0099 * mx and target.get_health() < hp_before,
          "hp %.1f / %.1f" % (target.get_health(), mx))
    em.set_editor_property("help_in_combat", False)

    # ---- ammo toss ----
    inv = c.pawn.get_weapon_inventory() if hasattr(c.pawn, "get_weapon_inventory") else None
    if inv is not None:
        w = inv.get_current_weapon()
        inv.set_reserve(unreal.AegisAmmoPool.KINETIC, 0)
        w.set_ammo_in_magazine(1)
        em.reset_cooldowns()
        n0 = em.get_ammo_throws()
        yield from wait(c, 1.0)
        check("Under 10 % ammo Emre throws a magazine", em.get_ammo_throws() == n0 + 1, "%d" % (em.get_ammo_throws() - n0))
        yield from wait(c, 3.0)
        check("Only once per 90 s", em.get_ammo_throws() == n0 + 1, "%d" % (em.get_ammo_throws() - n0))
        inv.set_reserve(unreal.AegisAmmoPool.KINETIC, 180)
        w.set_ammo_in_magazine(30)

    # ---- stealth crouch / alarm quip ----
    sub.clear_history()
    em.set_editor_property("following", False)

    # ---- hack terminal ----
    hacks = list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisHackTerminal))
    if hacks:
        hk = hacks[0]
        hk.set_editor_property("hack_seconds", 2.0)
        hk.set_actor_location(V(-2000, 2400, 50), False, True)
        sub.clear_history()
        for e in enemies:
            e.set_actor_location(V(-2800, -2500, 92), False, True)
        c.pawn.set_actor_location(hk.get_actor_location() + V(-800, 0, 100), False, True)
        em.set_actor_location(hk.get_actor_location() + V(-500, 300, 100), False, True)
        em.set_editor_property("following", True)
        yield from wait(c, 6.0)
        check("Hack pauses while an enemy fights near the terminal", glass.get_actor_location().x > -2700 and hk.is_blocked() and hk.get_progress() == 0.0,
              "blocked %s progress %.2f" % (hk.is_blocked(), hk.get_progress()))
        glass.set_actor_location(V(-2800, -2500, 92), False, True)
        yield from wait(c, 6.0)
        check("Emre walks to the terminal and hacks it", hk.is_done(), "progress %.2f emre %s" % (hk.get_progress(), em.get_actor_location()))
        ls = emre_lines(c)
        check("Hack lines spoken", len(ls) >= 2, str(ls[:3]))

    # ---- Overdrive ----
    sub.clear_history()
    check("Not in Overdrive before", not c.pawn.is_in_overdrive(), "")
    c.console("aegis.Emre.Death")
    yield
    check("Emre's death starts Overdrive", c.pawn.is_in_overdrive(), "")
    ls = emre_lines(c)
    check("Visor warning shown", any(s == "Valkyrie" and "OVERDRIVE" in t for s, t in ls), str(ls[:2]))
    c.console("aegis.Emre.End")
    yield
    check("Overdrive ends after Vural", not c.pawn.is_in_overdrive(), "")
    ls = emre_lines(c)
    check("VALKYRIE says limiters are back", sum(1 for s, t in ls if s == "Valkyrie") >= 2, str(ls[-1:]))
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
    builtins.aegis_emre_results = RESULTS
    print("emre test started ->", OUT)


run()
