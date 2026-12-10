# GDD §4.4 Health, armor and damage model · PIE regression test for the Vitals attribute set
#
# How to run (PIE must be running on L_Test_Movement):
#   exec(open(r"<project>/Tools/Tests/test_damage.py", encoding="utf-8").read())
# Results: Saved/Tests/damage_results.txt and builtins.aegis_damage_results.

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "damage_results.txt")
RESULTS = []


def tag(name):
    t = unreal.GameplayTag()
    t.import_text('(TagName="%s")' % name)
    return t


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.cmc = self.pawn.get_component_by_class(unreal.AegisCharacterMovementComponent)
        self.results = []
        self.plates = []
        self.deaths = 0
        self.pawn.on_damaged.add_callable(lambda r: self.results.append(r))
        self.pawn.on_armor_plate_lost.add_callable(lambda left: self.plates.append(left))
        self.pawn.on_died.add_callable(self._died)

    def _died(self): self.deaths += 1
    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def hp(self): return round(self.pawn.get_health(), 2)
    def ar(self): return round(self.pawn.get_armor(), 2)
    def hit(self, amount, type_name=""):
        n = len(self.results)
        ok = unreal.AegisDamageLibrary.apply_damage(None, self.pawn, amount, tag(type_name) if type_name else unreal.GameplayTag(), None)
        return ok, (self.results[n] if len(self.results) > n else None)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def scenario(c):
    yield
    check("Start values 100 / 100", c.hp() == 100 and c.ar() == 100, "health %.1f armor %.1f" % (c.hp(), c.ar()))

    ok, r = c.hit(20, "Damage.Type.Kinetic")
    check("20 damage: armor -14, health -6 (70/30)", ok and c.ar() == 86 and c.hp() == 94,
          "armor %.1f health %.1f" % (c.ar(), c.hp()))
    check("Damage type travels with the hit", r is not None and str(r.damage_type.get_editor_property("tag_name")) == "Damage.Type.Kinetic",
          "type %s" % (r.damage_type.get_editor_property("tag_name") if r else None))

    ok, r = c.hit(20)
    check("Armor 86 -> 72 loses one plate (4 -> 3)", c.ar() == 72 and c.hp() == 88 and c.plates == [3] and r.plates_lost == 1,
          "armor %.1f health %.1f plate events %s" % (c.ar(), c.hp(), c.plates))

    ok, r = c.hit(110)
    check("Armor overflow goes to health (72 armor, 110 hit)", c.ar() == 0 and c.hp() == 50 and r.armor_damage == 72 and r.health_damage == 38,
          "armor %.1f health %.1f (armor -%.1f, health -%.1f), plate events %s" % (c.ar(), c.hp(), r.armor_damage, r.health_damage, c.plates))

    ok, r = c.hit(20)
    check("No armor: all damage to health", c.hp() == 30 and c.ar() == 0, "health %.1f" % c.hp())

    # Dash i-frame (slow motion so the hit lands inside the first 0.15 s)
    unreal.GameplayStatics.set_global_time_dilation(c.world, 0.1)
    yield
    IS.inject_action(I + "IA_Dash", 1.0)
    for _ in range(300):
        if c.cmc.is_dash_invulnerable(): break
        yield
    yield   # the character syncs the tag on its tick
    ok, r = c.hit(10)
    blocked = r is not None and r.blocked
    while c.cmc.is_dashing():
        yield
    unreal.GameplayStatics.set_global_time_dilation(c.world, 1.0)
    yield
    yield
    check("Dash i-frame blocks damage", blocked and c.hp() == 30, "blocked=%s health %.1f" % (blocked, c.hp()))
    ok, r = c.hit(5)
    check("After the dash damage applies again", c.hp() == 25, "health %.1f" % c.hp())

    c.console("aegis.God 1"); yield
    ok, r = c.hit(10)
    god_blocked = r is not None and r.blocked and c.hp() == 25
    c.console("aegis.God 0"); yield
    ok, r = c.hit(5)
    check("aegis.God 1 blocks, aegis.God 0 restores", god_blocked and c.hp() == 20, "god blocked=%s, health after %.1f" % (god_blocked, c.hp()))

    h = c.hp()
    yield from wait(c, 2.0)
    check("No automatic health regeneration", c.hp() == h, "health %.1f -> %.1f after 2 s" % (h, c.hp()))

    c.hit(50)
    d1 = c.deaths
    c.hit(10)
    check("Death at 0 health, broadcast once, no negative health", c.hp() == 0 and d1 == 1 and c.deaths == 1,
          "health %.1f deaths %d -> %d" % (c.hp(), d1, c.deaths))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    _w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
    unreal.SystemLibrary.execute_console_command(_w, "aegis.AI.Freeze 1")   # enemies in the map stay out of this test
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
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
            RESULTS.append(("FAIL", "crashed", repr(e))); finish()

    state["handle"] = unreal.register_slate_post_tick_callback(tick)
    builtins.aegis_damage_results = RESULTS
    print("damage test started ->", OUT)


run()
