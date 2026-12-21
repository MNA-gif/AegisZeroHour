import unreal
# GDD §18.5 Explosive red barrels · swaps the barrels of the open chapter level for AAegisExplosiveBarrel.
#  - every grey box barrel of SWAP is hidden without collision (kept, so UNDO = True brings it back), its Tripo dressing removed
#  - crates, cups and the burning camp barrel use the same grey box mesh but are not barrels: never swapped
#  - EXTRA: more of them where fights happen
# Tag "ExplosiveBarrelPlaced"; safe to run again. PIE stopped. Set BARRELS_DRY = True to only list.

UNDO = globals().get("UNDO", False)
DRY = globals().get("BARRELS_DRY", False)
MESH = "/Game/Aegis/Environment/Port/Tripo/SM_Port_FuelBarrel"
SWAP = ("Barrel_Explosive", "FuelDrum", "CoolantDrum")
SWAP_EXACT = "Barrel"      # quay and pier: <zone>_Barrel_<n>
NEVER = ("Crate", "Cup_", "FireBarrel")
EXTRA = globals().get("BARRELS_EXTRA", {}) or {
    "L_Ch1_RustyRain": [],
    "L_Ch2_WhiteSilence": [],
}

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
level = world.get_name()


def wanted(a):
    if not isinstance(a, unreal.StaticMeshActor) or a.actor_has_tag("TripoDressing"):
        return False
    label = a.get_actor_label()
    sm = a.static_mesh_component.static_mesh
    if not sm or any(n in label for n in NEVER) or sm.get_name() not in ("SM_Port_Barrel", "SM_Port_FuelBarrel"):
        return False
    return any(s in label for s in SWAP) or label.split("_")[-1].isdigit() and "_%s_" % SWAP_EXACT in label or label.endswith("_" + SWAP_EXACT)


def show(a, on):
    c = a.static_mesh_component
    c.set_visibility(on)
    c.set_hidden_in_game(not on)
    c.set_cast_shadow(on)
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if on else unreal.CollisionEnabled.NO_COLLISION)


def base(a):
    o, e = a.get_actor_bounds(False)
    return unreal.Vector(o.x, o.y, o.z - e.z)


acts = eas.get_all_level_actors()
src = [a for a in acts if wanted(a)]
print(level, "barrels to swap:", len(src))
if DRY:
    for a in src:
        b = base(a)
        print("  %-40s %8.0f %8.0f %8.0f" % (a.get_actor_label(), b.x, b.y, b.z))
else:
    for a in [a for a in acts if a.actor_has_tag("ExplosiveBarrelPlaced")]:
        eas.destroy_actor(a)
    if UNDO:
        for a in src:
            show(a, True)
    else:
        dressing = [a for a in acts if a.actor_has_tag("TripoDressing") and "Barrel_Explosive" in a.get_actor_label()]
        for a in dressing:
            eas.destroy_actor(a)
        mesh = unreal.load_asset(MESH)
        low = mesh.get_bounding_box().min.z
        spots = []
        for a in src:
            show(a, False)
            spots.append((a.get_actor_label(), base(a)))
        spots += [("Extra_%d" % i, unreal.Vector(*p)) for i, p in enumerate(EXTRA.get(level, []))]
        for i, (label, p) in enumerate(spots):
            # stands on what is really under it
            hit = unreal.SystemLibrary.line_trace_single(world, p + unreal.Vector(0, 0, 60), p - unreal.Vector(0, 0, 200), unreal.TraceTypeQuery.ECC_VISIBILITY,
                                                         False, src, unreal.DrawDebugTrace.NONE, True)
            t = hit.to_tuple() if hit else None
            z = t[5].z if t and t[0] else p.z
            b = eas.spawn_actor_from_class(unreal.AegisExplosiveBarrel, unreal.Vector(p.x, p.y, z - low), unreal.Rotator(0, 0, (i * 67) % 360))
            b.set_actor_label("ExplosiveBarrel_%s" % label)
            b.tags = list(b.tags) + ["ExplosiveBarrelPlaced"]
            b.set_folder_path("Gameplay/ExplosiveBarrels")
            print("  CREATED %-45s z %.0f (was %.0f)" % (label, z, p.z))
        print("CREATED: %d explosive barrels, removed %d dressings" % (len(spots), len(dressing)))
    print("SAVED:", les.save_current_level())
