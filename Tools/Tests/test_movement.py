# GDD §4.2 Movement system · PIE regression test for UAegisCharacterMovementComponent
#
# How to run (PIE must be running on L_Test_Movement):
#   exec(open(r"<project>/Tools/Tests/test_movement.py", encoding="utf-8").read())
# The test drives the player with InputService.inject_action from a Slate tick callback,
# then writes PASS/FAIL lines to Saved/Tests/movement_results.txt and to builtins.aegis_move_results.

import unreal, builtins, math, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "movement_results.txt")

# Test map layout (L_Test_Movement): floor top z=0, Ledge_120 x700..900 y400..800,
# Block_300 x600..1000 y-900..-500, Tower_700 x-1700..-1300 y1300..1700, open lane at y=2400.
LANE = (-2800.0, 2400.0)


class Ctx:
    def __init__(self):
        w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.world = w
        self.pc = unreal.GameplayStatics.get_player_controller(w, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.cmc = self.pawn.get_component_by_class(unreal.AegisCharacterMovementComponent)
        self.capsule = self.pawn.get_component_by_class(unreal.CapsuleComponent)
        self.camera = self.pawn.get_component_by_class(unreal.CameraComponent)
        self.shockwaves = []
        self.cmc.on_landing_shockwave.add_callable(self._on_shockwave)

    def _on_shockwave(self, location, radius, from_slam):
        self.shockwaves.append((self.now(), radius, bool(from_slam)))

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def loc(self): return self.pawn.get_actor_location()
    def vel(self): return self.cmc.get_editor_property("velocity")
    def h(self):
        v = self.vel(); return math.hypot(v.x, v.y)
    def vz(self): return self.vel().z
    def half_height(self): return self.capsule.get_scaled_capsule_half_height()
    def feet_z(self): return self.loc().z - self.half_height()

    def place(self, x, y, z_feet, yaw):
        self.pawn.set_actor_location(unreal.Vector(x, y, z_feet + self.half_height() + 2), False, True)
        self.cmc.stop_movement_immediately()
        self.pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw))

    def move(self, fwd=1.0, right=0.0): IS.inject_action(I + "IA_Move", right, fwd, 0.0)
    def tap(self, action): IS.inject_action(I + action, 1.0)
    def hold(self, action): IS.inject_action(I + action, 1.0)


RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def wait(c, seconds, each=None):
    t0 = c.now()
    while c.now() - t0 < seconds:
        if each: each()
        yield


def settle(c):
    # A few frames on the ground with no input.
    for _ in wait(c, 0.25): yield


# ------------------------------------------------------------------ scenarios

