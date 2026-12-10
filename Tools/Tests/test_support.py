# GDD §5.1 Support enemy (bond, stays back, flees, weak ranged attack), §5.2 ranged attack tokens · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement, which has Rusher_1..3 in the far corner):
#   exec(open(r"<project>/Tools/Tests/test_support.py", encoding="utf-8").read())
# Results: Saved/Tests/support_results.txt and builtins.aegis_support_results.

import unreal, builtins, os, math

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "support_results.txt")
SUPPORT = "/Game/Aegis/Characters/Enemies/Support/BP_Enemy_Support"
SUPPORT_DATA = "/Game/Aegis/Characters/Enemies/Support/DA_Enemy_Support"
RUSHER = "/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher"
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z=100):
    return unreal.Vector(float(x), float(y), float(z))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.data = unreal.load_asset(SUPPORT_DATA)
        self.support_cls = unreal.load_asset(SUPPORT).generated_class()
        self.rusher_cls = unreal.load_asset(RUSHER).generated_class()
        self.tokens = unreal.find_object(None, self.world.get_path_name() + ":AegisAttackTokenSubsystem_0")
        self.player_hits = []
        self.pawn.on_damaged.add_callable(lambda r: self.player_hits.append(
            (self.now(), r.instigator, r.incoming_damage, r.damage_type.export_text(), r.blocked)))
        found = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisEnemyBase)
        self.rushers = sorted(found, key=lambda e: e.get_actor_label())

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def spawn(self, cls, x, y, yaw=0.0):
        return unreal.AegisTestLibrary.spawn_actor_for_test(self.world, cls, V(x, y), unreal.Rotator(0, 0, yaw))

    def put(self, actor, x, y, z=100):
        actor.set_actor_location(V(x, y, z), False, True)

    def put_player(self, x, y):
        self.pawn.set_actor_location(V(x, y, 100), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))

    def look_at(self, actor):
        cam = self.pc.player_camera_manager.get_camera_location()
        rot = unreal.MathLibrary.find_look_at_rotation(cam, actor.get_actor_location())
        self.pc.set_control_rotation(unreal.Rotator(0, rot.pitch, rot.yaw))

    def kill(self, enemy):
        if not enemy.is_dead():
            unreal.AegisDamageLibrary.apply_damage(self.pawn, enemy, 10000.0, unreal.GameplayTag(), None)

    def beams(self, support):
        comps = support.get_components_by_class(unreal.StaticMeshComponent)
        return [m for m in comps if m.get_name() not in ("Body", "Head") and m.is_visible()]


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def wait_until(c, fn, timeout):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        yield
    return fn()


def frames(n):
    for _ in range(n):
        yield


