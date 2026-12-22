# GDD §7.2 Chapter 2 "White Silence" · play-test bot for L_Ch2_WhiteSilence, the Chapter 2 twin of test_ch1play.py
# (whose helpers it reuses: real IA_Move / IA_Jump / IA_Dash / IA_Fire input, fighting every arena, unstick moves).
# Plays cargo plane -> elevator -> cooling tunnels -> Emre's door -> pod hall -> turbine jumps -> Frost -> control room
# like a player: no teleports except after 90 s without progress (logged as STUCK). God mode is on so the run reaches
# the end; damage taken is still counted. Jumps are taken at the platform edge: a jump for short gaps, a double jump for
# medium ones, jump + dash for the long ones, as a player would. Falls into the turbine pit are logged.
#
# How to run: builtins.aegis_suites = ["ch2play"]; exec(open(r"<project>/Tools/Tests/run_suites.py").read())
# Results: Saved/Tests/ch2play_results.txt (events + checks).

import unreal, builtins, math, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
_src = open(os.path.join(PROJECT, "Tools", "Tests", "test_ch1play.py"), encoding="utf-8").read()
exec(compile(_src[:_src.rindex("\nrun()")], "test_ch1play.py", "exec"), globals())   # helpers only, not its run()

OUT = os.path.join(PROJECT, "Saved", "Tests", "ch2play_results.txt")
Z = -2400.0
SEA_Z = Z - 400.0          # below the facility floor = the turbine pit (8 m); the snowfield and shaft are above it
PIT = (0, 0, 0, 0)         # no dry dock here
PIT_EXITS = {}
FIGHT_LIMIT = 90.0
RESULTS, EVENTS = [], []

# Steps: ("walk", name, x, y) | ("ride", name) elevator | ("hack", terminal label, x, y) stay near until Emre is done |
# ("jump", name, x, y) cross a gap to the platform at (x, y) | ("boss", label) | ("exit",)
ROUTE = [("walk", "T1 plane", -4600, 0), ("walk", "T1 ramp door", -3300, 0), ("walk", "Z1 rim", -2300, 0),
         ("ride", "Z1 elevator"),
         ("walk", "Z1 shaft floor", 300, 0), ("walk", "Z1 shaft exit", 1900, 0),
         ("walk", "Z2 tunnel", 3500, 0), ("walk", "Z2 tunnel mid", 6500, 0), ("walk", "Z2 door", 9300, 300),
         ("hack", "Z2_HackTerminal_Door1", 9450, 300),
         ("walk", "Z3 door", 10400, 0), ("walk", "Z3 aisle", 14000, 0), ("walk", "Z3 exit", 17700, 0),
         ("walk", "Z4 landing", 18300, 0), ("walk", "Z4 platform 1", 18800, 0),
         ("jump", "Z4 platform 2", 19700, 500), ("jump", "Z4 platform 3", 20800, -400), ("jump", "Z4 platform 4", 21900, 300),
         ("jump", "Z4 platform 5", 23000, 0), ("jump", "Z4 platform 6", 23700, 0), ("walk", "Z4 door", 24200, 0),
         ("walk", "Z5 pod", 25000, 0), ("walk", "Z5 yard door", 26200, 0),
         ("hack", "Z6_HackTerminal_Laser3", 28200, 0), ("hack", "Z6_HackTerminal_Laser1", 27200, -2800),
         ("hack", "Z6_HackTerminal_Laser2", 27200, 2800),
         ("boss", "Z6_Boss_WardenFrost"),
         ("walk", "Z6 Kodiak", 33600, 1500), ("walk", "Z6 yard exit", 33900, 0), ("walk", "Z7 control room", 34700, 0),
         ("exit",)]
ARENAS = ["Z1_ShaftAmbush_Director", "Z2_CoolingHall_Director", "Z2_HackDoorHold_Director", "Z3_PodHall_Director",
          "Z6_FrostGuards_Director"]


def teleport(c, x, y):
    """test_ch1play.teleport looks down from z 4000, which lands on the snow above the facility: inside (x > -1800) look
    down from under the ceilings instead."""
    top = Z + 900 if x > -1800 else 4000
    z = floor_z(c, x, y, top)
    c.pawn.set_actor_location(unreal.Vector(x, y, z + c.capsule.get_scaled_capsule_half_height() + 5), False, True)
    c.cmc.stop_movement_immediately()


_shoot = shoot_nearest
SWITCH = [-10.0]


