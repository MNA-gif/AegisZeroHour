# GDD §5 Enemies (Rusher), §5.2 attack tokens, §4.8 Glory Kill, §4.2 slide kick + shock wave · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement, which has Rusher_1 / Rusher_2 in the far corner):
#   exec(open(r"<project>/Tools/Tests/test_enemy.py", encoding="utf-8").read())
# Results: Saved/Tests/enemy_results.txt and builtins.aegis_enemy_results.

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "enemy_results.txt")
RUSHER = "/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher"
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def near(a, b, tol):
    return abs(a - b) <= tol


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


class Track:
    """Records the events of one enemy."""
    def __init__(self, ctx, enemy):
        self.c, self.e = ctx, enemy
        self.telegraphs, self.strikes, self.staggers, self.stagger_ends, self.damage, self.deaths = [], [], [], [], [], []
        enemy.on_attack_telegraph.add_callable(self._tele)
        enemy.on_attack_strike.add_callable(self._strike)
        enemy.on_staggered.add_callable(self._stag)
        enemy.on_stagger_ended.add_callable(self._stag_end)
        enemy.on_damaged.add_callable(self._dmg)
        enemy.on_died.add_callable(self._died)

    def _tele(self): self.telegraphs.append(self.c.now())
    def _strike(self, hit): self.strikes.append((self.c.now(), hit))
    def _stag(self, dur, glory): self.staggers.append((self.c.now(), dur, glory))
    def _stag_end(self): self.stagger_ends.append(self.c.now())
    def _dmg(self, r): self.damage.append(r.incoming_damage)
    def _died(self, enemy, killer, kill_type): self.deaths.append((self.c.now(), kill_type))
    def ctrl(self): return self.e.get_controller()


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.player_hits = []
        self.glory_kills = []
        self.pawn.on_damaged.add_callable(lambda r: self.player_hits.append((self.now(), r.incoming_damage, r.blocked)))
        self.pawn.on_glory_kill.add_callable(lambda e: self.glory_kills.append(self.now()))
        found = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisEnemyBase)
        self.enemies = sorted(found, key=lambda e: e.get_actor_label())
        self.tracks = {e.get_name(): Track(self, e) for e in self.enemies}
        self.rusher_class = unreal.load_asset(RUSHER).generated_class()

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def t(self, e): return self.tracks[e.get_name()]

    def put_player(self, x, y, face=None, z=100):
        self.pawn.set_actor_location(V(x, y, z), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))
        if face is not None:
            cam = self.pc.player_camera_manager.get_camera_location()
            rot = unreal.MathLibrary.find_look_at_rotation(cam, face.get_actor_location())
            self.pc.set_control_rotation(unreal.Rotator(0, 0, rot.yaw))

    def put(self, e, x, y, yaw=None):
        e.set_actor_location(V(x, y, 92), False, True)
        if e.get_controller():
            e.get_controller().stop_movement()   # a teleported enemy would keep following its old path (chase only re-paths when idle)
        if yaw is not None:
            e.set_actor_rotation(unreal.Rotator(0, 0, yaw), True)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def wait_until(c, fn, timeout):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        yield
    return fn()


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 0")
    c.console("aegis.God 0")
    yield
    r1, r2, r3 = c.enemies[0], c.enemies[1], c.enemies[2]
    check("Three Rushers in the map, 150 health / 50 armor, AI controller + StateTree",
          len(c.enemies) == 3 and r1.get_health() == 150 and r1.get_armor() == 50
          and r1.get_controller() is not None and r1.get_controller().get_class().get_name() == "AegisAIController",
          "enemies %d health %.0f armor %.0f controller %s" % (len(c.enemies), r1.get_health(), r1.get_armor(),
                                                             r1.get_controller().get_class().get_name() if r1.get_controller() else None))

    # ---- 1. Detect -> run -> melee (0.5 s telegraph, 40 damage) ----
    c.put(r2, 2600, 2600)                              # the others out of the way (far corner, looking away)
    c.put(r3, 2900, 2600)
    c.put(r1, 2600, 0, 180)                            # open floor between Rusher_1 and the player
    c.put_player(1000, 0)                              # straight ahead, 16 m
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    yield
    d0 = r1.get_distance_to(c.pawn)
    seen = yield from wait_until(c, lambda: r1.get_controller().get_target() is not None, 4.0)   # GDD §4.9 meter: ~1.9 s at 16 m
    check("Rusher sees the player in its 70 degree cone at 16 m (detection meter fills first)", seen, "target %s, distance %.0f" % (r1.get_controller().get_target(), d0))
    tr = c.t(r1)
    hit_before = len(c.player_hits)
    ok = yield from wait_until(c, lambda: len(tr.strikes) > 0, 8.0)
    tele = tr.telegraphs[0] if tr.telegraphs else None
    strike = tr.strikes[0] if tr.strikes else None
    gap = (strike[0] - tele) if (tele is not None and strike) else -1
    check("Runs to the player and attacks", ok and r1.get_distance_to(c.pawn) < 300, "first strike after run, distance %.0f" % r1.get_distance_to(c.pawn))
    check("Telegraph 0.5 s before the hit", near(gap, 0.5, 0.05), "telegraph -> strike %.3f s" % gap)
    hits = c.player_hits[hit_before:]
    check("Melee hit = 40 damage to the player", strike is not None and strike[1] and len(hits) >= 1 and near(hits[0][1], 40.0, 0.01),
          "strike hit=%s, player damage %s" % (strike[1] if strike else None, [round(h[1], 1) for h in hits[:2]]))

    # ---- 2. Attack tokens: 3 Rushers, at most 2 attack ----
    c.console("aegis.God 1")
    c.put_player(0, -2000)
    c.put(r3, 400, -2300)
    c.put(r1, -400, -2300)
    c.put(r2, 0, -1600)
    for e in (r1, r2, r3):
        e.get_controller().set_target(c.pawn)
    max_holders, saw_waiting = 0, False
    t0 = c.now()
    track = []
    while c.now() - t0 < 5.0:
        if len(track) < 6 and c.now() - t0 > len(track):
            track.append([(round(e.get_actor_location().x), round(e.get_actor_location().y)) for e in (r2, r3)])
        holders = [e for e in (r1, r2, r3) if e.get_controller() and e.get_controller().has_attack_token()]
        max_holders = max(max_holders, len(holders))
        if len(holders) == 2 and any(not e.get_controller().has_attack_token() and e.get_distance_to(c.pawn) < 500 for e in (r1, r2, r3)):
            saw_waiting = True
        yield
    attackers = sum(1 for e in (r1, r2, r3) if len(c.t(e).telegraphs) > 0)
    check("Attack tokens: never more than 2 melee attackers", max_holders == 2 and saw_waiting,
          "max token holders %d, a third Rusher waited near the player: %s, Rushers that attacked %d; end: %s" % (max_holders, saw_waiting, attackers,
          [(round(e.get_distance_to(c.pawn)), e.get_controller().has_attack_token(), e.get_controller().get_target() is not None,
            round(e.get_velocity().length())) for e in (r1, r2, r3)]) + " track %s" % track)
    c.console("aegis.God 0")

    # ---- 3. Freeze ----
    c.console("aegis.AI.Freeze 1"); yield
    p0 = [e.get_actor_location() for e in (r1, r2, r3)]
    yield from wait(c, 1.0)
    moved = max((e.get_actor_location() - p).length() for e, p in zip((r1, r2, r3), p0))
    check("aegis.AI.Freeze 1: no enemy moves", moved < 1.0 and r1.get_controller().is_frozen(), "max move %.2f cm" % moved)

    # ---- 4. Glory stagger: below 20 % -> 3 s window -> back to 25 % ----
    for e in (r2, r3):
        c.put(e, 2600, 2600 + 300 * (e == r3))
    c.put(r1, 0, -2000)
    c.put_player(0, -2600, r1)
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r1, 160.0, unreal.GameplayTag(), None)
    h1 = r1.get_health()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r1, 20.0, unreal.GameplayTag(), None)
    tr = c.t(r1)
    check("160 + 20 damage: 40 -> 20 health (13 %) starts the glory stagger", near(h1, 40, 0.01) and r1.is_glory_staggered() and r1.get_health() == 20,
          "health after 160: %.1f, after 20: %.1f, glory staggered %s" % (h1, r1.get_health(), r1.is_glory_staggered()))
    c.console("aegis.AI.Freeze 0"); yield
    t0 = c.now()
    tele_before = len(tr.telegraphs)
    yield from wait_until(c, lambda: not r1.is_staggered(), 5.0)
    dt = c.now() - t0
    check("Glory stagger lasts 3.0 s, no attack meanwhile, then 25 % health (37.5)",
          near(dt, 3.0, 0.1) and len(tr.telegraphs) == tele_before and near(r1.get_health(), 37.5, 0.01),
          "%.2f s, attacks during %d, health %.1f" % (dt, len(tr.telegraphs) - tele_before, r1.get_health()))

    # ---- 5. Glory Kill ----
    c.console("aegis.AI.Freeze 1"); yield
    c.put(r1, 0, -2000)
    c.put_player(0, -2600, r1)
    ok_not_staggered = c.pawn.try_glory_kill()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r1, 10.0, unreal.GameplayTag(), None)   # 37.5 -> 27.5 (18 %)
    c.put_player(0, -2400, r1)                          # 400 cm away
    ok_far = c.pawn.try_glory_kill()
    check("No glory kill on a healthy enemy or from 4 m", not ok_not_staggered and not ok_far and r1.is_glory_killable(),
          "healthy: %s, 4 m: %s, killable now %s (health %.1f)" % (ok_not_staggered, ok_far, r1.is_glory_killable(), r1.get_health()))
    c.put_player(0, -2220, r1)                          # 220 cm away
    rot_before = c.pc.get_control_rotation()
    c.console("aegis.GloryKill.Force 0")                # head rip; without it the variation is random
    t0 = unreal.GameplayStatics.get_real_time_seconds(c.world)   # player clock = real time (hit-stops slow only the world)
    ok = c.pawn.try_glory_kill()
    c.console("aegis.GloryKill.Force -1")
    yield
    blocked = c.pawn.is_in_glory_kill()
    n = len(c.player_hits)
    unreal.AegisDamageLibrary.apply_damage(r2, c.pawn, 30.0, unreal.GameplayTag(), None)
    inv = len(c.player_hits) > n and c.player_hits[-1][2]
    yield from wait_until(c, lambda: len(c.glory_kills) > 0, 3.0)
    dt = unreal.GameplayStatics.get_real_time_seconds(c.world) - t0
    deaths = c.t(r1).deaths
    yield from wait(c, 0.3)   # the look direction blends back in 0.15 s (GDD §4.8)
    rot_after = c.pc.get_control_rotation()
    check("F at 2.2 m: glory kill (head rip) runs 2 - 2.9 s (slowed down in GDD 21.6), player invulnerable", ok and blocked and inv and 2.0 < dt < 2.9,   # + up to two polling frames
          "started %s, in progress %s, 30 dmg blocked %s, %.3f s" % (ok, blocked, inv, dt))
    check("Glory kill kills the enemy (kill type GloryKill), look direction restored",
          len(deaths) == 1 and deaths[0][1] == unreal.AegisKillType.GLORY_KILL and r1.is_dead()
          and near(rot_after.yaw, rot_before.yaw, 0.5) and not c.pawn.is_in_glory_kill(),
          "deaths %s, yaw %.1f -> %.1f" % ([str(d[1]) for d in deaths], rot_before.yaw, rot_after.yaw))
    c.console("aegis.AI.Freeze 0")

    # ---- 6. Slide kick: 15 damage, 0.6 s stagger ----
    c.console("aegis.God 1")
    c.console("aegis.AI.Freeze 1"); yield
    c.put(r2, 0, -1200)
    c.put(r3, 2600, 2900)
    c.put_player(0, -2200, r2)
    tr = c.t(r2)
    n_dmg, n_stag = len(tr.damage), len(tr.staggers)
    t0 = c.now()
    while c.now() - t0 < 0.6:                            # run up to full speed
        IS.inject_action(I + "IA_Move", 0.0, 1.0, 0.0)
        yield
    t0 = c.now()
    while len(tr.staggers) == n_stag and c.now() - t0 < 1.5:
        IS.inject_action(I + "IA_Move", 0.0, 1.0, 0.0)
        IS.inject_action(I + "IA_Slide", 1.0)
        yield
    kick = tr.damage[n_dmg:]
    stag = tr.staggers[n_stag:]
    check("Slide kick: 15 damage and 0.6 s stagger, once per slide", len(kick) == 1 and near(kick[0], 15.0, 0.01) and len(stag) == 1 and near(stag[0][1], 0.6, 0.001),
          "damage events %s, staggers %s" % ([round(k, 1) for k in kick], [(round(s[1], 2), s[2]) for s in stag]))
    c.console("aegis.AI.Freeze 0")
    t0 = c.now()
    yield from wait_until(c, lambda: not r2.is_staggered(), 2.0)
    check("Short stagger ends after 0.6 s", near(c.now() - t0, 0.6, 0.06), "%.3f s" % (c.now() - t0))

    # ---- 7. Landing shock wave: 40 centre -> 15 edge, 0.8 s stagger ----
    c.console("aegis.AI.Freeze 1"); yield
    c.put(r2, 0, -1000)
    c.put(r3, 300, -1100)
    c.put_player(0, -1100, None, z=1000)                # 9 m above the floor
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 90))
    t2, t3 = c.t(r2), c.t(r3)
    n2, n3 = len(t2.damage), len(t3.damage)
    yield from wait_until(c, lambda: len(t2.damage) > n2, 3.0)
    yield
    d2 = t2.damage[n2] if len(t2.damage) > n2 else None
    d3 = t3.damage[n3] if len(t3.damage) > n3 else None
    p = c.pawn.get_actor_location()
    # Not in GDD (Karahan 13.12.2026): the wave grows with the fall height - 900 cm gives power (900-600)/1800,
    # radius x lerp(1, 1.75, power), damage x lerp(1, 2, power). At 600 cm it is exactly the GDD 400 cm / 40 -> 15.
    cmc = c.pawn.get_movement_component()
    pw, rad = cmc.get_last_shockwave_power(), cmc.get_last_shockwave_radius()
    a2 = min(1.0, ((r2.get_actor_location().x - p.x) ** 2 + (r2.get_actor_location().y - p.y) ** 2) ** 0.5 / rad)
    a3 = min(1.0, ((r3.get_actor_location().x - p.x) ** 2 + (r3.get_actor_location().y - p.y) ** 2) ** 0.5 / rad)
    k = 1.0 + pw
    e2, e3 = (40 + (15 - 40) * a2) * k, (40 + (15 - 40) * a3) * k
    check("Shock wave damage falls from 40 (centre) to 15 (edge), scaled by the fall height (9 m)",
          d2 is not None and d3 is not None and near(d2, e2, 1.0) and near(d3, e3, 1.0) and d2 > d3 and abs(pw - 300.0 / 1800.0) < 0.02,
          "power %.3f radius %.0f, near %.1f (expected %.1f), far %.1f (expected %.1f)" % (pw, rad, d2 or -1, e2, d3 or -1, e3))
    check("Shock wave staggers 0.8 s", len(t2.staggers) > 0 and near(t2.staggers[-1][1], 0.8, 0.001), "stagger %s" % (t2.staggers[-1][1] if t2.staggers else None))
    c.console("aegis.AI.Freeze 0")
    c.console("aegis.God 0")

    # ---- 8. Normal death ----
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r3, 1000.0, unreal.GameplayTag(), None)
    yield
    d = c.t(r3).deaths
    dead_ok = len(d) == 1 and d[0][1] == unreal.AegisKillType.NORMAL and r3.is_dead()
    yield
    # Not in GDD (Karahan 13.12.2026): bodies stay CorpseLifeSpan (25 s) as ragdolls with gore; check the timer, not a 25 s wait.
    want = r3.get_enemy_data().corpse_life_span   # (a stealth kill may keep it longer)
    life = r3.get_life_span() if unreal.SystemLibrary.is_valid(r3) else -1
    check("Normal kill: died once, kill type Normal, body removed after CorpseLifeSpan", dead_ok and life > want - 0.5,
          "deaths %s, life span %.1f (want %.1f)" % ([str(x[1]) for x in d], life, want))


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
    builtins.aegis_enemy_results = RESULTS
    print("enemy test started ->", OUT)


run()
