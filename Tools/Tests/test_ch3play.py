# GDD §7.3 Chapter 3 "Crimson Temple" · play-test bot for L_Ch3_CrimsonTemple, the twin of test_ch1play.py / test_ch2play.py (helpers reused).
# Plays camp -> dig -> hall -> (catacombs | sand pool) -> mirrors -> siege -> records -> Haddad -> vault -> boat -> report with real
# input: walking follows the navmesh like a player follows the way, every fight is fought, the mirrors are turned with the interact
# key. A teleport happens only after 60 s without progress and is logged as STUCK. God mode is on, hits are counted.
# Frame rate per zone is logged (editor, window may be unfocused: read it as "is one zone much worse than the others").
#
# How to run: builtins.aegis_suites = ["ch3play"]; exec run_suites.py. builtins.aegis_ch3play_way = "tombs" (default) or "pool".
# builtins.aegis_ch3play_from = name of a walk step (dev runs). Results: Saved/Tests/ch3play_results.txt

import unreal, builtins, math, os, time

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
_src = open(os.path.join(PROJECT, "Tools", "Tests", "test_ch1play.py"), encoding="utf-8").read()
exec(compile(_src[:_src.rindex("\nrun()")], "test_ch1play.py", "exec"), globals())   # helpers only, not its run()

OUT = os.path.join(PROJECT, "Saved", "Tests", "ch3play_results.txt")
SEA_Z, PIT, PIT_EXITS, FIGHT_LIMIT = -700.0, (0, 0, 0, 0), {}, 100.0
RESULTS, EVENTS = [], []
WAY = {"tombs": [("walk", "Z2 catacombs", 18620, 1500), ("walk", "Z2 tombs east", 20600, 1650), ("walk", "Z2 tombs end", 22550, 1800)],
       "pool": [("walk", "Z2 pool", 18900, -2250), ("walk", "Z2 pool rim", 20650, -3180), ("walk", "Z2 pool end", 22700, -2300)]}
ROUTE = [("walk", "T2 camp edge", -600, -350), ("walk", "Z1 slide foot", 5000, -1200), ("walk", "Z1 dig", 6900, 0), ("walk", "Z1 gate", 11900, 0), ("walk", "Z1 door", 15600, 0),
         ("walk", "Z2 hall", 16800, 0), ("way",), ("walk", "Z3 ante", 23500, 0), ("walk", "Z3 seal hall", 24700, 0), ("mirrors", "Z3 mirrors"),
         ("walk", "Z4 server", 28300, 0), ("siege", "Z4 siege"), ("walk", "Z5 records", 33900, 300), ("walk", "Z5 end", 35200, 0),
         ("boss", "Z6 Haddad"), ("walk", "Z6 vault", 45700, 0), ("vault", "Z6 vault case"), ("boat", "Z7 boat")]
ARENAS = {"tombs": ["Dig_Director", "Gate_Director"], "pool": ["Dig_Director", "Gate_Director", "Pool_Director"]}
by_class = lambda c, cls: list(unreal.GameplayStatics.get_all_actors_of_class(c.world, cls))
_shoot, SWITCH, _safe, CHARGE = shoot_nearest, [-10.0], safe_move, [False]


def safe_move(c, fwd=1.0, right=0.0):
    """A priest's dome stops every shot from outside: the bot runs in instead of strafing (what Valkyrie tells the player)."""
    return _safe(c, 1.0, right * 0.2) if CHARGE[0] else _safe(c, fwd, right)


def equip(c, want):
    inv = c.pawn.get_weapon_inventory(); ids = [str(n) for n in inv.get_weapon_ids()]; cur = inv.get_current_weapon()
    if want in ids and cur and want not in cur.get_weapon_data().get_name() and not cur.is_reloading() and c.now() - SWITCH[0] > 1.0:
        inv.equip_slot(ids.index(want)); SWITCH[0] = c.now()


