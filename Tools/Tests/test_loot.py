# GDD §4.7 Dynamic loot algorithm, GDD §4.4 pickups · PIE regression test
#
# How to run (PIE must be running on L_Test_Movement: Rusher_1..3, player starts with the Wraith):
#   exec(open(r"<project>/Tools/Tests/test_loot.py", encoding="utf-8").read())
# Results: Saved/Tests/loot_results.txt and builtins.aegis_loot_results.

import unreal, builtins, os, math

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "loot_results.txt")
RESULTS = []
L = unreal.AegisLootType
K = unreal.AegisKillType
KIN = unreal.AegisAmmoPool.KINETIC


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def near(a, b, tol):
    return abs(a - b) <= tol


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def rusher_tag():
    t = unreal.GameplayTag()
    t.import_text('(TagName="Enemy.Role.Rusher")')
    return t


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.inv = self.pawn.get_weapon_inventory()
        wp = self.world.get_path_name()
        self.loot = unreal.find_object(None, wp + ":AegisLootSubsystem_0")
        found = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisEnemyBase)
        self.enemies = sorted(found, key=lambda e: e.get_actor_label())
        self.collected = []
        self.loot.on_loot_collected.add_callable(lambda t, p: self.collected.append(t))

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)

    def put_player(self, x, y, z=100):
        self.pawn.set_actor_location(V(x, y, z), False, True)
        self.pawn.get_movement_component().set_editor_property("velocity", V(0, 0, 0))

    def put(self, e, x, y, yaw=None):
        e.set_actor_location(V(x, y, 92), False, True)
        if yaw is not None:
            e.set_actor_rotation(unreal.Rotator(0, 0, yaw), True)

    def pickups(self):
        return [p for p in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisPickup) if not p.is_actor_being_destroyed()]

    def clear_pickups(self):
        for p in self.pickups():
            p.destroy_actor()


def ctx_of(role=True, kill=None, health=1.0, ammo=1.0, since=1000.0):
    c = unreal.AegisLootContext()
    if role:
        c.set_editor_property("role", rusher_tag())
    c.set_editor_property("kill_type", kill if kill is not None else K.NORMAL)
    c.set_editor_property("health_pct", health)
    c.set_editor_property("ammo_pct", ammo)
    c.set_editor_property("time_since_last_bio_gel", since)
    return c


def sample(c, ctx, n):
    """n evaluations -> list of {type: count} dicts."""
    out = []
    for _ in range(n):
        drops = c.loot.k2_evaluate_drops(ctx)
        d = {}
        for t in drops:
            d[t] = d.get(t, 0) + 1
        out.append(d)
    return out


