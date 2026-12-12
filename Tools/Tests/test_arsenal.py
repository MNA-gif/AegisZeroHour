# GDD §6.2 Kodiak shock grenade, Vektor gravity wave / hook, ARC-9 chain arc / singularity · PIE test on L_Test_Movement
# Run: exec(open(r"<project>/Tools/Tests/test_arsenal.py", encoding="utf-8").read())   Results: Saved/Tests/arsenal_results.txt

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "arsenal_results.txt")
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
        self.mods = unreal.AegisModSubsystem.get(self.world)
        self.rusher = unreal.load_asset("/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher").generated_class() if unreal.EditorAssetLibrary.does_asset_exist("/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher") else None

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def cam(self): return self.pc.player_camera_manager.get_camera_location()
    def hp(self, e): return e.get_health() + e.get_armor()
    def aim_at(self, point): self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(self.cam(), point))
    def enemies(self): return [e for e in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisEnemyBase) if not e.is_dead()]


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def equip(c, slot):
    c.inv.equip_slot(slot)
    for _ in range(300):
        if not c.inv.is_switching():
            break
        yield
    yield from wait(c, 0.2)


def park_all(c):
    for i, e in enumerate(c.enemies()):
        e.set_actor_location(V(-2800, -2500 - 150 * i, 92), False, True)


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 0")
    c.console("aegis.God 1")
    c.inv.give_all_weapons()
    yield
    park_all(c)
    yield
    enemies = c.enemies()
    check("Arsenal: 5 weapons carried", c.inv.get_weapon_count() == 5, "%d" % c.inv.get_weapon_count())
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))

    # ---------------- Kodiak ----------------
    yield from equip(c, 2)
    k = c.inv.get_current_weapon()
    check("Kodiak: equipped, 3 shock charges, zoom 1.8", str(k.get_weapon_data().get_editor_property("weapon_id")) == "Kodiak" and k.get_alt_charges() == 3
          and abs(k.get_aim_zoom() - 1.8) < 0.01, "%s charges %d zoom %.2f" % (k.get_weapon_data().get_editor_property("weapon_id"), k.get_alt_charges(), k.get_aim_zoom()))
    target = enemies[0]
    target.set_actor_location(V(-2400, 2500, 92), False, True)
    yield
    yield
    h0 = c.hp(target)
    x0 = target.get_actor_location().x
    c.aim_at(target.get_actor_location() + V(0, 0, 40))
    yield
    thrown = k.throw_shock_grenade()
    xmax = x0
    t_end = c.now() + 2.0
    while c.now() < t_end:   # the enemy walks back at the player afterwards: watch the push itself
        xmax = max(xmax, target.get_actor_location().x)
        yield
    h1 = c.hp(target)
    check("Kodiak: shock grenade hurts (up to 60) and pushes the enemy back", thrown and 10.0 < h0 - h1 <= 62.0 and xmax > x0 + 20.0,
          "thrown %s hp %.1f -> %.1f x %.0f -> %.0f" % (thrown, h0, h1, x0, target.get_actor_location().x))
    check("Kodiak: one charge used", k.get_alt_charges() == 2, "%d" % k.get_alt_charges())
    k.throw_shock_grenade()
    k.throw_shock_grenade()
    check("Kodiak: out of charges -> no grenade", not k.throw_shock_grenade() and k.get_alt_charges() == 0, "%d" % k.get_alt_charges())
    yield from wait(c, 2.0)
    park_all(c)
    # double tap on IA_AltFire throws one (needs a charge back)
    yield from wait(c, 8.5)
    n0 = k.get_alt_charges()
    IS.inject_action(I + "IA_AltFire", 1.0)
    yield
    yield
    IS.inject_action(I + "IA_AltFire", 0.0)
    yield
    IS.inject_action(I + "IA_AltFire", 1.0)
    yield
    yield
    IS.inject_action(I + "IA_AltFire", 0.0)
    yield
    check("Kodiak: double tap on alt fire throws the grenade", n0 >= 1 and k.get_alt_charges() < n0, "charges %d -> %d" % (n0, k.get_alt_charges()))
    yield from wait(c, 2.0)
    park_all(c)

    # ---------------- Vektor ----------------
    yield from equip(c, 3)
    v = c.inv.get_current_weapon()
    check("Vektor: equipped, energy pool", str(v.get_weapon_data().get_editor_property("weapon_id")) == "Vektor" and v.get_ammo_in_magazine() == 45, "mag %d" % v.get_ammo_in_magazine())
    en = c.enemies()[0]
    en.set_actor_location(V(-2200, 2500, 92), False, True)
    yield
    yield
    en.add_armor(60.0) if hasattr(en, "add_armor") else None
    c.aim_at(en.get_actor_location())
    yield
    ok = v.fire_gravity_wave()
    yield
    check("Vektor: gravity wave in the cone strips armor", ok and en.get_armor() == 0.0, "fired %s armor %.1f" % (ok, en.get_armor()))
    check("Vektor: wave has a 4 s cooldown", not v.fire_gravity_wave() and not v.is_alt_ready(), "ready %s" % v.is_alt_ready())
    yield from wait(c, 4.3)
    check("Vektor: ready again after 4 s", v.is_alt_ready(), "alpha %.2f" % v.get_alt_ready_alpha())
    # hook mod: hold pulls one enemy to the player
    c.mods.grant("Vektor_GravityHook")
    en.set_actor_location(V(-2200, 2500, 92), False, True)
    yield
    yield
    c.aim_at(en.get_actor_location())
    yield
    grabbed = v.try_grab()
    yield from wait(c, 0.8)
    dist = c.pawn.get_distance_to(en)
    v.release_grab(False)
    check("Vektor: Gravity Hook pulls the enemy to the player", grabbed and dist < 350.0, "grabbed %s distance %.0f" % (grabbed, dist))
    park_all(c)

    # ---------------- ARC-9 ----------------
    yield from equip(c, 4)
    a = c.inv.get_current_weapon()
    check("ARC-9: equipped, 100 energy", str(a.get_weapon_data().get_editor_property("weapon_id")) == "ARC9" and a.get_ammo_in_magazine() == 100, "mag %d" % a.get_ammo_in_magazine())
    es = c.enemies()[:4]
    pos = [(-2200, 2500), (-2000, 2560), (-1850, 2440), (-1700, 2520)]
    for e, (x, y) in zip(es, pos):
        e.set_actor_location(V(x, y, 92), False, True)
    for _ in range(3): yield
    hp0 = [c.hp(e) for e in es]
    c.aim_at(es[0].get_actor_location() + V(0, 0, 40))
    for _ in range(3): yield
    IS.inject_action(I + "IA_Fire", 1.0)
    for _ in range(3): yield
    yield from wait(c, 0.3)
    hit = [h0 - c.hp(e) for h0, e in zip(hp0, es)]
    check("ARC-9: first target takes the hit, the arc chains on to 3 more", sum(1 for d in hit if d > 5.0) >= 3, "damage %s" % [round(d, 1) for d in hit])
    check("ARC-9: each jump does less damage (-20 %)", hit[0] >= hit[1] - 0.5 and hit[1] >= hit[2] - 0.5, "damage %s" % [round(d, 1) for d in hit])
    park_all(c)
    yield from wait(c, 0.4)
    # singularity
    mag0 = a.get_ammo_in_magazine()
    t = c.enemies()[0]
    t.set_actor_location(V(-1900, 2900, 92), False, True)
    for _ in range(3): yield
    c.aim_at(V(-1900, 2500, 100))
    yield
    launched = a.launch_singularity()
    check("ARC-9: singularity costs 25 energy and has a 12 s cooldown", launched and mag0 - a.get_ammo_in_magazine() == 25 and not a.launch_singularity(), "mag %d -> %d" % (mag0, a.get_ammo_in_magazine()))
    d0 = V(-1900, 2500, 100).distance(t.get_actor_location()) if hasattr(V(0,0,0), "distance") else abs(t.get_actor_location().y - 2500)
    yield from wait(c, 2.6)
    pulls = unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisAltProjectile)
    pulling = any(p.is_pulling() for p in pulls)
    d1 = abs(t.get_actor_location().y - 2500) if not t.is_dead() else 0
    check("ARC-9: the sphere stops and pulls enemies toward it", pulling and d1 < 300.0, "pulling %s y-distance %.0f -> %.0f" % (pulling, abs(2900 - 2500), d1))
    yield from wait(c, 3.0)
    check("ARC-9: after 3 s it explodes (250 damage)", t.is_dead() or c.hp(t) < 20.0, "dead %s hp %.0f" % (t.is_dead(), c.hp(t)))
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
    builtins.aegis_arsenal_results = RESULTS
    print("arsenal test started ->", OUT)


run()