def shoot_nearest(c, max_dist=2500.0):
    """Like a player with the Breacher (GDD §7.2 shotgun lesson): the shotgun for enemies within 9 m (Ice Breaker shields),
    the Wraith further away (number keys = EquipSlot)."""
    al = enemies(c)
    if al and c.now() - SWITCH[0] > 1.0:
        d = min((e.get_actor_location() - c.loc()).length() for e in al)
        inv = c.pawn.get_weapon_inventory()
        ids = [str(n) for n in inv.get_weapon_ids()]
        want = "Breacher" if d < 900 else ("Kodiak" if "Kodiak" in ids else "Wraith")
        cur = inv.get_current_weapon()
        if want in ids and cur and want not in cur.get_weapon_data().get_name() and not cur.is_reloading():
            inv.equip_slot(ids.index(want))
            SWITCH[0] = c.now()
    return _shoot(c, max_dist)


def ch2_ctx():
    c = Ctx()
    c.labels = {a.get_actor_label(): a for a in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.Actor)}
    return c


def fight_arenas(c, dirs, fought, finished):
    """Arenas that started on the way are fought on the spot (test_ch1play.fight)."""
    for n, d in dirs.items():
        if d and n not in fought and d.get_state() == AS.ACTIVE:
            fought.add(n)
            ok = yield from fight(c, d, n.replace("_Director", ""))
            if ok:
                finished.add(n)


def walk_to(c, wname, wx, wy, st):
    """test_ch1play's waypoint loop: move + shoot, unstick moves when no progress, 90 s -> STUCK + teleport."""
    t_wp = c.now()
    tries = 0
    last = (c.now(), math.hypot(wx - c.loc().x, wy - c.loc().y))
    while math.hypot(wx - c.loc().x, wy - c.loc().y) > REACH:
        n_fought = len(st["fought"])
        yield from fight_arenas(c, st["dirs"], st["fought"], st["finished"])
        if len(st["fought"]) != n_fought:   # the fight's time is not time lost on the way
            t_wp = c.now()
            last = (c.now(), math.hypot(wx - c.loc().x, wy - c.loc().y))
        track_falls(c, wname, st)
        c.face(wx, wy)
        c.move()
        if int(c.now() * 4) % 3 == 0 and shoot_nearest(c, 1500):
            c.face(wx, wy)
        if c.now() - last[0] > 0.7:
            dist = math.hypot(wx - c.loc().x, wy - c.loc().y)
            if last[1] - dist < 60 and c.ground():
                if tries < len(UNSTICK):
                    yield from unstick(c, UNSTICK[tries], wx, wy)
                    tries += 1
                else:
                    st["stuck"].append((wname, round(c.loc().x), round(c.loc().y), round(c.feet())))
                    ev(c, "STUCK", "no way on toward %s after %s -> teleported" % (wname, ", ".join(UNSTICK)))
                    teleport(c, wx, wy)
                    tries = 0
            elif last[1] - dist >= 60:
                if tries >= 2:
                    ev(c, "HARD", "needed %s to get on toward %s" % (", ".join(UNSTICK[:tries]), wname))
                tries = 0
            last = (c.now(), math.hypot(wx - c.loc().x, wy - c.loc().y))
        if c.now() - t_wp > 90:
            ev(c, "STUCK", "90 s without reaching %s -> teleported" % wname)
            st["stuck"].append((wname, round(c.loc().x), round(c.loc().y), round(c.feet())))
            teleport(c, wx, wy)
            t_wp = c.now()
        yield


def track_falls(c, wname, st):
    if c.feet() < Z - 300 and c.loc().x > 18000 and c.loc().x < 24000 and not st.get("in_pit"):
        st["in_pit"] = True
        st["falls"].append((wname, round(c.loc().x), round(c.loc().y)))
        ev(c, "FALL", "fell into the turbine pit on the way to %s" % wname)


def gap_ahead(c, tx, ty):
    """From the platform edge: length of the gap toward (tx, ty) (first floor within 100 cm of the feet)."""
    l = c.loc()
    d = math.hypot(tx - l.x, ty - l.y)
    ux, uy = (tx - l.x) / d, (ty - l.y) / d
    drop = None
    for s in range(30, int(d) + 60, 30):
        near = abs(floor_z(c, l.x + ux * s, l.y + uy * s, c.feet() + 150) - c.feet()) < 100
        if drop is None and not near:
            drop = s
        elif drop is not None and near:
            return s - drop
    return d


