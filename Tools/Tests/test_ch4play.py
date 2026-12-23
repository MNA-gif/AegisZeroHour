# GDD §7.4 / §7.5 Chapter 4 "Neon Abattoir" · play-test bot for L_Ch4_NeonAbattoir (helpers of test_ch1play.py / test_ch3play.py).
# Plays dock -> deck -> bridges -> plant -> theatre -> twins + ARC-9 -> lift -> garden -> gallery -> Vural -> Sterling -> the ending.
# Walking follows the navmesh, every fight is fought. A teleport happens only after 60 s without progress and is logged as STUCK.
# God mode is on, hits are counted. Run: suite "ch4play"; suite "ch4end" starts at the twins. builtins.aegis_ch4play_from = step name.

import unreal, builtins, math, os, time

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
_src = open(os.path.join(PROJECT, "Tools", "Tests", "test_ch3play.py"), encoding="utf-8").read()
exec(compile(_src[:_src.index("\ndef mirrors(")], "test_ch3play.py", "exec"), globals())   # helpers only

OUT = os.path.join(PROJECT, "Saved", "Tests", "ch4play_results.txt")
SEA_Z, FIGHT_LIMIT = -1290.0, 130.0
FIRST = None
RESULTS, EVENTS = [], []
ROUTE = [("walk", "Z1 stairs", -6000, 0), ("walk", "Z1 deck", -4700, 0), ("walk", "Z1 deck east", 1200, 0), ("walk", "Z2 reception", 2700, 0), ("walk", "Z2 bridges", 4100, 0), ("walk", "Z2 islands", 6100, 200),
         ("walk", "Z2 plant door", 7700, 0), ("walk", "Z2 plant", 9100, 600), ("walk", "Z3 corridor", 12800, 0), ("walk", "Z3 theatre", 14250, 0), ("twins", "Z3 twins"),
         ("walk", "Z3 lift hall", 16900, 0), ("lift", "Z3 lift"), ("walk", "Z4 garden", 19400, 0), ("walk", "Z4 bench", 20650, 0), ("walk", "Z4 garden end", 22100, 0), ("walk", "Z5 gallery", 23850, 0),
         ("walk", "Z5 gallery end", 27200, 0), ("vural", "Z5 Vural"), ("walk", "Z6 stairs", 32600, 0), ("walk", "Z6 landing", 33800, 0), ("sterling", "Z6 Sterling"), ("ending", "Z6 ending")]
ARENAS = ["Deck_Director", "Bridges_Director", "Plant_Director", "Gallery_Director"]
label = lambda c, part: next((a for l, a in c.labels.items() if l.endswith(part)), None)
scene = lambda c, name: next(s for s in by_class(c, unreal.AegisStoryScene) if s.get_actor_label().endswith(name))



_NAVP = {"t": -9.0, "who": None, "path": []}


def vantage(c, t):
    """fight(): the way to an enemy the bot cannot see. Chapter 4 has machines and a mezzanine: follow the navmesh, not the straight line."""
    if c.now() - _NAVP["t"] > 1.5 or _NAVP["who"] != t.get_name():
        p = unreal.NavigationSystemV1.find_path_to_location_synchronously(c.world, c.loc(), t.get_actor_location())
        _NAVP.update(t=c.now(), who=t.get_name(), path=[(q.x, q.y) for q in p.path_points][1:] if p and p.is_valid() else [])
    return _NAVP["path"]


def valid(a):
    """A dead boss is removed from the world; asking the engine about such an object raises."""
    try: return bool(unreal.SystemLibrary.is_valid(a))
    except Exception: return False


def shoot_boss(c, b, side):
    """Strafe, keep 9 to 22 m, shoot at the chest, reload, change weapon when dry."""
    if c.now() - side[1] > 2.2: side[0], side[1] = -side[0], c.now()
    if sum(ammo(c)) == 0:
        cur = c.pawn.get_weapon_inventory().get_current_weapon().get_weapon_data().get_name()
        for n in ("Vektor", "ARC9", "Kodiak", "Wraith", "Breacher"):
            if n not in cur: equip(c, n)
    if sum(ammo(c)) < 25 and grab_loot(c, 4500): return
    mag, res = ammo(c); w = c.pawn.get_weapon_inventory().get_current_weapon()
    if mag == 0 and res > 0 and not w.is_reloading(): c.tap("IA_Reload")
    cam = c.pc.player_camera_manager.get_camera_location(); c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, b.get_actor_location() + unreal.Vector(0, 0, 30)))
    FIRE_UP[0] = not FIRE_UP[0]
    if FIRE_UP[0]: c.tap("IA_Fire")
    d = (b.get_actor_location() - c.loc()).length()
    c.move(-0.7 if d < 900 else (0.7 if d > 2200 else 0.0), side[0])


