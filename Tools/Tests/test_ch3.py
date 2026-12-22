# GDD §7.3 Chapter 3 "Crimson Temple" · PIE test for L_Ch3_CrimsonTemple (Tools/Env/build_ch3_crimson_temple.py).
# Content, start kit (Kodiak), the sand storm, sand pool, torches, patrol drone, shield dome, the L7 record, the mirror seal, the
# three-minute defence with the Sand Claw, the neural map, Haddad (dive, coolers, open cockpit, the end by hand), the vault with
# the Vektor and the boat scene up to the chapter exit.
# How to run: suite "ch3" in Tools/Tests/run_suites.py. Results: Saved/Tests/ch3_results.txt

import unreal, builtins, math, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
V = unreal.Vector
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "ch3_results.txt")
AS = unreal.AegisArenaState
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


class Ctx:
    def __init__(self):
        w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.world = w
        self.pc = unreal.GameplayStatics.get_player_controller(w, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.cmc = self.pawn.get_component_by_class(unreal.AegisCharacterMovementComponent)
        self.capsule = self.pawn.get_component_by_class(unreal.CapsuleComponent)
        self.labels = {}
        for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
            self.labels[a.get_actor_label()] = a

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def loc(self): return self.pawn.get_actor_location()
    def feet(self): return self.loc().z - self.capsule.get_scaled_capsule_half_height()
    def tap(self, action): IS.inject_action(I + action, 1.0)

    def move(self, x=0.0, y=1.0): IS.inject_action(I + "IA_Move", x, y, 0.0)

    def place(self, x, y, z_feet, yaw, pitch=0.0):
        self.pawn.set_actor_location(V(x, y, z_feet + self.capsule.get_scaled_capsule_half_height() + 2), False, True)
        self.cmc.stop_movement_immediately()
        self.pc.set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))

    def aim_at(self, target):
        cam = self.pc.player_camera_manager.get_camera_location()
        self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, target))

    def of(self, cls):
        return list(unreal.GameplayStatics.get_all_actors_of_class(self.world, cls))

    def find(self, part):
        return [a for l, a in self.labels.items() if part in l]

    def one(self, part):
        f = self.find(part)
        return f[0] if f else None

    def blocked(self, a, b):
        hit = unreal.SystemLibrary.line_trace_single(self.world, a, b, unreal.TraceTypeQuery.ECC_VISIBILITY, False,
                                                     [self.pawn] + self.of(unreal.AegisEnemyBase), unreal.DrawDebugTrace.NONE, True)
        return bool(hit and hit.to_tuple()[0])

    def hit(self, a, b, ignore=()):
        """What a line hits first: "actor (component) at x y z" or "nothing"."""
        h = unreal.SystemLibrary.line_trace_single(self.world, a, b, unreal.TraceTypeQuery.ECC_VISIBILITY, False, [self.pawn] + list(ignore), unreal.DrawDebugTrace.NONE, True)
        t = h.to_tuple() if h else None
        return "nothing" if not t or not t[0] else "%s (%s) at %.0f %.0f %.0f" % (t[9].get_actor_label() if t[9] else None, t[10].get_name() if t[10] else None, t[5].x, t[5].y, t[5].z)

    def weapons(self):
        return [str(n) for n in self.pawn.get_weapon_inventory().get_weapon_ids()]


def wait(c, seconds, each=None):
    t0 = c.now()
    while c.now() - t0 < seconds:
        if each: each()
        yield


def until(c, fn, timeout, each=None):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        if each: each()
        yield


def pulse_fire(c):
    """Semi-automatic weapons fire on a press: alternate pressed / released frames."""
    c.flip = not getattr(c, "flip", False)
    IS.inject_action(I + "IA_Fire", 1.0 if c.flip else 0.0)


def emre(c):
    e = c.of(unreal.AegisCompanion)
    return e[0] if e else None


