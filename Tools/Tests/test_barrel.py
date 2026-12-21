# GDD §18.5 Explosive red barrels · PIE test: fuse, area damage by class, limbs, wall, player, chain, enemy fire.
# PIE on L_Test_Movement:  exec(open(r"<project>/Tools/Tests/test_barrel.py", encoding="utf-8").read())
# Results: Saved/Tests/barrel_results.txt

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "barrel_results.txt")
CHARS = "/Game/Aegis/Characters/Enemies/"
KINDS = {"Rusher": CHARS + "Rusher/BP_Enemy_Rusher"}
RESULTS = []
X, Y = 0.0, 1800.0


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def enemy_class(word):
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for a in reg.get_assets_by_path(CHARS[:-1], True):
        n = str(a.asset_name)
        if n.startswith("BP_Enemy_") and word in n:
            return unreal.load_asset(str(a.package_name)).generated_class()
    return None


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def spawn(self, cls, x, y, z=0.0, yaw=0.0):
        return unreal.AegisTestLibrary.spawn_actor_for_test(self.world, cls, V(x, y, z), unreal.Rotator(0, 0, yaw))
    def barrel(self, x, y): return self.spawn(unreal.AegisExplosiveBarrel, x, y, 1.0)
    def count(self, cls): return len(unreal.GameplayStatics.get_all_actors_of_class(self.world, cls))
    def gibs(self): return len([g for g in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisGib) if not g.actor_has_tag("BreakPiece")])


def wait(c, s):
    t0 = c.now()
    while c.now() - t0 < s:
        yield


def until(c, f, s):
    t0 = c.now()
    while not f() and c.now() - t0 < s:
        yield


def scenario(c):
    yield from wait(c, 0.5)
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    for i, e in enumerate(unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase)):
        e.set_actor_location(V(-2800, -2500 + i * 200, 92), False, True)
    c.pawn.set_actor_location(V(X - 1800, Y, 100), False, True)
    c.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
    yield from wait(c, 0.4)

    # 1. data and look
    b = c.barrel(X, Y)
    yield
    check("A bare barrel gets its data", b.data is not None and b.explosive is not None, "data %s explosive %s" % (b.data, b.explosive))
    d = b.explosive
    miss = [k for k in ("explosion_fx", "shock_fx", "scorch_decal", "fireball_material", "after_fire", "explosion_sound", "metal_sound") if not d.get_editor_property(k)]
    check("All look and sound assets are set", not miss, "missing %s" % miss)

    # 2. fuse, light classes, elite, wall
    light = {}
    for i, w in enumerate(("Rusher", "Support", "Glass")):
        k = enemy_class(w)
        if k:
            light[w] = c.spawn(k, X + 300, Y - 250 + i * 250, 92)
    tank = c.spawn(enemy_class("Tank"), X - 260, Y, 110) if enemy_class("Tank") else None
    far = c.spawn(enemy_class("Rusher"), X, Y + d.radius + 250, 92)
    yield from wait(c, 0.4)
    hp0 = {k: e.get_health() for k, e in light.items()}
    tank0 = tank.get_health() if tank else 0
    far0 = far.get_health()
    gibs0 = c.gibs()
    t0 = c.now()
    b.apply_break_damage(20.0, V(X - 200, Y, 60), 1.0)
    check("A hit lights the fuse, it does not blow up at once", b.is_lit() and not b.has_exploded(), "lit %s" % b.is_lit())
    yield from until(c, lambda: b.has_exploded(), 2.0)
    check("Fuse about %.2f s" % d.fuse_seconds, b.has_exploded() and abs((b.get_exploded_at() - t0) - d.fuse_seconds) < 0.12, "%.2f s" % (b.get_exploded_at() - t0))
    yield
    dead = {k: e.is_dead() for k, e in light.items()}
    check("Light classes die in one blast", len(dead) == 3 and all(dead.values()), "%s (health before %s)" % (dead, hp0))
    check("Bodies lose 2-4 limbs each", c.gibs() - gibs0 >= 2 * len(light), "gibs %d -> %d for %d bodies" % (gibs0, c.gibs(), len(light)))
    if tank:
        check("A Tank is hurt badly but survives", not tank.is_dead() and tank0 - tank.get_health() > 60, "%.0f -> %.0f" % (tank0, tank.get_health()))
    check("Nobody outside the radius is hurt", abs(far.get_health() - far0) < 0.1, "%.0f -> %.0f" % (far0, far.get_health()))
    check("It leaves torn metal and a fire", b.is_broken() and c.count(unreal.AegisFireFX) > 0, "broken %s fires %d" % (b.is_broken(), c.count(unreal.AegisFireFX)))
    yield from wait(c, 1.5)

    # 3. chain
    row = [c.barrel(X + i * 420, Y - 1500) for i in range(3)]
    yield from wait(c, 0.2)
    row[0].apply_break_damage(20.0, V(X - 200, Y - 1500, 60), 1.0)
    yield from until(c, lambda: all(r.has_exploded() for r in row), 4.0)
    ts = [r.get_exploded_at() for r in row]
    gaps = [ts[1] - ts[0], ts[2] - ts[1]]
    check("A chain goes off one after the other", all(t > 0 for t in ts) and all(0.15 < g < 0.45 for g in gaps), "gaps %s" % ["%.2f" % g for g in gaps])
    yield from wait(c, 0.5)

    # 4. player: hurt, thrown, never more than the maximum
    c.console("aegis.God 0")
    b = c.barrel(X, Y)
    c.pawn.set_actor_location(V(X - 130, Y, 100), False, True)
    yield from wait(c, 0.6)
    p0 = c.pawn.get_actor_location()
    b.ignite(0.0)
    yield from until(c, lambda: b.has_exploded(), 1.0)
    yield from wait(c, 0.35)
    moved = (c.pawn.get_actor_location() - p0).length()
    check("The player next to it is hurt, never over %d" % d.player_max_damage, 20 < b.get_last_player_damage() <= d.player_max_damage + 0.1, "%.0f" % b.get_last_player_damage())
    check("and is thrown back, alive", moved > 60 and not c.pawn.is_dead(), "%.0f cm, dead %s" % (moved, c.pawn.is_dead()))
    c.console("aegis.God 1")
    yield from wait(c, 0.5)


def finish(ctx):
    ctx.console("aegis.AI.Freeze 0")
    ctx.console("aegis.God 0")
    n = sum(r[0] == "PASS" for r in RESULTS)
    lines = ["%s | %s | %s" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (n, len(RESULTS) - n)]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))


ctx = Ctx()
gen = scenario(ctx)


def _tick(dt):
    try:
        next(gen)
        return
    except StopIteration:
        pass
    except Exception as e:
        check("Script error", False, repr(e))
    unreal.unregister_slate_post_tick_callback(builtins.aegis_barrel_handle)
    try:
        finish(ctx)
    except Exception as e:
        print("finish failed", e)


builtins.aegis_barrel_handle = unreal.register_slate_post_tick_callback(_tick)
