# GDD §19.1 Weapons, revision 2 · PIE test: Breacher power (2 body / 1 head shot for medium enemies up to 10 m), the kill
# throws the body back, the head bursts, hit-stop on impact; Wraith 615 RPM; arms do not shake while running; the
# aiming eye stays behind the rifle's sight.
# Run in PIE on L_Test_Movement (suite "breacher"). Results: Saved/Tests/breacher_results.txt

import unreal, builtins, os, math

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "breacher_results.txt")
E = "/Game/Aegis/Characters/Enemies/"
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
        self.inv = self.pawn.get_component_by_class(unreal.AegisWeaponInventoryComponent)

    def now(self): return unreal.GameplayStatics.get_real_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def equip(self, name): self.inv.equip_slot([str(x) for x in self.inv.get_weapon_ids()].index(name))


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def fire(c):
    IS.inject_action(I + "IA_Fire", 1.0)
    yield
    IS.inject_action(I + "IA_Fire", 0.0)
    yield


def enemy_classes():
    out = []
    for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(E[:-1], True):
        n = str(a.asset_name)
        if n in ("BP_Enemy_Rusher", "BP_Enemy_IceBreaker", "BP_Enemy_SandHunter", "BP_Enemy_GoldenLegionnaire", "BP_Enemy_AdrenalineMutant"):
            out.append((n[9:], unreal.load_asset(str(a.package_name)).generated_class()))
    return sorted(out, key=lambda x: x[0] != "Rusher")


def put(c, cls, dist):
    c.pawn.set_actor_location(V(-2800, 2000, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    e = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, cls, V(-2800 + dist, 2000, 95), unreal.Rotator(0, 0, 180))
    yield from wait(c, 0.5)
    c.e = e


def aim(c, e, what):
    cam = c.pc.player_camera_manager.get_camera_location()
    p = e.mesh.get_socket_location("head" if what == "head" else "spine_03")
    if what == "head":
        p.z += 6.0
    c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, p))


