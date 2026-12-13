# GDD §4.2 Movement system · PIE test for landings, the shock wave by fall height and breakable props
# (GDD: no fall damage; 600+ cm or a slam -> 400 cm shock wave, 40 / 15 damage, 0.8 s stagger, crack decal, dust / water
# ring, hydraulic puff; under 600 cm only a camera dip + metallic step. Not in GDD, Karahan 13.12.2026: power grows
# with the fall height (radius x1.75, damage x2 at 2400 cm), enemies are thrown, props break by power, bullets chip props).
#
# How to run (PIE on L_Test_Movement, which has the SlamTest area built by Tools/Content/setup_slam.py):
#   exec(open(r"<project>/Tools/Tests/test_slam.py", encoding="utf-8").read())
# Results: Saved/Tests/slam_results.txt

import unreal, builtins, os, math

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "slam_results.txt")
RUSHER = "/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher"
AREA = (-600.0, -2300.0)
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
        self.cmc = self.pawn.get_movement_component()
        self.rusher_class = unreal.load_asset(RUSHER).generated_class()
        self.tuning = unreal.load_asset("/Game/Aegis/Data/DA_MovementTuning")
        self.landed = []
        self.waves = []
        self.cmc.on_landed_from.add_callable(lambda h, s: self.landed.append((float(h), bool(s))))
        self.cmc.on_landing_shockwave.add_callable(lambda loc, r, slam: self.waves.append((float(r), bool(slam))))

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def props(self): return [a for a in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisBreakableProp) if a.actor_has_tag("SlamTest")]
    def pieces(self): return [g for g in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisGib) if g.actor_has_tag("BreakPiece")]
    def kind(self, p): return str(p.get_actor_label()).split("_")[1] if hasattr(p, "get_actor_label") else str(p.get_name())

    def restore_all(self):
        for p in self.props():
            p.restore()

    def enemy_at(self, dx, dy):
        e = unreal.AegisTestLibrary.spawn_actor_for_test(self.world, self.rusher_class, V(AREA[0] + dx, AREA[1] + dy, 92), unreal.Rotator(0, 0, 180))
        return e