def shoot_nearest(c, max_dist=2500.0):
    """Kodiak past 12 m (the lesson of the outer dig), the Wraith up close; whatever has ammo when one runs dry."""
    al = enemies(c)
    if al and c.now() - SWITCH[0] > 1.0:
        d = min((e.get_actor_location() - c.loc()).length() for e in al)
        if sum(ammo(c)) == 0:
            ids = [str(n) for n in c.pawn.get_weapon_inventory().get_weapon_ids()]; cur = c.pawn.get_weapon_inventory().get_current_weapon().get_weapon_data().get_name()
            equip(c, next((n for n in ids if n not in cur), ids[0]))
        else:
            equip(c, "Kodiak" if d > 1200 else "Wraith")
    n = min(al, key=lambda e: (e.get_actor_location() - c.loc()).length()) if al else None
    CHARGE[0] = bool(n and "TechnoPriest" in n.get_class().get_name() and 450 < (n.get_actor_location() - c.loc()).length() < 2600 and c.sees(n))
    if CHARGE[0]: t = n.get_actor_location(); c.face(t.x, t.y); c.move(); return True
    return _shoot(c, max_dist)


def fight_arenas(c, st):
    for n, d in st["dirs"].items():
        if d and n not in st["fought"] and d.get_state() == AS.ACTIVE:
            st["fought"].add(n)
            if (yield from fight(c, d, n)): st["finished"].add(n)


def go(c, name, x, y, st, reach=REACH):
    """Follow the navmesh to (x, y): new path every 1.5 s, straight on when there is none, unstick moves, 60 s -> STUCK."""
    t_wp, tries, path, t_path = c.now(), 0, [], -9.0
    left = lambda: math.hypot(x - c.loc().x, y - c.loc().y)
    best, t_best = 1e9, c.now()
    while left() > reach:
        n = len(st["fought"]); yield from fight_arenas(c, st)
        if len(st["fought"]) != n: t_wp = t_best = c.now(); best = 1e9
        l = c.loc()
        if c.now() - t_path > 1.5 and c.ground():
            z = floor_z(c, x, y, max(c.feet(), 0) + 450)
            p = unreal.NavigationSystemV1.find_path_to_location_synchronously(c.world, l, unreal.Vector(x, y, z + 20)); t_path = c.now()
            path = [q for q in p.path_points][1:] if p and p.is_valid() else []
        while len(path) > 1 and math.hypot(path[0].x - l.x, path[0].y - l.y) < 90: path.pop(0)
        tx, ty = (path[0].x, path[0].y) if path else (x, y)
        if int(c.now() * 4) % 3 == 0 and shoot_nearest(c, 1800): pass
        else: c.face(tx, ty)
        yaw = math.radians(c.pc.get_control_rotation().yaw); a = math.atan2(ty - l.y, tx - l.x) - yaw; c.move(math.cos(a), math.sin(a))
        d = sum(math.hypot(b.x - a_.x, b.y - a_.y) for a_, b in zip([l] + path, path)) if path else left()
        if d < best - 60: best, t_best = d, c.now(); tries = 0
        elif c.now() - t_best > 1.6 and c.ground():
            if tries < len(UNSTICK): yield from unstick(c, UNSTICK[tries], tx, ty); tries += 1; t_best = c.now() - 0.8
            if tries == 3: ev(c, "HARD", "three unstick moves needed toward %s" % name)
        if c.now() - t_wp > 60 or tries >= len(UNSTICK):
            st["stuck"].append((name, round(l.x), round(l.y), round(c.feet()))); ev(c, "STUCK", "no way on toward %s -> teleported" % name)
            z = floor_z(c, x, y, max(c.feet(), 0) + 450); c.pawn.set_actor_location(unreal.Vector(x, y, z + 100), False, True); c.cmc.stop_movement_immediately(); yield; break
        yield
    c.move(0.0)


