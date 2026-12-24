# GDD §18.1 Emre companion 2.0 (+ §4.6 Overdrive) · PIE test on L_Test_Movement (TestEmre / TestHack placed by Tools/Env/build_emre.py).
# Checks the §18.1 test criteria: armed Emre kills and stays out of the aim cone, supply lock with zero damage taken,
# downed -> EMP stun + push -> revive at 50 %, second fall inside the 300 s cooldown is a normal death; hack slows, never stops.
# Run via run_suites ("emre"). Results: Saved/Tests/emre_results.txt
import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "emre_results.txt")
RESULTS = []
STATE = {}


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


def wait_until(c, fn, timeout):
    t0 = c.now()
    while c.now() - t0 < timeout:
        if fn():
            return
        yield


def emre_lines(c):
    sub = unreal.AegisSubtitleSubsystem.get(c.world)
    return [(str(l.speaker), str(l.text)) for l in sub.get_history()]


def look_at(c, where):
    rot = unreal.MathLibrary.find_look_at_rotation(c.pawn.get_actor_location() + V(0, 0, 60), where)
    c.pc.set_control_rotation(rot)


def park(e):
    e.set_actor_location(V(-2800, -2500, 92), False, True)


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
    STATE["emre"] = em
    assist = c.pawn.get_assist()
    check("Player has the assist component", assist is not None, "")
    enemies = [e for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase)]
    rushers = [e for e in enemies if "Rusher" in e.get_name()]
    check("Test level has Rushers", len(rushers) >= 2, str([e.get_name() for e in enemies]))
    if len(rushers) < 2:
        return
    sub = unreal.AegisSubtitleSubsystem.get(c.world)
    sub.clear_history()
    for h0 in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisHackTerminal):
        h0.set_actor_location(V(-1000, -2500, 50), False, True)
    for e in enemies:
        park(e)
    c.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    em.set_actor_location(V(-3000, 2900, 100), False, True)
    em.set_editor_property("following", True)
    em.set_editor_property("help_in_combat", True)
    yield from wait(c, 0.5)

    # ---- armed ----
    gun = em.get_gun()
    check("Emre holds a visible gun", gun.get_editor_property("static_mesh") is not None and gun.is_visible(), str(gun.get_editor_property("static_mesh")))
    hand = em.get_editor_property("mesh").get_socket_location("hand_r")
    mz = em.get_muzzle_location()
    check("Muzzle is in front of his hand (< 75 cm)", (mz - hand).length() < 75.0, "%.1f cm" % (mz - hand).length())
    hit = unreal.SystemLibrary.line_trace_single(c.world, em.get_actor_location() + V(-300, 0, 0), em.get_actor_location() + V(300, 0, 0),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    check("Shots and traces pass through Emre", not hit, str(hit))

    # ---- GDD 21.7: walks, runs and does not skate ----
    body = em.get_body()
    check("Emre has the locomotion animation", body is not None, str(em.mesh.get_anim_instance()))
    ai = em.get_controller()
    em.set_editor_property("following", False)
    em.set_actor_location(V(-1900, 2300, 92), False, True)
    ai.move_to_location(V(400, 2300, 90), 5, False, False, False, True, None, True)
    last, slide, face, t_last = {}, [], [], c.now()
    t0 = c.now()
    while c.now() - t0 < 2.6:
        yield
        now, d = c.now(), {}
        vel = em.get_velocity()
        for s in ("ball_l", "ball_r"):
            q = em.mesh.get_socket_location(s)
            if s in last and now > t_last:
                d[s] = ((q.x - last[s].x) ** 2 + (q.y - last[s].y) ** 2) ** 0.5 / (now - t_last)
            last[s] = q
        t_last = now
        if len(d) == 2 and vel.length() > 250:
            slide.append(min(d.values()) / vel.length())
            f = em.get_actor_forward_vector()
            face.append((f.x * vel.x + f.y * vel.y) / vel.length())
    slide.sort()
    mid = slide[len(slide) // 2] if slide else 9.0
    check("The planted foot stands still while he runs", len(slide) > 20 and mid < 0.35, "median %.0f %% of his speed over %d frames" % (mid * 100, len(slide)))
    check("He looks where he runs", face and min(face[len(face) // 3:]) > 0.9, "%.2f" % (min(face[len(face) // 3:]) if face else 0))
    em.set_editor_property("following", True)
    em.set_actor_location(V(-3000, 2900, 100), False, True)
    em.reset_task() if hasattr(em, "reset_task") else None

    # ---- following outside the aim line ----
    c.console("aegis.AI.Freeze 0")
    yield from wait(c, 5.0)
    d = em.get_distance_to(c.pawn)
    check("Emre follows within 100..900 cm", 100 < d < 900, "%.0f cm" % d)

    # ---- real combat: kills, never in the aim cone > 1 s ----
    r1 = rushers[0]
    r1.get_movement_component().disable_movement()
    r1.set_actor_location(V(-1600, 2500, 92), False, True)
    yield
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r1, 1.0, unreal.GameplayTag(), None)   # hit -> instant Combat
    mx = r1.get_max_health()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r1, max(0.0, r1.get_health() - 30.0), unreal.GameplayTag(), None)
    look_at(c, r1.get_actor_location())
    hud = c.pc.get_hud()
    em.mark_enemy(r1)
    yield from wait(c, 0.3)
    check("The enemy he warns about is marked", em.get_marked_enemy() == r1 and hud.get_editor_property("last_companion_mark") == 1, "mark %s, %.1f s left" % (hud.get_editor_property("last_companion_mark"), em.get_mark_left()))
    rot = c.pc.get_control_rotation()
    c.pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=rot.yaw + 150))
    yield from wait(c, 0.2)
    check("Off the screen an arrow points to it", hud.get_editor_property("last_companion_mark") == 2, "%s" % hud.get_editor_property("last_companion_mark"))
    c.pc.set_control_rotation(rot)
    em.reset_cooldowns()
    shots0, kills0 = em.get_support_shots(), em.get_kills()
    STATE["combat_t0"] = c.now()
    yield from wait_until(c, lambda: r1.is_dead(), 20.0)
    check("Emre fires bursts in combat", em.get_support_shots() > shots0, "%d shots, %d hit" % (em.get_support_shots() - shots0, em.get_shots_hit()))
    check("Emre kills an enemy", em.get_kills() > kills0 and r1.is_dead(), "kills %d, hp %.0f/%.0f, %.1f s" % (em.get_kills() - kills0, r1.get_health(), mx, c.now() - STATE["combat_t0"]))
    check("Never longer than 1 s inside the aim cone", em.get_longest_aim_line_time() <= 1.0, "%.2f s" % em.get_longest_aim_line_time())
    ls = [t for s, t in emre_lines(c) if s == "Emre"]
    # 24.12.2026 (Nebil): he only speaks to mark an enemy, to help the player and in the story.
    check("No chatter in a plain fight (kills, reloads, crouching)", len(ls) == 0, str(ls[:3]))

    # ---- a dangerous enemy: he calls it out and marks it ----
    c.console("aegis.AI.Freeze 1")
    cls = unreal.load_asset("/Game/Aegis/Characters/Enemies/GlassCannon/BP_Enemy_GlassCannon").generated_class()
    calls0, gc = em.get_callout_count(), None
    for side in (0.0, 45.0, -45.0):                                         # his lines name a direction: one of these fits
        a = c.pc.get_control_rotation().yaw + side
        d = unreal.MathLibrary.get_forward_vector(unreal.Rotator(roll=0, pitch=0, yaw=a))
        em.set_actor_location(c.pawn.get_actor_location() + d * 200, False, True)
        gc = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, cls, c.pawn.get_actor_location() + d * 900, unreal.Rotator(roll=0, pitch=0, yaw=a + 180))
        em.reset_cooldowns()
        yield from wait_until(c, lambda: em.get_callout_count() > calls0, 3.0)
        if em.get_callout_count() > calls0:
            break
        gc.destroy_actor()
    ls = [t for s, t in emre_lines(c) if s == "Emre"]
    check("A Glass Cannon is called out and marked", em.get_callout_count() > calls0 and len(ls) == 1 and em.get_marked_enemy() == gc, str(ls[:3]))
    if em.get_callout_count() > calls0:
        gc.destroy_actor()

    # ---- supply: health, zero damage during the lock ----
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 0")
    for e in enemies:
        park(e)
    yield from wait(c, 1.0)
    em.reset_cooldowns()
    assist.add_invulnerability(0.0)
    maxhp = c.pawn.get_max_health()
    c.pawn.set_vitals(maxhp * 0.25, 0.0)
    t0 = c.now()
    yield from wait_until(c, lambda: assist.is_supply_locked(), 3.0)
    check("Under 35 % health the supply lock starts within 2 s", assist.is_supply_locked() and c.now() - t0 <= 2.0, "%.2f s" % (c.now() - t0))
    hp_lock = c.pawn.get_health()
    blocked0 = assist.get_blocked_hits()
    for _ in range(3):
        unreal.AegisDamageLibrary.apply_damage(rushers[1], c.pawn, 15.0, unreal.GameplayTag(), None)
        yield
    check("Damage during the lock is 0", abs(c.pawn.get_health() - hp_lock) < 0.01 and assist.get_blocked_hits() >= blocked0 + 3,
          "hp %.1f -> %.1f, blocked %d" % (hp_lock, c.pawn.get_health(), assist.get_blocked_hits() - blocked0))
    yield from wait_until(c, lambda: not assist.is_supply_locked(), 3.0)
    check("Health pack caught (+health)", c.pawn.get_health() > hp_lock + 30 and em.get_health_throws() >= 1,
          "hp %.0f -> %.0f, throws %d" % (hp_lock, c.pawn.get_health(), em.get_health_throws()))
    check("Lock released and the view is free again", not assist.is_supply_locked(), "")

    # ---- supply: ammo ----
    inv = c.pawn.get_weapon_inventory() if hasattr(c.pawn, "get_weapon_inventory") else None
    if inv is not None:
        w = inv.get_current_weapon()
        pool = w.get_weapon_data().get_editor_property("ammo_pool") if w else unreal.AegisAmmoPool.KINETIC
        inv.set_reserve(pool, 0)
        w.set_ammo_in_magazine(1)
        em.reset_cooldowns()
        n0 = em.get_ammo_throws()
        yield from wait_until(c, lambda: em.get_ammo_throws() > n0, 3.0)
        yield from wait_until(c, lambda: not assist.is_supply_locked(), 3.0)
        check("Under 20 % ammo Emre throws ammo", em.get_ammo_throws() == n0 + 1 and inv.get_reserve(pool) > 0,
              "throws %d, reserve %d" % (em.get_ammo_throws() - n0, inv.get_reserve(pool)))
        yield from wait(c, 2.0)
        check("Ammo only once per cooldown", em.get_ammo_throws() == n0 + 1, "%d" % (em.get_ammo_throws() - n0))
        inv.set_reserve(pool, 180)
        w.set_ammo_in_magazine(30)

    # ---- downed -> EMP -> revive ----
    c.console("aegis.AI.Freeze 0")
    c.pawn.set_vitals(maxhp, 0.0)
    assist.reset_revive_cooldown()
    em.reset_cooldowns()
    r2 = rushers[1]
    r2.get_movement_component().set_editor_property("max_walk_speed", 0.0)   # pinned but launchable (MOVE_None ignores LaunchCharacter)
    r2.set_actor_location(c.pawn.get_actor_location() + V(450, 0, -8), False, True)
    em.set_actor_location(c.pawn.get_actor_location() + V(600, -500, 0), False, True)
    yield
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r2, 1.0, unreal.GameplayTag(), None)
    yield from wait(c, 0.5)
    yield from wait_until(c, lambda: not assist.is_supply_locked(), 3.0)
    d_before = r2.get_distance_to(c.pawn)
    unreal.AegisDamageLibrary.apply_damage(r2, c.pawn, 1.0e5, unreal.GameplayTag(), None)
    yield
    check("Lethal damage puts the player down instead of killing", assist.is_downed() and not c.pawn.is_dead(), "hp %.1f" % c.pawn.get_health())
    yield from wait_until(c, lambda: em.get_emp_throws() >= 1 and r2.is_emp_stunned(), 8.0)
    check("Emre throws an EMP that stuns nearby enemies", em.get_emp_throws() >= 1 and r2.is_emp_stunned(), "emps %d stunned %d" % (em.get_emp_throws(), em.get_emp_stunned()))
    yield from wait(c, 0.8)
    check("EMP pushes enemies away", r2.get_distance_to(c.pawn) > d_before + 300, "%.0f -> %.0f cm" % (d_before, r2.get_distance_to(c.pawn)))
    check("He slams the EMP down next to the player", em.get_distance_to(c.pawn) < 420.0, "%.0f cm" % em.get_distance_to(c.pawn))
    gap = [999.0]

    def helped():
        if assist.get_revive_progress() > 0.42 and assist.get_revive_progress() < 0.8:
            gap[0] = min(gap[0], (em.mesh.get_socket_location("hand_l") - assist.get_help_point()).length())
        return not assist.is_downed()
    yield from wait_until(c, helped, 15.0)
    check("His hand reaches the player's hand", gap[0] < 8.0, "%.1f cm" % gap[0])
    frac = c.pawn.get_health() / maxhp
    check("Emre revives the player at 50 % health", not assist.is_downed() and not c.pawn.is_dead() and 0.45 < frac < 0.55 and em.get_revives() >= 1,
          "downed %s hp %.0f %%" % (assist.is_downed(), frac * 100))
    check("Revive cooldown is 300 s", 290 < assist.get_revive_cooldown_left() <= 300, "%.0f s" % assist.get_revive_cooldown_left())
    ls = [t for s, t in emre_lines(c) if s == "Emre"]
    check("Downed / EMP / revive lines spoken", len(ls) >= 3, str(ls[-3:]))

    # ---- hack slows, never stops (GDD §18.3) ----
    hacks = list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisHackTerminal))
    if hacks:
        hk = hacks[0]
        hk.set_editor_property("hack_seconds", 6.0)
        em.set_editor_property("help_in_combat", False)   # he would shoot the blocking enemy dead
        hk.set_actor_location(V(-2000, 2400, 50), False, True)
        r2.get_movement_component().stop_movement_immediately()
        r2.set_actor_location(V(-1700, 2900, 92), False, True)
        yield
        STATE["r2_at"] = r2.get_actor_location()
        unreal.AegisDamageLibrary.apply_damage(c.pawn, r2, 1.0, unreal.GameplayTag(), None)   # back in Combat after the EMP
        c.pawn.set_actor_location(hk.get_actor_location() + V(-800, 0, 100), False, True)
        em.set_actor_location(hk.get_actor_location() + V(-300, 200, 100), False, True)
        yield from wait(c, 6.0)
        p1 = hk.get_progress()
        check("Hack keeps going (slower) while an enemy fights near it", hk.is_blocked() and 0.05 < p1 < 0.9, "blocked %s progress %.2f r2 dead %s alarm %s dist %.0f placed %s now %s" % (hk.is_blocked(), p1, r2.is_dead(), r2.get_detection().get_alarm_state() if r2.get_detection() else None, r2.get_distance_to(hk), STATE["r2_at"], r2.get_actor_location()))
        park(r2)
        yield from wait(c, 8.0)
        check("Hack finishes", hk.is_done(), "progress %.2f" % hk.get_progress())
        em.set_editor_property("help_in_combat", True)

    # ---- Overdrive (§4.6) ----
    c.console("aegis.AI.Freeze 1")
    sub.clear_history()
    check("Not in Overdrive before", not c.pawn.is_in_overdrive(), "")
    c.console("aegis.Emre.Death")
    yield
    check("Emre's death starts Overdrive", c.pawn.is_in_overdrive(), "")
    c.console("aegis.Emre.End")
    yield
    check("Overdrive ends after Vural", not c.pawn.is_in_overdrive(), "")

    # ---- second fall inside the cooldown: normal death (last, the player stays dead) ----
    c.console("aegis.God 0")
    unreal.AegisDamageLibrary.apply_damage(c.pawn, c.pawn, 1.0e5, unreal.GameplayTag(), None)
    yield
    check("A second fall within 300 s is a normal death", c.pawn.is_dead() and not assist.is_downed(), "dead %s" % c.pawn.is_dead())
    c.console("aegis.AI.Freeze 0")


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        unreal.PerformanceService.set_background_throttling(True)
        c.console("aegis.AI.Freeze 0")
        c.console("aegis.God 0")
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
