# GDD §7.3 Chapter 3 "Crimson Temple" · PIE test for L_Ch3_CrimsonTemple (Tools/Env/build_ch3_crimson_temple.py).
# Content, start kit (Kodiak), the sand storm, sand pool, torches, patrol drone, shield dome, the L7 record, the mirror seal, the
# three-minute defence with the Sand Claw, the neural map, KOLOS (every attack and its answer, core, supplies, phases, the fall), the vault with
# the Vektor and the boat scene up to the chapter exit.
# How to run: suite "ch3" (or "kolos") in Tools/Tests/run_suites.py. Results: Saved/Tests/ch3_results.txt

import unreal, builtins, math, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
V = unreal.Vector
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
NAME = globals().get("SUITE", "ch3")                       # "kolos" = only the boss and the vault
OUT = os.path.join(PROJECT, "Saved", "Tests", NAME + "_results.txt")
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
            "drones": (n(unreal.AegisWatchDrone), 3), "scaffolds": (n(unreal.AegisPitScaffold), 4), "sand": (n(unreal.AegisQuicksand), 2), "weapon pickups": (n(unreal.AegisWeaponPickup), 2), "bench": (n(unreal.AegisWorkbench), 1),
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
    boss = c.one("Boss_Kolos")
    check("KOLOS sleeps in the chasm behind the pit", boss is not None and boss.get_boss() is not None and not boss.is_awake() and boss.get_move() == "Dormant", str(boss and (boss.get_move(), boss.get_max_health())))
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
    pz = c.of(unreal.AegisSunPuzzle)[0]; c.place(24600, -300, 5, 0); yield from wait(c, 0.5)
    ms = [c.one("SunMirror_%d" % i) for i in (1, 2, 3)]; a, b = [c.one("SunEye_" + k) for k in "AB"]; D = lambda m: m.get_disc(); eye = lambda e: e.get_actor_location(); seal = pz.get_actor_location()
    check("Only the first mirror stands there at the start", ms[0].is_up() and not ms[1].is_up() and not ms[2].is_up() and pz.get_lit_count() == 1, "up %s" % [m.is_up() for m in ms])
    ms[0].send_to(eye(b)); yield from wait(c, 3.5); ms[0].send_to(seal); yield from wait(c, 3.5)
    check("No short cut: eye B and the seal take no light from the first mirror", not b.is_burning() and not pz.is_solved(), "B %s, seal %s" % (b.is_burning(), pz.is_solved()))
    ms[0].send_to(eye(a)); yield from until(c, lambda: a.is_burning(), 7.0); yield from until(c, lambda: ms[1].is_up(), 5.0)
    check("The first eye burns and wakes the second mirror", a.is_burning() and ms[1].is_up(), "charge %.2f, up %s" % (a.get_charge(), ms[1].is_up()))
    ms[0].send_to(D(ms[1])); yield from until(c, lambda: ms[1].is_lit(), 6.0); yield from wait(c, 0.4); ms[1].send_to(eye(b)); yield from until(c, lambda: b.is_burning(), 7.0); yield from until(c, lambda: ms[2].is_up(), 5.0)
    check("Thrown back by the second mirror the light reaches the second eye", b.is_burning() and ms[2].is_up(), "lit %s, charge %.2f" % (ms[1].is_lit(), b.get_charge()))
    ms[1].send_to(D(ms[2])); yield from until(c, lambda: ms[2].is_lit(), 6.0); yield from wait(c, 0.4); ms[2].send_to(seal); yield from until(c, lambda: pz.is_solved(), 8.0)
    check("Three mirrors carry the sunlight to the seal", pz.is_solved(), "lit %d, yaws %s" % (pz.get_lit_count(), [round(m.get_yaw()) for m in ms]))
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
    """GDD 21.9 KOLOS: every attack hits who stands still and misses who answers it the right way; core, supplies, phases, the end."""
    pit = c.of(unreal.AegisDrillPit)[0]; k = c.one("Boss_Kolos"); bc = k.get_boss(); CX = 40300.0
    c.console("aegis.God 1"); c.place(38900, 0, 20, 0); hits = k.get_hits_on_player
    yield from until(c, lambda: k.is_awake() and bc.is_engaged(), 60.0); yield from wait(c, 1.5)
    check("The colossus wakes and the door closes behind the player", k.is_awake() and c.blocked(V(36300, 0, 150), V(35300, 0, 150)), "awake %s" % k.is_awake())
    m = unreal.AegisScriptedMusicSubsystem.get(c.world); song = m.get_sound()
    check("His own battle music plays, the chapter music is quiet", m.is_holding() and song is not None and "Battle" in song.get_name(), str(song and song.get_name()))

    def attack(name, answer=None, x=38900, y=0, tail=1.2):
        """Runs one move against a player at x, y; answer(t) runs every frame with the time of the move. Returns the hits."""
        k.force_move("Idle"); c.place(x, y, 5, 0); yield from wait(c, 1.3); h0 = hits(); assert k.force_move(name); c.done = set()
        t0 = c.now(); idle = lambda: k.get_move() != name
        while not idle() and c.now() - t0 < 9:
            if answer: answer(k.get_move_time())
            yield
        yield from wait(c, tail); c.hit_n = hits() - h0

    def once(key, fn):
        if key not in c.done: c.done.add(key); fn()
    def jump_ring(centre_t):
        """Jump when a ring is about to arrive."""
        def f(t):
            at = k.get_target_point(); d = math.hypot(c.loc().x - at.x, c.loc().y - at.y); arrive = centre_t + d / ring_speed
            if abs(t - (arrive - .16)) < .05: once("j", lambda: c.tap("IA_Jump"))
        return f
    ring_speed = k.get_editor_property("data").get_editor_property("ring_speed")
    out = lambda t, a=0.85, b=1.55: c.move(0.0, -1.0) if a < t < b else None      # walk away from the mark
    yield from attack("Punch"); check("Punch hits who stands on the mark", c.hit_n >= 1, "%d hits" % c.hit_n)
    yield from attack("Rock"); check("Rock hits who stands on the mark", c.hit_n >= 1, "%d hits" % c.hit_n)
    yield from attack("Rock", lambda t: c.move(1.0, 0.0) if t > 1.0 else None); check("Rock misses who keeps running", c.hit_n == 0, "%d hits" % c.hit_n)
    yield from attack("Double"); check("Both fists hit who stands still", c.hit_n >= 2, "%d hits" % c.hit_n)
    for n, val in (("SweepHigh", 1), ("SweepLow", 0)):
        yield from attack(n, None, 39700); check(n + " hits who stands still", c.hit_n == 1, "%d hits" % c.hit_n)
    # the arm passes the player when the hand crosses their line; the answer starts shortly before
    def duck(t): IS.inject_action(I + "IA_Slide", 1.0 if 1.45 < t < 2.5 else 0.0)
    yield from attack("SweepHigh", duck, 39700); IS.inject_action(I + "IA_Slide", 0.0); check("SweepHigh misses who ducks or slides", c.hit_n == 0, "%d hits" % c.hit_n)
    best = 9
    for start in (1.55, 1.68, 1.42):
        def dj(t, s=start):
            if t > s: once("a", lambda: c.tap("IA_Jump"))
            if t > s + .26: once("b", lambda: c.tap("IA_Jump"))
        yield from attack("SweepLow", dj, 39700); best = min(best, c.hit_n)
        if best == 0: break
    check("SweepLow misses a double jump", best == 0, "%d hits (start %.2f s)" % (best, start))
    yield from attack("Beam"); check("The eye beam burns who stands still", c.hit_n >= 2, "%d hits" % c.hit_n); burnt = c.hit_n
    def circle(t):
        l = c.loc(); a = math.atan2(l.y, l.x - CX) + .3; q = V(CX + 2100 * math.cos(a), 2100 * math.sin(a), l.z)
        c.pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=math.degrees(math.atan2(q.y - l.y, q.x - l.x)))); c.move(0.0, 1.0)
    yield from attack("Beam", circle, CX - 2100, 0); check("The eye beam loses who runs", c.hit_n <= max(1, burnt // 3), "%d hits against %d" % (c.hit_n, burnt))

    # the core
    k.force_move("CoreOut"); yield from until(c, lambda: k.get_move() == "CoreHold", 5.0); t0 = c.now(); k.release_brain()
    check("Too hot: the core stands out of his back", k.is_core_open() and k.get_core().z > k.get_face().z - 200, "core %.0f, face %.0f" % (k.get_core().z, k.get_face().z))
    def sees(x, y):
        a = V(x, y, 170); q = k.get_core(); h = unreal.SystemLibrary.line_trace_single(c.world, a, a + (q - a) * 1.1, unreal.TraceTypeQuery.ECC_VISIBILITY, True, [c.pawn, emre(c)], unreal.DrawDebugTrace.NONE, True)
        t = h.to_tuple() if h else None; return bool(t and t[0] and t[10] and t[10].component_has_tag("KolosCore"))
    spots = [(x, y) for x in (36700, 37700, 38700, 39700, 40500, 41200) for y in (-2200, -1100, 0, 1100, 2200)]; blind = [q for q in spots if not sees(*q)]; seen = len(blind) <= 9
    check("The core can be hit from almost everywhere in the pit", seen, "hidden from %d of %d: %s" % (len(blind), len(spots), blind))
    yield from until(c, lambda: not k.is_core_open(), 14.0); check("Untouched it goes back in after 10 s", 8.5 < c.now() - t0 < 12.0 and seen, "%.1f s, in sight %s" % (c.now() - t0, seen))
    k.force_move("CoreOut"); yield from until(c, lambda: k.get_move() == "CoreHold", 5.0); k.release_brain(); n0 = k.get_core_hits(); hp = k.get_health()
    yield from shoot_at(c, k.get_core, 6.0, lambda: k.get_core_hits() > n0); t0 = c.now()
    check("Shots reach the core and hurt him", k.get_core_hits() > n0 and k.get_health() < hp, "core hits %d, health %.0f -> %.0f" % (k.get_core_hits() - n0, hp, k.get_health()))
    yield from until(c, lambda: not k.is_core_open(), 9.0); check("After the first hit it goes back in after 5 s", 4.0 < c.now() - t0 < 6.6, "%.1f s" % (c.now() - t0))

    # supplies and phases
    k.hold_brain(); d0 = k.get_drop_count(); full = k.get_max_health(); inv = c.pawn.get_weapon_inventory()
    for _ in range(12): DMG(c, k, full * .02 / max(.01, bc.get_damage_gate() or 1)); yield from wait(c, .5)
    d1 = k.get_drop_count() - d0; check("Damage gives supplies, but not in a stream", 1 <= d1 <= 3, "%d drops for %.0f %% in 6 s" % (d1, 100 * (hp - k.get_health()) / full))
    k.release_brain()
    for i, share in ((1, .62), (2, .30)):
        for _ in range(40):
            left = k.get_health() - share * full
            if left <= 1: break
            DMG(c, k, left); yield from wait(c, .1)
        yield from until(c, lambda: k.get_move() == "Rage", 8.0); check("Phase %d: he rages" % (i + 1), bc.get_phase_index() == i and k.get_move() == "Rage", "phase %d, %s, health %.0f" % (bc.get_phase_index(), k.get_move(), k.get_health()))
        yield from until(c, lambda: k.get_move() != "Rage", 8.0)
    n = k.get_attacks_done(); yield from wait(c, 14.0); check("He keeps attacking on his own", k.get_attacks_done() - n >= 2, "%d attacks in 14 s" % (k.get_attacks_done() - n))
    for _ in range(100):
        if k.is_falling() or k.is_dead(): break
        DMG(c, k, 1.0e6); yield from wait(c, .05)
    check("The end is a scene: he falls into the abyss", k.is_falling() or k.is_dead(), "falling %s dead %s" % (k.is_falling(), k.is_dead()))
    yield from until(c, lambda: pit.is_over(), 16.0); yield from wait(c, 5.0)
    check("The way to the vault opens in the north", pit.is_over() and not c.blocked(V(CX, 4200, 150), V(CX, 5000, 150)), "over %s, in the way: %s" % (pit.is_over(), c.hit(V(CX, 4200, 150), V(CX, 5000, 150))))


def s_vault(c):
    v = c.of(unreal.AegisVault)[0]; w = c.one("Weapon_Vektor"); had = "Vektor" in c.weapons(); X = 40300
    c.place(X, 5300, 5, 90); emre(c).set_actor_location(V(X - 150, 5400, 110), False, True)
    yield from until(c, lambda: v.is_open(), 14.0)
    check("Emre opens the prototype vault", v.is_open(), str(v.is_open()))
    c.place(X, 5780, 5, 90); yield from until(c, lambda: "Vektor" in c.weapons(), 6.0, lambda: c.move(0, 1))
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
_only = ("pit", "vault") if NAME == "kolos" else getattr(builtins, "aegis_ch3_only", None)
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
