# GDD §4.8 Glory Kill animations · PIE test of the animated executions: 3 directions (front / back / from the air) x
# 3 variations = 9 first-person moves (Tools/Content/fp_glory_moves.py), and the six of GDD §19.9 (floor stomp, leg rip, both
# arms, knee stomp, arm rip from behind, landing stomp; up to 2.32 s).
# Every move: runs its time on the arms rig, lands its blows (the enemy flinches), kills with kill type GloryKill,
# the player stays invulnerable, the look direction comes back; moves with a Gore key take the head / arm off.
# The automatic choice: direction from where the player stands (front / behind / falling), never the same move twice.
# Run in PIE on L_Test_Movement:  exec(open(r"<project>/Tools/Tests/test_glory.py", encoding="utf-8").read())
# Results: Saved/Tests/glory_results.txt

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "glory_results.txt")
ENEMY = "/Game/Aegis/Characters/Enemies/%s/BP_Enemy_%s"
RESULTS = []
NAMES = ["GK_Front_HeadRip", "GK_Front_ArmRip", "GK_Front_HydraulicFist", "GK_Back_Blade", "GK_Back_NeckTear", "GK_Back_Stock",
         "GK_Air_Blade", "GK_Air_Fist", "GK_Air_Stock",
         "GK_Front_Stomp", "GK_Front_LegRip", "GK_Front_BothArms", "GK_Back_KneeStomp", "GK_Back_ArmRip", "GK_Air_Stomp",
         "GK_Front_SkullCrush", "GK_Front_Headbutt", "GK_Front_Uppercut", "GK_Back_Backbreaker", "GK_Back_Behead", "GK_Air_HeadRip"]      # GDD 21.6
# What each move must take off (fp_glory_moves.py Gore keys).
SEVERS = {0: "head", 1: "upperarm_r", 2: "head", 4: "head", 7: "head", 9: "head", 10: "thigh_l", 11: "upperarm_l", 12: "head", 13: "upperarm_l", 14: "head", 15: "head", 16: "head", 17: "head", 19: "head", 20: "head"}
ALSO = {10: "head", 11: "upperarm_r", 13: "head"}      # the second thing the move takes
FALLS = {9, 10, 12, 14}                                # moves that throw the enemy on the floor
ROLES = ["Rusher", "GlassCannon", "Support"] * 3 + ["Rusher", "GlassCannon", "Support", "GlassCannon", "Rusher", "Support"] + ["Rusher", "Support", "GlassCannon", "Rusher", "GlassCannon", "Rusher"]
# GDD 18.8: 0.8 .. 1.1 s per move; moves whose torn-off piece stays in the left hand for a while.
TIMES = [2.46, 2.07, 1.8, 1.51, 2.03, 1.15, 1.49, 1.61, 1.17, 2.8, 2.8, 2.8, 2.8, 2.69, 2.27, 2.8, 2.38, 2.8, 2.8, 2.55, 2.8]      # GDD 21.6: weighed (weigh() in fp_glory_moves.py), at most 2.8 s
HOLDS = {0, 1, 4, 10, 11, 13, 19, 20}


