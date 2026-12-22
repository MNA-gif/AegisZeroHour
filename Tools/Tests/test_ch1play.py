# GDD §7.1 Chapter 1 "Rusty Rain" · play-test bot for L_Ch1_RustyRain (LDD §7 checklist item 8, level-blockout R9).
# Plays the critical path bridge -> helipad like a player: real input only (IA_Move toward the next waypoint, camera
# turned with the control rotation), and when it stops making progress it tries what a player would try: jump,
# double jump, slide, jump + dash, back off. It shoots at enemies it can see, and stays to fight every arena that starts
# (up to FIGHT_LIMIT s). God mode is on so the run reaches the end; damage taken is still counted.
# The log lists stuck spots (no way on after every move), unexpected falls, water / pit falls, enemies that do not move,
# arenas that do not finish, and the time per zone.
#
# How to run: builtins.aegis_suites = ["ch1play"]; exec(open(r"<project>/Tools/Tests/run_suites.py").read())
# Results: Saved/Tests/ch1play_results.txt (events + checks).

import unreal, builtins, math, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "ch1play_results.txt")
AS = unreal.AegisArenaState
RESULTS, EVENTS = [], []
FIGHT_LIMIT = 75.0          # s a fight may take before the bot skips the arena (logged)
REACH = 160.0               # cm, waypoint reached (2D)
SEA_Z = -300.0              # a floor below this is the sea (Chapter 2 reuses these helpers with its own value)

# Critical path of LDD v2 (x east, y north), from the bridge start to the helipad. Comments = what a player does there.
ROUTE = [("A1 bridge", -14000, 4000),       # run off the broken end, 12 m drop
         ("A2 landing", -12000, 4000), ("A2 lane", -10400, 2000),
         ("A2 pipes/block/gap", -10400, -1800),   # slide, double jump, jump + dash
         ("A2 guards", -10400, -3000), ("B1 dock ramp", -10400, -3600), ("B1 dock", -9200, -3600),
         ("B1 yard", -7000, -3600), ("B1 gate", -5000, -2700), ("T1 tunnel in", -3550, -2800),
         ("T1 tunnel out", -1550, -2800), ("C1 maze", -1000, -2900), ("C1 maze 2", -250, -2900),
         ("C1 maze 3", -250, -1900), ("C1 maze 4", 800, -1750), ("C1 maze 5", 1300, -1750), ("C1 maze 6", 1600, -2000),
         ("C2 plaza", 2450, -2800),   # ground lane north of the 2-high stack K3b (navmesh path)
         ("C2 exit", 3650, -3700), ("T2 ramp", 6450, -3700), ("D1 customs", 9250, -3700),
         ("D1 stairs", 9250, -2600), ("T3 catwalk", 9925, -2600), ("T3 catwalk N", 9925, 1800),
         ("T3 ramp down", 10450, 2700), ("E1 quay N", 12800, 2600), ("E1 quay E", 12800, -1000),
         ("E2 office", 14700, -1000), ("T4 quay", 15000, -1000), ("T4 quay end", 19000, -1100),
         ("F1 pier", 22800, -1750), ("F1 pier 2", 23300, -1750), ("F1 pier 3", 23400, -1250),   # round the high ground
         ("F2 helipad", 25600, -1100)]
ARENAS = ["B1_Yard_Storm_Director", "C2_Plaza_Arena_Director", "D2_Glass_Chrono_Director", "E1_Drydock_Storm_Director",
          "F1_Pier_Boss_StandIn_Director"]


# Ways out of the dry dock pit (x 10000..12500, y -2500..1500, floor -600): low step (-350) -> high step (-100) -> quay (0),
# as a player looks for them after dropping in during the fight.
PIT = (0, 0, 0, 0)         # the dry dock pit (x 10000..12500, y -2500..1500) was filled in on 20.12.2026
PIT_EXITS = {"NE": [(12200, 700), (12200, 950), (12200, 1250), (12200, 1750)],
             "SW": [(10900, -2100), (10900, -2350), (10300, -2350), (10300, -2750)]}


def over_pit(x, y):
    return PIT[0] < x < PIT[1] and PIT[2] < y < PIT[3]


def in_pit(x, y, feet):
    # Below the low step only: a bot on the steps is on its way out (14.12.2026: with -300 the -350 step counted as
    # "in the pit" and every climb restarted from the pit floor).
    return PIT[0] < x < PIT[1] and PIT[2] < y < PIT[3] and feet < -450


