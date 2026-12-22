# GDD §7.2, §19.8 (Karahan 22.12.2026) · the place Chapter 2 starts in: a snowfield between ice walls, crevasses, spikes, the cargo plane,
# the winch tower over the shaft, a storm-torn camp, mountains on the horizon.
#  - Own models and materials (Tools/Content/Models/Arctic, setup_arctic_kit.py). The first art pass (dress_ch2_exterior.py) needed the
#    Frostscape pack from Fab, which is not in the repo: without it the start was an empty concrete plate. Everything that pointed to the
#    pack gets our material or mesh here, in the whole level.
#  - Actors of this script: tag "Glacier", folder "Glacier/...". Safe to run again. PIE stopped, L_Ch2_WhiteSilence open.
import unreal, random, math

TAG, K = "Glacier", "/Game/Aegis/Environment/Arctic/Glacier/"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert world.get_name() == "L_Ch2_WhiteSilence", world.get_name()
V, R = unreal.Vector, lambda pitch=0.0, yaw=0.0, roll=0.0: unreal.Rotator(roll, pitch, yaw)
rnd = random.Random(2212)
lib = {}


def load(n):
    lib[n] = lib.get(n) or unreal.load_asset(n if n.startswith("/") else K + n)
    assert lib[n], n
    return lib[n]


def put(name, x, y, z, yaw=0.0, s=(1, 1, 1), folder="Ice", solid=True, pitch=0.0, roll=0.0, shadow=True, mat=None):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, V(x, y, z), R(pitch, yaw, roll))
    c = a.static_mesh_component
    c.set_static_mesh(load(name))
    a.set_actor_scale3d(V(*s) if isinstance(s, tuple) else V(s, s, s))
    c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
    c.set_editor_property("can_ever_affect_navigation", solid)
    c.set_cast_shadow(shadow)
    if mat:
        c.set_material(0, load(mat))
    a.tags = [TAG]; a.set_folder_path("Glacier/" + folder); a.set_actor_label("Glacier_%s_%03d" % (name.split("/")[-1].replace("SM_", ""), len(lib) * 0 + rnd.randrange(1000)))
    return a


def light(cls, x, y, z, color, cd, radius, label, rot=None, vol=0.0, **kw):
    a = eas.spawn_actor_from_class(cls, V(x, y, z), rot or R()); c = a.get_component_by_class(unreal.LightComponent)
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); c.set_intensity(cd); c.set_light_color(unreal.LinearColor(*color)); c.set_attenuation_radius(radius)
    c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); c.set_volumetric_scattering_intensity(vol)
    for k, v in kw.items():
        c.set_editor_property(k, v)
    a.tags = [TAG]; a.set_folder_path("Glacier/Lights"); a.set_actor_label("Glacier_" + label)
    return a


def replace_pack():
    """Everything that used the Frostscape pack."""
    gone = mats = tiles = swapped = 0
    ice = ["SM_Ice_Serac_A", "SM_Ice_Serac_B", "SM_Ice_Spikes_C", "SM_Ice_Spikes_A"]
    for a in list(eas.get_all_level_actors()):
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        c, lab, fol = a.static_mesh_component, a.get_actor_label(), str(a.get_folder_path())
        path = c.static_mesh.get_path_name() if c.static_mesh else ""
        if (not path or "Frostscape" in path) and (a.actor_has_tag("Ch2Art") or a.actor_has_tag("ArtPass_Ch2")):
            p, o = a.get_actor_location(), a.get_actor_rotation()
            if p.z < -500 and fol.endswith("Rocks"):                              # rocks in the tunnels: ice blocks
                n = ice[swapped % 4]; put(n, p.x, p.y, p.z + 10, o.yaw, rnd.uniform(0.35, 0.6), "Tunnels", False); swapped += 1
            elif p.z < -500 and "Z6" in lab:                                      # rim of the boss yard: ice walls
                inside = V(30000, 0, 0) - p; yaw = 90 * round(math.degrees(math.atan2(inside.x, -inside.y)) / 90.0) if abs(abs(p.y) - 4100) > 500 or abs(p.x - 30000) > 3900 else (0 if p.y > 0 else 180)
                put("SM_Glacier_Wall_" + "ABC"[swapped % 3], p.x, p.y, -860, yaw, (0.5, 0.16, 0.48), "YardRim", False); swapped += 1
            eas.destroy_actor(a); gone += 1
            continue
        over = list(c.get_editor_property("override_materials"))
        if a.actor_has_tag("Ch2Art") and "Port_Floor" in path:
            c.set_material(0, load("MI_Glacier_Field")); tiles += 1
        elif over and (over[0] is None or "Frostscape" in over[0].get_path_name()):
            up = any(k in lab for k in ("Floor", "Snow", "Drift", "_Rim_"))
            c.set_material(0, load("MI_Glacier_Field" if up else "MI_Glacier_Shaft")); mats += 1
    print("PACK: %d actors removed (%d replaced by ice), %d surfaces and %d ground tiles got our material" % (gone, swapped, mats, tiles))