def hack(c, terminal, stand):
    """Player and Emre next to a terminal; Emre hacks (enemies frozen so nothing blocks it)."""
    c.place(stand[0], stand[1], stand[2], 0)
    yield from wait(c, 0.3)
    c.console("aegis.Arena.Skip")             # a hold arena may start here: its enemies in Combat pause the hack (by design)
    yield from wait(c, 0.3)
    e = emre(c)
    if e:
        tl = terminal.get_actor_location()
        e.set_actor_location(V(tl.x - 150, tl.y, tl.z + 100), False, True)
    yield from until(c, lambda: terminal.is_done(), 8.0)
    if not terminal.is_done():
        RESULTS.append(("INFO", "hack not done at " + terminal.get_actor_label(), "blocked %s, progress %.2f, emre at %s"
                        % (terminal.is_blocked(), terminal.get_progress(), e and e.get_actor_location())))


# ------------------------------------------------------------------ scenarios
DMG = lambda c, t, d: unreal.AegisDamageLibrary.apply_damage(c.pawn, t, d, unreal.GameplayTag(), None)


def shoot_at(c, fn, seconds, stop):
    """Real shots with the weapon in hand at a point that may move."""
    def each():
        c.aim_at(fn()); pulse_fire(c)
    yield from until(c, stop, seconds, each)
    IS.inject_action(I + "IA_Fire", 0.0)


def s_content(c):
    yield
    n = lambda cls: len(c.of(cls))
    want = {"arenas": (n(unreal.AegisArenaDirector), 4), "checkpoints": (n(unreal.AegisCheckpoint), 8), "exit": (n(unreal.AegisChapterExit), 1), "mirrors": (n(unreal.AegisSunMirror), 3), "torches": (n(unreal.AegisTorch), 18),
            "drones": (n(unreal.AegisWatchDrone), 3), "scaffolds": (n(unreal.AegisPitScaffold), 4), "sand": (n(unreal.AegisQuicksand), 4), "weapon pickups": (n(unreal.AegisWeaponPickup), 2), "bench": (n(unreal.AegisWorkbench), 1),
            "storm": (n(unreal.AegisSandstorm), 1), "record": (n(unreal.AegisHoloRecord), 1), "defence": (n(unreal.AegisServerDefense), 1), "pit": (n(unreal.AegisDrillPit), 1), "vault": (n(unreal.AegisVault), 1), "boat": (n(unreal.AegisBoatScene), 1)}
    bad = {k: v for k, v in want.items() if v[0] != v[1]}
    check("Chapter 3 content: 4 arenas, 8 checkpoints, 3 mirrors, 18 torches, 3 drones, 4 scaffolds, vault, boat, exit", not bad, "wrong: %s" % bad if bad else "ok")
    ids = sorted((str(a.get_editor_property("checkpoint_id")), a.get_editor_property("chapter_start"), a.get_editor_property("boss_start")) for a in c.of(unreal.AegisCheckpoint))
    check("Checkpoint 1 starts the chapter, checkpoint 7 starts the boss", ids[0] == ("Ch3_CP01", True, False) and ids[-1] == ("Ch3_CP07", False, True), str(ids))
    def ground(a):   # height above the first surface seen from 9 m up; a point under the desert floor gives a big negative number
        l = a.get_actor_location(); h = unreal.SystemLibrary.line_trace_single(c.world, V(l.x, l.y, l.z + (1500 if l.x < 15000 else 200)), V(l.x, l.y, l.z - 900), unreal.TraceTypeQuery.ECC_VISIBILITY, True, [a, c.pawn], unreal.DrawDebugTrace.NONE, True)
        return round(l.z - h.to_tuple()[5].z) if h else -9999
    spots = {a.get_actor_label(): ground(a) for k in (unreal.PlayerStart, unreal.AegisCheckpoint, unreal.AegisWorkbench) for a in c.of(k) if "PIE" not in a.get_class().get_name()}
    low = {k: v for k, v in spots.items() if v < -15 or v > 160}
    check("Player start, bench and all checkpoints stand on free ground", not low and len(spots) == 9, "wrong: %s" % low if low else str(spots))
    check("The player begins on his feet in the camp, Emre beside him", c.feet() > 1150 and emre(c) is not None and emre(c).get_actor_location().z > 1150, "feet %.0f, Emre %s" % (c.feet(), emre(c) and round(emre(c).get_actor_location().z)))
    boss = c.one("Boss_Haddad")
    check("Haddad stands in the pit in the drill colossus (5500 hp)", boss is not None and boss.get_boss() is not None and abs(boss.get_max_health() - 5500) < 1, str(boss and boss.get_max_health()))
    check("GDD §7.3 lines are placed", n(unreal.AegisStoryTrigger) >= 10, "%d story triggers" % n(unreal.AegisStoryTrigger))
    d = [a for a in c.of(unreal.AegisDrillPit)][0]
    check("No enemy crowd at the start: at most 15 on the whole map, waves bring the rest", len([e for e in c.of(unreal.AegisEnemyBase)]) <= 15, "%d enemies" % len(c.of(unreal.AegisEnemyBase)))