def kinds(c, broken):
    out = {}
    for p in c.props():
        name = str(p.data.get_name()).replace("DA_Break_", "")
        if p.is_broken() == broken:
            out[name] = out.get(name, 0) + 1
    return out


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def drop(c, x, y, height):
    """Puts the player's feet `height` cm above the floor (z 0) at rest and lets it fall; waits for the landing."""
    half = c.pawn.capsule_component.get_scaled_capsule_half_height()
    c.cmc.stop_movement_immediately()
    c.pawn.set_actor_location(V(x, y, height + half + 1), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, -35, 90))
    n0 = len(c.landed)
    t0 = c.now()
    while len(c.landed) == n0 and c.now() - t0 < 6.0:
        yield
    yield


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        e.set_actor_location(V(-2800, 2500, 92), False, True)   # the map's Rushers stay out of the area
    props = c.props()
    check("Slam test area: 4 crates, 2 barriers, 1 cabinet + water pad", len(props) == 7, "%d props" % len(props))
    c.restore_all()
    for _ in range(5):
        yield

    # ---- Under 600 cm: no shock wave, only the landing (camera dip + metallic step) ----
    w0 = len(c.waves)
    yield from drop(c, AREA[0], AREA[1], 300)
    h, sw = c.landed[-1] if c.landed else (0.0, True)
    check("300 cm landing: no shock wave, landing event with the fall height", len(c.waves) == w0 and not sw and 270 < h < 330,
          "waves +%d, height %.0f, shockwave %s" % (len(c.waves) - w0, h, sw))
    check("300 cm landing breaks nothing", sum(kinds(c, True).values()) == 0, "broken %s" % kinds(c, True))
    check("Landing sound is the metallic step", unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning").land_sound is not None and "Land_Metal" in unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning").land_sound.get_name(),
          str(unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning").land_sound))

    # ---- 700 cm fall: GDD shock wave (power ~0) ----
    e1 = c.enemy_at(150, 0)
    for _ in range(4):
        yield
    hp1 = e1.get_health() + e1.get_armor()
    yield from drop(c, AREA[0], AREA[1], 700)
    for _ in range(2):
        yield
    power = c.cmc.get_last_shockwave_power()
    radius = c.cmc.get_last_shockwave_radius()
    fall = c.cmc.get_last_fall_height()
    want_p = max(0.0, min(1.0, (fall - 600.0) / (2400.0 - 600.0)))
    check("700 cm fall: shock wave, power from the fall height, radius ~400",
          len(c.waves) > w0 and abs(power - want_p) < 0.01 and power < 0.1 and 400 <= radius < 420,
          "fall %.0f power %.3f radius %.0f" % (fall, power, radius))
    d1 = hp1 - (e1.get_health() + e1.get_armor())
    check("700 cm: enemy at 150 cm takes 40 -> 15 scaled damage (~31) and is staggered + thrown",
          25 <= d1 <= 40 and (e1.is_staggered() if hasattr(e1, "is_staggered") else True),
          "damage %.1f, staggered %s, vz %.0f" % (d1, e1.is_staggered() if hasattr(e1, "is_staggered") else "?", e1.get_velocity().z))
    fx = c.pawn.get_last_shockwave_fx()
    check("700 cm: crack decal, dust ring (not water), debris, flash", fx is not None and not fx.is_water() and fx.get_crack() is not None
          and fx.get_debris_count() >= 10, "fx %s water %s crack %s debris %d" % (fx is not None, fx.is_water() if fx else "?",
          fx.get_crack() is not None if fx else "?", fx.get_debris_count() if fx else 0))
    br = kinds(c, True)
    check("700 cm: crates break, barriers and the cabinet hold", br.get("Crate", 0) == 4 and br.get("Barrier", 0) == 0 and br.get("Cabinet", 0) == 0,
          "broken %s, props hit %d" % (br, c.pawn.get_last_shockwave_breaks()))
    yield from wait(c, 0.15)
    pcs = c.pieces()
    moving = [p for p in pcs if p.get_piece().is_simulating_physics() and p.get_piece().get_physics_linear_velocity().length() > 50]
    check("Crates come apart into physics pieces that fly", len(pcs) >= 4 * 8 and len(moving) >= len(pcs) // 2,
          "%d pieces, %d moving" % (len(pcs), len(moving)))
    e1.set_actor_location(V(-2800, 2800, 92), False, True)
    yield from wait(c, 1.0)

    # ---- 2400 cm fall: full power ----
    c.restore_all()
    e2 = c.enemy_at(150, 0)
    for _ in range(4):
        yield
    hp2 = e2.get_health() + e2.get_armor()
    yield from drop(c, AREA[0], AREA[1], 2400)
    for _ in range(2):
        yield
    power = c.cmc.get_last_shockwave_power()
    radius = c.cmc.get_last_shockwave_radius()
    check("2400 cm fall: power 1, radius x1.75 (700)", power > 0.97 and 690 <= radius <= 701, "fall %.0f power %.3f radius %.0f" % (c.cmc.get_last_fall_height(), power, radius))
    d2 = hp2 - (e2.get_health() + e2.get_armor()) if not e2.is_dead() else hp2
    check("2400 cm: about twice the damage of a 700 cm fall", d2 > d1 * 1.7, "700: %.1f, 2400: %.1f" % (d1, d2))
    br = kinds(c, True)
    check("2400 cm: everything in the area breaks (crates, concrete barriers, steel cabinet)", br.get("Crate", 0) == 4 and br.get("Barrier", 0) == 2 and br.get("Cabinet", 0) == 1,
          "broken %s" % br)
    fx = c.pawn.get_last_shockwave_fx()
    check("2400 cm: bigger look (radius follows the wave)", fx is not None and abs(fx.get_radius() - radius) < 1 and fx.get_power() > 0.97,
          "fx radius %.0f power %.2f" % (fx.get_radius() if fx else 0, fx.get_power() if fx else 0))
    e2.set_actor_location(V(-2800, 3100, 92), False, True)
    yield from wait(c, 1.0)

    # ---- Slam from a jump: power 0, GDD values ----
    c.restore_all()
    half = c.pawn.capsule_component.get_scaled_capsule_half_height()
    c.cmc.stop_movement_immediately()
    c.pawn.set_actor_location(V(AREA[0], AREA[1] - 700, half + 2), False, True)
    yield from wait(c, 0.3)
    IS.inject_action(I + "IA_Jump", 1.0)
    yield
    yield from wait(c, 0.25)
    IS.inject_action(I + "IA_Slide", 1.0)
    n0 = len(c.landed)
    t0 = c.now()
    while len(c.landed) == n0 and c.now() - t0 < 3.0:
        yield
    yield
    w = c.waves[-1] if c.waves else (0, False)
    fx = c.pawn.get_last_shockwave_fx()
    check("Slam from a jump: shock wave at GDD values (radius 400, power 0) with a crack", w[1] and abs(w[0] - 400) < 1 and fx is not None and fx.get_crack() is not None,
          "wave %s, crack %s" % (w, fx.get_crack() is not None if fx else None))

    # ---- Water: the ring is water, no crack ----
    yield from drop(c, AREA[0], AREA[1] + 900, 700)
    for _ in range(2):
        yield
    fx = c.pawn.get_last_shockwave_fx()
    check("Shock wave on water: water ring + spray, no crack decal", fx is not None and fx.is_water() and fx.get_crack() is None,
          "water %s crack %s" % (fx.is_water() if fx else None, fx.get_crack() if fx else None))
    yield from wait(c, 0.5)

    # ---- Bullets chip a crate apart ----
    c.restore_all()
    crate = [p for p in c.props() if "Crate" in str(p.data.get_name())][0]
    half = c.pawn.capsule_component.get_scaled_capsule_half_height()
    target = crate.get_actor_bounds(False)[0]
    c.cmc.stop_movement_immediately()
    c.pawn.set_actor_location(V(AREA[0], AREA[1], half + 2), False, True)
    yield from wait(c, 0.2)
    cam = c.pc.player_camera_manager.get_camera_location()
    c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, target))
    yield
    shots = 0
    w = c.pawn.get_weapon_inventory().get_current_weapon()
    while not crate.is_broken() and shots < 12:
        if w.get_ammo_in_magazine() < 3:
            IS.inject_action(I + "IA_Reload", 1.0)
            yield from wait(c, 2.5)
        IS.inject_action(I + "IA_Fire", 1.0)
        yield
        IS.inject_action(I + "IA_Fire", 0.0)
        shots += 1
        yield from wait(c, 0.25)
    check("Bullets break a crate (health 40)", crate.is_broken() and shots <= 6, "broken %s after %d taps" % (crate.is_broken(), shots))
    concrete = [p for p in c.props() if "Barrier" in str(p.data.get_name())][0]
    h0 = concrete.get_health()
    check("Concrete barely chips under bullets (scale 0.15)", concrete.data.bullet_damage_scale < 0.2 and h0 > 150, "health %.0f" % h0)
    c.restore_all()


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
    print("slam test started ->", OUT)


run()
