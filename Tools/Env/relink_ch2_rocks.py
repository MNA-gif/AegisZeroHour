"""Chapter 2: give the ice rocks of dress_ch2_interior.py their Frostscape mesh back (re-runnable, PIE stopped).

A PC without the Frostscape pack (git-ignored) loads these actors without a mesh, and saving the level there writes the
empty reference into the umap. The actor label holds the mesh name (SM_Rock_A_012 -> SM_Rock_A); position, scale and tags
stay as they are. The rocks are decoration without collision (dress_ch2_interior.py asks for that with
set_collision_enabled, which does not stick on a placed actor; the profile does). Run on a PC that has Content/Frostscape.
"""
import re

import unreal

LEVEL = "/Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence"
MESHES = "/Game/Frostscape/Meshes/"

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if world.get_path_name().split(".")[0] != LEVEL:
    raise RuntimeError("Open L_Ch2_WhiteSilence first")

linked, left = 0, []
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    label = a.get_actor_label()
    name = re.match(r"(SM_Rock_[A-F])_\d+$", label)
    c = a.static_mesh_component
    if c.static_mesh and not (name and c.get_collision_enabled() != unreal.CollisionEnabled.NO_COLLISION):
        continue
    mesh = unreal.load_asset(MESHES + name.group(1)) if name else None
    if not mesh:
        left.append(label)
        continue
    a.modify()
    c.set_static_mesh(mesh)
    c.set_collision_profile_name("NoCollision")
    linked += 1
print("RELINKED:", linked, "still without a mesh:", left)
if linked:
    print("SAVED:", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
