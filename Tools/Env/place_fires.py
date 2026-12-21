import unreal
# GDD §11 Visual direction (§7.1 burning port) · puts real fires (AAegisFireFX, Tools/Content/setup_fire_fx.py) where
# the chapter levels only had a "fire" point light (Not in GDD, Karahan 21.12.2026: the bare lights were far too bright
# and showed no flame). For every light whose label has one of FIRE_LIGHTS in it:
#  - the light is switched off (kept in the level, hidden, affects nothing), the fire carries its own flickering light;
#  - an AAegisFireFX is placed on the surface under it (barrel top / water), labelled "<light label>_FX", same tags.
# Run with the chapter level open in the editor (PIE stopped). Safe to run again: an existing *_FX actor is updated.

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
FIRE_LIGHTS = {
    # label part: (data asset, scale, radius cm, height above the surface, what it burns on)
    "Camp_Fire": ("/Game/Aegis/Data/Environment/DA_Fire_Barrel", 0.8, 0.0, -6.0, "barrel"),
    "WP_FireLight_": ("/Game/Aegis/Data/Environment/DA_Fire_Barrel", 0.8, 0.0, -6.0, "barrel"),
    "FireOnWater_": ("/Game/Aegis/Data/Environment/DA_Fire_Fuel", 1.0, 260.0, 4.0, "sea"),
}
# Lights the dressing scripts already replaced with another light at the same spot (one fire per spot).
SKIP = ("B1_Yard_Camp_Fire",)


def barrel_top(actors, loc):
    """Top of the fire barrel under the light (the trace would hit a container standing against it)."""
    best = None
    for a in actors:
        if "FireBarrel" in a.get_actor_label() and isinstance(a, unreal.StaticMeshActor):
            o, e = a.get_actor_bounds(False)
            if abs(o.x - loc.x) < 80 and abs(o.y - loc.y) < 80:
                best = max(best or -1e9, o.z + e.z)
    return best


def sea_level(actors):
    """The sea is a big plane without collision (WP_Sea_*): its height, not the sea bed under it."""
    zs = [a.get_actor_location().z for a in actors if a.get_actor_label().startswith("WP_Sea_")]
    return max(zs) if zs else None


def surface_below(world, loc, ignore):
    start = unreal.Vector(loc.x, loc.y, loc.z + 50.0)
    end = unreal.Vector(loc.x, loc.y, loc.z - 2000.0)
    hit = unreal.SystemLibrary.line_trace_single(world, start, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignore,
                                                 unreal.DrawDebugTrace.NONE, True)
    if hit:
        t = hit.to_tuple()
        if t[0]:
            return t[5], t[9].get_actor_label() if t[9] else "?"
    return None, None


def old_flames(actors):
    """The first Niagara flames on the WP fire barrels: replaced by the fires of this script."""
    for a in actors:
        if a.get_actor_label().startswith("WP_Fire_") and isinstance(a, unreal.NiagaraActor):
            a.niagara_component.set_auto_activate(False)
            a.niagara_component.set_visibility(False)
            a.set_actor_hidden_in_game(True)
            print("MODIFIED:", a.get_actor_label(), "off")


def beacons(actors):
    """The wayfinding lamps had 9000 cd next to 30..165 cd lamps: they burnt out walls and the player's weapon to white."""
    for a in actors:
        if a.get_actor_label().startswith("WP_BeaconLight_") and isinstance(a, unreal.PointLight):
            c = a.point_light_component
            c.set_intensity(110.0)
            c.set_volumetric_scattering_intensity(0.8)
            c.set_source_radius(12.0)
            print("MODIFIED:", a.get_actor_label(), "110 cd")


def run():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world:
        print("no editor world (stop PIE first)")
        return
    actors = EAS.get_all_level_actors()
    old_flames(actors)
    beacons(actors)
    by_label = {a.get_actor_label(): a for a in actors}
    lights = [a for a in actors if isinstance(a, unreal.Light) and any(k in a.get_actor_label() for k in FIRE_LIGHTS)]
    print("map:", world.get_name(), "fire lights:", len(lights))
    for light in lights:
        label = light.get_actor_label()
        key = next(k for k in FIRE_LIGHTS if k in label)
        da_path, scale, radius, lift, on = FIRE_LIGHTS[key]
        if label in SKIP:
            old = by_label.get(label + "_FX")
            if old:
                EAS.destroy_actor(old)
                print("DELETED:", label + "_FX (duplicate spot)")
            print("  skipped", label, "(replaced by a dressing light)")
            continue
        da = unreal.load_asset(da_path)
        loc = light.get_actor_location()
        fx_actors = [a for a in actors if isinstance(a, unreal.AegisFireFX)]
        if on == "barrel":
            z = barrel_top(actors, loc)
            surf, what = (unreal.Vector(loc.x, loc.y, z), "barrel") if z is not None else (None, None)
        elif on == "sea":
            z = sea_level(actors)
            surf, what = (unreal.Vector(loc.x, loc.y, z), "sea") if z is not None else (None, None)
        else:
            surf, what = surface_below(world, loc, [light] + fx_actors)
        if surf is None:
            print("  no surface under", label, "- skipped")
            continue
        at = unreal.Vector(loc.x, loc.y, surf.z + lift)
        fx = by_label.get(label + "_FX")
        if not fx:
            fx = EAS.spawn_actor_from_class(unreal.AegisFireFX, at)
            fx.set_actor_label(label + "_FX")
            print("CREATED:", label + "_FX")
        fx.set_actor_location(at, False, False)
        fx.set_editor_property("data", da)
        fx.set_editor_property("scale", scale)
        fx.set_editor_property("radius", radius)
        fx.tags = list(light.tags)
        fx.set_folder_path(light.get_folder_path())
        lc = light.get_component_by_class(unreal.LightComponent)
        lc.set_visibility(False)
        lc.set_editor_property("affects_world", False)
        print("  %s on %s at z %.0f (light was %.0f %s)" % (label, what, at.z, lc.intensity, lc.get_editor_property("intensity_units")))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("saved", world.get_name())


run()
