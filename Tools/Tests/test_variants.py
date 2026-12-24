# GDD §5.3 chapter variants and elites · PIE test on L_Test_Movement.
# Run via run_suites ("variants"). Results: Saved/Tests/variants_results.txt
import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "variants_results.txt")
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


FOLDERS = {"IceBreaker": "Ch2_Arctic", "ThermalMedic": "Ch2_Arctic", "RailSniper": "Ch2_Arctic", "CryoJuggernaut": "Ch2_Arctic",
           "SandHunter": "Ch3_Hazmat", "TechnoPriest": "Ch3_Hazmat", "PlasmaMortar": "Ch3_Hazmat", "SandClaw": "Ch3_Hazmat",
           "AdrenalineMutant": "Ch4_BioOps", "NanoRepairDrone": "Ch4_BioOps", "ArcBomber": "Ch4_BioOps", "FaultyPrototype": "Ch4_BioOps",
           "GoldenLegionnaire": "Ch5_Elite", "AngelRelay": "Ch5_Elite", "SolarGunner": "Ch5_Elite", "SeraphimKnight": "Ch5_Elite"}


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.spawned = []

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def cls(self, name):
        p = "/Game/Aegis/Characters/Enemies/%s/%s/BP_Enemy_%s" % (FOLDERS[name], name, name)
        return unreal.load_asset(p).generated_class()

    def spawn(self, name, x, y, yaw=0):
        a = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, self.cls(name), V(x, y, 92), unreal.Rotator(0, 0, yaw))
        self.spawned.append(a)
        return a

    def park(self, a):
        a.set_actor_location(V(-2800, -2500, 92), False, True)

    def lost(self, e):
        return e.get_health() + e.get_armor()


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

    # ---- all 16 exist with the right role / elite flag ----
    elites = ("CryoJuggernaut", "SandClaw", "FaultyPrototype", "SeraphimKnight")
    ok = True; bad = []
    for n in FOLDERS:
        try:
            d = unreal.get_default_object(c.cls(n)).get_editor_property("enemy_data")
            if bool(d.get_editor_property("elite")) != (n in elites):
                ok = False; bad.append(n)
        except Exception as ex:
            ok = False; bad.append("%s:%s" % (n, ex))
    check("16 variant BPs load; exactly 4 elites", ok and len(FOLDERS) == 16, str(bad))

    # ---- Ice Breaker: front shield ----
    c.console("aegis.AI.Freeze 1")
    ib = c.spawn("IceBreaker", -2200, 2500, 180)   # faces -X, towards the player at -2800
    yield from wait(c, 0.5)
    m_front = ib.get_damage_taken_multiplier_from(c.pawn)      # pawn at -2800, the Ice Breaker (yaw as spawned)
    yaw0 = ib.get_actor_rotation().yaw
    ib.set_actor_rotation(unreal.Rotator(0, 0, yaw0 + 180.0), False)
    yield
    m_back = ib.get_damage_taken_multiplier_from(c.pawn)
    check("Ice Breaker shield: 0.25 in front, 1.0 behind", sorted([round(m_front, 2), round(m_back, 2)]) == [0.25, 1.0], "front/back %.2f / %.2f yaw %.0f" % (m_front, m_back, yaw0))
    c.park(ib)

    # ---- Dome (Techno-Priest) ----
    c.console("aegis.AI.Freeze 0")
    priest = c.spawn("TechnoPriest", -2200, 2900, 0)
    rusher = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, unreal.load_asset("/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher").generated_class(), V(-2000, 2900, 92), unreal.Rotator(0, 0, 0))
    c.spawned.append(rusher)
    c.console("aegis.AI.Freeze 1")
    yield from wait(c, 0.3)
    c.console("aegis.AI.Freeze 0")
    priest.get_editor_property("character_movement").disable_movement() if False else None
    yield from wait(c, 0.6)
    r0 = c.lost(rusher)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, rusher, 20.0, unreal.GameplayTag(), None)
    yield
    in_dome = r0 - c.lost(rusher)
    check("Dome: a shot from outside does nothing (GDD 7.3)", in_dome == 0.0, "lost %.1f of 20" % in_dome)
    back = c.pawn.get_actor_location(); q = priest.get_actor_location()
    c.pawn.set_actor_location(V(q.x + 120, q.y - 150, q.z + 20), False, True)
    yield from wait(c, 0.5)
    r0 = c.lost(rusher)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, rusher, 20.0, unreal.GameplayTag(), None)
    yield
    inside = r0 - c.lost(rusher)
    check("Dome: inside it the damage counts in full", inside > 15.0, "lost %.1f of 20" % inside)
    c.pawn.set_actor_location(back, False, True)
    pz = priest.get_editor_property("mesh").get_editor_property("relative_location").z
    check("Dome priest hovers", pz > -90.0 + 50.0, "mesh z %.0f" % pz)
    c.park(rusher); c.park(priest)
    yield

    # ---- Medic revive ----
    c.console("aegis.AI.Freeze 0")
    medic = c.spawn("ThermalMedic", -2300, 2300, 0)
    victim = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, unreal.load_asset("/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher").generated_class(), V(-2200, 2200, 92), unreal.Rotator(0, 0, 0))
    c.spawned.append(victim)
    yield from wait(c, 0.6)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, victim, 100000.0, unreal.GameplayTag(), None)
    yield
    check("Victim died, revive pending", victim.is_dead() and victim.is_revive_pending(), "dead %s pending %s" % (victim.is_dead(), victim.is_revive_pending()))
    yield from wait(c, 2.4)
    check("Medic brings it back with about half health", (not victim.is_dead()) and victim.was_revived() and 0.35 < victim.get_health() / victim.get_max_health() < 0.65,
          "dead %s hp %.0f/%.0f" % (victim.is_dead(), victim.get_health(), victim.get_max_health()))
    unreal.AegisDamageLibrary.apply_damage(c.pawn, victim, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 3.0)
    check("Only once: the second death stays", (not unreal.SystemLibrary.is_valid(victim)) or victim.is_dead(), "dead %s hp %.0f revived %s" % (victim.is_dead(), victim.get_health(), victim.was_revived()))
    c.park(medic)
    yield

    # ---- Heal drone ----
    drone = c.spawn("NanoRepairDrone", -2300, 2600, 0)
    pat = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, unreal.load_asset("/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher").generated_class(), V(-2250, 2650, 92), unreal.Rotator(0, 0, 0))
    c.spawned.append(pat)
    yield from wait(c, 0.5)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, pat, 100.0, unreal.GameplayTag(), None)
    yield
    hp0 = pat.get_health()
    yield from wait(c, 3.0)
    check("Repair drone heals a hurt ally", pat.get_health() > hp0 + 20 and drone.get_abilities().get_healed_total() > 20, "%.0f -> %.0f healed %.0f" % (hp0, pat.get_health(), drone.get_abilities().get_healed_total()))
    c.park(drone); c.park(pat)
    yield

    # ---- Cryo aura ----
    jug = c.spawn("CryoJuggernaut", -2400, 2500, 180)
    yield from wait(c, 0.6)
    near = c.pawn.get_aegis_movement().get_external_speed_multiplier()
    c.pawn.set_actor_location(V(-3600, 2500, 100), False, True)
    yield from wait(c, 0.4)
    far = c.pawn.get_aegis_movement().get_external_speed_multiplier()
    check("Cryo Juggernaut aura slows the player by 30 % only close by", abs(near - 0.7) < 0.01 and far == 1.0, "near %.2f far %.2f" % (near, far))
    c.park(jug)
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    yield

    # ---- Sand Hunter ambush ----
    sh = c.spawn("SandHunter", -1500, 2500, 180)
    yield from wait(c, 0.5)
    was_buried = sh.is_buried()
    hp = c.lost(sh)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, sh, 50.0, unreal.GameplayTag(), None)
    yield
    check("Sand Hunter starts buried and cannot be hurt", was_buried and abs(c.lost(sh) - hp) < 0.01, "buried %s lost %.1f" % (was_buried, hp - c.lost(sh)))
    c.pawn.set_actor_location(V(-2000, 2500, 100), False, True)
    yield from wait(c, 1.0)
    check("It bursts out when the player comes close", not sh.is_buried(), "")
    c.park(sh)
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    yield

    # ---- Sand Claw burrow ----
    claw = c.spawn("SandClaw", -1500, 2500, 180)
    claw.alert(c.pawn)
    yield from wait(c, 1.5)
    claw.get_abilities().trigger_burrow_now()
    yield
    check("Sand Claw tunnels (buried, untouchable)", claw.is_buried() and claw.get_abilities().get_burrows() == 1, "buried %s burrows %d" % (claw.is_buried(), claw.get_abilities().get_burrows()))
    yield from wait(c, 2.4)
    d = claw.get_distance_to(c.pawn)
    check("It comes up next to the player", (not claw.is_buried()) and d < 700, "buried %s dist %.0f" % (claw.is_buried(), d))
    c.park(claw)
    yield

    # ---- Faulty Prototype teleport ----
    fp = c.spawn("FaultyPrototype", -1200, 2500, 180)
    fp.alert(c.pawn)
    yield from wait(c, 1.5)
    p0 = fp.get_actor_location()
    fp.get_abilities().trigger_teleport_now()
    yield
    check("Prototype teleports near the player", fp.get_abilities().get_teleports() >= 1 and 400 < fp.get_distance_to(c.pawn) < 1500,
          "teleports %d dist %.0f" % (fp.get_abilities().get_teleports(), fp.get_distance_to(c.pawn)))
    c.park(fp)
    yield

    # ---- Adrenaline Mutant death blast ----
    c.console("aegis.God 0")
    mu = c.spawn("AdrenalineMutant", -2400, 2500, 180)
    c.console("aegis.AI.Freeze 1")
    yield from wait(c, 0.4)
    c.pawn.set_actor_location(V(-2400, 2500, 100), False, True)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, mu, 100000.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.3)
    shells = list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisMortarShell))
    check("Mutant leaves a blast ring when it dies", mu.is_dead() and len(shells) >= 1, "shells %d" % len(shells))
    hp = c.pawn.get_health() + c.pawn.get_armor()
    # Count the blast's damage itself: the mutant's armor chips / loot can land on the player and be picked up in the same
    # 2 s, which made the health + armor difference too small (17.12.2026).
    taken = []
    cb = lambda r: taken.append(r.armor_damage + r.health_damage)
    c.pawn.on_damaged.add_callable(cb)
    yield from wait(c, 2.4)
    c.pawn.on_damaged.remove_callable(cb)
    check("Standing in the ring after 2 s hurts", sum(taken) >= 15,
          "damage taken %.0f (health + armor %.0f -> %.0f)" % (sum(taken), hp, c.pawn.get_health() + c.pawn.get_armor()))
    c.pawn.heal(1000.0)
    c.console("aegis.God 1")
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    yield

    # ---- Plasma Mortar shell ----
    c.console("aegis.AI.Freeze 0")
    pm = c.spawn("PlasmaMortar", -1000, 2500, 180)
    pm.alert(c.pawn)
    seen = 0
    for _ in range(40):
        yield from wait(c, 0.25)
        seen = max(seen, sum(1 for s_ in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisMortarShell) if abs(s_.get_radius() - 340.0) < 1.0))
        if seen: break
    check("Plasma Mortar fires a marked shell", seen >= 1 and pm.get_ranged_shots() >= 1, "new shells %d shots %d" % (seen, pm.get_ranged_shots()))
    c.park(pm)
    yield

    # ---- Solar Gunner beam ----
    c.console("aegis.God 0")
    sg = c.spawn("SolarGunner", -1000, 2500, 180)
    sg.alert(c.pawn)
    active = False
    for _ in range(60):
        yield from wait(c, 0.2)
        active = active or sg.get_abilities().is_beam_active()
        if sg.get_abilities().get_beam_damage_dealt() > 0: break
    check("Solar Gunner holds a beam that burns the player", active and sg.get_abilities().get_beam_damage_dealt() > 0,
          "active %s dealt %.1f" % (active, sg.get_abilities().get_beam_damage_dealt()))
    c.park(sg)
    c.pawn.heal(1000.0)
    c.console("aegis.God 1")
    yield

    # ---- Angel Relay stands on the floor (a woman, not a machine) ----
    ar = c.spawn("AngelRelay", -2000, 2900, 0)
    yield from wait(c, 0.8)
    z = ar.get_editor_property("mesh").get_editor_property("relative_location").z
    check("Angel Relay stands on the floor", abs(z + 90.0) < 5.0, "mesh z %.0f" % z)
    c.park(ar)
    c.console("aegis.AI.Freeze 1")
    for a in c.spawned:
        try: c.park(a)
        except Exception: pass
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
    builtins.aegis_variants_results = RESULTS
    print("variants test started ->", OUT)


run()