def direction(index):
    """0 front, 1 behind, 2 from the air."""
    return 0 if "_Front_" in NAMES[index] else 1 if "_Back_" in NAMES[index] else 2


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def near(a, b, tol):
    return abs(a - b) <= tol


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.rig = self.pawn.get_fp_rig()
        self.classes = {r: unreal.load_asset(ENEMY % (r, r)).generated_class() for r in ("Rusher", "GlassCannon", "Support")}
        self.deaths = []

    def now(self): return unreal.GameplayStatics.get_real_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def staggered_enemy(self, role, behind=False, air=False):
        """A glory-staggered enemy 180 cm in front of the player (facing it, or facing away when behind)."""
        self.pawn.set_actor_location(V(-2680 if air else -2740, 2500, 100 + (150 if air else 0)), False, True)
        self.pc.set_control_rotation(unreal.Rotator(0, -30 if air else -5, 0))
        e = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, self.classes[role], V(-2560, 2500, 92),
                                                         unreal.Rotator(0, 0, 0 if behind else 180))
        e.on_died.add_callable(lambda enemy, killer, kind: self.deaths.append((enemy, kind)))
        for _ in range(30):
            if e.is_glory_staggered():
                break
            unreal.AegisDamageLibrary.apply_damage(self.pawn, e, max(1.0, e.get_health() - e.get_max_health() * 0.15), unreal.GameplayTag(), None)
        return e

    def face(self, e, behind):
        """The hits turn the enemy to the player (its AI focus): set the facing right before the execution starts."""
        e.set_actor_rotation(unreal.Rotator(0, 0, 0 if behind else 180), True)
        if e.get_controller():
            e.get_controller().set_control_rotation(unreal.Rotator(0, 0, 0 if behind else 180))

    def bury(self, e):
        if unreal.SystemLibrary.is_valid(e):
            e.get_editor_property("mesh").set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            e.set_actor_location(V(-2800, -2500, -3000), False, True)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def run_move(c, index, role):
    behind, air = direction(index) == 1, direction(index) == 2
    c.console("aegis.GloryKill.Force %d" % index)
    e = c.staggered_enemy(role, behind, air)
    yield from wait(c, 0.1)
    if air:
        # Falling onto the enemy from above.
        c.pawn.launch_character(V(0, 0, 50), False, True)
        yield from wait(c, 0.1)
    yaw0 = c.pc.get_control_rotation().yaw
    c.deaths.clear()
    c.console("aegis.AI.Freeze 0")   # a frozen enemy does not turn to its execution facing
    ok = c.pawn.try_glory_kill()
    t0 = c.now()
    name, invulnerable, max_blade, max_time, held = "", False, 0.0, 0.0, False
    mesh = e.get_editor_property("mesh")
    stand, low = mesh.get_socket_location("head").z, 1e9
    while c.now() - t0 < 3.5:
        if c.rig.is_playing_move():
            name = str(c.rig.get_move_name()) or name
            max_time = max(max_time, c.rig.get_move_time())
            held = held or c.rig.is_holding_piece()
            max_blade = max(max_blade, c.rig.get_blade_out())
            invulnerable = invulnerable or c.pawn.is_in_glory_kill()
            if not e.is_dead():
                low = min(low, mesh.get_socket_location("head").z)
        if not c.pawn.is_in_glory_kill() and c.now() - t0 > 0.2:
            break
        yield
    dt = c.now() - t0
    c.console("aegis.AI.Freeze 1")
    yield from wait(c, 0.35)
    yaw1 = c.pc.get_control_rotation().yaw
    label = "%s (%s)" % (NAMES[index], role)
    check(label + ": the move plays", ok and name == NAMES[index], "started %s, move %s" % (ok, name))
    check(label + ": %.2f s, player invulnerable" % TIMES[index], near(dt, TIMES[index], 0.15) and invulnerable, "%.2f s, invulnerable %s" % (dt, invulnerable))
    check(label + ": blows land (enemy flinches)", e.get_blows_taken() >= 1, "%d blows" % e.get_blows_taken())
    check(label + ": kills (GloryKill)", e.is_dead() and len(c.deaths) == 1 and c.deaths[0][1] == unreal.AegisKillType.GLORY_KILL,
          "dead %s, deaths %s" % (e.is_dead(), [str(d[1]) for d in c.deaths]))
    if "Blade" in NAMES[index]:
        check(label + ": wrist blade comes out", max_blade > 0.9, "blade out %.2f" % max_blade)
    if index in SEVERS:
        limbs = [str(x) for x in e.get_detached_limbs()]
        check(label + ": tears off %s" % SEVERS[index], SEVERS[index] in limbs and e.get_gore_cap_count() >= 1,
              "limbs %s, caps %d" % (limbs, e.get_gore_cap_count()))
    if index in ALSO:
        limbs = [str(x) for x in e.get_detached_limbs()]
        check(label + ": takes off %s too" % ALSO[index], ALSO[index] in limbs, "limbs %s" % limbs)
    if index in FALLS:
        check(label + ": the enemy lies on the floor before it dies", stand - low > 75.0, "head sank %.0f cm" % (stand - low))
        hip, t1 = 0.0, c.now()                                                  # 22.12.2026: the solver shot executed bodies 7 m up
        while c.now() - t1 < 1.0:
            hip = max(hip, mesh.get_socket_location("pelvis").z); yield
        check(label + ": the body stays on the floor afterwards", hip < 75.0, "hip at most %.0f cm up" % hip)
    if index in HOLDS:
        check(label + ": the torn piece is held in the hand, then thrown", held and not c.rig.is_holding_piece(), "held %s, still %s" % (held, c.rig.is_holding_piece()))
    if not air:
        check(label + ": look direction restored", near((yaw1 - yaw0 + 180) % 360 - 180, 0, 1.0), "yaw %.1f -> %.1f" % (yaw0, yaw1))
    c.bury(e)
    yield from wait(c, 0.3)


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    c.console("aegis.Gore 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        e.set_actor_location(V(-2800, -2500, 92), False, True)
    yield from wait(c, 0.3)
    check("Rig: 21 glory kill moves", c.rig.is_rig_ready() and len(c.pawn.get_fp_rig_data().get_editor_property("glory_kills")) == 21
          if hasattr(c.pawn, "get_fp_rig_data") else c.rig.is_rig_ready(), "ready %s" % c.rig.is_rig_ready())

    rig = unreal.load_asset("/Game/Aegis/Data/DA_FPRig")
    silent = [str(m.get_editor_property("name")) for m in rig.get_editor_property("glory_kills")
              if not any(k.get_editor_property("sound") and "GloryHeavy" in k.get_editor_property("sound").get_name() for k in m.get_editor_property("events"))]
    check("Every move has its heavy tear / crush sound", not silent, "without: %s" % silent)

    # ---- every move on every enemy body type ----
    for i in range(len(NAMES)):
        yield from run_move(c, i, ROLES[i])

    # ---- the automatic choice: direction from the player's position, never the same move twice ----
    c.console("aegis.GloryKill.Force -1")
    picks = []
    for k in range(12):
        e = c.staggered_enemy("Rusher", behind=(k >= 6))
        yield from wait(c, 0.1)
        c.console("aegis.AI.Freeze 0")
        c.face(e, k >= 6)
        c.pawn.try_glory_kill()
        yield
        picks.append(str(c.rig.get_move_name()))
        yield from wait(c, 3.2)   # longer than the longest move (2.8 s)
        c.console("aegis.AI.Freeze 1")
        c.bury(e)
    # GDD 21.6: no hand of the suit is faster than a heavy arm (average between two keys, camera space)
    fast = []
    for m in rig.get_editor_property("glory_kills"):
        for side in ("right_hand", "left_hand"):
            ks = [k for k in m.get_editor_property(side) if k.get_editor_property("space") == unreal.AegisFPSpace.CAMERA]
            al = list(m.get_editor_property(side))
            for a, b in zip(al, al[1:]):
                if a in ks and b in ks:
                    v = (a.get_editor_property("location") - b.get_editor_property("location")).length() / max(1e-3, b.get_editor_property("time") - a.get_editor_property("time"))
                    if v > 520: fast.append("%s %.0f" % (m.get_editor_property("name"), v))
    check("No hand moves faster than 5.2 m/s", not fast, "%s" % fast)
    front = all(p.startswith("GK_Front") for p in picks[:6])
    back = all(p.startswith("GK_Back") for p in picks[6:])
    no_repeat = all(picks[k] not in picks[max(0, k - 2):k] for k in range(len(picks)))
    check("Auto choice: in front -> front moves, behind -> back moves", front and back, "%s" % picks)
    check("Auto choice: a move never comes back within two kills", no_repeat, "%s" % picks)

    # ---- fire held through a glory kill: the press during the kill is ignored, the weapon shoots once it ends ----
    w = c.pawn.get_weapon_inventory().get_current_weapon()
    e = c.staggered_enemy("Rusher")
    yield from wait(c, 0.1)
    c.console("aegis.AI.Freeze 0")
    c.face(e, False)
    c.pawn.try_glory_kill()
    mag0, during, t0 = w.get_ammo_in_magazine(), None, c.now()
    while c.now() - t0 < 3.6:
        unreal.InputService.inject_action("/Game/Aegis/Core/Input/IA_Fire", 1.0)   # trigger pressed during the kill, then held
        if c.pawn.is_in_glory_kill():
            during = w.get_ammo_in_magazine()
        yield
    c.console("aegis.AI.Freeze 1")
    c.bury(e)
    check("Fire held through a glory kill: no shot during it, shoots after it",
          during == mag0 and w.get_ammo_in_magazine() < mag0, "mag %s, during the kill %s, after %d" % (mag0, during, w.get_ammo_in_magazine()))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.AI.Freeze 0")
        c.console("aegis.God 0")
        c.console("aegis.GloryKill.Force -1")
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
    builtins.aegis_glory_results = RESULTS
    print("glory test started ->", OUT)


run()