def blade_thetas(h):
    """Angles (deg) of a turbine's blades in its YZ plane, read from the blade components (hub = actor location)."""
    hub = h.get_actor_location()
    out = []
    for m in h.get_components_by_class(unreal.StaticMeshComponent):
        p = m.get_world_location()
        if (p - hub).length() > 100:
            out.append(math.degrees(math.atan2(p.z - hub.z, p.y - hub.y)))
    return out


def blade_in_way(h, theta, y_p):
    """True if a blade at angle theta covers the player's body (feet Z .. Z + 200) at path position y_p."""
    hub = h.get_actor_location()
    s, co = math.sin(math.radians(theta)), math.cos(math.radians(theta))
    if s <= 0.05:
        return False
    for z in (Z - 20, Z + 90, Z + 200):
        r = (z - hub.z) / s
        if 0 < r < h.get_editor_property("blade_length") + 60 and abs(hub.y + r * co - y_p) < h.get_editor_property("blade_width") / 2 + 60:
            return True
    return False


def wait_for_blades(c, wx, wy, st):
    """A player watches the rotor between him and the next platform and runs when the blade has passed: the time he
    reaches the rotor plane (running from here) must be clear for +-0.5 s."""
    l = c.loc()
    rotors = [h for h in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisRotatingHazard)
              if min(l.x, wx) < h.get_actor_location().x < max(l.x, wx)]
    if not rotors:
        return
    h = rotors[0]
    hx = h.get_actor_location().x
    a0, th0 = h.get_angle(), blade_thetas(h)
    yield from wait(c, 0.1)
    da = h.get_angle() - a0
    th1 = blade_thetas(h)
    sign = 1.0 if (th1[0] - th0[0] + 540) % 360 - 180 > 0 else -1.0
    w = sign * abs(h.get_editor_property("degrees_per_second"))
    t0 = c.now()
    while c.now() - t0 < 8.0:
        l = c.loc()
        t_cross = abs(hx - l.x) / 900.0 + 0.15
        y_cross = l.y + (wy - l.y) * min(1.0, abs(hx - l.x) / max(1.0, abs(wx - l.x)))
        ths = blade_thetas(h)
        clear = all(not blade_in_way(h, th + w * (t_cross + dt), y_cross) for th in ths for dt in (-0.5, -0.35, -0.2, 0.0, 0.2, 0.35, 0.5))
        if clear:
            ev(c, "BLADE", "rotor at x %d clear in %.2f s after %.1f s of waiting" % (hx, t_cross, c.now() - t0))
            return
        c.face(wx, wy)
        yield
    ev(c, "BLADE", "rotor at x %d never clear in 8 s, going anyway" % hx)


def jump_to(c, wname, wx, wy, st):
    """Run at the platform and take off at the edge: jump (gap <= 300), double jump (<= 550), jump + dash (longer)."""
    yield from wait_for_blades(c, wx, wy, st)
    t0 = c.now()
    took = None
    while c.now() - t0 < 12.0:
        l = c.loc()
        if math.hypot(wx - l.x, wy - l.y) < 220 and c.ground() and abs(c.feet() - Z) < 60:
            ev(c, "JUMP", "%s: landed (%s)" % (wname, took or "walked"))
            return
        if c.feet() < Z - 300:
            break
        c.face(wx, wy)
        c.move()
        if took is None and c.ground():
            yaw = math.atan2(wy - l.y, wx - l.x)
            if floor_z(c, l.x + math.cos(yaw) * 90, l.y + math.sin(yaw) * 90, c.feet() + 150) < c.feet() - 300:
                gap = gap_ahead(c, wx, wy)
                took = "jump" if gap <= 300 else ("double jump" if gap <= 550 else "jump + dash")
                ev(c, "JUMP", "%s: gap %d cm -> %s" % (wname, gap, took))
                c.tap("IA_Jump")
                yield from wait(c, 0.22, lambda: (c.face(wx, wy), c.move()))
                if took == "double jump":
                    c.tap("IA_Jump")
                elif took == "jump + dash":
                    c.tap("IA_Dash")
        yield
    track_falls(c, wname, st)
    if c.feet() < Z - 300:
        # A player walks the pit stairs back up (south wall) and tries again from the stairs top: the bot is put back on
        # the platform it jumped from instead, like a retry (the fall itself is what the report is about).
        st["retries"] = st.get("retries", 0) + 1
        yield from wait(c, 1.0)
        back = st["last_platform"]
        teleport(c, back[0], back[1])
        st["in_pit"] = False
        if st["retries"] <= 3:
            ev(c, "RETRY", "back on %s, jumping again to %s" % (back, wname))
            yield from jump_to(c, wname, wx, wy, st)
        else:
            ev(c, "STUCK", "3 falls on the way to %s -> teleported" % wname)
            st["stuck"].append((wname, round(wx), round(wy), Z))
            teleport(c, wx, wy)
    else:
        ev(c, "STUCK", "no landing on %s after 12 s -> teleported" % wname)
        st["stuck"].append((wname, round(c.loc().x), round(c.loc().y), round(c.feet())))
        teleport(c, wx, wy)


