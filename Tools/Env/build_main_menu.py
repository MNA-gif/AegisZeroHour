"""GDD §12 Menus - builds /Game/Aegis/Levels/L_MainMenu (re-runnable).

The main menu backdrop: the Valkyrie MK-IX suit (AAegisMenuShowcase, plays DA_MenuShow) standing on wet asphalt
in the Chapter 1 port at night, container stacks behind, rain, fog, ice-blue key light and red/orange neon rim light
(ART_DIRECTION §2 Aegis palette, §4 Ch1 palette). Three cameras: MenuCam_Title, MenuCam_Main, MenuCam_Deploy.

Run in the editor (execute_python_code / Tools > Execute Python Script). Only actors tagged "Menu" are replaced.
"""
import unreal

LEVEL = "/Game/Aegis/Levels/L_MainMenu"
TAG = "Menu"

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def log(*a):
    print("[MainMenu]", *a)


# ---------------------------------------------------------------------------------------------------------------------
# Level
# ---------------------------------------------------------------------------------------------------------------------
if unreal.EditorAssetLibrary.does_asset_exist(LEVEL) or unreal.load_asset(LEVEL):
    les.load_level(LEVEL)
    log("LOADED:", LEVEL)
else:
    les.new_level(LEVEL)
    log("CREATED:", LEVEL)

world = unreal.EditorLevelLibrary.get_editor_world() if hasattr(unreal, "EditorLevelLibrary") else None
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

for a in eas.get_all_level_actors():
    if a.actor_has_tag(TAG):
        eas.destroy_actor(a)

# Game mode override: the menu game mode (no gameplay pawn, menu controller).
ws = world.get_world_settings()
ws.set_editor_property("default_game_mode", unreal.AegisMenuGameMode)
log("MODIFIED: world settings game mode -> AegisMenuGameMode")


def spawn(cls, loc, rot=(0, 0, 0), label=None, scale=None):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot))
    a.tags = [TAG]
    if label:
        a.set_actor_label(label)
    if scale is not None:
        a.set_actor_scale3d(unreal.Vector(*scale) if isinstance(scale, (tuple, list)) else unreal.Vector(scale, scale, scale))
    a.set_folder_path("Menu")
    return a


def mesh(path, loc, rot=(0, 0, 0), scale=1.0, mat=None, label=None):
    sm = unreal.load_asset(path)
    a = spawn(unreal.StaticMeshActor, loc, rot, label, scale)
    c = a.static_mesh_component
    c.set_static_mesh(sm)
    if mat:
        m = unreal.load_asset(mat)
        for i in range(c.get_num_materials()):
            c.set_material(i, m)
    return a


# Rotator(roll, pitch, yaw) in Python.
def R(pitch=0.0, yaw=0.0, roll=0.0):
    return (roll, pitch, yaw)


# ---------------------------------------------------------------------------------------------------------------------
# Set: wet asphalt, containers, pillars, barrels
# ---------------------------------------------------------------------------------------------------------------------
P = "/Game/Aegis/Environment/Port/Meshes/"
M = "/Game/Aegis/Environment/Port/Materials/"
mesh(P + "SM_Port_Floor_2000", (-1000, -1000, -10), mat=M + "MI_Port_Asphalt", label="Menu_Floor")
mesh(P + "SM_Port_Floor_2000", (-3000, -1000, -10), mat=M + "MI_Port_Asphalt", label="Menu_Floor2")

# Container walls behind the suit (the suit faces +X towards the cameras, so "behind" is -X).
stacks = [
    # (x, y, z, yaw, material)
    (-900, -900, 0, 0, "MI_Port_Container_Red"),
    (-900, -900, 260, 0, "MI_Port_Container_Orange"),
    (-950, 380, 0, 0, "MI_Port_Container_Blue"),
    (-950, 380, 260, 0, "MI_Port_Container_Red"),
    (-950, 380, 520, 0, "MI_Port_Container_Green"),
    (-1500, -200, 0, 0, "MI_Port_Container_Orange"),
    (-1500, -200, 260, 0, "MI_Port_Container_Blue"),
    (-1500, -200, 520, 0, "MI_Port_Container_Red"),
    (-1500, -200, 780, 0, "MI_Port_Container_Orange"),
    (-300, -1300, 0, 90, "MI_Port_Container_Green"),
    (-300, -1300, 260, 90, "MI_Port_Container_Red"),
    (-250, 1250, 0, 90, "MI_Port_Container_Orange"),
]
for i, (x, y, z, yaw, mat) in enumerate(stacks):
    mesh(P + "SM_Port_Container40", (x, y, z), R(yaw=yaw), mat=M + mat, label="Menu_Container_%02d" % i)