def pit_exit_route(l):
    """The flight of steps out of the pit whose foot is nearest to l, from its foot. Only called on the pit floor
    (in_pit): starting at the step nearest to l walked the bot into the 5 m side of the upper step (20.12.2026)."""
    side = min(PIT_EXITS, key=lambda k: math.hypot(PIT_EXITS[k][0][0] - l.x, PIT_EXITS[k][0][1] - l.y))
    return side, PIT_EXITS[side]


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
        self.damage = [0]
        self.pawn.on_damaged.add_callable(lambda info: self.damage.__setitem__(0, self.damage[0] + 1))
        self.labels = {a.get_actor_label(): a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)}

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def loc(self): return self.pawn.get_actor_location()
    def feet(self): return self.loc().z - self.capsule.get_scaled_capsule_half_height()
    def tap(self, action): IS.inject_action(I + action, 1.0)
    def ground(self): return self.cmc.is_moving_on_ground()

    def face(self, x, y, pitch=0.0):
        l = self.loc()
        self.pc.set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=math.degrees(math.atan2(y - l.y, x - l.x))))

    def move(self, fwd=1.0, right=0.0):
        IS.inject_action(I + "IA_Move", right, fwd, 0.0)

    def sees(self, actor):
        cam = self.pc.player_camera_manager.get_camera_location()
        t = actor.get_actor_location()
        hit = unreal.SystemLibrary.line_trace_single(self.world, cam, t, unreal.TraceTypeQuery.ECC_VISIBILITY, False,
                                                     [self.pawn, actor], unreal.DrawDebugTrace.NONE, True)
        b = hit.to_tuple() if hit else None
        return (not b) or (not b[0])


def teleport(c, x, y):
    hit = unreal.SystemLibrary.line_trace_single(c.world, unreal.Vector(x, y, 4000), unreal.Vector(x, y, -2000),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, False, [c.pawn],
                                                 unreal.DrawDebugTrace.NONE, True)
    b = hit.to_tuple() if hit else None
    z = b[5].z if b and b[0] else 0.0
    c.pawn.set_actor_location(unreal.Vector(x, y, z + c.capsule.get_scaled_capsule_half_height() + 5), False, True)
    c.cmc.stop_movement_immediately()


def ev(c, kind, text):
    l = c.loc()
    EVENTS.append("%6.1f s  %-8s (%d, %d, %d)  %s" % (c.now(), kind, l.x, l.y, c.feet(), text))


def wait(c, seconds, each=None):
    t0 = c.now()
    while c.now() - t0 < seconds:
        if each: each()
        yield


def enemies(c):
    return [e for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase) if not e.is_dead()]


def ammo(c):
    inv = c.pawn.get_weapon_inventory()
    w = inv.get_current_weapon()
    return w.get_ammo_in_magazine(), inv.get_reserve(w.get_weapon_data().get_editor_property("ammo_pool"))


def grab_loot(c, radius=1500.0, keep=None):
    """A player walks over the drops near him (ammo, health): returns True if it moved toward one."""
    near = [p for p in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisPickup)
            if (p.get_actor_location() - c.loc()).length() < radius and p.can_be_collected_by(c.pawn)
            and (keep is None or keep(p.get_actor_location()))]
    if not near:
        return False
    # Low on ammo: a player goes for the ammo boxes first, not the nearest shard.
    ammo_types = (unreal.AegisLootType.AMMO_SMALL, unreal.AegisLootType.AMMO_UNIVERSAL)
    am = [p for p in near if p.get_loot_type() in ammo_types]
    pool = am if am and sum(ammo(c)) < 30 else near
    t = min(pool, key=lambda p: (p.get_actor_location() - c.loc()).length()).get_actor_location()
    c.face(t.x, t.y)
    c.move()
    return True


def floor_z(c, x, y, top, ignore=None):
    """Height of the walkable floor under (x, y), looking down from 'top' (enemies and the bot ignored)."""
    hit = unreal.SystemLibrary.line_trace_single(c.world, unreal.Vector(x, y, top), unreal.Vector(x, y, -9000),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, False, ignore or ([c.pawn] + enemies(c)),
                                                 unreal.DrawDebugTrace.NONE, True)
    b = hit.to_tuple() if hit else None
    return b[5].z if b and b[0] else -9000.0