def ride(c, st):
    el = list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisElevator))[0]
    p = el.get_actor_location()
    yield from walk_to(c, "Z1 elevator", p.x, p.y, st)
    t0 = c.now()
    while not el.has_arrived() and c.now() - t0 < 40:
        if not el.is_moving() and c.now() - t0 > 6:
            break
        yield
    ok = el.has_arrived() and abs(c.feet() - Z) < 120
    ev(c, "RIDE", "elevator %s after %.0f s, feet %d" % ("arrived" if ok else "did NOT bring the player down", c.now() - t0, c.feet()))
    st["ride"] = ok


def hold_hack(c, label, sx, sy, st):
    term = c.labels.get(label)
    yield from walk_to(c, label + " stand", sx, sy, st)
    t0 = c.now()
    side = [1.0, c.now()]
    while term and not term.is_done() and c.now() - t0 < 150:
        yield from fight_arenas(c, st["dirs"], st["fought"], st["finished"])
        if c.now() - side[1] > 1.5:
            side[0], side[1] = -side[0], c.now()
        l = c.loc()
        if not shoot_nearest(c, 3000):
            if math.hypot(sx - l.x, sy - l.y) > 300:
                c.face(sx, sy)
                c.move()
        elif math.hypot(sx - l.x, sy - l.y) < 900:
            safe_move(c, 0.0, side[0])
        yield
    done = bool(term and term.is_done())
    ev(c, "HACK", "%s %s after %.0f s (progress %.2f, blocked %s)" % (label, "done" if done else "NOT done", c.now() - t0,
                                                                     term.get_progress() if term else -1, term and term.is_blocked()))
    st["hacks"][label] = done


def boss_fight(c, label, st):
    # By class, not by label: another actor in the PIE world carries the same label (hp 0, no boss component).
    boss = next((e for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase)
                 if e.get_boss() and label in e.get_actor_label()), None)
    if boss is None:
        ev(c, "BOSS", "%s is gone before the player fought him (killed during the laser phase)" % label)
        st["boss"] = False
        return
    t0 = c.now()
    side = [1.0, c.now()]
    ev(c, "BOSS", "%s fight, hp %.0f, ammo %s, weapons %s" % (label, boss.get_health(), ammo(c),
                                                             [str(n) for n in c.pawn.get_weapon_inventory().get_weapon_ids()]))
    last_hp = (boss.get_health(), c.now())
    while not boss.is_dead() and c.now() - t0 < 300:
        if c.now() - side[1] > 1.5:
            side[0], side[1] = -side[0], c.now()
        mag, res = ammo(c)
        if mag + res == 0:
            for slot in (1, 4, 5, 6, 7, 2):   # number keys; 2 = the pistol, never out of ammo
                IS.inject_action(I + "IA_WeaponSlot", float(slot))
                if sum(ammo(c)) > 0:
                    break
        if mag + res < 20 and grab_loot(c, 2500):
            yield
            continue
        if shoot_nearest(c, 5000):
            safe_move(c, 0.0, side[0])
        else:
            b = boss.get_actor_location()
            c.face(b.x, b.y)
            safe_move(c)
        if c.now() - last_hp[1] > 15:
            if abs(boss.get_health() - last_hp[0]) < 1:
                ev(c, "BOSS", "no damage on %s for 15 s (hp %.0f, ammo %s, phase %d)" % (
                    label, boss.get_health(), ammo(c), boss.get_boss().get_phase_index()))
            last_hp = (boss.get_health(), c.now())
        yield
    st["boss"] = boss.is_dead()
    ev(c, "BOSS", "%s %s after %.0f s (hp %.0f)" % (label, "defeated" if boss.is_dead() else "NOT defeated", c.now() - t0, boss.get_health()))
    if not boss.is_dead():
        unreal.AegisDamageLibrary.apply_damage(c.pawn, boss, 1.0e6, unreal.GameplayTag(), None)
        yield from wait(c, 2.0)


