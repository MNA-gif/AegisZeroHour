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
    want = {"Malik": 5200, "Frost": 6800, "Haddad": 5500, "Kastor": 3600, "Polluks": 3400, "Vural": 9000, "Sterling": 7600}
    phases = {"Malik": 2, "Frost": 3, "Haddad": 3, "Kastor": 3, "Polluks": 3, "Vural": 3, "Sterling": 2}
    bad = []
    for k, hp in want.items():
        d = unreal.get_default_object(bp(k)).get_editor_property("enemy_data")
        b = d.get_editor_property("boss")
        v = d.get_editor_property("vitals").get_editor_property("max_health")
        if b is None or abs(v - hp) > 0.1 or len(b.get_editor_property("phases")) != phases[k]:
            bad.append("%s hp %s boss %s" % (k, v, b))
    check("7 boss assets: health and phase count follow GDD section 21.8", not bad, "; ".join(bad))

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
    # his port: the container, then the barrel on the chain
    c.pawn.set_actor_location(V(-2200, 2500, 100), False, True)
    m.set_actor_location(V(-1100, 2500, 120), False, True)
    bs.force_attack(unreal.AegisBossAttackType.CONTAINER_DROP)
    yield from wait(c, 0.3)
    mv = bs.get_move()
    for _ in range(50):
        yield from wait(c, 0.1)
        if mv.get_landed() > 0: break
    check("Containers come down from the crane and hit the marked place", mv.get_landed() > 0 and mv.get_hits() > 0, "landed %d hits %d" % (mv.get_landed(), mv.get_hits()))
    yield from wait(c, 2.0)
    bs.force_attack(unreal.AegisBossAttackType.CHAIN_BARREL)
    yield from wait(c, 0.4)
    mv = bs.get_move()
    held = mv is not None and mv.get_barrel() is not None
    burn = False
    for _ in range(45):
        yield from wait(c, 0.1)
        if mv and mv.is_burning(): burn = True; break
    check("Fuel barrel on the chain: swung, thrown, the ground burns", held and burn, "barrel %s burning %s" % (held, burn))
    yield from wait(c, 1.0)
    c.pawn.set_actor_location(V(-2200, 2500, 100), False, True)
    m.set_actor_location(V(-1400, 2500, 120), False, True)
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
    # ---- the wave freezes: only the cold hurts, nobody fires, three blows break it ----
    c.console("aegis.God 0")
    c.pawn.set_actor_location(V(-2200, 2500, 100), False, True)
    f.set_actor_location(V(-1100, 2500, 120), False, True)
    ice = unreal.AegisPlayerFreezeComponent.find(c.pawn)
    fb.force_attack(unreal.AegisBossAttackType.FREEZE_WAVE)
    for _ in range(50):
        yield from wait(c, 0.05)
        ice = ice or unreal.AegisPlayerFreezeComponent.find(c.pawn)
        if ice and ice.is_frozen(): break
    check("The wave freezes the player", bool(ice and ice.is_frozen()), "")
    vit = lambda: c.pawn.get_health() + c.pawn.get_armor()
    h0 = vit()
    unreal.AegisDamageLibrary.apply_damage(f, c.pawn, 30.0, unreal.GameplayTag(), None)
    yield
    h1 = vit()
    check("Frozen: shots and blows do nothing", h0 - h1 < 6.0, "lost %.1f" % (h0 - h1))
    yield from wait(c, 1.2)
    h2 = vit()
    check("Frozen: the cold hurts slowly", 1.0 < h1 - h2 < 25.0, "lost %.1f in 1.2 s" % (h1 - h2))
    check("Frozen: Frost holds his attacks", fb.get_move() is None or not fb.get_move().is_busy() or fb.get_move().get_name().find("Wave") >= 0, str(fb.get_move()))
    n = 0
    while ice.is_frozen() and n < 6:
        if ice.strike(): n += 1
        yield from wait(c, 0.4)
    check("Three blows of F break the ice", n == 3 and not ice.is_frozen(), "blows %d frozen %s" % (n, ice.is_frozen()))
    c.console("aegis.God 1")
    fb.force_attack(unreal.AegisBossAttackType.ICE_SPIKES)
    mv = fb.get_move()
    hit = 0
    for _ in range(50):
        yield from wait(c, 0.1)
        hit = max(hit, mv.get_hits() if mv else 0)
    check("Ice spikes run along the floor", mv is not None and fb.get_attack_count(unreal.AegisBossAttackType.ICE_SPIKES) >= 1, "hits %d" % hit)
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
    kb.force_attack(unreal.AegisBossAttackType.TWIN_CHAIN)
    live = False
    for _ in range(40):
        yield from wait(c, 0.1)
        mv = kb.get_move()
        if mv and mv.is_live(): live = True; break
    check("The bond: live chain between the twins", live, "")
    unreal.AegisDamageLibrary.apply_damage(c.pawn, k, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.4)
    check("Twin bond: the survivor is enraged, nobody rises", k.is_dead() and pb.is_enraged() and kb.get_revive_countdown() <= 0.0, "dead %s enraged %s cd %.1f" % (k.is_dead(), pb.is_enraged(), kb.get_revive_countdown()))
    check("The pair is not defeated while one stands", not kb.is_defeated() and not pb.is_defeated(), "")
    yield from wait(c, 5.0)
    check("The survivor takes the weapon of the fallen twin", pb.has_inherited() and k.is_dead(), "inherited %s" % pb.has_inherited())
    check("... and fights with the other one's attacks too", pb.force_attack(unreal.AegisBossAttackType.GROUND_SLAM), "")
    yield from wait(c, 1.5)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, p, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.8)
    check("Both dead: the encounter ends", k.is_dead() and p.is_dead() and (kb.is_defeated() or pb.is_defeated()), "k %s p %s kb %s pb %s" % (k.is_dead(), p.is_dead(), kb.is_defeated(), pb.is_defeated()))
    c.park(k); c.park(p)
    yield

    # ---- Vural: overdrive ends ----
    c.pawn.begin_overdrive()
    yield from wait(c, 0.3)
    v = c.spawn("Vural", -1300, 2500, 180)
    v.alert(c.pawn)
    yield from wait(c, 0.8)
    was = c.pawn.is_in_overdrive()
    vb = v.get_boss()
    vb.force_attack(unreal.AegisBossAttackType.BACKSTAB)
    gone = False
    for _ in range(30):
        yield from wait(c, 0.05)
        to = v.get_actor_location() - c.pawn.get_actor_location()
        gone = gone or (to.length() < 420.0 and to.normal().dot(c.pawn.get_actor_forward_vector()) < -0.3)
    check("The Wolf vanishes and comes out behind the player", gone, "behind %s dist %.0f" % (gone, v.get_distance_to(c.pawn)))
    yield from wait(c, 1.6)
    c.hurt_to(v, 0.6)
    yield from wait(c, 2.2)
    vb.force_attack(unreal.AegisBossAttackType.WOLF_SMOKE)
    left = 0
    for _ in range(40):
        yield from wait(c, 0.1)
        mv = vb.get_move()
        left = max(left, mv.get_images_left() if mv and hasattr(mv, "get_images_left") else 0)
        if left: break
    check("Smoke: false images of him stand around the player", left >= 2, "images %d" % left)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, v, 700.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.4)
    check("Hitting the real one ends the trick and opens him", mv.was_found() and vb.is_weak_window_open(), "found %s weak %s" % (mv.was_found(), vb.is_weak_window_open()))
    unreal.AegisDamageLibrary.apply_damage(c.pawn, v, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.8)
    check("Vural falls: Overdrive ends", was and v.is_dead() and not c.pawn.is_in_overdrive(), "was %s now %s" % (was, c.pawn.is_in_overdrive()))
    c.park(v)

    # ---- Sterling: three phases, no overdrive ----
    s = c.spawn("Sterling", -1300, 2500, 180)
    s.alert(c.pawn)
    yield from wait(c, 0.8)
    sb = s.get_boss()
    c.hurt_to(s, 0.45)
    yield from wait(c, 1.8)
    check("Sterling: phase 2 at 50 %", sb.get_phase_index() == 1, "phase %d" % sb.get_phase_index())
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