mesh(P + "SM_Port_Pillar_600", (-600, 900, 0), mat=M + "MI_Port_Rust", label="Menu_Pillar_A")
mesh(P + "SM_Port_Pillar_600", (-650, -650, 0), mat=M + "MI_Port_Rust", label="Menu_Pillar_B")
for i, (x, y) in enumerate([(-260, -420), (-300, -480), (-210, 520)]):
    mesh(P + "SM_Port_Barrel", (x, y, 0), R(yaw=37 * i), label="Menu_Barrel_%d" % i)

# ---------------------------------------------------------------------------------------------------------------------
# The suit
# ---------------------------------------------------------------------------------------------------------------------
suit = spawn(unreal.AegisMenuShowcase, (0, 0, 0), R(yaw=0), "Menu_Valkyrie", 1.9)
suit.mesh.set_skeletal_mesh_asset(unreal.load_asset("/Game/Aegis/Characters/Player/Valkyrie/SK_Kaelen_Valkyrie"))
suit.set_editor_property("data", unreal.load_asset("/Game/Aegis/Data/DA_MenuShow"))   # Tools/Content/setup_menu_show.py
suit.mesh.set_editor_property("cast_shadow", True)
suit.show_execution(-1)
log("CREATED: Menu_Valkyrie")

# ---------------------------------------------------------------------------------------------------------------------
# Light: night, fog, ice-blue key, red/orange neon rim, sodium spill, visor glow
# ---------------------------------------------------------------------------------------------------------------------
sky = spawn(unreal.SkyLight, (0, 0, 600), label="Menu_SkyLight")
sky.light_component.set_editor_property("intensity", 0.35)
sky.light_component.set_editor_property("light_color", unreal.Color(r=70, g=90, b=120, a=255))

moon = spawn(unreal.DirectionalLight, (0, 0, 800), R(pitch=-38, yaw=150), "Menu_Moon")
moon.light_component.set_editor_property("intensity", 0.6)
moon.light_component.set_editor_property("light_color", unreal.Color(r=110, g=140, b=200, a=255))
moon.light_component.set_editor_property("forward_shading_priority", 1)

fog = spawn(unreal.ExponentialHeightFog, (0, 0, 0), label="Menu_Fog")
fc = fog.component
fc.set_editor_property("fog_density", 0.012)
fc.set_editor_property("fog_height_falloff", 0.35)
fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.004, 0.006, 0.010, 1))
fc.set_editor_property("enable_volumetric_fog", True)
fc.set_editor_property("volumetric_fog_extinction_scale", 1.0)


def spot(label, loc, rot, color, intensity, outer=40.0, inner=18.0, radius=3000.0, volumetric=1.2):
    s = spawn(unreal.SpotLight, loc, rot, label)
    c = s.spot_light_component
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_editor_property("intensity", intensity)
    c.set_editor_property("light_color", color)
    c.set_editor_property("outer_cone_angle", outer)
    c.set_editor_property("inner_cone_angle", inner)
    c.set_editor_property("attenuation_radius", radius)
    c.set_editor_property("volumetric_scattering_intensity", volumetric)
    return s


def point(label, loc, color, intensity, radius=600.0, shadows=False):
    p = spawn(unreal.PointLight, loc, label=label)
    c = p.point_light_component
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_editor_property("intensity", intensity)
    c.set_editor_property("light_color", color)
    c.set_editor_property("attenuation_radius", radius)
    c.set_editor_property("cast_shadows", shadows)
    return p


ICE = unreal.Color(r=92, g=200, b=255, a=255)        # #5CC8FF
NEON = unreal.Color(r=255, g=70, b=35, a=255)        # Ch1 crane neon red/orange
SODIUM = unreal.Color(r=255, g=150, b=60, a=255)