def rate(samples, fn):
    return sum(1 for s in samples if fn(s)) / float(len(samples))


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def wait_until(c, fn, timeout):
    t0 = c.now()
    while not fn() and c.now() - t0 < timeout:
        yield
    return fn()


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    yield
    r1, r2, r3 = c.enemies[0], c.enemies[1], c.enemies[2]
    c.loot.set_seed(1234)
    N = 4000

    # ---- 1. Algorithm (no spawning) ----
    import json
    rows = {r["Name"]: r for r in json.loads(unreal.DataTableFunctionLibrary.export_data_table_to_json_string(unreal.load_asset("/Game/Aegis/Data/DT_LootRules")))}
    ru = rows["Rusher"]
    want = {L.AMMO_SMALL: ru["AmmoSmallChance"], L.BIO_GEL_SMALL: ru["BioGelSmallChance"],
            L.ARMOR_SHARD: ru.get("ArmorShardChance", 0.0), L.BIO_POLYMER_FRAGMENT: ru.get("BioFragmentChance", 0.0)}
    s = sample(c, ctx_of(), N)
    got = {k: rate(s, lambda d, k=k: d.get(k, 0) == 1) for k in want}
    only = all(set(d) <= set(want) for d in s)
    check("Base table (DT_LootRules Rusher row): each drop at its table chance, nothing else when healthy",
          all(near(got[k], want[k], 0.03) for k in want) and only,
          ", ".join("%s %.3f/%.2f" % (str(k).split(".")[-1], got[k], want[k]) for k in want) + ", only base drops %s (%d kills)" % (only, N))
    base_shard = want[L.ARMOR_SHARD] > 0

    s = sample(c, ctx_of(health=0.30), N)
    h = rate(s, lambda d: d.get(L.BIO_GEL_SMALL, 0) >= 2)
    s2 = sample(c, ctx_of(ammo=0.20), N)
    m = rate(s2, lambda d: d.get(L.AMMO_UNIVERSAL, 0) == 2)
    check("Need: health 30 % < 35 % -> 2 Bio-Gel at ~85 %; ammo 20 % < 30 % -> 2 universal mags at ~85 %",
          near(h, 0.85, 0.03) and near(m, 0.85, 0.03), "Bio-Gel x2 %.3f, mags x2 %.3f" % (h, m))

    tune = c.loot.get_tuning(); at = tune.get_editor_property("need_ammo_threshold"); mag = tune.get_editor_property("universal_mag_ammo"); cap = tune.get_editor_property("max_pickups_on_ground")
    s = sample(c, ctx_of(health=0.36, ammo=at + 0.01), N)
    none = rate(s, lambda d: d.get(L.BIO_GEL_SMALL, 0) >= 2 or d.get(L.AMMO_UNIVERSAL, 0) > 0)
    check("Need thresholds: just above them (health 36 %, ammo threshold of the data + 1 %) there are no need drops", none == 0.0, "need drops in %.3f of kills" % none)

    s = sample(c, ctx_of(kill=K.GLORY_KILL, health=0.30, ammo=0.20), N)
    shards = all(d.get(L.ARMOR_SHARD, 0) in ((3, 4) if base_shard else (3,)) for d in s)
    gm = rate(s, lambda d: d.get(L.AMMO_UNIVERSAL, 0) == 3)
    gb = rate(s, lambda d: d.get(L.BIO_GEL_SMALL, 0) >= 3)
    nano = rate(s, lambda d: d.get(L.NANO_FRAGMENT, 0) == 1)
    check("Glory kill: always 3 armor shards, need drops x1.5 = 3", shards and near(gm, 0.85, 0.03) and near(gb, 0.85, 0.03),
          "3 shards every time %s, mags x3 %.3f, Bio-Gel x3 %.3f" % (shards, gm, gb))
    check("Glory kill: Nano-Alloy fragment ~12 %", near(nano, 0.12, 0.02), "%.3f" % nano)

    s = sample(c, ctx_of(kill=K.STEALTH_TAKEDOWN), 200)
    check("Stealth takedown: 1 armor shard (+1 from the base table)", all(d.get(L.ARMOR_SHARD, 0) in ((1, 2) if base_shard else (1,)) for d in s), "ok")

    p1 = sample(c, ctx_of(health=0.15, since=7.0), 200)
    p2 = sample(c, ctx_of(health=0.15, since=5.0), 200)
    p3 = sample(c, ctx_of(health=0.25, since=7.0), 200)
    check("Pity: health 15 % and 7 s since last Bio-Gel -> 1 large Bio-Gel always; not at 5 s or 25 % health",
          all(d.get(L.BIO_GEL_LARGE, 0) == 1 for d in p1) and not any(L.BIO_GEL_LARGE in d for d in p2 + p3),
          "15%%/7s %.2f, 15%%/5s %.2f, 25%%/7s %.2f" % (rate(p1, lambda d: L.BIO_GEL_LARGE in d), rate(p2, lambda d: L.BIO_GEL_LARGE in d),
                                                       rate(p3, lambda d: L.BIO_GEL_LARGE in d)))

    s = sample(c, ctx_of(role=False), 200)
    check("Enemy without a DT_LootRules row: no base drop", all(len(d) == 0 for d in s), "ok")

    # ---- 2. Context from the real player ----
    c.console("aegis.God 0")
    unreal.AegisDamageLibrary.apply_damage(r1, c.pawn, 140.0, unreal.GameplayTag(), None)
    unreal.AegisDamageLibrary.apply_damage(r1, c.pawn, 30.0, unreal.GameplayTag(), None)
    yield
    ctx = c.loot.make_context(r2, K.NORMAL)
    check("Context: player health 30 %, full Wraith",
          near(ctx.get_editor_property("health_pct"), 0.30, 0.005) and near(ctx.get_editor_property("ammo_pct"), 1.0, 0.001),
          "health %.3f, ammo %.3f (player health %.1f armor %.1f)" % (ctx.get_editor_property("health_pct"), ctx.get_editor_property("ammo_pct"),
                                                                     c.pawn.get_health(), c.pawn.get_armor()))
    c.console("aegis.God 1")

    # ---- 3. Pickups: magnet, collect, full health ----
    c.put_player(-1500, 0)
    yield
    c.clear_pickups()
    hp0 = c.pawn.get_health()
    far = c.loot.spawn_drops([L.BIO_GEL_SMALL], V(-1500 + 420, 0, 0))[0]
    yield from wait(c, 0.5)
    stayed = far.get_actor_location().x
    check("Pickup 4.2 m away is not pulled", unreal.SystemLibrary.is_valid(far) and near(stayed, -1080, 100) and not far.is_being_pulled(),
          "x %.0f, pulled %s" % (stayed, far.is_being_pulled()))
    far.destroy_actor()
    n = len(c.collected)
    near_p = c.loot.spawn_drops([L.BIO_GEL_SMALL], V(-1500 + 240, 0, 0))[0]   # 2.4 m + up to 0.9 m scatter stays inside the 3.5 m magnet
    got = yield from wait_until(c, lambda: len(c.collected) > n, 1.5)
    check("Pickup 2.4 m away (+ scatter) is pulled in and collected: small Bio-Gel +10 health", got and near(c.pawn.get_health() - hp0, 10.0, 0.01),
          "collected %s, health %.1f -> %.1f" % (got, hp0, c.pawn.get_health()))

    c.pawn.heal(200.0)
    full = c.loot.spawn_drops([L.BIO_GEL_LARGE], V(-1500 + 150, 0, 0))[0]
    yield from wait(c, 0.6)
    check("Full health: Bio-Gel stays on the ground (not pulled, not used)", unreal.SystemLibrary.is_valid(full) and not full.is_actor_being_destroyed()
          and not full.is_being_pulled() and c.pawn.get_health() == c.pawn.get_max_health(),
          "still there %s, health %.0f/%.0f" % (unreal.SystemLibrary.is_valid(full), c.pawn.get_health(), c.pawn.get_max_health()))
    full.destroy_actor()

    ar0 = c.pawn.get_armor()
    n = len(c.collected)
    c.loot.spawn_drops([L.ARMOR_SHARD], V(-1500 + 200, 0, 0))
    yield from wait_until(c, lambda: len(c.collected) > n, 1.5)
    check("Armor shard: +5 armor", near(c.pawn.get_armor() - ar0, 5.0, 0.01), "armor %.1f -> %.1f" % (ar0, c.pawn.get_armor()))

    # Universal mag: empty one magazine first so the reload takes from the pool.
    t0 = c.now()
    while c.inv.get_reserve(KIN) >= c.inv.get_reserve_cap(KIN) and c.now() - t0 < 6.0:
        IS.inject_action(I + "IA_Fire", 1.0)
        yield
    yield from wait(c, 2.3)
    k0 = c.inv.get_reserve(KIN)
    n = len(c.collected)
    c.loot.spawn_drops([L.AMMO_UNIVERSAL], V(-1500 + 200, 0, 0))
    yield from wait_until(c, lambda: len(c.collected) > n, 1.5)
    k1 = c.inv.get_reserve(KIN)
    check("Universal mag: 60 % of its size goes to the held Wraith's Kinetic pool", k0 < 240 and k1 - k0 == min(240 - k0, round(mag * 0.6)), "Kinetic pool %d -> %d" % (k0, k1))

    eco = unreal.AegisEconomySubsystem.get(c.world)
    n0 = eco.get_fragments_collected(unreal.AegisResourceType.NANO_ALLOY)
    n = len(c.collected)
    c.loot.spawn_drops([L.NANO_FRAGMENT], V(-1500 + 200, 0, 0))
    yield from wait_until(c, lambda: len(c.collected) > n, 1.5)
    n1 = eco.get_fragments_collected(unreal.AegisResourceType.NANO_ALLOY)
    check("Nano-Alloy fragment is counted", n1 == n0 + 1, "fragments %d -> %d" % (n0, n1))

    # ---- 4. Scarcity cap: at most 12 on the ground, the oldest goes ----
    c.clear_pickups()
    yield
    first = c.loot.spawn_drops([L.AMMO_SMALL] * 3, V(2000, 2000, 0))
    rest = c.loot.spawn_drops([L.AMMO_SMALL] * cap, V(2000, 2000, 0))
    yield
    alive_first = sum(1 for p in first if unreal.SystemLibrary.is_valid(p) and not p.is_actor_being_destroyed())
    check("3 more than the cap (%d) -> the cap on the ground, the 3 oldest removed" % cap, c.loot.get_pickup_count() == cap and alive_first == 0 and len(c.pickups()) == cap,
          "count %d, actors %d, oldest alive %d" % (c.loot.get_pickup_count(), len(c.pickups()), alive_first))
    # ---- 4b. Models (Not in GDD, Karahan 13.12.2026): every type shows its Blender model, glow in its colour, light, float + spin ----
    c.clear_pickups()
    yield
    allt = [L.BIO_GEL_SMALL, L.BIO_GEL_LARGE, L.AMMO_SMALL, L.AMMO_UNIVERSAL, L.ARMOR_SHARD, L.NANO_FRAGMENT, L.BIO_POLYMER_FRAGMENT]
    ps = [c.loot.spawn_drops([t], V(2000, 2000, 0))[0] for t in allt]
    yield
    bad = []
    for p in ps:
        m = p.get_mesh()
        look = c.loot.get_tuning().get_editor_property("looks")[p.get_loot_type()]
        mesh_ok = p.uses_model() and m.static_mesh is not None and m.static_mesh.get_name().startswith("SM_Loot_")
        glow = [x for x in m.get_materials() if isinstance(x, unreal.MaterialInstanceDynamic)]
        col = glow[0].get_vector_parameter_value("EmissiveColor") if glow else None
        col_ok = col is not None and abs(col.r - look.color.r) < 0.01 and abs(col.g - look.color.g) < 0.01 and abs(col.b - look.color.b) < 0.01
        light = p.get_components_by_class(unreal.PointLightComponent)
        light_ok = len(light) == 1 and light[0].is_visible() and light[0].intensity > 0
        if not (mesh_ok and col_ok and light_ok):
            bad.append((str(p.get_loot_type()), mesh_ok, col_ok, light_ok))
    check("Every pickup type shows its SM_Loot_* model with the type colour on the glow slot and a coloured light", not bad, "bad %s" % bad)
    # Bob range over a second (two samples can sit either side of a sine peak and read the same height).
    zs = [[] for _ in ps]
    y0 = [p.get_actor_rotation().yaw for p in ps]
    t0 = c.now()
    while c.now() - t0 < 1.0:
        for i, p in enumerate(ps):
            zs[i].append(p.get_mesh().get_world_location().z)
        yield
    moved = sum(1 for z in zs if max(z) - min(z) > 1.0)
    spun = sum(1 for i, p in enumerate(ps) if abs(p.get_actor_rotation().yaw - y0[i]) > 5)
    floor_ok = all(10 < p.get_actor_location().z < 40 for p in ps)
    check("Model pickups hover above the floor, bob and spin", moved == len(ps) and spun == len(ps) and floor_ok,
          "bobbing %d, spinning %d of %d, z %s" % (moved, spun, len(ps), [round(p.get_actor_location().z) for p in ps]))
    c.clear_pickups()
    yield

    # ---- 5. Real kills: glory kill drops 3 shards on the floor; debug log ----
    c.console("aegis.Loot.Debug 1")
    c.put(r1, 0, -2000, 90)
    c.put_player(0, -2220)
    cam = c.pawn.get_editor_property("first_person_camera").get_world_location()
    rot = unreal.MathLibrary.find_look_at_rotation(cam, r1.get_actor_location())
    c.pc.set_control_rotation(unreal.Rotator(0, 0, rot.yaw))
    c.pawn.add_armor(200.0)                             # full armor: shards stay on the floor
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r1, 180.0, unreal.GameplayTag(), None)
    yield
    c.clear_pickups()                                   # shards shot off by the setup hit do not count
    yield
    ok = c.pawn.try_glory_kill()
    yield from wait_until(c, lambda: r1.is_dead(), 2.0)
    yield
    shards = [p for p in c.pickups() if p.get_loot_type() == L.ARMOR_SHARD]
    on_floor = all(p.get_actor_location().z < 60 for p in shards)
    want_sh = (3, 4) if base_shard else (3,)   # + 1 from the Rusher base table roll
    check("Glory kill of a Rusher: 3 armor shards (+1 base roll) spawn on the floor around it", ok and len(shards) in want_sh and on_floor,
          "glory %s, shards %d, z %s" % (ok, len(shards), [round(p.get_actor_location().z) for p in shards]))
    yield from wait(c, 0.5)
    still = len([p for p in c.pickups() if p.get_loot_type() == L.ARMOR_SHARD])
    check("Full armor: the shards wait on the floor next to the player", still == len(shards) and still in want_sh, "%d shards left after 0.5 s" % still)
    c.clear_pickups()

    # Normal kill at 30 % health with an empty-ish weapon: need drops (seeded).
    # The glory kill protects the player until its last frame (GDD 21.6 made it longer): hurt him only after that.
    yield from wait_until(c, lambda: not c.pawn.is_in_glory_kill(), 6.0)
    c.console("aegis.God 0")
    c.pawn.heal(200.0)
    # Armor A takes 70 % until empty: a hit of (loss + A) leaves exactly 30 health when 0.7 x hit >= A.
    unreal.AegisDamageLibrary.apply_damage(r3, c.pawn, (c.pawn.get_health() - 30.0) + c.pawn.get_armor(), unreal.GameplayTag(), None)
    c.console("aegis.God 1")
    c.put_player(-2500, -2500)
    c.put(r2, 1500, 0)
    c.loot.set_seed(7)
    before = c.loot.get_pickup_count()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, r2, 1000.0, unreal.GameplayTag(), None)
    yield
    spawned = c.loot.get_pickup_count() - before
    gels = [p for p in c.pickups() if p.get_loot_type() == L.BIO_GEL_SMALL]
    check("Normal kill with the player low on health: need Bio-Gel drops at the body", spawned >= 2 and len(gels) >= 2
          and all(p.get_distance_to(r2) < 200 for p in gels),
          "player health %.1f, pickups %d, Bio-Gel %d" % (c.pawn.get_health(), spawned, len(gels)))

    yield from wait(c, 1.5)                             # the log file is written in the background
    log = os.path.join(PROJECT, "Saved", "Logs", "AegisZeroHour.log")
    with open(log, "r", encoding="utf-8", errors="ignore") as f:
        lines = [l for l in f.read().splitlines()[-400:] if "Loot " in l and "Rusher" in l]
    check("aegis.Loot.Debug 1 writes the decisions to the log", any("glory kill: 3 armor shards" in l for l in lines) and any("need: health" in l for l in lines),
          lines[-1].split("LogAegisGameplay: ")[-1][:160] if lines else "no lines")
    c.console("aegis.Loot.Debug 0")


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.Loot.Debug 0")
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
    builtins.aegis_loot_results = RESULTS
    print("loot test started ->", OUT)


run()