def hold():
    """The freight in the plane: army grey and orange crates instead of the purple port containers."""
    k = 0
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.StaticMeshActor) and a.get_actor_label().startswith("T1_CargoCrate"):
            a.static_mesh_component.set_material(0, load("MI_Camp_Trim" if k % 3 == 1 else "MI_Camp_Paint")); k += 1
    for x, y, yaw in ((-4050, -640, 100), (-5450, 640, 5)):
        put("SM_Camp_CargoStack", x, y, 0, yaw, 0.7, "Camp")


def ground():
    for a in eas.get_all_level_actors():                                          # the flat plate stays as a safety floor under the snow
        if isinstance(a, unreal.StaticMeshActor) and "SnowField" in a.get_actor_label() and a.actor_has_tag("Ch2"):
            a.static_mesh_component.set_visibility(False); a.static_mesh_component.set_cast_shadow(False)
    put("SM_Glacier_Field", 0, 0, 0, folder="Ground")
    put("SM_Glacier_Mountains", 12000, 0, -300, 0, (1.3, 1.3, 1.25), "Ground", False, shadow=False)
    # What covered the ground round the shaft before lies inside the new field.
    n = 0
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.StaticMeshActor) and a.actor_has_tag("Ch2Art") and "Port_Floor" in (a.static_mesh_component.static_mesh.get_name() if a.static_mesh_component.static_mesh else ""):
            p = a.get_actor_location()
            if p.x < 9000:
                a.static_mesh_component.set_visibility(False); a.static_mesh_component.set_cast_shadow(False); n += 1
    print("GROUND: field, mountains, %d old tiles hidden" % n)


def walls():
    k = 0
    def line(n, x0, y0, dx, dy, yaw, hs, z=40, s=1.0):
        nonlocal k
        for i in range(n):
            h = hs[i % len(hs)]
            if h:
                put("SM_Glacier_Wall_" + "ABC"[(k * 2 + i) % 3], x0 + dx * i + rnd.uniform(-120, 120), y0 + dy * i + rnd.uniform(-120, 120), z + rnd.uniform(-60, 30), yaw + rnd.uniform(-7, 7),
                    (s * rnd.uniform(0.95, 1.12), s * rnd.uniform(0.85, 1.05), s * h), "Walls")
        k += 1
    line(5, -8300, 5750, 2750, 0, 0, (0.95, 1.2, 0.8, 1.05, 0.7)); line(5, -8300, -5750, 2750, 0, 180, (1.15, 0.8, 1.0, 1.25, 0.75))
    line(4, -9750, -4100, 0, 2750, 90, (1.2, 0.9, 0, 1.1)); line(3, 3150, -2800, 0, 2800, -90, (0.62, 0.42, 0.58))
    line(4, -9500, 8300, 4300, 0, 0, (1.0, 1.25, 0.9), 420, 1.6); line(4, -9500, -8300, 4300, 0, 180, (1.2, 0.9, 1.1), 420, 1.6)
    # Shaft: the flat ice gets cracks and ledges (thin, no collision: the grey box walls carry it).
    for x, y, yaw in [(-700, 2010, 0), (900, 2010, 0), (-700, -2010, 180), (900, -2010, 180), (-1815, 1050, 90), (-1815, -1050, 90), (2010, 1100, -90), (2010, -1100, -90)]:
        put("SM_Glacier_Wall_" + rnd.choice("AB"), x, y, -2440 if x < 2000 else -1380, yaw, (0.62, 0.13, 1.08 if x < 2000 else 0.6), "Shaft", False)


