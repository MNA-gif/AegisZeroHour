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
         ("boss", "Z6 KOLOS", 38300, 0), ("walk", "Z6 vault", 40300, 5400), ("vault", "Z6 vault case"), ("boat", "Z7 boat")]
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
    """Walk to a mirror, take hold of it with the interact key, look where the light has to go, let go."""
    pz = by_class(c, unreal.AegisSunPuzzle)[0]; ms = [c.labels["Z3_SunMirror_%d" % i] for i in (1, 2, 3)]; a, b = [c.labels["Z3_SunEye_" + k] for k in "AB"]; seal = pz.get_actor_location(); eye = lambda e: e.get_actor_location(); held = []
    look = lambda at: c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(c.pc.player_camera_manager.get_camera_location(), at))
    for i, at, done in ((0, lambda: eye(a), lambda: ms[1].is_up()), (0, lambda: ms[1].get_disc(), lambda: ms[1].is_lit()), (1, lambda: eye(b), lambda: ms[2].is_up()), (1, lambda: ms[2].get_disc(), lambda: ms[2].is_lit()), (2, lambda: seal, lambda: pz.is_solved())):   # the discs rise from the floor: ask each time
        m = ms[i]; p = m.get_actor_location(); yield from go(c, "mirror %d" % (i + 1), p.x - 130, p.y - 90, st, 60); t0 = c.now()
        while not m.is_held() and c.now() - t0 < 8: look(m.get_disc()); IS.inject_action(I + "IA_Interact", 1.0 if c.now() % 0.7 < 0.45 else 0.0); yield
        got = m.is_held(); t0 = c.now()
        while not done() and c.now() - t0 < 12: look(at()); yield
        ok = done(); held.append((i + 1, got, ok, round(c.now() - t0, 1))); t0 = c.now()
        while m.is_held() and c.now() - t0 < 4: IS.inject_action(I + "IA_Interact", 1.0 if c.now() % 0.7 < 0.45 else 0.0); yield
        IS.inject_action(I + "IA_Interact", 0.0); yield
        if not ok: ev(c, "MIRROR", "%d: held %s, yaw %.0f, lit %d, burning %d" % (i + 1, got, m.get_yaw(), pz.get_lit_count(), pz.get_burning()))
    t0 = c.now()
    while not pz.is_open() and c.now() - t0 < 15: yield
    st["mirrors"] = pz.is_open(); ev(c, "MIRRORS", "%s, seal open %s" % (held, pz.is_open()))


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
    """GDD 21.9 KOLOS like a player of average skill: shoots the face, the core when it is out, runs from the marks, jumps the rings, ducks or jumps the arm."""
    pit = by_class(c, unreal.AegisDrillPit)[0]; k = by_class(c, unreal.AegisKolos)[0]; bc = k.get_boss(); CX = 40300.0; yield from go(c, "the pit", 38300, 0, st)
    t0 = c.now()
    while not k.is_awake() and c.now() - t0 < 60: yield
    while bc.is_in_intro() if hasattr(bc, "is_in_intro") else False: yield
    ev(c, "BOSS", "awake after %.0f s" % (c.now() - t0)); t0, side, phases, h0, d0, n0, low = c.now(), [1.0, c.now()], {}, k.get_hits_on_player(), k.get_drop_count(), k.get_core_hits(), 1e9
    ring_v = k.get_editor_property("data").get_editor_property("ring_speed"); rings, was, press = [], (None, 0.0), [0.0, 0]
    IMPACT = {"Punch": (1.51,), "Double": (1.70, 2.58)}; core_time = 0.0; last = c.now(); seen = {}
    way = [0.0, c.loc(), 0.0]                                                    # since when he walks to the loot, from where, until when he leaves it (a rock in the way)
    def fetch(l):
        if c.now() < way[2]: return False
        if c.now() - way[0] > 1.2:
            if c.now() - way[0] < 2.0 and (l - way[1]).length() < 120: way[2] = c.now() + 5.0
            way[0], way[1] = c.now(), l
        return grab_loot(c, 6000, lambda q: math.hypot(q.x - CX, q.y) < 3450)
    def jump():
        if c.now() - press[0] > .5: c.tap("IA_Jump"); press[0] = c.now()
    while not (k.is_falling() or k.is_dead()) and c.now() - t0 < 600:
        now, m, mt = c.now(), str(k.get_move()), k.get_move_time(); dt = now - last; last = now
        if bc.is_engaged(): phases.setdefault(bc.get_phase_index(), round(now - t0))
        if was[0] != m or mt < was[1]: seen[m] = seen.get(m, 0) + 1
        for q in IMPACT.get(m, ()):
            if was[0] == m and was[1] < q <= mt: at = k.get_target_point(); rings.append((now, at.x, at.y))
        was = (m, mt); core_time += dt if k.is_core_open() else 0; l = c.loc(); low = min(low, sum(ammo(c)))
        rings = [r for r in rings if (now - r[0]) * ring_v < 4500]
        if any(0 < (math.hypot(l.x - r[1], l.y - r[2]) - (now - r[0]) * ring_v) / ring_v < .17 for r in rings): jump()
        IS.inject_action(I + "IA_Slide", 1.0 if m == "SweepHigh" and 1.5 < mt < 2.4 else 0.0)
        if m == "SweepLow" and mt > 1.55 and mt < 2.2:
            if mt < 1.7: jump()
            elif mt > 1.82 and now - press[0] > .2: c.tap("IA_Jump"); press[0] = now + 1
        if now - side[1] > 2.4 or abs(l.y) > 2300 and l.y * side[0] > 0: side[0], side[1] = (-1.0 if l.y > 2300 else 1.0 if l.y < -2300 else -side[0]), now
        if sum(ammo(c)) == 0: equip(c, "Kodiak"); equip(c, "Wraith")
        if (sum(ammo(c)) < 90 or k.get_drop_count() - d0 > st.get("drops", 0)) and m not in ("Punch", "Double", "SweepLow", "SweepHigh", "Beam") and fetch(l): yield; continue
        st["drops"] = k.get_drop_count() - d0
        mag, res = ammo(c); w = c.pawn.get_weapon_inventory().get_current_weapon()
        if mag == 0 and res > 0 and not w.is_reloading(): c.tap("IA_Reload")
        aim_fire(c, k.get_core() if k.is_core_open() else k.get_face())
        run = m in IMPACT or m in ("Rock", "Beam"); far = l.x < 37600
        c.move(0.0 if run else (0.5 if far else (-.6 if l.x > 40000 else 0.0)), side[0]); yield
    dead = k.is_falling() or k.is_dead(); st["boss"] = dead
    ev(c, "BOSS", "%s after %.0f s, phases at %s, hits taken %d, core open %.0f s with %d hits, drops %d, ammo %s (lowest %d), moves %s" % ("beaten" if dead else "NOT beaten", c.now() - t0, phases, k.get_hits_on_player() - h0, core_time, k.get_core_hits() - n0, k.get_drop_count() - d0, ammo(c), low, seen))
    if not dead: unreal.AegisDamageLibrary.apply_damage(c.pawn, k, 1.0e6, unreal.GameplayTag(), None)
    t0 = c.now()
    while not pit.is_over() and c.now() - t0 < 18: yield
    st["over"] = pit.is_over(); yield from wait(c, 4.0)


def vault(c, st):
    v = by_class(c, unreal.AegisVault)[0]; t0 = c.now()
    while not v.is_open() and c.now() - t0 < 25: yield
    has = lambda: "Vektor" in [str(n) for n in c.pawn.get_weapon_inventory().get_weapon_ids()]
    while not has() and c.now() - t0 < 40: c.face(40300, 5900); c.move(1.0 if c.loc().y < 5790 else 0.0); IS.inject_action(I + "IA_Interact", 1.0 if int(c.now() * 3) % 2 else 0.0); yield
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
    for k, n in (("mirrors", "The mirrors are solved with the interact key"), ("siege", "The three-minute defence is held"), ("boss", "KOLOS is beaten by shooting him"), ("over", "He falls and the way north opens"),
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