def mirrors(c, st):
    """Stand in front of each mirror and use it until the next one is lit."""
    pz = by_class(c, unreal.AegisSunPuzzle)[0]; ms = [c.labels["Z3_SunMirror_%d" % i] for i in (1, 2, 3)]; turns = []
    for i, m in enumerate(ms):
        p = m.get_actor_location(); yield from go(c, "mirror %d" % (i + 1), p.x - 120, p.y - 90, st, 60); k, t0 = 0, c.now()
        while not (pz.is_solved() or pz.get_lit_count() > i + 1) and c.now() - t0 < 25:
            cam = c.pc.player_camera_manager.get_camera_location(); c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, m.get_disc()))
            was = m.is_turning(); IS.inject_action(I + "IA_Interact", 0.0 if was or c.now() % 0.6 > 0.45 else 1.0); yield
            if m.is_turning() and not was: k += 1
        turns.append(k)
        if not (pz.is_solved() or pz.get_lit_count() > i + 1): ev(c, "MIRROR", "%d not lit on: yaw %.0f, locked %s, lit %d, prompt '%s'" % (i + 1, m.get_yaw(), m.is_turning(), pz.get_lit_count(), c.pawn.get_interact_prompt()))
    t0 = c.now()
    while not pz.is_open() and c.now() - t0 < 15: yield
    st["mirrors"] = pz.is_open(); ev(c, "MIRRORS", "turned %s, seal open %s" % (turns, pz.is_open()))


def siege(c, st):
    """Stay near Emre until the download runs, then hold the hall for three minutes."""
    global FIGHT_LIMIT
    d = by_class(c, unreal.AegisServerDefense)[0]; ar = c.labels["Z4_Siege_Director"]; t0 = c.now(); yield from go(c, "terminal", 29150, 250, st)
    while not d.is_running() and c.now() - t0 < 60: shoot_nearest(c, 3000); yield
    ev(c, "SIEGE", "download %s after %.0f s" % ("runs" if d.is_running() else "did NOT start", c.now() - t0)); t0 = c.now()
    if not d.is_running(): d.start_defense()
    FIGHT_LIMIT = 260.0; yield from fight(c, ar, "Siege"); FIGHT_LIMIT = 100.0
    while not d.is_done() and c.now() - t0 < 300: shoot_nearest(c, 4000) or grab_loot(c, 2500); yield
    st["siege"] = d.is_done(); ev(c, "SIEGE", "download %s after %.0f s" % ("done" if d.is_done() else "NOT done", c.now() - t0)); yield from wait(c, 2.5)


def aim_fire(c, at):
    cam = c.pc.player_camera_manager.get_camera_location(); c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, at)); FIRE_UP[0] = not FIRE_UP[0]
    if FIRE_UP[0]: c.tap("IA_Fire")


