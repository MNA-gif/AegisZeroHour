# GDD §6 Weapons, GDD §4.10 Weapon system · PIE regression test for Wraith, Breacher and the weapon inventory
#
# How to run (PIE must be running on L_Test_Movement, which has the Dummy_* actors):
#   exec(open(r"<project>/Tools/Tests/test_weapons.py", encoding="utf-8").read())
# Results: Saved/Tests/weapons_results.txt and builtins.aegis_weapons_results.

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "weapons_results.txt")
RESULTS = []
KIN = unreal.AegisAmmoPool.KINETIC
ENE = unreal.AegisAmmoPool.ENERGY


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def near(a, b, tol):
    return abs(a - b) <= tol


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.inv = self.pawn.get_weapon_inventory()
        dummies = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisTrainingDummy)
        self.dummies = sorted(dummies, key=lambda d: d.get_actor_location().x)
        self.dummy = self.dummies[0]
        self.shots = []      # (time, pellets_hit, headshots, weapon id)
        self.dry = 0
        self.inv.on_dry_fire.add_callable(self._dry)
        self.bound = set()
        self.bind_current()
        # The Wraith starts with the temporary suppressor (GDD §6, damage x0.9): the damage checks below use base numbers.
        w0 = self.inv.get_current_weapon()
        self.suppressed_at_start = (w0.is_suppressor_attached(), w0.get_weapon_data().get_editor_property("suppressor_damage_multiplier"))
        for i in range(self.inv.get_weapon_count()):
            w = self.inv.get_weapon_in_slot(i)
            if w and w.is_suppressor_attached():
                w.toggle_suppressor()

    def _dry(self, w): self.dry += 1
    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def weapon(self): return self.inv.get_current_weapon()
    def wid(self): return str(self.weapon().get_weapon_data().get_editor_property("weapon_id"))
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def bind_current(self):
        for i in range(self.inv.get_weapon_count()):
            w = self.inv.get_weapon_in_slot(i)
            if w and w.get_name() not in self.bound:
                self.bound.add(w.get_name())
                wid = str(w.get_weapon_data().get_editor_property("weapon_id"))
                w.on_shot_fired.add_callable(self._make_shot_cb(wid))

    def _make_shot_cb(self, wid):
        def cb(pellets, heads):
            self.shots.append((self.now(), pellets, heads, wid))
        return cb

    def place(self, dummy_x):
        """Player at the firing point (x=-2800, y=2500), the first dummy dummy_x cm in front, others far away."""
        self.pawn.set_actor_location(unreal.Vector(-2800.0, 2500.0, 100.0), False, True)
        self.dummy.set_actor_location(unreal.Vector(-2800.0 + dummy_x, 2500.0, 0.0), False, True)
        for i, d in enumerate(self.dummies[1:]):
            d.set_actor_location(unreal.Vector(-2800.0, -2500.0 - 300.0 * i, 0.0), False, True)
        self.dummy.reset_vitals()
        self.dummy.clear_stats()

    def aim(self, z):
        cam = self.pc.player_camera_manager.get_camera_location()
        target = self.dummy.get_actor_location() + unreal.Vector(0.0, 0.0, z)
        self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, target))


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def hold(c, action, seconds, value=1.0):
    t0 = c.now()
    while c.now() - t0 < seconds:
        IS.inject_action(I + action, value)
        yield


def tap(c, action, value=1.0):
    IS.inject_action(I + action, value)
    yield
    yield
    yield