def sea_ahead(c, fwd, right, dist=180.0):
    """True if a step in this input direction (fwd/right as for IA_Move) lands in the sea: a player does not strafe or
    chase off the pier. Dropping into the dry dock pit is allowed (the E1 Storm is fought down there)."""
    yaw = math.radians(c.pc.get_control_rotation().yaw)
    dx = math.cos(yaw) * fwd - math.sin(yaw) * right
    dy = math.sin(yaw) * fwd + math.cos(yaw) * right
    n = math.hypot(dx, dy)
    if n < 0.01:
        return False
    l = c.loc()
    x, y = l.x + dx / n * dist, l.y + dy / n * dist
    if PIT[0] < x < PIT[1] and PIT[2] < y < PIT[3]:
        return False
    return floor_z(c, x, y, c.feet() + 150) < SEA_Z


def safe_move(c, fwd=1.0, right=0.0):
    if sea_ahead(c, fwd, right):
        if right and not sea_ahead(c, fwd, -right):
            c.move(fwd, -right)    # strafe the other way
        elif fwd > 0 and not sea_ahead(c, -fwd, right):
            c.move(-fwd, right)    # back off from the edge
        return False
    c.move(fwd, right)
    return True


VANTAGE = {}


def vantage(c, e):
    """Navmesh path to a spot on the ground from which a player sees enemy e (on a roof or behind a wall): rings of 6-16 m
    round it, not in the sea or the pit, only spots the navmesh reaches from the bot (no container tops), the shortest
    path wins. Returns the path points (list of (x, y)) or None; kept 8 s per enemy."""
    k = e.get_name()
    if k in VANTAGE and c.now() - VANTAGE[k][1] < 8.0:
        return VANTAGE[k][0]
    t = e.get_actor_location()
    l = c.loc()
    ignore = [c.pawn] + enemies(c)
    cands = []
    for r in (600.0, 900.0, 1200.0, 1600.0):
        for a in range(0, 360, 20):
            x = t.x + math.cos(math.radians(a)) * r
            y = t.y + math.sin(math.radians(a)) * r
            if PIT[0] < x < PIT[1] and PIT[2] < y < PIT[3]:
                continue
            z = floor_z(c, x, y, l.z + 400, ignore)
            if z < SEA_Z or abs(z - c.feet()) > 260:
                continue
            eye = unreal.Vector(x, y, z + 160)
            hit = unreal.SystemLibrary.line_trace_single(c.world, eye, t, unreal.TraceTypeQuery.ECC_VISIBILITY, False,
                                                         [c.pawn, e], unreal.DrawDebugTrace.NONE, True)
            b = hit.to_tuple() if hit else None
            if not (b and b[0]):
                cands.append((math.hypot(x - l.x, y - l.y), unreal.Vector(x, y, z + 20)))
    best, bl = None, 1e9
    for _, p in sorted(cands, key=lambda q: q[0])[:12]:
        path = unreal.NavigationSystemV1.find_path_to_location_synchronously(c.world, l, p)
        pts = list(path.path_points) if path and path.is_valid() else []
        if not pts or path.is_partial() or (pts[-1] - p).length() > 150:
            continue
        if path.get_path_length() < bl:
            best, bl = [(q.x, q.y) for q in pts[1:]] or [(p.x, p.y)], path.get_path_length()
    VANTAGE[k] = (best, c.now())
    return best


LAST_F = [-10.0]
FIRE_UP = [False]
AIMED = {"name": None, "hp": 0.0, "t": 0.0}
NO_HIT = {}