def ice():
    def ring(n, names, x0, x1, y0, y1, s0, s1, tilt=8):
        for i in range(n):
            put(rnd.choice(names), rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(-50, 5), rnd.uniform(0, 360), rnd.uniform(s0, s1), "Spikes", True, rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt))
    SP, SE = ["SM_Ice_Spikes_A", "SM_Ice_Spikes_B", "SM_Ice_Spikes_C"], ["SM_Ice_Serac_A", "SM_Ice_Serac_B", "SM_Ice_Serac_C"]
    for y0, y1 in ((4300, 4950), (-4950, -4300)):
        ring(9, SP, -8800, -3300, y0, y1, 0.7, 1.35); ring(7, SE, -8900, -3300, y0, y1, 0.8, 1.6)
    ring(6, SP + SE, -9000, -8500, -4200, 4200, 0.8, 1.5)
    # The gate: two groups that frame the way from the ramp to the shaft.
    for x, y, n, s, yaw in ((-2750, 1500, "SM_Ice_Spikes_B", 1.05, 20), (-2450, 1750, "SM_Ice_Serac_A", 1.1, 80), (-2150, 1450, "SM_Ice_Spikes_C", 1.1, 0), (-2900, 1880, "SM_Ice_Serac_C", 0.8, 200), (-2050, 1850, "SM_Ice_Spikes_A", 1.0, 140),
                            (-2700, -1560, "SM_Ice_Serac_B", 1.4, 40), (-2350, -1700, "SM_Ice_Spikes_B", 0.95, 200), (-2100, -1420, "SM_Ice_Spikes_C", 1.2, 100), (-2850, -1880, "SM_Ice_Spikes_A", 1.2, 10), (-1980, -1830, "SM_Ice_Serac_A", 0.9, 0)):
        put(n, x, y, -15, yaw, s, "Gate")
    for x, y, n, s, yaw in ((-7000, -3000, "SM_Ice_Serac_C", 1.3, 0), (-6300, 2150, "SM_Ice_Spikes_B", 1.2, 40), (-7900, 1500, "SM_Ice_Serac_A", 1.5, 90), (-4900, -3900, "SM_Ice_Spikes_A", 1.4, 10), (-8300, -900, "SM_Ice_Spikes_B", 1.1, 70), (-3500, 3500, "SM_Ice_Serac_B", 1.7, 160)):
        put(n, x, y, -20, yaw, s, "Field")
    for x, y, n, s, yaw in ((-6800, 1450, "B", 1.1, 10), (-5200, 1330, "A", 1.2, 0), (-4100, 1400, "B", 0.8, 5), (-3400, -1250, "A", 1.0, 0), (-4700, -1380, "B", 1.2, 0), (-6500, -1420, "A", 1.6, 8), (-2500, 1050, "A", 0.55, 60), (-2400, -1000, "A", 0.6, 120), (-7600, 0, "B", 1.3, 90)):
        put("SM_Snow_Drift_" + n, x, y, -4, yaw, (s, s, s * 1.15), "Drifts")