def boss(c, st):
    pit = by_class(c, unreal.AegisDrillPit)[0]; b = next(e for e in enemies(c) if e.get_boss()); bc = b.get_boss(); yield from go(c, "the pit", 37000, 0, st)
    t0, side, phases, dives = c.now(), [1.0, c.now()], {}, 0
    while not (b.is_dead() or bc.is_defeated()) and c.now() - t0 < 420:
        if bc.is_engaged(): phases.setdefault(bc.get_phase_index(), round(c.now() - t0))
        if c.now() - side[1] > 2.2: side[0], side[1] = -side[0], c.now()
        if sum(ammo(c)) == 0: equip(c, "Kodiak"); equip(c, "Wraith")
        if sum(ammo(c)) < 20 and grab_loot(c, 6000, lambda q: math.hypot(q.x - 40300, q.y) < 3450): yield; continue   # not what lies behind the closed door
        op = [x for x in pit.get_coolers() if x.get_editor_property("mesh").is_visible()] if pit.are_coolers_open() else []
        to = b.get_actor_location() - c.loc()
        if pit.get_dive() != unreal.AegisDiveState.SURFACE:                          # run round the pit while he is under the sand
            l = c.loc(); a = math.atan2(l.y, l.x - 40300) + 0.35 * side[0]; c.face(40300 + 2900 * math.cos(a), 2900 * math.sin(a)); c.move()
        else:
            mag, res = ammo(c); w = c.pawn.get_weapon_inventory().get_current_weapon()
            if mag == 0 and res > 0 and not w.is_reloading(): c.tap("IA_Reload")
            aim_fire(c, op[0].get_actor_location() if op else (pit.get_cockpit() if pit.is_cockpit_open() else b.get_actor_location() + unreal.Vector(0, 0, 60)))
            if op:                                                                       # the coolers sit on his back: run round him
                q = b.get_actor_location() - b.get_actor_forward_vector() * 700.0; l = c.loc(); yaw = math.radians(c.pc.get_control_rotation().yaw); a = math.atan2(q.y - l.y, q.x - l.x) - yaw
                if math.hypot(q.x - l.x, q.y - l.y) > 160:
                    if abs(math.degrees(math.atan2(to.y, to.x) - math.atan2(q.y - l.y, q.x - l.x))) % 360 < 28: a += 0.9 * side[0]
                    c.move(math.cos(a), math.sin(a)); yield; continue
            c.move(-0.7 if to.length() < 900 else (0.6 if to.length() > 2200 else 0.0), side[0])
        yield
    dead = b.is_dead() or bc.is_defeated(); st["boss"] = dead
    ev(c, "BOSS", "%s after %.0f s, phases at %s, dives %d, coolers burst %d, health %.0f, ammo %s" % ("beaten" if dead else "NOT beaten", c.now() - t0, phases, pit.get_dives(), pit.get_coolers_burst(), b.get_health(), ammo(c)))
    if not dead:
        for _ in range(60): unreal.AegisDamageLibrary.apply_damage(c.pawn, b, 1.0e6, unreal.GameplayTag(), None); yield
    t0 = c.now()
    while pit.get_pilot() is None and c.now() - t0 < 12: yield
    p = pit.get_pilot(); t0 = c.now()
    while p and not p.is_dead() and c.now() - t0 < 25:
        q = p.get_actor_location(); far = (q - c.loc()).length()
        if far > 170: c.face(q.x, q.y); c.move()
        else:
            cam = c.pc.player_camera_manager.get_camera_location(); c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, q)); IS.inject_action(I + "IA_Execute", 1.0 if int(c.now() * 4) % 2 else 0.0)
        yield
    st["pilot"] = bool(p and p.is_dead()); ev(c, "BOSS", "the pilot is %s after %.0f s" % ("silenced" if st["pilot"] else "NOT silenced", c.now() - t0)); yield from wait(c, 5.0)


def vault(c, st):
    v = by_class(c, unreal.AegisVault)[0]; t0 = c.now()
    while not v.is_open() and c.now() - t0 < 25: yield
    has = lambda: "Vektor" in [str(n) for n in c.pawn.get_weapon_inventory().get_weapon_ids()]
    while not has() and c.now() - t0 < 40: c.face(46200, 0); c.move(1.0 if c.loc().x < 46090 else 0.0); IS.inject_action(I + "IA_Interact", 1.0 if int(c.now() * 3) % 2 else 0.0); yield
    st["vektor"] = has(); ev(c, "VAULT", "open %s, Vektor %s after %.0f s" % (v.is_open(), has(), c.now() - t0))


def boat(c, st):
    b = by_class(c, unreal.AegisBoatScene)[0]; ui = unreal.AegisInGameUISubsystem.get(c.world); t0 = time.time()
    while not ui.is_report_open() and time.time() - t0 < 90: yield
    st["report"] = ui.is_report_open(); ev(c, "END", "boat scene %s, report %s after %.0f s" % ("done" if b.is_done() else "NOT done", ui.is_report_open(), time.time() - t0))