def shoot_nearest(c, max_dist=2500.0):
    """Aim at the nearest visible enemy and fire; returns True if it fired."""
    mag, res = ammo(c)
    w = c.pawn.get_weapon_inventory().get_current_weapon()
    if mag == 0 and res > 0 and not w.is_reloading():
        if int(c.now() * 5) % 2 == 0:   # press and release like a player (a held key gives one press; a glory kill can cancel it)
            c.tap("IA_Reload")
        return False
    best, bd = None, max_dist
    for e in enemies(c):
        d = (e.get_actor_location() - c.loc()).length()
        # Point blank counts as seen: the camera can sit inside a neighbour's capsule, which blocks the sight trace.
        # (only on the same level: an enemy on the steps above the pit is behind the wall, not in your face)
        near_same_level = d < 300 and abs(e.get_actor_location().z - c.loc().z) < 120
        if d < bd and (near_same_level or c.sees(e)) and NO_HIT.get(e.get_name(), -1.0) < c.now():
            best, bd = e, d
    if best:
        # A target that loses no health for 4 s of shooting is not really hittable from here (20.12.2026: a Glass Cannon
        # on the dry dock lip, the shots hit the pit wall): a player gives up on it for a while and moves.
        k, hp = best.get_name(), best.get_health()
        if AIMED["name"] != k or hp < AIMED["hp"] - 0.5:
            AIMED.update(name=k, hp=hp, t=c.now())
        elif c.now() - AIMED["t"] > 4.0:
            NO_HIT[k] = c.now() + 6.0
            AIMED.update(name=None)
            return False
    if not best:
        return False
    # Like a player (GDD §4.1 F): glory kill a staggered enemy in reach, stock bash only when dry (a bash cancels a reload).
    if bd < 220 and c.now() - LAST_F[0] > 1.0 and (best.is_glory_killable() or (mag + res == 0 and not w.is_reloading())):
        LAST_F[0] = c.now()   # one F a second at most: a missed glory kill becomes a bash, then keep shooting
        cam = c.pc.player_camera_manager.get_camera_location()
        c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, best.get_actor_location()))
        c.tap("IA_Execute")
        return True
    cam = c.pc.player_camera_manager.get_camera_location()
    r = unreal.MathLibrary.find_look_at_rotation(cam, best.get_actor_location())
    if abs(r.pitch) > 65.0:
        # Straight above or below (an enemy on the pit edge over you): the view pitch is clamped, so back off for an angle.
        t = best.get_actor_location()
        l = c.loc()
        c.face(2 * l.x - t.x, 2 * l.y - t.y)
        if not safe_move(c):
            # Backing off is blocked (the edge of a container top with the enemy right under it, 17.12.2026): a player
            # would step down to it instead. A drop of a few metres is fine; the pit has its own way out.
            c.face(t.x, t.y)
            c.move(1.0, 0.0)
        return True
    c.pc.set_control_rotation(r)
    FIRE_UP[0] = not FIRE_UP[0]
    if FIRE_UP[0]:   # press, release next frame: a pump shotgun (Breacher) fires once per press, a held key fires it once
        c.tap("IA_Fire")
    return True


# Moves a player tries when it does not get closer to the waypoint, in this order.
UNSTICK = ["jump", "double", "slide", "jumpdash", "back", "double", "left", "right", "jumpdash"]


def unstick(c, how, wx, wy):
    if how == "jump":
        c.tap("IA_Jump"); yield from wait(c, 0.6, lambda: (c.face(wx, wy), c.move()))
    elif how == "double":
        c.tap("IA_Jump"); yield from wait(c, 0.3, lambda: (c.face(wx, wy), c.move()))
        c.tap("IA_Jump"); yield from wait(c, 0.9, lambda: (c.face(wx, wy), c.move()))
    elif how == "slide":
        yield from wait(c, 0.7, lambda: (c.face(wx, wy), c.move(), IS.inject_action(I + "IA_Slide", 1.0)))
    elif how == "jumpdash":
        c.tap("IA_Jump"); yield from wait(c, 0.25, lambda: (c.face(wx, wy), c.move()))
        c.tap("IA_Dash"); yield from wait(c, 0.8, lambda: (c.face(wx, wy), c.move()))
    elif how == "back":
        yield from wait(c, 0.8, lambda: (c.face(wx, wy), c.move(-1.0)))
    elif how in ("left", "right"):
        yield from wait(c, 0.8, lambda: (c.face(wx, wy), c.move(0.3, -1.0 if how == "left" else 1.0)))