def s_start(c):
    yield from wait(c, 0.5)
    check("The chapter gives the Kodiak at the start", "Kodiak" in c.weapons(), str(c.weapons()))
    air = unreal.AegisAirComponent.get(c.world)
    check("Desert air runs from the start", air is not None and air.get_editor_property("tuning").get_name() == "DA_Air_Ch3", str(air))


def s_storm(c):
    s = c.of(unreal.AegisSandstorm)[0]; fog = s.get_editor_property("fog").get_component_by_class(unreal.ExponentialHeightFogComponent); d0 = fog.get_editor_property("fog_density")
    c.console("aegis.God 1")                                                        # he stands still among the hunters
    c.place(8200, -600, 40, 0); yield from wait(c, 0.6)
    s.skip_to_next(); yield from wait(c, 0.4); st1 = str(s.get_state())
    s.skip_to_next(); yield from wait(c, 7.0)
    k, d1, h, st2 = s.get_strength(), fog.get_editor_property("fog_density"), s.get_hunters_sent(), str(s.get_state())
    check("The storm warns, then blows (10 m sight, thick fog)", k > 0.9 and d1 > d0 * 4, "state %s -> %s, strength %.2f, fog %.3f -> %.3f" % (st1, st2, k, d0, d1))
    yield from until(c, lambda: s.get_hunters_sent() > 0, 8.0)
    check("Sand Hunters come out of the storm", s.get_hunters_sent() > 0, "sent %d" % s.get_hunters_sent())
    s.skip_to_next(); yield from wait(c, 6.0)
    d2 = fog.get_editor_property("fog_density"); c.console("aegis.God 0")
    check("After the storm it clears again", s.get_strength() < 0.1 and abs(d2 - d0) < 0.01 and s.get_storms() >= 1, "strength %.2f, fog %.3f" % (s.get_strength(), d2))


def s_torch(c):
    c.console("aegis.AI.Freeze 1")
    t = min(c.of(unreal.AegisTorch), key=lambda a: a.get_distance_to(c.one("Torch_18300_1400"))); v = t.get_editor_property("volume"); l0 = v.get_editor_property("light_level")
    c.place(18700, 1400, 5, 180); yield from wait(c, 0.4)
    inv = c.pawn.get_weapon_inventory(); inv.equip_slot([str(x) for x in inv.get_weapon_ids()].index("Wraith")) if "Wraith" in c.weapons() else None
    yield from wait(c, 0.8)
    goal = t.get_actor_location() + V(8, 0, 20)
    yield from shoot_at(c, lambda: goal, 4.0, lambda: not t.is_lit())
    check("A shot puts a torch out and that part of the catacombs gets darker", not t.is_lit() and v.get_editor_property("light_level") < l0 - 0.03, "crouched %s, health %.0f, lit %s, level %.2f -> %.2f, weapon %s, player %s, aim hits %s" % (c.pawn.get_editor_property("is_crouched"), c.pawn.get_health() if hasattr(c.pawn, "get_health") else -1, t.is_lit(), l0, v.get_editor_property("light_level"), inv.get_current_weapon_id() if hasattr(inv, "get_current_weapon_id") else "?", c.loc(), c.hit(c.pc.player_camera_manager.get_camera_location(), goal)))
    c.console("aegis.AI.Freeze 0")


def s_drone(c):
    d = c.one("TombDrone_A"); d = [a for a in c.of(unreal.AegisWatchDrone) if "TombDrone_A" in a.get_actor_label() and "Route" not in a.get_actor_label()][0]
    def ahead():
        f = d.get_actor_location() + d.get_actor_forward_vector() * 420.0; c.place(f.x, max(1530, min(1820, f.y)), 5, 180)
    yield from until(c, lambda: d.get_calls() > 0, 6.0, ahead)
    check("The patrol drone sees the player in its cone and calls the guards", d.get_calls() > 0, "calls %d meter %.2f" % (d.get_calls(), d.get_meter()))
    yield from shoot_at(c, lambda: d.get_actor_location(), 5.0, lambda: d.is_down())
    check("One bullet brings the drone down", d.is_down(), str(d.is_down()))