def boss_fight(c, st, key, names, limit=300.0):
    """Shoot until every boss is dead; the death scene (aim at the head, one shot) is played too."""
    bs = [label(c, n) for n in names]; t0 = c.now(); side = [1.0, c.now()]; phases = {}; hp = []; t_hp = c.now(); far = 0.0
    up = lambda: [b for b in bs if valid(b) and not b.is_dead() and not b.get_boss().is_defeated()]
    while not any(b.get_boss().is_engaged() for b in bs if valid(b)) and c.now() - t0 < 20: yield
    st[key + "_start"] = any(b.get_boss().is_engaged() for b in up()); t0 = c.now(); start = {b.get_name(): b.get_actor_location() for b in up()}
    while up() and c.now() - t0 < limit:
        b = min(up(), key=lambda e: (e.get_actor_location() - c.loc()).length()); phases.setdefault((b.get_name()[:22], b.get_boss().get_phase_index()), round(c.now() - t0))
        far = max(far, (b.get_actor_location() - start.get(b.get_name(), b.get_actor_location())).length())
        if c.now() - t_hp > 10: t_hp = c.now(); hp.append([round(x.get_health()) for x in up()])
        shoot_boss(c, b, side); yield
    won = not up(); st[key] = won; dead = [b for b in bs if not (valid(b) and not b.is_dead())]
    ev(c, "BOSS", "%s %s after %.0f s, phases at %s, moved up to %.0f cm, health every 10 s %s, ammo %s" % (key, "beaten" if won else "NOT beaten", c.now() - t0, phases, far, hp, ammo(c)))
    if not won:
        for _ in range(80):
            for b in up(): unreal.AegisDamageLibrary.apply_damage(c.pawn, b, 1.0e6, unreal.GameplayTag(), None)
            yield
    t0 = c.now()                                                              # the death scene waits for a shot at the head
    while any(valid(b) and not b.is_dead() for b in bs) and c.now() - t0 < 25:
        FIRE_UP[0] = not FIRE_UP[0]
        if FIRE_UP[0]: c.tap("IA_Fire")
        yield
    st[key + "_dead"] = not any(valid(b) and not b.is_dead() for b in bs); ev(c, "BOSS", "%s: all dead %s, %.0f s after the last hit" % (key, st[key + "_dead"], c.now() - t0)); yield from wait(c, 2.0)


def twins(c, st):
    """The empty chair, the record, then the ambush; the ARC-9 is the prize."""
    chair = label(c, "EmptyChair"); hid = [label(c, "Boss_" + n).get_editor_property("hidden") for n in ("Kastor", "Polluks")]; yield from go(c, "the chair", 14420, 0, st); t0 = c.now()
    while not label(c, "Boss_Kastor").get_boss().is_engaged() and c.now() - t0 < 60: yield
    st["ambush"] = all(hid) and label(c, "Boss_Kastor").get_boss().is_engaged(); ev(c, "AMBUSH", "hidden before %s, engaged after %.0f s" % (hid, c.now() - t0))
    yield from boss_fight(c, st, "twins", ["Boss_Kastor", "Boss_Polluks"], 240.0)
    has = lambda: "ARC9" in [str(n) for n in c.pawn.get_weapon_inventory().get_weapon_ids()]; yield from go(c, "the ARC-9", 14700, 560, st, 120); t0 = c.now()
    while not has() and c.now() - t0 < 12: c.face(14700, 700); c.move(1.0 if c.loc().y < 610 else 0.0); IS.inject_action(I + "IA_Interact", 1.0 if int(c.now() * 3) % 2 else 0.0); yield
    st["arc9"] = has(); ev(c, "ARC-9", "%s, weapons %s" % (has(), [str(n) for n in c.pawn.get_weapon_inventory().get_weapon_ids()]))


def lift(c, st):
    l = label(c, "Lift"); yield from go(c, "the lift", 18500, 0, st, 90); t0 = c.now(); c.move(0.0)
    while not l.has_arrived() and c.now() - t0 < 60: yield
    yield from wait(c, 0.5); em = by_class(c, unreal.AegisCompanion); st["lift"] = l.has_arrived() and c.feet() > 11900
    st["emre_up"] = bool(em) and em[0].get_actor_location().z > 11000; ev(c, "LIFT", "arrived %s after %.0f s, player at %.0f, Emre at %s" % (l.has_arrived(), c.now() - t0, c.feet(), em and em[0].get_actor_location().to_tuple()))


def play_scene(c, st, name, limit):
    s = scene(c, name); t0 = c.now()
    while not s.is_done() and c.now() - t0 < limit: yield
    st[name] = s.is_done(); ev(c, "SCENE", "%s done %s after %.0f s" % (name, s.is_done(), c.now() - t0)); yield from wait(c, 0.3)