def playthrough(c):
    yield
    c.console("aegis.God 1"); way = getattr(builtins, "aegis_ch3play_way", None) or "tombs"
    st = dict(dirs={n: c.labels.get(z + n) for z, n in (("Z1_", "Dig_Director"), ("Z1_", "Gate_Director"), ("Z2_", "Pool_Director"))}, fought=set(), finished=set(), stuck=[])
    route = [s for r in ROUTE for s in (WAY[way] if r[0] == "way" else [r])]; ev(c, "START", "way %s, ammo %s" % (way, ammo(c)))
    first = getattr(builtins, "aegis_ch3play_from", None)
    if first:
        i = next(k for k, s in enumerate(route) if s[1] == first); route = route[i:]; x, y = route[0][2:4]
        c.pawn.set_actor_location(unreal.Vector(x, y, floor_z(c, x, y, 700 if x > 15900 else 3000) + 100), False, True)
        for e in by_class(c, unreal.AegisCompanion): e.set_actor_location(c.loc() + unreal.Vector(-200, 150, 0), False, True)
    zones, t_all = {}, c.now()
    kinds = dict(mirrors=mirrors, siege=siege, boss=boss, vault=vault, boat=boat)
    for s in route:
        z = zones.setdefault(s[1].split()[0], [0.0, []]); t0 = c.now(); last = time.perf_counter()
        for _ in (go(c, s[1], s[2], s[3], st) if s[0] == "walk" else kinds[s[0]](c, st)):
            t = time.perf_counter(); z[1].append(t - last); last = t; yield
        z[0] += c.now() - t0; ev(c, "STEP", "%s (%.0f s)" % (s[1], c.now() - t0))
    ev(c, "END", "run %.0f s, hits taken %d" % (c.now() - t_all, c.damage[0]))
    for k, (secs, fr) in zones.items():
        fr.sort(); n = len(fr)
        if n > 30: EVENTS.append("         ZONE %s: %.0f s, %.0f fps in the middle, %.0f fps in the worst 5 %%" % (k, secs, 1 / fr[n // 2], 1 / fr[int(n * 0.95)]))
    want = set(ARENAS[way]) if not first else st["fought"]
    check("The bot plays camp -> boat without a stuck spot (%s)" % way, not st["stuck"], "%s" % st["stuck"])
    check("Every arena on the way starts and is won by fighting", want <= st["finished"], "started %s, won %s" % (sorted(st["fought"]), sorted(st["finished"])))
    for k, n in (("mirrors", "The mirrors are solved with the interact key"), ("siege", "The three-minute defence is held"), ("boss", "Haddad is beaten by shooting him"), ("pilot", "Haddad is silenced by hand"),
                 ("vektor", "The Vektor is taken from the vault"), ("report", "The boat scene ends in the chapter report")):
        if not first or k in st: check(n, st.get(k, False), "")
    check("Run time recorded (the bot is a lower bound for a human)", True, "%.0f s" % (c.now() - t_all))


def run():
    unreal.PerformanceService.set_background_throttling(False); RESULTS.clear(); EVENTS.clear(); VANTAGE.clear(); NO_HIT.clear()
    c = Ctx(); state = {"gen": playthrough(c), "done": False, "handle": None}

    def finish():
        state["done"] = True; unreal.unregister_slate_post_tick_callback(state["handle"])
        try: c.console("aegis.God 0")
        except Exception: pass
        unreal.PerformanceService.set_background_throttling(True); passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines = ["EVENT " + e for e in EVENTS] + ["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed)]
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(lines) + "\n")

    def tick(dt):
        if state["done"]: return
        try: next(state["gen"])
        except StopIteration: finish()
        except Exception:
            import traceback
            RESULTS.append(("FAIL", "crashed", traceback.format_exc().replace("\n", " | "))); finish()

    state["handle"] = unreal.register_slate_post_tick_callback(tick); builtins.aegis_ch3play_events = EVENTS; print("ch3 play-test started ->", OUT)


run()