def fight(c, d, name):
    """Stay and fight an active arena like a player: shoot the nearest visible enemy, strafe, close in if none seen."""
    t0 = c.now()
    ev(c, "ARENA", "%s started (%d waves), ammo %s" % (name, d.get_wave_count(), ammo(c)))
    seen_pos = {}
    stuck_logged = set()
    side = [1.0, c.now()]
    blind = {"since": c.now(), "exit": None, "i": 0}
    chase = {"t": c.now(), "d": 1e9, "vantage_until": 0.0, "target": None}

    def climb_out():
        """In the pit with nobody in sight: a player takes the nearest steps up to see the quay."""
        l = c.loc()
        if blind["exit"] is None:
            blind["exit"], _ = pit_exit_route(l)
            blind["i"] = 0
            ev(c, "PIT", "nobody in sight from the pit, climbing out by the %s steps" % blind["exit"])
        pts = PIT_EXITS[blind["exit"]]
        x, y = pts[min(blind["i"], len(pts) - 1)]
        if math.hypot(x - l.x, y - l.y) < 120:
            blind["i"] += 1
        c.face(x, y)
        c.move()
        if c.ground() and int(c.now() * 2) % 3 == 0 and c.cmc.velocity.length() < 50:
            c.tap("IA_Jump")

    def step():
        if c.now() - side[1] > 1.5:
            side[0], side[1] = -side[0], c.now()
        mag, res = ammo(c)
        # GDD §4.8 loop: a glory-staggered enemy nearby is worth running to (armor shards, need drops x1.5).
        al = d.get_alive_enemies()
        gk = [e for e in al if e.is_glory_killable() and (e.get_actor_location() - c.loc()).length() < 900]
        close = [e for e in al if not e.is_glory_killable() and (e.get_actor_location() - c.loc()).length() < 500]
        if gk and not close:   # never run past enemies in your face: shoot them first
            t = min(gk, key=lambda e: (e.get_actor_location() - c.loc()).length())
            if (t.get_actor_location() - c.loc()).length() > 200:
                c.face(t.get_actor_location().x, t.get_actor_location().y)
                safe_move(c)
                return
        if mag + res == 0:
            # Dry: switch to the next weapon that has ammo, like a player would (GDD §4.6 weapon wheel / number keys).
            inv = c.pawn.get_weapon_inventory()
            for slot in (1, 4, 5, 6, 7, 2):   # number keys; 2 = the pistol, never out of ammo
                IS.inject_action(I + "IA_WeaponSlot", float(slot))
                if sum(ammo(c)) > 0:
                    break
        # Loot only when nobody is in your face: walking into a fuel tanker after an ammo box while three Rushers hit
        # you stalled the yard arena for 75 s (17.12.2026).
        if mag + res < 30 and not close and grab_loot(c):
            return
        l = c.loc()
        if in_pit(l.x, l.y, c.feet()) and c.now() - blind["since"] > 3.0:
            climb_out()
            if shoot_nearest(c):
                blind["since"] = c.now()
            return
        if not shoot_nearest(c):
            al = d.get_alive_enemies()
            if al:
                t = min(al, key=lambda e: (e.get_actor_location() - c.loc()).length())
                tl = t.get_actor_location()
                dist = (tl - c.loc()).length()
                # Walking at an enemy you cannot see (a Lookout on a roof) ends against the wall under it: when that
                # gets no closer for 2 s, or it is far above, go to a spot that sees it, like a player looks for an angle.
                if chase["target"] != t.get_name():
                    chase.update(target=t.get_name(), t=c.now(), d=dist)
                elif dist < chase["d"] - 80:
                    chase.update(t=c.now(), d=dist)
                if c.now() - chase["t"] > 2.0 or tl.z - c.loc().z > 300:
                    chase["vantage_until"] = max(chase["vantage_until"], c.now() + 6.0)
                    chase.update(t=c.now(), d=dist)
                path = vantage(c, t) if c.now() < chase["vantage_until"] else None
                while path and math.hypot(path[0][0] - c.loc().x, path[0][1] - c.loc().y) < 120:
                    path.pop(0)   # walk the navmesh path point by point
                if path:
                    c.face(path[0][0], path[0][1])
                else:
                    c.face(tl.x, tl.y)
                safe_move(c, 1.0, 0.0)
        else:
            blind["since"] = c.now()
            chase.update(t=c.now(), d=1e9, target=None)
            if not safe_move(c, 0.0, side[0]):
                side[0], side[1] = -side[0], c.now()
        if int(c.now() * 2) % 2 == 0:
            for e in d.get_alive_enemies():
                k = e.get_name()
                p = e.get_actor_location()
                if k not in seen_pos:
                    seen_pos[k] = (p, c.now())
                elif (p - seen_pos[k][0]).length() > 80:
                    seen_pos[k] = (p, c.now())
                elif c.now() - seen_pos[k][1] > 10 and k not in stuck_logged and (p - c.loc()).length() > 700 and not c.sees(e):
                    stuck_logged.add(k)
                    EVENTS.append("%6.1f s  %-8s (%d, %d, %d)  %s %s did not move for 10 s, out of sight, %.0f m from the player" % (
                        c.now(), "ENEMY", p.x, p.y, p.z, name, e.get_class().get_name().replace("_C", ""),
                        (p - c.loc()).length() / 100))
    diag = [c.now()]   # a DIAG line every 3 s: what the bot aims at, ammo, the nearest enemy (read it when an arena is not finished)
    while d.get_state() == AS.ACTIVE and c.now() - t0 < FIGHT_LIMIT:
        step()
        if c.now() - diag[0] > 3.0:
            diag[0] = c.now()
            cam = c.pc.player_camera_manager.get_camera_location()
            fwd = c.pc.get_control_rotation().get_forward_vector()
            h = unreal.SystemLibrary.line_trace_single(c.world, cam, cam + fwd * 3000, unreal.TraceTypeQuery.ECC_VISIBILITY, False, [c.pawn],
                                                       unreal.DrawDebugTrace.NONE, True)
            t = h.to_tuple() if h else None
            act = next((x for x in t if isinstance(x, unreal.Actor)), None) if t and t[0] else None
            comp = next((x for x in t if isinstance(x, unreal.PrimitiveComponent)), None) if t and t[0] else None
            al = d.get_alive_enemies()
            near_e = min(al, key=lambda e: (e.get_actor_location() - c.loc()).length()) if al else None
            ev(c, "DIAG", "ammo %s, aim hits %s/%s at %.0f cm, nearest %s %.0f cm hp %.0f sees %s, glory %s" % (
                ammo(c), act.get_name() if act else None, comp.get_name() if comp else None,
                (t[5] - cam).length() if t and t[0] else -1, near_e.get_name() if near_e else None,
                (near_e.get_actor_location() - c.loc()).length() if near_e else -1, near_e.get_health() if near_e else -1,
                c.sees(near_e) if near_e else None, c.pawn.is_in_glory_kill()))
        yield
    if d.get_state() == AS.ACTIVE:
        al = d.get_alive_enemies()
        ev(c, "ARENA", "%s NOT finished after %.0f s (ammo %s): wave %d/%d, alive %d at %s -> skipped" % (
            name, FIGHT_LIMIT, ammo(c), d.get_current_wave() + 1, d.get_wave_count(), len(al),
            [(round(e.get_actor_location().x), round(e.get_actor_location().y), round(e.get_actor_location().z)) for e in al][:6]))
        c.console("aegis.Arena.Skip")
        yield from wait(c, 0.5)
        return False
    ev(c, "ARENA", "%s finished in %.0f s, ammo %s" % (name, c.now() - t0, ammo(c)))
    return True