def kill(c, what, most=6):
    n = 0
    e = c.e
    while not e.is_dead() and n < most:
        aim(c, e, what)
        yield
        yield from fire(c)
        n += 1
        if not e.is_dead():
            yield from wait(c, 0.6)
    c.shots = n


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1"); c.console("aegis.God 1"); c.console("aegis.GiveAllWeapons")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        e.set_actor_location(V(-2800, -2500, 92), False, True)
    c.equip("Breacher")
    yield from wait(c, 0.8)
    classes = enemy_classes()
    throws = []
    for name, cls in classes:
        for dist in ((350, 900) if name == "Rusher" else (500,)):
            for what, want in (("body", 2), ("head", 1)):
                yield from put(c, cls, dist)
                e = c.e
                while c.inv.get_current_weapon().get_ammo_in_magazine() < 3:
                    IS.inject_action(I + "IA_Reload", 1.0)
                    yield from wait(c, 0.4)
                yield from wait(c, 0.2)
                hp = e.get_health() + e.get_armor()
                hip0 = e.mesh.get_socket_location("pelvis")
                stops = c.pawn.get_hit_stop_count()
                yield from kill(c, what)
                check("Breacher: %s at %.1f m dies from at most %d %s shot(s)" % (name, dist / 100.0, want, what), e.is_dead() and c.shots <= want,
                      "shots %d, health + armor %.0f, dead %s" % (c.shots, hp, e.is_dead()))
                if what == "head":
                    limbs = [str(x) for x in e.get_detached_limbs()]
                    check("Breacher: the head of %s is gone" % name, any("head" in x.lower() for x in limbs), "%s" % limbs)
                if name == "Rusher":
                    check("Breacher: hit-stop on the kill (%s, %.1f m)" % (what, dist / 100.0), c.pawn.get_hit_stop_count() > stops, "count %d -> %d" % (stops, c.pawn.get_hit_stop_count()))
                yield from wait(c, 1.3)
                hip1 = e.mesh.get_socket_location("pelvis")
                back = hip1.x - hip0.x
                throws.append("%s %s %.0f" % (name, what, back))
                check("Breacher: the kill throws %s back about half a metre (%s)" % (name, what), 45.0 <= back <= 210.0, "%.0f cm" % back)
                e.set_actor_location(V(-2800, -2900, 92), False, True)

    # ---- Wraith 615 RPM ----
    c.equip("Wraith")
    yield from wait(c, 0.8)
    c.pc.set_control_rotation(unreal.Rotator(0, 20, 90))
    w = c.inv.get_current_weapon()
    a0, t0 = w.get_ammo_in_magazine(), c.now()
    while c.now() - t0 < 1.6:
        IS.inject_action(I + "IA_Fire", 1.0)
        yield
    IS.inject_action(I + "IA_Fire", 0.0)
    n = a0 - w.get_ammo_in_magazine()
    rpm = (n - 1) / 1.6 * 60.0
    check("Wraith fires 615 rounds per minute", 560 <= rpm <= 660, "%d shots in 1.6 s, %.0f RPM" % (n, rpm))
    yield from wait(c, 0.6)

    # ---- Arms while running: no fast shake (GDD §19.1) ----
    rig = c.pawn.get_component_by_class(unreal.AegisFPRigComponent)
    c.pawn.set_actor_location(V(-2800, 2000, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    rows, t0 = [], c.now()
    while c.now() - t0 < 3.0:
        c.pawn.add_movement_input(V(1, 0, 0), 1.0)
        yield
        if c.now() - t0 > 1.0:
            o, r = rig.get_weapon_offset_location(), rig.get_weapon_offset_rotation()
            rows.append((c.now(), o.x, o.y, o.z, r.pitch, r.yaw, r.roll))
    span = rows[-1][0] - rows[0][0]

    def shake(k):
        m, best, f = sum(x[k] for x in rows) / len(rows), 0.0, 5.0
        while f <= 20.0:
            a = sum((x[k] - m) * math.cos(2 * math.pi * f * x[0]) for x in rows) * 2 / len(rows)
            b = sum((x[k] - m) * math.sin(2 * math.pi * f * x[0]) for x in rows) * 2 / len(rows)
            best = max(best, math.hypot(a, b)); f += 0.25
        return best
    s = [shake(k) for k in range(1, 7)]
    check("Running: the weapon has no fast shake (5-20 Hz)", max(s[:3]) < 0.12 and max(s[3:]) < 0.2 and span > 1.5,
          "cm %s, deg %s, %d samples" % (["%.2f" % x for x in s[:3]], ["%.2f" % x for x in s[3:]], len(rows)))

    # ---- Aiming: eye behind the sight, sight on the eye line ----
    for name in ("Wraith", "Breacher", "Kodiak", "Vektor", "ARC9"):
        c.equip(name)
        yield from wait(c, 1.0)
        w = c.inv.get_current_weapon()
        t0 = c.now()
        while c.now() - t0 < 0.7:
            IS.inject_action(I + "IA_AltFire", 1.0)
            yield
        p = w.get_sight_in_camera()
        d = w.get_weapon_data()
        off = math.hypot(p.y, p.z)
        # The eye (model space) must be behind the model or at least 2 cm above what lies under it (the stock), never inside the receiver.
        so, m = d.get_editor_property("sight_offset"), d.get_editor_property("view_mesh")
        eye, top = so.y - d.get_editor_property("aim_eye_distance"), -99.0
        for s in range(m.get_num_sections(0)):
            for v in unreal.ProceduralMeshLibrary.get_section_from_static_mesh(m, 0, s)[0]:
                if abs(v.y - eye) < 4.0 and abs(v.x) < 6.0: top = max(top, v.z)
        clear = so.z > top + 2.0
        check("%s: aiming puts the sight on the eye line, %.0f cm in front" % (name, d.get_editor_property("aim_eye_distance")),
              w.get_aim_alpha() > 0.98 and off < 0.6 and p.x > 20.0 and clear, "aim %.2f, sight %.1f cm ahead, %.2f cm off, eye clear of the model %s" % (w.get_aim_alpha(), p.x, off, clear))
        IS.inject_action(I + "IA_AltFire", 0.0)
        yield from wait(c, 0.4)


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None, "busy": False}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.AI.Freeze 0"); c.console("aegis.God 0")
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines = ["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed)]
        with open(OUT, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        state["done"] = True

    def tick(dt):
        if state["done"] or state["busy"]:
            return
        state["busy"] = True
        try:
            next(state["gen"])
        except StopIteration:
            finish()
        except Exception:
            import traceback
            RESULTS.append(("FAIL", "crashed", traceback.format_exc().replace("\n", " | "))); finish()
        finally:
            state["busy"] = False

    state["handle"] = unreal.register_slate_post_tick_callback(tick)
    builtins.aegis_breacher_results = RESULTS
    print("breacher test started ->", OUT)


run()