# Key: cold ice-blue from the front left, high.
spot("Menu_Key", (520, -380, 520), R(pitch=-38, yaw=145), unreal.Color(r=205, g=225, b=255, a=255), 95.0, outer=32, inner=14)   # nearly white: under ice blue the blood is black
spot("Menu_KeyLow", (420, 330, 130), R(pitch=-6, yaw=-142), unreal.Color(r=255, g=214, b=190, a=255), 55.0, outer=30, inner=10, volumetric=0.0)
# Rims: hard red neon from behind right, orange sodium from behind left (separate the suit from the dark).
spot("Menu_RimRed", (-420, 360, 330), R(pitch=-24, yaw=-40), NEON, 2600.0, outer=30, inner=10)
spot("Menu_RimSodium", (-380, -420, 460), R(pitch=-40, yaw=48), SODIUM, 1600.0, outer=34, inner=12)
# Top down sodium cone over the scene (crane lamp) for the rain to show in.
spot("Menu_CraneLamp", (-150, 0, 1300), R(pitch=-90), SODIUM, 1400.0, outer=28, inner=8, radius=2200)
# Low fill from the front so the chest plates read.
point("Menu_Fill", (380, 120, 140), unreal.Color(r=60, g=110, b=160, a=255), 35.0, radius=700)
# Visor glow (ice blue) in front of the helmet.
point("Menu_Visor", (40, 0, 178), ICE, 2.5, radius=90)
# Background neon spill on the containers.
point("Menu_NeonSpill_A", (-700, 300, 220), NEON, 180.0, radius=700)
point("Menu_NeonSpill_B", (-1250, -400, 500), unreal.Color(r=255, g=40, b=80, a=255), 160.0, radius=900)
point("Menu_Maintenance", (-700, -700, 160), ICE, 90.0, radius=500)

# Rain (Chapter 1 weather controller: streaks follow the camera, splashes around this actor).
weather = spawn(unreal.AegisWeatherController, (0, 0, 0), label="Menu_Weather")
log("CREATED: lights, fog, weather")

# Post process: cinematic, slightly crushed, cold shadows, film grain, vignette.
pp = spawn(unreal.PostProcessVolume, (0, 0, 0), label="Menu_PostProcess")
pp.set_editor_property("unbound", True)
s = pp.settings


def setpp(name, value):
    s.set_editor_property("override_" + name, True)
    s.set_editor_property(name, value)


setpp("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
setpp("auto_exposure_apply_physical_camera_exposure", False)
setpp("auto_exposure_bias", 0.8)
setpp("bloom_intensity", 1.1)
setpp("vignette_intensity", 0.55)
setpp("film_grain_intensity", 0.18)
setpp("scene_fringe_intensity", 0.6)
setpp("color_saturation", unreal.Vector4(0.92, 0.95, 1.0, 1.0))
setpp("color_contrast", unreal.Vector4(1.08, 1.08, 1.1, 1.0))
setpp("color_gain_shadows", unreal.Vector4(0.85, 0.95, 1.12, 1.0))
setpp("depth_of_field_focal_distance", 520.0)
setpp("depth_of_field_fstop", 2.2)
pp.set_editor_property("settings", s)

# ---------------------------------------------------------------------------------------------------------------------
# Cameras (the suit is ~190 cm tall at the origin, facing +X)
# ---------------------------------------------------------------------------------------------------------------------


def camera(tag, loc, rot, fov, focus):
    c = spawn(unreal.CineCameraActor, loc, rot, tag)
    c.tags = [TAG, tag]
    cc = c.get_cine_camera_component()
    fs = cc.focus_settings
    fs.focus_method = unreal.CameraFocusMethod.MANUAL
    fs.manual_focus_distance = focus
    cc.focus_settings = fs
    cc.current_aperture = 2.0
    cc.set_editor_property("constrain_aspect_ratio", False)   # no black bars at the sides on wide screens
    cc.set_field_of_view(fov)
    return c


# Title: centred, low and heroic.
camera("MenuCam_Title", (600, 110, 50), R(pitch=12, yaw=-176), 44.0, 610.0)
# Main: suit on the right third (menu on the left).
camera("MenuCam_Main", (425, 170, 116), R(pitch=-1.6, yaw=-167.5), 50.0, 450.0)
# Deploy (difficulty select): close on the helmet.
camera("MenuCam_Deploy", (300, 170, 160), R(pitch=-2, yaw=-166), 45.0, 345.0)
log("CREATED: cameras")
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Env/setup_intro.py", encoding="utf-8").read(), {"INTRO_SOUND": False})   # cameras of the opening sequence

les.save_current_level()
log("SAVED:", LEVEL)
