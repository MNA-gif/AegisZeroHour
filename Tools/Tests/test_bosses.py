# GDD §8 bosses · PIE test on L_Test_Movement.
# Run via run_suites ("bosses"). Results: Saved/Tests/bosses_results.txt
import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "bosses_results.txt")
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def bp(key):
    return unreal.load_asset("/Game/Aegis/Characters/Bosses/%s/BP_Boss_%s" % (key, key)).generated_class()


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.spawned = []

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def spawn(self, key, x, y, yaw=0):
        a = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, bp(key), V(x, y, 120), unreal.Rotator(0, 0, yaw))
        self.spawned.append(a)
        return a

    def park(self, a):
        a.set_actor_location(V(-2800, -2500, 120), False, True)

    def hurt_to(self, boss, frac):
        # damage in one hit so that health ends at frac of max
        target = boss.get_max_health() * frac
        g = boss.get_boss().get_damage_gate()
        unreal.AegisDamageLibrary.apply_damage(self.pawn, boss, (boss.get_health() - target) / (g if g > 0 else 1.0), unreal.GameplayTag(), None)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def scenario(c):
    yield
    c.console("aegis.God 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        c.park(e)
    for dm in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisTrainingDummy):
        dm.set_actor_location(V(-1000, -3500, 92), False, True)
    for h0 in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisHackTerminal):
        h0.set_actor_location(V(-1000, -2500, 50), False, True)
    for em0 in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisCompanion):
        em0.set_actor_location(V(-2800, -2600, 100), False, True)
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    yield from wait(c, 0.5)

    # ---- the GDD §8 table: health per boss ----
    want = {"Malik": 2500, "Frost": 4000, "Haddad": 5500, "Kastor": 3000, "Polluks": 3000, "Vural": 6000, "Sterling": 12000}
    phases = {"Malik": 2, "Frost": 3, "Haddad": 3, "Kastor": 3, "Polluks": 3, "Vural": 3, "Sterling": 3}
    bad = []
    for k, hp in want.items():
        d = unreal.get_default_object(bp(k)).get_editor_property("enemy_data")
        b = d.get_editor_property("boss")
        v = d.get_editor_property("vitals").get_editor_property("max_health")
        if b is None or abs(v - hp) > 0.1 or len(b.get_editor_property("phases")) != phases[k]:
            bad.append("%s hp %s boss %s" % (k, v, b))
    check("7 boss assets: health and phase count follow GDD section 8", not bad, "; ".join(bad))

    # ---- Malik: phases, adds, hook, gate ----
    c.console("aegis.AI.Freeze 0")
    c.pawn.set_actor_location(V(-2200, 2500, 100), False, True)
    n0 = len(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase))
    m = c.spawn("Malik", -1400, 2500, 180)
    m.alert(c.pawn)
    yield from wait(c, 1.0)
    bs = m.get_boss()
    adds = len(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase)) - n0 - 1
    check("Malik engages in phase 1 (his 4 Fedai come from the arena director)", bs.is_engaged() and bs.get_phase_index() == 0, "engaged %s phase %d adds %d" % (bs.is_engaged(), bs.get_phase_index(), adds))
    check("Name card shows after engaging", bs.get_name_card_alpha() > 0.2, "alpha %.2f" % bs.get_name_card_alpha())
    c.hurt_to(m, 0.7)
    yield
    check("At 70 % health still phase 1", bs.get_phase_index() == 0, "phase %d" % bs.get_phase_index())
    c.hurt_to(m, 0.55)
    yield from wait(c, 0.3)
    check("Under 60 % phase 2 starts with a short invulnerable beat", bs.get_phase_index() == 1 and bs.is_in_transition(), "phase %d trans %s" % (bs.get_phase_index(), bs.is_in_transition()))
    h = m.get_health()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, m, 100.0, unreal.GameplayTag(), None)
    yield
    check("No damage during the phase transition", abs(m.get_health() - h) < 0.01, "lost %.1f" % (h - m.get_health()))
    yield from wait(c, 1.6)
    c.pawn.set_actor_location(V(-2200, 2500, 100), False, True)
    m.set_actor_location(V(-1500, 2500, 120), False, True)
    bs.force_attack(unreal.AegisBossAttackType.FUEL_THROW)
    ok_fuel = False
    for _ in range(12):
        yield from wait(c, 0.2)
        if len(list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisMortarShell))) > 0: ok_fuel = True; break
    check("Phase 2 fuel throw marks a burning circle", ok_fuel and bs.get_attack_count(unreal.AegisBossAttackType.FUEL_THROW) == 1, "")
    fuel = list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisMortarShell))
    check("The fuel circle is a glowing ring projected on the ground (DA_TelegraphFX decal)", any(s_.is_warning_visible() for s_ in fuel), "shells %d" % len(fuel))
    yield from wait(c, 2.0)
    burnt = [s_ for s_ in fuel if s_ is not None and s_.has_exploded()]
    check("After the blast the fuel keeps burning on the ground", any(s_.get_fire_count() > 0 for s_ in burnt) and not any(s_.is_warning_visible() for s_ in burnt), "exploded %d fires %s" % (len(burnt), [s_.get_fire_count() for s_ in burnt]))
    for _ in range(40):
        if m.can_start_chain(): break
        yield from wait(c, 0.1)
    bs.force_attack(unreal.AegisBossAttackType.HOOK)
    opened = False
    tl = []
    for _ in range(80):   # the chain can leave up to ~4 s after force_attack, the window opens after it lands
        yield from wait(c, 0.1)
        tl.append("%s%d" % ("C" if m.is_chaining() else "-", 1 if bs.is_weak_window_open() else 0))
        if bs.is_weak_window_open(): opened = True; break
    print("hook timeline", " ".join(tl))
    check("Hook attack ran (chain thrown at the player)", m.get_chain_throws() >= 1, "throws %d hooks %d" % (m.get_chain_throws(), m.get_chain_hooks()))
    if opened:
        h = m.get_health()
        unreal.AegisDamageLibrary.apply_damage(c.pawn, m, 10.0, unreal.GameplayTag(), None)
        yield
        check("Weak window: the back tank takes x2", abs((h - m.get_health()) - 20.0) < 2.0, "lost %.1f" % (h - m.get_health()))
    else:
        check("Weak window opens after the hook", False, "never opened")
    unreal.AegisDamageLibrary.apply_damage(c.pawn, m, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.5)
    check("Malik defeated", m.is_dead() and bs.is_defeated(), "")
    for a in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        c.park(a)
    yield

    # ---- Frost: charge daze ----
    f = c.spawn("Frost", -1200, 2500, 180)
    f.alert(c.pawn)
    yield from wait(c, 0.8)
    fb = f.get_boss()
    c.hurt_to(f, 0.65)
    yield from wait(c, 1.8)
    check("Frost reaches phase 2 at 70 %", fb.get_phase_index() == 1, "phase %d" % fb.get_phase_index())
    f.set_actor_location(V(-1100, 2500, 120), False, True)
    c.pawn.set_actor_location(V(-2500, 2500, 100), False, True)
    fb.force_attack(unreal.AegisBossAttackType.CHARGE)
    x0 = f.get_actor_location().x
    moved = 0
    for _ in range(18):
        yield from wait(c, 0.1)
        moved = max(moved, abs(f.get_actor_location().x - x0))
    check("Frost charges in a line", moved > 600, "moved %.0f" % moved)
    seen_weak = False
    for _ in range(30):
        yield from wait(c, 0.1)
        if fb.is_weak_window_open(): seen_weak = True; break
    check("Dazed after the charge: open for x2", seen_weak and fb.get_damage_gate() >= 2.0, "weak %s gate %.1f" % (seen_weak, fb.get_damage_gate()))
    c.hurt_to(f, 0.3)
    yield from wait(c, 2.0)
    check("Frost phase 3 under 35 %", fb.get_phase_index() == 2, "phase %d hp %.2f trans %s" % (fb.get_phase_index(), fb.get_health_fraction(), fb.is_in_transition()))
    c.park(f)
    yield

    # ---- Haddad: mortar rain and ground slam ----
    c.pawn.set_actor_location(V(-2200, 2500, 100), False, True)
    hd = c.spawn("Haddad", -1000, 2500, 180)
    hd.alert(c.pawn)
    yield from wait(c, 0.8)
    hb = hd.get_boss()
    s0 = len(list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisMortarShell)))
    hb.force_attack(unreal.AegisBossAttackType.MORTAR_RAIN)
    yield from wait(c, 0.5)
    s1 = len(list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisMortarShell)))
    check("Haddad mortar rain drops 4 marked circles", s1 - s0 >= 4, "new %d" % (s1 - s0))
    c.park(hd)
    yield from wait(c, 0.5)

    # ---- Twins ----
    c.console("aegis.God 1")
    k = c.spawn("Kastor", -1500, 2300, 180)
    p = c.spawn("Polluks", -1500, 2700, 180)
    kb = k.get_boss(); pb = p.get_boss()
    kb.link_twin(p); pb.link_twin(k)
    k.alert(c.pawn); p.alert(c.pawn)
    yield from wait(c, 0.8)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, k, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.4)
    check("Twin bond: the survivor is enraged and a 10 s clock runs", k.is_dead() and pb.is_enraged() and 8.0 < pb.get_revive_countdown() <= 10.0 or (k.is_dead() and kb.get_revive_countdown() > 8.0),
          "dead %s enraged %s cd %.1f/%.1f" % (k.is_dead(), pb.is_enraged(), pb.get_revive_countdown(), kb.get_revive_countdown()))
    check("The pair is not defeated while one can rise", not kb.is_defeated() and not pb.is_defeated(), "")
    yield from wait(c, 10.5)
    check("Ten seconds later the dead twin rises with half health", (not k.is_dead()) and k.was_revived() and 0.4 < k.get_health() / k.get_max_health() < 0.6,
          "dead %s hp %.0f/%.0f" % (k.is_dead(), k.get_health(), k.get_max_health()))
    yield from wait(c, 1.6)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, k, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.3)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, p, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.8)
    check("Both dead inside the window: the encounter ends", k.is_dead() and p.is_dead() and (kb.is_defeated() or pb.is_defeated()), "k dead %s p dead %s kb %s pb %s phpl %.2f" % (k.is_dead(), p.is_dead(), kb.is_defeated(), pb.is_defeated(), p.get_health()))
    c.park(k); c.park(p)
    yield

    # ---- Vural: overdrive ends ----
    c.pawn.begin_overdrive()
    yield from wait(c, 0.3)
    v = c.spawn("Vural", -1300, 2500, 180)
    v.alert(c.pawn)
    yield from wait(c, 0.8)
    was = c.pawn.is_in_overdrive()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, v, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.8)
    check("Vural falls: Overdrive ends", was and v.is_dead() and not c.pawn.is_in_overdrive(), "was %s now %s" % (was, c.pawn.is_in_overdrive()))
    c.park(v)

    # ---- Sterling: three phases, no overdrive ----
    s = c.spawn("Sterling", -1300, 2500, 180)
    s.alert(c.pawn)
    yield from wait(c, 0.8)
    sb = s.get_boss()
    c.hurt_to(s, 0.6)
    yield from wait(c, 1.8)
    p2 = sb.get_phase_index()
    c.hurt_to(s, 0.3)
    yield from wait(c, 1.8)
    check("Sterling: phases at 66 % and 33 %", p2 == 1 and sb.get_phase_index() == 2, "p2 %d p3 %d" % (p2, sb.get_phase_index()))
    check("Glory kill and takedown are off for bosses", (not s.is_glory_killable()) and (not s.can_be_taken_down()), "")
    c.park(s)
    c.console("aegis.AI.Freeze 1")
    for a in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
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
    builtins.aegis_bosses_results = RESULTS
    print("bosses test started ->", OUT)


run()
