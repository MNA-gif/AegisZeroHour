# GDD §18.9 Prop scale (Not in GDD before, Karahan 22.12.2026): furniture that read as toys next to the player gets its real size.
#  - Workbench: worktop at 92 cm (it was 46 cm, knee height), 2 m long; the lamp goes above it.
#  - Loot stashes (DA_EconomyTuning.StashMeshScale): a military chest of 56 cm instead of 42.
#  - Wooden crates: small ones x2, the others x1.35. A stack grows around its own foot, so it stays a stack.
# Idempotent: a changed crate carries the tag "PropScaled". Works on the open level (L_Ch1_RustyRain or L_Ch2_WhiteSilence), PIE stopped.
import re
import unreal

V = unreal.Vector
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
BENCH_SCALE, BENCH_LAMP = 2.0, 290.0
STASH_SCALE = 1.2
CRATES = ("SM_wooden_military_crate", "SM_wooden_crate_02")
OTHER = {"SM_portable_generator": 1.4}
# Stacks that stand close together: own factor and a sideways shift (x).
OVERRIDE = {"Tidy_C1_Maze_DrugCrate_575": (1.8, -28.0), "Tidy_C1_Maze_DrugCrate_576": (1.8, 18.0), "Tidy_C1_Maze_Forklift_577": (1.35, 0.0)}


def box(a):
    c = a.static_mesh_component
    b, t = c.static_mesh.get_bounding_box(), c.get_world_transform()
    P = [t.transform_location(V(x, y, z)) for x in (b.min.x, b.max.x) for y in (b.min.y, b.max.y) for z in (b.min.z, b.max.z)]
    return [min(p.x for p in P), min(p.y for p in P), min(p.z for p in P), max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)]


def touching(p, q, gap=4.0):
    return all(p[i] < q[i + 3] + gap and q[i] < p[i + 3] + gap for i in range(3))


def benches(world):
    lamps = [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.PointLight)]
    for b in [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.AegisWorkbench)]:
        m = b.get_component_by_class(unreal.StaticMeshComponent)
        old = m.get_world_scale().z
        m.set_world_scale3d(V(BENCH_SCALE, BENCH_SCALE, BENCH_SCALE))      # the mesh pivot is on the floor
        p = b.get_actor_location()
        bb = m.static_mesh.get_bounding_box()
        half = V((bb.max.x - bb.min.x) * BENCH_SCALE / 2, (bb.max.y - bb.min.y) * BENCH_SCALE / 2, 85)
        hits = unreal.SystemLibrary.box_overlap_actors(world, V(p.x, p.y, p.z + 100), half, [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2], None, [b])
        print("MODIFIED:", b.get_actor_label(), "%.2f -> %.2f" % (old, BENCH_SCALE), "overlaps:", [h.get_actor_label() for h in hits or []])
        for l in lamps:
            q = l.get_actor_location()
            if abs(q.x - p.x) < 60 and abs(q.y - p.y) < 60 and 100 < q.z - p.z < BENCH_LAMP - 1:
                l.set_actor_location(V(q.x, q.y, p.z + BENCH_LAMP), False, False)
                print("MOVED:", l.get_actor_label())
        if not any(abs(l.get_actor_location().x - p.x) < 120 and abs(l.get_actor_location().y - p.y) < 120 for l in lamps):
            f = b.get_actor_forward_vector()              # a warm work lamp in front of the lid, like the bench before the boss
            l = EAS.spawn_actor_from_class(unreal.PointLight, V(p.x + f.x * 72, p.y + f.y * 72, p.z + BENCH_LAMP), unreal.Rotator(0, 0, 0))
            l.set_actor_label(b.get_actor_label() + "_Light")
            l.set_folder_path("Gameplay")
            l.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            l.light_component.set_intensity(120.0)
            l.light_component.set_light_color(unreal.LinearColor(1.0, 0.72, 0.4, 1.0))
            l.light_component.set_attenuation_radius(400.0)
            l.light_component.set_cast_shadows(False)
            print("CREATED:", l.get_actor_label())


def crates():
    todo = []
    for a in EAS.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor) or not a.static_mesh_component.static_mesh or not a.static_mesh_component.is_visible():
            continue
        n = a.static_mesh_component.static_mesh.get_name()
        if (n in CRATES or n in OTHER) and "PropScaled" not in [str(t) for t in a.tags]:
            todo.append((a, n, box(a)))
    groups = []
    for it in todo:                                   # touching crates form one stack
        near = [g for g in groups if any(touching(it[2], o[2]) for o in g)]
        merged = [it] + [o for g in near for o in g]
        groups = [g for g in groups if g not in near] + [merged]
    for g in groups:
        x = (min(o[2][0] for o in g) + max(o[2][3] for o in g)) / 2
        y = (min(o[2][1] for o in g) + max(o[2][4] for o in g)) / 2
        z = min(o[2][2] for o in g)
        k = OTHER.get(g[0][1]) or (2.0 if min(o[2][5] - o[2][2] for o in g) < 40 else 1.35)
        dx = 0.0
        for key, (kk, sh) in OVERRIDE.items():
            if g[0][0].get_actor_label().startswith(key):
                k, dx = kk, sh
        for a, n, _ in g:
            p, s = a.get_actor_location(), a.get_actor_scale3d()
            a.set_actor_location(V(x + dx + (p.x - x) * k, y + (p.y - y) * k, z + (p.z - z) * k), False, False)
            a.set_actor_scale3d(V(s.x * k, s.y * k, s.z * k))
            a.tags = list(a.tags) + ["PropScaled"]
        print("SCALED: x%.2f" % k, len(g), g[0][0].get_actor_label(), (round(x), round(y), round(z)))


def run():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_name() not in ("L_Ch1_RustyRain", "L_Ch2_WhiteSilence"):
        print("open a chapter level first")
        return
    t = unreal.load_asset("/Game/Aegis/Data/DA_EconomyTuning")
    if t:
        t.set_editor_property("stash_mesh_scale", STASH_SCALE)
        print("SAVED DA_EconomyTuning", unreal.EditorAssetLibrary.save_loaded_asset(t))
    benches(world)
    crates()
    for a in EAS.get_all_level_actors():              # the level copies of the stashes read the tuning only at BeginPlay
        if isinstance(a, unreal.AegisStash):
            a.get_component_by_class(unreal.StaticMeshComponent).set_relative_scale3d(V(STASH_SCALE, STASH_SCALE, STASH_SCALE))
    unreal.SystemLibrary.execute_console_command(world, "RebuildNavigation")
    print("SAVED", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())


run()