def s_dome(c):
    p = c.one("DigPriest"); c.console("aegis.AI.Freeze 0")
    base = p.get_actor_location(); c.place(base.x - 1500, base.y, 60, 0); yield from wait(c, 0.4); p.set_target(c.pawn) if hasattr(p, "set_target") else None
    ab = p.get_component_by_class(unreal.AegisEnemyAbilityComponent)
    dome = lambda: [m for m in p.get_components_by_class(unreal.StaticMeshComponent) if "Dome" in m.get_name() and m.is_visible()]
    yield from until(c, lambda: dome(), 12.0)
    g = p.get_incoming_damage_multiplier() if hasattr(p, "get_incoming_damage_multiplier") else None
    q = p.get_actor_location(); c.place(q.x - 1300, q.y, 60, 0); yield from wait(c, 0.3)
    h0 = p.get_health(); DMG(c, p, 20.0); h1 = p.get_health()
    q = p.get_actor_location(); c.place(q.x - 200, q.y, 60, 0); yield from wait(c, 0.3)
    on = bool(dome()); h2 = p.get_health(); DMG(c, p, 20.0); h3 = p.get_health()
    check("The priest's dome stops shots from outside; inside it he can be hit", bool(on) and h1 >= h0 - 0.5 and h3 < h2 - 10, "dome %s outside %.0f->%.0f inside %.0f->%.0f" % (on, h0, h1, h2, h3))


