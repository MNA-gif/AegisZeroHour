import unreal
# GDD §18.5 Explosive red barrels · rule of the game: a RED barrel explodes. Swaps the red barrels of the open chapter level for AAegisExplosiveBarrel.
#  - every visible red barrel (SM_Port_FuelBarrel) and the hidden grey box barrel under it are switched off (kept, tag ExplosiveSwapped)
#  - barrels that a fire burns in are not fuel: they become rusty, so red always means "shoot me"
#  - chapter 2: the coolant drums of the tunnel
#  - EXTRA: more of them in the arenas, against walls and containers (spots picked by line traces around the spawn points)
# Tag "ExplosiveBarrelPlaced"; safe to run again. PIE stopped. BARRELS_DRY = True only lists, UNDO = True brings everything back.

UNDO = globals().get("UNDO", False)
DRY = globals().get("BARRELS_DRY", False)
MESH = "/Game/Aegis/Environment/Port/Tripo/SM_Port_FuelBarrel"
RUSTY = "/Game/Aegis/Environment/Port/Materials/MI_Port_Rust"
GREY = ("Barrel_Explosive", "FuelDrum", "CoolantDrum", "_Barrel_")
NEVER = ("Crate", "Cup_", "FireBarrel")
EXTRA = {
    "L_Ch1_RustyRain": [
        (-2754, -2466, 0), (-3520, -3125, 0), (-4437, -2879, 0), (2202, -1196, 0), (3335, -3938, 0), (4123, -3953, 0), (2990, -1649, 500),
        (8582, -4734, -250), (9372, -4678, -250), (9002, -3410, -250), (8109, -3680, -250), (12095, -1077, 0), (12869, -1456, 0), (11915, -2754, 0), (8530, 2941, 0)],
    "L_Ch2_WhiteSilence": [
        (1922, 1783, -2400), (2497, 1458, -2400), (1284, -1668, -2400), (9957, 581, -2400), (9918, 1247, -2400), (8848, -1419, -2400), (4790, -1455, -2400),
        (4546, 1430, -2400), (17652, 3935, -2400), (17034, 752, -2400), (17886, 2504, -1800), (27610, -3937, -2400), (28373, -3954, -2400), (28224, 3938, -2400)],
}

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
level = world.get_name()
acts = eas.get_all_level_actors()
V = unreal.Vector


def comp(a):
    return a.static_mesh_component if isinstance(a, unreal.StaticMeshActor) else None


def mesh_name(a):
    c = comp(a)
    return c.static_mesh.get_name() if c and c.static_mesh else ""


def switch(a, on):
    """Remembers in tags whether the actor was visible / solid, so UNDO restores exactly that."""
    c = comp(a)
    tags = [str(t) for t in a.tags]
    if on:
        vis, col = "XB_vis" in tags, "XB_col" in tags
        a.tags = [t for t in tags if t not in ("ExplosiveSwapped", "XB_vis", "XB_col")]
        c.set_visibility(vis); c.set_hidden_in_game(not vis); c.set_cast_shadow(vis)
        c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if col else unreal.CollisionEnabled.NO_COLLISION)
    elif "ExplosiveSwapped" not in tags:
        vis = c.is_visible() and not c.get_editor_property("hidden_in_game")
        col = c.get_collision_enabled() != unreal.CollisionEnabled.NO_COLLISION
        a.tags = tags + ["ExplosiveSwapped"] + (["XB_vis"] if vis else []) + (["XB_col"] if col else [])
        c.set_visibility(False); c.set_hidden_in_game(True); c.set_cast_shadow(False)
        c.set_collision_profile_name("NoCollision")


def base(a):
    o, e = a.get_actor_bounds(False)
    return V(o.x, o.y, o.z - e.z)


swapped = [a for a in acts if a.actor_has_tag("ExplosiveSwapped")]
grey = [a for a in acts if mesh_name(a) == "SM_Port_Barrel" and any(g in a.get_actor_label() for g in GREY) and not any(n in a.get_actor_label() for n in NEVER)]
red = [a for a in acts if mesh_name(a) == "SM_Port_FuelBarrel" and (comp(a).is_visible() or a in swapped)]
fires = [a.get_actor_location() for a in acts if a.get_class().get_name() == "AegisFireFX" or a.get_actor_label().startswith("WP_Fire_")]
burning = [a for a in red if "Camp_FireBarrel" in a.get_actor_label() or any((V(f.x, f.y, 0) - V(base(a).x, base(a).y, 0)).length() < 45 and abs(f.z - base(a).z) < 160 for f in fires)]
red = [a for a in red if a not in burning]
spots = []
for a in red + grey:
    p = base(a)
    if not any((p - q).length() < 60 for _, q in spots):
        spots.append((a.get_actor_label(), p))
spots += [("Extra_%02d" % i, V(*p)) for i, p in enumerate(EXTRA.get(level, []))]
print(level, "red", len(red), "grey box", len(grey), "burning (rusty)", len(burning), "-> explosive", len(spots))

if DRY:
    for l, p in spots:
        print("  %-45s %8.0f %8.0f %8.0f" % (l, p.x, p.y, p.z))
else:
    for a in [a for a in acts if a.actor_has_tag("ExplosiveBarrelPlaced")]:
        eas.destroy_actor(a)
    for a in burning:
        switch(a, True) if a in swapped else None
        comp(a).set_editor_property("override_materials", [] if UNDO else [unreal.load_asset(RUSTY)])
    for a in red + grey:
        switch(a, UNDO)
    if not UNDO:
        low = unreal.load_asset(MESH).get_bounding_box().min.z
        for i, (label, p) in enumerate(spots):
            hit = unreal.SystemLibrary.line_trace_single(world, p + V(0, 0, 60), p - V(0, 0, 200), unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
            t = hit.to_tuple() if hit else None
            z = t[5].z if t and t[0] and not t[1] else p.z                      # stands on what is really under it
            b = eas.spawn_actor_from_class(unreal.AegisExplosiveBarrel, V(p.x, p.y, z - low), unreal.Rotator(0, 0, (i * 67) % 360))
            b.set_actor_label("ExplosiveBarrel_%s" % label)
            b.tags = list(b.tags) + ["ExplosiveBarrelPlaced"]
            b.set_folder_path("Gameplay/ExplosiveBarrels")
            if abs(z - p.z) > 3:
                print("  moved to the floor:", label, round(p.z), "->", round(z))
        print("CREATED: %d explosive barrels" % len(spots))
    print("SAVED:", les.save_current_level())
