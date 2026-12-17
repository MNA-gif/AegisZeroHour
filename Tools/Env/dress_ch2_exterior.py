# GDD §7.2 / ART_DIRECTION §4 · Chapter 2 art pass, part 1: the glacier surface around the cargo plane and the
# shaft (Emrecan 17.12.2026). Uses the Frostscape pack (Fab, CropCraft; git-ignored, add it from Fab: README step 3).
#   - the snowfield, the shaft rim and the ground above the whole facility get Frostscape snow
#   - snowy cliffs ring the field (white-out horizon), hemlocks and rocks break the silhouettes
#   - the shaft walls become glacier rock (Frostscape cliff material), so the "facility dug into a glacier" reads
# Everything here is tagged "Ch2Art" and has no collision (the grey box keeps gameplay, collision and navmesh), so
# the layout and the tests do not change. Re-runnable: removes its own actors first. UNDO = True only removes them.
import unreal, random

LEVEL = "/Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence"
FS = "/Game/Frostscape/"
TAG = "Ch2Art"
UNDO = False

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not unreal.load_asset(FS + "Meshes/SM_Cliff_01"):
    raise RuntimeError("Frostscape is not in Content/ (add it from Fab: Frostscape -> Add to project)")
les.load_level(LEVEL)
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)
if UNDO:
    les.save_current_level()
    raise SystemExit
random.seed(27)
n = {"i": 0}
SNOW = unreal.load_asset(FS + "Materials/MI_Snow_Master")
CLIFF_MI = [unreal.load_asset(FS + "Materials/MI_Cliff_0%d" % i) for i in (1, 2, 3, 4)]


def deco(path, x, y, z, yaw=0.0, s=1.0, folder="Ch2Art/Surface", mat=None, pitch=0.0):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(0, pitch, yaw))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(path))
    if mat:
        for i in range(c.get_num_materials()):
            c.set_material(i, mat)
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("can_ever_affect_navigation", False)
    a.tags = [TAG]
    n["i"] += 1
    a.set_actor_label("%s_%03d" % (path.split("/")[-1], n["i"]))
    a.set_folder_path(folder)
    return a


# 1. Snow on the grey-box surfaces that are outside (labels from build_ch2_white_silence.py).
snowed = 0
for a in eas.get_all_level_actors():
    lab = a.get_actor_label()
    if "Ch2" in [str(t) for t in a.tags] and isinstance(a, unreal.StaticMeshActor) and ("SnowField" in lab or "_Rim_" in lab):
        a.static_mesh_component.set_material(0, SNOW)
        snowed += 1
# Ground above the facility and around the shaft (seen from the rim and the plane ramp): snow plates, no collision.
for (x0, x1, y0, y1) in [(-1800, 36000, 2100, 9000), (-1800, 36000, -9000, -2100), (2100, 36000, -2100, 2100)]:
    x = x0
    while x < x1:
        y = y0
        while y < y1:
            deco("/Game/Aegis/Environment/Port/Meshes/SM_Port_Floor_2000", x + 1000, y + 1000, -5, 0, 1.0, mat=SNOW)
            y += 2000
        x += 2000

# 2. Glacier walls in the shaft: the grey-box walls get Frostscape cliff rock.
rock = 0
for a in eas.get_all_level_actors():
    lab = a.get_actor_label()
    if "Ch2" in [str(t) for t in a.tags] and isinstance(a, unreal.StaticMeshActor) and lab.startswith("Z1_Wall"):
        a.static_mesh_component.set_material(0, CLIFF_MI[rock % 4])
        rock += 1

# 3. Cliff ring and hemlock belts (white-out horizon, GDD 20 m visibility in the storm).
for i in range(14):                                   # west and outer north / south cliffs around the snowfield
    deco(FS + "Meshes/SM_Cliff_0%d" % (1 + i % 4), -10500 + random.uniform(-400, 400), -6000 + i * 900, -200,
         random.uniform(0, 360), random.uniform(1.6, 2.4), "Ch2Art/Cliffs")
for side in (-1, 1):
    for i in range(22):
        x = -9000 + i * 2100
        deco(FS + "Meshes/SM_Cliff_0%d" % (1 + (i + side) % 4), x, side * random.uniform(9500, 11000), -300,
             random.uniform(0, 360), random.uniform(1.8, 2.8), "Ch2Art/Cliffs")
        for k in range(2):
            deco(FS + "Meshes/SM_Hemlock_%s" % "ABCDEF"[(i + k) % 6], x + random.uniform(-800, 800),
                 side * random.uniform(6500, 9000), -10, random.uniform(0, 360), random.uniform(0.8, 1.3), "Ch2Art/Trees")
for i in range(26):                                   # rocks half buried in the field
    deco(FS + "Meshes/SM_Rock_%s" % "ABCDEF"[i % 6], random.uniform(-9000, 30000), random.choice([-1, 1]) * random.uniform(2600, 8000),
         -40, random.uniform(0, 360), random.uniform(0.8, 2.2), "Ch2Art/Rocks")
for (x, y) in [(-8200, -3000), (-8600, 2600), (-7400, 4300), (-7800, -4400), (-6600, 3600)]:
    deco(FS + "Meshes/SM_Hemlock_%s" % random.choice("ABCDEF"), x, y, -10, random.uniform(0, 360), random.uniform(0.9, 1.2), "Ch2Art/Trees")
deco(FS + "Meshes/SM_DeadTree", -3600, 2600, -10, 40, 1.2, "Ch2Art/Trees")

les.save_current_level()
print("CH2 EXTERIOR DRESSED: snow on", snowed, "surfaces, glacier rock on", rock, "shaft walls,", n["i"], "props")
