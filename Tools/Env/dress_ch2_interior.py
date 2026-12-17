# GDD §7.2 / ART_DIRECTION §4 · Chapter 2 art pass, part 2: inside the glacier (Emrecan 17.12.2026).
#   - the cooling tunnels and the turbine gallery are carved into the ice: their walls and ceilings get Frostscape
#     glacier rock; the built rooms (pod hall, pod room, yard, control room) keep their concrete
#   - frozen steam hangs around the pipe racks and the turbine pit (static cloud sheets, M_NitrogenCloud)
#   - ice and snow-covered rocks in the tunnel corners and at the pit edges
# Everything added is tagged "Ch2ArtIn" with no collision (gameplay, navmesh and tests stay the same). Re-runnable.
# Run after build_ch2_white_silence.py (and dress_ch2_exterior.py).
import unreal, random

LEVEL = "/Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence"
FS = "/Game/Frostscape/"
TAG = "Ch2ArtIn"
Z = -2400.0

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
if not unreal.load_asset(FS + "Meshes/SM_Rock_A"):
    raise RuntimeError("Frostscape is not in Content/ (add it from Fab: Frostscape -> Add to project)")
les.load_level(LEVEL)
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)
random.seed(1217)
n = {"i": 0}
CLIFF = [unreal.load_asset(FS + "Materials/MI_Cliff_0%d" % i) for i in (1, 2, 3, 4)]
SNOW = unreal.load_asset(FS + "Materials/MI_Snow_Master")

# Static steam: a thin instance of the nitrogen cloud material.
steam_path = "/Game/Aegis/Materials/Ch2/MI_FrozenSteam"
steam = unreal.load_asset(steam_path)
if not steam:
    steam = AT.create_asset("MI_FrozenSteam", "/Game/Aegis/Materials/Ch2", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
steam.set_editor_property("parent", unreal.load_asset("/Game/Aegis/Materials/Ch2/M_NitrogenCloud"))
MEL.set_material_instance_scalar_parameter_value(steam, "Opacity", 0.35)
MEL.set_material_instance_vector_parameter_value(steam, "Color", unreal.LinearColor(0.045, 0.06, 0.09, 1))   # unlit: near the dark exposure
MEL.update_material_instance(steam)
unreal.EditorAssetLibrary.save_loaded_asset(steam)


def deco(path, x, y, z, yaw=0.0, s=(1, 1, 1), folder="Ch2Art/Interior", mat=None):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(path))
    if mat:
        for i in range(c.get_num_materials()):
            c.set_material(i, mat)
    a.set_actor_scale3d(unreal.Vector(*s))
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("can_ever_affect_navigation", False)
    a.tags = [TAG]
    n["i"] += 1
    a.set_actor_label("%s_%03d" % (path.split("/")[-1], n["i"]))
    a.set_folder_path(folder)
    return a


# 1. Glacier walls in the carved parts.
carved = 0
for a in eas.get_all_level_actors():
    lab = a.get_actor_label()
    if not isinstance(a, unreal.StaticMeshActor) or "Ch2" not in [str(t) for t in a.tags]:
        continue
    if lab.startswith(("Z2_Wall", "Z2_TunnelCeiling", "Z4_Wall", "Z4_GalleryCeiling", "Z4_PitFloor")):
        a.static_mesh_component.set_material(0, CLIFF[carved % 4] if "PitFloor" not in lab else SNOW)
        carved += 1

# 2. Frozen steam sheets along the pipe racks and over the turbine pit.
for x in range(3000, 9600, 1300):
    y = -500 if (x // 1300) % 2 else 500
    s = deco("/Engine/BasicShapes/Sphere", x, y, Z + 250, 0, (7, 3.5, 1.4), "Ch2Art/Steam", steam)
    s.static_mesh_component.set_cast_shadow(False)
for x in range(18800, 23800, 1200):
    s = deco("/Engine/BasicShapes/Sphere", x, random.uniform(-900, 900), Z - 600, 0, (14, 10, 2.5), "Ch2Art/Steam", steam)
    s.static_mesh_component.set_cast_shadow(False)

# 3. Ice / snowy rocks in tunnel corners and along the pit edges (kept against the walls, out of the paths).
for i in range(18):
    x = random.uniform(2300, 9700)
    y = random.choice([-1, 1]) * random.uniform(1250, 1420)
    deco(FS + "Meshes/SM_Rock_%s" % "ABCDEF"[i % 6], x, y, Z - 30, random.uniform(0, 360), (random.uniform(0.5, 1.1),) * 3, "Ch2Art/Rocks")
for i in range(14):
    x = random.uniform(18300, 23800)
    y = random.uniform(1700, 1950)                 # north side only: the stairs and the ice alcove are on the south side
    deco(FS + "Meshes/SM_Rock_%s" % "ABCDEF"[i % 6], x, y, Z - 830, random.uniform(0, 360), (random.uniform(0.8, 1.6),) * 3, "Ch2Art/Rocks")

les.save_current_level()
print("CH2 INTERIOR DRESSED: glacier on", carved, "carved surfaces,", n["i"], "props")
