# Second workbench before each boss (Nebil 20.12.2026): Nano / Bio picked up during the chapter can be spent before the fight.
# Ch1: on the T4 quay strip just before checkpoint 05, outside the F1 boss start volume (x 19400..20000).
# Ch2: in the Z5 high-security pod room next to checkpoint 05, before the Z6 Frost start volume (x 26100..27100).
# Every bench in both levels (also the chapter-start ones) gets the Tripo bench mesh SM_Aegis_Workbench instead of the gray-box cube.
# Idempotent: skips a label that exists, re-applies mesh and lamp settings.
# Run in the editor: exec(open(PROJECT + "Tools/Env/add_boss_benches.py").read(), {})
import unreal

BENCH_MESH = "/Game/Aegis/Environment/Shared/SM_Aegis_Workbench"
BENCH_SCALE = 2.0          # 104 x 200 x 193 cm, worktop at 92 cm (GDD §18.9; fix_prop_scale.py)
LAMP_INTENSITY, LAMP_RADIUS = 42.0, 400.0   # 120 cd burnt the held weapon white (23.12.2026)

BENCHES = {
    "/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain":
        ("F1_Pier_Workbench_BeforeBoss", "A1_Bridge_Workbench_ChapterStart", (18550, -1442), 90.0, "Gameplay"),
    "/Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence":
        ("Z5_Workbench_BeforeBoss", "T1_Workbench_T1", (25500, -880), 0.0, "Gameplay"),
}

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def floor_top(world, x, y, z_from):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, z_from), unreal.Vector(x, y, z_from - 4000),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else None


def dress(world, bench):
    """Tripo bench mesh, default material, bottom resting on the floor under it."""
    m = bench.get_component_by_class(unreal.StaticMeshComponent)
    m.set_static_mesh(unreal.load_asset(BENCH_MESH))
    m.set_world_scale3d(unreal.Vector(BENCH_SCALE, BENCH_SCALE, BENCH_SCALE))
    m.set_editor_property("override_materials", [])
    p = bench.get_actor_location()
    o, e = bench.get_actor_bounds(False)
    bench.set_actor_location(unreal.Vector(p.x, p.y, p.z + 300), False, False)
    floor = floor_top(world, p.x + e.x + 30, p.y, p.z + 250)        # beside the bench, not on top of it
    o, e = bench.get_actor_bounds(False)
    bench.set_actor_location(unreal.Vector(p.x, p.y, p.z + 300 - (o.z - e.z - floor)), False, False)
    o, e = bench.get_actor_bounds(False)
    print("DRESSED:", bench.get_actor_label(), "floor", round(floor), "bottom", round(o.z - e.z), "size", round(2 * e.x), round(2 * e.y), round(2 * e.z))


def add_light(label, bench):
    """Warm lamp over the bench so it reads in a dark room (level-blockout R7: light leads the player)."""
    p = bench.get_actor_location()
    lamp = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(p.x, p.y, p.z + 290), unreal.Rotator(0, 0, 0))
    lamp.set_actor_label(label + "_Light")
    lamp.set_folder_path("Gameplay")
    c = lamp.light_component
    c.set_intensity(LAMP_INTENSITY)
    c.set_light_color(unreal.LinearColor(1.0, 0.72, 0.4, 1.0))
    c.set_attenuation_radius(LAMP_RADIUS)
    c.set_cast_shadows(False)
    print("CREATED:", label + "_Light")


for level, (label, source, (x, y), yaw, folder) in BENCHES.items():
    les.load_level(level)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    acts = eas.get_all_level_actors()
    if any(a.get_actor_label() == label for a in acts):
        print("EXISTS:", label)
        for a in acts:
            if a.get_actor_label() == label + "_Light":
                a.light_component.set_intensity(LAMP_INTENSITY)
                a.light_component.set_attenuation_radius(LAMP_RADIUS)
        for b in acts:
            if isinstance(b, unreal.AegisWorkbench):
                dress(world, b)
        unreal.EditorLoadingAndSavingUtils.save_current_level()
        continue
    src = [a for a in acts if a.get_actor_label() == source][0]
    room_ceiling = -1900 if "Ch2" in level else 1500
    z = floor_top(world, x, y, room_ceiling)
    bench = eas.spawn_actor_from_class(unreal.AegisWorkbench, unreal.Vector(x, y, z + 200), unreal.Rotator(0, 0, yaw))
    bench.set_actor_label(label)
    bench.set_folder_path(folder)
    sm, dm = src.get_component_by_class(unreal.StaticMeshComponent), bench.get_component_by_class(unreal.StaticMeshComponent)
    dm.set_static_mesh(sm.static_mesh)
    dm.set_world_scale3d(sm.get_world_scale())
    for i in range(sm.get_num_materials()):
        dm.set_material(i, sm.get_material(i))
    o, e = bench.get_actor_bounds(False)
    bench.set_actor_location(unreal.Vector(x, y, z + 200 - (o.z - e.z - z)), False, False)   # rest the bottom on the floor
    o, e = bench.get_actor_bounds(False)
    add_light(label, bench)
    print("CREATED:", label, "floor", round(z), "bottom", round(o.z - e.z), "extent", round(e.x), round(e.y), round(e.z))
    unreal.EditorLoadingAndSavingUtils.save_current_level()