def vural(c, st):
    s = scene(c, "Scene_Vural"); t0 = c.now()
    while not s.is_running() and not s.is_done() and c.now() - t0 < 20: c.face(29300, 0); c.move(); yield
    yield from play_scene(c, st, "Scene_Vural", 70); em = by_class(c, unreal.AegisCompanion)
    st["emre_dead"] = all(e.get_editor_property("hidden") for e in em) and not label(c, "Emre_Body").get_editor_property("hidden"); yield from boss_fight(c, st, "vural", ["Boss_Vural"])


def sterling(c, st):
    s = scene(c, "Scene_Sterling"); t0 = c.now()
    while not s.is_running() and not s.is_done() and c.now() - t0 < 20: c.face(35300, 0); c.move(); yield
    yield from play_scene(c, st, "Scene_Sterling", 50); yield from boss_fight(c, st, "sterling", ["Boss_Sterling"], 360.0)


def ending(c, st):
    """Stops just before its last frame: after it the game leaves for the credits and the player is gone."""
    s = scene(c, "Scene_Ending"); t0 = c.now()
    while not s.is_running() and c.now() - t0 < 20: yield
    st["ending_starts"] = s.is_running()
    while valid(s) and s.is_running() and st.get("t", 0) < 53.5 and c.now() - t0 < 80: st["t"] = s.get_scene_time(); yield
    st["ending"] = st.get("t", 0) > 53.0; ev(c, "SCENE", "the ending started %s, ran %.1f s" % (st["ending_starts"], st.get("t", 0)))


def playthrough(c):
    yield
    c.console("aegis.God 1"); st = dict(dirs={n: label(c, n) for n in ARENAS}, fought=set(), finished=set(), stuck=[]); ev(c, "START", "weapons %s, ammo %s" % ([str(n) for n in c.pawn.get_weapon_inventory().get_weapon_ids()], ammo(c)))
    route, first = ROUTE, getattr(builtins, "aegis_ch4play_from", None) or FIRST
    if first:
        i = next(k for k, s in enumerate(route) if s[1] == first); x, y = next(s[2:4] for s in route[i:] if len(s) == 4) if len(route[i]) == 4 else route[i - 1][2:4]; route = route[i:]
        top = 0 if x < 18900 else (12000 if x < 33300 else 12900)
        c.pawn.set_actor_location(unreal.Vector(x, y, floor_z(c, x, y, top + 300) + 100), False, True)
        for e in by_class(c, unreal.AegisCompanion): e.set_actor_location(c.loc() + unreal.Vector(-200, 150, 0), False, True)
    zones, t_all, kinds = {}, c.now(), dict(twins=twins, lift=lift, vural=vural, sterling=sterling, ending=ending)
    for s in route:
        z = zones.setdefault(s[1].split()[0], [0.0, []]); t0 = c.now(); last = time.perf_counter()
        for _ in (go(c, s[1], s[2], s[3], st) if s[0] == "walk" else kinds[s[0]](c, st)):
            t = time.perf_counter(); z[1].append(t - last); last = t; yield
        z[0] += c.now() - t0; ev(c, "STEP", "%s (%.0f s)" % (s[1], c.now() - t0))
    ev(c, "END", "run %.0f s, hits taken %d" % (c.now() - t_all, c.damage[0]))
    for k, (secs, fr) in zones.items():
        fr.sort(); n = len(fr)
        if n > 30: EVENTS.append("         ZONE %s: %.0f s, %.0f fps in the middle, %.0f fps in the worst 5 %%" % (k, secs, 1 / fr[n // 2], 1 / fr[int(n * 0.95)]))
    done = {s[1] for s in route}; want = {a for a, z in zip(ARENAS, ("Z1 deck", "Z2 bridges", "Z2 plant", "Z5 gallery")) if z in done}
    check("The bot plays the chapter without a stuck spot", not st["stuck"], "%s" % st["stuck"])
    check("Every arena on the way starts and is won by fighting", want <= st["finished"], "started %s, won %s" % (sorted(st["fought"]), sorted(st["finished"])))
    for k, n in (("ambush", "The twins are not there until the record has played, then they drop in"), ("twins", "The twins are beaten by shooting them"), ("arc9", "The ARC-9 is taken as the prize"), ("lift", "The lift carries the player up"),
                 ("emre_up", "Emre rides along"), ("Scene_Vural", "The betrayal scene plays to its end"), ("emre_dead", "Emre is gone and lies in the rotunda"), ("vural_start", "Vural fights after the scene"), ("vural", "Vural is beaten by shooting him"),
                 ("vural_dead", "Vural's death scene ends"), ("Scene_Sterling", "Sterling's scene plays to its end"), ("sterling_start", "Sterling fights after the scene"), ("sterling", "Sterling is beaten by shooting him"),
                 ("sterling_dead", "Sterling's last look ends"), ("ending", "The ending plays to its last picture")):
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

    state["handle"] = unreal.register_slate_post_tick_callback(tick); builtins.aegis_ch4play_events = EVENTS; print("ch4 play-test started ->", OUT)


run()