def names(enemies):
    return sorted(e.get_name() for e in enemies)


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 0")
    c.console("aegis.Overdrive 0")
    d = c.data
    yield from frames(2)

    # --- data (GDD §5.1: 120 health, 0 armor, bond 4 allies / 1500 cm / +30 % resistance / +25 % fire rate) ---
    v = d.get_editor_property("vitals")
    check("DA_Enemy_Support: role Support, 120 health / 0 armor, ranged attack",
          d.get_editor_property("role").export_text() == '(TagName="Enemy.Role.Support")'
          and v.get_editor_property("max_health") == 120 and v.get_editor_property("max_armor") == 0
          and d.get_editor_property("ranged_attack"),
          "role %s, %.0f / %.0f, ranged %s" % (d.get_editor_property("role").export_text(), v.get_editor_property("max_health"),
                                               v.get_editor_property("max_armor"), d.get_editor_property("ranged_attack")))
    check("Bond numbers from GDD §5.1: 4 allies, 1500 cm, 30 % resistance, 25 % fire rate",
          d.get_editor_property("bond_max_targets") == 4 and d.get_editor_property("bond_radius") == 1500
          and abs(d.get_editor_property("bond_damage_resistance") - 0.3) < 1e-4
          and abs(d.get_editor_property("bond_fire_rate_bonus") - 0.25) < 1e-4,
          "%d, %.0f, %.2f, %.2f" % (d.get_editor_property("bond_max_targets"), d.get_editor_property("bond_radius"),
                                    d.get_editor_property("bond_damage_resistance"), d.get_editor_property("bond_fire_rate_bonus")))
    arena = unreal.load_asset("/Game/Aegis/Data/DA_Arena_Test")
    check("AI Director: a Support costs 3 points (GDD §5.2)", arena.get_points_for_data(d) == 3, "%d" % arena.get_points_for_data(d))

    # --- bond: 6 allies around a Support, 5 inside 1500 cm -> the 4 nearest are bonded ---
    r0, r1, r2 = c.rushers[:3]                               # (2600,-2300) (2300,-2600) (2600,-2600)
    s1 = c.spawn(c.support_cls, 2900, -2900, 135)
    r4 = c.spawn(c.rusher_cls, 2900, -2400)                  # 500 cm
    r5 = c.spawn(c.rusher_cls, 3900, -3900)                  # 1414 cm: inside, but 5th nearest
    r6 = c.spawn(c.rusher_cls, 2900, -4600)                  # 1700 cm: outside
    yield from wait_until(c, lambda: len(s1.get_bond_targets()) == 4, 2.0)
    yield from frames(2)
    bonded = s1.get_bond_targets()
    want = [r0, r1, r2, r4]
    check("Bond: the 4 nearest allies within 1500 cm are bonded (5th nearest and one at 17 m are not)",
          len(bonded) == 4 and names(bonded) == names(want) and not r5.is_bonded() and not r6.is_bonded()
          and all(e.get_bond_source() == s1 for e in want),
          "bonded %s" % names(bonded))
    beams = c.beams(s1)
    lengths = sorted(round(b.get_world_scale().z * 100) for b in beams)
    dists = sorted(round(s1.get_distance_to(e)) for e in want)
    check("Visible beam to every bonded ally (GDD §5.1)", len(beams) == 4 and all(abs(a - b) <= 2 for a, b in zip(lengths, dists)),
          "%d beams, lengths %s, distances %s" % (len(beams), lengths, dists))
    check("Bonded allies glow (overlay on the model), others do not",
          r2.get_editor_property("mesh").get_overlay_material() is not None and r6.get_editor_property("mesh").get_overlay_material() is None,
          "bonded %s, unbonded %s" % (r2.get_editor_property("mesh").get_overlay_material(), r6.get_editor_property("mesh").get_overlay_material()))

    # --- +30 % damage resistance and +25 % fire rate while bonded ---
    got = {}
    r2.on_damaged.add_callable(lambda r: got.setdefault("bonded", r.incoming_damage))
    r6.on_damaged.add_callable(lambda r: got.setdefault("free", r.incoming_damage))
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r2, 20.0, unreal.GameplayTag(), None)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r6, 20.0, unreal.GameplayTag(), None)
    yield from frames(1)
    check("A 20 damage hit: bonded ally takes 14 (x0.7), unbonded 20",
          abs(got.get("bonded", -1) - 14.0) < 0.01 and abs(got.get("free", -1) - 20.0) < 0.01, "%s" % got)
    check("Fire rate x1.25 while bonded (pause after an attack / 1.25), x1.0 otherwise",
          abs(r2.get_attack_rate_multiplier() - 1.25) < 1e-4 and abs(r6.get_attack_rate_multiplier() - 1.0) < 1e-4,
          "bonded %.2f, unbonded %.2f" % (r2.get_attack_rate_multiplier(), r6.get_attack_rate_multiplier()))

    # --- an ally leaving the radius loses the bond, the free slot goes to the next nearest ---
    c.put(r4, 2900, -5000)                                   # 2100 cm away
    yield from frames(3)
    check("Ally walks out of 1500 cm -> bond drops; the free slot goes to the next ally in range",
          not r4.is_bonded() and r5.is_bonded() and len(s1.get_bond_targets()) == 4,
          "r4 bonded %s, r5 bonded %s, bonds %d" % (r4.is_bonded(), r5.is_bonded(), len(s1.get_bond_targets())))

    # --- stagger breaks the bonds for the stagger time (Not in GDD) ---
    s1.set_editor_property("custom_time_dilation", 1.0)      # the Support's own clock runs, the AI stays frozen
    s1.apply_stagger(1.0)
    yield from frames(2)
    staggered_bonds = len(s1.get_bond_targets())
    r2_staggered = r2.is_bonded()
    ok = yield from wait_until(c, lambda: len(s1.get_bond_targets()) == 4, 2.0)
    check("A staggered Support drops its bonds and bonds again after the stagger",
          staggered_bonds == 0 and not r2_staggered and ok, "while staggered %d (r2 bonded %s), after %d" % (staggered_bonds, r2_staggered, len(s1.get_bond_targets())))

    # --- killing the Support ends every bond ---
    c.kill(s1)
    yield from frames(2)
    allies = [r0, r1, r2, r5]
    check("Support dies -> every bond ends, beams off, damage x1.0 again",
          s1.is_dead() and not any(e.is_bonded() for e in allies) and len(c.beams(s1)) == 0
          and abs(r2.get_damage_taken_multiplier() - 1.0) < 1e-4,
          "bonded left %d, beams %d, r2 damage x%.2f" % (sum(e.is_bonded() for e in allies), len(c.beams(s1)), r2.get_damage_taken_multiplier()))
    for e in (r0, r1, r2, r4, r5, r6):
        c.kill(e)
    yield from frames(2)
    for i, e in enumerate((s1, r0, r1, r2, r4, r5, r6)):
        c.put(e, -4000 - i * 200, 4000, -500)              # corpses out of the way
    yield from frames(2)

    # --- ranged attack: stays back, shoots (weak, Energy), token, shot interval ---
    c.put_player(0, 0)
    s2 = c.spawn(c.support_cls, 0, -1850, 90)                # 1850 cm away, clear line of sight (Block_300 is not in between)
    strikes = []
    s2.on_attack_strike.add_callable(lambda hit: strikes.append((c.now(), hit)))
    yield from frames(2)
    c.look_at(s2)                                            # on screen: full damage (GDD §5.2 off-screen rule is x0.5)
    c.console("aegis.AI.Freeze 0")
    s2.alert(c.pawn)
    hits_before = len(c.player_hits)
    ok = yield from wait_until(c, lambda: s2.get_ranged_shots() >= 4, 9.0)
    mine = [h for h in c.player_hits[hits_before:] if h[1] == s2]
    check("Support shoots the player from range (hitscan, GDD §5.1 weak damage 8, Energy)",
          ok and s2.get_ranged_hits() >= 1 and len(mine) == s2.get_ranged_hits()
          and all(abs(h[2] - 8.0) < 0.01 and "Energy" in h[3] for h in mine),
          "shots %d, hits %d, player hits %s" % (s2.get_ranged_shots(), s2.get_ranged_hits(), [(round(h[2], 1), h[3]) for h in mine]))
    gaps = [round(b[0] - a[0], 2) for a, b in zip(strikes, strikes[1:])]
    want_gap = d.get_editor_property("attack_telegraph_time") + d.get_editor_property("attack_recovery_time")
    check("Shot every telegraph + recovery (%.1f s)" % want_gap, len(gaps) >= 2 and all(abs(g - want_gap) < 0.2 for g in gaps),
          "gaps %s" % gaps)
    dist = s2.get_distance_to(c.pawn)
    pref = d.get_editor_property("preferred_range")
    check("Stays back: shoots from about PreferredRange (%.0f-%.0f cm)" % (pref * 0.85, pref * 1.25),
          pref * 0.85 <= dist <= pref * 1.25 + 50, "distance %.0f" % dist)

    # --- flees when the player comes close ---
    loc = s2.get_actor_location()
    c.put_player(loc.x - 300, loc.y + 300)                   # ~420 cm
    start = s2.get_distance_to(c.pawn)
    shots_at_flee = s2.get_ranged_shots()
    ok = yield from wait_until(c, lambda: s2.get_distance_to(c.pawn) > d.get_editor_property("flee_distance"), 4.0)
    check("Player within %.0f cm -> the Support runs away" % d.get_editor_property("flee_distance"),
          ok, "start %.0f -> %.0f cm" % (start, s2.get_distance_to(c.pawn)))
    check("No shot while fleeing", s2.get_ranged_shots() - shots_at_flee <= 1,
          "shots during flight %d" % (s2.get_ranged_shots() - shots_at_flee))

    # --- ranged tokens: 5 Supports, at most 3 shoot at the same time (GDD §5.2) ---
    c.console("aegis.God 1")
    c.put_player(0, 0)
    others = []
    for ang in (0, 60, 120, 200):
        a = math.radians(ang)
        others.append(c.spawn(c.support_cls, 1500 * math.cos(a), 1500 * math.sin(a), ang + 180))
    yield from frames(2)
    for e in others:
        e.alert(c.pawn)
    most = 0
    t0 = c.now()
    while c.now() - t0 < 6.0:
        most = max(most, c.tokens.get_holder_count(unreal.AegisAttackToken.RANGED))
        yield
    shooters = sum(1 for e in others + [s2] if e.get_ranged_shots() > 0)
    check("Ranged tokens: 5 Supports, never more than 3 shooting at once, all get turns",
          most == 3 and shooters >= 4, "most holders %d, Supports that fired %d / 5" % (most, shooters))
    c.console("aegis.AI.Freeze 1")
    for e in others + [s2]:
        c.kill(e)
    yield from frames(2)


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
    builtins.aegis_support_results = RESULTS
    print("support test started ->", OUT)


run()