def playthrough(c):
    yield
    c.console("aegis.God 1")
    dirs = {n: c.labels.get(n) for n in ARENAS}
    fought, finished = set(), set()
    stuck_spots, falls, water = [], [], []
    t_start = c.now()
    zone_t = {}
    air = {"z": None, "planned": True}       # the first fall (bridge) is planned
    todo = list(ROUTE)
    detours = [0]
    while todo:
        wname, wx, wy = todo.pop(0)
        # dropped into the pit and the next point is outside: climb out by the nearest steps first
        l = c.loc()
        if detours[0] < 4 and in_pit(l.x, l.y, c.feet()) and not wname.startswith("E1 pit exit") \
                and not (PIT[0] < wx < PIT[1] and PIT[2] < wy < PIT[3]):
            detours[0] += 1
            side, pts = pit_exit_route(l)
            ev(c, "PIT", "in the dry dock pit, climbing out by the %s steps" % side)
            todo = [("E1 pit exit %s" % side, x, y) for x, y in pts] + [(wname, wx, wy)] + todo
            continue
        t_wp = c.now()
        tries, best = 0, None
        last_check = (c.now(), math.hypot(wx - c.loc().x, wy - c.loc().y))
        while math.hypot(wx - c.loc().x, wy - c.loc().y) > REACH:
            l = c.loc()
            if detours[0] < 4 and in_pit(l.x, l.y, c.feet()) and not wname.startswith("E1 pit exit") \
                    and not (PIT[0] < wx < PIT[1] and PIT[2] < wy < PIT[3]):
                detours[0] += 1
                side, pts = pit_exit_route(l)
                ev(c, "PIT", "fell into the dry dock pit, climbing out by the %s steps" % side)
                todo = [("E1 pit exit %s" % side, x, y) for x, y in pts] + [(wname, wx, wy)] + todo
                break
            # arenas that started (walk-in trigger or Storm) are fought on the spot
            for n, d in dirs.items():
                if d and n not in fought and d.get_state() == AS.ACTIVE:
                    fought.add(n)
                    ok = yield from fight(c, d, n.replace("_Director", ""))
                    if ok:
                        finished.add(n)
                    last_check = (c.now(), math.hypot(wx - c.loc().x, wy - c.loc().y))
            # falls
            if not c.ground():
                air["z"] = c.feet() if air["z"] is None else max(air["z"], c.feet())
            elif air["z"] is not None:
                drop = air["z"] - c.feet()
                # dropping into the dry dock pit is the Storm way in (LDD E1), not an accident
                if drop > 450 and not air["planned"] and not over_pit(c.loc().x, c.loc().y):
                    falls.append((round(c.loc().x), round(c.loc().y), round(drop)))
                    ev(c, "FALL", "unplanned drop of %.0f cm on the way to %s" % (drop, wname))
                if drop > 450:
                    air["planned"] = False
                air["z"] = None
            if c.feet() < SEA_Z and not over_pit(c.loc().x, c.loc().y) and (not water or c.now() - water[-1][2] > 5):
                water.append((round(c.loc().x), round(c.loc().y), c.now()))
                ev(c, "WATER", "below -300 (sea or pit) on the way to %s" % wname)
            # move + shoot what is in the way
            c.face(wx, wy)
            c.move()
            if int(c.now() * 4) % 3 == 0:
                if shoot_nearest(c, 1500):
                    c.face(wx, wy)
            # progress check every 0.7 s
            if c.now() - last_check[0] > 0.7:
                dist = math.hypot(wx - c.loc().x, wy - c.loc().y)
                if last_check[1] - dist < 60 and c.ground():
                    if tries < len(UNSTICK):
                        yield from unstick(c, UNSTICK[tries], wx, wy)
                        tries += 1
                    else:
                        stuck_spots.append((wname, round(c.loc().x), round(c.loc().y), round(c.feet())))
                        ev(c, "STUCK", "no way on toward %s after %s -> teleported" % (wname, ", ".join(UNSTICK)))
                        teleport(c, wx, wy)
                        tries = 0
                elif last_check[1] - dist >= 60:
                    if tries >= 2:
                        ev(c, "HARD", "needed %s to get on toward %s" % (", ".join(UNSTICK[:tries]), wname))
                    tries = 0
                last_check = (c.now(), math.hypot(wx - c.loc().x, wy - c.loc().y))
            if c.now() - t_wp > 90:
                ev(c, "STUCK", "90 s without reaching %s -> teleported" % wname)
                stuck_spots.append((wname, round(c.loc().x), round(c.loc().y), round(c.feet())))
                teleport(c, wx, wy)
                t_wp = c.now()
            yield
        zone = wname.split()[0]
        zone_t[zone] = zone_t.get(zone, 0.0) + (c.now() - t_wp)
    total = c.now() - t_start
    ev(c, "END", "helipad reached in %.0f s (%s)" % (total, ", ".join("%s %.0f" % kv for kv in zone_t.items())))
    check("The bot plays bridge -> helipad without a stuck spot", not stuck_spots, "%s" % stuck_spots)
    check("No unplanned drop > 4.5 m on the critical path", not falls, "%s" % falls)
    check("No fall into the sea on the critical path (the dry dock pit has ways out, checked by the stuck rule)", not water, "%s" % [w[:2] for w in water])
    check("Every arena on the path starts and is finished by fighting (%d s limit each)" % FIGHT_LIMIT,
          fought == set(n for n in ARENAS if dirs[n]) and finished == fought,
          "started %s, finished %s" % (sorted(x.split("_Director")[0] for x in fought), sorted(x.split("_Director")[0] for x in finished)))
    check("Run time recorded (LDD target with fights 16-20 min for a human; bot time is a lower bound)", True,
          "%.0f s, damage events %d" % (total, c.damage[0]))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear(); EVENTS.clear(); VANTAGE.clear()
    c = Ctx()
    state = {"gen": playthrough(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.God 0")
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
    builtins.aegis_ch1play_events = EVENTS
    print("ch1 play-test started ->", OUT)


run()
