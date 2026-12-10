# GDD §7.1 Chapter 1 "Rusty Rain" · Builds /Game/Aegis/Levels/Test/L_Test_Port: a night container yard
# from the port kit (Tools/Env/build_port_kit.py), neon lights, fog, rain + lightning (AAegisWeatherController).
# Re-runnable: deletes only actors tagged "PortTest" in L_Test_Port, then rebuilds them. Grid: 50 cm.
import unreal

LEVEL = "/Game/Aegis/Levels/Test/L_Test_Port"
MESH = "/Game/Aegis/Environment/Port/Meshes/SM_Port_"
MAT = "/Game/Aegis/Environment/Port/Materials/MI_Port_"
TAG = "PortTest"

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
    les.load_level(LEVEL)
else:
    les.new_level(LEVEL)
    print("CREATED:", LEVEL)

for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)

count = {"mesh": 0, "light": 0}


def tagged(a, label, folder):
    a.tags = [TAG]
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def mesh(name, x, y, z=0.0, yaw=0.0, mat=None, label=None, folder="Port"):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(MESH + name))
    if mat:
        c.set_material(0, unreal.load_asset(MAT + mat))
    count["mesh"] += 1
    return tagged(a, label or "Port_%s_%02d" % (name, count["mesh"]), folder)


def light(cls, x, y, z, color, intensity, radius=0.0, pitch=0.0, yaw=0.0, label="Light"):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(0, pitch, yaw))
    lc = a.get_component_by_class(unreal.LightComponent)
    lc.set_light_color(unreal.LinearColor(*color, 1.0))
    lc.set_intensity(intensity)
    if radius and hasattr(lc, "set_attenuation_radius"):
        lc.set_attenuation_radius(radius)
    count["light"] += 1
    return tagged(a, label, "Lights")


# Floor: 12 x 12 asphalt tiles (4800 cm square), top at z = 0.
for ix in range(12):
    for iy in range(12):
        mesh("Floor_400", -2200 + ix * 400, -2200 + iy * 400, 0, 0, "Asphalt", "Port_Floor_%02d_%02d" % (ix, iy), "Port/Floor")

# Pier along +X edge (deck top at z = 0).
for iy in range(12):
    mesh("Pier_400", 2600, -2200 + iy * 400, 0, 0, None, "Port_Pier_%02d" % iy, "Port/Pier")

# Perimeter walls (west, north, south).
for i in range(12):
    mesh("Wall_400", -2450, -2200 + i * 400, 0, 90, "Concrete", "Port_Wall_W_%02d" % i, "Port/Walls")
    mesh("Wall_400", -2200 + i * 400, 2450, 0, 0, "Concrete", "Port_Wall_N_%02d" % i, "Port/Walls")
    mesh("Wall_400", -2200 + i * 400, -2450, 0, 0, "Concrete", "Port_Wall_S_%02d" % i, "Port/Walls")

# Container stacks (heights 250 cm; corridors between rows >= 350 cm).
colors = ["Container_Red", "Container_Blue", "Container_Orange", "Container_Green"]
stacks = [  # (mesh, x, y, levels, first colour)
    ("Container40", -1500, -1650, 3, 0), ("Container40", 0, -1650, 2, 1), ("Container20", 1350, -1650, 1, 2),
    ("Container40", -1500, -1250, 2, 2), ("Container20", -150, -1250, 3, 3),
    ("Container40", -1500, 1250, 2, 1), ("Container40", 0, 1250, 3, 0), ("Container20", 1350, 1250, 2, 3),
    ("Container40", -1500, 1650, 3, 3), ("Container40", 0, 1650, 2, 2),
    ("Container20", -1700, 0, 1, 0), ("Container20", -1700, 350, 2, 1),
]
for (name, x, y, levels, c0) in stacks:
    for lvl in range(levels):
        mesh(name, x, y, lvl * 250, 0, colors[(c0 + lvl) % 4], None, "Port/Containers")

# Fuel tanker in the open yard and barrels around it.
mesh("FuelTanker", 700, 0, 0, 90, None, "Port_FuelTanker", "Port/Props")
for i, (bx, by) in enumerate([(200, -450), (250, -350), (150, -350), (1300, 500), (1350, 600), (-600, 700)]):
    mesh("Barrel", bx, by, 0, i * 30, None, "Port_Barrel_%02d" % i, "Port/Props")

# Catwalk on top of the 2-high stack at y = 1250 (z = 500), leading to the 3-high stack.
for i in range(3):
    mesh("Walkway_400", -1900 + i * 400, 1000, 500, 0, None, "Port_Walkway_%02d" % i, "Port/Walkway")

# --- Light: dark moonlit night, neon accents, sodium lamps ---------------------------------------
moon = light(unreal.DirectionalLight, 0, 0, 2000, (0.45, 0.55, 1.0), 0.35, 0, -35, 140, "Moon")
mc = moon.get_component_by_class(unreal.DirectionalLightComponent)
mc.set_editor_property("atmosphere_sun_light", True)
mc.set_editor_property("forward_shading_priority", 1)  # wins over the weather flash light (priority 0)

sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 1500))
slc = sky.get_component_by_class(unreal.SkyLightComponent)
slc.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
slc.set_editor_property("cubemap", unreal.load_asset("/Game/Aegis/Environment/Port/Textures/T_HDRI_MoonlessGolf"))
slc.set_editor_property("intensity", 0.4)
slc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
tagged(sky, "SkyLight_HDRI", "Lights")

fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
fc.set_editor_property("fog_density", 0.035)
fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.02, 0.03, 0.05, 1))
fc.set_editor_property("enable_volumetric_fog", True)
tagged(fog, "HeightFog", "Lights")

ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
ppv.set_editor_property("unbound", True)
s = ppv.get_editor_property("settings")
s.set_editor_property("override_auto_exposure_method", True)
s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
s.set_editor_property("override_auto_exposure_bias", True)
s.set_editor_property("auto_exposure_bias", 10.0)  # manual exposure: higher = brighter (3 was black)
s.set_editor_property("override_bloom_intensity", True)
s.set_editor_property("bloom_intensity", 1.2)
ppv.set_editor_property("settings", s)
tagged(ppv, "PostProcess_Night", "Lights")

RED, BLUE, ORANGE, SODIUM = (1.0, 0.08, 0.12), (0.15, 0.35, 1.0), (1.0, 0.35, 0.05), (1.0, 0.55, 0.2)
P = unreal.PointLight
light(P, -1500, -1450, 400, RED, 60, 1100, label="Neon_Red_Corridor_S")
light(P, 0, 1450, 400, BLUE, 60, 1100, label="Neon_Blue_Corridor_N")
light(P, 1350, -1450, 300, ORANGE, 50, 900, label="Neon_Orange_S")
light(P, -1500, 1450, 650, RED, 40, 900, label="Neon_Red_Catwalk")
light(P, 2300, 0, 600, SODIUM, 120, 1800, label="Sodium_Pier")
light(P, 400, -600, 700, SODIUM, 100, 1600, label="Sodium_Yard")
light(P, -2000, 0, 500, (1.0, 0.9, 0.75), 80, 1200, label="Landmark_Start")  # level-blockout R7: warm start landmark

# --- Gameplay ------------------------------------------------------------------------------------
ps = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-2000, -300, 100), unreal.Rotator(0, 0, 15))
tagged(ps, "PlayerStart", "Gameplay")
wc = eas.spawn_actor_from_class(unreal.AegisWeatherController, unreal.Vector(0, 0, 0))
tagged(wc, "WeatherController", "Gameplay")

les.save_current_level()
print("BUILT:", LEVEL, count)