def s_run(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from settle(c)
    top = 0.0
    t0 = c.now()
    while c.now() - t0 < 0.8:
        c.move(); top = max(top, c.h()); yield
    check("Run speed 950", 940 <= top <= 960, "max horizontal %.1f cm/s" % top)


def s_crouch(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from settle(c)
    stand_hh = c.half_height()
    top = 0.0
    t0 = c.now()
    while c.now() - t0 < 0.8:
        c.move(); c.hold("IA_Slide"); top = max(top, c.h()); yield
    crouch_hh = c.half_height()
    sliding = c.cmc.is_sliding()
    for _ in wait(c, 0.3): yield
    check("Crouch walk 400 (too slow to slide)", 390 <= top <= 410 and not sliding,
          "max %.1f cm/s, sliding=%s" % (top, sliding))
    check("Crouch lowers capsule/camera 40 cm", abs((stand_hh - crouch_hh) - 40) < 1.0 and abs(c.half_height() - stand_hh) < 1.0,
          "half height %.1f -> %.1f, after release %.1f" % (stand_hh, crouch_hh, c.half_height()))


def s_slide(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from settle(c)
    for _ in wait(c, 0.6, c.move): yield
    pre_h = c.h(); cam_stand = c.camera.get_world_location().z
    # press and hold slide
    entry_h = None
    t0 = c.now()
    while c.now() - t0 < 0.8:
        c.move(); c.hold("IA_Slide")
        if entry_h is None and c.cmc.is_sliding(): entry_h = c.h()
        yield
    cam_slide = c.camera.get_world_location().z
    roll = c.pc.player_camera_manager.get_camera_rotation().roll
    h_08 = c.h()
    check("Slide entry +350", entry_h is not None and abs(entry_h - (pre_h + 350)) < 25,
          "before %.0f, at entry %s" % (pre_h, "%.0f" % entry_h if entry_h else "no slide"))
    check("Slide low friction (still sliding after 0.8 s)", c.cmc.is_sliding() and h_08 > pre_h,
          "speed after 0.8 s %.0f cm/s" % h_08)
    check("Slide camera drop 40 cm", abs((cam_stand - cam_slide) - 40) < 2, "camera z %.1f -> %.1f" % (cam_stand, cam_slide))
    check("Slide camera tilt 3 deg", abs(roll - 3.0) < 0.3, "roll %.2f" % roll)
    # release: slide stops
    for _ in range(3): yield
    check("Slide stops on release", not c.cmc.is_sliding(), "sliding=%s h=%.0f" % (c.cmc.is_sliding(), c.h()))


def s_slide_runs_out(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from settle(c)
    for _ in wait(c, 0.6, c.move): yield
    t0 = c.now(); started = False
    while c.now() - t0 < 6.0:
        c.hold("IA_Slide")
        if c.cmc.is_sliding(): started = True
        elif started: break
        yield
    end_h = c.h(); crouched = c.half_height() < 60
    for _ in range(3): c.hold("IA_Slide"); yield
    check("Slide ends below 350 and turns into crouch", started and not c.cmc.is_sliding() and end_h < 360 and crouched,
          "ended after %.2f s at %.0f cm/s, crouched=%s" % (c.now() - t0, end_h, crouched))
    for _ in wait(c, 0.3): yield


def s_slide_jump_chain(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from settle(c)
    for _ in wait(c, 0.6, c.move): yield
    for _ in wait(c, 0.1, lambda: (c.move(), c.hold("IA_Slide"))): yield
    pre1 = c.h(); c.hold("IA_Slide"); c.tap("IA_Jump"); yield
    c.hold("IA_Slide"); yield
    h1 = c.h()
    # in the air, keep holding slide (no slam: slam needs a new press); wait for landing -> auto slide
    t0 = c.now(); landed_slide = False
    while c.now() - t0 < 2.0:
        c.hold("IA_Slide")
        if c.cmc.is_sliding(): landed_slide = True; break
        yield
    pre2 = c.h(); c.hold("IA_Slide"); c.tap("IA_Jump"); yield
    c.hold("IA_Slide"); yield
    h2 = c.h()
    check("Slide-jump keeps horizontal speed", abs(h1 - pre1) < 30, "%.0f -> %.0f" % (pre1, h1))
    check("Landing while holding slide slides again", landed_slide, "")
    ratio = h2 / pre2 if pre2 > 0 else 0
    cap = unreal.load_asset("/Game/Aegis/Data/DA_MovementTuning").get_editor_property("slide_jump_max_speed")
    # GDD §4.2: +5 % per chained slide-jump "up to the max": a slide already at or above the cap is clamped to it.
    capped = pre2 * 1.05 > cap and abs(h2 - cap) < 5
    check("Chained slide-jump +5 %% (up to the max %.0f)" % cap, 1.035 <= ratio <= 1.065 or capped, "%.0f -> %.0f (x%.3f)" % (pre2, h2, ratio))
    for _ in wait(c, 1.5): yield


def s_double_jump(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from settle(c)
    c.tap("IA_Jump"); yield
    yield
    vz1 = c.vz(); used1 = c.cmc.get_jumps_used()
    for _ in wait(c, 0.15): yield
    c.tap("IA_Jump"); yield
    yield
    vz2 = c.vz(); used2 = c.cmc.get_jumps_used()
    for _ in wait(c, 0.1): yield
    c.tap("IA_Jump"); yield
    yield
    vz3 = c.vz(); used3 = c.cmc.get_jumps_used()
    _mt = unreal.load_asset("/Game/Aegis/Data/DA_MovementTuning")
    j1, j2 = _mt.get_editor_property("first_jump_z_velocity"), _mt.get_editor_property("second_jump_z_velocity")
    # one frame of (scaled) gravity may already be applied when sampled
    check("First jump = tuning (%.0f)" % j1, j1 * 0.85 <= vz1 <= j1 + 1 and used1 == 1, "vz %.0f jumps=%d" % (vz1, used1))
    check("Double jump resets to tuning (%.0f)" % j2, j2 * 0.85 <= vz2 <= j2 + 1 and used2 == 2, "vz %.0f jumps=%d" % (vz2, used2))
    check("No third jump", used3 == 2 and vz3 < vz2, "vz %.0f jumps=%d" % (vz3, used3))
    for _ in wait(c, 1.2): yield


def s_coyote(c, delay, expect_used, name):
    # Walk off the east edge of Block_300 (top z=300, edge x=1000).
    c.place(900, -700, 300, 0); yield from settle(c)
    t0 = c.now()
    while not c.cmc.is_falling() and c.now() - t0 < 2.0:
        c.move(); yield
    tf = c.now()
    while c.now() - tf < delay:
        c.move(); yield
    real_delay = c.now() - tf
    c.move(); c.tap("IA_Jump"); yield
    c.move(); yield
    used = c.cmc.get_jumps_used()
    check(name, used == expect_used, "jump pressed %.3f s after leaving the edge, jumps used=%d" % (real_delay, used))
    for _ in wait(c, 1.5): yield


def s_jump_buffer(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from settle(c)
    c.tap("IA_Jump"); yield
    for _ in wait(c, 0.1): yield
    c.tap("IA_Jump"); yield
    # falling with no jumps left: press when ~0.05 s from the floor
    t0 = c.now(); pressed = None
    while c.now() - t0 < 3.0:
        if c.vz() < 0 and c.feet_z() < abs(c.vz()) * 0.05 + 2:
            c.tap("IA_Jump"); pressed = c.now(); yield; break
        yield
    fired = None
    t1 = c.now()
    while c.now() - t1 < 0.3:
        if c.cmc.get_jumps_used() == 1 and c.vz() > 300: fired = c.now(); break
        yield
    check("Jump buffer (press just before landing)", pressed is not None and fired is not None and fired - pressed <= 0.12,
          "pressed=%s fired %.3f s later" % (pressed is not None, (fired - pressed) if (fired and pressed) else -1))
    for _ in wait(c, 1.5): yield


def s_dash(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from wait(c, 2.6)   # full charges
    charges0 = c.cmc.get_dash_charges()
    start = c.loc()
    c.tap("IA_Dash"); yield
    t_first = c.now()
    while c.cmc.is_dashing() and c.now() - t_first < 1.0: yield
    end = c.loc()
    dist = math.hypot(end.x - start.x, end.y - start.y)
    charges1 = c.cmc.get_dash_charges()
    check("Dash 750 cm", 730 <= dist <= 770, "moved %.0f cm" % dist)
    c.tap("IA_Dash"); yield
    while c.cmc.is_dashing(): yield
    charges2 = c.cmc.get_dash_charges()
    c.tap("IA_Dash"); yield
    no_third = not c.cmc.is_dashing()
    check("2 charges, no third dash", charges0 == 2 and charges1 == 1 and charges2 == 0 and no_third,
          "charges %d -> %d -> %d, third dash blocked=%s" % (charges0, charges1, charges2, no_third))
    # Charges refill one after another, the first one starting with the first dash.
    while c.cmc.get_dash_charges() < 1 and c.now() - t_first < 3: yield
    t_one = c.now() - t_first
    while c.cmc.get_dash_charges() < 2 and c.now() - t_first < 4: yield
    t_two = c.now() - t_first
    check("Recharge 1.2 s per charge", abs(t_one - 1.2) < 0.1 and abs(t_two - 2.4) < 0.15,
          "after first dash: 1st back at %.2f s, 2nd at %.2f s" % (t_one, t_two))


def s_dash_iframe(c):
    # Slow motion (0.1x) so frames sample the 0.18 s dash finely in game time.
    c.place(LANE[0], LANE[1], 0, 0); yield from wait(c, 0.3)
    unreal.GameplayStatics.set_global_time_dilation(c.world, 0.1)
    yield
    c.tap("IA_Dash"); yield
    samples = []
    t0 = c.now()
    while c.cmc.is_dashing() and c.now() - t0 < 1.0:
        samples.append((c.now() - t0, c.cmc.is_dash_invulnerable())); yield
    unreal.GameplayStatics.set_global_time_dilation(c.world, 1.0)
    early = [s for s in samples if s[0] <= 0.13]
    late = [s for s in samples if s[0] >= 0.17]
    ok = early and late and all(s[1] for s in early) and not any(s[1] for s in late)
    check("Dash i-frame only in the first 0.15 s", bool(ok),
          "%d samples, early all on=%s, late all off=%s" % (len(samples), all(s[1] for s in early) if early else None,
                                                          (not any(s[1] for s in late)) if late else None))
    for _ in wait(c, 2.6): yield


def s_air_dash(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from wait(c, 0.3)
    c.tap("IA_Jump"); yield
    t0 = c.now()
    while c.vz() > -100 and c.now() - t0 < 2: yield    # wait until really falling
    vz_before = c.vz()
    c.tap("IA_Dash"); yield
    yield
    z0 = c.loc().z; vzs = []
    while c.cmc.is_dashing(): vzs.append(c.vz()); yield
    z1 = c.loc().z
    check("Air dash cancels the fall", vz_before < 0 and all(abs(v) < 1 for v in vzs) and abs(z1 - z0) < 2,
          "vz before %.0f, during %s, z change %.1f" % (vz_before, "0" if all(abs(v) < 1 for v in vzs) else vzs[:3], z1 - z0))
    for _ in wait(c, 2.6): yield


def s_slam(c):
    c.place(LANE[0], LANE[1], 0, 0); yield from settle(c)
    n0 = len(c.shockwaves)
    c.tap("IA_Jump"); yield
    for _ in wait(c, 0.25): yield
    c.tap("IA_Slide"); yield
    yield
    vz = c.vz(); slamming = c.cmc.is_ground_slamming()
    t0 = c.now()
    while c.cmc.is_falling() and c.now() - t0 < 2: yield
    yield
    new = c.shockwaves[n0:]
    check("Ground slam 2500 down", vz <= -2490 and slamming, "vz %.0f slamming=%s" % (vz, slamming))
    check("Slam landing shock wave (any height)", len(new) == 1 and new[0][2] and abs(new[0][1] - 400) < 1,
          "events %s" % new)
    for _ in wait(c, 0.3): yield


def s_fall_shockwave(c):
    # Low drop: Block_300 (300 cm) -> no shock wave
    n0 = len(c.shockwaves)
    c.place(900, -700, 300, 0); yield from settle(c)
    t0 = c.now()
    while c.now() - t0 < 2.5:
        c.move()
        if c.now() - t0 > 0.3 and c.cmc.is_moving_on_ground() and c.feet_z() < 5: break
        yield
    low = len(c.shockwaves) - n0
    # High drop: Tower_700 (700 cm) -> shock wave
    n1 = len(c.shockwaves)
    c.place(-1450, 1500, 700, 0); yield from settle(c)
    t0 = c.now()
    while c.now() - t0 < 3.0:
        c.move()
        if c.now() - t0 > 0.3 and c.cmc.is_moving_on_ground() and c.feet_z() < 5: break
        yield
    for _ in range(3): yield
    high = c.shockwaves[n1:]
    check("No shock wave below 600 cm (300 cm drop)", low == 0, "events %d" % low)
    check("Shock wave on 700 cm fall", len(high) == 1 and not high[0][2], "events %s" % high)


def s_mantle_ledge(c):
    c.place(550, 600, 0, 0); yield from settle(c)
    t0 = c.now(); ts = None; te = None
    while c.now() - t0 < 2.0:
        c.move()
        if ts is None and c.cmc.is_mantling(): ts = c.now()
        if ts is not None and te is None and not c.cmc.is_mantling(): te = c.now(); break
        yield
    for _ in range(2): yield
    feet = c.feet_z()
    check("Mantle 120 cm ledge from the ground", ts is not None and te is not None and abs(feet - 120) < 5,
          "feet z %.1f, mantle time %s" % (feet, "%.2f s" % (te - ts) if (ts and te) else "none"))
    if ts and te:
        check("Mantle time 0.35 s", abs((te - ts) - 0.35) < 0.05, "%.3f s" % (te - ts))


def s_mantle_block(c):
    # 300 cm block: out of reach from the ground (hands 140 + reach 120 = 260)...
    c.place(450, -700, 0, 0); yield from settle(c)
    seen = False
    for _ in wait(c, 0.8, c.move):
        seen = seen or c.cmc.is_mantling()
        yield
    check("No mantle on 300 cm block from the ground", not seen, "mantled=%s" % seen)
    # ...but reachable from a jump.
    c.move(); c.tap("IA_Jump"); yield
    t0 = c.now(); ts = None; te = None
    while c.now() - t0 < 2.0:
        c.move()
        if ts is None and c.cmc.is_mantling(): ts = c.now()
        if ts is not None and not c.cmc.is_mantling(): te = c.now(); break
        yield
    for _ in range(2): yield
    feet = c.feet_z()
    check("Mantle 300 cm block after a jump", ts is not None and abs(feet - 300) < 5, "feet z %.1f" % feet)


SCENARIOS = [
    s_run, s_crouch, s_slide, s_slide_runs_out, s_slide_jump_chain, s_double_jump,
    lambda c: s_coyote(c, 0.05, 1, "Coyote time: jump 0.05 s after the edge is the first jump"),
    lambda c: s_coyote(c, 0.25, 2, "After coyote time only the air jump is left"),
    s_jump_buffer, s_dash, s_dash_iframe, s_air_dash, s_slam, s_fall_shockwave, s_mantle_ledge, s_mantle_block,
]


def run():
    unreal.PerformanceService.set_background_throttling(False)
    _w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
    unreal.SystemLibrary.execute_console_command(_w, "aegis.AI.Freeze 1")   # enemies in the map stay out of this test
    unreal.SystemLibrary.execute_console_command(None, "aegis.Movement.Debug 1")
    RESULTS.clear()
    c = Ctx()
    state = {"i": 0, "gen": None, "handle": None, "done": False}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        unreal.SystemLibrary.execute_console_command(_w, "aegis.AI.Freeze 0")
        unreal.PerformanceService.set_background_throttling(True)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        lines = ["%s  %s  (%s)" % r for r in RESULTS]
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines.append("TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed))
        with open(OUT, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        state["done"] = True

    def tick(dt):
        if state["done"]:
            return
        if not unreal.EditorLevelLibrary.get_pie_worlds(False):
            RESULTS.append(("FAIL", "PIE stopped", "")); finish(); return
        try:
            if state["gen"] is None:
                if state["i"] >= len(SCENARIOS):
                    finish(); return
                state["gen"] = SCENARIOS[state["i"]](c)
            next(state["gen"])
        except StopIteration:
            state["gen"] = None; state["i"] += 1
        except Exception as e:
            RESULTS.append(("FAIL", "scenario %d crashed" % state["i"], repr(e)))
            state["gen"] = None; state["i"] += 1

    state["handle"] = unreal.register_slate_post_tick_callback(tick)
    builtins.aegis_move_results = RESULTS
    builtins.aegis_move_state = state
    print("movement test started:", len(SCENARIOS), "scenarios ->", OUT)


run()
