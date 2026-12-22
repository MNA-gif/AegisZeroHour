# GDD §19.6 No light hangs in the air (Karahan 22.12.2026). Run on an open chapter level, PIE stopped; can be run again.
#  1. The amber way beacons (WP_Beacon_*) were bare glowing balls: each one now sits on the nearest wall, on a bracket, or on
#     top of a steel pole at the side of the way.
#  2. A light without a lamp next to it is only a fill: no glow in the fog, no bright spot mirrored in the wet ground.
import math
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
WORLD = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
V, M = unreal.Vector, unreal.MathLibrary
TAG = "BeaconMount"
LAMP_WORDS = ("light", "lamp", "lantern", "bulb", "fire", "barrel", "monitor", "screen", "neon", "sign", "terminal", "tv", "helicopter")
LAMP_NEAR = 260.0          # cm from the light to the middle of its lamp
BEACON_CD = 60.0           # was 110


def trace(a, b, skip):
    h = unreal.SystemLibrary.line_trace_single(WORLD, a, b, unreal.TraceTypeQuery.ECC_VISIBILITY, False, skip, unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None
    t = h.to_tuple()
    return t[5], t[7]      # point, normal


def part(label, mesh, loc, rot, size, mat):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/" + mesh))
    c.set_world_scale3d(V(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
    c.set_material(0, mat)
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("can_ever_affect_navigation", False)
    a.set_actor_label(label)
    a.set_folder_path("WorldPass/Beacons")
    a.set_editor_property("tags", [unreal.Name(TAG)])


def home(a):
    """The place the level design gave the beacon, kept in a tag so that a second run starts from it."""
    for t in a.get_editor_property("tags"):
        t = str(t)
        if t.startswith("Home:"):
            return V(*[float(q) for q in t[5:].split(",")])
    p = a.get_actor_location()
    a.set_editor_property("tags", list(a.get_editor_property("tags")) + [unreal.Name("Home:%.0f,%.0f,%.0f" % (p.x, p.y, p.z))])
    return p


def beacons(actors, steel):
    by = {a.get_actor_label(): a for a in actors}
    for a in [a for a in actors if a.actor_has_tag(TAG)]:
        EAS.destroy_actor(a)
    for label in sorted(by):
        if not label.startswith("WP_Beacon_"):
            continue
        a, light = by[label], by.get(label.replace("WP_Beacon_", "WP_BeaconLight_"))
        p, name = home(a), label[10:]
        g = trace(p, p - V(0, 0, 2500), [a])
        ground = g[0].z if g else p.z - 430
        best = None
        for z in (p.z, ground + 330, ground + 220):
            for q in range(24):
                d = V(math.cos(q * math.pi / 12), math.sin(q * math.pi / 12), 0)
                s = V(p.x, p.y, z)
                h = trace(s, s + d * 700, [a])
                if h and abs(h[1].z) < 0.2 and h[1].x * d.x + h[1].y * d.y < -0.9:
                    dist = (h[0] - s).length()
                    if best is None or dist < best[0] - 20:
                        best = (dist, h[0], h[1])
            if best:
                break
        if best:
            n = best[1], V(best[2].x, best[2].y, 0)
            at = n[0] + n[1] * 24.0
            yaw = M.make_rot_from_x(n[1])
            part("WP_BeaconPlate_" + name, "Cube", n[0] + n[1] * 2.0, yaw, (5, 24, 30), steel)
            part("WP_BeaconArm_" + name, "Cube", n[0] + n[1] * 13.0 - V(0, 0, 10), yaw, (26, 7, 5), steel)
            how = "wall %.0f cm away" % best[0]
        else:
            # No wall: a pole at the side of the way, 2.6 m off the middle, where the ground is level.
            at = None
            for q in (6, 18, 0, 12, 3, 9, 15, 21):
                d = V(math.cos(q * math.pi / 12), math.sin(q * math.pi / 12), 0)
                h = trace(V(p.x, p.y, ground + 200) + d * 260, V(p.x, p.y, ground - 200) + d * 260, [a])
                if h and abs(h[0].z - ground) < 30:
                    at = V(h[0].x, h[0].y, ground + 300)
                    break
            at = at or V(p.x, p.y, ground + 300)
            part("WP_BeaconFoot_" + name, "Cube", V(at.x, at.y, ground + 4), unreal.Rotator(0, 0, 0), (46, 46, 8), steel)
            part("WP_BeaconPole_" + name, "Cylinder", V(at.x, at.y, ground + 143), unreal.Rotator(0, 0, 0), (9, 9, 286), steel)
            how = "pole"
        part("WP_BeaconCollar_" + name, "Cylinder", at - V(0, 0, 9), unreal.Rotator(0, 0, 0), (22, 22, 10), steel)
        a.set_actor_location(at, False, False)
        a.set_actor_scale3d(V(0.17, 0.17, 0.22))
        if light:
            light.set_actor_location(at + V(0, 0, 6), False, False)
            c = light.point_light_component
            c.set_intensity(BEACON_CD)
            c.set_volumetric_scattering_intensity(0.35)
            c.set_source_radius(6.0)
        print("BEACON %-14s %s" % (name, how))


def fills(actors):
    lamps = []
    for a in actors:
        for c in a.get_components_by_class(unreal.MeshComponent):
            words = a.get_actor_label().lower() + " "
            if isinstance(c, unreal.StaticMeshComponent) and c.static_mesh:
                words += c.static_mesh.get_name().lower()
                m = c.get_material(0)
                words += " " + (m.get_name().lower() if m else "")
            if c.is_visible() and any(k in words for k in LAMP_WORDS):
                lamps.append(unreal.SystemLibrary.get_component_bounds(c)[0])
    n = 0
    for a in actors:
        if not isinstance(a, unreal.Light) or isinstance(a, unreal.DirectionalLight) or "Fire" in a.get_actor_label() or "Flash" in a.get_actor_label():
            continue
        p = a.get_actor_location()
        if any((p - q).length() < LAMP_NEAR for q in lamps):
            continue
        c = a.light_component
        if c.volumetric_scattering_intensity > 0 or c.specular_scale > 0:
            c.set_volumetric_scattering_intensity(0.0)
            c.set_specular_scale(0.0)
            n += 1
    print("FILLS: %d lights without a lamp no longer show" % n)


def run():
    actors = EAS.get_all_level_actors()
    steel = unreal.load_asset(STEEL)
    beacons(actors, steel)
    fills(EAS.get_all_level_actors())
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()


STEEL = "/Game/Aegis/Environment/Buildings/Materials/MI_Bld_Steel"
if not unreal.EditorAssetLibrary.does_asset_exist(STEEL):
    print("STOP, steel is one of:", [str(d.package_name) for d in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path("/Game/Aegis/Environment", True)
                                     if "steel" in str(d.asset_name).lower() or "metal" in str(d.asset_name).lower()][:20])
else:
    run()