def s_sand(c):
    q = c.one("SandPool"); at = q.get_actor_location()
    c.console("aegis.God 1"); c.place(at.x - 700, at.y, -60, 0); yield from wait(c, 0.35)
    r0 = V(c.loc().x - at.x, c.loc().y - at.y, 0).length(); pull = q.is_pulling_player(); yield from wait(c, 0.4)
    r1 = V(c.loc().x - at.x, c.loc().y - at.y, 0).length()
    check("The sand pool drags the player towards the drill", pull and r1 < r0 - 60, "pull %s, %.0f -> %.0f cm" % (pull, r0, r1))
    yield from until(c, lambda: q.get_core_hits() > 0, 5.0)
    check("The drill hits and throws the player out (no death trap)", q.get_core_hits() > 0, "hits %d" % q.get_core_hits())
    c.place(at.x - 760, at.y, 0, 180); yield from wait(c, 0.2); t0 = c.now()
    def jump():
        c.move(0, 1); c.k = getattr(c, "k", 0) + 1; IS.inject_action(I + "IA_Jump", 1.0 if (c.k // 12) % 2 == 0 else 0.0)
    out = lambda: V(c.loc().x - at.x, c.loc().y - at.y, 0).length() > 1100
    yield from until(c, out, 5.0, jump); IS.inject_action(I + "IA_Jump", 0.0)
    check("Jumping gets the player out of the sand", out(), "%.1f s" % (c.now() - t0)); c.console("aegis.God 0")


def s_record(c):
    r = c.of(unreal.AegisHoloRecord)[0]; c.place(25850, 1400, 5, 90); yield from wait(c, 0.5); early = r.is_played() if hasattr(r, "is_played") else r.has_played()
    c.place(25850, 1800, 5, 90); yield from wait(c, 0.8); p = r.is_playing(); yield from wait(c, 3.4)
    check("L7: the broken record plays for about 3 s when the player steps into the niche, then ends", not early and p and not r.is_playing(), "early %s, playing %s, after %s" % (early, p, r.is_playing()))


def s_mirrors(c):
    pz = c.of(unreal.AegisSunPuzzle)[0]; c.place(25600, -200, 5, 0); yield from wait(c, 0.5)
    ms = [c.one("SunMirror_%d" % i) for i in (1, 2, 3)]; used = []; trail = []
    for i, m in enumerate(ms[:2]):   # the player lights all three; the last one finds the seal by itself
        k = 0
        while k < 8 and not (pz.is_solved() or pz.get_lit_count() > i + 1):
            m.turn(); k += 1; yield from wait(c, 0.8); trail.append((i + 1, round(m.get_yaw()), pz.get_lit_count()))
        used.append(k)
    lit = pz.get_lit_count(); t0 = c.now(); yield from until(c, lambda: pz.is_solved(), 8.0)
    check("At 3 / 3 the last mirror turns to the seal by itself", lit == 3 and pz.is_solved(), "lit %d, solved after %.1f s, last yaw %d" % (lit, c.now() - t0, round(ms[2].get_yaw())))
    check("Three mirrors carry the sunlight to the seal", pz.is_solved(), "turns %s lit %d, yaws %s, trail %s, 1-2 %s, 2-3 %s" % (used, pz.get_lit_count(), [round(m.get_yaw()) for m in ms], trail, c.hit(ms[0].get_disc(), ms[1].get_disc(), [ms[0]]), c.hit(ms[1].get_disc(), ms[2].get_disc(), [ms[1]])))
    yield from until(c, lambda: pz.is_open(), 9.0); yield from wait(c, 0.3)
    check("The seal opens and the way into the server temple is free", pz.is_open() and not c.blocked(V(26800, 0, 150), V(27400, 0, 150)), "open %s" % pz.is_open())


def s_defence(c):
    # The enemies of the mirror court may have put the player down: Emre has to pick him up first, and quickly.
    a = c.pawn.get_component_by_class(unreal.AegisPlayerAssistComponent)
    if a.is_downed():
        c.console("aegis.God 1"); t1 = c.now(); yield from until(c, lambda: not a.is_downed(), 20.0)
        check("Emre picks the downed player up without standing around", not a.is_downed() and c.now() - t1 < 12.0, "%.1f s" % (c.now() - t1))
    d = c.of(unreal.AegisServerDefense)[0]; term = c.one("Z4_ServerTerminal"); c.console("aegis.God 1"); c.console("aegis.AI.Freeze 1")
    # The worst case: Emre is left behind in the canyon camp and an enemy fights next to the terminal. The chapter must go on by itself.
    foe = [e for e in c.of(unreal.AegisEnemyBase) if not e.is_dead() and not e.get_boss()][0]; back = foe.get_actor_location()
    foe.set_actor_location(term.get_actor_location() + V(-600, 500, 100), False, True); foe.get_detection().force_combat() if hasattr(foe.get_detection(), "force_combat") else unreal.AegisDamageLibrary.apply_damage(c.pawn, foe, 1.0, unreal.GameplayTag(), None)
    c.place(29250, 150, 5, 0); emre(c).set_actor_location(V(1500, 0, 200), False, True); t0 = c.now()
    yield from until(c, lambda: term.is_hacking(), 25.0); there = c.now() - t0; blocked = term.is_blocked()
    yield from until(c, lambda: d.is_running(), 30.0)
    check("Emre comes to the terminal from anywhere and hacks on, slower, with an enemy next to it", d.is_running() and there < 12.0, "hacking after %.1f s, slowed by the enemy %s, done after %.1f s" % (there, blocked, c.now() - t0))
    foe.set_actor_location(back, False, True)
    ar = c.one("Siege_Director")
    near = [(e.get_name(), round(e.get_distance_to(term) / 100.0)) for e in c.of(unreal.AegisEnemyBase) if not e.is_dead() and e.get_distance_to(term) < 4000.0]
    check("Emre's hack starts the download and the siege", d.is_running() and ar.get_state() == AS.ACTIVE, "running %s arena %s, emre %s, %.0f cm from the terminal, player %s, enemies near %s"
          % (d.is_running(), ar.get_state(), emre(c).get_actor_location().to_tuple(), emre(c).get_distance_to(term), c.pawn.get_actor_location().to_tuple(), near))
    p0 = d.get_progress(); yield from wait(c, 2.0); p1 = d.get_progress()
    check("The download takes three minutes", 0.007 < p1 - p0 < 0.016, "%.4f in 2 s" % (p1 - p0))
    tw = c.of(unreal.AegisServerTower)[0]; en = [e for e in c.of(unreal.AegisEnemyBase) if not e.is_dead()][0]
    tw.take_enemy_fire(10.0, en.get_actor_location()); yield from wait(c, 0.2); ps = d.is_paused(); a = d.get_progress(); yield from wait(c, 1.0); b = d.get_progress()
    check("Enemy fire on the tower stops the download for a moment", ps and b - a < 0.001, "paused %s, +%.4f" % (ps, b - a))
    d.set_seconds(119.0); yield from wait(c, 4.0)
    check("At minute two the Sand Claw comes out of the floor", d.is_elite_out(), str(d.is_elite_out()))
    alive = [e for e in c.of(unreal.AegisEnemyBase) if not e.is_dead() and 27000 < e.get_actor_location().x < 33300]
    check("The hall is never overrun (at most 10 at once)", len(alive) <= 10, "%d alive" % len(alive))
    d.set_seconds(178.5); yield from until(c, lambda: d.is_done(), 8.0); yield from wait(c, 2.0)
    left = [e for e in c.of(unreal.AegisEnemyBase) if not e.is_dead() and 27000 < e.get_actor_location().x < 33300]
    door = not c.blocked(V(33000, 0, 150), V(33500, 0, 150))
    check("At 100 % the pulse kills what is left and the records open", d.is_done() and not left and door, "done %s, left %d, door open %s" % (d.is_done(), len(left), door))
    c.place(33900, 200, 5, -20); yield from wait(c, 3.0); m = c.one("NeuralMap")
    check("The neural map lights up over the table", m.map.is_visible() and m.get_component_by_class(unreal.PointLightComponent).intensity > 1.0, "light %.1f" % m.get_component_by_class(unreal.PointLightComponent).intensity)
    c.console("aegis.AI.Freeze 0")


def s_pit(c):
    pit = c.of(unreal.AegisDrillPit)[0]; boss = c.one("Boss_Haddad"); bc = boss.get_boss(); D = unreal.AegisDiveState
    c.console("aegis.God 1"); c.place(38200, 0, 20, 0)
    yield from until(c, lambda: bc.is_engaged(), 10.0); yield from wait(c, 1.5)
    check("The fight starts and the door closes behind the player", bc.is_engaged() and c.blocked(V(36300, 0, 150), V(35300, 0, 150)), "engaged %s" % bc.is_engaged())
    p0 = boss.get_actor_location(); yield from wait(c, 6.0); mv = boss.get_actor_location().distance(p0) if hasattr(p0, "distance") else (boss.get_actor_location() - p0).length()
    check("The colossus moves and fights (not stuck)", mv > 150, "%.0f cm in 6 s" % mv)
    def to(share):
        for _ in range(40):
            left = boss.get_health() - share * boss.get_max_health()
            if left <= 1: break
            h = boss.get_health(); DMG(c, boss, min(left, 60.0)); k = (h - boss.get_health()) / min(left, 60.0)      # measure what one point does (gates, armour, bonus)
            if k > 0.01 and left > 60.0: DMG(c, boss, (left - 60.0 * k) / k)
            yield from wait(c, 0.1)
    yield from to(0.60); yield from wait(c, 4.0)
    check("Phase 2 at 66 %", bc.get_phase_index() == 1, "phase %d, health %.0f" % (bc.get_phase_index(), boss.get_health()))
    sc = min(c.of(unreal.AegisPitScaffold), key=lambda a: a.get_distance_to(c.pawn)); l = sc.get_actor_location(); c.place(l.x, l.y, 700, 0); yield from wait(c, 0.6)
    up = c.feet()
    pit.dive_now(); yield from until(c, lambda: pit.get_dive() == D.WAVE, 14.0, lambda: pit.dive_now())
    check("He dives under the sand", pit.get_dive() == D.WAVE and pit.get_dives() >= 1, "dive %s, dives %d" % (pit.get_dive(), pit.get_dives()))
    yield from until(c, lambda: pit.get_dive() == D.SURFACE, 16.0); yield from wait(c, 0.4)
    check("The dune follows the player up to the scaffold and brings it down", up > 250 and sc.is_down(), "player %.0f cm up, scaffold down %s" % (up, sc.is_down()))
    cool = pit.get_coolers(); op = pit.are_coolers_open()
    check("Two coolers on his back open when he comes up", op and len(cool) == 2, "open %s, %d" % (op, len(cool)))
    h0 = boss.get_health(); [x.apply_break_damage(1000.0, c.loc(), 1.0) for x in cool]; yield from wait(c, 0.6)
    check("Both coolers burst and cost him health", pit.get_coolers_burst() >= 2 and boss.get_health() < h0 - 300, "burst %d, health %.0f -> %.0f" % (pit.get_coolers_burst(), h0, boss.get_health()))
    c.place(l.x, l.y, 20, 0)
    yield from to(0.30); yield from wait(c, 4.5)
    check("Phase 3: the middle turns to quicksand and the cockpit is open", pit.is_sand_big() and pit.is_cockpit_open(), "big %s cockpit %s phase %d" % (pit.is_sand_big(), pit.is_cockpit_open(), bc.get_phase_index()))
    for _ in range(200):
        if boss.is_dead() or bc.is_defeated(): break
        DMG(c, boss, 1.0e6); yield from wait(c, 0.05)
    yield from until(c, lambda: pit.get_pilot() is not None, 9.0); p = pit.get_pilot(); yield from wait(c, 0.8)
    check("Haddad crawls out of the wreck", p is not None and not p.is_dead(), str(p))
    if p:
        q = p.get_actor_location(); c.place(q.x + 130, q.y, max(q.z - 90, 5), 180); yield from wait(c, 0.4); c.aim_at(p.get_actor_location())
        def grab():
            c.aim_at(p.get_actor_location()); c.g = getattr(c, "g", 0) + 1; IS.inject_action(I + "IA_Execute", 1.0 if (c.g // 8) % 2 == 0 else 0.0)
        yield from until(c, lambda: p.is_dead(), 9.0, grab)
        check("He is silenced by hand (execution)", p.is_dead(), "dead %s" % p.is_dead())
        if not p.is_dead(): DMG(c, p, 1.0e6)
    yield from until(c, lambda: pit.is_over(), 6.0); yield from wait(c, 5.0)
    check("The way to the vault opens", pit.is_over() and not c.blocked(V(44500, 0, 150), V(45300, 0, 150)), "over %s, in the way: %s" % (pit.is_over(), c.hit(V(44500, 0, 150), V(45300, 0, 150))))


def s_vault(c):
    v = c.of(unreal.AegisVault)[0]; w = c.one("Weapon_Vektor"); had = "Vektor" in c.weapons()
    c.place(45600, 0, 5, 0); emre(c).set_actor_location(V(45700, 150, 110), False, True)
    yield from until(c, lambda: v.is_open(), 14.0)
    check("Emre opens the prototype vault", v.is_open(), str(v.is_open()))
    c.place(46080, 0, 5, 0); yield from until(c, lambda: "Vektor" in c.weapons(), 6.0, lambda: c.move(0, 1))
    check("The Vektor is taken out of the vault", not had and "Vektor" in c.weapons(), str(c.weapons()))


def s_boat(c):
    b = c.of(unreal.AegisBoatScene)[0]; ex = c.of(unreal.AegisChapterExit)[0]
    yield from until(c, lambda: b.is_running(), 14.0); yield from wait(c, 4.0)
    cam = c.pc.player_camera_manager.get_camera_location()
    check("The night boat scene plays (camera on the boat, no player control)", b.is_running() and cam.x < -200000, "running %s, camera %s" % (b.is_running(), cam))
    ui = unreal.AegisInGameUISubsystem.get(c.world); t0 = c.now()
    yield from until(c, lambda: b.is_done(), 90.0)
    check("The scene ends by itself and closes the chapter", b.is_done(), "%.0f s" % (c.now() - t0))


SCENARIOS = [s_content, s_start, s_storm, s_torch, s_drone, s_dome, s_sand, s_record, s_mirrors, s_defence, s_pit, s_vault, s_boat]
_only = getattr(builtins, "aegis_ch3_only", None)
if _only: SCENARIOS = [s for s in SCENARIOS if s.__name__[2:] in _only]


def scenario(c):
    yield
    for s in SCENARIOS:
        try:
            yield from s(c)
        except Exception:
            import traceback
            RESULTS.append(("FAIL", s.__name__ + " crashed", traceback.format_exc().replace("\n", " | ")))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.God 0")
        c.console("aegis.AI.Freeze 0")
        unreal.PerformanceService.set_background_throttling(True)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines = ["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, sum(1 for r in RESULTS if r[0] == "FAIL"))]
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
    builtins.aegis_ch3_results = RESULTS
    print("ch3 test started ->", OUT)


run()