def playthrough(c):
    yield
    c.console("aegis.God 1")
    st = {"dirs": {n: c.labels.get(n) for n in ARENAS}, "fought": set(), "finished": set(), "stuck": [], "falls": [],
          "hacks": {}, "boss": False, "ride": False, "last_platform": (18800, 0)}
    t_start = c.now()
    ev(c, "START", "weapons %s, ammo %s" % ([str(n) for n in c.pawn.get_weapon_inventory().get_weapon_ids()], ammo(c)))
    zone_t = {}
    route = list(ROUTE)
    start = getattr(builtins, "aegis_ch2play_from", None)   # dev runs: start at a step (its position), skip the ones before
    if start:
        i = next(k for k, s in enumerate(route) if len(s) > 2 and s[1] == start)
        teleport(c, route[i][2], route[i][3])
        for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisCompanion):   # Emre comes along
            e.set_actor_location(c.loc() + unreal.Vector(-200, 150, 0), False, True)
        route = route[i:]
        st["partial"] = start
        ev(c, "START", "dev run from %s" % start)
    for step in route:
        t = c.now()
        kind = step[0]
        if kind == "walk":
            yield from walk_to(c, step[1], step[2], step[3], st)
            if step[1].startswith("Z4 platform"):
                st["last_platform"] = (step[2], step[3])
        elif kind == "jump":
            yield from jump_to(c, step[1], step[2], step[3], st)
            st["last_platform"] = (step[2], step[3])
        elif kind == "ride":
            yield from ride(c, st)
        elif kind == "hack":
            yield from hold_hack(c, step[1], step[2], step[3], st)
        elif kind == "boss":
            yield from boss_fight(c, step[1], st)
        elif kind == "exit":
            ui = unreal.AegisInGameUISubsystem.get(c.world)
            ex = list(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisChapterExit))[0]
            e = ex.get_actor_location()
            yield from walk_to(c, "Z7 chapter exit", e.x, e.y, st)
            opened = False
            for _ in range(120):
                yield
                if ui.is_report_open():
                    opened = True
                    break
            st["report"] = opened
            ev(c, "END", "chapter exit %s" % ("opened the chapter report" if opened else "did NOT open the report"))
        name = step[1] if len(step) > 1 else "exit"
        zone = name.split()[0].split("_")[0]
        zone_t[zone] = zone_t.get(zone, 0.0) + (c.now() - t)
    total = c.now() - t_start
    ev(c, "END", "run %.0f s (%s), damage events %d" % (total, ", ".join("%s %.0f" % kv for kv in zone_t.items()), c.damage[0]))
    dirs = st["dirs"]
    check("The bot plays plane -> control room without a stuck spot", not st["stuck"], "%s" % st["stuck"])
    check("The elevator takes the player down the shaft", st["ride"], "")
    check("No fall into the turbine pit (jumps from the platform edges)", not st["falls"], "%s" % st["falls"])
    check("Emre finishes every hack while the player guards him (door + 3 laser terminals)",
          len(st["hacks"]) == 4 and all(st["hacks"].values()), "%s" % st["hacks"])
    check("Every arena on the path starts and is finished by fighting (%d s limit each)" % FIGHT_LIMIT,
          st["fought"] == set(n for n in ARENAS if dirs[n]) and st["finished"] == st["fought"],
          "started %s, finished %s" % (sorted(x.split("_Director")[0] for x in st["fought"]),
                                       sorted(x.split("_Director")[0] for x in st["finished"])))
    check("Warden Frost is beaten by shooting him (300 s limit)", st["boss"], "")
    check("Walking into the control room ends the chapter (report)", st.get("report", False), "")
    check("Run time recorded (bot time is a lower bound for a human)", True, "%.0f s" % total)


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear(); EVENTS.clear(); VANTAGE.clear()
    c = ch2_ctx()
    state = {"gen": playthrough(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        try:
            c.console("aegis.God 0")
        except Exception:
            pass
        unreal.PerformanceService.set_background_throttling(True)
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines = ["EVENT " + e for e in EVENTS] + ["%s  %s  (%s)" % r for r in RESULTS] + [
            "TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed)]
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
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
    builtins.aegis_ch2play_events = EVENTS
    print("ch2 play-test started ->", OUT)


run()
