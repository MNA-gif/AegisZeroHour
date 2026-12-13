# GDD §4.8 first-person arms · PIE test: hands on every weapon's grips, walk bob / look sway / landing, stock-bash
# melee (move, hit, damage, knockback, miss), reload hand off the grip and back.
# Run in PIE on L_Test_Movement:  exec(open(r"<project>/Tools/Tests/test_fparms.py", encoding="utf-8").read())
# Results: Saved/Tests/fparms_results.txt

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "fparms_results.txt")
RUSHER = "/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher"
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.rig = self.pawn.get_fp_rig()
        self.inv = self.pawn.get_weapon_inventory()
        self.rusher_class = unreal.load_asset(RUSHER).generated_class()

    def now(self): return unreal.GameplayStatics.get_real_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def weapon(self): return self.inv.get_current_weapon()

    def place(self, x=-2800, y=2500, yaw=0.0):
        self.pawn.set_actor_location(V(x, y, 100), False, True)
        self.pc.set_control_rotation(unreal.Rotator(0, 0, yaw))


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def grip_world(c, right):
    w = c.weapon()
    d = w.get_weapon_data()
    g = d.get_editor_property("right_hand_grip" if right else "left_hand_grip")
    return w.get_view_mesh().get_world_transform().transform_location(g.translation)


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        e.set_actor_location(V(-2800, -2500, 92), False, True)
    c.place()
    yield from wait(c, 0.3)
    check("Rig: arms built", c.rig.is_rig_ready(), "ready %s" % c.rig.is_rig_ready())

    # ---- every weapon: both hands reach their grips ----
    c.inv.give_all_weapons()
    seen = set()
    for slot in range(6):
        changed = c.inv.equip_slot(slot)
        if changed:
            yield from wait(c, 0.9)
        w = c.weapon()
        name = w.get_weapon_data().get_name()
        if name in seen:
            continue
        seen.add(name)
        er, el = c.rig.get_hand_error(True), c.rig.get_hand_error(False)
        dr = c.rig.get_hand_location(True).distance(grip_world(c, True)) if hasattr(unreal.Vector, "distance") else 0.0
        check("Grip %s: hands reach the grips" % name, er < 1.0 and el < 1.0, "IK error R %.2f L %.2f cm" % (er, el))
        check("Grip %s: right hand on the pistol grip" % name, dr < 1.5, "%.2f cm from the grip" % dr)
    check("Grip: all 5 weapons checked", len(seen) >= 5, "%s" % sorted(seen))
    c.inv.equip_slot(0)
    yield from wait(c, 0.9)

    # ---- walk bob: weapon offset moves while walking, settles when standing ----
    c.place()
    yield from wait(c, 0.4)
    still = c.rig.get_weapon_offset_location()
    zs, ys, bob = [], [], 0.0
    t0 = c.now()
    while c.now() - t0 < 1.4:
        IS.inject_action(I + "IA_Move", 0.0, 1.0, 0.0)
        o = c.rig.get_weapon_offset_location()
        zs.append(o.z); ys.append(o.y)
        bob = max(bob, c.rig.get_bob_weight())
        yield
    check("Bob: bob weight up while walking", bob > 0.6, "weight %.2f" % bob)
    check("Bob: weapon bobs up/down", max(zs) - min(zs) > 0.4, "z range %.2f cm" % (max(zs) - min(zs)))
    check("Bob: weapon sways sideways", max(ys) - min(ys) > 0.3, "y range %.2f cm" % (max(ys) - min(ys)))
    yield from wait(c, 1.2)
    check("Bob: settles when standing", c.rig.get_bob_weight() < 0.1, "weight %.2f" % c.rig.get_bob_weight())

    # ---- look sway: a fast turn drags the weapon ----
    rots = []
    for i in range(12):
        c.pc.set_control_rotation(unreal.Rotator(0, 0, i * 6.0))
        r = c.rig.get_weapon_offset_rotation()
        rots.append(abs(r.yaw) + abs(r.roll))
        yield
    check("Sway: turning drags the weapon", max(rots) > 0.5, "max %.2f deg" % max(rots))
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    yield from wait(c, 0.5)

    # ---- stock bash on an enemy (AI awake so the knockback can move it; god mode keeps the player safe) ----
    c.console("aegis.AI.Freeze 0")
    c.place()
    e = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, c.rusher_class, V(-2670, 2500, 92), unreal.Rotator(0, 0, 180))
    yield from wait(c, 0.6)
    hits0 = c.pawn.get_melee_hits()
    hp0 = e.get_health()
    loc0 = e.get_actor_location()
    IS.inject_action(I + "IA_Execute", 1.0)
    playing, name = False, None
    for _ in range(4):
        yield
        if c.rig.is_playing_move():
            playing, name = True, c.rig.get_move_name()
    check("Melee: stock-bash move plays", playing and str(name) == "Melee", "move %s" % name)
    wpos = []
    t0 = c.now()
    while c.now() - t0 < 0.6:
        wpos.append(c.rig.get_weapon_offset_location().x)
        yield
    check("Melee: weapon thrusts forward", max(wpos) > 10.0, "max x %.1f cm" % max(wpos))
    check("Melee: one hit counted", c.pawn.get_melee_hits() == hits0 + 1, "hits %d -> %d" % (hits0, c.pawn.get_melee_hits()))
    check("Melee: enemy hurt", e.get_health() < hp0, "hp %.1f -> %.1f" % (hp0, e.get_health()))
    pushed = (e.get_actor_location() - loc0).length()
    check("Melee: enemy knocked back", pushed > 40.0, "moved %.0f cm" % pushed)
    yield from wait(c, 0.4)
    check("Melee: move ends", not c.rig.is_playing_move(), "playing %s" % c.rig.is_playing_move())
    e.set_actor_location(V(-2800, -2500, 92), False, True)
    c.console("aegis.AI.Freeze 1")

    # ---- melee into the air: plays, no hit ----
    yield from wait(c, 0.7)
    hits0 = c.pawn.get_melee_hits()
    IS.inject_action(I + "IA_Execute", 1.0)
    yield from wait(c, 0.6)
    check("Melee miss: no hit counted", c.pawn.get_melee_hits() == hits0, "hits %d" % c.pawn.get_melee_hits())

    # ---- reload: left hand leaves the grip, comes back ----
    yield from wait(c, 0.5)
    w = c.weapon()
    w.set_ammo_in_magazine(1)
    IS.inject_action(I + "IA_Reload", 1.0)
    far = 0.0
    t0 = c.now()
    while c.now() - t0 < 4.0:
        far = max(far, c.rig.get_hand_location(False).distance(grip_world(c, False)))
        if c.now() - t0 > 0.3 and not w.is_reloading():
            break
        yield
    check("Reload: left hand leaves the handguard", far > 12.0, "max %.1f cm away" % far)
    yield from wait(c, 0.4)
    back = c.rig.get_hand_location(False).distance(grip_world(c, False))
    check("Reload: left hand back on the grip", back < 2.0, "%.1f cm" % back)
    check("Reload: magazine full", w.get_ammo_in_magazine() > 1, "ammo %d" % w.get_ammo_in_magazine())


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
    builtins.aegis_fparms_results = RESULTS
    print("fparms test started ->", OUT)


run()