def scenario(c):
    yield
    yield
    w = c.weapon()
    check("Start: Wraith only, mag 40, Kinetic pool 240 / cap 240",
          c.inv.get_weapon_count() == 1 and c.wid() == "Wraith" and w.get_ammo_in_magazine() == 40
          and c.inv.get_reserve(KIN) == 240 and c.inv.get_reserve_cap(KIN) == 240 and c.inv.get_reserve(ENE) == 0,
          "count %d id %s mag %d pool %d/%d energy %d" % (c.inv.get_weapon_count(), c.wid(), w.get_ammo_in_magazine(),
                                                         c.inv.get_reserve(KIN), c.inv.get_reserve_cap(KIN), c.inv.get_reserve(ENE)))

    # ---- Wraith: fire rate and body damage at 10 m (expected values come from DA_Weapon_Wraith: they are tuning) ----
    wd = w.get_weapon_data()
    want_rpm, dmg, head = (wd.get_editor_property(k) for k in ("rpm", "damage", "headshot_multiplier"))
    c.place(1000.0); yield; yield
    c.aim(80.0); yield
    c.shots.clear()
    yield from hold(c, "IA_Fire", 1.0)
    yield from wait(c, 0.2)
    n = len(c.shots)
    rpm = 60.0 * (n - 1) / (c.shots[-1][0] - c.shots[0][0]) if n > 2 else 0.0
    check("Wraith full auto fires at its data RPM", near(rpm, want_rpm, 60.0) and abs(n - want_rpm / 60.0) <= 2, "%d shots in 1 s hold, %.0f RPM (data %.0f)" % (n, rpm, want_rpm))
    check("Magazine counts down per shot", w.get_ammo_in_magazine() == 40 - n, "mag %d after %d shots" % (w.get_ammo_in_magazine(), n))

    # ---- View model, effects and HUD (Lyra art) ----
    vm = w.get_view_mesh()
    cam = c.pc.player_camera_manager
    d = w.get_muzzle_location() - cam.get_camera_location()
    fwd = d.dot(cam.get_actor_forward_vector())
    check("Weapon model on the camera, muzzle in front",
          vm.static_mesh is not None and vm.static_mesh.get_name() == "SM_Wraith_View" and w.root_component.get_attach_parent().get_name() == "FirstPersonCamera"
          and 30.0 < fwd < 150.0 and vm.is_visible(),
          "mesh %s parent %s muzzle fwd %.1f cm" % (vm.static_mesh.get_name() if vm.static_mesh else None, w.root_component.get_attach_parent().get_name(), fwd))
    fx = w.get_effects_spawned()
    check("Muzzle flash + tracer + impact per shot", fx >= 3 * n, "%d effects for %d shots" % (fx, n))
    hud = c.pc.get_hud()
    txt = hud.get_ammo_text()
    check("HUD ammo counter matches magazine / pool", txt == "WRAITH | %d / %d" % (w.get_ammo_in_magazine(), c.inv.get_reserve(KIN)) and hud.get_crosshair_gap() > 0.0,
          "text '%s', crosshair gap %.1f" % (txt, hud.get_crosshair_gap()))
    body_hits = sum(1 for s in c.shots if s[1] == 1 and s[2] == 0)
    head_hits = sum(1 for s in c.shots if s[2] == 1)   # the recoil climbs from the chest into the head
    want = body_hits * dmg + head_hits * dmg * head
    check("10 m: full damage per body hit, x headshot for heads (no falloff)", body_hits > 0 and near(c.dummy.get_total_damage(), want, 0.1)
          and c.dummy.get_hit_count() == body_hits + head_hits,
          "%d body + %d head hits, damage %.1f of %.1f, dummy hits %d" % (body_hits, head_hits, c.dummy.get_total_damage(), want, c.dummy.get_hit_count()))

    # ---- Headshot ----
    c.dummy.clear_stats(); c.aim(170.0); yield
    c.shots.clear()
    yield from tap(c, "IA_Fire")
    yield from wait(c, 0.1)
    check("Wraith tap = one shot, headshot multiplier", len(c.shots) == 1 and c.shots[0][2] == 1 and near(c.dummy.get_last_damage(), dmg * head, 0.01),
          "shots %d head %s damage %.2f" % (len(c.shots), c.shots[0][2] if c.shots else "-", c.dummy.get_last_damage()))

    # ---- Falloff (single taps until one lands on the body) ----
    for dist, expect, tol, label in ((3500.0, dmg * 0.75, dmg * 0.02, "Falloff at 35 m ~ x0.75"), (5500.0, dmg * 0.5, 0.01, "Falloff past 50 m = x0.5")):
        c.place(dist); yield; yield
        got = None
        for _ in range(12):
            c.aim(80.0); yield
            before = c.dummy.get_hit_count()
            yield from tap(c, "IA_Fire")
            yield from wait(c, 0.08)
            if c.dummy.get_hit_count() > before:
                got = c.dummy.get_last_damage()
                break
        check(label, got is not None and near(got, expect, tol), "damage %s" % got)

    # ---- Manual reload ----
    mag, pool = w.get_ammo_in_magazine(), c.inv.get_reserve(KIN)
    yield from tap(c, "IA_Reload")
    t0 = c.now()
    started = w.is_reloading()
    while w.is_reloading() and c.now() - t0 < 4.0:
        yield
    dt = c.now() - t0
    check("Reload R: 2.0 s, fills from the pool", started and near(dt, 2.0, 0.1) and w.get_ammo_in_magazine() == 40
          and c.inv.get_reserve(KIN) == pool - (40 - mag),
          "reloading=%s %.2f s, mag %d -> %d, pool %d -> %d" % (started, dt, mag, w.get_ammo_in_magazine(), pool, c.inv.get_reserve(KIN)))

    # ---- Empty magazine reloads by itself ----
    c.place(1000.0); yield
    c.aim(80.0)
    t0 = c.now()
    while w.get_ammo_in_magazine() > 0 and c.now() - t0 < 4.0:
        IS.inject_action(I + "IA_Fire", 1.0)
        yield
    yield
    check("Empty magazine starts a reload", w.get_ammo_in_magazine() == 0 and w.is_reloading(), "mag %d reloading %s" % (w.get_ammo_in_magazine(), w.is_reloading()))
    while w.is_reloading():
        yield

    # ---- Aim zoom 1.3x ----
    cam = c.pc.player_camera_manager
    base = cam.get_fov_angle()
    yield from hold(c, "IA_AltFire", 0.6)
    zoomed = cam.get_fov_angle()
    yield from wait(c, 0.6)
    back = cam.get_fov_angle()
    check("Wraith aim zoom 1.3x (FOV / 1.3) and back", near(zoomed, base / 1.3, 0.5) and near(back, base, 0.5),
          "FOV %.1f -> %.1f -> %.1f (target %.1f)" % (base, zoomed, back, base / 1.3))

    # ---- aegis.GiveAllWeapons + slot switch ----
    c.console("aegis.GiveAllWeapons"); yield
    c.bind_current()
    check("aegis.GiveAllWeapons: Breacher in slot 2, pool full", c.inv.get_weapon_count() == 5 and c.inv.get_reserve(KIN) == 240
          and str(c.inv.get_weapon_in_slot(1).get_weapon_data().get_editor_property("weapon_id")) == "Breacher",
          "count %d pool %d" % (c.inv.get_weapon_count(), c.inv.get_reserve(KIN)))

    IS.inject_action(I + "IA_WeaponSlot", 4.0)   # 2 and 3 are the pistol and the knife (22.12.2026)
    yield
    t0 = c.now()
    switching = c.inv.is_switching()
    while c.inv.is_switching() and c.now() - t0 < 1.0:
        yield
    dt = c.now() - t0
    check("Key 4 switches to Breacher in 0.25 s", switching and near(dt, 0.25, 0.05) and c.inv.get_current_slot() == 1 and c.wid() == "Breacher",
          "switching=%s %.3f s slot %d %s" % (switching, dt, c.inv.get_current_slot(), c.wid()))
    yield from wait(c, 0.1)

    # ---- Breacher: semi auto, 9 pellets, one damage event per shot ----
    b = c.weapon()
    c.place(200.0); yield; yield
    c.aim(80.0); yield
    c.shots.clear(); c.dummy.clear_stats()
    yield from hold(c, "IA_Fire", 1.0)
    yield from wait(c, 0.1)
    s = c.shots[0] if c.shots else (0, 0, 0, "")
    check("Breacher semi auto: holding fires once", len(c.shots) == 1, "%d shots in 1 s hold" % len(c.shots))
    check("Breacher at 2 m: 9 pellets hit, one damage event of 9 x 17 = 153", s[1] == 9 and c.dummy.get_hit_count() == 1 and near(c.dummy.get_last_damage(), 153.0, 0.01),
          "pellets hit %d, dummy events %d, damage %.1f" % (s[1], c.dummy.get_hit_count(), c.dummy.get_last_damage()))

    # Semi-auto rate limit: taps faster than 180 RPM do not fire faster
    c.shots.clear()
    for _ in range(6):
        c.aim(80.0)
        yield from tap(c, "IA_Fire")
    yield from wait(c, 0.4)
    n = len(c.shots)
    gaps = [c.shots[i + 1][0] - c.shots[i][0] for i in range(n - 1)]
    # Shot times are read at frame end; the weapon clock is exact, so allow one frame (1/30 s).
    check("Breacher semi auto: taps never faster than 180 RPM (0.333 s, one frame tolerance)",
          n >= 2 and all(g >= 60.0 / 180.0 - 1.0 / 30.0 for g in gaps),
          "%d shots, gaps %s s" % (n, ["%.3f" % g for g in gaps]))

    # Full auto toggle
    yield from tap(c, "IA_AltFire")
    full = b.is_full_auto()
    yield from tap(c, "IA_Reload")
    while b.is_reloading():
        yield
    c.shots.clear(); c.aim(80.0)
    yield from hold(c, "IA_Fire", 1.25)
    yield from wait(c, 0.1)
    n = len(c.shots)
    rpm = 60.0 * (n - 1) / (c.shots[-1][0] - c.shots[0][0]) if n > 1 else 0.0
    check("Right click toggles Breacher full auto at 300 RPM", full and near(rpm, 300.0, 15.0) and n >= 5, "full=%s %d shots, %.0f RPM" % (full, n, rpm))
    yield from tap(c, "IA_AltFire")
    check("Right click again = semi auto", not b.is_full_auto(), "full=%s" % b.is_full_auto())

    # ---- Universal ammo 60 / 40 and pool cap ----
    k0 = c.inv.get_reserve(KIN)
    e0 = c.inv.get_reserve(ENE)
    c.inv.add_universal_ammo(20)
    check("Universal ammo 20: 12 to the held pool (Kinetic), 8 to Energy (up to its 300 cap)",
          c.inv.get_reserve(KIN) == min(240, k0 + 12) and c.inv.get_reserve(ENE) == min(300, e0 + 8),
          "kinetic %d -> %d, energy %d" % (k0, c.inv.get_reserve(KIN), c.inv.get_reserve(ENE)))
    added = c.inv.add_ammo(KIN, 1000)
    check("Pool is capped at the largest ReserveMax (240)", c.inv.get_reserve(KIN) == 240, "added %d, pool %d" % (added, c.inv.get_reserve(KIN)))

    # ---- Out of ammo: dry click and automatic switch (fast forward) ----
    yield from tap(c, "IA_WeaponSlot", 1.0)
    while c.inv.is_switching():
        yield
    yield from wait(c, 0.05)
    wr = c.weapon()
    unreal.GameplayStatics.set_global_time_dilation(c.world, 5.0)
    c.place(1000.0)
    d0 = c.dry
    t0 = c.now()
    while c.dry == d0 and c.now() - t0 < 60.0:
        c.aim(80.0)
        IS.inject_action(I + "IA_Fire", 1.0)
        yield
    unreal.GameplayStatics.set_global_time_dilation(c.world, 1.0)
    while c.inv.is_switching():
        yield
    yield
    check("Wraith empty + pool empty: dry click, then switch to Breacher (still has a magazine)",
          c.dry == d0 + 1 and wr.get_ammo_in_magazine() == 0 and c.inv.get_reserve(KIN) == 0 and c.wid() == "Breacher",
          "dry clicks %d, wraith mag %d, pool %d, now %s" % (c.dry - d0, wr.get_ammo_in_magazine(), c.inv.get_reserve(KIN), c.wid()))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    _w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
    unreal.SystemLibrary.execute_console_command(_w, "aegis.AI.Freeze 1")   # enemies in the map stay out of this test
    RESULTS.clear()
    c = Ctx()
    check("Wraith starts with the removable suppressor, damage x0.9 while on (GDD §6 / mod table)",
          c.suppressed_at_start[0] and abs(c.suppressed_at_start[1] - 0.9) < 0.001, "%s" % (c.suppressed_at_start,))
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        unreal.GameplayStatics.set_global_time_dilation(c.world, 1.0)
        unreal.SystemLibrary.execute_console_command(_w, "aegis.AI.Freeze 0")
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
        except Exception as e:
            import traceback
            RESULTS.append(("FAIL", "crashed", traceback.format_exc().replace("\n", " | "))); finish()

    state["handle"] = unreal.register_slate_post_tick_callback(tick)
    builtins.aegis_weapons_results = RESULTS
    print("weapons test started ->", OUT)


run()