def camp():
    put("SM_Camp_CargoPlane", 0, 0, 0, folder="Camp"); put("SM_Camp_WinchTower", 0, 0, 0, folder="Camp")
    for n, x, y, z, yaw, pitch, roll in (("Tent", -5450, 2500, 8, 12, 0, 0), ("TentTorn", -4450, 2850, 6, -24, 0, 2), ("Tent", -6250, 3000, -30, 70, 2, 0), ("RadioMast", -7050, 3650, 10, 30, 0, 1.5), ("WeatherStation", -4950, 3420, 8, 10, 0, 0), ("Sled", -4000, 2250, 14, 200, 2, 0),
                                          ("CargoStack", -5000, 1900, 4, 30, 0, 0), ("CargoStack", -3750, -1750, 2, 160, 0, 0), ("Carrier", -4650, -2650, -26, 38, -5, 6), ("Sled", -5300, -2300, 12, 120, 0, 3), ("CargoStack", -2700, 980, -4, 75, 0, 0)):
        put("SM_Camp_" + n, x, y, z, yaw, folder="Camp", pitch=pitch, roll=roll)
    for i, (x, y) in enumerate([(-3050, 1150), (-3500, 1650), (-4000, 1900), (-4600, 2150), (-3100, -1150), (-3550, -1650), (-4000, -2050)]):
        put("SM_Camp_GuidePole", x, y, 0, rnd.uniform(-30, 30), 1.0, "Camp", False, rnd.uniform(-6, 6), rnd.uniform(-6, 6))
        light(unreal.PointLight, x + 6, y, 252, (1.0, 0.22, 0.05), 2.2, 420, "Pole_%d" % i, vol=0.6, cast_shadows=False, specular_scale=0.2)
    A = (1.0, 0.45, 0.14)
    light(unreal.PointLight, -5500, 2500, 150, A, 22, 900, "TentLamp", vol=1.2, source_radius=8.0); light(unreal.PointLight, -4330, 2790, 120, (0.35, 0.7, 1.0), 4, 420, "TentScreen", vol=0.3, cast_shadows=False)
    for s in (-1, 1):                                                             # one headlight still burns, the other flickers out
        yaw = math.radians(38); hx, hy = -4650 + 384 * math.cos(yaw) - 74 * s * math.sin(yaw), -2650 + 384 * math.sin(yaw) + 74 * s * math.cos(yaw)
        light(unreal.SpotLight, hx, hy, 165, (0.80, 0.90, 1.0), 900 if s > 0 else 160, 3600, "Headlight_%d" % s, R(-2, 38), 2.2 if s > 0 else 0.8, outer_cone_angle=24.0, inner_cone_angle=9.0)
    for y in (-397, 397):                                                         # work lights of the winch look down on the platform
        light(unreal.SpotLight, -1420, y, 1210, (1.0, 0.70, 0.42), 240, 3600, "WinchLight_%d" % y, R(-83, 0), 1.4, outer_cone_angle=26.0, inner_cone_angle=12.0, cast_shadows=y > 0)
    for s in (-1, 1):                                                             # ramp light under the tail
        light(unreal.SpotLight, -3080, s * 700, 486, (0.85, 0.93, 1.0), 420, 2400, "RampLight_%d" % s, R(-48, -s * 14), 1.0, outer_cone_angle=52.0, inner_cone_angle=22.0, cast_shadows=False)
    # Blue that seems to come out of the crevasses.
    for i, (x, y) in enumerate([(-7300, 2300), (-5100, 3000), (-6900, -3700), (-4000, -2700), (-8200, -2100)]):
        light(unreal.PointLight, x, y, -120, (0.10, 0.45, 1.0), 9, 520, "Crevasse_%d" % i, vol=0.8, cast_shadows=False, specular_scale=0.0)


def mood():
    """Moonlight that comes over the ice walls (the old one stood so low that everything lay in their shadow) and a blue sky fill."""
    for a in eas.get_all_level_actors():
        n = a.get_actor_label()
        if n == "W0_ArcticSun":
            a.set_actor_rotation(R(-46, 148), False); c = a.get_component_by_class(unreal.DirectionalLightComponent)
            c.set_intensity(2.6); c.set_light_color(unreal.LinearColor(0.60, 0.78, 1.0)); c.set_volumetric_scattering_intensity(0.7)
        elif n == "W0_SkyLight":
            c = a.get_component_by_class(unreal.SkyLightComponent); c.set_intensity(1.1); c.set_light_color(unreal.LinearColor(0.72, 0.86, 1.0)); c.recapture_sky()
        elif n == "Art2_Wayfinding_BeaconLight_T1rampdoor":                        # 900 cd of amber blinded the whole ramp
            c = a.get_component_by_class(unreal.LightComponent); c.set_intensity(70.0); c.set_volumetric_scattering_intensity(0.6)
        elif n == "T1_RampDoor_Daylight":
            c = a.get_component_by_class(unreal.LightComponent); c.set_intensity(35.0); c.set_light_color(unreal.LinearColor(0.70, 0.85, 1.0))


def air():
    a = eas.spawn_actor_from_class(unreal.AegisAirActor, V(-6000, 0, 400)); a.air.set_editor_property("tuning", unreal.load_asset("/Game/Aegis/Data/DA_Air_Ch2"))
    a.tags = [TAG]; a.set_folder_path("Glacier"); a.set_actor_label("Glacier_Air")


def run():
    old = [a for a in eas.get_all_level_actors() if a.actor_has_tag(TAG) and str(a.get_folder_path()) not in ("Glacier/Tunnels", "Glacier/YardRim")]
    for a in old:
        eas.destroy_actor(a)
    replace_pack(); hold(); ground(); walls(); ice(); camp(); mood(); air()
    print("GLACIER: %d actors (replaced %d)" % (sum(1 for a in eas.get_all_level_actors() if a.actor_has_tag(TAG)), len(old)), "saved", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())


run()
