"""Not in GDD (Emrecan 22.12.2026) · more ammunition: ammo ran out too fast.
 setup()  - crate model + materials, higher drops in DT_LootRules / DA_LootTuning
 place()  - open ammo crates (AAegisSupplySpot, tag "AmmoCrate") in the open chapter level: around every arena, where the crate refills after a while,
            and beside the way between them, one filling each. Spots come from the navmesh, against a wall, never in a spawn point or a doorway.
Safe to run again. AMMO_DO = "setup" / "list" / "place"; PIE stopped. Rebuild the navigation afterwards and save (done by place)."""
import json, math
import unreal

ROOT_ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
V = unreal.Vector
DIR = "/Game/Aegis/Environment/Props/AmmoCrate"
LOOT = unreal.AegisLootType
ARENA_CRATES, ARENA_REACH, REFILL = 4, 2600.0, 50.0        # crates per arena, how far from its spawn points, seconds until a crate is full again
WAY_STEP, APART = 4200.0, 1300.0                           # cm of way between two crates, smallest distance between any two


def setup():
    ns = {}
    exec(open(ROOT_ + "Tools/Content/mat_lib.py", encoding="utf-8").read(), ns)
    kit = unreal.load_asset("/Game/Aegis/Environment/Arctic/Glacier/M_CampKit")
    S = {"Shell": ((0.030, 0.042, 0.038), 0.3, 0.5, 0.45, 0.0), "Panel": ((0.30, 0.31, 0.32), 0.0, 0.45, 0.45, 0.0), "Steel": ((0.09, 0.095, 0.105), 0.95, 0.42, 0.5, 0.0),
         "Rubber": ((0.013, 0.013, 0.015), 0.0, 0.85, 0.2, 0.0), "Brass": ((0.60, 0.36, 0.11), 1.0, 0.32, 0.25, 0.0), "Glow": ((1.0, 0.33, 0.04), 0.0, 0.4, 0.0, 6.0)}
    mats = {n: ns["inst"](DIR, "MI_AmmoCrate_" + n, kit, dict(Metallic=m, Roughness=r, Wear=w, Cover=0.0, Glow=g), dict(Color=c)) for n, (c, m, r, w, g) in S.items()}
    sm = ns["mesh"](DIR, "SM_AmmoCrate", ROOT_ + "Tools/Content/Models/Weapons/SM_AmmoCrate.fbx", mats)
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    sub.remove_collisions(sm); sub.add_simple_collisions(sm, unreal.ScriptCollisionShapeType.BOX)
    unreal.EditorAssetLibrary.save_loaded_asset(sm)
    t = unreal.load_asset("/Game/Aegis/Data/DA_LootTuning")
    for k, v in (("small_ammo", 20), ("universal_mag_ammo", 50), ("need_ammo_threshold", 0.45), ("max_pickups_on_ground", 18)):
        print("LOOT", k, t.get_editor_property(k), "->", v); t.set_editor_property(k, v)
    unreal.EditorAssetLibrary.save_loaded_asset(t)
    table = unreal.load_asset("/Game/Aegis/Data/DT_LootRules"); F = unreal.DataTableFunctionLibrary
    rows = json.loads(F.export_data_table_to_json_string(table))
    for r in rows:
        new = {"Rusher": 0.55, "Support": 0.5, "GlassCannon": 0.7, "Elite": 1.0}.get(r["Name"])
        if new:
            print("CHANCE", r["Name"], r["AmmoSmallChance"], "->", new); r["AmmoSmallChance"] = new
    assert F.fill_data_table_from_json_string(table, json.dumps(rows)); unreal.EditorAssetLibrary.save_loaded_asset(table)


eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def spots():
    """[(location, yaw, refill, label)] for the open level."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); acts = [a for a in eas.get_all_level_actors() if "AmmoCrate" not in [str(t) for t in a.tags]]
    N, SL = unreal.NavigationSystemV1, unreal.SystemLibrary
    VIS = unreal.TraceTypeQuery.ECC_VISIBILITY if hasattr(unreal.TraceTypeQuery, "ECC_VISIBILITY") else unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
    of = lambda n: [a for a in acts if a.get_class().get_name().startswith(n)]
    keep_off = [(a.get_actor_location(), r) for n, r in (("AegisArenaSpawnPoint", 260), ("AegisArenaDoor", 420), ("PlayerStart", 350), ("AegisCheckpoint", 250), ("AegisHack", 300), ("AegisWeaponPickup", 300), ("AegisSupplySpot", 700),
                                                         ("AegisWorkbench", 300), ("AegisExplosiveBarrel", 260), ("AegisStash", 250), ("AegisEnemy", 200)) for a in of(n)]
    out = []

    def trace(a, b):
        h = SL.line_trace_single(world, a, b, VIS, False, [], unreal.DrawDebugTrace.NONE, True)
        return h.to_tuple() if h and h.to_tuple()[0] else None

    def on_nav(p, reach):
        r = N.project_point_to_navigation(world, p, None, None, reach); r = r if isinstance(r, V) else None
        return r if r and r.length() > 1 and (r - p).length() < reach.length() else None

    def fit(p):
        """Navmesh point -> a place against the nearest wall within 6 m, floor flat, room in front."""
        best = None
        for k in range(16):
            a = k * math.pi / 8; d = V(math.cos(a), math.sin(a), 0)
            h = trace(p + V(0, 0, 45), p + V(0, 0, 45) + d * 600)
            if not h or abs(h[7].z) > 0.2: continue
            n = V(h[7].x, h[7].y, 0).normal(); q = h[5] + n * 50.0
            if -n.dot(d) < 0.75: continue
            side = V(-n.y, n.x, 0)
            floors = [trace(q + side * s + n * f + V(0, 0, 60), q + side * s + n * f - V(0, 0, 90)) for s, f in ((0, 0), (46, 0), (-46, 0), (0, 24), (0, 110))]
            if any(f is None for f in floors): continue
            zs = [f[5].z for f in floors]
            if max(zs) - min(zs) > 4 or any(f[7].z < 0.98 for f in floors): continue
            if trace(q + side * 60 + V(0, 0, 40), q - side * 60 + V(0, 0, 40)) or trace(q + V(0, 0, 60), q + n * 170 + V(0, 0, 60)) or trace(q + V(0, 0, 30), q + V(0, 0, 200)): continue
            q = V(q.x, q.y, zs[0]); front = on_nav(q + n * 90, V(60, 60, 80))
            if not front: continue
            if best is None or h[3] < best[2]: best = (q, math.degrees(math.atan2(n.y, n.x)), h[3])
        return best

    def free(q, apart):
        return all((q - l).length() > r for l, r in keep_off) and all((q - o[0]).length() > apart for o in out)

    directors = of("AegisArenaDirector")
    for d in directors:
        pts = [s.get_actor_location() for s in d.get_editor_property("spawn_points") if s] or [d.get_actor_location()]
        mid = V(sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts), sum(p.z for p in pts) / len(pts)); found = []
        for ring in (700, 1200, 1800, ARENA_REACH):
            for k in range(12):
                a = k * math.pi / 6 + ring * 0.001; c = mid + V(math.cos(a), math.sin(a), 0) * ring
                if min((c - p).length() for p in pts) > 1500: continue
                p = on_nav(c, V(250, 250, 400))
                if not p: continue
                f = fit(p)
                if f and free(f[0], APART): found.append(f)
        # spread them: always take the one farthest from those already taken
        n = 0
        while found and n < ARENA_CRATES:
            found = [f for f in found if free(f[0], APART)]
            if not found: break
            f = max(found, key=lambda f: min([(f[0] - o[0]).length() for o in out if o[3].startswith(d.get_actor_label())] or [9e9 - (f[0] - mid).length()]))
            out.append((f[0], f[1], REFILL, "%s_%d" % (d.get_actor_label(), n + 1))); n += 1
        print("ARENA", d.get_actor_label(), n)
    # the way: PlayerStart, checkpoints and the middles of the arenas in the order of the chapter (nearest next)
    def beside(p, d):
        """No wall near: a place at the side of the way with room all round."""
        side = V(-d.y, d.x, 0).normal()
        for off in (230, -230, 330, -330):
            c = on_nav(p + side * off, V(60, 60, 120)); f = trace(c + V(0, 0, 60), c - V(0, 0, 90)) if c else None
            if not f or f[7].z < 0.98: continue
            q = f[5]
            if any(trace(q + V(0, 0, 35), q + V(0, 0, 35) + V(math.cos(k * math.pi / 4), math.sin(k * math.pi / 4), 0) * 120) for k in range(8)): continue
            rim = [trace(q + V(x, y, 60), q + V(x, y, -90)) for x in (-50, 50) for y in (-50, 50)]
            if any(r is None or abs(r[5].z - q.z) > 4 for r in rim): continue
            t = side * (-1 if off > 0 else 1); return (q, math.degrees(math.atan2(t.y, t.x)), 0)
        return None

    start = of("PlayerStart")[0].get_actor_location(); todo = [a.get_actor_location() for a in of("AegisCheckpoint")]
    for d in directors:
        pts = [s.get_actor_location() for s in d.get_editor_property("spawn_points") if s]
        todo += pts[:1]
    at, left, walked = on_nav(start, V(300, 300, 500)) or start, WAY_STEP * 0.4, 0.0
    while todo:
        nxt = min(todo, key=lambda p: (p - at).length()); todo.remove(nxt); goal = on_nav(nxt, V(400, 400, 600))
        if not goal: continue
        path = N.find_path_to_location_synchronously(world, at, goal); P = list(path.path_points) if path else []
        for a, b in zip(P, P[1:]):
            L = (b - a).length(); s = 0.0
            while s < L - 1:
                step = min(250.0, L - s); s += step; left -= step; walked += step
                if left <= 0:
                    c = a + (b - a) * (s / L); f = fit(c)
                    if not f or not free(f[0], APART * 1.2): f = beside(c, b - a)
                    if f and free(f[0], APART * 1.2): out.append((f[0], f[1], 0.0, "Way_%02d" % (sum(o[3].startswith("Way") for o in out) + 1))); left = WAY_STEP
        at = goal
    print("WAY %.0f m" % (walked / 100))
    return out


def place(dry=False):
    S = spots()
    for q, yaw, refill, label in S:
        print("  %-28s %6.0f %6.0f %6.0f  yaw %4.0f  %s" % (label, q.x, q.y, q.z, yaw, "refills" if refill else "once"))
    print("CRATES", len(S))
    if dry: return
    for a in eas.get_all_level_actors():
        if "AmmoCrate" in [str(t) for t in a.tags]: eas.destroy_actor(a)
    sm = unreal.load_asset(DIR + "/SM_AmmoCrate")
    for q, yaw, refill, label in S:
        a = eas.spawn_actor_from_class(unreal.AegisSupplySpot, q, unreal.Rotator(0, 0, yaw)); a.tags = ["AmmoCrate"]; a.set_actor_label("Ammo_" + label); a.set_folder_path("Ammo")
        for k, v in dict(type=LOOT.AMMO_UNIVERSAL, respawn_seconds=refill, active_range=5000.0, pickup_height=22.0).items(): a.set_editor_property(k, v)
        a.crate.set_static_mesh(sm)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, "RebuildNavigation")


DO = globals().get("AMMO_DO", "list")
if DO == "setup": setup()
else: place(DO != "place")
