# Not in GDD (Emrecan 22.12.2026) · PIE test of the death screen: the world stops, the weapon leaves the picture, the player comes back able to play.
# Run with run_suites.py ("death") on L_Test_Movement. Results: Saved/Tests/death_results.txt, pictures death_*.png in Saved/Screenshots.
import unreal, builtins, os, time

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Tests", "death_results.txt")
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.inv = self.pawn.get_weapon_inventory()
        self.rig = self.pawn.get_component_by_class(unreal.AegisFPRigComponent)
        self.foe = next(e for e in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisEnemyBase) if e.get_actor_label().startswith("Rusher_"))

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def paused(self): return unreal.GameplayStatics.is_game_paused(self.world)
    def seen(self): return self.rig.get_arms_mesh().is_visible()
    def shot(self, n): unreal.SystemLibrary.execute_console_command(self.world, "shot showui filename=death_%s" % n)

    def kill(self):
        for _ in range(4):
            if not self.pawn.is_dead(): unreal.AegisDamageLibrary.apply_damage(self.foe, self.pawn, 1.0e5, unreal.GameplayTag(), None)
        return self.pawn.is_dead()


def wait(c, s):
    t = c.now()
    while c.now() - t < s: yield


def real(s):                      # real seconds: the game clock stands still while the death screen is up
    t = time.time()
    while time.time() - t < s: yield


def key(c, n):
    IS.inject_action(I + "IA_WeaponSlot", float(n)); yield; yield; yield
    t = c.now()
    while c.inv.is_switching() and c.now() - t < 1.5: yield
    yield from wait(c, 0.75)


def die(c, name, during, picture=False):
    """during() is what the player is doing when the last hit lands"""
    yield from during()
    ok = c.kill(); t0 = time.time(); w = c.inv.get_current_weapon()
    if picture:
        yield from real(0.15); c.shot("a")
    yield from real(0.9 - (time.time() - t0))
    g0, p0, ammo = c.now(), c.foe.get_actor_location(), w.get_ammo_in_magazine()
    stopped, hidden = c.paused(), not c.seen()
    if picture: c.shot("b")
    yield from real(0.8)
    g1, p1 = c.now(), c.foe.get_actor_location()
    check(name + ": the world stops behind the death screen", ok and stopped and g1 - g0 < 0.001 and (p1 - p0).length() < 0.01, "dead %s, paused %s, game clock +%.3f s, enemy moved %.2f cm" % (ok, stopped, g1 - g0, (p1 - p0).length()))
    check(name + ": the weapon is out of the picture and does not fire", hidden and w.get_ammo_in_magazine() == ammo and not c.inv.is_fire_held(), "hidden %s, ammo %d -> %d, trigger %s" % (hidden, ammo, w.get_ammo_in_magazine(), c.inv.is_fire_held()))
    if picture: c.shot("c")
    while c.pawn.is_dead() and time.time() - t0 < 8: yield
    took = time.time() - t0
    for _ in range(40): yield
    if picture: c.shot("d")
    check(name + ": back after about 3 s, the world runs, full health, weapon in the hands", not c.pawn.is_dead() and 2.6 < took < 4.0 and not c.paused() and c.pawn.get_health() >= c.pawn.get_max_health() - 0.1 and c.seen() and not c.rig.is_playing_move() and not c.inv.get_current_weapon().is_reloading(),
          "%.1f s, paused %s, health %.0f, weapon seen %s, move %s" % (took, c.paused(), c.pawn.get_health(), c.seen(), c.rig.is_playing_move()))


def fires(c, name):
    w = c.inv.get_current_weapon(); a = w.get_ammo_in_magazine(); swing = False
    IS.inject_action(I + "IA_Fire", 1.0); t = c.now()
    while c.now() - t < 0.5:
        yield; swing = swing or (w.is_melee() and c.rig.is_playing_move())     # (the swing counter starts again at 1 with every chain)
    check(name + ": the weapon works again", swing if w.is_melee() else w.get_ammo_in_magazine() < a, "ammo %d -> %d, swing %s" % (a, w.get_ammo_in_magazine(), swing))


def scenario(c):
    yield from wait(c, 0.8)

    def shooting():
        t = c.now()
        while c.now() - t < 0.4: IS.inject_action(I + "IA_Fire", 1.0); yield
    yield from die(c, "Shooting", shooting, True)
    yield from fires(c, "Shooting")

    yield from key(c, 2)

    def reloading():
        IS.inject_action(I + "IA_Reload", 1.0); yield; yield; yield
        yield from wait(c, 0.5)
    yield from fires(c, "Pistol before")
    yield from die(c, "Reloading the pistol", reloading)
    yield from fires(c, "Pistol")

    yield from key(c, 3)

    def cutting():
        IS.inject_action(I + "IA_Fire", 1.0); yield; yield
        yield from wait(c, 0.12)
    yield from die(c, "In the middle of a slash", cutting)
    yield from fires(c, "Blade")


def finish():
    unreal.PerformanceService.set_background_throttling(True)
    p = sum(r[0] == "PASS" for r in RESULTS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join("%s | %s | %s" % r for r in RESULTS) + "\nTOTAL %d/%d passed\n" % (p, len(RESULTS)))


_ctx = Ctx(); _gen = scenario(_ctx)


def _tick(dt):
    try:
        next(_gen)
    except StopIteration:
        unreal.unregister_slate_post_tick_callback(builtins.death_handle); finish()
    except Exception:
        import traceback
        unreal.unregister_slate_post_tick_callback(builtins.death_handle)
        check("test crashed", False, traceback.format_exc().replace("\n", " | ")); finish()


builtins.death_handle = unreal.register_slate_post_tick_callback(_tick)
